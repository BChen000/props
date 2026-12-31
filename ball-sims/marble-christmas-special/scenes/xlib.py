"""Mesh kit, Christmas set pieces and job writer for the renderer (xr). Units are metres, Z up."""
import hashlib, json, math, os, subprocess, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
XR = os.path.join(HERE, "xr")
CORES = 2


def lin(c):
    """sRGB 0-255 tuple or '#rrggbb' -> linear floats."""
    if isinstance(c, str):
        c = c.lstrip('#'); c = [int(c[i:i + 2], 16) for i in (0, 2, 4)]
    c = np.asarray(c, float) / 255.0
    return tuple(np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4))


RED, GREEN, GOLD, WHITE = lin('#d3121f'), lin('#0c8a35'), lin('#f3b01c'), lin('#f4f3ee')
DGREEN, DRED, SILVER, ICE = lin('#0b5a27'), lin('#8e0a16'), lin('#cfd6dd'), lin('#8fc7ea')
SNOW = (0.86, 0.90, 0.97)


def norm(a, axis=-1):
    a = np.asarray(a, float)
    return a / np.maximum(1e-12, np.linalg.norm(a, axis=axis, keepdims=True))


def rotz(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])


def rotx(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def roty(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def frame_from(d, up=(0, 0, 1)):
    """3x3 whose Z column is d."""
    d = norm(d); up = np.asarray(up, float)
    if abs(d @ up) > 0.98:
        up = np.array([1.0, 0, 0])
    x = norm(np.cross(up, d)); y = np.cross(d, x)
    return np.stack([x, y, d], 1)


class Mesh:
    def __init__(self):
        self.st, self.dyn, self.cur = [], [], None
        self.mats, self.mnames = [], {}
        self.bulbs, self.sprites = [], []
        self.nglow = 0

    # ---- materials
    def mat(self, name, alb=(0.8, 0.8, 0.8), spec=0.0, metal=0, emis=(0, 0, 0), group=0, tex=0, p=(), c2=(0, 0, 0), rough=0.0, glass=0, gather=0, hit=0.0):
        r = np.zeros(24, np.float32)
        r[0:3] = alb; r[3] = spec; r[4] = metal; r[5:8] = emis; r[8] = group; r[9] = hit; r[10] = tex; r[11] = rough
        r[12:12 + len(p)] = p; r[18:21] = c2; r[21] = glass; r[22] = gather
        if name in self.mnames:
            self.mats[self.mnames[name]] = r
        else:
            self.mnames[name] = len(self.mats); self.mats.append(r)
        return name

    def glow(self):
        self.nglow += 1
        return self.nglow - 1

    # ---- raw add
    def add(self, V, N, T, mat, uv=None, vc=None, glow=-1, xf=None, R=None, t=None):
        V = np.asarray(V, float).reshape(-1, 3); T = np.asarray(T, np.int64).reshape(-1, 3)
        if N is None:
            N = np.zeros_like(V); fn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
            for k in range(3):
                np.add.at(N, T[:, k], fn)
        N = norm(np.asarray(N, float).reshape(-1, 3))
        uv = np.zeros((len(V), 2)) if uv is None else np.asarray(uv, float).reshape(-1, 2)
        vc = np.ones((len(V), 3)) if vc is None else np.broadcast_to(np.asarray(vc, float), (len(V), 3)).copy()
        if R is not None:
            V = V @ np.asarray(R).T; N = N @ np.asarray(R).T
        if t is not None:
            V = V + np.asarray(t, float)
        gl = np.full(len(T), glow, np.int32) if np.isscalar(glow) else np.asarray(glow, np.int32)
        (self.cur if self.cur is not None else self.st).append((V, N, uv, vc, T, self.mnames[mat], gl))

    def begin(self):
        """Starts a moving object; every add until end() belongs to it. Returns its index."""
        self.cur = []; self.dyn.append(self.cur)
        return len(self.dyn) - 1

    def end(self):
        self.cur = None

    # ---- primitives
    def quad(self, p0, e1, e2, mat, seg=0.3, uv0=(0, 0), uvs=1.0, vc=None, glow=-1, fn=None, flip=False, R=None, t=None):
        """Grid patch p0 + a*e1 + b*e2; normal e1 x e2. uv in metres. fn(P)->z offset along the normal."""
        p0, e1, e2 = (np.asarray(x, float) for x in (p0, e1, e2))
        l1, l2 = np.linalg.norm(e1), np.linalg.norm(e2)
        n1, n2 = max(1, int(math.ceil(l1 / seg))), max(1, int(math.ceil(l2 / seg)))
        a, b = np.meshgrid(np.linspace(0, 1, n1 + 1), np.linspace(0, 1, n2 + 1), indexing='ij')
        P = p0 + a[..., None] * e1 + b[..., None] * e2; n = norm(np.cross(e1, e2))
        N = None
        if flip:
            n = -n
        if fn is not None:
            P = P + n * fn(P)[..., None]
        else:
            N = np.broadcast_to(n, P.shape).reshape(-1, 3)
        i = np.arange((n1 + 1) * (n2 + 1)).reshape(n1 + 1, n2 + 1)
        T = np.concatenate([np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:]], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 3)])
        if flip:
            T = T[:, ::-1]
        uv = np.stack([uv0[0] + a * l1, uv0[1] + b * l2], -1) * uvs
        self.add(P, N, T, mat, uv.reshape(-1, 2), vc, glow, R=R, t=t)

    def box(self, c, half, mat, seg=0.3, R=None, faces='xXyYzZ', vc=None, glow=-1, mats=None, bevel=0.0):
        """Box with centre c and half sizes. faces lists which sides to build; mats maps a face letter to a material."""
        c = np.asarray(c, float); hx, hy, hz = half; b = bevel
        F = {'x': ((-hx, hy - b, -hz + b), (0, -2 * hy + 2 * b, 0), (0, 0, 2 * hz - 2 * b)), 'X': ((hx, -hy + b, -hz + b), (0, 2 * hy - 2 * b, 0), (0, 0, 2 * hz - 2 * b)),
             'y': ((-hx + b, -hy, -hz + b), (2 * hx - 2 * b, 0, 0), (0, 0, 2 * hz - 2 * b)), 'Y': ((hx - b, hy, -hz + b), (-2 * hx + 2 * b, 0, 0), (0, 0, 2 * hz - 2 * b)),
             'z': ((-hx + b, hy - b, -hz), (2 * hx - 2 * b, 0, 0), (0, -2 * hy + 2 * b, 0)), 'Z': ((-hx + b, -hy + b, hz), (2 * hx - 2 * b, 0, 0), (0, 2 * hy - 2 * b, 0))}
        for f in faces:
            p, e1, e2 = F[f]
            self.quad(p, e1, e2, (mats or {}).get(f, mat), seg, vc=vc, glow=glow, R=R, t=c)
        if b > 0:
            self._bevel(c, half, b, mat, R, vc, glow)

    def _bevel(self, c, half, b, mat, R, vc, glow, n=3):
        """Rounded edges and corners of a box."""
        H = np.asarray(half, float) - b
        ang = np.linspace(0, math.pi / 2, n + 1)
        for ax in range(3):
            a, bb = [(1, 2), (2, 0), (0, 1)][ax]
            for sa in (-1, 1):
                for sb in (-1, 1):
                    P, N = [], []
                    for q in ang:
                        nn = np.zeros(3); nn[a] = sa * math.cos(q); nn[bb] = sb * math.sin(q)
                        for s in (-1, 1):
                            p = np.zeros(3); p[ax] = s * H[ax]; p[a] = sa * H[a]; p[bb] = sb * H[bb]
                            P.append(p + nn * b); N.append(nn)
                    T = []
                    for k in range(n):
                        i = 2 * k
                        T += [(i, i + 2, i + 3), (i, i + 3, i + 1)]
                    self.add(P, N, T, mat, None, vc, glow, R=R, t=c)
        th = np.linspace(0, math.pi / 2, n + 1)
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    P, N = [], []
                    for q in th:
                        for r in th:
                            nn = np.array([sx * math.cos(q) * math.cos(r), sy * math.sin(q) * math.cos(r), sz * math.sin(r)])
                            P.append(nn * b + H * (sx, sy, sz)); N.append(nn)
                    m = n + 1; T = []
                    for i in range(n):
                        for j in range(n):
                            T += [(i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1), (i * m + j, (i + 1) * m + j + 1, i * m + j + 1)]
                    self.add(P, N, T, mat, None, vc, glow, R=R, t=c)

    def lathe(self, prof, mat, n=32, t=(0, 0, 0), R=None, vc=None, glow=-1, smooth=True, uvs=(1.0, 1.0), arc=None, vcf=None):
        """Revolves profile [(r, z)...] about Z. uv = (angle/2pi * uvs0, length * uvs1)."""
        prof = np.asarray(prof, float); m = len(prof)
        a = np.linspace(0, 2 * math.pi, n + 1) if arc is None else np.linspace(arc[0], arc[1], n + 1)
        d = np.gradient(prof, axis=0) if smooth else None
        ln = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))])
        if smooth:
            nr, nz = d[:, 1], -d[:, 0]
            P = np.stack([prof[:, None, 0] * np.cos(a), prof[:, None, 0] * np.sin(a), np.broadcast_to(prof[:, None, 1], (m, n + 1))], -1)
            N = np.stack([nr[:, None] * np.cos(a), nr[:, None] * np.sin(a), np.broadcast_to(nz[:, None], (m, n + 1))], -1)
            uv = np.stack([np.broadcast_to(a / (2 * math.pi) * uvs[0], (m, n + 1)), np.broadcast_to(ln[:, None] * uvs[1], (m, n + 1))], -1)
            i = np.arange(m * (n + 1)).reshape(m, n + 1)
            T = np.concatenate([np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:]], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 3)])
            self.add(P, N, T, mat, uv, vc if vcf is None else vcf(P.reshape(-1, 3)), glow, R=R, t=t)
        else:
            for k in range(m - 1):
                self.lathe(np.linspace(prof[k], prof[k + 1], 2), mat, n, t, R, vc, glow, True, uvs, arc, vcf)

    def sphere(self, c, r, mat, n=20, vc=None, glow=-1, sc=(1, 1, 1), R=None, uvs=(1, 1)):
        q = np.linspace(-math.pi / 2, math.pi / 2, n // 2 + 1); a = np.linspace(0, 2 * math.pi, n + 1)
        N = np.stack([np.cos(q)[:, None] * np.cos(a), np.cos(q)[:, None] * np.sin(a), np.broadcast_to(np.sin(q)[:, None], (len(q), len(a)))], -1)
        i = np.arange(N.shape[0] * N.shape[1]).reshape(N.shape[:2])
        T = np.concatenate([np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:]], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 3)])
        uv = np.stack(np.broadcast_arrays(a / (2 * math.pi) * uvs[0], (q[:, None] / math.pi + 0.5) * uvs[1]), -1)
        s = np.asarray(sc, float)
        self.add(N * s * r, N / s, T, mat, uv, vc, glow, R=R, t=c)

    def tube(self, path, r, mat, n=10, vc=None, glow=-1, cap=True, uvs=(1, 1), closed=False):
        """Round tube along a polyline; r is a number or one radius per point. uv = (turns, metres)."""
        P = np.asarray(path, float); m = len(P); r = np.broadcast_to(np.asarray(r, float), (m,))
        d = np.gradient(P, axis=0)
        if closed:
            d[0] = d[-1] = P[1] - P[-2]
        d = norm(d)
        u = np.zeros_like(P); u0 = np.array([0, 0, 1.0]) if abs(d[0][2]) < 0.9 else np.array([1.0, 0, 0])
        u[0] = norm(np.cross(np.cross(d[0], u0), d[0]))
        for k in range(1, m):
            u[k] = norm(u[k - 1] - d[k] * (u[k - 1] @ d[k]))
        w = np.cross(d, u); a = np.linspace(0, 2 * math.pi, n + 1)
        N = u[:, None] * np.cos(a)[None, :, None] + w[:, None] * np.sin(a)[None, :, None]
        ln = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        i = np.arange(m * (n + 1)).reshape(m, n + 1)
        T = np.concatenate([np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:]], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 3)])
        uv = np.stack(np.broadcast_arrays(a / (2 * math.pi) * uvs[0], ln[:, None] * uvs[1]), -1)
        self.add(P[:, None] + N * r[:, None, None], N, T, mat, uv, vc, glow)
        if cap and not closed:
            for k, s in ((0, -1), (m - 1, 1)):
                if r[k] > 1e-4:
                    h = np.linspace(0, math.pi / 2, 4)
                    PP = P[k] + (N[k][None] * np.cos(h)[:, None, None] + s * d[k] * np.sin(h)[:, None, None]) * r[k]
                    j = np.arange(4 * (n + 1)).reshape(4, n + 1)
                    TT = np.concatenate([np.stack([j[:-1, :-1], j[:-1, 1:], j[1:, 1:]], -1).reshape(-1, 3), np.stack([j[:-1, :-1], j[1:, 1:], j[1:, :-1]], -1).reshape(-1, 3)])
                    uvc = np.stack(np.broadcast_arrays(a / (2 * math.pi) * uvs[0], (ln[k] + s * h * r[k])[:, None] * uvs[1]), -1)
                    self.add(PP, PP - P[k], TT, mat, uvc, vc, glow)

    def disc(self, c, r, mat, n=48, r0=0.0, seg=0.25, R=None, vc=None, glow=-1, uvs=1.0, fn=None):
        k = max(2, int(math.ceil((r - r0) / seg)) + 1); rr = np.linspace(r0, r, k); a = np.linspace(0, 2 * math.pi, n + 1)
        P = np.stack([rr[:, None] * np.cos(a), rr[:, None] * np.sin(a), np.zeros((k, n + 1))], -1)
        if fn is not None:
            P[..., 2] = fn(P)
        i = np.arange(k * (n + 1)).reshape(k, n + 1)
        T = np.concatenate([np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:]], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 3)])
        self.add(P, None if fn is not None else np.broadcast_to([0, 0, 1.0], P.shape), T, mat, P[..., :2] * uvs, vc, glow, R=R, t=c)

    def prism(self, outline, z0, z1, mat, t=(0, 0, 0), R=None, vc=None, glow=-1, side=None, bevel=0.0):
        """Extrudes a star-shaped (from its centroid) outline between z0 and z1."""
        O = np.asarray(outline, float); n = len(O); c = O.mean(0)
        for z, s in ((z1, 1), (z0, -1)):
            I = c + (O - c) * (1 - bevel)
            P = np.concatenate([[np.append(c, z)], np.c_[I, np.full(n, z)]])
            T = [(0, 1 + i, 1 + (i + 1) % n) if s > 0 else (0, 1 + (i + 1) % n, 1 + i) for i in range(n)]
            self.add(P, np.tile([0, 0, float(s)], (n + 1, 1)), T, mat, P[:, :2], vc, glow, R=R, t=t)
        bz = bevel * np.linalg.norm(O - c, axis=1).mean() if bevel else 0
        rings = [(1 - bevel, z0), (1, z0 + bz), (1, z1 - bz), (1 - bevel, z1)] if bevel else [(1, z0), (1, z1)]
        for (k0, a0), (k1, a1) in zip(rings[:-1], rings[1:]):
            for i in range(n):
                j = (i + 1) % n
                q = [np.append(c + (O[i] - c) * k0, a0), np.append(c + (O[j] - c) * k0, a0), np.append(c + (O[j] - c) * k1, a1), np.append(c + (O[i] - c) * k1, a1)]
                self.add(q, None, [(0, 1, 2), (0, 2, 3)], side or mat, [(0, a0), (1, a0), (1, a1), (0, a1)], vc, glow, R=R, t=t)

    # ---- light helpers
    def bulb(self, p, col, r=0.03, power=1.0, reach=3.0, group=0, glow=-1, mat=None, emis=5.0, sc=(1, 1, 1.25), light=True, n=8):
        """A small lamp: an emissive egg plus a point light in the bake. col is linear 0-1."""
        m = mat or f'bulb{group}'
        if m not in self.mnames:
            self.mat(m, (0.3, 0.3, 0.3), 0.04, emis=(emis, emis, emis), group=group)
        self.sphere(p, r, m, n, vc=col, glow=glow, sc=sc)
        if light:
            self.bulbs.append([*p, reach, *(np.asarray(col) * power), group])

    # ---- writing
    def pack(self):
        def cat(parts, v0):
            Vs, Ns, U, C, T, M, G = [], [], [], [], [], [], []
            for V, N, uv, vc, t, m, g in parts:
                Vs.append(V); Ns.append(N); U.append(uv); C.append(vc); T.append(t + v0); M.append(np.full(len(t), m)); G.append(g); v0 += len(V)
            return Vs, Ns, U, C, T, M, G, v0
        a = cat(self.st, 0); nsV = a[7]; nsT = sum(len(t) for t in a[4]); L = [list(x) for x in a[:7]]; v = nsV; DO = []
        for d in self.dyn:
            b = cat(d, v); DO.append((v, b[7])); v = b[7]
            for k in range(7):
                L[k] += b[k]
        f = lambda x, t: np.concatenate(x).astype(t)
        return dict(V=f(L[0], np.float32), N=f(L[1], np.float32), UV=f(L[2], np.float32), VC=f(L[3], np.float32), T=f(L[4], np.int32), TM=f(L[5], np.int32), TG=f(L[6], np.int32),
                    DO=np.array(DO, np.int32).reshape(-1, 2), nsV=nsV, nsT=nsT)


