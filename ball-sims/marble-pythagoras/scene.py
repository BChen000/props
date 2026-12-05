"""Pythagoras with marbles: a walnut board with a right triangle in the middle (sides 3, 4 and 5 marbles long, a
brass mark in its square corner) and a square tray of marble cells on each side: 3 x 3 with a red rim, 4 x 4 with a
blue rim and 5 x 5 with a gold rim on the long side. Marbles fill the two small trays, then hop one by one into the
big one and fill it exactly: 9 + 16 = 25, the red ones as a 3 x 3 block in its corner and the blue ones round them.
It explains a^2 + b^2 = c^2 with no words.

Triangle mesh for ../marble-raytrace-kit/meshtrace.c (Y up, Z toward the camera, marble radius = 1 unit). The board
lies flat; "board coordinates" (u right, v away from the camera) map to x = u, z = -v.
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PROPS = os.environ.get("PROPS", os.path.normpath(os.path.join(HERE, "..", "..")))   # the repo root
KIT = os.path.join(PROPS, "ball-sims", "marble-raytrace-kit")
sys.path.insert(0, KIT)
import look

look.set_hue(float(os.environ.get("HUE", "-110")), float(os.environ.get("SAT", "0.9")),
             float(os.environ.get("BRIGHT", "0.60")))
from look import (W, H, FPS, R, LIGHT_ANG, LIGHT_COL, SKY_Z, SKY_H, EXPOSURE, FLOOR_LIN, DARK_LIN,  # noqa: E402
                  srgb2lin, vignette, tonemap)
from meshkit import Mesh                                                                            # noqa: E402

# ===================================================================== SETTINGS
A, B = 3, 4                    # the legs, in marbles (the long side is 5)
CELL = 2.16                    # cell size (a marble is 2 across)
RED = (236, 54, 60)            # marbles of the a-square
BLUE = (48, 112, 240)          # marbles of the b-square
RIM = {"a": (226, 64, 70), "b": (58, 118, 236), "c": (236, 186, 70)}
BOARD_Y = 2.0                  # top of the board
FELT_Y = BOARD_Y + 0.05        # the cells' floor
RIM_H = 0.75
RIM_W = 0.42
CENTRE = np.array([-4.2, -3.2])     # board coordinates of the right-angle corner, so the figure sits centred
G = 60.0

OID_CELL_A, OID_CELL_B, OID_CELL_C = 1, 2, 3        # the felt of each tray (glows in the tray's colour)
OID_RIM_A, OID_RIM_B, OID_RIM_C = 4, 5, 6
OID_WOOD, OID_BRASS, OID_DARK, OID_TRI = 40, 41, 42, 43

CAM_TARGET = np.array([float(os.environ.get("CAM_TX", "0.0")), 2.0, float(os.environ.get("CAM_TZ", "-0.5"))])
CAM_AZ = math.radians(float(os.environ.get("CAM_AZ", "0")))
CAM_EL = math.radians(float(os.environ.get("CAM_EL", "62")))
CAM_DIST = float(os.environ.get("CAM_DIST", "82"))
CAM_FOVY = math.radians(30.0)
CAM_SHIFT = (0.0, float(os.environ.get("CAM_SY", "0.0")))
FOG_START, FOG_DIST = 400.0, 300.0
# ================================================================= END SETTINGS

C_ = int(round(math.hypot(A, B)))
LA, LB, LC = A * CELL, B * CELL, C_ * CELL
O_ = CENTRE                                  # right angle
P_ = CENTRE + np.array([LB, 0.0])            # end of leg b (along u)
Q_ = CENTRE + np.array([0.0, LA])            # end of leg a (along v)
U_C = (Q_ - P_) / LC                         # along the long side, from P to Q
N_C = np.array([LA, LB]) / LC                # out of the triangle, across the long side


def to3(uv, y):
    return np.array([uv[0], y, -uv[1]])


def square(name):
    """Corner and two edge directions (unit, board coordinates) of tray name ("a", "b" or "c"), and its size."""
    if name == "a":
        return O_, np.array([-1.0, 0.0]), np.array([0.0, 1.0]), A
    if name == "b":
        return O_, np.array([1.0, 0.0]), np.array([0.0, -1.0]), B
    return P_, U_C, N_C, C_


def cell(name, i, j):
    """Marble centre resting in cell (i, j) of tray name."""
    o, e1, e2, n = square(name)
    uv = o + (i + 0.5) * CELL * e1 + (j + 0.5) * CELL * e2
    return to3(uv, FELT_Y + R)


def camera():
    return look.camera_from(CAM_TARGET, CAM_AZ, CAM_EL, CAM_DIST)


def light_dir():
    return look.light_dir_for(camera())


def project(p, w=W, h=H):
    return look.project_with(camera(), CAM_FOVY, CAM_SHIFT, p, w, h)


def build_mesh():
    M = Mesh()
    m_wood = M.mat(srgb2lin((118, 72, 42)), 0.9, 0.24, OID_WOOD)
    m_edge = M.mat(srgb2lin((84, 50, 30)), 0.9, 0.26, OID_WOOD)
    m_brass = M.mat(srgb2lin((228, 178, 88)), 1.5, 0.15, OID_BRASS)
    m_tri = M.mat(srgb2lin((236, 222, 196)), 0.6, 0.35, OID_TRI)
    m_cell = {"a": M.mat(srgb2lin((54, 36, 40)), 0.15, 0.85, OID_CELL_A),
              "b": M.mat(srgb2lin((36, 40, 56)), 0.15, 0.85, OID_CELL_B),
              "c": M.mat(srgb2lin((52, 46, 34)), 0.15, 0.85, OID_CELL_C)}
    m_rim = {"a": M.mat(srgb2lin(RIM["a"]), 1.0, 0.2, OID_RIM_A), "b": M.mat(srgb2lin(RIM["b"]), 1.0, 0.2, OID_RIM_B),
             "c": M.mat(srgb2lin(RIM["c"]), 1.4, 0.15, OID_RIM_C)}
    m_grid = M.mat(srgb2lin((24, 20, 20)), 0.4, 0.5, OID_DARK)
    # the board: a big walnut slab with a darker edge
    M.mark("board")
    pts = np.array([to3(cell(nm, i, j)[[0, 2]] * [1, -1], 0) for nm in "abc" for i in (0, square(nm)[3] - 1)
                    for j in (0, square(nm)[3] - 1)])
    u0, u1 = pts[:, 0].min() - 3.6, pts[:, 0].max() + 3.6
    z0, z1 = pts[:, 2].min() - 3.6, pts[:, 2].max() + 3.6
    M.aabox((u0, 0.0, z0), (u1, BOARD_Y, z1), m_wood)
    M.aabox((u0 - 0.5, 0.0, z0 - 0.5), (u1 + 0.5, BOARD_Y - 0.5, z1 + 0.5), m_edge)
    # the triangle: a raised ivory plate with a brass right-angle mark
    M.mark("triangle")
    inset = 0.35
    tri = [O_ + np.array([inset, inset]), P_ + np.array([-inset * 2.4, inset]), Q_ + np.array([inset, -inset * 2.4])]
    M.extrude([(p[0], p[1]) for p in tri], 0.0, 1.0, m_tri)       # built in (u, v) on z, then turned flat below
    _flatten_last(M, 2 * len(tri) + 2 * (len(tri) - 2), BOARD_Y, BOARD_Y + 0.35)
    k = 1.5
    for a, b in ((O_ + np.array([inset + k, inset]), O_ + np.array([inset + k, inset + k])),
                 (O_ + np.array([inset + k, inset + k]), O_ + np.array([inset, inset + k]))):
        M.segment_box(to3(a, BOARD_Y + 0.45), to3(b, BOARD_Y + 0.45), 0.13, 0.1, m_brass)
    # the trays: felt cells with a thin dark grid and a coloured rim
    for nm in "abc":
        M.mark(f"tray_{nm}")
        o, e1, e2, n = square(nm)
        L = n * CELL
        c = [o, o + L * e1, o + L * e1 + L * e2, o + L * e2]
        M.flatquad(*[to3(p, FELT_Y) for p in c], m_cell[nm])
        for t in range(1, n):
            for (a, b) in ((o + t * CELL * e1, o + t * CELL * e1 + L * e2), (o + t * CELL * e2, o + t * CELL * e2 + L * e1)):
                M.segment_box(to3(a, FELT_Y + 0.03), to3(b, FELT_Y + 0.03), 0.05, 0.03, m_grid)
        for a, b in zip(c, c[1:] + c[:1]):
            d = (b - a) / np.linalg.norm(b - a)
            out = np.array([d[1], -d[0]])
            if np.dot(out, (a + b) / 2 - (o + 0.5 * L * (e1 + e2))) < 0:
                out = -out
            a2, b2 = a - d * RIM_W + out * RIM_W / 2, b + d * RIM_W + out * RIM_W / 2
            M.segment_box(to3(a2, FELT_Y + RIM_H / 2), to3(b2, FELT_Y + RIM_H / 2), RIM_W / 2, RIM_H / 2, m_rim[nm])
    M.mark("end")
    return M


def _flatten_last(M, ntri, y0, y1):
    """Turns the last ntri triangles (an outline extruded along z from 0 to 1 in (u, v)) into a flat slab on the
    board: (u, v, z) -> (u, y0 + z * (y1 - y0), -v), normals likewise."""
    for i in range(len(M.tris) - ntri, len(M.tris)):
        t = list(M.tris[i])
        for c in range(3):
            u, v, z = t[3 * c:3 * c + 3]
            t[3 * c:3 * c + 3] = [u, y0 + z * (y1 - y0), -v]
            nu, nv, nz = t[9 + 3 * c:12 + 3 * c]
            t[9 + 3 * c:12 + 3 * c] = [nu, nz, -nv]
        M.tris[i] = tuple(t)


def write_scene(path, meshpath, w, h, ns, na):
    with open(path, "w") as f:
        look.write_scene_header(f, camera(), CAM_FOVY, CAM_SHIFT, w, h, ns, na, FOG_START, FOG_DIST)
        f.write(f"mesh {meshpath}\n")


if __name__ == "__main__":
    m = build_mesh()
    print("tris", len(m.tris))
    for name, p in {"O": to3(O_, BOARD_Y), "P": to3(P_, BOARD_Y), "Q": to3(Q_, BOARD_Y),
                    "a far": cell("a", A - 1, A - 1), "b near": cell("b", B - 1, B - 1),
                    "c far": cell("c", C_ - 1, C_ - 1)}.items():
        x, y, _ = project(p)
        print(f"{name}: ({x / W:.3f}, {y / H:.3f})")
    x0, _, _ = project((0, 3, 0)); x1, _, _ = project((1, 3, 0))
    print("marble radius px", round(abs(x1 - x0), 1))
