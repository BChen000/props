"""The wooden rainbow staircase: the classic rainbow staircase made of wood. 10 chunky rounded wooden steps, stained
in the rainbow, stand on natural maple pillars in one straight line from the chute down to a glass jar on a wooden
disc; the chute and its posts are maple too. Warm cream studio, seen from the classic staircase angle (55 degrees
round, 24 up). GJ asked for "another rainbow staircase but it's made of wood" (Dec 13 2026).

The design interface comes from pathbase.install(); every part pathbase draws dark is maple here, and the steps
are less glossy than the plastic tiles, like stained wood.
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
NAME = "wood_rainbow"
T = 10
DX, DY, Y_LAST = 3.1, 2.2, 3.0


def tile_pos(k):
    return (k * DX, Y_LAST + (T - 1 - k) * DY, 0.0)


def tile_shape(k, inset):
    x, _, z = tile_pos(k)
    return rrect(x, z, 1.45, 3.4, 0.7, 0.0, inset)


TILE_TH, BEVEL, PILLAR, ROD_R, TILE_RAD, COL_INSET = 1.2, 0.32, "column", 0.16, 1.2, 0.3
JAR_GAP, JAR_R, JAR_BASE, JAR_TOP = 7.6, 4.6, 0.6, 4.0
FEED_LEN = 24.0
HOP_APEX, DY_REF = 1.7, DY
BPM = 120.0
_STAIN = [(205, 62, 52), (222, 126, 48), (226, 186, 62), (138, 176, 66), (58, 150, 92), (46, 150, 160),
          (52, 104, 178), (112, 78, 160)]
_MARBLES = [(246, 246, 246), (90, 205, 235), (245, 120, 165), (250, 150, 70), (165, 130, 245), (80, 135, 245),
            (250, 205, 80), (100, 205, 130), (240, 95, 95), (200, 240, 255)]
PALETTES = {"stain": dict(keys=_STAIN, marbles=_MARBLES)}
ROUND_PALETTES = ["stain"] * 5
BASE_GLOW = 0.14
WOOD_SRGB = (222, 178, 120)         # maple: pillars, chute, posts, the jar's disc
STEP_GLOSS, STEP_ROUGH = 0.45, 0.42 # stained wood, not plastic
CAM_TARGET = np.array([18.5, 12.0, 0.5])
CAM_AZ = math.radians(55.0)
CAM_EL = math.radians(24.0)
CAM_DIST = 124.0
CAM_FOVY = math.radians(30.0)
FOG_START, FOG_DIST = 200.0, 140.0
LOOK = {"hue": 160.0, "sat": 0.75, "bright": 1.15}  # warm cream studio

PALETTE = os.environ.get("PALETTE", ROUND_PALETTES[0])
BPM = float(os.environ.get("MARBLE_BPM", str(BPM)))
# ================================================================= END SETTINGS

install(globals())
_build = build_mesh


def build_mesh(tile_alb=None):
    keep_dark, keep_mat = look.DARK_LIN, MK.Mesh.mat
    look.DARK_LIN = np.array(srgb2lin(WOOD_SRGB))

    def mat(self, alb, gloss, rough, oid, glass=0.0):
        if OID_TILE0 <= oid < OID_TILE0 + T:
            gloss, rough = STEP_GLOSS, STEP_ROUGH
        return keep_mat(self, alb, gloss, rough, oid, glass)

    MK.Mesh.mat = mat
    try:
        return _build(tile_alb)
    finally:
        look.DARK_LIN, MK.Mesh.mat = keep_dark, keep_mat
