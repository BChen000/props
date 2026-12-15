"""The brick staircase: the classic staircase built of bricks. 8 solid brick steps stand side by side like a real
garden staircase, every side laid in running bond with mortar joints, and every tread paved with bricks laid flat;
a dark iron chute feeds the top step and a glass jar on a brick base catches the marbles. The treads start out
brick red; from the third round on, the round's first marble paints them in the rainbow. Sky-blue studio, seen from
the classic angle (55 degrees round, 24 up). GJ asked for "the stairs are made of bricks" (Dec 14 2026).

The treads' bricks carry the step's object id (so they light up and take the round's colour); the sides use six
brick colours picked per brick, so they never repaint.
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
NAME = "brick_stairs"
T = 8
DX, DY, Y_LAST = 3.0, 2.4, 3.0
STEP_HX, STEP_HZ = 1.5, 3.4         # a step's footprint (half sizes); DX = 2 * STEP_HX, so the steps touch


def tile_pos(k):
    return (k * DX, Y_LAST + (T - 1 - k) * DY, 0.0)


def tile_shape(k, inset):
    x, _, z = tile_pos(k)
    return rrect(x, z, STEP_HX, STEP_HZ, 0.05, 0.0, inset)


TILE_TH, BEVEL, PILLAR, ROD_R, TILE_RAD, COL_INSET = 0.5, 0.0, "none", 0.16, 1.2, 0.3
JAR_GAP, JAR_R, JAR_BASE, JAR_TOP = 7.8, 4.6, 1.2, 4.6
FEED_LEN = 24.0
HOP_APEX, DY_REF = 1.7, DY
BPM = 228.0
BRICK_L, BRICK_H, BRICK_D, JOINT = 1.0, 0.5, 0.5, 0.07     # a brick on the sides: length, course height, depth, joint
PAVER_L, PAVER_W = 1.12, 0.56                               # a tread brick, laid flat (length along z)
BRICK_SRGB = [(170, 70, 52), (184, 82, 58), (156, 62, 48), (196, 96, 66), (144, 58, 46), (178, 88, 64)]
MORTAR_SRGB = (205, 196, 182)
IRON_SRGB = (52, 50, 54)
_MARBLES = [(246, 246, 246), (90, 205, 235), (250, 205, 80), (165, 130, 245), (100, 205, 130), (245, 120, 165),
            (80, 135, 245), (250, 150, 70), (200, 240, 255), (130, 230, 120)]
PALETTES = {
    "brick": dict(keys=[(184, 80, 58), (168, 70, 52), (190, 92, 64)], marbles=_MARBLES),
    "rainbow": dict(keys=[(238, 52, 52), (250, 138, 28), (250, 206, 38), (150, 214, 48), (36, 190, 96),
                          (28, 196, 204), (44, 118, 238), (152, 82, 228)], marbles=_MARBLES),
}
ROUND_PALETTES = ["brick", "brick", "rainbow", "rainbow", "rainbow"]
BASE_GLOW = 0.08
SEED = 5
CAM_TARGET = np.array([16.0, 11.8, 0.5])
CAM_AZ = math.radians(55.0)
CAM_EL = math.radians(24.0)
CAM_DIST = 118.0
CAM_FOVY = math.radians(30.0)
FOG_START, FOG_DIST = 200.0, 140.0
LOOK = {"hue": -15.0, "sat": 1.0, "bright": 1.1}   # sky-blue studio

PALETTE = os.environ.get("PALETTE", ROUND_PALETTES[0])
BPM = float(os.environ.get("MARBLE_BPM", str(BPM)))
# ================================================================= END SETTINGS

install(globals())
_build = build_mesh
OID_JAR, OID_FEED, OID_BRICK, OID_MORTAR = 41, 42, 44, 45
_tile_alb = [None]


def _box(M, mn, mx, m):
    mn, mx = np.asarray(mn, float), np.asarray(mx, float)
    M.box((mn + mx) / 2, ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)), tuple((mx - mn) / 2), m)


def _pier(M, k, mats, m_mortar, rng):
    """One solid brick step: a mortar core and running-bond brick courses on its four sides, up to the tread."""
    x, ytop, _ = tile_top(k)
    x0, x1, z0, z1 = x - STEP_HX, x + STEP_HX, -STEP_HZ, STEP_HZ
    yb = ytop - BRICK_H                       # sides stop under the tread course
    _box(M, (x0 + 0.04, 0.0, z0 + 0.04), (x1 - 0.04, ytop - 0.02, z1 - 0.04), m_mortar)
    n = int(math.floor(yb / BRICK_H + 1e-6))
    h0 = yb - n * BRICK_H                      # a short first course at the floor
    edges = [0.0, h0] if h0 > 0.05 else [0.0]
    edges += [h0 + (i + 1) * BRICK_H for i in range(n)]
    for c in range(len(edges) - 1):
        ya, yb2 = edges[c] + (0 if c == 0 else JOINT / 2), edges[c + 1] - JOINT / 2
        off = 0.5 * BRICK_L * (c % 2)
        for side in ((0, z1), (0, z0), (1, x1), (1, x0)):
            axis, fixed = side
            a0, a1 = (x0, x1) if axis == 0 else (z0, z1)
            s = a0 - off
            while s < a1 - 1e-6:
                b0, b1 = max(s, a0) + JOINT / 2, min(s + BRICK_L, a1) - JOINT / 2
                s += BRICK_L
                if b1 - b0 < 0.08:
                    continue
                m = mats[rng.integers(len(mats))]
                if axis == 0:
                    zf = (fixed - BRICK_D, fixed + 0.0) if fixed > 0 else (fixed, fixed + BRICK_D)
                    _box(M, (b0, ya, zf[0]), (b1, yb2, zf[1]), m)
                else:
                    xf = (fixed - BRICK_D, fixed) if fixed > 0 else (fixed, fixed + BRICK_D)
                    _box(M, (xf[0], ya, b0), (xf[1], yb2, b1), m)


def _tread(M, k, m_tile):
    """The tread: bricks laid flat in running bond, top faces exactly at the step's height."""
    x, ytop, _ = tile_top(k)
    x0, x1, z0, z1 = x - STEP_HX, x + STEP_HX, -STEP_HZ, STEP_HZ
    rows = int(round((x1 - x0) / PAVER_W))
    w = (x1 - x0) / rows
    for r in range(rows):
        xa, xb = x0 + r * w + JOINT / 2, x0 + (r + 1) * w - JOINT / 2
        s = z0 - 0.5 * PAVER_L * (r % 2)
        while s < z1 - 1e-6:
            za, zb = max(s, z0) + JOINT / 2, min(s + PAVER_L, z1) - JOINT / 2
            s += PAVER_L
            if zb - za > 0.08:
                _box(M, (xa, ytop - BRICK_H + JOINT / 2, za), (xb, ytop, zb), m_tile)


