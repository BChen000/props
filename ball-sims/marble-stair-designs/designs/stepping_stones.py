"""Stepping stones: 20 round stone-like discs on round columns, each lower than the last, that meander left and
right across the floor like stones across a stream, down to a glass jar."""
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

# ===================================================================== SETTINGS (shipped values)
NAME = "stepping_stones"
T = 20
DX, DY, Y_LAST = 2.7, 0.85, 1.6
SWAY, SWAY_K = 5.5, 0.55


def tile_pos(k):
    return (k * DX, Y_LAST + (T - 1 - k) * DY, SWAY * math.sin(k * SWAY_K))


def tile_shape(k, inset):
    x, _, z = tile_pos(k)
    return MK.polygon(x, z, 1.75 + 0.18 * math.sin(k * 1.7), 28, k * 0.4, inset)


TILE_TH, BEVEL, PILLAR, ROD_R, TILE_RAD, COL_INSET = 0.55, 0.14, "column", 0.15, 1.0, 0.18
JAR_GAP, JAR_R, JAR_BASE, JAR_TOP = 5.4, 4.0, 0.5, 4.4
HOP_APEX, DY_REF = 1.3, DY
BPM = 200.0
PALETTES = {
    "meadow": dict(keys=[(120, 230, 120), (200, 240, 90), (255, 220, 80), (255, 160, 90)],
                   marbles=[(246, 246, 246), (255, 120, 120), (255, 220, 90), (110, 180, 255), (200, 140, 255),
                            (255, 160, 80)]),
    "lagoon": dict(keys=[(70, 220, 220), (80, 170, 255), (130, 120, 255), (220, 120, 255)],
                   marbles=[(246, 246, 246), (90, 230, 230), (110, 150, 255), (230, 130, 255), (255, 230, 130),
                            (140, 255, 170)]),
    "sunset": dict(keys=[(255, 210, 90), (255, 140, 80), (255, 90, 120), (190, 90, 220)],
                   marbles=[(246, 246, 246), (255, 200, 80), (255, 110, 100), (220, 100, 230), (120, 200, 255),
                            (255, 160, 200)]),
}
ROUND_PALETTES = ["meadow", "lagoon", "sunset"]
BASE_GLOW = 0.18
CAM_TARGET = np.array([34.0, 5.0, 0.0])
CAM_AZ = math.radians(62.0)
CAM_EL = math.radians(36.0)
CAM_DIST = 124.0
CAM_FOVY = math.radians(30.0)
FOG_START, FOG_DIST = 170.0, 120.0
LOOK = {"hue": -110.0, "sat": 1.0, "bright": 0.34}   # deep green studio

PALETTE = os.environ.get("PALETTE", ROUND_PALETTES[0])
BPM = float(os.environ.get("MARBLE_BPM", str(BPM)))
# ================================================================= END SETTINGS

install(globals())
