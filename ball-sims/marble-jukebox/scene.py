"""The Marble Jukebox, episode 1: an arched wooden jukebox with a rainbow neon arch, a sunburst of nine glowing rays
under the marble jar, and a nine-bar glockenspiel. Marbles drop from the jar through a clear tube into the brass hub,
shoot down the ray of their note, fall through a funnel onto their bar, bounce forward into the trough, and ride the
clear lift tube on the right back up to the jar.

Triangle mesh for ../marble-raytrace-kit/meshtrace.c (Y up, Z toward the camera, marble radius = 1 unit).
"""
import math
import os
import struct
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PROPS = os.environ.get("PROPS", os.path.normpath(os.path.join(HERE, "..", "..")))   # the repo root
KIT = os.path.join(PROPS, "ball-sims", "marble-raytrace-kit")
sys.path.insert(0, KIT)
import look

look.set_hue(float(os.environ.get("HUE", "118")), float(os.environ.get("SAT", "1.05")),
             float(os.environ.get("BRIGHT", "0.75")))
from look import (W, H, FPS, R, LIGHT_ANG, LIGHT_COL, SKY_Z, SKY_H, EXPOSURE, FLOOR_LIN, DARK_LIN, srgb2lin,
                  vignette, tonemap)

# ===================================================================== SETTINGS
PITCHES = [66, 67, 69, 71, 72, 74, 76, 78, 79]          # F#4 G4 A4 B4 C5 D5 E5 F#5 G5, one bar each
BAR_SRGB = [(238, 52, 52), (250, 138, 28), (250, 206, 38), (150, 214, 48), (36, 190, 96), (28, 196, 204),
            (44, 118, 238), (152, 82, 228), (249, 89, 170)]
NB = len(PITCHES)
G = 60.0                                                 # toy gravity, units/s^2

BASE_Y = 3.2
PIL_X0, PIL_X1 = 15.0, 19.0
CAB_Z = 5.0
ARCH_C = np.array([0.0, 44.0])
ARCH_RIN, ARCH_ROUT = 15.0, 19.0
NEON_R, NEON_TUBE, NEON_Z = 13.7, 0.62, 3.4
BACK_Z = -4.6

BAR_X0, BAR_DX = -12.8, 3.2
BAR_W, BAR_T = 2.7, 0.7
BAR_LEN0, BAR_LEN1 = 9.0, 6.2
BAR_Y = 15.0
BAR_TILT = math.radians(18.0)

HUB = np.array([0.0, 46.5])
HUB_R = 6.2
RAY_R = 21.5
RAY_W = 1.35
PATH_Z = 1.0                                             # marble centres run in this plane (hub, rays, drop tube)

DROP_TOP = 58.6                                          # clear tube from the arch top down into the hub
TROUGH_Z0, TROUGH_Z1 = 5.9, 9.6
TROUGH_RIM = 5.6
LIFT_X, LIFT_R = 23.6, 1.5
LIFT_Y0, LIFT_Y1 = BASE_Y, 82.6
RET_A = np.array([22.0, 83.3])
RET_B = np.array([4.0, 80.6])
JAR_Y = 63.6
JAR_SCALE = 1.0

OID_BAR0, OID_RAY0, OID_NEON0 = 1, 11, 21
OID_WOOD, OID_DARK, OID_BRASS, OID_FELT, OID_HUB, OID_RAIL = 40, 41, 42, 43, 44, 45
OID_GLASS, OID_JAR = 50, 51
OID_JARM0 = 60

CAM_TARGET = np.array([2.6, 42.6, 0.0])
CAM_AZ = math.radians(float(os.environ.get("CAM_AZ", "11")))
CAM_EL = math.radians(float(os.environ.get("CAM_EL", "9")))
CAM_DIST = float(os.environ.get("CAM_DIST", "198"))
CAM_FOVY = math.radians(30.0)
CAM_SHIFT = (0.0, 0.0)
FOG_START, FOG_DIST = 400.0, 300.0
# ================================================================= END SETTINGS


def bar_x(i):
    return BAR_X0 + BAR_DX * i


def bar_len(i):
    return BAR_LEN0 + (BAR_LEN1 - BAR_LEN0) * i / (NB - 1)


