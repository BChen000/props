"""The slalom staircase: 20 diamond tiles on diamond columns that switch from left to right on every step, so
every marble zigzags down in a slalom, seen from the bottom of the stairs looking up, into a glass jar."""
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
NAME = "diamond_slalom"
T = 20
DX, DY, Y_LAST, SIDE = 1.9, 1.1, 5.0, 2.3


def tile_pos(k):
    return (k * DX, Y_LAST + (T - 1 - k) * DY, SIDE * (1 if k % 2 == 0 else -1))


def tile_shape(k, inset):
    x, _, z = tile_pos(k)
    return MK.polygon(x, z, 2.0, 4, 0.0, inset)


TILE_TH, BEVEL, PILLAR, ROD_R, TILE_RAD, COL_INSET = 0.6, 0.10, "column", 0.15, 0.9, 0.3
JAR_GAP, JAR_R, JAR_BASE, JAR_TOP = 4.8, 3.6, 0.6, 5.6
HOP_APEX, DY_REF = 1.3, DY
BPM = 190.0
PALETTES = {
    "fire": dict(keys=[(255, 230, 90), (255, 150, 60), (255, 80, 80), (230, 60, 140)],
                 marbles=[(246, 246, 246), (255, 200, 70), (255, 110, 80), (255, 90, 160), (120, 200, 255),
                          (190, 140, 255)]),
    "jungle": dict(keys=[(230, 255, 110), (120, 235, 120), (60, 210, 170), (60, 160, 220)],
                   marbles=[(246, 246, 246), (180, 255, 100), (90, 220, 150), (80, 180, 240), (255, 220, 90),
                            (255, 140, 120)]),
    "berry": dict(keys=[(255, 120, 190), (200, 100, 255), (120, 110, 255), (90, 200, 255)],
                  marbles=[(246, 246, 246), (255, 110, 180), (180, 110, 255), (90, 160, 255), (255, 200, 120),
                           (120, 255, 200)]),
}
ROUND_PALETTES = ["fire", "jungle", "berry"]
BASE_GLOW = 0.18
CAM_TARGET = np.array([18.0, 12.0, 0.0])
CAM_AZ = math.radians(70.0)
CAM_EL = math.radians(24.0)
CAM_DIST = 100.0
CAM_FOVY = math.radians(30.0)
FOG_START, FOG_DIST = 170.0, 120.0
LOOK = {"hue": -160.0, "sat": 0.9, "bright": 0.30}    # warm cocoa studio

PALETTE = os.environ.get("PALETTE", ROUND_PALETTES[0])
BPM = float(os.environ.get("MARBLE_BPM", str(BPM)))
# ================================================================= END SETTINGS

install(globals())
