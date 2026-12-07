"""Giant steps: 12 huge glowing blocks stacked like a giant's staircase, each one standing on its own block to the
floor and dropping a whole marble-and-a-half to the next, so every hop is a big leap, into a wide glass bowl."""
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
NAME = "giant_steps"
T = 12
DX, DY, Y_LAST = 3.6, 2.2, 3.0


def tile_pos(k):
    return (k * DX, Y_LAST + (T - 1 - k) * DY, 0.0)


def tile_shape(k, inset):
    x, _, z = tile_pos(k)
    hx, hz = 1.8 - inset, 3.4 - inset
    return [(x - hx, z + hz), (x + hx, z + hz), (x + hx, z - hz), (x - hx, z - hz)]


TILE_TH, BEVEL, PILLAR, ROD_R, TILE_RAD, COL_INSET = 1.6, 0.16, "column", 0.15, 1.3, 0.05
JAR_GAP, JAR_R, JAR_BASE, JAR_TOP = 6.4, 4.6, 0.6, 4.6
HOP_APEX, DY_REF = 1.9, DY
BPM = 140.0
PALETTES = {
    "royal": dict(keys=[(255, 210, 90), (255, 140, 80), (220, 80, 130), (130, 80, 220)],
                  marbles=[(246, 246, 246), (255, 210, 80), (220, 90, 140), (140, 100, 240), (90, 200, 255),
                           (255, 150, 90)]),
    "holly": dict(keys=[(255, 90, 90), (255, 240, 220), (90, 210, 130), (40, 160, 90)],
                  marbles=[(246, 246, 246), (255, 80, 80), (80, 210, 120), (255, 215, 100), (255, 160, 160),
                           (150, 240, 170)]),
    "aurora": dict(keys=[(110, 255, 190), (90, 200, 255), (150, 120, 255), (255, 120, 220)],
                   marbles=[(246, 246, 246), (110, 255, 190), (90, 180, 255), (170, 120, 255), (255, 130, 220),
                            (255, 230, 130)]),
}
ROUND_PALETTES = ["royal", "holly", "aurora"]
BASE_GLOW = 0.16
CAM_TARGET = np.array([23.0, 12.0, 0.0])
CAM_AZ = math.radians(62.0)
CAM_EL = math.radians(20.0)
CAM_DIST = 124.0
CAM_FOVY = math.radians(30.0)
FOG_START, FOG_DIST = 170.0, 120.0
LOOK = {"hue": 40.0, "sat": 1.1, "bright": 0.26}     # deep indigo studio

PALETTE = os.environ.get("PALETTE", ROUND_PALETTES[0])
BPM = float(os.environ.get("MARBLE_BPM", str(BPM)))
# ================================================================= END SETTINGS

install(globals())