BAR_N = np.array([0.0, math.cos(BAR_TILT), math.sin(BAR_TILT)])
BAR_TOP_Y = BAR_Y + BAR_T / 2 / math.cos(BAR_TILT)


def strike_point(i):
    """Marble centre when it touches the middle of bar i."""
    c = np.array([bar_x(i), BAR_Y, 0.0]) + BAR_N * (BAR_T / 2 + R)
    return c


def ray_end(i):
    x = bar_x(i)
    return np.array([x, HUB[1] - math.sqrt(RAY_R ** 2 - x * x)])


def ray_dir(i):
    d = ray_end(i) - HUB
    return d / np.linalg.norm(d)


def camera():
    return look.camera_from(CAM_TARGET, CAM_AZ, CAM_EL, CAM_DIST)


def light_dir():
    return look.light_dir_for(camera())


def project(p, w=W, h=H):
    return look.project_with(camera(), CAM_FOVY, CAM_SHIFT, p, w, h)


class Mesh:
    def __init__(self):
        self.mats, self.tris = [], []
        self.marks = []

    def mark(self, name):
        self.marks.append((name, len(self.tris)))

    def mat(self, alb, gloss, rough, oid, glass=0.0):
        self.mats.append((*map(float, alb), float(gloss), float(rough), float(oid), float(glass)))
        return len(self.mats) - 1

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
        ax = [np.asarray(a, float) / np.linalg.norm(a) for a in axes]
        hx, hy, hz = half
        k = {}
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    k[(sx, sy, sz)] = c + sx * hx * ax[0] + sy * hy * ax[1] + sz * hz * ax[2]
        faces = [((1, -1, -1), (1, 1, -1), (1, 1, 1), (1, -1, 1)), ((-1, -1, 1), (-1, 1, 1), (-1, 1, -1), (-1, -1, -1)),
                 ((-1, 1, -1), (-1, 1, 1), (1, 1, 1), (1, 1, -1)), ((-1, -1, 1), (-1, -1, -1), (1, -1, -1), (1, -1, 1)),
                 ((-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)), ((1, -1, -1), (-1, -1, -1), (-1, 1, -1), (1, 1, -1))]
        for f in faces:
            pts = [k[q] for q in f]
            n = np.cross(pts[1] - pts[0], pts[2] - pts[0])
            n /= np.linalg.norm(n) + 1e-12
            if np.dot(n, np.mean(pts, 0) - c) < 0:
                pts = pts[::-1]
            self.flatquad(*pts, m)

    def aabox(self, mn, mx, m):
        mn, mx = np.asarray(mn, float), np.asarray(mx, float)
        self.box((mn + mx) / 2, ((1, 0, 0), (0, 1, 0), (0, 0, 1)), (mx - mn) / 2, m)

    def tube(self, p0, p1, r, m, n=24, caps=False, inside=False):
        p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
        ax = p1 - p0
        ax /= np.linalg.norm(ax)
        u = np.cross(ax, [0, 0, 1] if abs(ax[2]) < 0.9 else [1, 0, 0])
        u /= np.linalg.norm(u)
        v = np.cross(ax, u)
        for k in range(n):
            a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
            d0 = math.cos(a0) * u + math.sin(a0) * v
            d1 = math.cos(a1) * u + math.sin(a1) * v
            s = -1.0 if inside else 1.0
            if inside:
                self.quad(p0 + r * d1, p1 + r * d1, p1 + r * d0, p0 + r * d0, s * d1, s * d1, s * d0, s * d0, m)
            else:
                self.quad(p0 + r * d0, p1 + r * d0, p1 + r * d1, p0 + r * d1, d0, d0, d1, d1, m)
            if caps:
                self.tri(p1, p1 + r * d0, p1 + r * d1, ax, ax, ax, m)
                self.tri(p0, p0 + r * d1, p0 + r * d0, -ax, -ax, -ax, m)

    def lathe(self, center, prof, m, n=36):
        """prof: [(radius, y)] around the vertical axis through center (x, z)."""
        cx, cz = center
        for k in range(n):
            a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
            for (r0, y0), (r1, y1) in zip(prof[:-1], prof[1:]):
                dr, dy = r1 - r0, y1 - y0
                nr, ny = dy, -dr
                ln = math.hypot(nr, ny) + 1e-12
                nr, ny = nr / ln, ny / ln
                q = lambda r, y, a: (cx + r * math.cos(a), y, cz + r * math.sin(a))
                nn = lambda a: (nr * math.cos(a), ny, nr * math.sin(a))
                self.quad(q(r0, y0, a0), q(r1, y1, a0), q(r1, y1, a1), q(r0, y0, a1), nn(a0), nn(a0), nn(a1), nn(a1),
                          m)

    def write(self, path):
        with open(path, "wb") as f:
            f.write(struct.pack("ii", len(self.tris), len(self.mats)))
            f.write(np.array(self.mats, np.float32).tobytes())
            f.write(np.array(self.tris, np.float32).tobytes())