def extra_mesh(M, mats):
    rng = np.random.default_rng(SEED)
    bricks = [M.mat(srgb2lin(c), 0.12, 0.7, OID_BRICK) for c in BRICK_SRGB]
    m_mortar = M.mat(srgb2lin(MORTAR_SRGB), 0.05, 0.8, OID_MORTAR)
    ta = _tile_alb[0]
    for k in range(T):
        m_tile = M.mat(TILE_LIN[k] if ta is None else ta, 0.25, 0.55, OID_TILE0 + k)
        _pier(M, k, bricks, m_mortar, rng)
        _tread(M, k, m_tile)


def build_mesh(tile_alb=None):
    keep_dark, keep_prism = look.DARK_LIN, MK.Mesh.prism
    look.DARK_LIN = np.array(srgb2lin(IRON_SRGB))
    _tile_alb[0] = tile_alb

    def prism(self, full, inset, y_top, th, bevel, m_top, *a, **kw):   # pathbase's tiles: replaced by bricks
        if OID_TILE0 <= self.mats[m_top][5] < OID_TILE0 + T:
            return None
        return keep_prism(self, full, inset, y_top, th, bevel, m_top, *a, **kw)

    MK.Mesh.prism = prism
    try:
        M = _build(tile_alb)
    finally:
        look.DARK_LIN, MK.Mesh.prism = keep_dark, keep_prism
    return M
