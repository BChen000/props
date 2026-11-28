"""The Marble Drop HQ peg board as boxes for boxtrace (the raytrace kit's path tracer, copied here with room for 256
boxes): maple back board, walnut rails, sign and bin walls, brass diamond pegs, sloped bin floors with dark drain
slots, and a plinth, standing in the kit's blue studio. The camera frames the board in the middle 9:16 strip of a
16:9 stream frame, a little from the right and above, so the pegs show their depth."""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.environ.get("RAYTRACE_KIT") or next(
    (p for p in (os.path.join(HERE, "..", "marble-raytrace-kit"),
                 os.path.join(HERE, "..", "props", "ball-sims", "marble-raytrace-kit")) if os.path.isdir(p)),
    os.path.join(HERE, "..", "marble-raytrace-kit"))
sys.path.insert(0, KIT)
import look  # noqa: E402
from look import (FPS, R, LIGHT_ANG, LIGHT_COL, SKY_Z, SKY_H, EXPOSURE, FLOOR_LIN, srgb2lin, vignette,  # noqa
                  tonemap)
import board as B  # noqa: E402

W, H = (960, 540) if os.environ.get("PREVIEW") else (1920, 1080)

BOARD_SRGB = (238, 192, 132)     # warm maple
RAIL_SRGB = (150, 96, 56)        # walnut
BASE_SRGB = (112, 68, 38)        # darker walnut plinth
PEG_SRGB = (212, 160, 48)        # brass
SIGN_SRGB = (24, 30, 64)         # the sign's dark navy face, where the title goes
PIT_SRGB = (6, 6, 8)             # drain slots

VALUE_SRGB = {100: (232, 176, 40), 50: (226, 84, 150), 30: (140, 92, 214), 10: (62, 118, 214), 5: (46, 170, 150)}

OID_BOARD, OID_RAIL, OID_BASE, OID_SIGN, OID_SIGN_FACE, OID_WALL, OID_FLOOR, OID_PIT, OID_BUMP = 1, 2, 3, 4, 5, 6, 7, 8, 9
OID_BIN0 = 10                    # the painted panel at the back of each bin: 10 .. 18
OID_PEG0 = 20                    # pegs get their own ids, 20 .. 20 + len(PEGS) - 1

CAM_AZ = math.radians(8.0)
CAM_EL = math.radians(6.0)
CAM_FOVY = math.radians(26.0)
CAM_SHIFT = (0.0, 0.0)
FRAME_H = 82.0                   # board units visible top to bottom at the target
FOG_START, FOG_DIST = 400.0, 200.0
CAM_TARGET = np.array([0.0, B.BOARD_TOP / 2 - 0.8, B.Z_MARBLE])
CAM_DIST = (FRAME_H / 2) / math.tan(CAM_FOVY / 2)


def camera():
    return look.camera_from(CAM_TARGET, CAM_AZ, CAM_EL, CAM_DIST)


def light_dir():
    return look.light_dir_for(camera())


def project(p, w=None, h=None):
    return look.project_with(camera(), CAM_FOVY, CAM_SHIFT, p, w or W, h or H)


