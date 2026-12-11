"""Wooden terraces: 16 chunky rounded wooden blocks on wooden columns step down from right to left in four
terraces of four, each terrace a short skip of small steps, then a big drop to the next, into a glass jar; maple and
walnut, then toy-box colours, then a rainbow, on a bright sky-blue studio."""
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
NAME = "wood_terraces"
T = 16
DX, SMALL, BIG, Y_LAST, GROUP = 2.45, 0.42, 2.9, 2.6, 4


def tile_pos(k):
    drops = sum(BIG if (j % GROUP) == 0 else SMALL for j in range(k + 1, T))
    zz = 3.4 * (k // GROUP)
    return (-k * DX, Y_LAST + drops, zz)


def tile_shape(k, inset):
    x, _, z = tile_pos(k)
    return rrect(x, z, 1.18, 1.75, 0.55, 0.0, inset)


TILE_TH, BEVEL, PILLAR, ROD_R, TILE_RAD, COL_INSET = 1.1, 0.18, "column", 0.15, 0.9, 0.12
JAR_GAP, JAR_R, JAR_BASE, JAR_TOP = 5.0, 3.7, 0.5, 4.8
FEED_LEN = 13.0
HOP_APEX, DY_REF = 1.25, SMALL
BPM = 176.0
PALETTES = {
    "wood": dict(keys=[(240, 200, 140), (214, 150, 86), (176, 108, 60), (226, 176, 110)],
                 marbles=[(246, 246, 246), (230, 60, 60), (40, 130, 230), (250, 200, 40), (60, 180, 90)]),
    "toybox": dict(keys=[(235, 55, 55), (250, 200, 40), (40, 130, 230), (60, 190, 90)],
                   marbles=[(246, 246, 246), (235, 55, 55), (250, 200, 40), (40, 130, 230), (60, 190, 90)]),
    "rainbow": dict(keys=[(255, 80, 90), (255, 160, 60), (255, 225, 70), (90, 220, 120), (70, 160, 255),
                          (160, 100, 255)],
                    marbles=[(246, 246, 246), (255, 90, 100), (255, 210, 70), (80, 210, 130), (80, 160, 255),
                             (170, 110, 255), (255, 150, 60)]),
}
ROUND_PALETTES = ["wood", "toybox", "rainbow", "wood", "toybox"]
BASE_GLOW = 0.16
CAM_TARGET = np.array([-19.5, 8.5, 5.5])
CAM_AZ = math.radians(-50.0)
CAM_EL = math.radians(24.0)
CAM_DIST = 108.0
CAM_FOVY = math.radians(30.0)
FOG_START, FOG_DIST = 170.0, 120.0
LOOK = {"hue": -15.0, "sat": 1.35, "bright": 1.05}   # bright sky-blue studio


def extra_mesh(M, mats):
    pass

PALETTE = os.environ.get("PALETTE", ROUND_PALETTES[0])
BPM = float(os.environ.get("MARBLE_BPM", str(BPM)))
# ================================================================= END SETTINGS

install(globals())
