"""The metal staircase: the classic staircase with platforms of polished metal. 10 chunky rounded metal steps on
dark steel columns, a brushed-steel chute and a glass jar on a steel disc. The steps mirror the studio and each
other; every round's first marble turns them into another metal as it lands on each one: steel, then copper, then
gold, then rainbow-anodised titanium, then chrome. Charcoal studio, seen from a little higher than the classic angle
(50 degrees round, 28 up). GJ asked for "the platforms are made of metal" (Dec 14 2026).

Metal is meshtrace's gloss > 1.5: a mirror reflection coloured by the albedo, in the direct pass, so palette.py's
white/black repaint recolours the reflections too.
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
NAME = "metal_stairs"
T = 10
DX, DY, Y_LAST = 3.1, 2.2, 3.0


def tile_pos(k):
    return (k * DX, Y_LAST + (T - 1 - k) * DY, 0.0)


def tile_shape(k, inset):
    x, _, z = tile_pos(k)
    return rrect(x, z, 1.45, 3.4, 0.55, 0.0, inset)


TILE_TH, BEVEL, PILLAR, ROD_R, TILE_RAD, COL_INSET = 1.0, 0.22, "column", 0.16, 1.2, 0.45
JAR_GAP, JAR_R, JAR_BASE, JAR_TOP = 7.6, 4.6, 0.6, 4.0
FEED_LEN = 24.0
HOP_APEX, DY_REF = 1.7, DY
BPM = 220.0
_MARBLES = [(246, 246, 246), (250, 95, 95), (90, 205, 235), (250, 205, 80), (165, 130, 245), (100, 205, 130),
            (250, 150, 70), (80, 135, 245), (245, 120, 165), (200, 240, 255)]
PALETTES = {
    "steel": dict(keys=[(200, 206, 214), (172, 180, 192)], marbles=_MARBLES),
    "copper": dict(keys=[(240, 150, 110), (214, 120, 84)], marbles=_MARBLES),
    "gold": dict(keys=[(255, 214, 110), (240, 180, 70)], marbles=_MARBLES),
    "titanium": dict(keys=[(110, 120, 255), (190, 110, 255), (255, 120, 200), (255, 190, 110), (120, 230, 200)],
                     marbles=_MARBLES),
    "chrome": dict(keys=[(236, 240, 246), (236, 240, 246)], marbles=_MARBLES),
}
ROUND_PALETTES = ["steel", "copper", "gold", "titanium", "chrome"]
BASE_GLOW = 0.06
METAL_GLOSS, METAL_ROUGH = 2.0, 0.16    # meshtrace metal: reflection strength + 1, highlight roughness
STEEL_SRGB = (120, 126, 136)            # columns, chute, posts, the jar's disc: dark brushed steel
CAM_TARGET = np.array([18.0, 12.2, 0.5])
CAM_AZ = math.radians(50.0)
CAM_EL = math.radians(28.0)
CAM_DIST = 124.0
CAM_FOVY = math.radians(30.0)
FOG_START, FOG_DIST = 200.0, 140.0
LOOK = {"hue": 0.0, "sat": 0.35, "bright": 0.55}   # charcoal studio

PALETTE = os.environ.get("PALETTE", ROUND_PALETTES[0])
BPM = float(os.environ.get("MARBLE_BPM", str(BPM)))
# ================================================================= END SETTINGS

install(globals())
_build = build_mesh
OID_ROD, OID_JAR, OID_FEED = 40, 41, 42


def build_mesh(tile_alb=None):
    keep_mat = MK.Mesh.mat
    steel = np.array(srgb2lin(STEEL_SRGB))

    def mat(self, alb, gloss, rough, oid, glass=0.0):
        if OID_TILE0 <= oid < OID_TILE0 + T:
            return keep_mat(self, alb, METAL_GLOSS, METAL_ROUGH, oid, glass)
        if oid in (OID_ROD, OID_FEED) or (oid == OID_JAR and not glass and gloss < 0.7):
            return keep_mat(self, steel, 1.75, 0.3, oid, glass)
        return keep_mat(self, alb, gloss, rough, oid, glass)

    MK.Mesh.mat = mat
    try:
        return _build(tile_alb)
    finally:
        MK.Mesh.mat = keep_mat
