"""The plank wave: 20 long pill-shaped planks, each on one thin rod, run left to right in two rolling waves that
step down as they go, so the marbles hop up and over each crest like a roller coaster, into a glass jar; ocean
blues, lime to teal, then neon, on a warm sand studio."""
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
NAME = "pill_wave"
T = 16
DX, DROP, WAVE, Y_LAST = 2.3, 0.62, 3.0, 4.2


TH = math.radians(24.0)            # the run heads right and toward the camera


def tile_pos(k):
    u = k / (T - 1)
    return (k * DX * math.cos(TH), Y_LAST + (T - 1 - k) * DROP + WAVE * math.sin(2 * math.pi * 1.5 * u),
            k * DX * math.sin(TH))


def tile_shape(k, inset):
    x, _, z = tile_pos(k)
    return pill(x, z, 1.55, 0.92, math.pi / 2 + TH, inset)


TILE_TH, BEVEL, PILLAR, ROD_R, TILE_RAD = 0.5, 0.12, "rod", 0.13, 0.95
JAR_GAP, JAR_R, JAR_BASE, JAR_TOP = 4.9, 3.6, 0.5, 5.2
FEED_LEN = 14.0
HOP_APEX, DY_REF = 1.25, DROP
BPM = 200.0
PALETTES = {
    "ocean": dict(keys=[(120, 230, 255), (60, 170, 255), (40, 110, 235), (70, 60, 200)],
                  marbles=[(246, 246, 246), (70, 190, 255), (40, 120, 240), (255, 210, 80), (255, 120, 120)]),
    "limeteal": dict(keys=[(200, 255, 80), (120, 240, 110), (50, 220, 170), (30, 180, 200)],
                     marbles=[(246, 246, 246), (180, 250, 80), (60, 220, 170), (255, 140, 200), (255, 200, 70)]),
    "neon": dict(keys=[(255, 60, 200), (160, 60, 255), (40, 200, 255), (60, 255, 140), (255, 240, 60)],
                 marbles=[(246, 246, 246), (255, 60, 200), (40, 210, 255), (80, 255, 140), (255, 230, 60),
                          (170, 80, 255), (255, 130, 60)]),
}
ROUND_PALETTES = ["ocean", "limeteal", "neon", "ocean"]
BASE_GLOW = 0.20
CAM_TARGET = np.array([19.0, 6.5, 9.0])
CAM_AZ = math.radians(34.0)
CAM_EL = math.radians(22.0)
CAM_DIST = 92.0
CAM_FOVY = math.radians(30.0)
FOG_START, FOG_DIST = 190.0, 120.0
LOOK = {"hue": 150.0, "sat": 1.0, "bright": 0.8}    # soft coral studio

PALETTE = os.environ.get("PALETTE", ROUND_PALETTES[0])
BPM = float(os.environ.get("MARBLE_BPM", str(BPM)))
# ================================================================= END SETTINGS

install(globals())
