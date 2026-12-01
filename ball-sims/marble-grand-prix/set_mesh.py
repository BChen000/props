"""The Pop Valley Circuit as a triangle mesh for gptrace (the kit's meshtrace with sub-pixel AA and no-shadow walls),
set in the Marble Pop girl's purple bedroom.

build(gate=True) -> (Mesh, texture quads). Object ids are listed in OID; textured quads (billboards, poster,
window) are painted onto the G-buffer afterwards by textures.py.
"""
import math
import struct

import numpy as np

import track as T

R = 1.0


def srgb2lin(c):
    c = np.asarray(c, dtype=np.float64) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


OID = dict(floor=0, road=1, kerb=2, wall=3, cap=4, under=5, pillar=6, tube_glass=7, tube_metal=8, gantry=9,
           lamp0=10, lamp1=11, lamp2=12, lamp3=13, lamp4=14, finish=15, gate=16, paint=17, kerb_w=18, cap_w=19, cap_d=26, finish_w=27, jar_marble2=28,
           board0=20, board1=21, board2=22, board3=23, board4=24, board5=25,
           room=30, base=31, wframe=32, window=33, poster=34, shelf=35, books=36, jar_glass=37, jar_lid=38,
           jar_marble=39, plant=40, ring0=60, ring1=61, ring2=62, ring3=63, ring4=64, ring5=65, banner=70)

ROAD_COL = (78, 72, 96)
WALL_COL = (236, 232, 240)
CAP_RED = (222, 46, 64)
KERB_RED = (226, 44, 60)
KERB_WHITE = (240, 238, 244)
UNDER_COL = (46, 44, 58)
PILLAR_COL = (40, 38, 52)
PILLAR_ACC = (232, 52, 70)
ROOM_COL = (82, 58, 136)
BASE_COL = (236, 230, 244)
GANTRY_COL = (34, 32, 44)

ROOM_X = (-175.0, 235.0)
ROOM_Z = (-215.0, 175.0)
ROOM_H = 270.0

TUBE_R = 1.65


