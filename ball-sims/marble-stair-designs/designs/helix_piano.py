"""The piano helix: 32 piano keys stick out of a black lacquer pole and wind down it twice like a spiral staircase,
ivory and ebony, seen from low down so the tower stands tall in the frame; the marbles spiral down key by key into a
glass jar at its foot."""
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
from designs.shapes import key

# ===================================================================== SETTINGS (shipped values)
NAME = "helix_piano"
T = 32
PER_TURN = 16
A0 = math.radians(150.0)          # angle of the top key (x = r cos a, z = r sin a)
RP = 3.7                          # landing radius
R_IN, R_OUT, HALF_W = 1.05, 6.0, 0.62
DY, Y_LAST = 0.82, 6.2
POLE_R = 1.0


def tile_pos(k):
    a = A0 - 2 * math.pi * k / PER_TURN
    return (RP * math.cos(a), Y_LAST + (T - 1 - k) * DY, RP * math.sin(a))


def tile_shape(k, inset):
    return key(R_IN, R_OUT, A0 - 2 * math.pi * k / PER_TURN, HALF_W, inset)


TILE_TH, BEVEL, PILLAR, ROD_R, TILE_RAD = 0.42, 0.08, "none", 0.14, 1.0
JAR_GAP, JAR_R, JAR_BASE, JAR_TOP = 5.6, 3.3, 0.6, 5.0
FEED_LEN = 9.0
HOP_APEX, DY_REF = 1.0, DY
BPM = 180.0
_IVORY, _EBONY = (246, 240, 226), (46, 44, 52)
PALETTES = {
    "piano": dict(keys=[_IVORY if k % 2 == 0 else _EBONY for k in range(T)],
                  marbles=[(246, 246, 246), (40, 40, 46), (255, 214, 120), (230, 70, 90), (246, 246, 246)]),
    "ruby": dict(keys=[(255, 225, 120), (255, 150, 70), (240, 60, 90), (190, 40, 150), (120, 60, 220)],
                 marbles=[(246, 246, 246), (255, 80, 100), (255, 200, 80), (200, 80, 230), (255, 150, 70),
                          (120, 160, 255), (255, 130, 190), (90, 220, 170)]),
}
ROUND_PALETTES = ["piano", "ruby"]
BASE_GLOW = 0.20
CAM_TARGET = np.array([0.0, 17.5, 0.0])
CAM_AZ = math.radians(-20.0)
CAM_EL = math.radians(8.0)
CAM_DIST = 86.0
CAM_FOVY = math.radians(30.0)
FOG_START, FOG_DIST = 170.0, 120.0
LOOK = {"hue": 120.0, "sat": 0.9, "bright": 0.30}     # black lacquer stage


def extra_mesh(M, mats):
    top = Y_LAST + (T - 1) * DY + 2.2
    pole = M.mat(srgb2lin((30, 30, 36)), 1.0, 0.10, 43)
    brass = M.mat(srgb2lin((222, 176, 80)), 1.0, 0.18, 44)
    M.cylinder((0.0, 0.0), POLE_R, 0.0, top, pole)
    M.cylinder((0.0, 0.0), POLE_R + 0.18, top, top + 0.5, brass)
    M.cylinder((0.0, 0.0), POLE_R * 2.6, 0.0, 0.45, brass)


PALETTE = os.environ.get("PALETTE", ROUND_PALETTES[0])
BPM = float(os.environ.get("MARBLE_BPM", str(BPM)))
# ================================================================= END SETTINGS

install(globals())
