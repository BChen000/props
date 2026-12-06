"""Keycap geometry, wax-shell plates and the press deformation, in numpy (no Blender).
Each key: a rounded, tapered box surface on a 1 mm grid (the goo), its shell faces cut into Voronoi plates whose
crack lines are smoothed, and pose(t) giving goo vertices plus every plate's thick shell at time t of its press."""
import os, sys, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import settings as C


def layout():
    """World-free keyboard layout: list of dicts with centre (x, y), width, depth, kind, row."""
    keys = []
    nrow = len(C.ROWS)
    tot = max(sum(w for w, _ in r) for r in C.ROWS)
    for ri, row in enumerate(C.ROWS):
        x = -tot * C.U / 2
        y = (nrow / 2 - ri - 0.5) * C.U
        for w, kind in row:
            keys.append(dict(cx=x + w * C.U / 2, cy=y, w=w * C.U - C.GAP, d=C.U - C.GAP, kind=kind, row=ri, units=w))
            x += w * C.U
    return keys, tot * C.U, nrow * C.U


def box_grid(nx, ny, nz):
    """Surface grid of a cube [-1,1]^3 with shared vertices: q (V,3), quads (F,4) outward, face side id (F,)."""
    idx = -np.ones((nx + 1, ny + 1, nz + 1), np.int64)
    I, J, K = np.meshgrid(np.arange(nx + 1), np.arange(ny + 1), np.arange(nz + 1), indexing='ij')
    bnd = (I == 0) | (I == nx) | (J == 0) | (J == ny) | (K == 0) | (K == nz)
    idx[bnd] = np.arange(bnd.sum())
    q = np.stack([I[bnd] / nx, J[bnd] / ny, K[bnd] / nz], 1) * 2 - 1
    F, S = [], []

    def quads(a, b, fix, n1, n2, flip, side):
        for u in range(n1):
            for v in range(n2):
                c = []
                for du, dv in ((0, 0), (1, 0), (1, 1), (0, 1)):
                    ijk = [0, 0, 0]
                    ijk[a], ijk[b] = u + du, v + dv
                    ijk[fix[0]] = fix[1]
                    c.append(idx[tuple(ijk)])
                F.append(c[::-1] if flip else c)
                S.append(side)
    quads(1, 2, (0, 0), ny, nz, True, 0); quads(1, 2, (0, nx), ny, nz, False, 1)
    quads(0, 2, (1, 0), nx, nz, False, 2); quads(0, 2, (1, ny), nx, nz, True, 3)
    quads(0, 1, (2, 0), nx, ny, True, 4); quads(0, 1, (2, nz), nx, ny, False, 5)
    return q, np.array(F, np.int64), np.array(S, np.int64)


def vnormals(V, F):
    fn = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]])
    N = np.zeros_like(V)
    for k in range(4):
        np.add.at(N, F[:, k], fn)
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)


