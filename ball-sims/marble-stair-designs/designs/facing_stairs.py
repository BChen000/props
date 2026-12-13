"""Two staircases facing each other: five tall wooden pillars step down to the right at the back, then the marble
leaps forward onto the top of five short wooden pillars in front, which step back down to the left, the other way,
into a glass dish on a wooden disc. Red and green Christmas caps, a wooden chute on two thin poles feeds the top
pillar, navy studio. Modelled on the "Two Marble Staircases Face Each Other" Short GJ sent on Dec 13 2026, with five
pillars a row instead of the reference's four and the caps alternating (GJ: always change some variable from the
thing you copy).

The design interface comes from pathbase.install(); every part pathbase draws dark (pillars, chute, posts, dish
base) is wood here.
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "marble-raytrace-kit"))
sys.path.insert(0, os.path.join(HERE, ".."))
import look
from look import (W, H, FPS, R, LIGHT_ANG, LIGHT_COL, SKY_Z, SKY_H, EXPOSURE, FLOOR_LIN, DARK_LIN, srgb2lin,
                  vignette, tonemap)
import meshkit as MK
from designs.pathbase import install
from designs.shapes import rrect

# ===================================================================== SETTINGS (shipped values)
NAME = "facing_stairs"
T = 10
N_ROW = 5                           # pillars in each row
STEP = 3.5                          # pillar spacing along a row
BACK_X0, BACK_Y = 0.0, (23.0, 20.6, 18.2, 15.8, 13.4)      # the tall row: x of its first pillar, cap tops
FRONT_X0, FRONT_Y = 15.9, (9.0, 7.4, 5.8, 4.2, 2.6)        # the short row, coming back the other way
FRONT_Z = 7.2                       # the short row stands this far in front of the tall one
HX, HZ, RAD = 1.45, 2.05, 0.55      # cap half sizes (along the row, across it) and corner radius


def tile_pos(k):
    if k < N_ROW:
        return (BACK_X0 + k * STEP, BACK_Y[k], 0.0)
    j = k - N_ROW
    return (FRONT_X0 - j * STEP, FRONT_Y[j], FRONT_Z)


def tile_shape(k, inset):
    x, _, z = tile_pos(k)
    return rrect(x, z, HX, HZ, RAD, 0.0, inset)


TILE_TH, BEVEL, PILLAR, ROD_R, TILE_RAD, COL_INSET = 1.0, 0.3, "column", 0.16, 1.0, 0.16
JAR_GAP, JAR_R, JAR_BASE, JAR_TOP = 7.2, 5.0, 0.55, 3.4
FEED_LEN = 26.0
HOP_APEX, DY_REF = 1.6, 2.4
BPM = 150.0
_XMAS = [(225, 40, 46), (52, 178, 70)] * 5
_MARBLES = [(150, 70, 230), (240, 80, 200), (250, 200, 40), (60, 190, 240), (246, 246, 246), (250, 120, 60),
            (90, 210, 120), (70, 110, 245)]
PALETTES = {"xmas": dict(keys=_XMAS, marbles=_MARBLES)}
ROUND_PALETTES = ["xmas"] * 5
BASE_GLOW = 0.22
WOOD_SRGB = (196, 138, 62)          # the pillars, chute, posts and the dish's disc
CAM_TARGET = np.array([8.2, 13.6, 3.6])
CAM_AZ = math.radians(62.0)
CAM_EL = math.radians(30.0)
CAM_DIST = 100.0
CAM_FOVY = math.radians(30.0)
FOG_START, FOG_DIST = 200.0, 140.0
LOOK = {"hue": 8.0, "sat": 1.9, "bright": 0.52}    # navy studio

PALETTE = os.environ.get("PALETTE", ROUND_PALETTES[0])
BPM = float(os.environ.get("MARBLE_BPM", str(BPM)))
# ================================================================= END SETTINGS

install(globals())
_build = build_mesh


def build_mesh(tile_alb=None):
    keep = look.DARK_LIN
    look.DARK_LIN = np.array(srgb2lin(WOOD_SRGB))
    try:
        return _build(tile_alb)
    finally:
        look.DARK_LIN = keep