class Mesh:
    def __init__(self):
        self.mats = []
        self.tris = []
        self._mi = {}

    def mat(self, alb_srgb, gloss, rough, oid, glass=0.0, lin=None):
        key = (tuple(np.round(alb_srgb, 3)) if lin is None else ("lin",) + tuple(np.round(lin, 5)), gloss, rough,
               oid, glass)
        if key in self._mi:
            return self._mi[key]
        alb = srgb2lin(alb_srgb) if lin is None else np.asarray(lin, float)
        self.mats.append((*map(float, alb), float(gloss), float(rough), float(oid), float(glass)))
        self._mi[key] = len(self.mats) - 1
        return self._mi[key]

    def tri(self, a, b, c, na, nb, nc, m):
        self.tris.append((*a, *b, *c, *na, *nb, *nc, float(m)))

    def quad(self, a, b, c, d, na, nb, nc, nd, m):
        self.tri(a, b, c, na, nb, nc, m)
        self.tri(a, c, d, na, nc, nd, m)

    def flatquad(self, a, b, c, d, m):
        n = np.cross(np.subtract(b, a), np.subtract(c, a))
        n = n / (np.linalg.norm(n) + 1e-12)
        self.quad(a, b, c, d, n, n, n, n, m)

    def box(self, center, axes, half, m):
        c = np.asarray(center, float)
        ax = [np.asarray(a, float) for a in axes]
        hx, hy, hz = half
        cs = {}
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    cs[(sx, sy, sz)] = c + sx * hx * ax[0] + sy * hy * ax[1] + sz * hz * ax[2]
        faces = [((1, -1, -1), (1, 1, -1), (1, 1, 1), (1, -1, 1)), ((-1, -1, 1), (-1, 1, 1), (-1, 1, -1), (-1, -1, -1)),
                 ((-1, 1, -1), (-1, 1, 1), (1, 1, 1), (1, 1, -1)), ((-1, -1, 1), (-1, -1, -1), (1, -1, -1), (1, -1, 1)),
                 ((-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)), ((1, -1, -1), (-1, -1, -1), (-1, 1, -1), (1, 1, -1))]
        for f in faces:
            self.flatquad(*[cs[k] for k in f], m)

    def abox(self, mn, mx, m):
        mn, mx = np.asarray(mn, float), np.asarray(mx, float)
        self.box((mn + mx) / 2, ((1, 0, 0), (0, 1, 0), (0, 0, 1)), (mx - mn) / 2, m)

    def cylinder(self, base, axis, r, h, m, n=20, caps=True, a0=0.0, a1=2 * math.pi, r_top=None):
        base = np.asarray(base, float)
        ax = np.asarray(axis, float)
        ax = ax / np.linalg.norm(ax)
        t = np.array([1.0, 0, 0]) if abs(ax[0]) < 0.9 else np.array([0, 0, 1.0])
        u = np.cross(ax, t)
        u /= np.linalg.norm(u)
        v = np.cross(ax, u)
        rt = r if r_top is None else r_top
        for i in range(n):
            th0 = a0 + (a1 - a0) * i / n
            th1 = a0 + (a1 - a0) * (i + 1) / n
            d0 = math.cos(th0) * u + math.sin(th0) * v
            d1 = math.cos(th1) * u + math.sin(th1) * v
            p0, p1 = base + r * d0, base + r * d1
            q0, q1 = base + ax * h + rt * d0, base + ax * h + rt * d1
            self.quad(p0, p1, q1, q0, d0, d1, d1, d0, m)
            if caps:
                self.tri(base + ax * h, q0, q1, ax, ax, ax, m)
                self.tri(base, p1, p0, -ax, -ax, -ax, m)

    def sphere(self, c, r, m, nu=12, nv=8, scale=(1, 1, 1)):
        c = np.asarray(c, float)
        sc = np.asarray(scale, float)
        for i in range(nv):
            v0 = math.pi * i / nv
            v1 = math.pi * (i + 1) / nv
            for j in range(nu):
                u0 = 2 * math.pi * j / nu
                u1 = 2 * math.pi * (j + 1) / nu
                pts = []
                for (uu, vv) in ((u0, v0), (u1, v0), (u1, v1), (u0, v1)):
                    n = np.array([math.sin(vv) * math.cos(uu), math.cos(vv), math.sin(vv) * math.sin(uu)])
                    pts.append((c + r * n * sc, n / sc / np.linalg.norm(n / sc)))
                (a, na), (b, nb), (cc, nc), (d, nd) = pts
                self.quad(a, b, cc, d, na, nb, nc, nd, m)

    def torus(self, c, axis, R_, r, m, nu=32, nv=10):
        c = np.asarray(c, float)
        ax = np.asarray(axis, float)
        ax /= np.linalg.norm(ax)
        t = np.array([1.0, 0, 0]) if abs(ax[0]) < 0.9 else np.array([0, 0, 1.0])
        u = np.cross(ax, t)
        u /= np.linalg.norm(u)
        v = np.cross(ax, u)

        def P(a, b):
            ring = math.cos(a) * u + math.sin(a) * v
            n = math.cos(b) * ring + math.sin(b) * ax
            return c + R_ * ring + r * n, n
        for i in range(nu):
            for j in range(nv):
                a0, a1 = 2 * math.pi * i / nu, 2 * math.pi * (i + 1) / nu
                b0, b1 = 2 * math.pi * j / nv, 2 * math.pi * (j + 1) / nv
                (p00, n00), (p10, n10), (p11, n11), (p01, n01) = P(a0, b0), P(a1, b0), P(a1, b1), P(a0, b1)
                self.quad(p00, p10, p11, p01, n00, n10, n11, n01, m)

    def write(self, path):
        with open(path, "wb") as f:
            f.write(struct.pack("ii", len(self.tris), len(self.mats)))
            f.write(np.array(self.mats, np.float32).tobytes())
            f.write(np.array(self.tris, np.float32).tobytes())


def half_width(s):
    taper = np.clip((T.LENGTH - 4.0 - s) / 10.0, 0, 1)
    return np.maximum(T.D_MAX * taper + R + 0.15, 1.22)


def road_frame(i):
    return T.CEN[i], T.LAT[i], T.UP[i], T.TAN[i]


TEXQUADS = []        # (name, oid, p0, p1, p2, p3): p0 bottom-left, p1 bottom-right, p2 top-right, p3 top-left