def boxes():
    out = []

    def box(mn, mx, srgb, gloss, rough, oid, rot=0.0, piv=(0.0, 0.0, 0.0)):
        out.append(dict(mn=list(map(float, mn)), mx=list(map(float, mx)), alb=list(map(float, srgb2lin(srgb))),
                        gloss=float(gloss), rough=float(rough), oid=int(oid), rot=float(rot),
                        piv=list(map(float, piv))))

    d = B.PEG_DEPTH
    hx = B.HALF
    rx = B.HALF + B.RAIL_T
    ox = B.OUTER_X
    box((-ox, 0.0, -B.BOARD_T), (ox, B.BOARD_TOP, 0.0), BOARD_SRGB, 0.12, 0.55, OID_BOARD)
    box((-ox - B.PLINTH_OVER, 0.0, -B.BOARD_T - 0.4), (ox + B.PLINTH_OVER, B.PLINTH_TOP, d + B.PLINTH_FRONT),
        BASE_SRGB, 0.2, 0.5, OID_BASE)
    for sx in (-1, 1):
        box((min(sx * hx, sx * rx), B.PLINTH_TOP, 0.0), (max(sx * hx, sx * rx), B.HEADER_Y0, d), RAIL_SRGB, 0.18,
            0.5, OID_RAIL)
    box((-rx, B.HEADER_Y0, 0.0), (rx, B.TOP_Y, d), RAIL_SRGB, 0.18, 0.5, OID_SIGN)
    box((-hx + 0.7, B.HEADER_Y0 + 0.75, d), (hx - 0.7, B.TOP_Y - 0.75, d + 0.18), SIGN_SRGB, 0.35, 0.3,
        OID_SIGN_FACE)
    for x in B.WALL_X[1:-1]:
        box((x - B.WALL_T / 2, B.PLINTH_TOP, 0.0), (x + B.WALL_T / 2, B.BIN_TOP, d), RAIL_SRGB, 0.18, 0.5, OID_WALL)
    for (x0, y0, x1, y1) in B.FLOORS:
        length = math.hypot(x1 - x0, y1 - y0)
        ang = math.atan2(y1 - y0, x1 - x0)
        nx, ny = -math.sin(ang), math.cos(ang)
        px, py = (x0 + x1) / 2 - nx * B.FLOOR_T / 2, (y0 + y1) / 2 - ny * B.FLOOR_T / 2
        box((-length / 2 - 0.05, -B.FLOOR_T / 2, 0.0), (length / 2 + 0.05, B.FLOOR_T / 2, d), RAIL_SRGB, 0.18, 0.5,
            OID_FLOOR, ang, (px, py, 0.0))
    for k in range(B.BINS):
        x0 = B.WALL_X[k] + (B.WALL_T / 2 if k > 0 else 0.0)
        x1 = B.WALL_X[k + 1] - (B.WALL_T / 2 if k < B.BINS - 1 else 0.0)
        box((x0, B.PLINTH_TOP, 0.0), (x1, B.BIN_TOP - 0.25, 0.06), VALUE_SRGB[B.VALUES[k]], 0.25, 0.4, OID_BIN0 + k)
    for cx in B.BIN_X:
        box((cx - B.SLOT / 2 - 0.1, B.PLINTH_TOP - 0.8, 0.0), (cx + B.SLOT / 2 + 0.1, B.PLINTH_TOP + 0.02, d + 0.01),
            PIT_SRGB, 0.0, 0.9, OID_PIT)
    a = B.PEG_HALF
    for i, (x, y, _) in enumerate(B.PEGS):
        box((-a, -a, 0.0), (a, a, d), PEG_SRGB, 0.85, 0.25, OID_PEG0 + i, math.pi / 4, (x, y, 0.0))
    b = B.BUMP_HALF / math.sqrt(2) * 1.0
    for (x, y, _) in B.BUMPS:
        box((-b, -b, 0.0), (b, b, d), RAIL_SRGB, 0.18, 0.5, OID_BUMP, math.pi / 4, (x, y, 0.0))
    assert len(out) <= 256 and OID_PEG0 + len(B.PEGS) < 255, (len(out), len(B.PEGS))
    return out


def write_scene(path, w, h, ns, na):
    with open(path, "w") as f:
        look.write_scene_header(f, camera(), CAM_FOVY, CAM_SHIFT, w, h, ns, na, FOG_START, FOG_DIST)
        look.write_boxes(f, boxes())


if __name__ == "__main__":
    print("pegs", len(B.PEGS), "bumps", len(B.BUMPS), "boxes", len(boxes()), "rows", B.ROW_Y[0], "..", B.ROW_Y[-1],
          "drop", B.DROP_Y, "top", B.TOP_Y, "cam dist", round(CAM_DIST, 1))
    for name, p in {"board top-left": (-B.OUTER_X, B.BOARD_TOP, 0), "board bottom-right": (B.OUTER_X, 0, 0),
                    "plinth front-left": (-B.OUTER_X - B.PLINTH_OVER, 0, B.PEG_DEPTH + B.PLINTH_FRONT),
                    "plinth front-right": (B.OUTER_X + B.PLINTH_OVER, 0, B.PEG_DEPTH + B.PLINTH_FRONT),
                    "marble at centre": (0, 40, B.Z_MARBLE), "marble 1 R right": (1, 40, B.Z_MARBLE)}.items():
        x, y, _ = project(p)
        print(f"{name:20s} ({x:7.1f}, {y:7.1f})")