class Key:
    def __init__(self, k, rng):
        self.__dict__.update(k)
        w, d, h = self.w, self.d, C.KEY_H
        nx, ny, nz = max(6, round(w / C.CELL)), max(6, round(d / C.CELL)), max(5, round(h / C.CELL))
        q, F, S = box_grid(nx, ny, nz)
        self.F = F
        shell = S != 4
        cen = self.map(q)[F].mean(1)
        area = w * d + 2 * (w + d) * h
        base = C.PLATES_M if self.kind == 'M' else C.PLATES_D
        n_pl = int(round(base * area / ((C.U - C.GAP) ** 2 + 4 * (C.U - C.GAP) * h)))
        n_pl = max(base, min(n_pl, 4 * base))
        si = np.where(shell)[0]
        seeds = [si[rng.integers(len(si))]]
        dmin = np.full(len(si), np.inf)
        for _ in range(n_pl - 1):
            dmin = np.minimum(dmin, np.linalg.norm(cen[si] - cen[seeds[-1]], axis=1))
            seeds.append(si[np.argmax(dmin * (0.7 + 0.6 * rng.random(len(si))))])
        sc = cen[seeds]
        ph = rng.random((3, 3)) * 6.28
        noise = 0.0012 * (np.sin(cen @ np.array([900, 610, 770.0]) + ph[0, 0]) + np.sin(cen @ np.array([-540, 980, 430.0]) + ph[0, 1]))
        D = np.linalg.norm(cen[:, None] - sc[None], axis=2) + noise[:, None]
        lab = np.argmin(D, 1)
        lab[~shell] = -1
        self.lab = lab
        # crack edges: edges between faces with different plate labels (bottom excluded)
        e2f = {}
        for fi, quad in enumerate(F):
            for a in range(4):
                e = (min(quad[a], quad[(a + 1) % 4]), max(quad[a], quad[(a + 1) % 4]))
                e2f.setdefault(e, []).append(fi)
        nbr = {}
        for e, fs in e2f.items():
            if len(fs) == 2 and lab[fs[0]] != lab[fs[1]] and lab[fs[0]] >= 0 and lab[fs[1]] >= 0:
                nbr.setdefault(e[0], []).append(e[1]); nbr.setdefault(e[1], []).append(e[0])
        for _ in range(C.SMOOTH_ITERS):
            qn = q.copy()
            for v, ns in nbr.items():
                if len(ns) == 2:
                    qn[v] = 0.5 * q[v] + 0.25 * (q[ns[0]] + q[ns[1]])
            q = qn / np.abs(qn).max(1, keepdims=True)
        self.P0 = self.map(q)
        self.N0 = vnormals(self.P0, F)
        cv = np.array(sorted(nbr.keys()), np.int64)
        dist = np.min(np.linalg.norm(self.P0[:, None] - self.P0[cv][None], axis=2), 1) if len(cv) else np.full(len(q), 1.0)
        self.ooze_w = np.exp(-(dist / 0.0009) ** 2)
        self.ooze_w[np.abs(q[:, 2] + 1) < 1e-6] = 0
        # plates
        self.plates = []
        for p in range(n_pl):
            fs = np.where(lab == p)[0]
            if len(fs) == 0:
                continue
            I = np.unique(F[fs])
            loc = {v: i for i, v in enumerate(I)}
            Fl = np.array([[loc[v] for v in F[f]] for f in fs], np.int64)
            cnt = {}
            for quad in Fl:
                for a in range(4):
                    e = (quad[a], quad[(a + 1) % 4])
                    cnt[(min(e), max(e))] = cnt.get((min(e), max(e)), 0) + 1
            B = []
            for quad in Fl:
                for a in range(4):
                    e = (quad[a], quad[(a + 1) % 4])
                    if cnt[(min(e), max(e))] == 1:
                        B.append(e)
            B = np.array(B, np.int64)
            c = self.P0[I].mean(0)
            ang = math.radians(rng.uniform(*C.TILT_DEG))
            self.plates.append(dict(I=I, F=Fl, B=B, bnd=np.unique(B.ravel()), c0=c, area=len(fs) * C.CELL ** 2,
                                    thr=rng.uniform(*C.CRACK_THR), ang=ang, axr=rng.standard_normal(3),
                                    lift=C.LIFT * rng.uniform(-0.6, 1.4)))
        self.press = None

    def map(self, q):
        hx, hy, hz = self.w / 2, self.d / 2, C.KEY_H / 2
        p = q * np.array([hx, hy, hz])
        r = C.KEY_R
        lim = np.array([hx - r, hy - r, hz - r])
        pin = np.clip(p, -lim, lim)
        dv = p - pin
        n = np.linalg.norm(dv, axis=1, keepdims=True)
        p = pin + np.where(n > 1e-12, dv / np.maximum(n, 1e-12) * r, 0)
        p[:, 2] += hz
        s = 1 - 2 * C.TAPER / np.array([self.w, self.d]) * (p[:, 2:3] / C.KEY_H)
        p[:, :2] *= s
        return p

    # ---- press ----
    def depth(self, tau):
        """Dent depth (m) tau seconds after the press starts."""
        Dm = (C.DEPTH_M if self.kind == 'M' else C.DEPTH_D) * C.KEY_H * self.press['k']
        e = lambda a: 0.5 - 0.5 * math.cos(math.pi * min(max(a, 0), 1))
        if tau <= 0:
            return 0.0
        if tau < C.T_IN:
            return Dm * e(tau / C.T_IN)
        if tau < C.T_IN + C.T_HOLD:
            return Dm
        return Dm * (1 - C.RECOVER * e((tau - C.T_IN - C.T_HOLD) / C.T_OUT))

    def strain_w(self, P):
        c = self.press['c']
        sx = C.PAD_SIGMA * (1 + 0.35 * (self.units - 1))
        r2 = (P[:, 0] - c[0]) ** 2 / (sx / C.PAD_SIGMA) ** 2 + (P[:, 1] - c[1]) ** 2
        return np.exp(-r2 / (2 * C.PAD_SIGMA ** 2)), np.exp(-r2 / (2 * (1.7 * C.PAD_SIGMA) ** 2))

    def deform(self, D):
        P = self.P0.copy()
        if D <= 0:
            return P
        g, gs = self.strain_w(self.P0)
        z = self.P0[:, 2] / C.KEY_H
        P[:, 2] -= D * g * np.clip(z, 0, 1) ** 1.3
        c = self.press['c']
        rv = self.P0[:, :2] - c
        rho = np.linalg.norm(rv, axis=1, keepdims=True)
        dirv = rv / np.maximum(rho, 1e-9) * np.minimum(rho / 0.003, 1)
        P[:, :2] += dirv * (C.BULGE * D * gs * np.sin(np.pi * np.clip(z, 0, 1)) ** 0.8)[:, None]
        # the top lip curls up a touch round the dent
        rim = np.clip(z - 0.6, 0, 1) / 0.4 * gs * (1 - g)
        P[:, 2] += 0.25 * D * rim
        return P

    def crack_amt(self, tau, Dm):
        """Per plate crack amount 0..1 at tau (cracks open as local strain passes each plate's threshold)."""
        out = []
        for pl in self.plates:
            if self.press is None or tau <= 0:
                out.append(0.0); continue
            gw, gsw = self.strain_w(pl['c0'][None])
            lvl = max(gw[0], 0.8 * gsw[0]) * Dm / C.KEY_H
            # time when lvl * depth(t)/Dm first passes thr
            if lvl <= pl['thr']:
                out.append(0.0); continue
            frac = pl['thr'] / lvl
            tc = C.T_IN * math.acos(1 - 2 * frac) / math.pi
            out.append(float(np.clip((tau - tc) / C.CRACK_RAMP, 0, 1)))
        return out

    def crack_times(self):
        Dm = self.depth(C.T_IN)
        res = []
        for i, pl in enumerate(self.plates):
            gw, gsw = self.strain_w(pl['c0'][None])
            lvl = max(gw[0], 0.8 * gsw[0]) * Dm / C.KEY_H
            if lvl > pl['thr']:
                res.append((C.T_IN * math.acos(1 - 2 * pl['thr'] / lvl) / math.pi, i, pl['area']))
        return res

    def pose(self, tau):
        """Goo vertices (local) and the shell's vertex array (local), plus per-plate shell normals."""
        if self.press is None:
            tau = -1.0
        D = self.depth(tau) if self.press else 0.0
        V = self.deform(D)
        N = vnormals(V, self.F)
        Dm = self.depth(C.T_IN) if self.press else 0.0
        amts = self.crack_amt(tau, Dm)
        ooze = np.zeros(len(V))
        shell_P, shell_N = [], []
        for pl, a in zip(self.plates, amts):
            I = pl['I']
            Pv, Nv = V[I].copy(), N[I].copy()
            if a > 0:
                c = Pv.mean(0)
                nm = Nv.mean(0); nm /= np.linalg.norm(nm)
                bi = pl['bnd']
                dv = c - Pv[bi]
                dv -= np.sum(dv * Nv[bi], 1, keepdims=True) * Nv[bi]
                dv /= np.maximum(np.linalg.norm(dv, axis=1, keepdims=True), 1e-9)
                gc = self.strain_w(c[None])[0][0]
                Pv[bi] += dv * C.CRACK_GAP * (0.6 + 1.4 * gc) * a
                ax = np.cross(nm, pl['axr']); ax /= max(np.linalg.norm(ax), 1e-9)
                Rm = rot(ax, pl['ang'] * a)
                Pv = (Pv - c) @ Rm.T + c + nm * (pl['lift'] - 0.0012 * gc) * a
                Nv = Nv @ Rm.T
                ooze[I] = np.maximum(ooze[I], a)
            shell_P.append(np.concatenate([Pv + Nv * 0.00012, Pv + Nv * C.SHELL_T]))
            shell_N.append(np.concatenate([Nv, Nv]))
        V = V + N * (C.OOZE * self.ooze_w * ooze * min(1.0, D / (0.4 * C.KEY_H) if D > 0 else 0))[:, None]
        return V, np.concatenate(shell_P), np.concatenate(shell_N)

    def shell_topology(self):
        """Faces of the shell mesh: outer, inner (reversed) and walls; kind per face 0 outer 1 inner 2 wall."""
        faces, kind = [], []
        off = 0
        for pl in self.plates:
            n = len(pl['I'])
            for qd in pl['F']:
                faces.append([off + n + int(i) for i in qd]); kind.append(0)
            for qd in pl['F']:
                faces.append([off + int(i) for i in qd[::-1]]); kind.append(1)
            for a, b in pl['B']:
                faces.append([off + int(a), off + int(b), off + n + int(b), off + n + int(a)]); kind.append(2)
            off += 2 * n
        return np.array(faces, np.int64), np.array(kind, np.int64), off


def rot(ax, ang):
    x, y, z = ax
    c, s = math.cos(ang), math.sin(ang)
    K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + s * K + (1 - c) * K @ K


def build_keys():
    rng = np.random.default_rng(C.SEED)
    L, W, Dp = layout()
    return [Key(k, rng) for k in L], W, Dp


if __name__ == '__main__':
    import time
    t0 = time.time()
    ks, W, Dp = build_keys()
    print(len(ks), 'keys', round(W, 3), round(Dp, 3), 'built in', round(time.time() - t0, 1), 's')
    k = ks[3]
    k.press = dict(c=np.array([0.001, -0.001]), k=1.0)
    for tau in (0.1, 0.3, 0.6, 1.0):
        V, P, N = k.pose(tau)
        print(tau, round(V[:, 2].min(), 4), round(k.depth(tau), 4), sum(a > 0 for a in k.crack_amt(tau, k.depth(C.T_IN))), len(k.plates))
