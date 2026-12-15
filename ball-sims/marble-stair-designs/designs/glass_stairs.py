"""The glass staircase: the classic staircase made of glass. 9 slabs of rainbow-tinted glass stand on clear glass
columns in one straight line from a clear glass chute down to a glass jar; the set behind shows through every step,
and a step lights up in its own colour when a marble lands on it. Deep night-blue studio, seen from the classic
angle (55 degrees round, 24 up). GJ asked to "make the staircase glass" (Dec 14 2026).

Glass in meshtrace is a sheet with no refraction, so glass tiles have no object ids of their own in the trace:
make_video.py runs a third, opaque pass for the ids (ID_PASS) so the hits still light the steps.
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
NAME = "glass_stairs"
T = 9
DX, DY, Y_LAST = 3.1, 2.3, 3.0


def tile_pos(k):
    return (k * DX, Y_LAST + (T - 1 - k) * DY, 0.0)


def tile_shape(k, inset):
    x, _, z = tile_pos(k)
    return rrect(x, z, 1.45, 3.4, 0.45, 0.0, inset)


TILE_TH, BEVEL, PILLAR, ROD_R, TILE_RAD, COL_INSET = 0.9, 0.12, "column", 0.16, 1.2, 0.55
JAR_GAP, JAR_R, JAR_BASE, JAR_TOP = 7.6, 4.6, 0.6, 4.0
FEED_LEN = 24.0
HOP_APEX, DY_REF = 1.7, DY
BPM = 160.0
_RAINBOW = [(255, 70, 90), (255, 150, 60), (255, 225, 80), (120, 235, 110), (60, 225, 200), (70, 160, 255),
            (150, 110, 255), (235, 110, 255)]
_MARBLES = [(246, 246, 246), (255, 120, 165), (90, 205, 235), (250, 205, 80), (165, 130, 245), (100, 205, 130),
            (250, 150, 70), (80, 135, 245), (240, 95, 95), (200, 240, 255)]
PALETTES = {"glass": dict(keys=_RAINBOW, marbles=_MARBLES)}
ROUND_PALETTES = ["glass"] * 5
BASE_GLOW = 0.20                    # every step glows softly in its colour all the time
GLASS_TINT = 2.0                    # meshtrace: tinted glass
ID_PASS = True                      # glass tiles need an opaque pass for their object ids
CAM_TARGET = np.array([15.5, 11.5, 0.5])
CAM_AZ = math.radians(55.0)
CAM_EL = math.radians(24.0)
CAM_DIST = 118.0
CAM_FOVY = math.radians(30.0)
FOG_START, FOG_DIST = 200.0, 140.0
LOOK = {"hue": 25.0, "sat": 1.15, "bright": 0.5}   # deep night-blue studio

PALETTE = os.environ.get("PALETTE", ROUND_PALETTES[0])
BPM = float(os.environ.get("MARBLE_BPM", str(BPM)))
# ================================================================= END SETTINGS

install(globals())
_build = build_mesh
OID_ROD, OID_FEED = 40, 42


def build_mesh(tile_alb=None, opaque=False):
    """opaque=True: the id pass (everything solid, so the tiles keep their object ids)."""
    keep_mat = MK.Mesh.mat

    def mat(self, alb, gloss, rough, oid, glass=0.0):
        if opaque:
            return keep_mat(self, alb, gloss, rough, oid, 0.0)
        if OID_TILE0 <= oid < OID_TILE0 + T:
            return keep_mat(self, TILE_LIN[oid - OID_TILE0], 0.0, 0.05, oid, GLASS_TINT)
        if oid in (OID_ROD, OID_FEED):
            return keep_mat(self, (0.85, 0.92, 1.0), 0.0, 0.05, oid, 1.0)
        return keep_mat(self, alb, gloss, rough, oid, glass)

    MK.Mesh.mat = mat
    try:
        return _build(tile_alb)
    finally:
        MK.Mesh.mat = keep_mat