# ------------------------------------------------------------------ set pieces
def std_mats(m, emis=6.0):
    m.mat('snow', SNOW, 0.0, tex=11, p=(1.0,)); m.mat('snowcap', (0.90, 0.93, 0.98), 0.0, tex=11, p=(0.6,))
    m.mat('needles', (1, 1, 1), 0.0); m.mat('bark', lin('#4a2e1c'), 0.0)
    m.mat('red', RED, 0.05); m.mat('green', GREEN, 0.05); m.mat('white', WHITE, 0.05); m.mat('gold', GOLD, 0.05)
    m.mat('goldm', lin('#ffc545'), 0.9, metal=1); m.mat('redm', lin('#e0101f'), 0.9, metal=1); m.mat('greenm', lin('#0d9a3c'), 0.9, metal=1); m.mat('silverm', lin('#dfe6ee'), 0.9, metal=1)
    m.mat('vc', (1, 1, 1), 0.05); m.mat('vcmatte', (1, 1, 1), 0.0); m.mat('vcm', (1, 1, 1), 0.9, metal=1)
    m.mat('candy', RED, 0.06, tex=1, p=(1.0, 3.0), c2=WHITE); m.mat('candyg', GREEN, 0.06, tex=1, p=(1.0, 3.0), c2=WHITE)
    m.mat('wood', lin('#8a5530'), 0.03, tex=5, p=(0.12, 1.4), c2=lin('#5a3118'), rough=0.6)
    m.mat('dark', (0.02, 0.02, 0.025), 0.04); m.mat('coal', (0.015, 0.015, 0.02), 0.04); m.mat('carrot', lin('#f07a1a'), 0.02)
    m.mat('wire', (0.02, 0.05, 0.03), 0.0)
    m.mat('warmwin', (0.4, 0.25, 0.1), 0.03, emis=(5.0, 2.6, 0.8), gather=1)
    m.mat('bulb0', (0.25, 0.25, 0.25), 0.04, emis=(emis,) * 3)
    m.mat('star', lin('#ffd24a'), 0.05, emis=(3.2, 2.0, 0.45), gather=1)
    m.mat('glass', (0.97, 0.985, 0.99), 0.0, glass=1)


