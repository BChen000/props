"""Falling Marbles, the sorting rack: an upright walnut rack with eight columns, two marbles wide, between brass
dividers, four on each side of a brass feed pillar. The fountain nozzle on top of the pillar throws every marble up
in an arc into the column of its colour, and a dark back panel lights up behind each column as its marbles land. Two walnut shelves hold the block: when the
rack is full they vanish one after the other and the whole rainbow block drops twice, to the bottom.

Triangle mesh for ../marble-raytrace-kit/meshtrace.c (Y up, Z toward the camera, marble radius = 1 unit).
build_mesh(shelves) builds the rack with the shelves named in `shelves` ("A" upper, "B" lower); the video traces it
three times: both shelves, only B, none.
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

look.set_hue(float(os.environ.get("HUE", "-40")), float(os.environ.get("SAT", "1.1")),
             float(os.environ.get("BRIGHT", "0.62")))
from look import (W, H, FPS, R, LIGHT_ANG, LIGHT_COL, SKY_Z, SKY_H, EXPOSURE, FLOOR_LIN, DARK_LIN,  # noqa: E402
                  srgb2lin, vignette, tonemap)
from meshkit import Mesh, arch_outline                                # noqa: E402

# ===================================================================== SETTINGS
# one colour per column, magenta through the warm colours to blue (sRGB)
COLORS = [(214, 40, 168), (246, 66, 120), (248, 92, 56), (250, 150, 32), (250, 208, 42), (142, 214, 52),
          (30, 196, 188), (44, 118, 242)]
COLS = len(COLORS)
ROWS = 8                       # rows of the full block (two marbles per row and column)
COL_IN = 4.08                  # inside width of a column (two marbles side by side, a little play)
DIV_T = 0.34                   # brass divider thickness
CENTER_W = 3.34                # the gap for the feed pillar between columns 3 and 4
PILLAR_R = 1.4
SLOT_DX = 1.02                 # left and right slot centres from the column centre
Z_BACK = -1.06                 # the back panel, just behind the marbles (their centres are at z = 0)
Z_FRONT = 1.3                  # front faces of the posts and dividers
FLOOR_Y = 4.4                  # the rack's bottom, inside (the plinth stands on the studio floor, y = 0)
SHELF_B = FLOOR_Y + 8.0        # top of the lower shelf
SHELF_A = FLOOR_Y + 16.0       # top of the upper shelf (the block is built on it)
SHELF_T = 0.8
DIV_TOP = SHELF_A + 2 * ROWS + 1.2
NOZZLE = np.array([0.0, DIV_TOP + 3.4, 0.0])     # where marbles leave the fountain
POST_W = 1.7                   # the rack's side posts
BACK_TOP = DIV_TOP + 17.0      # top of the back panel's arch
G = 60.0                       # toy gravity, units/s^2

OID_STRIP0 = 1                 # the back panel's strip behind each column (lights up in the column's colour)
OID_SHELF_A, OID_SHELF_B, OID_NOZZLE = 20, 21, 22
OID_WOOD, OID_BRASS, OID_DARK, OID_BACK = 40, 41, 42, 43

CAM_TARGET = np.array([float(os.environ.get("CAM_TX", "0.0")), float(os.environ.get("CAM_TY", "29.0")), 0.0])
CAM_AZ = math.radians(float(os.environ.get("CAM_AZ", "11")))
CAM_EL = math.radians(float(os.environ.get("CAM_EL", "5")))
CAM_DIST = float(os.environ.get("CAM_DIST", "150"))
CAM_FOVY = math.radians(30.0)
CAM_SHIFT = (0.0, float(os.environ.get("CAM_SY", "0.02")))
FOG_START, FOG_DIST = 400.0, 300.0
# ================================================================= END SETTINGS

W_IN = COLS * COL_IN + (COLS - 2) * DIV_T + CENTER_W


def col_x(k):
    """Centre of column k: four columns left of the feed pillar, four right."""
    h = COLS // 2
    d = CENTER_W / 2 + COL_IN / 2 + (k - h if k >= h else h - 1 - k) * (COL_IN + DIV_T)
    return d if k >= h else -d


def divider_xs():
    """Centres of the brass dividers (the pillar takes the middle one's place)."""
    h = COLS // 2
    return [col_x(k) + COL_IN / 2 + DIV_T / 2 for k in range(h - 1)] + \
           [col_x(k) - COL_IN / 2 - DIV_T / 2 for k in range(h + 1, COLS)]


def slot_pos(k, side, row, base=SHELF_A):
    """Marble centre of column k, side 0 (left) or 1 (right), row from the bottom of a block resting at base."""
    return np.array([col_x(k) + (SLOT_DX if side else -SLOT_DX), base + R + 2 * R * row, 0.0])


def camera():
    return look.camera_from(CAM_TARGET, CAM_AZ, CAM_EL, CAM_DIST)


def light_dir():
    return look.light_dir_for(camera())


def project(p, w=W, h=H):
    return look.project_with(camera(), CAM_FOVY, CAM_SHIFT, p, w, h)


def build_mesh(shelves=("A", "B")):
    M = Mesh()
    m_wood = M.mat(srgb2lin((112, 66, 38)), 0.9, 0.24, OID_WOOD)
    m_brass = M.mat(srgb2lin((226, 176, 86)), 1.5, 0.16, OID_BRASS)
    m_dark = M.mat(srgb2lin((30, 26, 30)), 0.9, 0.28, OID_DARK)
    m_back = M.mat(srgb2lin((30, 30, 52)), 0.5, 0.45, OID_BACK)
    m_strips = [M.mat(srgb2lin(tuple(int(0.24 * v + 0.76 * 34) for v in c)), 0.5, 0.45, OID_STRIP0 + k)
                for k, c in enumerate(COLORS)]
    m_shelf = {"A": M.mat(srgb2lin((120, 72, 42)), 0.9, 0.24, OID_SHELF_A),
               "B": M.mat(srgb2lin((120, 72, 42)), 0.9, 0.24, OID_SHELF_B)}
    m_noz = M.mat(srgb2lin((232, 186, 96)), 1.6, 0.12, OID_NOZZLE)
    x_out = W_IN / 2 + POST_W
    # plinth and the rack's bottom rail
    M.mark("plinth")
    M.aabox((-x_out - 2.6, 0.0, -4.4), (x_out + 2.6, 0.5, 4.0), m_dark)
    M.aabox((-x_out - 2.2, 0.5, -4.0), (x_out + 2.2, FLOOR_Y - 1.4, 3.6), m_wood)
    M.aabox((-x_out, FLOOR_Y - 1.4, Z_BACK - 0.8), (x_out, FLOOR_Y, Z_FRONT), m_wood)
    M.aabox((-x_out - 0.1, FLOOR_Y - 0.35, Z_FRONT), (x_out + 0.1, FLOOR_Y - 0.05, Z_FRONT + 0.12), m_brass)
    # back panel: an arched board, with a darker strip behind every column
    M.mark("back")
    arch = arch_outline(-x_out, x_out, DIV_TOP + 6.0, BACK_TOP - DIV_TOP - 6.0)
    outline = [(-x_out, FLOOR_Y - 1.4), (x_out, FLOOR_Y - 1.4)] + arch
    M.extrude(outline, Z_BACK - 0.8, Z_BACK - 0.02, m_back, m_side=m_wood)
    for k in range(COLS):
        x0, x1 = col_x(k) - COL_IN / 2, col_x(k) + COL_IN / 2
        M.flatquad((x0, FLOOR_Y, Z_BACK), (x1, FLOOR_Y, Z_BACK), (x1, DIV_TOP, Z_BACK), (x0, DIV_TOP, Z_BACK),
                   m_strips[k])
    for x, w in [(x, DIV_T) for x in divider_xs()] + [(0.0, CENTER_W)]:
        M.flatquad((x - w / 2, FLOOR_Y, Z_BACK), (x + w / 2, FLOOR_Y, Z_BACK),
                   (x + w / 2, DIV_TOP, Z_BACK), (x - w / 2, DIV_TOP, Z_BACK), m_back)
    # brass trim along the arch
    for (xa, ya), (xb, yb) in zip(arch[:-1], arch[1:]):
        M.segment_box((xa, ya, Z_BACK + 0.05), (xb, yb, Z_BACK + 0.05), 0.22, 0.22, m_brass, up=(0, 0, 1))
    # side posts with brass caps
    M.mark("posts")
    for s in (-1, 1):
        xa, xb = sorted((s * W_IN / 2, s * x_out))
        M.aabox((xa, FLOOR_Y - 1.4, Z_BACK - 0.8), (xb, DIV_TOP + 6.0, Z_FRONT), m_wood)
        M.aabox((xa - 0.12, DIV_TOP + 6.0, Z_BACK - 0.9), (xb + 0.12, DIV_TOP + 6.5, Z_FRONT + 0.12), m_brass)
    # dividers: brass bars from the bottom to above the full block, with round caps
    M.mark("dividers")
    for x in divider_xs():
        M.aabox((x - DIV_T / 2, FLOOR_Y, Z_BACK), (x + DIV_T / 2, DIV_TOP, Z_FRONT), m_brass)
        M.tube((x, DIV_TOP, Z_BACK), (x, DIV_TOP, Z_FRONT), DIV_T * 0.62, m_brass, n=16, caps=True)
    # the shelves
    for name in shelves:
        M.mark(f"shelf_{name.lower()}")
        y = SHELF_A if name == "A" else SHELF_B
        M.aabox((-W_IN / 2, y - SHELF_T, Z_BACK), (W_IN / 2, y, Z_FRONT - 0.1), m_shelf[name])
        M.aabox((-W_IN / 2, y - SHELF_T - 0.05, Z_FRONT - 0.1), (W_IN / 2, y - SHELF_T + 0.18, Z_FRONT + 0.02), m_brass)
    # the fountain: the brass feed pillar between the two halves, with a trumpet mouth on top that points up
    M.mark("fountain")
    nx, ny, _ = NOZZLE
    M.lathe((0.0, 0.0), [(PILLAR_R + 0.25, FLOOR_Y), (PILLAR_R + 0.25, FLOOR_Y + 0.6), (PILLAR_R, FLOOR_Y + 0.8),
                          (PILLAR_R, ny - 1.6), (PILLAR_R * 0.82, ny - 1.2)], m_brass, n=40)
    for y in (SHELF_B - SHELF_T / 2, SHELF_A - SHELF_T / 2, DIV_TOP - 0.4):
        M.lathe((0.0, 0.0), [(PILLAR_R + 0.02, y - 0.3), (PILLAR_R + 0.16, y - 0.2), (PILLAR_R + 0.16, y + 0.2),
                              (PILLAR_R + 0.02, y + 0.3)], m_dark, n=40)
    M.lathe((nx, 0.0), [(PILLAR_R * 0.82, ny - 1.25), (1.0, ny - 0.8), (1.25, ny - 0.35), (1.6, ny), (1.42, ny),
                        (1.08, ny - 0.3)], m_noz, n=48)
    M.mark("end")
    return M


def write_scene(path, meshpath, w, h, ns, na):
    with open(path, "w") as f:
        look.write_scene_header(f, camera(), CAM_FOVY, CAM_SHIFT, w, h, ns, na, FOG_START, FOG_DIST)
        f.write(f"mesh {meshpath}\n")


if __name__ == "__main__":
    m = build_mesh()
    print("tris", len(m.tris))
    x_out = W_IN / 2 + POST_W
    for name, p in {"archTop": (0, BACK_TOP, Z_BACK), "nozzle": tuple(NOZZLE), "plinthL": (-x_out - 2.6, 0.0, 4.0),
                    "plinthR": (x_out + 2.6, 0.0, 4.0), "floorMid": (0, FLOOR_Y, 0), "shelfA": (0, SHELF_A, 0),
                    "blockTopA": (0, SHELF_A + 2 * ROWS, 0)}.items():
        x, y, _ = project(p)
        print(f"{name}: ({x / W:.3f}, {y / H:.3f})")
    x0, _, _ = project((0, 20, 0)); x1, _, _ = project((1, 20, 0))
    print("marble radius px", round(abs(x1 - x0), 1))
