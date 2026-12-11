"""The octagon S: 22 octagon tiles on octagon columns come down an S curve from far back right up to the camera,
so the marbles grow as they hop toward you, into a glass jar in front; galaxy purple and blue, ice, then gold, on
a deep violet studio."""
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
from designs.shapes import heart, pill, rrect

# ===================================================================== SETTINGS (shipped values)
NAME = "octagon_s"
T = 22
DZ, DY, Y_LAST, SWAY, Z0 = 2.05, 0.78, 2.2, 6.2, -44.0


def tile_pos(k):
    u = k / (T - 1)
    return (SWAY * math.sin(2 * math.pi * u * 1.0), Y_LAST + (T - 1 - k) * DY, Z0 + k * DZ)


def tile_shape(k, inset):
    x, _, z = tile_pos(k)
    return MK.polygon(x, z, 1.85, 8, math.pi / 8, inset)


TILE_TH, BEVEL, PILLAR, ROD_R, TILE_RAD, COL_INSET = 0.6, 0.12, "column", 0.15, 0.95, 0.3
JAR_GAP, JAR_R, JAR_BASE, JAR_TOP = 5.0, 4.3, 0.5, 4.6
FEED_LEN = 14.0
HOP_APEX, DY_REF = 1.3, DY
BPM = 196.0
PALETTES = {
    "galaxy": dict(keys=[(255, 110, 220), (180, 100, 255), (100, 120, 255), (80, 220, 255)],
                   marbles=[(246, 246, 246), (255, 110, 220), (160, 110, 255), (80, 200, 255), (255, 220, 120)]),
    "ice": dict(keys=[(240, 250, 255), (170, 225, 255), (110, 190, 255), (200, 210, 255)],
                marbles=[(246, 246, 246), (150, 220, 255), (90, 170, 255), (220, 200, 255), (130, 255, 230)]),
    "gold": dict(keys=[(255, 240, 160), (255, 200, 80), (255, 150, 60), (255, 220, 120)],
                 marbles=[(246, 246, 246), (255, 200, 70), (255, 120, 180), (120, 200, 255), (170, 120, 255),
                          (90, 230, 170)]),
}
ROUND_PALETTES = ["galaxy", "ice", "gold"]
BASE_GLOW = 0.20
CAM_TARGET = np.array([0.0, 6.0, -19.0])
CAM_AZ = math.radians(0.0)
CAM_EL = math.radians(36.0)
CAM_DIST = 96.0
CAM_FOVY = math.radians(30.0)
FOG_START, FOG_DIST = 200.0, 120.0
LOOK = {"hue": 75.0, "sat": 1.25, "bright": 0.30}    # deep violet studio

PALETTE = os.environ.get("PALETTE", ROUND_PALETTES[0])
BPM = float(os.environ.get("MARBLE_BPM", str(BPM)))
# ================================================================= END SETTINGS

install(globals())
