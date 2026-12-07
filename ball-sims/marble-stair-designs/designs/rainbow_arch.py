"""The rainbow bridge: 18 wide steps on dark columns that climb a gentle arch and come down the other side into a
glass jar, so the marbles hop up over a rainbow before they run down it."""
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
NAME = "rainbow_arch"
T = 18
DX, Y_END, RISE, LEAN = 2.4, 6.5, 5.2, 0.42


def tile_pos(k):
    return (k * DX, Y_END + RISE * math.sin(math.pi * k / (T - 1)) + (T - 1 - k) * LEAN, 0.0)


def tile_shape(k, inset):
    x, _, z = tile_pos(k)
    hx, hz = 1.05 - inset, 3.0 - inset
    return [(x - hx, z + hz), (x + hx, z + hz), (x + hx, z - hz), (x - hx, z - hz)]


TILE_TH, BEVEL, PILLAR, ROD_R, TILE_RAD, COL_INSET = 0.7, 0.10, "column", 0.15, 1.0, 0.25
JAR_GAP, JAR_R, JAR_BASE, JAR_TOP = 4.8, 3.2, 0.6, 6.0
HOP_APEX, DY_REF = 1.6, 0.6
BPM = 96.0
PALETTES = {
    "rainbow": dict(keys=[(255, 80, 90), (255, 160, 60), (255, 225, 70), (90, 220, 120), (70, 160, 255),
                          (160, 100, 255)],
                    marbles=[(246, 246, 246), (255, 90, 100), (255, 210, 70), (80, 210, 130), (80, 160, 255),
                             (170, 110, 255), (255, 150, 60), (255, 140, 210)]),
    "pastel": dict(keys=[(255, 170, 190), (255, 215, 160), (250, 245, 170), (170, 240, 200), (170, 210, 255),
                         (210, 180, 255)],
                   marbles=[(246, 246, 246), (255, 150, 180), (255, 220, 120), (140, 230, 180), (140, 190, 255),
                            (200, 160, 255), (255, 180, 140), (255, 160, 230)]),
}
ROUND_PALETTES = ["rainbow", "pastel"]
BASE_GLOW = 0.18
CAM_TARGET = np.array([24.0, 8.0, 0.0])
CAM_AZ = math.radians(40.0)
CAM_EL = math.radians(16.0)
CAM_DIST = 140.0
CAM_FOVY = math.radians(30.0)
FOG_START, FOG_DIST = 170.0, 120.0
LOOK = {"hue": 140.0, "sat": 0.8, "bright": 0.55}    # soft lilac sky studio

PALETTE = os.environ.get("PALETTE", ROUND_PALETTES[0])
BPM = float(os.environ.get("MARBLE_BPM", str(BPM)))
# ================================================================= END SETTINGS

install(globals())
