"""The heart sweep: 14 heart-shaped tiles on heart-shaped columns sweep round in a wide curve that comes right
up to the camera and away again, stepping down all the way, into a glass jar; peppermint, then mint and pink, then
gold hearts on a deep red Christmas studio."""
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
NAME = "heart_sweep"
T = 14
RA, PHI0, PHI1 = 10.5, math.radians(-118.0), math.radians(108.0)
DY, Y_LAST = 1.05, 2.4


def _phi(k):
    return PHI0 + (PHI1 - PHI0) * k / (T - 1)


def tile_pos(k):
    p = _phi(k)
    return (RA * math.sin(p), Y_LAST + (T - 1 - k) * DY, RA * math.cos(p))


def tile_shape(k, inset):
    x, _, z = tile_pos(k)
    return heart(x, z, 2.15, math.pi / 2, inset)


TILE_TH, BEVEL, PILLAR, ROD_R, TILE_RAD, COL_INSET = 0.6, 0.12, "column", 0.15, 1.0, 0.45
JAR_GAP, JAR_R, JAR_BASE, JAR_TOP = 5.2, 3.6, 0.5, 4.6
FEED_LEN = 14.0
HOP_APEX, DY_REF = 1.5, DY
BPM = 116.0
PALETTES = {
    "peppermint": dict(keys=[(250, 246, 244) if k % 2 == 0 else (235, 40, 60) for k in range(T)],
                       marbles=[(246, 246, 246), (235, 50, 70), (60, 200, 120), (255, 210, 80)]),
    "mintpink": dict(keys=[(120, 235, 190), (170, 245, 220), (255, 190, 220), (255, 120, 180)],
                     marbles=[(246, 246, 246), (110, 230, 180), (255, 130, 190), (255, 230, 140), (150, 200, 255)]),
    "gold": dict(keys=[(255, 240, 170), (255, 205, 80), (245, 160, 50), (255, 215, 110)],
                 marbles=[(246, 246, 246), (255, 205, 70), (235, 50, 70), (60, 200, 120), (255, 150, 200),
                          (120, 190, 255)]),
}
ROUND_PALETTES = ["peppermint", "mintpink", "gold"]
BASE_GLOW = 0.18
CAM_TARGET = np.array([0.0, 7.0, 0.5])
CAM_AZ = math.radians(0.0)
CAM_EL = math.radians(34.0)
CAM_DIST = 104.0
CAM_FOVY = math.radians(30.0)
FOG_START, FOG_DIST = 170.0, 120.0
LOOK = {"hue": 128.0, "sat": 2.2, "bright": 0.40}   # deep Christmas red studio

PALETTE = os.environ.get("PALETTE", ROUND_PALETTES[0])
BPM = float(os.environ.get("MARBLE_BPM", str(BPM)))
# ================================================================= END SETTINGS

install(globals())