LIGHTS = [lin('#ff2a22'), lin('#22e04a'), lin('#ffc02a'), lin('#2f7dff'), lin('#ff4fae')]
XLIGHTS = [lin('#ff241c'), lin('#1fe048'), lin('#ffbf2e'), lin('#fff0d0')]


def tree(m, base, h=3.0, r=1.1, seed=1, dens=1.0, snow=0.35, tint=(1, 1, 1), lights=0, orn=0, star=True, group=0, lcols=XLIGHTS, trunk=True, power=0.10, reach=1.6,
         bulb_r=0.028, orn_r=0.07, orn_cols=None, glows=None, skirt=0.12, needles=True, star_glow=-1, lightsrc=True):
    """A layered fir made of spiky drooping fronds. Returns tip positions (for hanging things) sorted bottom to top."""
    g = np.random.default_rng(seed); base = np.asarray(base, float)
    z0 = h * skirt; tiers = max(6, int(11 * math.sqrt(h / 3) * math.sqrt(dens) + 3))
    if trunk:
        m.tube([base + (0, 0, -0.05), base + (0, 0, h * 0.5), base + (0, 0, h * 0.97)], [r * 0.085, r * 0.05, 0.01], 'bark', 8)
    B = []
    for k in range(tiers):
        f = k / (tiers - 1); z = z0 + (h - z0) * (f ** 0.92) * 0.97; R = r * (1 - f) ** 0.86 + 0.05 * r
        n = max(4, int(2 * math.pi * R / (r * 0.27) * dens ** 0.5) + 2)
        for a in (np.arange(n) + g.uniform(0, 1)) / n * 2 * math.pi + g.normal(0, 0.06, n):
            B.append((z + g.normal(0, 0.012 * h), a, R * g.uniform(0.86, 1.08), f))
    B = np.array(B); nb = len(B)
    dirh = np.stack([np.cos(B[:, 1]), np.sin(B[:, 1]), np.zeros(nb)], 1)
    ln = B[:, 2]; droop = (0.34 - 0.62 * B[:, 3])
    s = np.linspace(0, 1, 6)
    # spine: out and down, tip curling up a little
    spine = base + np.stack([np.zeros(nb), np.zeros(nb), B[:, 0]], 1)[:, None] + dirh[:, None] * (ln[:, None] * s)[..., None]
    spine[..., 2] += -(droop * ln)[:, None] * s + 0.16 * ln[:, None] * s ** 3 + 0.10 * ln[:, None] * (1 - s)
    side = np.stack([-dirh[:, 1], dirh[:, 0], np.zeros(nb)], 1); upv = np.array([0, 0, 1.0])
    wid = np.array([0.10, 0.30, 0.36, 0.30, 0.17, 0.0]); K = 8; an = np.arange(K) / K * 2 * math.pi
    sp = np.where(np.arange(K) % 2 == 0, 1.0, 0.62)
    scale = (0.42 * r / 1.1 + 0.33 * ln)[:, None, None] * 0.82
    jit = g.uniform(0.8, 1.2, (nb, 6, K))
    off = (side[:, None, None] * (np.cos(an) * sp)[None, None, :, None] + upv * (np.sin(an) * sp * 0.55)[None, None, :, None]) * (scale * wid[None, :, None] * jit)[..., None]
    back = dirh[:, None, None] * ((sp - 0.62) * 0.25)[None, None, :, None] * scale[..., None]
    P = spine[:, :, None] + off + back
    out = norm(P - (base + np.array([0, 0, 1.0]) * P[..., 2:3] * 0 + np.array([0, 0, 0])) * 1.0 + 0)
    ax = base.copy(); radial = P - ax; radial[..., 2] = 0
    N = norm(norm(radial) * 0.75 + norm(off + 1e-9) * 0.55 + np.array([0, 0, 0.42]))
    t = s[None, :, None]; shade = 0.20 + 0.80 * t ** 0.8
    cin, cout = np.array(lin('#0f3d1e')), np.array(lin('#3f8f4a'))
    C = (cin + (cout - cin) * shade[..., None]) * g.uniform(0.82, 1.18, (nb, 1, 1, 1)) * np.asarray(tint)
    if snow > 0:
        sn = np.clip((np.sin(an)[None, None, :] * 0.8 + 0.15 + 0.55 * t - (1 - snow) + g.normal(0, 0.16, (nb, 6, K))) * 3.2, 0, 1)
        C = C + (np.array(SNOW) * 0.95 - C) * sn[..., None]
    i = np.arange(nb * 6 * K).reshape(nb, 6, K); j = np.roll(i, -1, 2)
    T = np.concatenate([np.stack([i[:, :-1], j[:, :-1], j[:, 1:]], -1).reshape(-1, 3), np.stack([i[:, :-1], j[:, 1:], i[:, 1:]], -1).reshape(-1, 3)])
    m.add(P.reshape(-1, 3), N.reshape(-1, 3), T, 'needles', None, np.broadcast_to(C, P.shape).reshape(-1, 3))
    if needles:   # side sprigs give the feathered outline
        ns = 7
        ss = np.linspace(0.30, 0.97, ns); ia = np.interp(ss, s, np.arange(6)); i0 = ia.astype(int).clip(0, 4); fr = ia - i0
        c0 = spine[:, i0] * (1 - fr)[None, :, None] + spine[:, i0 + 1] * fr[None, :, None]
        w = np.interp(ss, s, wid)
        for sg in (-1, 1):
            d = norm(side * sg * 0.80 + dirh * 0.75 + np.array([0, 0, -0.10]))[:, None]
            L = (0.30 * r / 1.1 + 0.26 * ln)[:, None] * (0.45 + 0.9 * w / 0.36) * 0.62 * g.uniform(0.8, 1.2, (nb, ns))
            wd = dirh[:, None] * (0.050 * r + 0.018 * ln)[:, None, None]
            tip = c0 + d * L[..., None] + g.normal(0, 0.008 * r, c0.shape)
            Q = np.stack([c0 - wd, c0 + wd, tip, c0 + np.array([0, 0, 0.055 * r]) + d * L[..., None] * 0.25], 2)
            NN = np.broadcast_to(norm(dirh * 0.7 + np.array([0, 0, 0.55]))[:, None, None], Q.shape)
            cc = (cin + (cout - cin) * np.array([0.35, 0.35, 1.0, 0.7])[None, None, :, None]) * g.uniform(0.8, 1.2, (nb, ns, 1, 1)) * np.asarray(tint)
            if snow > 0:
                q = np.clip(np.array([0, 0, 0.55, 0.9]) * snow * 2.0 * g.uniform(0, 1.3, (nb, ns, 1)), 0, 1)[..., None]
                cc = cc + (np.array(SNOW) * 0.95 - cc) * q
            i = np.arange(nb * ns * 4).reshape(-1, 4)
            T = np.concatenate([i[:, [0, 3, 2]], i[:, [3, 1, 2]], i[:, [0, 2, 1]]])
            m.add(Q.reshape(-1, 3), NN.reshape(-1, 3), T, 'needles', None, np.broadcast_to(cc, Q.shape).reshape(-1, 3))
    tips = spine[:, 5] + np.array([0, 0, -0.01]); order = np.argsort(tips[:, 2])
    surf = spine[:, 4] + upv * (scale[:, 0] * 0.10)
    if lights:
        turns = 5.5 * (h / 3) ** 0.4; q = (np.arange(lights) + 0.5) / lights
        for k, f in enumerate(q):
            f2 = 1 - math.sqrt(1 - f * 0.96); z = z0 + (h - z0) * f2 * 0.98; a = 2 * math.pi * turns * f2 * 1.6 + seed; R = r * (1 - f2) ** 0.86 * 0.93 + 0.04 * r
            c = lcols[k % len(lcols)]; p = base + (R * math.cos(a), R * math.sin(a), z - droop.max() * 0.35 * R)
            m.bulb(p, c, bulb_r, power, reach, group, light=lightsrc, glow=-1 if glows is None else glows[k % len(glows)])
    if orn:
        idx = g.permutation(nb)[:orn]; cols = orn_cols or ['redm', 'goldm', 'greenm', 'silverm', 'red']
        for q, b in enumerate(idx):
            rr = orn_r * g.uniform(0.8, 1.15); p = tips[b] + dirh[b] * -0.05 * r + np.array([0, 0, -rr * 1.15])
            m.sphere(p, rr, cols[q % len(cols)], 18); m.tube([p + (0, 0, rr * 0.95), p + (0, 0, rr * 1.22)], rr * 0.2, 'goldm', 8, cap=False)
    if star:
        star5(m, base + (0, 0, h * 1.03 + 0.09 * r), 0.19 * r, 'star', glow=star_glow)
        if lightsrc:
            m.bulbs.append([*(base + (0, 0, h * 1.03 + 0.09 * r)), 3.2, *(np.array(lin('#ffcf60')) * power * 7), group])
    return tips[order], dirh[order]