def arch_band(M, r0, r1, z0, z1, m, a0=0.0, a1=math.pi, n=64):
    cx, cy = ARCH_C
    P = lambda r, a, z: (cx + r * math.cos(a), cy + r * math.sin(a), z)
    for k in range(n):
        t0 = a0 + (a1 - a0) * k / n
        t1 = a0 + (a1 - a0) * (k + 1) / n
        out0 = (math.cos(t0), math.sin(t0), 0.0)
        out1 = (math.cos(t1), math.sin(t1), 0.0)
        M.quad(P(r1, t0, z1), P(r1, t1, z1), P(r0, t1, z1), P(r0, t0, z1), (0, 0, 1), (0, 0, 1), (0, 0, 1), (0, 0, 1), m)
        M.quad(P(r0, t0, z0), P(r0, t1, z0), P(r1, t1, z0), P(r1, t0, z0), (0, 0, -1), (0, 0, -1), (0, 0, -1),
               (0, 0, -1), m)
        M.quad(P(r1, t0, z0), P(r1, t1, z0), P(r1, t1, z1), P(r1, t0, z1), out0, out1, out1, out0, m)
        in0 = tuple(-v for v in out0)
        in1 = tuple(-v for v in out1)
        M.quad(P(r0, t0, z1), P(r0, t1, z1), P(r0, t1, z0), P(r0, t0, z0), in0, in1, in1, in0, m)


def neon_arc(M, a0, a1, m, n=10, ring=12):
    cx, cy = ARCH_C
    for k in range(n):
        t0 = a0 + (a1 - a0) * k / n
        t1 = a0 + (a1 - a0) * (k + 1) / n
        for j in range(ring):
            b0, b1 = 2 * math.pi * j / ring, 2 * math.pi * (j + 1) / ring

            def pt(t, b):
                rr = NEON_R + NEON_TUBE * math.cos(b)
                return (cx + rr * math.cos(t), cy + rr * math.sin(t), NEON_Z + NEON_TUBE * math.sin(b))

            def nm(t, b):
                return (math.cos(b) * math.cos(t), math.cos(b) * math.sin(t), math.sin(b))

            M.quad(pt(t0, b0), pt(t1, b0), pt(t1, b1), pt(t0, b1), nm(t0, b0), nm(t1, b0), nm(t1, b1), nm(t0, b1), m)


def add_jar(M, mats_cache):
    sys.path.insert(0, os.path.join(PROPS, "shared", "3d-models"))
    import models3d as M3
    from models3d.adapters import part_matrices
    from models3d.model import corner_arrays
    jar = M3.build("marble_jar", count=60, seed=3)
    s = JAR_SCALE / 0.008
    conv = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)
    mm = part_matrices(jar, None)
    team = list(M3.TEAM)
    for pname in jar.part_order():
        if pname == "lid":
            continue
        part = jar.parts[pname]
        Mx = mm[pname]
        for mesh, mt in part.prims:
            P, Nn, _, tri = corner_arrays(mesh.moved(-part.pivot), 30.0)
            if not len(tri):
                continue
            Pw = (P.reshape(-1, 3) @ Mx[:3, :3].T + Mx[:3, 3]) @ conv.T * s + np.array([0.0, JAR_Y, 0.0])
            Nw = Nn.reshape(-1, 3) @ np.linalg.inv(Mx[:3, :3]).T @ conv.T
            Nw /= np.linalg.norm(Nw, axis=1, keepdims=True)
            if mt.name not in mats_cache:
                if mt.glass > 0.5:
                    mats_cache[mt.name] = M.mat((0.86, 0.92, 1.0), 0.0, 0.04, OID_JAR, 1.0)
                else:
                    k = team.index(mt.name.split("_", 1)[1]) if mt.name.startswith("marble_") else 0
                    mats_cache[mt.name] = M.mat(mt.linear(), 1.0, 0.18, OID_JARM0 + k)
            mi = mats_cache[mt.name]
            Pw = Pw.reshape(-1, 3, 3)
            Nw = Nw.reshape(-1, 3, 3)
            for a, nrm in zip(Pw, Nw):
                M.tri(a[0], a[1], a[2], nrm[0], nrm[1], nrm[2], mi)


