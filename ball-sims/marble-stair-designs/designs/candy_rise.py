"""The candy-cane staircase to the housetop: the rising staircase, longer and dressed for Christmas. Marbles roll off a
low chute and hop UP 14 steps, each on its own red-and-white candy-cane pole, then leap onto a tall round platform
with a glass rim. Midnight-blue studio, seen from the rising staircase's angle (-125 degrees round, 22 up). GJ asked
for "another inverted one with some change" (Dec 15 2026): rising_stairs had 9 steps on dark columns in a mint studio.

Hops: the classic ones played backwards (apex HOP_APEX above the higher step), so a marble clears every step's edge.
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
NAME = "candy_rise"
T = 14
DX, DY, Y_FIRST = 2.8, 2.4, 2.6


def tile_pos(k):
    return (k * DX, Y_FIRST + k * DY, 0.0)


def tile_shape(k, inset):
    x, _, z = tile_pos(k)
    return rrect(x, z, 1.3, 3.2, 0.8, 0.0, inset)


TILE_TH, BEVEL, PILLAR, ROD_R, TILE_RAD, COL_INSET = 0.75, 0.22, "none", 0.16, 1.2, 0.3
POLE_R, STRIPES, TWIST = 0.62, 2, 1.3        # candy-cane pole: radius, red stripes round it, turn (radians per unit)
CANDY_RED, CANDY_WHITE = (214, 24, 36), (242, 240, 236)
JAR_GAP, JAR_R = 8.2, 5.2
JAR_BASE = Y_FIRST + (T - 1) * DY + 1.2       # the platform: a little above the top step
JAR_TOP = JAR_BASE + 3.6
JAR_LIN = np.array(srgb2lin((242, 240, 236)))
TOWER_STRIPES, TOWER_TWIST = 4, 0.16         # the platform's tower is a giant candy cane
FEED_LEN = 26.0
HOP_APEX, DY_REF = 1.7, DY
BPM = 228.0
_MARBLES = [(246, 246, 246), (250, 70, 70), (70, 200, 110), (250, 205, 80), (90, 205, 235), (245, 120, 165),
            (165, 130, 245), (250, 150, 70), (200, 240, 255), (130, 230, 120)]
PALETTES = {
    "climb": dict(keys=[(150, 82, 228), (44, 118, 238), (28, 196, 204), (36, 190, 96), (150, 214, 48),
                        (250, 206, 38), (250, 138, 28), (238, 52, 52)], marbles=_MARBLES),
    "elf": dict(keys=[(10, 120, 60), (60, 200, 90), (200, 245, 170)], marbles=_MARBLES),
    "gold": dict(keys=[(190, 100, 20), (255, 190, 50), (255, 232, 150)], marbles=_MARBLES),
    "ice": dict(keys=[(30, 80, 220), (50, 180, 250), (190, 240, 255)], marbles=_MARBLES),
}
ROUND_PALETTES = ["climb", "gold", "elf", "ice", "climb"]
BASE_GLOW = 0.16
CAM_TARGET = np.array([21.0, 18.2, 0.5])
CAM_AZ = math.radians(-125.0)
CAM_EL = math.radians(22.0)
CAM_DIST = 152.0
CAM_FOVY = math.radians(30.0)
FOG_START, FOG_DIST = 240.0, 140.0
LOOK = {"hue": 5.0, "sat": 2.2, "bright": 0.5}   # midnight-blue studio

PALETTE = os.environ.get("PALETTE", ROUND_PALETTES[0])
BPM = float(os.environ.get("MARBLE_BPM", str(BPM)))
# ================================================================= END SETTINGS

install(globals())
OID_POLE = 44


def _clip(poly, y, keep_above):
    """Cuts a polygon of (u, y) points at height y."""
    out = []
    for (u0, a), (u1, b) in zip(poly, poly[1:] + poly[:1]):
        ia, ib = (a >= y) == keep_above, (b >= y) == keep_above
        if ia:
            out.append((u0, a))
        if ia != ib:
            f = (y - a) / (b - a)
            out.append((u0 + (u1 - u0) * f, y))
    return out


def candy_pole(M, c, r, y0, y1, m_red, m_white, n=STRIPES, twist=TWIST, sides=48):
    """A striped pole: 2 * n helical bands, red and white in turn. The pole is a plain prism of `sides` flat vertical
    faces, each cut along the straight line where a stripe's edge crosses it, so it has no creases to shade badly."""
    cx, cz = c
    band = math.pi / n
    step = 2 * math.pi / sides
    for i in range(sides):
        a0, a1 = i * step, (i + 1) * step
        n0, n1 = (math.cos(a0), 0.0, math.sin(a0)), (math.cos(a1), 0.0, math.sin(a1))
        p0, p1 = (cx + r * n0[0], cz + r * n0[2]), (cx + r * n1[0], cz + r * n1[2])
        j = int(math.floor((a0 - twist * (y1 - y0)) / band)) - 1      # band j lies where angle - twist * y is in it
        while True:                                                   # its edges: y = y0 + (angle - j * band) / twist
            lo = lambda a: y0 + (a - (j + 1) * band) / twist
            hi = lambda a: y0 + (a - j * band) / twist
            if hi(a1) < y0:
                break
            poly = _clip(_clip([(0.0, lo(a0)), (1.0, lo(a1)), (1.0, hi(a1)), (0.0, hi(a0))], y0, True), y1, False)
            m = m_red if j % 2 == 0 else m_white
            v = [((p0[0] + (p1[0] - p0[0]) * u, y, p0[1] + (p1[1] - p0[1]) * u),
                  tuple((1 - u) * q0 + u * q1 for q0, q1 in zip(n0, n1))) for u, y in poly]
            for k in range(1, len(v) - 1):
                M.tri(v[0][0], v[k][0], v[k + 1][0], v[0][1], v[k][1], v[k + 1][1], m)
            j += 1


def extra_mesh(M, mats):
    m_red = M.mat(srgb2lin(CANDY_RED), 1.0, 0.25, OID_POLE)
    m_white = M.mat(srgb2lin(CANDY_WHITE), 1.0, 0.25, OID_POLE)
    for k in range(T):
        x, y, z = tile_top(k)
        candy_pole(M, (x, z), POLE_R, 0.0, y - TILE_TH + 0.02, m_red, m_white)
    candy_pole(M, JAR_C, JAR_R + 0.40, 0.0, JAR_BASE - 0.25, m_red, m_white, TOWER_STRIPES, TOWER_TWIST, 128)