def star5(m, c, r, mat, thick=0.35, glow=-1, face=(0, -1, 0), spin=0.0, k=5, inner=0.45):
    """A puffy star; its flat side faces `face`."""
    R = frame_from(face); P, T = [], []
    for i in range(2 * k):
        a = math.pi / 2 + spin + i * math.pi / k; q = r * (1 if i % 2 == 0 else inner)
        P.append((q * math.cos(a), q * math.sin(a), 0))
    for s in (1, -1):
        V = [(0, 0, s * r * thick)] + P; V = np.array(V) @ R.T + np.asarray(c)
        for i in range(2 * k):
            t = (0, 1 + i, 1 + (i + 1) % (2 * k)); t = t if s > 0 else t[::-1]
            m.add(V[list(t)], None, [(0, 1, 2)], mat, glow=glow)


def gift(m, c, size, box='red', rib='goldm', R=None, seg=0.12, bow=True, snowtop=0.0, seed=0, lid=True, bevel=0.012):
    """A wrapped present standing on c. size = (w, d, h)."""
    w, d, h = size; c = np.asarray(c, float); R = np.eye(3) if R is None else R; b = bevel
    T = lambda p: c + R @ np.asarray(p, float)
    m.box(T((0, 0, h / 2)), (w / 2, d / 2, h / 2), box, seg, R, faces='xXyYZ', bevel=b)
    lh = 0
    if lid:
        lh = 0.14 * h; m.box(T((0, 0, h - lh / 2 + 0.004)), (w / 2 + 0.018, d / 2 + 0.018, lh / 2 + 0.004), box, seg, R, bevel=b)
    rw = 0.075 * min(w, d) + 0.012; e = 0.024 if lid else 0.006
    m.box(T((0, 0, h / 2 + 0.004)), (rw, d / 2 + e, h / 2 + 0.008), rib, seg, R, faces='xXyYZ')
    m.box(T((0, 0, h / 2 + 0.004)), (w / 2 + e, rw, h / 2 + 0.0085), rib, seg, R, faces='xXyYZ')
    if bow:
        s = min(w, d) * 0.30
        for a in (0.6, 2.54, 3.75, 5.67):
            t = np.linspace(0, 2 * math.pi, 15); q = np.stack([s * (0.52 - 0.5 * np.cos(t)), s * 0.0 * t, s * 0.36 * np.sin(t) + s * 0.30], 1) @ rotz(a).T
            ribbon(m, [T(p + (0, 0, h + 0.01)) for p in q], rw * 0.95, rib, R @ rotz(a) @ np.array([0, 1.0, 0]))
        m.sphere(T((0, 0, h + s * 0.22)), s * 0.17, rib, 12)
    if snowtop > 0:
        mound(m, T((0, 0, h - 0.004)), w * 0.52, d * 0.52, snowtop, R, seed)