def build_track(M, gate=True):
    m_road = M.mat(ROAD_COL, 0.25, 0.45, OID["road"])
    m_kr = M.mat(KERB_RED, 0.35, 0.35, OID["kerb"])
    m_kw = M.mat(KERB_WHITE, 0.35, 0.35, OID["kerb_w"])
    m_wall = M.mat(WALL_COL, 0.3, 0.35, OID["wall"])
    m_capr = M.mat(CAP_RED, 0.4, 0.3, OID["cap"])
    m_capw = M.mat(WALL_COL, 0.4, 0.3, OID["cap_w"])
    m_capd = M.mat((60, 58, 74), 0.3, 0.4, OID["cap_d"])
    m_under = M.mat(UNDER_COL, 0.1, 0.6, OID["under"])
    s_all = T.S
    s0 = 1.9
    s1 = T.LENGTH - 1.75
    idxs = [i for i in range(0, T.N, 2) if s0 <= s_all[i] <= s1]
    curve = np.abs(T.KAPPA) > 0.018
    from scipy.ndimage import maximum_filter1d
    curve = maximum_filter1d(curve.astype(int), size=int(3.0 / T.DS)) > 0
    KW = 0.85

    def P(i, d, h):
        return T.CEN[i] + d * T.LAT[i] + h * T.UP[i]

    for a, b in zip(idxs[:-1], idxs[1:]):
        sm = 0.5 * (s_all[a] + s_all[b])
        hwa, hwb = half_width(s_all[a]), half_width(s_all[b])
        ua, ub = T.UP[a], T.UP[b]
        la, lb = T.LAT[a], T.LAT[b]
        stripe = int(math.floor(sm / 1.25)) % 2
        is_c = curve[(a + b) // 2]
        km = (m_kr if stripe == 0 else m_kw) if is_c else m_road
        # road top: kerb, centre, kerb
        for (da0, da1, db0, db1, mm) in ((-hwa, -hwa + KW, -hwb, -hwb + KW, km),
                                         (-hwa + KW, hwa - KW, -hwb + KW, hwb - KW, m_road),
                                         (hwa - KW, hwa, hwb - KW, hwb, km)):
            M.quad(P(a, da0, 0), P(b, db0, 0), P(b, db1, 0), P(a, da1, 0), ua, ub, ub, ua, mm)
        capm = (m_capr if stripe == 0 else m_capw) if is_c else m_capd
        for sg in (-1, 1):
            # inner wall face
            M.quad(P(a, sg * hwa, 0), P(b, sg * hwb, 0), P(b, sg * hwb, T.WALL_H), P(a, sg * hwa, T.WALL_H),
                   -sg * la, -sg * lb, -sg * lb, -sg * la, m_wall)
            # cap
            M.quad(P(a, sg * hwa, T.WALL_H), P(b, sg * hwb, T.WALL_H), P(b, sg * (hwb + T.WALL_T), T.WALL_H),
                   P(a, sg * (hwa + T.WALL_T), T.WALL_H), ua, ub, ub, ua, capm)
            # outer face
            M.quad(P(a, sg * (hwa + T.WALL_T), T.WALL_H), P(b, sg * (hwb + T.WALL_T), T.WALL_H),
                   P(b, sg * (hwb + T.WALL_T), -T.ROAD_T), P(a, sg * (hwa + T.WALL_T), -T.ROAD_T),
                   sg * la, sg * lb, sg * lb, sg * la, m_wall)
        # underside
        M.quad(P(a, -hwa - T.WALL_T, -T.ROAD_T), P(b, -hwb - T.WALL_T, -T.ROAD_T), P(b, hwb + T.WALL_T, -T.ROAD_T),
               P(a, hwa + T.WALL_T, -T.ROAD_T), -ua, -ub, -ub, -ua, m_under)
    # end caps of the road slab
    for i, sg in ((idxs[0], -1), (idxs[-1], 1)):
        hw = half_width(s_all[i]) + T.WALL_T
        M.flatquad(P(i, -hw, -T.ROAD_T), P(i, hw, -T.ROAD_T), P(i, hw, T.WALL_H), P(i, -hw, T.WALL_H), m_under)
    return idxs


def build_paint(M, gate=True):
    """Grid slots, the finish line chequers, the start gate, the start-light gantry and the finish arch."""
    m_paint = M.mat((244, 244, 248), 0.3, 0.35, OID["paint"])
    m_blk = M.mat((24, 24, 30), 0.3, 0.35, OID["finish"])
    m_wht = M.mat((244, 244, 248), 0.3, 0.35, OID["finish_w"])
    m_gan = M.mat(GANTRY_COL, 0.5, 0.3, OID["gantry"])
    m_gate = M.mat((250, 210, 40), 0.5, 0.3, OID["gate"])
    m_ban = M.mat((246, 246, 250), 0.2, 0.5, OID["banner"])

    def P(s, d, h):
        return T.point(np.array(s), np.array(d), np.array(h))

    eps = 0.012
    import sim
    s0g, d0g = sim.grid_slots(16)
    for k in range(16):
        s, d = s0g[k], d0g[k]
        sf = s + 1.02
        # bracket: line across in front and short side tick
        M.flatquad(P(sf - 0.09, d - 0.95, eps), P(sf - 0.09, d + 0.95, eps), P(sf + 0.09, d + 0.95, eps),
                   P(sf + 0.09, d - 0.95, eps), m_paint)
        sd = d + 0.95 * (1 if d > 0 else -1)
        M.flatquad(P(sf - 1.4, sd - 0.09, eps), P(sf - 1.4, sd + 0.09, eps), P(sf + 0.09, sd + 0.09, eps),
                   P(sf + 0.09, sd - 0.09, eps), m_paint)
    # finish chequers: 2 rows x 8 squares
    fs = T.FINISH_S
    hw = T.HALF_W
    nsq = 8
    w = 2 * hw / nsq
    for row in range(2):
        for c in range(nsq):
            mm = m_blk if (row + c) % 2 == 0 else m_wht
            sa, sb = fs - 0.45 + row * 0.45, fs + row * 0.45
            da, db = -hw + c * w, -hw + (c + 1) * w
            M.flatquad(P(sa, da, eps), P(sa, db, eps), P(sb, db, eps), P(sb, da, eps), mm)
    # start gate (a yellow bar in front of the front row), dropped at lights out
    gs = sim.grid_slots(1)[0][0] + 1.12
    if gate:
        c = P(gs + 0.2, 0.0, 0.75)
        tan = T.interp(T.TAN, gs)
        lat = T.interp(T.LAT, gs)
        up = T.interp(T.UP, gs)
        M.box(c, (lat, up, tan), (T.HALF_W, 0.2, 0.2), m_gate)
    # start-light gantry across the grid
    gx = gs + 2.4
    lat = T.interp(T.LAT, gx)
    up = T.interp(T.UP, gx)
    tan = T.interp(T.TAN, gx)
    for sg in (-1, 1):
        base = P(gx, sg * (T.HALF_W + T.WALL_T + 0.6), -T.ROAD_T)
        M.box(base + up * 4.1, (lat, up, tan), (0.35, 4.6, 0.35), m_gan)
    beam_c = P(gx, 0.0, 8.4)
    M.box(beam_c, (lat, up, tan), (T.HALF_W + T.WALL_T + 0.95, 0.55, 0.45), m_gan)
    for k in range(5):
        dk = (k - 2) * 1.35
        pc = P(gx, dk, 7.25)
        M.box(pc, (lat, up, tan), (0.55, 0.62, 0.42), m_gan)
        lamp = M.mat((60, 20, 26), 0.6, 0.2, OID[f"lamp{k}"])
        M.sphere(pc - tan * 0.38 + up * 0.0, 0.42, lamp, nu=14, nv=8, scale=(1, 1, 0.5))
    # finish arch over Summit Hill with a chequered banner
    lat = T.interp(T.LAT, fs)
    up = T.interp(T.UP, fs)
    tan = T.interp(T.TAN, fs)
    for sg in (-1, 1):
        base = P(fs, sg * (T.HALF_W + T.WALL_T + 0.7), -T.ROAD_T)
        M.box(base + up * 4.6, (lat, up, tan), (0.4, 5.1, 0.4), m_gan)
    M.box(P(fs, 0.0, 9.6), (lat, up, tan), (T.HALF_W + T.WALL_T + 1.1, 0.5, 0.4), m_gan)
    n = 12
    for r_ in range(2):
        for c in range(n):
            mm = m_blk if (r_ + c) % 2 == 0 else m_ban
            dd = -(T.HALF_W + 0.6) + (c + 0.5) * (2 * (T.HALF_W + 0.6) / n)
            hh = 8.05 - r_ * 0.75
            M.box(P(fs, dd, hh) - tan * 0.42, (lat, up, tan), (T.HALF_W / n * 1.1 + 0.01, 0.375, 0.04), mm)
    return gs


def build_supports(M, idxs):
    m_p = M.mat(PILLAR_COL, 0.45, 0.3, OID["pillar"])
    m_acc = M.mat(PILLAR_ACC, 0.5, 0.3, OID["pillar"])
    s_all = T.S
    xz = T.CEN[:, [0, 2]]
    ys = T.CEN[:, 1]
    cork = np.array([sec == "corkscrew" for sec in T.SEC])
    placed = []
    step = 15.0
    s = 6.0
    while s < T.LENGTH - 6:
        i = int(s / T.DS)
        if cork[i]:
            s += step
            continue
        p = T.CEN[i]
        top = p[1] - T.ROAD_T + 0.02
        if top < 1.0:
            s += step
            continue
        far = np.abs(s_all - s) > 12
        hd = np.linalg.norm(xz - p[[0, 2]], axis=1)
        blocked = far & (hd < T.HALF_W + T.WALL_T + 1.6) & (ys < p[1])
        if blocked.any():
            s += 4.0
            continue
        M.cylinder((p[0], 0.0, p[2]), (0, 1, 0), 0.62, top, m_p, n=14)
        M.cylinder((p[0], 0.0, p[2]), (0, 1, 0), 1.25, 0.35, m_p, n=16)
        # cross bar under the road and red connector hubs
        lat = T.LAT[i]
        up = T.UP[i]
        tan = T.TAN[i]
        M.box(p - up * (T.ROAD_T + 0.3), (lat, up, tan), (T.HALF_W + 0.2, 0.28, 0.32), m_p)
        if top > 6:
            M.sphere((p[0], top - 0.9, p[2]), 0.78, m_acc, nu=12, nv=8)
            if top > 16:
                M.sphere((p[0], top * 0.5, p[2]), 0.78, m_acc, nu=12, nv=8)
        placed.append(s)
        s += step
    # corkscrew: a central column with radial arms
    ci = np.nonzero(cork)[0]
    c = T.CEN[ci][:, [0, 2]].mean(0)
    ytop = T.CEN[ci, 1].max()
    M.cylinder((c[0], 0.0, c[1]), (0, 1, 0), 1.6, ytop + 1.5, m_p, n=24)
    M.sphere((c[0], ytop + 1.6, c[1]), 1.9, m_acc, nu=16, nv=10)
    for k in range(0, len(ci), int(9.0 / T.DS)):
        i = ci[k]
        p = T.CEN[i]
        dvec = np.array([p[0] - c[0], 0.0, p[2] - c[1]])
        L = np.linalg.norm(dvec)
        dvec /= L
        y = p[1] - T.ROAD_T - 0.35
        a = np.array([c[0], y, c[1]])
        b = np.array([p[0], y, p[2]])
        M.box((a + b) / 2, (dvec, (0, 1, 0), np.cross(dvec, (0, 1, 0))), (L / 2, 0.3, 0.32), m_p)
        M.sphere(a + dvec * 1.6, 0.6, m_acc, nu=10, nv=6)
    return placed


def build_tube(M):
    m_glass = M.mat((220, 235, 255), 0.0, 0.05, OID["tube_glass"], glass=1.0)
    m_met = M.mat((52, 48, 66), 0.6, 0.25, OID["tube_metal"])
    m_red = M.mat(CAP_RED, 0.5, 0.25, OID["tube_metal"])
    cx, cz = T.LIFT_XZ
    # openings: where the chute enters (bottom) and leaves (top)
    tin = T.TAN[-1]
    tout = T.TAN[0]
    ang_in = math.atan2(-tin[2], -tin[0])     # direction from tube centre toward the incoming chute
    ang_out = math.atan2(tout[2], tout[0])
    n = 40
    ytop = T.LIFT_TOP + 3.2
    ybot = 0.0
    hs = [ybot, T.LIFT_BOT + 3.0, T.LIFT_TOP - 0.6, ytop]
    for k in range(n):
        a0 = 2 * math.pi * k / n
        a1 = 2 * math.pi * (k + 1) / n
        am = 0.5 * (a0 + a1)
        d0 = np.array([math.cos(a0), 0, math.sin(a0)])
        d1 = np.array([math.cos(a1), 0, math.sin(a1)])
        for (ya, yb) in zip(hs[:-1], hs[1:]):
            if ya == ybot and abs((am - ang_in + math.pi) % (2 * math.pi) - math.pi) < 0.75:
                continue
            if yb == ytop and abs((am - ang_out + math.pi) % (2 * math.pi) - math.pi) < 0.75:
                continue
            for rr, sgn in ((TUBE_R, 1.0), (TUBE_R + 0.12, 1.0)):
                p0 = np.array([cx, ya, cz]) + rr * d0
                p1 = np.array([cx, ya, cz]) + rr * d1
                q0 = np.array([cx, yb, cz]) + rr * d0
                q1 = np.array([cx, yb, cz]) + rr * d1
                M.quad(p0, p1, q1, q0, d0, d1, d1, d0, m_glass)
    # base plinth and top cap
    M.cylinder((cx, 0.0, cz), (0, 1, 0), TUBE_R + 1.6, 0.6, m_met, n=32)
    M.torus((cx, ytop, cz), (0, 1, 0), TUBE_R + 0.18, 0.32, m_red, nu=32, nv=10)
    M.torus((cx, 0.65, cz), (0, 1, 0), TUBE_R + 0.18, 0.3, m_red, nu=32, nv=10)
    M.cylinder((cx, ytop + 0.2, cz), (0, 1, 0), TUBE_R + 0.5, 0.5, m_met, n=32)
    M.sphere((cx, ytop + 0.75, cz), TUBE_R + 0.45, m_red, nu=24, nv=12, scale=(1, 0.55, 1))
    # glowing rings up the tube (they light up as a marble passes)
    for k in range(6):
        y = T.LIFT_BOT + 4.0 + k * (T.LIFT_TOP - T.LIFT_BOT - 7.0) / 5.0
        mk = M.mat((250, 110, 190), 0.4, 0.3, OID[f"ring{k}"])
        M.torus((cx, y, cz), (0, 1, 0), TUBE_R + 0.2, 0.2, mk, nu=40, nv=8)
    # a support frame: two dark posts beside the tube
    for sg in (-1, 1):
        M.cylinder((cx + sg * 3.6, 0.0, cz - 2.2), (0, 1, 0), 0.45, ytop - 1.0, m_met, n=12)
        for y in np.linspace(6, ytop - 4, 5):
            a = np.array([cx + sg * 3.6, y, cz - 2.2])
            b = np.array([cx + sg * (TUBE_R + 0.3), y, cz - 0.6])
            dv = b - a
            L = np.linalg.norm(dv)
            M.box((a + b) / 2, (dv / L, (0, 1, 0), np.cross(dv / L, (0, 1, 0))), (L / 2, 0.2, 0.2), m_met)


def build_boards(M):
    """Trackside boards on the outer wall faces (painted by textures.py)."""
    m = {k: M.mat((235, 235, 240), 0.15, 0.5, OID[f"board{k}"]) for k in range(6)}
    specs = [(0, "launch", 18.0, 1), (1, "launch", 42.0, -1), (2, "rainbow", 30.0, -1), (3, "underpass", 14.0, 1),
             (4, "summit", 6.0, 1), (5, "esses", 2.0, -1)]
    for k, sec, off, side in specs:
        s0 = T.SEC_START[sec] + off
        s1 = s0 + 11.0
        d = side * (T.HALF_W + T.WALL_T + 0.05)
        h0, h1 = -0.35, T.WALL_H + 1.1
        ss = np.linspace(s0, s1, 12)
        for a, b in zip(ss[:-1], ss[1:]):
            pa0, pb0 = T.point(a, d, h0), T.point(b, d, h0)
            pa1, pb1 = T.point(a, d, h1), T.point(b, d, h1)
            la, lb = T.interp(T.LAT, a) * side, T.interp(T.LAT, b) * side
            M.quad(pa0, pb0, pb1, pa1, la, lb, lb, la, m[k])
        p0, p1 = T.point(s0, d, h0), T.point(s1, d, h0)
        p2, p3 = T.point(s1, d, h1), T.point(s0, d, h1)
        if side < 0:
            p0, p1, p2, p3 = p1, p0, p3, p2
        TEXQUADS.append((f"board{k}", OID[f"board{k}"], p0, p1, p2, p3, (s0, s1, d, h0, h1, side)))


def build_room(M):
    m_room = M.mat(ROOM_COL, 0.05, 0.6, OID["room"], glass=2.0)
    m_base = M.mat(BASE_COL, 0.3, 0.4, OID["base"], glass=2.0)
    m_frame = M.mat((246, 242, 250), 0.35, 0.3, OID["wframe"], glass=2.0)
    m_win = M.mat((40, 46, 96), 0.6, 0.15, OID["window"], glass=2.0)
    m_poster = M.mat((235, 235, 240), 0.1, 0.5, OID["poster"], glass=2.0)
    m_shelf = M.mat((168, 112, 72), 0.2, 0.5, OID["shelf"], glass=2.0)
    x0, x1 = ROOM_X
    z0, z1 = ROOM_Z
    Hh = ROOM_H
    M.flatquad((x0, 0, z0), (x1, 0, z0), (x1, Hh, z0), (x0, Hh, z0), m_room)        # back
    M.flatquad((x0, 0, z1), (x0, Hh, z1), (x1, Hh, z1), (x1, 0, z1), m_room)        # front
    M.flatquad((x0, 0, z0), (x0, Hh, z0), (x0, Hh, z1), (x0, 0, z1), m_room)        # left
    M.flatquad((x1, 0, z0), (x1, 0, z1), (x1, Hh, z1), (x1, Hh, z0), m_room)        # right
    bh, bt = 9.0, 1.2
    M.abox((x0, 0, z0), (x1, bh, z0 + bt), m_base)
    M.abox((x0, 0, z1 - bt), (x1, bh, z1), m_base)
    M.abox((x0, 0, z0), (x0 + bt, bh, z1), m_base)
    M.abox((x1 - bt, 0, z0), (x1, bh, z1), m_base)
    # round window on the back wall: frame ring + night sky disc (moon/stars painted in textures.py)
    wc = np.array([70.0, 150.0, z0 + 0.6])
    wr = 46.0
    M.torus(wc + np.array([0, 0, 1.6]), (0, 0, 1), wr + 2.5, 3.2, m_frame, nu=64, nv=12)
    nwin = 64
    for k in range(nwin):
        a0 = 2 * math.pi * k / nwin
        a1 = 2 * math.pi * (k + 1) / nwin
        M.tri(wc + np.array([0, 0, 0.3]), wc + np.array([wr * math.cos(a0), wr * math.sin(a0), 0.3]),
              wc + np.array([wr * math.cos(a1), wr * math.sin(a1), 0.3]), (0, 0, 1), (0, 0, 1), (0, 0, 1), m_win)
    TEXQUADS.append(("window", OID["window"], wc + np.array([-wr, -wr, 0.3]), wc + np.array([wr, -wr, 0.3]),
                     wc + np.array([wr, wr, 0.3]), wc + np.array([-wr, wr, 0.3]), None))
    # poster (Marble Pop Grand Prix) on the back wall, left of the window
    pc = np.array([-70.0, 140.0, z0 + 0.7])
    pw, ph = 34.0, 48.0
    M.abox(pc + np.array([-pw / 2 - 1.2, -ph / 2 - 1.2, -0.5]), pc + np.array([pw / 2 + 1.2, ph / 2 + 1.2, 0.2]),
           M.mat((30, 26, 44), 0.2, 0.4, OID["poster"], glass=2.0))
    p0 = pc + np.array([-pw / 2, -ph / 2, 0.35])
    p1 = pc + np.array([pw / 2, -ph / 2, 0.35])
    p2 = pc + np.array([pw / 2, ph / 2, 0.35])
    p3 = pc + np.array([-pw / 2, ph / 2, 0.35])
    M.flatquad(p0, p1, p2, p3, m_poster)
    TEXQUADS.append(("poster", OID["poster"], p0, p1, p2, p3, None))
    # shelf with books on the right of the window
    sc = np.array([175.0, 120.0, z0])
    M.abox(sc + np.array([-30, -1.2, 0]), sc + np.array([30, 1.2, 16]), m_shelf)
    rng = np.random.default_rng(5)
    x = sc[0] - 27
    cols = [(232, 76, 96), (250, 196, 70), (64, 182, 172), (120, 96, 210), (246, 140, 64), (236, 236, 240)]
    while x < sc[0] + 12:
        w = rng.uniform(2.4, 4.2)
        h = rng.uniform(13, 19)
        mb = M.mat(cols[rng.integers(len(cols))], 0.25, 0.4, OID["books"], glass=2.0)
        M.abox((x, sc[1] + 1.2, z0 + 1.5), (x + w - 0.3, sc[1] + 1.2 + h, z0 + 13.5), mb)
        x += w
    # a small plant on the shelf
    mpot = M.mat((236, 236, 240), 0.3, 0.4, OID["plant"], glass=2.0)
    mleaf = M.mat((72, 160, 96), 0.2, 0.5, OID["plant"], glass=2.0)
    M.cylinder((sc[0] + 21, sc[1] + 1.2, z0 + 8), (0, 1, 0), 4.0, 7.0, mpot, n=20, r_top=4.8)
    for k in range(7):
        a = 2 * math.pi * k / 7
        M.sphere((sc[0] + 21 + 3 * math.cos(a), sc[1] + 11.5 + 2 * math.sin(2 * a), z0 + 8 + 3 * math.sin(a)), 3.2,
                 mleaf, nu=10, nv=6, scale=(1.0, 0.7, 1.0))


def build_jar(M, centre=(-46.0, 0.0, 22.0)):
    """The jar of marbles from the Marble Pop lofi stream, at marble scale."""
    m_glass = M.mat((220, 235, 255), 0.0, 0.05, OID["jar_glass"], glass=1.0)
    m_lid = M.mat((54, 150, 150), 0.5, 0.25, OID["jar_lid"])
    m_lab = M.mat((246, 236, 214), 0.1, 0.5, OID["jar_lid"])
    c = np.asarray(centre, float)
    Rj, Hj = 11.0, 26.0
    n = 48
    for k in range(n):
        a0 = 2 * math.pi * k / n
        a1 = 2 * math.pi * (k + 1) / n
        d0 = np.array([math.cos(a0), 0, math.sin(a0)])
        d1 = np.array([math.cos(a1), 0, math.sin(a1)])
        for rr in (Rj, Rj + 0.25):
            M.quad(c + rr * d0 + [0, 0.3, 0], c + rr * d1 + [0, 0.3, 0], c + rr * d1 + [0, Hj, 0],
                   c + rr * d0 + [0, Hj, 0], d0, d1, d1, d0, m_glass)
        M.tri(c + [0, 0.3, 0], c + Rj * d1 + [0, 0.3, 0], c + Rj * d0 + [0, 0.3, 0], (0, 1, 0), (0, 1, 0), (0, 1, 0),
              m_glass)
    M.cylinder(c + [0, Hj - 0.2, 0], (0, 1, 0), Rj - 0.6, 2.0, m_glass, n=40)
    M.cylinder(c + [0, Hj + 1.6, 0], (0, 1, 0), Rj + 0.7, 3.4, m_lid, n=48)
    M.torus(c + [0, Hj + 1.7, 0], (0, 1, 0), Rj + 0.7, 0.35, m_lid, nu=48, nv=8)
    # label band (cream) - drawn as a thin cylinder section toward the front
    M.cylinder(c + [0, 8.0, 0], (0, 1, 0), Rj + 0.3, 7.0, m_lab, n=24, caps=False, a0=0.15 * math.pi,
               a1=0.85 * math.pi)
    # marbles inside: random packing
    rng = np.random.default_rng(11)
    pal = [(238, 70, 84), (250, 200, 60), (70, 190, 120), (70, 140, 236), (170, 100, 230), (250, 140, 60),
           (246, 120, 190), (90, 210, 210), (245, 245, 250), (40, 40, 52)]
    mats = [M.mat(p, 0.9, 0.12, OID["jar_marble"] if k % 2 == 0 else OID["jar_marble2"]) for k, p in enumerate(pal)]
    pts = []
    tries = 0
    while len(pts) < 230 and tries < 60000:
        tries += 1
        r = math.sqrt(rng.random()) * (Rj - 1.15)
        a = rng.random() * 2 * math.pi
        y = 1.3 + rng.random() * 17.5
        p = np.array([c[0] + r * math.cos(a), y, c[2] + r * math.sin(a)])
        if pts and np.min(np.linalg.norm(np.array(pts) - p, axis=1)) < 2.02:
            continue
        pts.append(p)
    pts.sort(key=lambda p: p[1])
    for k, p in enumerate(pts):
        M.sphere(p, 1.0, mats[k % len(mats)], nu=10, nv=6)


def build(gate=True, room=True):
    TEXQUADS.clear()
    M = Mesh()
    idxs = build_track(M, gate)
    build_paint(M, gate)
    build_supports(M, idxs)
    build_tube(M)
    build_boards(M)
    if room:
        build_room(M)
        build_jar(M)
    return M, list(TEXQUADS)


if __name__ == "__main__":
    M, tq = build()
    print("tris", len(M.tris), "mats", len(M.mats), "texquads", [t[0] for t in tq])
