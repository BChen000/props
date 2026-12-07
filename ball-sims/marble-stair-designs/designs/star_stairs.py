"""The star staircase: 24 five-pointed star tiles, each on one thin rod, winding down in a gentle S toward a glass
jar under a night sky studio. The marbles hop from star to star."""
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
NAME = "star_stairs"
T = 24
DX, DY, Y_LAST = 2.35, 1.0, 7.5
SWAY, SWAY_K = 4.2, 0.36


def tile_pos(k):
    return (k * DX, Y_LAST + (T - 1 - k) * DY, SWAY * math.sin(k * SWAY_K))


def tile_shape(k, inset):
    x, _, z = tile_pos(k)
    return MK.star(x, z, 2.35 - inset * 1.6, 1.25 - inset, 5, math.pi / 2 + k * 0.21)


TILE_TH, BEVEL, PILLAR, ROD_R, TILE_RAD = 0.42, 0.10, "rod", 0.14, 1.1
JAR_GAP, JAR_R, JAR_BASE, JAR_TOP = 4.8, 3.6, 0.6, 6.4
HOP_APEX, DY_REF = 1.2, DY
BPM = 150.0
PALETTES = {
    "moonlight": dict(keys=[(255, 236, 150), (255, 214, 110), (190, 220, 255), (140, 170, 255)],
                      marbles=[(246, 246, 246), (255, 214, 90), (150, 200, 255), (255, 170, 210), (190, 160, 255)]),
    "starlight": dict(keys=[(170, 140, 255), (120, 200, 255), (130, 255, 220), (255, 250, 200)],
                      marbles=[(246, 246, 246), (120, 220, 255), (200, 150, 255), (140, 255, 200), (255, 230, 140)]),
    "galaxy": dict(keys=[(255, 110, 200), (190, 110, 255), (110, 140, 255), (90, 230, 255)],
                   marbles=[(246, 246, 246), (255, 120, 200), (170, 120, 255), (90, 200, 255), (255, 210, 120)]),
}
ROUND_PALETTES = ["moonlight", "starlight", "galaxy"]
BASE_GLOW = 0.24
CAM_TARGET = np.array([31.0, 12.0, 1.0])
CAM_AZ = math.radians(60.0)
CAM_EL = math.radians(24.0)
CAM_DIST = 124.0
CAM_FOVY = math.radians(30.0)
FOG_START, FOG_DIST = 170.0, 120.0
LOOK = {"hue": 15.0, "sat": 1.2, "bright": 0.22}     # midnight blue studio

PALETTE = os.environ.get("PALETTE", ROUND_PALETTES[0])
BPM = float(os.environ.get("MARBLE_BPM", str(BPM)))
# ================================================================= END SETTINGS

install(globals())