def ribbon(m, path, w, mat, across):
    P = np.asarray(path, float); a = norm(across) * w / 2; d = norm(np.gradient(P, axis=0)); N = norm(np.cross(d, a)); n = len(P)
    for s in (1, -1):
        V = np.stack([P - a, P + a], 1).reshape(-1, 3) + np.repeat(N, 2, 0) * 0.002 * s; T = []
        for i in range(n - 1):
            q = [(2 * i, 2 * i + 2, 2 * i + 3), (2 * i, 2 * i + 3, 2 * i + 1)]; T += q if s > 0 else [t[::-1] for t in q]
        m.add(V, np.repeat(N, 2, 0) * s, T, mat, None)


def mound(m, c, rx, ry, h, R=None, seed=0, mat='snowcap', n=22, power=3.2, drip=0.0):
    """A soft rounded snow cap with a superellipse outline, centre c at its base."""
    g = np.random.default_rng(seed + 5); a = np.linspace(0, 2 * math.pi, n * 2 + 1); q = np.linspace(0, 1, 9)
    se = (np.abs(np.cos(a)) ** power + np.abs(np.sin(a)) ** power) ** (-1 / power)
    wob = 1 + 0.045 * np.sin(3 * a + g.uniform(0, 6)) + 0.035 * np.sin(5 * a + g.uniform(0, 6))
    rr = np.sin(q * math.pi / 2)
    X = rx * se * wob * np.cos(a) * rr[:, None]; Y = ry * se * wob * np.sin(a) * rr[:, None]
    Z = h * np.cos(q * math.pi / 2)[:, None] ** 0.55 * (1 + 0.10 * np.sin(X / rx * 4 + g.uniform(0, 6)) * np.cos(Y / ry * 3)) + 0 * a
    if drip > 0:
        Z[-1] -= drip * (0.5 + 0.5 * np.sin(a * 7 + g.uniform(0, 6))) * (0.5 + 0.5 * np.sin(a * 3 + 1))
    P = np.stack([X, Y, Z], -1); i = np.arange(P.shape[0] * P.shape[1]).reshape(P.shape[:2])
    T = np.concatenate([np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:]], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 3)])
    m.add(P, None, T, mat, R=R, t=c)


