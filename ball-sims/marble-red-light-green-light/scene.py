"""Marble Red Light, Green Light: six felt lanes on a long wooden board, a start pad in each marble's colour, a
checkered finish line, a big traffic light at the far end whose red and green lamps light up, and the Marble Pop
marble jar beside it. Triangle mesh for ../marble-raytrace-kit/meshtrace.c (Y up, Z toward the camera, radius 1).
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

look.set_hue(float(os.environ.get("HUE", "36")), float(os.environ.get("SAT", "0.95")),
             float(os.environ.get("BRIGHT", "0.78")))
from look import (W, H, FPS, R, LIGHT_ANG, LIGHT_COL, SKY_Z, SKY_H, EXPOSURE, FLOOR_LIN, DARK_LIN, srgb2lin,
                  vignette, tonemap)

TEAM = [("RED", (243, 48, 39)), ("BLUE", (48, 115, 249)), ("GREEN", (56, 221, 69)), ("YELLOW", (253, 221, 39)),
        ("PURPLE", (149, 48, 237)), ("ORANGE", (249, 134, 25))]
N_LANES = 6
LANE_W = 3.6
BOARD_Y = 1.2
FELT_Y = BOARD_Y + 0.04
Z_NEAR, Z_FAR = 27.0, -30.0
Z_START = 21.0                       # marble centres at the start
Z_START_LINE = 23.4
Z_FIN0, Z_FIN1 = -22.6, -20.5        # checkered finish strip (two rows)
Z_BUMPER = -27.4
LIGHT_Z = -30.2                      # front face of the traffic light housing
LIGHT_X = 0.0
RED_C = (LIGHT_X, 22.6)
GREEN_C = (LIGHT_X, 15.4)
LAMP_R = 2.75
JAR_POS = np.array([14.5, 0.0, -36.0])
JAR_STAND = 6.0

OID_RED, OID_GREEN, OID_FINW, OID_PAD0 = 1, 2, 3, 10
OID_WOOD, OID_FELT, OID_DARK, OID_BRASS, OID_JAR, OID_JARM0, OID_LINE, OID_FINB = 40, 41, 42, 43, 51, 60, 44, 45

CAM_TARGET = np.array([0.0, float(os.environ.get("CAM_TY", "8.0")), float(os.environ.get("CAM_TZ", "-5.0"))])
CAM_AZ = math.radians(float(os.environ.get("CAM_AZ", "0")))
CAM_EL = math.radians(float(os.environ.get("CAM_EL", "36")))
CAM_DIST = float(os.environ.get("CAM_DIST", "142"))
CAM_FOVY = math.radians(30.0)
CAM_SHIFT = (0.0, float(os.environ.get("CAM_SY", "-0.09")))
FOG_START, FOG_DIST = 400.0, 300.0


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


def add_jar(M):
    sys.path.insert(0, os.path.join(PROPS, "shared", "3d-models"))
    import models3d as M3
    from models3d.adapters import part_matrices
    from models3d.model import corner_arrays
    jar = M3.build("marble_jar", count=60, seed=7)
    s = 1.0 / 0.008
    conv = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)
    mm = part_matrices(jar, None)
    team = list(M3.TEAM)
    cache = {}
    off = JAR_POS + np.array([0.0, JAR_STAND, 0.0])
    for pname in jar.part_order():
        part = jar.parts[pname]
        Mx = mm[pname]
        for mesh, mt in part.prims:
            P, Nn, _, tri = corner_arrays(mesh.moved(-part.pivot), 30.0)
            if not len(tri):
                continue
            Pw = (P.reshape(-1, 3) @ Mx[:3, :3].T + Mx[:3, 3]) @ conv.T * s + off
            Nw = Nn.reshape(-1, 3) @ np.linalg.inv(Mx[:3, :3]).T @ conv.T
            Nw /= np.linalg.norm(Nw, axis=1, keepdims=True)
            if mt.name not in cache:
                if mt.glass > 0.5:
                    cache[mt.name] = M.mat((0.86, 0.92, 1.0), 0.0, 0.04, OID_JAR, 1.0)
                elif mt.name.startswith("marble_"):
                    k = team.index(mt.name.split("_", 1)[1])
                    cache[mt.name] = M.mat(mt.linear(), 1.0, 0.18, OID_JARM0 + k)
                else:
                    cache[mt.name] = M.mat(mt.linear(), 1.4, 0.2, OID_BRASS)
            mi = cache[mt.name]
            for a, nrm in zip(Pw.reshape(-1, 3, 3), Nw.reshape(-1, 3, 3)):
                M.tri(a[0], a[1], a[2], nrm[0], nrm[1], nrm[2], mi)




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
    m_wood = M.mat(srgb2lin((196, 136, 80)), 0.8, 0.3, OID_WOOD)
    m_rail = M.mat(srgb2lin((226, 184, 128)), 0.9, 0.25, OID_WOOD)
    m_felt = M.mat(srgb2lin((44, 58, 92)), 0.12, 0.85, OID_FELT)
    m_line = M.mat(srgb2lin((246, 246, 240)), 0.4, 0.5, OID_LINE)
    m_finw = M.mat(srgb2lin((246, 246, 240)), 0.4, 0.5, OID_FINW)
    m_finb = M.mat(srgb2lin((24, 24, 28)), 0.4, 0.5, OID_FINB)
    m_dark = M.mat(srgb2lin((30, 32, 38)), 0.9, 0.25, OID_DARK)
    m_brass = M.mat(srgb2lin((224, 172, 84)), 1.5, 0.16, OID_BRASS)
    m_red = M.mat(srgb2lin((96, 14, 14)), 1.6, 0.08, OID_RED)
    m_green = M.mat(srgb2lin((12, 70, 30)), 1.6, 0.08, OID_GREEN)
    m_pads = [M.mat(srgb2lin(tuple(int(0.55 * v + 0.45 * 60) for v in c)), 0.3, 0.6, OID_PAD0 + k)
              for k, (_, c) in enumerate(TEAM)]
    half = N_LANES * LANE_W / 2
    bw = half + 1.6
    # the board and the felt
    M.mark("board")
    M.aabox((-bw, 0.0, Z_FAR), (bw, BOARD_Y, Z_NEAR), m_wood)
    M.mark("felt")
    M.flatquad((-half, FELT_Y, Z_NEAR - 0.5), (half, FELT_Y, Z_NEAR - 0.5), (half, FELT_Y, Z_BUMPER),
               (-half, FELT_Y, Z_BUMPER), m_felt)
    # side walls and lane rails
    M.mark("rails")
    for k in range(N_LANES + 1):
        x = -half + k * LANE_W
        w = 0.55 if k in (0, N_LANES) else 0.32
        h = 1.25 if k in (0, N_LANES) else 0.7
        M.aabox((x - w / 2, BOARD_Y, Z_BUMPER), (x + w / 2, BOARD_Y + h, Z_NEAR - 0.5), m_rail)
    M.aabox((-half - 0.3, BOARD_Y, Z_BUMPER - 1.0), (half + 0.3, BOARD_Y + 1.6, Z_BUMPER), m_rail)
    # start pads, start line and the checkered finish
    y = FELT_Y + 0.012
    for k in range(N_LANES):
        M.mark(f"start_pad_{TEAM[k][0].lower()}")
        x = lane_x(k)
        M.flatquad((x - 1.45, y, Z_START + 1.6), (x + 1.45, y, Z_START + 1.6), (x + 1.45, y, Z_START - 1.6),
                   (x - 1.45, y, Z_START - 1.6), m_pads[k])
    M.mark("start_line")
    M.flatquad((-half, y, Z_START_LINE + 0.3), (half, y, Z_START_LINE + 0.3), (half, y, Z_START_LINE - 0.3),
               (-half, y, Z_START_LINE - 0.3), m_line)
    M.mark("finish_line")
    nsq = 24
    sq = 2 * half / nsq
    rows = 2
    dz = (Z_FIN1 - Z_FIN0) / rows
    for r in range(rows):
        for c in range(nsq):
            x0 = -half + c * sq
            z0 = Z_FIN0 + r * dz
            m = m_finw if (r + c) % 2 == 0 else m_finb
            M.flatquad((x0, y, z0 + dz), (x0 + sq, y, z0 + dz), (x0 + sq, y, z0), (x0, y, z0), m)
    # the traffic light: pole, housing, two lamps with bezels and hoods
    M.mark("traffic_light")
    M.lathe(LIGHT_X, LIGHT_Z - 1.6, [(1.6, BOARD_Y), (1.6, BOARD_Y + 0.5), (0.75, BOARD_Y + 0.5), (0.75, 11.6)],
            m_dark, n=32)
    M.aabox((LIGHT_X - 4.0, 11.4, LIGHT_Z - 3.2), (LIGHT_X + 4.0, 26.6, LIGHT_Z), m_dark)
    for (cx, cy), mlamp in ((RED_C, m_red), (GREEN_C, m_green)):
        disc(M, cx, cy, LIGHT_Z + 0.02, LAMP_R, mlamp)
        ring(M, cx, cy, LIGHT_Z + 0.06, LAMP_R, LAMP_R + 0.45, 0.06, m_dark)
        visor(M, cx, cy, LIGHT_Z, LAMP_R + 0.5, m_dark)
    M.aabox((LIGHT_X - 4.2, 26.6, LIGHT_Z - 3.4), (LIGHT_X + 4.2, 27.1, LIGHT_Z + 0.2), m_brass)
    # the jar on a stand beside it
    M.mark("jar_stand")
    jx, _, jz = JAR_POS
    M.aabox((jx - 7.5, 0.0, jz - 7.5), (jx + 7.5, JAR_STAND, jz + 7.5), m_dark)
    M.aabox((jx - 7.9, JAR_STAND - 0.5, jz - 7.9), (jx + 7.9, JAR_STAND, jz + 7.9), m_brass)
    M.mark("jar")
    add_jar(M)
    M.mark("end")
    return M


def write_scene(path, meshpath, w, h, ns, na):
    with open(path, "w") as f:
        look.write_scene_header(f, camera(), CAM_FOVY, CAM_SHIFT, w, h, ns, na, FOG_START, FOG_DIST)
        f.write(f"mesh {meshpath}\n")


if __name__ == "__main__":
    m = build_mesh()
    print("tris", len(m.tris))
    half = N_LANES * LANE_W / 2
    for name, p in {"lightTop": (0, 27.1, LIGHT_Z), "redLamp": (0, RED_C[1], LIGHT_Z), "greenLamp": (0, GREEN_C[1], LIGHT_Z),
                    "jarTop": (JAR_POS[0], JAR_STAND + 16, JAR_POS[2]), "finishL": (-half, FELT_Y, Z_FIN1),
                    "finishR": (half, FELT_Y, Z_FIN1), "startL": (-half - 1.6, FELT_Y, Z_NEAR),
                    "startR": (half + 1.6, FELT_Y, Z_NEAR), "startMarble": (lane_x(0), FELT_Y + 1, Z_START),
                    "nearEdge": (0, 0, Z_NEAR)}.items():
        x, yy, z = project(p)
        print(f"{name}: ({x / W:.3f}, {yy / H:.3f})")
    x0, _, _ = project((0, FELT_Y + 1, Z_START)); x1, _, _ = project((1, FELT_Y + 1, Z_START))
    print("marble radius px at start", round(abs(x1 - x0), 1))
    x0, _, _ = project((0, FELT_Y + 1, Z_FIN1)); x1, _, _ = project((1, FELT_Y + 1, Z_FIN1))
    print("marble radius px at finish", round(abs(x1 - x0), 1))
