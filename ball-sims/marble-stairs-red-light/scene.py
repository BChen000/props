"""Red light, green light on a rainbow staircase: six marbles hop down a wide staircase of rainbow steps toward the
camera, from pads in their own colours on the top landing to a checkered landing at the bottom. A big traffic light
stands behind the top landing. Triangle mesh for ../marble-raytrace-kit/meshtrace.c (Y up, Z toward the camera, radius 1).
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

# ===================================================================== SETTINGS (shipped values)
look.set_hue(float(os.environ.get("HUE", "96")), float(os.environ.get("SAT", "1.15")), float(os.environ.get("BRIGHT", "1.05")))
from look import (W, H, FPS, R, LIGHT_ANG, LIGHT_COL, SKY_Z, SKY_H, EXPOSURE, FLOOR_LIN, DARK_LIN, srgb2lin,
                  vignette, tonemap)

TEAM = [("PINK", (250, 84, 170)), ("ORANGE", (252, 132, 20)), ("YELLOW", (254, 220, 40)), ("GREEN", (52, 208, 80)),
        ("BLUE", (44, 112, 250)), ("PURPLE", (150, 60, 240))]
N_LANES = len(TEAM)
LANE_W = 3.1
D = 14                               # hops from the pads to the finish landing: 15 steps, then the checkered landing
DZ, DY = 2.45, 1.4                   # a step's depth and drop
Y_TOP = 2.2 + D * DY                 # top of the pads' landing
TREAD_TH = 0.62
LAND_D = 5.0                         # how deep the top landing is, behind the pads' row
FIN_D = 5.4                          # and the finish landing
RAINBOW = [(238, 52, 52), (250, 138, 28), (250, 206, 38), (150, 214, 48), (36, 190, 96), (28, 196, 204), (44, 118, 238), (152, 82, 228)]
LIGHT_Z = -4.6                       # front face of the traffic light housing
LAMP_R = 2.45
RED_C = (0.0, Y_TOP + 12.4)
GREEN_C = (0.0, Y_TOP + 6.2)
HOUSING_Y = (Y_TOP + 3.0, Y_TOP + 15.7)
CAM_TARGET = np.array([float(os.environ.get("CAM_TX", "-1.4")), float(os.environ.get("CAM_TY", "17.0")), float(os.environ.get("CAM_TZ", "15.0"))])
CAM_AZ = math.radians(float(os.environ.get("CAM_AZ", "12")))
CAM_EL = math.radians(float(os.environ.get("CAM_EL", "27")))
CAM_DIST = float(os.environ.get("CAM_DIST", "111"))
CAM_FOVY = math.radians(float(os.environ.get("CAM_FOVY", "30")))
CAM_SHIFT = (0.0, float(os.environ.get("CAM_SY", "-0.09")))
FOG_START, FOG_DIST = 400.0, 300.0
# ================================================================= END SETTINGS

OID_RED, OID_GREEN, OID_FINW, OID_PAD0, OID_STEP0 = 1, 2, 3, 10, 20
OID_DARK, OID_BRASS, OID_FINB, OID_TOP = 42, 43, 45, 46


def step_srgb(k):
    """Colour of step k = 1 .. D-1: the classic rainbow, spread over the staircase."""
    f = (k - 1) * (len(RAINBOW) - 1) / (D - 2)
    i = min(int(f), len(RAINBOW) - 2)
    return tuple(int(round((1 - f + i) * a + (f - i) * b)) for a, b in zip(RAINBOW[i], RAINBOW[i + 1]))


def top_y(k):
    return Y_TOP - k * DY


def spot(lane, k):
    """Centre of a marble resting on level k (0 = its pad, D = the finish landing)."""
    return np.array([lane_x(lane), top_y(k) + R, k * DZ + (0.6 if k == D else 0.0)])


def lane_x(k):
    return (k - (N_LANES - 1) / 2) * LANE_W


def camera():
    return look.camera_from(CAM_TARGET, CAM_AZ, CAM_EL, CAM_DIST)


def light_dir():
    return look.light_dir_for(camera())


def project(p, w=W, h=H):
    return look.project_with(camera(), CAM_FOVY, CAM_SHIFT, p, w, h)


class Mesh:
    def __init__(self):
        self.mats, self.tris = [], []
        self.marks = []   # (part name, first triangle): ../../shared/3d-models splits the set into parts here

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

    def aabox(self, mn, mx, m):
        mn, mx = np.asarray(mn, float), np.asarray(mx, float)
        c = (mn + mx) / 2
        h = (mx - mn) / 2
        k = {}
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    k[(sx, sy, sz)] = c + np.array([sx * h[0], sy * h[1], sz * h[2]])
        faces = [((1, -1, -1), (1, 1, -1), (1, 1, 1), (1, -1, 1)), ((-1, -1, 1), (-1, 1, 1), (-1, 1, -1), (-1, -1, -1)),
                 ((-1, 1, -1), (-1, 1, 1), (1, 1, 1), (1, 1, -1)), ((-1, -1, 1), (-1, -1, -1), (1, -1, -1), (1, -1, 1)),
                 ((-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)), ((1, -1, -1), (-1, -1, -1), (-1, 1, -1), (1, 1, -1))]
        for f in faces:
            pts = [k[q] for q in f]
            n = np.cross(pts[1] - pts[0], pts[2] - pts[0])
            if np.dot(n, np.mean(pts, 0) - c) < 0:
                pts = pts[::-1]
            self.flatquad(*pts, m)

    def lathe(self, cx, cz, prof, m, n=48, a0=0.0, a1=2 * math.pi):
        """prof: [(radius, y)] around the vertical axis through (cx, cz), from angle a0 to a1."""
        for k in range(n):
            t0, t1 = a0 + (a1 - a0) * k / n, a0 + (a1 - a0) * (k + 1) / n
            for (r0, y0), (r1, y1) in zip(prof[:-1], prof[1:]):
                dr, dy = r1 - r0, y1 - y0
                ln = math.hypot(dr, dy) + 1e-12
                nr, ny = dy / ln, -dr / ln
                q = lambda r, y, a: (cx + r * math.cos(a), y, cz + r * math.sin(a))
                nn = lambda a: (nr * math.cos(a), ny, nr * math.sin(a))
                self.quad(q(r0, y0, t0), q(r1, y1, t0), q(r1, y1, t1), q(r0, y0, t1), nn(t0), nn(t0), nn(t1), nn(t1), m)

    def write(self, path):
        with open(path, "wb") as f:
            f.write(struct.pack("ii", len(self.tris), len(self.mats)))
            f.write(np.array(self.mats, np.float32).tobytes())
            f.write(np.array(self.tris, np.float32).tobytes())


def disc(M, cx, cy, z, r, m, n=48):
    """A flat disc facing +z."""
    nz = (0.0, 0.0, 1.0)
    for k in range(n):
        a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        M.tri((cx, cy, z), (cx + r * math.cos(a0), cy + r * math.sin(a0), z), (cx + r * math.cos(a1), cy + r * math.sin(a1), z),
              nz, nz, nz, m)


def ring(M, cx, cy, z, r0, r1, depth, m, n=48):
    """A lamp bezel: a flat ring facing +z plus its outer wall going back into the housing."""
    nz = (0.0, 0.0, 1.0)
    for k in range(n):
        a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        p = lambda r, a, zz: (cx + r * math.cos(a), cy + r * math.sin(a), zz)
        M.quad(p(r0, a0, z), p(r1, a0, z), p(r1, a1, z), p(r0, a1, z), nz, nz, nz, nz, m)
        n0 = (math.cos(a0), math.sin(a0), 0.0)
        n1 = (math.cos(a1), math.sin(a1), 0.0)
        M.quad(p(r1, a0, z), p(r1, a0, z - depth), p(r1, a1, z - depth), p(r1, a1, z), n0, n0, n1, n1, m)


def visor(M, cx, cy, z, r, m, n=24, reach=2.2):
    """A half-tube hood over the top half of a lamp."""
    for k in range(n):
        a0, a1 = math.pi * k / n, math.pi * (k + 1) / n
        p = lambda a, zz: (cx + r * math.cos(a), cy + r * math.sin(a), zz)
        n0 = (math.cos(a0), math.sin(a0), 0.0)
        n1 = (math.cos(a1), math.sin(a1), 0.0)
        M.quad(p(a0, z), p(a0, z + reach), p(a1, z + reach), p(a1, z), n0, n0, n1, n1, m)
        M.quad(p(a1, z), p(a1, z + reach), p(a0, z + reach), p(a0, z), tuple(-v for v in n1), tuple(-v for v in n1),
               tuple(-v for v in n0), tuple(-v for v in n0), m)


def build_mesh():
    M = Mesh()
    m_dark = M.mat(DARK_LIN, 0.6, 0.35, OID_DARK)
    m_top = M.mat(srgb2lin((236, 236, 240)), 0.8, 0.3, OID_TOP)
    m_brass = M.mat(srgb2lin((224, 172, 84)), 1.5, 0.16, OID_BRASS)
    m_red = M.mat(srgb2lin((96, 14, 14)), 1.6, 0.08, OID_RED)
    m_green = M.mat(srgb2lin((12, 70, 30)), 1.6, 0.08, OID_GREEN)
    m_finw = M.mat(srgb2lin((246, 246, 240)), 0.8, 0.3, OID_FINW)
    m_finb = M.mat(srgb2lin((24, 24, 28)), 0.8, 0.3, OID_FINB)
    m_pads = [M.mat(srgb2lin(c), 0.5, 0.45, OID_PAD0 + k) for k, (_, c) in enumerate(TEAM)]
    half = N_LANES * LANE_W / 2 + 0.7
    hz = DZ / 2
    # the top landing with a pad per marble
    M.mark("top_landing")
    M.aabox((-half + 0.25, 0.0, -LAND_D - 3.0), (half - 0.25, Y_TOP - TREAD_TH, hz - 0.2), m_dark)
    M.aabox((-half, Y_TOP - TREAD_TH, -LAND_D - 3.2), (half, Y_TOP, hz), m_top)
    for k in range(N_LANES):
        M.mark(f"start_pad_{TEAM[k][0].lower()}")
        M.aabox((lane_x(k) - 1.32, Y_TOP - 0.1, -1.25), (lane_x(k) + 1.32, Y_TOP + 0.05, 1.25), m_pads[k])
    # the steps: a coloured tread on a dark block
    M.mark("steps")
    for k in range(1, D):
        y, z = top_y(k), k * DZ
        m = M.mat(srgb2lin(step_srgb(k)), 1.0, 0.22, OID_STEP0 + k)
        M.aabox((-half + 0.25, 0.0, z - hz), (half - 0.25, y - TREAD_TH, z + hz - 0.2), m_dark)
        M.aabox((-half, y - TREAD_TH, z - hz), (half, y, z + hz), m)
    # the checkered finish
    M.mark("finish")
    y, z0 = top_y(D), D * DZ - hz
    M.aabox((-half, 0.0, z0), (half, y - 0.02, z0 + FIN_D), m_dark)
    n, rows = 12, 3
    sx, sz = 2 * half / n, FIN_D / rows
    for r in range(rows):
        for c in range(n):
            x, z = -half + c * sx, z0 + r * sz
            M.flatquad((x, y, z + sz), (x + sx, y, z + sz), (x + sx, y, z), (x, y, z), m_finw if (r + c) % 2 == 0 else m_finb)
    # the traffic light on the top landing
    M.mark("traffic_light")
    hy0, hy1 = HOUSING_Y
    M.lathe(0.0, LIGHT_Z - 1.5, [(1.6, Y_TOP), (1.6, Y_TOP + 0.5), (0.8, Y_TOP + 0.5), (0.8, hy0 + 0.2)], m_dark, n=32)
    M.aabox((-3.6, hy0, LIGHT_Z - 3.0), (3.6, hy1, LIGHT_Z), m_dark)
    for (cx, cy), mlamp in ((RED_C, m_red), (GREEN_C, m_green)):
        disc(M, cx, cy, LIGHT_Z + 0.02, LAMP_R, mlamp)
        ring(M, cx, cy, LIGHT_Z + 0.06, LAMP_R, LAMP_R + 0.45, 0.06, m_dark)
        visor(M, cx, cy, LIGHT_Z, LAMP_R + 0.5, m_dark)
    M.aabox((-3.8, hy1, LIGHT_Z - 3.2), (3.8, hy1 + 0.5, LIGHT_Z + 0.2), m_brass)
    M.mark("end")
    return M


def write_scene(path, meshpath, w, h, ns, na):
    with open(path, "w") as f:
        look.write_scene_header(f, camera(), CAM_FOVY, CAM_SHIFT, w, h, ns, na, FOG_START, FOG_DIST)
        f.write(f"mesh {meshpath}\n")


if __name__ == "__main__":
    half = N_LANES * LANE_W / 2 + 0.7
    for name, p in {"light top": (0, HOUSING_Y[1], LIGHT_Z), "pad L": spot(0, 0), "finish L": (-half, top_y(D), D * DZ + 3.5),
                    "finish R": (half, top_y(D), D * DZ + 3.5), "floor front": (0, 0, D * DZ + 4)}.items():
        x, yy, z = project(p)
        print(f"{name}: ({x / W:.3f}, {yy / H:.3f})")
    for k in (0, D):
        a, b = project(spot(0, k)), project(spot(0, k) + np.array([1, 0, 0]))
        print("marble radius px at", k, round(abs(a[0] - b[0]), 1))