def candy_cane(m, base, h=1.0, r=0.045, face=0.0, mat='candy', lean=0.0, hook=0.24, down=0.10):
    """Upright cane; its hook points along angle `face`."""
    t = np.linspace(0, math.pi, 15); hk = hook * h / 2
    z = np.linspace(0, h - hk, 12)
    P = np.concatenate([np.c_[np.zeros(12), np.zeros(12), z], np.c_[hk * (1 - np.cos(t[1:])), np.zeros(14), h - hk + hk * np.sin(t[1:])], [[2 * hk, 0, h - hk - down * h]]])
    P = P @ rotx(lean).T @ rotz(face).T + np.asarray(base, float)
    k = m.mnames[mat]; m.tube(P, r, mat, 14, uvs=(1.0, 0.055 / r))


def garland(m, pts, sag=0.25, n=14, r=0.012, cols=XLIGHTS, bulb_r=0.032, power=0.06, reach=1.6, group=0, glows=None, light=True, start=0, every=1, drop=1.0):
    """String lights sagging between the points of a polyline."""
    k = start; out = []
    for a, b in zip(pts[:-1], pts[1:]):
        a, b = np.asarray(a, float), np.asarray(b, float); t = np.linspace(0, 1, n + 1); P = a + (b - a) * t[:, None]; P[:, 2] -= sag * 4 * t * (1 - t)
        m.tube(P, r * 0.55, 'wire', 5, cap=False)
        for i in range(0, n, every):
            p = P[i] * 0.5 + P[i + 1] * 0.5 - np.array([0, 0, bulb_r * 1.3 * drop]); c = cols[k % len(cols)]
            m.bulb(p, c, bulb_r, power, reach, group, light=light, glow=-1 if glows is None else glows[k % len(glows)]); out.append(p); k += 1
    return out


def snowman(m, base, s=1.0, face=0.0, hat='dark', scarf='red', seed=0):
    b = np.asarray(base, float); Rz = rotz(face); T = lambda x, y, z: b + Rz @ (np.array([x, y, z]) * s)
    m.sphere(T(0, 0, 0.42), 0.48 * s, 'snow', 28, sc=(1, 1, 0.92)); m.sphere(T(0, 0, 1.05), 0.35 * s, 'snow', 26, sc=(1, 1, 0.94)); m.sphere(T(0, 0, 1.52), 0.25 * s, 'snow', 26)
    for a, z in ((-0.33, 1.60), (0.33, 1.60)):
        m.sphere(T(0.235 * math.cos(a), 0.235 * math.sin(a), z), 0.032 * s, 'coal', 10)
    for a in np.linspace(-0.62, 0.62, 7):
        m.sphere(T(0.245 * math.cos(a), 0.245 * math.sin(a) * 0.95, 1.445 - 0.055 * math.cos(a * 2.4)), 0.018 * s, 'coal', 8)
    for z in (0.92, 1.06, 1.20):
        m.sphere(T(0.348 - (z - 1.06) ** 2 * 1.4, 0, z), 0.030 * s, 'coal', 10)
    m.tube([T(0.22, 0, 1.53), T(0.46, 0, 1.51)], [0.042 * s, 0.006 * s], 'carrot', 10)
    a = np.linspace(0, 2 * math.pi, 25); m.tube([T(0.235 * math.cos(q), 0.235 * math.sin(q), 1.30 + 0.012 * math.sin(3 * q)) for q in a], 0.058 * s, scarf, 10, closed=True, cap=False)
    m.tube([T(0.23, 0.10, 1.28), T(0.35, 0.13, 1.10), T(0.375, 0.13, 0.93)], [0.05 * s, 0.055 * s, 0.05 * s], scarf, 8)
    m.lathe([(a * s, b_ * s) for a, b_ in ((0, 0), (0.30, 0), (0.30, 0.03), (0.19, 0.035), (0.18, 0.30), (0, 0.30))], hat, 28, T(0, 0, 1.71), smooth=False)
    s2 = s; m.lathe([(0.193 * s, 0.045 * s), (0.193 * s, 0.10 * s)], 'red' if hat == 'dark' else 'white', 28, T(0, 0, 1.71))
    for sg in (-1, 1):
        m.tube([T(0.02, sg * 0.30, 1.12), T(0.10, sg * 0.62, 1.32), T(0.12, sg * 0.80, 1.36)], [0.02 * s, 0.016 * s, 0.010 * s], 'bark', 6)
        m.tube([T(0.10, sg * 0.62, 1.32), T(0.17, sg * 0.70, 1.47)], [0.012 * s, 0.008 * s], 'bark', 6)


