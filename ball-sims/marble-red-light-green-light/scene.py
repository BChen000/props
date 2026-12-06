"""Marble Red Light, Green Light: six felt lanes on a long wooden board, a start pad in each marble's colour, a
checkered finish line, a big traffic light at the far end whose red and green lamps light up, and the Marble Pop
marble jar beside it. Triangle mesh for ../marble-raytrace-kit/meshtrace.c (Y up, Z toward the camera, radius 1).

EPISODE=mountain-king (episode 2): eight marbles on a rainbow board at night, each lane felted in a dark shade of its
marble's colour, white rails that glow green or red with the light, and a start gantry over the finish with five
round lamps (they light up red one by one at the start, then all turn green). See build_mesh_ep2().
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

EPISODE = os.environ.get("EPISODE", "jingle-bells")
assert EPISODE in ("jingle-bells", "mountain-king", "yellow-light"), f"unknown EPISODE {EPISODE}"
EP2 = EPISODE == "mountain-king"
EP3 = EPISODE == "yellow-light"
if EP3:     # episode 3: a mint studio, a cherry board with forest-green felt, and a three-lamp traffic light
    look.set_hue(float(os.environ.get("HUE", "-80")), float(os.environ.get("SAT", "0.9")),
                 float(os.environ.get("BRIGHT", "0.85")))
elif EP2:
    look.set_hue(float(os.environ.get("HUE", "20")), float(os.environ.get("SAT", "1.2")),
                 float(os.environ.get("BRIGHT", "0.40")))
else:
    look.set_hue(float(os.environ.get("HUE", "36")), float(os.environ.get("SAT", "0.95")),
                 float(os.environ.get("BRIGHT", "0.78")))
from look import (W, H, FPS, R, LIGHT_ANG, LIGHT_COL, SKY_Z, SKY_H, EXPOSURE, FLOOR_LIN, DARK_LIN, srgb2lin,
                  vignette, tonemap)

if EP2:
    TEAM = [("RED", (242, 52, 46)), ("ORANGE", (250, 138, 28)), ("YELLOW", (252, 214, 40)), ("GREEN", (58, 206, 78)),
            ("TEAL", (26, 194, 186)), ("BLUE", (54, 112, 246)), ("PURPLE", (152, 64, 236)), ("PINK", (246, 92, 178))]
    LANE_W = 3.1
elif EP3:
    TEAM = [("PINK", (248, 90, 176)), ("BLUE", (50, 114, 248)), ("LIME", (150, 222, 46)), ("ORANGE", (250, 134, 24)),
            ("PURPLE", (150, 60, 238)), ("TEAL", (24, 196, 188))]
    LANE_W = 3.6
else:
    TEAM = [("RED", (243, 48, 39)), ("BLUE", (48, 115, 249)), ("GREEN", (56, 221, 69)), ("YELLOW", (253, 221, 39)),
            ("PURPLE", (149, 48, 237)), ("ORANGE", (249, 134, 25))]
    LANE_W = 3.6
N_LANES = len(TEAM)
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
if EP3:                              # three lamps: red on top, yellow in the middle, green at the bottom
    RED_C, YELLOW_C, GREEN_C = (LIGHT_X, 29.2), (LIGHT_X, 22.0), (LIGHT_X, 14.8)
    HOUSING_Y = (11.0, 33.0)
else:
    HOUSING_Y = (11.4, 26.6)
JAR_POS = np.array([14.5, 0.0, -36.0])          # episode 2 has no jar: its wider board fills the frame
JAR_STAND = 6.0

OID_RED, OID_GREEN, OID_FINW, OID_PAD0 = 1, 2, 3, 10
OID_YELLOW = 4
OID_WOOD, OID_FELT, OID_DARK, OID_BRASS, OID_JAR, OID_JARM0, OID_LINE, OID_FINB = 40, 41, 42, 43, 51, 60, 44, 45
# episode 2: the gantry's five lamps (each lights red or green), the glowing rails, the lane felts
N_LAMPS = 5
OID_LAMP0, OID_RAIL, OID_LANE0 = 20, 6, 30
GANTRY_Z = -25.0                      # centre of the gantry beam (just past the finish strip)
GANTRY_Y0, GANTRY_Y1 = 12.4, 17.2     # bottom and top of the beam
LAMP_R2 = 1.75
LAMP_Y = (GANTRY_Y0 + GANTRY_Y1) / 2
LAMP_X = [(k - (N_LAMPS - 1) / 2) * 5.0 for k in range(N_LAMPS)]

if EP3:
    _CAM = dict(ty="10.0", tz="-6.0", az="0", el="33", dist="146", fovy="30", sy="-0.10")
elif EP2:
    _CAM = dict(ty="5.0", tz="-3.0", az="0", el="33", dist="172", fovy="21", sy="-0.07")
else:
    _CAM = dict(ty="8.0", tz="-5.0", az="0", el="36", dist="142", fovy="30", sy="-0.09")
CAM_TARGET = np.array([0.0, float(os.environ.get("CAM_TY", _CAM["ty"])), float(os.environ.get("CAM_TZ", _CAM["tz"]))])
CAM_AZ = math.radians(float(os.environ.get("CAM_AZ", _CAM["az"])))
CAM_EL = math.radians(float(os.environ.get("CAM_EL", _CAM["el"])))
CAM_DIST = float(os.environ.get("CAM_DIST", _CAM["dist"]))
CAM_FOVY = math.radians(float(os.environ.get("CAM_FOVY", _CAM["fovy"])))
CAM_SHIFT = (0.0, float(os.environ.get("CAM_SY", _CAM["sy"])))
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
    if EP2:
        return build_mesh_ep2()
    M = Mesh()
    m_wood = M.mat(srgb2lin((150, 70, 46) if EP3 else (196, 136, 80)), 0.8, 0.3, OID_WOOD)
    m_rail = M.mat(srgb2lin((200, 120, 84) if EP3 else (226, 184, 128)), 0.9, 0.25, OID_WOOD)
    m_felt = M.mat(srgb2lin((30, 84, 58) if EP3 else (44, 58, 92)), 0.12, 0.85, OID_FELT)
    m_line = M.mat(srgb2lin((246, 246, 240)), 0.4, 0.5, OID_LINE)
    m_finw = M.mat(srgb2lin((246, 246, 240)), 0.4, 0.5, OID_FINW)
    m_finb = M.mat(srgb2lin((24, 24, 28)), 0.4, 0.5, OID_FINB)
    m_dark = M.mat(srgb2lin((30, 32, 38)), 0.9, 0.25, OID_DARK)
    m_brass = M.mat(srgb2lin((224, 172, 84)), 1.5, 0.16, OID_BRASS)
    m_red = M.mat(srgb2lin((96, 14, 14)), 1.6, 0.08, OID_RED)
    m_green = M.mat(srgb2lin((12, 70, 30)), 1.6, 0.08, OID_GREEN)
    m_yellow = M.mat(srgb2lin((96, 72, 10)), 1.6, 0.08, OID_YELLOW) if EP3 else None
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
    hy0, hy1 = HOUSING_Y
    M.lathe(LIGHT_X, LIGHT_Z - 1.6, [(1.6, BOARD_Y), (1.6, BOARD_Y + 0.5), (0.75, BOARD_Y + 0.5), (0.75, hy0 + 0.2)],
            m_dark, n=32)
    M.aabox((LIGHT_X - 4.0, hy0, LIGHT_Z - 3.2), (LIGHT_X + 4.0, hy1, LIGHT_Z), m_dark)
    lamps = ((RED_C, m_red), (YELLOW_C, m_yellow), (GREEN_C, m_green)) if EP3 else ((RED_C, m_red), (GREEN_C, m_green))
    for (cx, cy), mlamp in lamps:
        disc(M, cx, cy, LIGHT_Z + 0.02, LAMP_R, mlamp)
        ring(M, cx, cy, LIGHT_Z + 0.06, LAMP_R, LAMP_R + 0.45, 0.06, m_dark)
        visor(M, cx, cy, LIGHT_Z, LAMP_R + 0.5, m_dark)
    M.aabox((LIGHT_X - 4.2, hy1, LIGHT_Z - 3.4), (LIGHT_X + 4.2, hy1 + 0.5, LIGHT_Z + 0.2), m_brass)
    # the jar on a stand beside it
    M.mark("jar_stand")
    jx, _, jz = JAR_POS
    M.aabox((jx - 7.5, 0.0, jz - 7.5), (jx + 7.5, JAR_STAND, jz + 7.5), m_dark)
    M.aabox((jx - 7.9, JAR_STAND - 0.5, jz - 7.9), (jx + 7.9, JAR_STAND, jz + 7.9), m_brass)
    M.mark("jar")
    add_jar(M)
    M.mark("end")
    return M


def tint(c, k, base):
    """c mixed toward the grey level base by 1 - k (sRGB 0..255)."""
    return tuple(int(round(k * v + (1 - k) * base)) for v in c)


def build_mesh_ep2():
    """Episode 2: a dark walnut board, one felt lane per marble in a dark shade of its colour, white rails that
    glow (OID_RAIL), pastel start pads, the checkered finish and a start gantry with five round lamps. No jar: the
    wider board and the closer camera leave no room for it."""
    M = Mesh()
    m_wood = M.mat(srgb2lin((92, 58, 38)), 0.9, 0.22, OID_WOOD)
    m_rail = M.mat(srgb2lin((214, 220, 228)), 0.9, 0.22, OID_RAIL)
    m_line = M.mat(srgb2lin((246, 246, 240)), 0.4, 0.5, OID_LINE)
    m_finw = M.mat(srgb2lin((246, 246, 240)), 0.4, 0.5, OID_FINW)
    m_finb = M.mat(srgb2lin((24, 24, 28)), 0.4, 0.5, OID_FINB)
    m_dark = M.mat(srgb2lin((26, 28, 34)), 0.9, 0.25, OID_DARK)
    m_brass = M.mat(srgb2lin((224, 172, 84)), 1.5, 0.16, OID_BRASS)
    m_lamps = [M.mat(srgb2lin((34, 36, 42)), 1.6, 0.08, OID_LAMP0 + k) for k in range(N_LAMPS)]
    m_lanes = [M.mat(srgb2lin(tint(c, 0.36, 22)), 0.12, 0.85, OID_LANE0 + k) for k, (_, c) in enumerate(TEAM)]
    m_pads = [M.mat(srgb2lin(tint(c, 0.62, 236)), 0.3, 0.6, OID_PAD0 + k) for k, (_, c) in enumerate(TEAM)]
    half = N_LANES * LANE_W / 2
    bw = half + 1.6
    M.mark("board")
    M.aabox((-bw, 0.0, Z_FAR), (bw, BOARD_Y, Z_NEAR), m_wood)
    M.mark("felt")
    for k in range(N_LANES):
        x0, x1 = -half + k * LANE_W, -half + (k + 1) * LANE_W
        M.flatquad((x0, FELT_Y, Z_NEAR - 0.5), (x1, FELT_Y, Z_NEAR - 0.5), (x1, FELT_Y, Z_BUMPER),
                   (x0, FELT_Y, Z_BUMPER), m_lanes[k])
    M.mark("rails")
    for k in range(N_LANES + 1):
        x = -half + k * LANE_W
        w = 0.55 if k in (0, N_LANES) else 0.30
        h = 1.25 if k in (0, N_LANES) else 0.62
        M.aabox((x - w / 2, BOARD_Y, Z_BUMPER), (x + w / 2, BOARD_Y + h, Z_NEAR - 0.5), m_rail)
    M.aabox((-half - 0.3, BOARD_Y, Z_BUMPER - 1.0), (half + 0.3, BOARD_Y + 1.6, Z_BUMPER), m_rail)
    y = FELT_Y + 0.012
    for k in range(N_LANES):
        M.mark(f"start_pad_{TEAM[k][0].lower()}")
        x = lane_x(k)
        a = LANE_W / 2 - 0.35
        M.flatquad((x - a, y, Z_START + 1.5), (x + a, y, Z_START + 1.5), (x + a, y, Z_START - 1.5),
                   (x - a, y, Z_START - 1.5), m_pads[k])
    M.mark("start_line")
    M.flatquad((-half, y, Z_START_LINE + 0.3), (half, y, Z_START_LINE + 0.3), (half, y, Z_START_LINE - 0.3),
               (-half, y, Z_START_LINE - 0.3), m_line)
    M.mark("finish_line")
    nsq = 32
    sq = 2 * half / nsq
    rows = 2
    dz = (Z_FIN1 - Z_FIN0) / rows
    for r in range(rows):
        for c in range(nsq):
            x0 = -half + c * sq
            z0 = Z_FIN0 + r * dz
            m = m_finw if (r + c) % 2 == 0 else m_finb
            M.flatquad((x0, y, z0 + dz), (x0 + sq, y, z0 + dz), (x0 + sq, y, z0), (x0, y, z0), m)
    # the start gantry: two posts, a beam across the track, five round lamps with bezels and hoods
    M.mark("gantry")
    px = bw + 0.9
    for sx in (-1, 1):
        M.aabox((sx * px - 0.7, 0.0, GANTRY_Z - 0.7), (sx * px + 0.7, GANTRY_Y1, GANTRY_Z + 0.7), m_dark)
        M.aabox((sx * px - 1.3, 0.0, GANTRY_Z - 1.3), (sx * px + 1.3, 0.6, GANTRY_Z + 1.3), m_dark)
    M.aabox((-px - 0.7, GANTRY_Y0, GANTRY_Z - 1.0), (px + 0.7, GANTRY_Y1, GANTRY_Z + 1.0), m_dark)
    M.aabox((-px - 0.9, GANTRY_Y1, GANTRY_Z - 1.2), (px + 0.9, GANTRY_Y1 + 0.45, GANTRY_Z + 1.2), m_brass)
    zf = GANTRY_Z + 1.0
    for k in range(N_LAMPS):
        disc(M, LAMP_X[k], LAMP_Y, zf + 0.02, LAMP_R2, m_lamps[k])
        ring(M, LAMP_X[k], LAMP_Y, zf + 0.06, LAMP_R2, LAMP_R2 + 0.35, 0.06, m_dark)
        visor(M, LAMP_X[k], LAMP_Y, zf, LAMP_R2 + 0.4, m_dark, reach=1.4)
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
    marks = ({"gantryTop": (0, GANTRY_Y1, GANTRY_Z), "lamp": (0, LAMP_Y, GANTRY_Z + 1),
              "gantryPostR": (half + 2.5, 0, GANTRY_Z)} if EP2 else
             {"lightTop": (0, 27.1, LIGHT_Z), "redLamp": (0, RED_C[1], LIGHT_Z), "greenLamp": (0, GREEN_C[1], LIGHT_Z)})
    for name, p in {**marks,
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
