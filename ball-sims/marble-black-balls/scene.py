"""The set as boxes, for ../../shared/glb-export (marble_box_set): the walnut platform with its rails, the apron,
the shelf with eight pads, and the first 30 rows of the tile treadmill with a few holes, in the renderer's units
(a marble's radius is 1, Y up). The renderer itself builds the same set in render.c from settings.py.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import settings as S  # noqa: E402

ROWS = 30
HOLES = {(3, 2), (5, 6), (8, 1), (8, 4), (11, 3), (11, 5), (14, 0), (14, 6), (17, 2), (17, 7)}


def boxes():
    wood, tile = list(S.srgb2lin(S.WOOD_SRGB)), list(S.srgb2lin(S.TILE_SRGB))
    dark = [0.03, 0.032, 0.038]
    z_far = -ROWS * S.T
    out = []

    def box(mn, mx, alb, rough=0.5):
        out.append(dict(mn=mn, mx=mx, alb=alb, rough=rough, rot=0.0, piv=(0, 0, 0), oid=0))

    x0, x1, y0, y1, _, z1 = S.RAIL
    box((x0, y0, z_far), (x1, y1, z1), wood, 0.4)
    box((-x1, y0, z_far), (-x0, y1, z1), wood, 0.4)
    a0, a1, az0, az1, axh = S.APRON
    box((-axh, a0, az0), (axh, a1, az1), wood, 0.4)
    s0, s1, sz0, sz1, sxh = S.SHELF
    box((-sxh, s0, sz0), (sxh, s1, sz1), wood, 0.4)
    box((-S.LHW, y0 - 0.3, z_far), (S.LHW, y0, 0.0), dark, 0.8)
    r = S.PAD_R * 0.88
    for k in range(S.NCOL):
        px = S.pad_x(k)
        box((px - r, S.PAD_Y0, S.PAD_Z - r), (px + r, S.PAD_Y1, S.PAD_Z + r), dark, 0.2)
    g = S.GAP / 2
    for row in range(ROWS):
        z0 = -(row + 1) * S.T
        for c in range(S.NCOL):
            if (row, c) in HOLES:
                continue
            cx0 = c * S.T - S.LHW
            box((cx0 + g, -S.HT, z0 + g), (cx0 + S.T - g, 0.0, z0 + S.T - g), tile, 0.3)
    return out