def cabin(m, c, w=3.0, d=2.6, h=1.8, face=0.0, wall='wood', seed=0, roof_snow=0.22, group=0, chimney=True, lights=True, trim='white', door='red'):
    """A snowy cottage with lit windows; its front looks along angle `face` (0 = +x)."""
    c = np.asarray(c, float); R = rotz(face); T = lambda x, y, z: c + R @ np.array([x, y, z], float); rh = w * 0.42; ov = 0.28
    m.box(T(0, 0, h / 2), (d / 2, w / 2, h / 2), wall, 0.3, R, faces='xXyY')
    for sx in (-1, 1):       # gables
        tri = [T(sx * d / 2, -w / 2, h), T(sx * d / 2, w / 2, h), T(sx * d / 2, 0, h + rh)]
        m.add(tri if sx > 0 else tri[::-1], None, [(0, 1, 2)], wall, [(-w / 2, h), (w / 2, h), (0, h + rh)] if sx > 0 else [(0, h + rh), (w / 2, h), (-w / 2, h)])
    sl = math.hypot(w / 2 + ov, rh * (w / 2 + ov) / (w / 2)); th = roof_snow
    for sy in (-1, 1):
        e = np.array([0, sy * (w / 2 + ov), -rh * (w / 2 + ov) / (w / 2)]); mid = np.array([0, 0, h + rh]) + e / 2
        n = norm(np.cross([1, 0, 0], e)) * (1 if sy > 0 else -1); n = n if n[2] > 0 else -n
        RR = R @ np.stack([[1, 0, 0], norm(e), n], 1)
        if np.linalg.det(RR) < 0:
            RR[:, 0] *= -1
        m.box(c + R @ (mid + n * 0.04), (d / 2 + ov, sl / 2, 0.04), 'wood', 0.4, RR)
        m.box(c + R @ (mid + n * (0.08 + th / 2)), (d / 2 + ov + 0.05, sl / 2 + 0.06, th / 2), 'snow', 0.25, RR, bevel=min(0.09, th * 0.45))
    m.box(T(d / 2 + 0.02, 0, 0.62), (0.03, 0.36, 0.62), door, 0.3, R); m.sphere(T(d / 2 + 0.07, 0.24, 0.62), 0.035, 'goldm', 10)
    wreath(m, T(d / 2 + 0.07, 0, 0.92), 0.17, face)
    for y in (-w * 0.32, w * 0.32):
        m.box(T(d / 2 + 0.012, y, 0.98), (0.012, 0.27, 0.30), 'warmwin', 0.3, R, faces='X')
        for q in ((0, 0.30), (0, -0.30)):
            m.box(T(d / 2 + 0.03, y, 0.98 + q[1]), (0.03, 0.31, 0.03), trim, 0.3, R)
        for q in (-0.28, 0, 0.28):
            m.box(T(d / 2 + 0.03, y + q, 0.98), (0.025, 0.02, 0.30), trim, 0.3, R)
        m.box(T(d / 2 + 0.03, y, 0.98), (0.025, 0.28, 0.016), trim, 0.3, R)
        mound(m, T(d / 2 + 0.05, y, 0.70), 0.07, 0.33, 0.055, R, seed)
    m.box(T(d / 2 + 0.01, 0, h + rh * 0.42), (0.01, 0.17, 0.17), 'warmwin', 0.2, R, faces='X')
    for q in (-0.18, 0, 0.18):
        m.box(T(d / 2 + 0.025, q, h + rh * 0.42), (0.02, 0.018, 0.19), trim, 0.3, R); m.box(T(d / 2 + 0.025, 0, h + rh * 0.42 + q), (0.02, 0.19, 0.018), trim, 0.3, R)
    if chimney:
        m.box(T(-d * 0.18, w * 0.24, h + rh * 0.95), (0.2, 0.2, 0.55), 'brick' if 'brick' in m.mnames else wall, 0.3, R); mound(m, T(-d * 0.18, w * 0.24, h + rh * 0.95 + 0.55), 0.25, 0.25, 0.13, R, seed)
    if lights:
        x = d / 2 + ov + 0.06; z = lambda y: h + rh - abs(y) * rh / (w / 2) - 0.02
        ys = np.linspace(-(w / 2 + ov), w / 2 + ov, 17)
        for k, y in enumerate(ys):
            m.bulb(T(x, y, z(y) - 0.04), XLIGHTS[k % 4], 0.034, 0.08, 1.8, group)
    m.bulbs.append([*T(d / 2 + 0.7, 0, 1.0), 4.0, 0.9, 0.5, 0.2, group])


def wreath(m, c, r, face=0.0, seed=3, bow=True, n=46, lights=0):
    """A fir wreath whose front looks along angle `face`."""
    g = np.random.default_rng(seed); R = rotz(face) @ roty(math.pi / 2); c = np.asarray(c, float)
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    for k in range(3):
        for q in a + g.uniform(0, 1):
            d = np.array([math.cos(q), math.sin(q), 0]); t = np.array([-math.sin(q), math.cos(q), 0])
            p = d * r * (1 + g.normal(0, 0.05)); e = p + (t * 0.55 + d * (k - 1) * 0.42 + np.array([0, 0, 0.25 * (k == 1)])) * r * 0.42
            cc = np.array(lin('#1f6b32')) * g.uniform(0.6, 1.5)
            m.tube([c + R @ p, c + R @ ((p + e) / 2 + (0, 0, 0.05 * r)), c + R @ e], [r * 0.10, r * 0.085, 0.002], 'vcmatte', 5, vc=cc, cap=False)
    for q in np.linspace(0, 2 * math.pi, 9, endpoint=False) + 0.35:
        m.sphere(c + R @ np.array([r * math.cos(q), r * math.sin(q), r * 0.16]), r * 0.085, 'redm', 12)
    if lights:
        for k, q in enumerate(np.linspace(0, 2 * math.pi, lights, endpoint=False)):
            m.bulb(c + R @ np.array([r * 1.12 * math.cos(q), r * 1.12 * math.sin(q), r * 0.18]), XLIGHTS[k % 4], r * 0.045, 0.03, 1.0)
    if bow:
        b = np.array([0, 0, r * 0.2]) + np.array([r * 0.98, 0, 0])     # local x points down after the turn
        for sg in (-1, 1):
            m.sphere(c + R @ (b + np.array([0, sg * r * 0.22, 0])), r * 0.2, 'red', 14, sc=(0.62, 1.1, 0.5), R=R)
            m.tube([c + R @ b, c + R @ (b + np.array([r * 0.42, sg * r * 0.2, 0]))], [r * 0.05, r * 0.085], 'red', 6)
        m.sphere(c + R @ b, r * 0.09, 'red', 12)