def build_mesh():
    M = Mesh()
    m_wood = M.mat(srgb2lin((150, 78, 46)), 0.7, 0.32, OID_WOOD)
    m_dark = M.mat(srgb2lin((70, 38, 26)), 0.6, 0.4, OID_DARK)
    m_brass = M.mat(srgb2lin((222, 170, 82)), 1.5, 0.16, OID_BRASS)
    m_felt = M.mat(srgb2lin((80, 94, 134)), 0.15, 0.8, OID_FELT)
    m_hub = M.mat(srgb2lin((232, 182, 90)), 1.6, 0.14, OID_HUB)
    m_rail = M.mat(srgb2lin((214, 164, 80)), 1.4, 0.2, OID_RAIL)
    m_glass = M.mat((0.86, 0.93, 1.0), 0.0, 0.04, OID_GLASS, 1.0)
    m_bar = [M.mat(srgb2lin(c), 1.2, 0.16, OID_BAR0 + i) for i, c in enumerate(BAR_SRGB)]
    m_ray = [M.mat(srgb2lin(c) * 0.75, 0.9, 0.25, OID_RAY0 + i) for i, c in enumerate(BAR_SRGB)]
    m_neon = [M.mat(srgb2lin(c), 1.2, 0.12, OID_NEON0 + i) for i, c in enumerate(BAR_SRGB)]

    # plinth with a front trough
    M.mark("plinth")
    M.aabox((-22, 0, -8), (27.5, BASE_Y - 0.6, 10.4), m_dark)
    M.aabox((-21.4, BASE_Y - 0.6, -7.4), (26.9, BASE_Y, 9.8), m_wood)
    M.aabox((-17.0, BASE_Y, TROUGH_Z1), (25.6, TROUGH_RIM, TROUGH_Z1 + 0.5), m_brass)
    M.aabox((-17.0, BASE_Y, TROUGH_Z0 - 0.5), (21.8, TROUGH_RIM, TROUGH_Z0), m_brass)
    M.aabox((-17.5, BASE_Y, TROUGH_Z0 - 0.5), (-17.0, TROUGH_RIM, TROUGH_Z1 + 0.5), m_brass)
    M.aabox((-17.0, BASE_Y, TROUGH_Z0), (25.6, BASE_Y + 0.3, TROUGH_Z1), m_felt)

    # pillars, arch, back panel
    M.mark("pillars")
    for sx in (-1, 1):
        x0, x1 = sorted((sx * PIL_X0, sx * PIL_X1))
        M.aabox((x0, BASE_Y, -CAB_Z), (x1, ARCH_C[1], CAB_Z), m_wood)
        M.aabox((x0 - 0.35, BASE_Y, CAB_Z - 0.4), (x1 + 0.35, BASE_Y + 2.2, CAB_Z + 0.35), m_brass)
        for yy in (14.0, 26.0, 38.0):
            M.aabox((x0 + 0.6, yy, CAB_Z), (x1 - 0.6, yy + 0.5, CAB_Z + 0.18), m_brass)
    arch_band(M, ARCH_RIN, ARCH_ROUT, -CAB_Z, CAB_Z, m_wood)
    arch_band(M, ARCH_ROUT - 0.35, ARCH_ROUT + 0.25, CAB_Z, CAB_Z + 0.3, m_brass)
    arch_band(M, ARCH_RIN - 0.25, ARCH_RIN + 0.35, CAB_Z, CAB_Z + 0.3, m_brass)
    M.aabox((-PIL_X0, BASE_Y, BACK_Z - 0.4), (PIL_X0, ARCH_C[1], BACK_Z), m_felt)
    cx, cy = ARCH_C
    n = 48
    for k in range(n):
        t0, t1 = math.pi * k / n, math.pi * (k + 1) / n
        a = (cx + ARCH_RIN * math.cos(t1), cy + ARCH_RIN * math.sin(t1), BACK_Z)
        b = (cx + ARCH_RIN * math.cos(t0), cy + ARCH_RIN * math.sin(t0), BACK_Z)
        M.tri((cx, cy, BACK_Z), b, a, (0, 0, 1), (0, 0, 1), (0, 0, 1), m_felt)

    # neon arch, one colour per bar, low notes on the left
    M.mark("neon")
    gap = math.radians(1.6)
    span = (math.pi - 2 * math.radians(7.0)) / NB
    for i in range(NB):
        a1 = math.pi - math.radians(7.0) - span * i
        a0 = a1 - span
        neon_arc(M, a0 + gap / 2, a1 - gap / 2, m_neon[i])
    for i in range(NB + 1):
        a = math.pi - math.radians(7.0) - span * i
        p = (cx + NEON_R * math.cos(a), cy + NEON_R * math.sin(a))
        M.tube((p[0], p[1], NEON_Z - 1.6), (p[0], p[1], NEON_Z + 0.2), 0.42, m_brass, n=12, caps=True)

    # sunburst rays from the hub, and the funnels at their ends
    M.mark("rays")
    for i in range(NB):
        d = ray_dir(i)
        perp = np.array([-d[1], d[0]])
        e = ray_end(i)
        s0 = HUB_R - 0.4
        p0 = HUB + d * s0
        p1 = e
        z0, z1 = PATH_Z - R - 0.45, PATH_Z - R
        q = lambda p, w, z: (p[0] + perp[0] * w, p[1] + perp[1] * w, z)
        hw = RAY_W / 2
        M.flatquad(q(p0, -hw, z1), q(p1, -hw, z1), q(p1, hw, z1), q(p0, hw, z1), m_ray[i])
        M.flatquad(q(p0, hw, z0), q(p1, hw, z0), q(p1, -hw, z0), q(p0, -hw, z0), m_ray[i])
        M.flatquad(q(p0, hw, z1), q(p1, hw, z1), q(p1, hw, z0), q(p0, hw, z0), m_ray[i])
        M.flatquad(q(p0, -hw, z0), q(p1, -hw, z0), q(p1, -hw, z1), q(p0, -hw, z1), m_ray[i])
        fy = e[1]
        M.lathe((e[0], PATH_Z), [(1.22, fy - 2.4), (1.22, fy - 1.7), (1.5, fy + 0.2), (1.62, fy + 0.6)], m_brass,
                n=28)
        M.lathe((e[0], PATH_Z), [(1.62, fy + 0.6), (1.4, fy + 0.6), (1.08, fy - 1.4), (1.08, fy - 2.4)], m_dark,
                n=28)
    # the hub: a big brass record the marbles drop into
    M.mark("hub")
    hz0, hz1 = PATH_Z - R - 0.6, PATH_Z + R + 0.9
    m_rec = M.mat(srgb2lin((120, 30, 44)), 1.1, 0.2, OID_HUB + 6)
    M.tube((HUB[0], HUB[1], hz0), (HUB[0], HUB[1], hz1), HUB_R, m_hub, n=64, caps=True)
    M.tube((HUB[0], HUB[1], hz1), (HUB[0], HUB[1], hz1 + 0.12), HUB_R * 0.80, m_rec, n=64, caps=True)
    for rr in (0.72, 0.62, 0.52):
        M.tube((HUB[0], HUB[1], hz1 + 0.12), (HUB[0], HUB[1], hz1 + 0.16), HUB_R * rr, m_dark, n=64, caps=False)
    M.tube((HUB[0], HUB[1], hz1 + 0.12), (HUB[0], HUB[1], hz1 + 0.45), HUB_R * 0.22, m_brass, n=40, caps=True)
    # clear drop tube from the jar to the hub
    M.tube((0, HUB[1] + HUB_R - 0.3, PATH_Z), (0, DROP_TOP + 1.5, PATH_Z), 1.32, m_glass, n=28)
    M.tube((0, DROP_TOP - 0.2, PATH_Z), (0, DROP_TOP + 0.8, PATH_Z), 1.6, m_brass, n=28)

    # glockenspiel bars on two felt rails, tilted toward the camera
    M.mark("bars")
    ry, rz = BAR_N[1], BAR_N[2]
    along = np.array([0.0, -rz, ry])
    for side in (-1, 1):
        c = np.array([0.0, BAR_Y, 0.0]) + along * side * 2.3 - BAR_N * (BAR_T / 2 + 0.35)
        M.box(c, ((1, 0, 0), BAR_N, along), (14.4, 0.35, 0.45), m_dark)
    for i in range(NB):
        c = np.array([bar_x(i), BAR_Y, 0.0])
        M.box(c, ((1, 0, 0), BAR_N, along), (BAR_W / 2, BAR_T / 2, bar_len(i) / 2), m_bar[i])
        for side in (-1, 1):
            pc = c + along * side * 2.3 + BAR_N * (BAR_T / 2)
            M.tube(pc - BAR_N * 0.05, pc + BAR_N * 0.22, 0.2, m_brass, n=10, caps=True)
    for sx in (-1, 1):
        M.aabox((sx * 14.4 - 0.6, BASE_Y, -2.8), (sx * 14.4 + 0.6, BAR_Y - 1.2, 2.8), m_dark)

    # lift tube on the right and the return rail to the jar
    M.mark("lift")
    M.tube((LIFT_X, LIFT_Y0, 0.0), (LIFT_X, LIFT_Y1, 0.0), LIFT_R, m_glass, n=32)
    M.tube((LIFT_X, LIFT_Y0, 0.0), (LIFT_X, LIFT_Y0 + 2.4, 0.0), LIFT_R + 0.35, m_brass, n=32, caps=True)
    M.tube((LIFT_X, LIFT_Y1 - 0.4, 0.0), (LIFT_X, LIFT_Y1 + 1.8, 0.0), LIFT_R + 0.35, m_brass, n=32, caps=True)
    for yy in (24.0, 48.0, 70.0):
        M.aabox((PIL_X1, yy - 0.4, -0.5), (LIFT_X - LIFT_R, yy + 0.4, 0.5), m_brass)
    a3 = np.array([RET_A[0], RET_A[1] - R - 0.25, 0.0])
    b3 = np.array([RET_B[0], RET_B[1] - R - 0.25, 0.0])
    d = b3 - a3
    d /= np.linalg.norm(d)
    for side in (-0.75, 0.75):
        M.tube(a3 + np.array([0, 0, side]), b3 + np.array([0, 0, side]), 0.26, m_rail, n=10, caps=True)
    M.tube((RET_A[0] + 1.2, RET_A[1] - 1.5, 0.0), (RET_A[0] + 1.2, RET_A[1] + 1.0, 0.0), 0.3, m_rail, n=10,
           caps=True)

    # pedestal and the marble jar on top
    M.mark("jar")
    M.aabox((-7.6, ARCH_C[1] + ARCH_ROUT - 2.0, -CAB_Z), (7.6, JAR_Y, CAB_Z), m_wood)
    M.aabox((-8.0, JAR_Y - 0.5, -CAB_Z - 0.3), (8.0, JAR_Y, CAB_Z + 0.3), m_brass)
    add_jar(M, {})
    M.mark("end")
    return M


def write_scene(path, meshpath, w, h, ns, na):
    with open(path, "w") as f:
        look.write_scene_header(f, camera(), CAM_FOVY, CAM_SHIFT, w, h, ns, na, FOG_START, FOG_DIST)
        f.write(f"mesh {meshpath}\n")


if __name__ == "__main__":
    m = build_mesh()
    print("tris", len(m.tris), "mats", len(m.mats))
    for name, p in {"jarTop": (0, JAR_Y + 15, 0), "base": (0, 0, 10), "liftTop": (LIFT_X, LIFT_Y1 + 2, 0),
                    "plinthL": (-22, 0, 10), "plinthR": (27.5, 0, 10), "hub": (0, HUB[1], 0),
                    "bar0": (bar_x(0), BAR_Y, 0), "bar8": (bar_x(8), BAR_Y, 0)}.items():
        x, y, z = project(p)
        print(f"{name}: ({x / W:.3f}, {y / H:.3f})")
