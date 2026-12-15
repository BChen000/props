"""The rising staircase: the classic staircase upside down in time. Marbles roll off a low chute onto the bottom
step and hop UP 9 steps, one per beat, then leap onto a tall round platform with a glass rim at the top. Columns
under every step like the classic one; mint studio; seen from the other side of the classic angle (-125 degrees round, 22 up), so the
stairs climb to the right and away, and the platform stands at the top.
GJ asked for "the staircase inverted like the marbles go up onto a platform" (Dec 14 2026).

The hops are the classic ones played backwards: gravity is solved so each hop's apex is HOP_APEX above the higher
step, so a marble clears every step edge on the way up.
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
NAME = "rising_stairs"
T = 9
DX, DY, Y_FIRST = 3.1, 2.1, 2.4


def tile_pos(k):
    return (k * DX, Y_FIRST + k * DY, 0.0)


def tile_shape(k, inset):
    x, _, z = tile_pos(k)
    return rrect(x, z, 1.45, 3.4, 0.7, 0.0, inset)


TILE_TH, BEVEL, PILLAR, ROD_R, TILE_RAD, COL_INSET = 0.8, 0.22, "column", 0.16, 1.2, 0.3
JAR_GAP, JAR_R = 7.6, 4.6
JAR_BASE = Y_FIRST + (T - 1) * DY + 1.4       # the platform: a little above the top step
JAR_TOP = JAR_BASE + 3.2
FEED_LEN = 26.0
HOP_APEX, DY_REF = 1.7, DY
BPM = 150.0
_MARBLES = [(246, 246, 246), (250, 95, 95), (90, 205, 235), (250, 205, 80), (165, 130, 245), (100, 205, 130),
            (250, 150, 70), (80, 135, 245), (245, 120, 165), (200, 240, 255)]
PALETTES = {
    "climb": dict(keys=[(150, 82, 228), (44, 118, 238), (28, 196, 204), (36, 190, 96), (150, 214, 48),
                        (250, 206, 38), (250, 138, 28), (238, 52, 52)], marbles=_MARBLES),
    "candy": dict(keys=[(255, 120, 190), (255, 255, 255), (255, 80, 110)], marbles=_MARBLES),
    "gold": dict(keys=[(200, 120, 40), (255, 215, 90), (255, 245, 200)], marbles=_MARBLES),
}
ROUND_PALETTES = ["climb", "candy", "gold", "climb", "candy"]
BASE_GLOW = 0.14
CAM_TARGET = np.array([13.5, 12.0, 0.5])
CAM_AZ = math.radians(-125.0)
CAM_EL = math.radians(22.0)
CAM_DIST = 124.0
CAM_FOVY = math.radians(30.0)
FOG_START, FOG_DIST = 200.0, 140.0
LOOK = {"hue": -95.0, "sat": 0.75, "bright": 1.05}   # mint studio

PALETTE = os.environ.get("PALETTE", ROUND_PALETTES[0])
BPM = float(os.environ.get("MARBLE_BPM", str(BPM)))
# ================================================================= END SETTINGS

install(globals())