# ------------------------------------------------------------------ job
class Job:
    """One shot: a mesh, marbles, cameras and light tracks, written to a folder for xr."""
    def __init__(self, path, mesh, F, fps=30):
        self.path, self.m, self.F, self.fps = path, mesh, F, fps
        self.meta = dict(groups=1, bake=(32, 160, 2), bulbk=1.0, key=(0.3, -0.5, 0.8), keycol=(0, 0, 0), keytan=0.08, hl=1.6, sky0=(0.02, 0.03, 0.06), sky1=(0.05, 0.07, 0.12))
        self.cam = np.zeros((F, 16), np.float32); self.cam[:, 8] = 1; self.cam[:, 10] = 1; self.cam[:, 11] = 1; self.cam[:, 12] = 0.28; self.cam[:, 14] = 1; self.cam[:, 15] = 1
        self.cam[:, 13] = np.arange(F) / fps
        self.arr = {}

    def camera(self, pos, look, fov=45, up=(0, 0, 1), exposure=None):
        """pos, look: (F,3) or a point; fov is the vertical angle in degrees."""
        p = np.broadcast_to(np.asarray(pos, float), (self.F, 3)); l = np.broadcast_to(np.asarray(look, float), (self.F, 3))
        self.cam[:, 0:3] = p; self.cam[:, 3:6] = norm(l - p); self.cam[:, 6:9] = up; self.cam[:, 9] = np.tan(np.radians(np.asarray(fov, float)) / 2)
        if exposure is not None:
            self.cam[:, 10] = exposure

    def marbles(self, pos, stat, quat=None):
        """pos (F,M,3) with NaN for hidden; stat (M,10): r, rgb, rgb2, metal, pattern, emission."""
        self.arr['mp.f32'] = np.asarray(pos, np.float32); self.arr['ms.f32'] = np.asarray(stat, np.float32)
        if quat is not None:
            self.arr['mq.i16'] = quat if quat.dtype == np.int16 else (np.clip(quat, -1, 1) * 32767).astype(np.int16)

    def write(self):
        os.makedirs(self.path, exist_ok=True); p = self.m.pack(); mt = dict(self.meta); mt['nsV'], mt['nsT'] = p['nsV'], p['nsT']
        w = lambda n, a: np.ascontiguousarray(a).tofile(os.path.join(self.path, n))
        w('V.f32', p['V']); w('N.f32', p['N']); w('UV.f32', p['UV']); w('VC.f32', p['VC']); w('T.i32', p['T']); w('TM.i32', p['TM']); w('TG.i32', p['TG']); w('DO.i32', p['DO'])
        mats = np.array(self.m.mats, np.float32); w('mats.f32', mats); w('bulbs.f32', np.array(self.m.bulbs, np.float32).reshape(-1, 8)); w('sprites.f32', np.array(self.m.sprites, np.float32).reshape(-1, 8))
        w('cams.f32', self.cam.astype(np.float32))
        for k in ('mp.f32', 'mq.i16', 'ms.f32', 'gains.f32', 'glow.f32', 'pl.f32', 'DX.f32', 'poff.i32', 'pdat.f32', 'tex.f32', 'focus.f32'):
            q = os.path.join(self.path, k)
            if k in self.arr:
                w(k, self.arr[k])
            elif os.path.exists(q):
                os.remove(q)
        if self.m.nglow and 'glow.f32' not in self.arr:
            w('glow.f32', np.ones((self.F, self.m.nglow), np.float32))
        with open(os.path.join(self.path, 'meta.txt'), 'w') as f:
            for k, v in mt.items():
                f.write(k + ' ' + ' '.join(repr(float(x)) for x in np.atleast_1d(v)) + '\n')
        h = hashlib.sha256()
        for a in (p['V'], p['N'], p['VC'], p['T'], p['TM'], mats, np.array(self.m.bulbs, np.float32)):
            h.update(np.ascontiguousarray(a).tobytes())
        h.update(json.dumps([[k, np.atleast_1d(mt.get(k, 0)).tolist()] for k in ('groups', 'bake', 'bulbk', 'key', 'keycol', 'keytan', 'sky0', 'sky1', 'skymode', 'aurora', 'moon', 'bakesmooth', 'bakever')]).encode())
        self.sha = h.hexdigest(); s = os.path.join(self.path, 'bake.sha')
        if not (os.path.exists(s) and open(s).read() == self.sha and os.path.exists(os.path.join(self.path, 'bake.bin'))):
            subprocess.run([XR, self.path, 'bake'], check=True); open(s, 'w').write(self.sha)

    def still(self, f, W=1080, H=1920, aa=4, out=None):
        import cv2
        o = subprocess.run([XR, self.path, 'render', str(f), str(f + 1), '1', str(W), str(H), str(aa)], stdout=subprocess.PIPE, check=True, env=dict(os.environ, XV='1')).stdout
        im = np.frombuffer(o, np.uint8).reshape(H, W, 3)[..., ::-1]
        if out:
            cv2.imwrite(out, im)
        return im

    def stills(self, frames, out, W=540, H=960, aa=3, cols=4):
        import cv2
        ims = [self.still(int(f), W, H, aa) for f in frames]; rows = [np.concatenate((ims[i:i + cols] + [np.zeros_like(ims[0])] * cols)[:cols], 1) for i in range(0, len(ims), cols)]
        cv2.imwrite(out, np.concatenate(rows, 0))

    def video(self, out, W=1080, H=1920, aa=4, step=1, crf=17, preset='veryfast', chunk=90, a=0, b=None):
        """Renders in resumable chunks, then joins them without re-encoding."""
        b = self.F if b is None else b; d = os.path.join(self.path, f'ch_{W}_{step}'); os.makedirs(d, exist_ok=True); parts = []
        for c in range(a, b, chunk * step):
            p = os.path.join(d, f'{c:06d}.mp4'); parts.append(p)
            if os.path.exists(p):
                continue
            e = min(b, c + chunk * step); tmp = p[:-4] + '.tmp.mp4'
            r = subprocess.Popen([XR, self.path, 'render', str(c), str(e), str(step), str(W), str(H), str(aa)], stdout=subprocess.PIPE)
            q = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(self.fps // step), '-i', '-', '-c:v', 'libx264', '-crf', str(crf), '-preset', preset,
                                '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-threads', '2', tmp], stdin=r.stdout)
            r.stdout.close()
            if r.wait() != 0 or q.returncode != 0:
                raise SystemExit(f'chunk {c} failed')
            os.rename(tmp, p); print('chunk', c, flush=True)
        lst = os.path.join(d, 'list.txt'); open(lst, 'w').write(''.join(f"file '{p}'\n" for p in parts))
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', out], check=True)
        return out
