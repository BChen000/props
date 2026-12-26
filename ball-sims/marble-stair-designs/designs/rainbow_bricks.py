"""The rainbow brick staircase: 12 solid brick steps that start out as a plain red brick wall, and the first marble
turns every step it lands on, tread and sides, into its rainbow colour; each later round's first marble repaints the
whole wall again (candy, ocean, lava, rainbow). Pale mortar stays pale, and every brick keeps its own shade. A dark
iron chute feeds the top step and a glass jar on a dark base catches the marbles. Teal studio, the classic
angle (55 degrees round, 24 up). GJ asked for "another bricks one" (Dec 15 2026); brick_stairs repainted only its
treads, from round 3.

The treads carry the step's object id (they light up on a hit). The side bricks carry OID_SIDE0 + k: PAINT tells the
palette to colour them with step k too, without the glow, so the brick texture stays crisp.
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
NAME = "rainbow_bricks"
T = 12
DX, DY, Y_LAST = 3.0, 3.0, 3.0
STEP_HX, STEP_HZ = 1.5, 3.5         # a step's footprint (half sizes); DX = 2 * STEP_HX, so the steps touch


def tile_pos(k):
    return (k * DX, Y_LAST + (T - 1 - k) * DY, 0.0)


def tile_shape(k, inset):
    x, _, z = tile_pos(k)
    return rrect(x, z, STEP_HX, STEP_HZ, 0.05, 0.0, inset)


TILE_TH, BEVEL, PILLAR, ROD_R, TILE_RAD, COL_INSET = 0.5, 0.0, "none", 0.16, 1.2, 0.3
JAR_GAP, JAR_R, JAR_BASE, JAR_TOP = 8.4, 5.4, 1.2, 5.0
FEED_LEN = 24.0
HOP_APEX, DY_REF = 1.7, DY
BPM = 228.0
BRICK_L, BRICK_H, BRICK_D, JOINT = 1.4, 0.6, 0.5, 0.09   # a side brick: length, course height, depth, joint
PAVER_L, PAVER_W = 1.4, 0.75                                # a tread brick, laid flat (length along z)
SHADES = (0.78, 0.88, 0.96, 1.04, 1.12, 1.2)                # each brick's own shade of its step's colour
MORTAR_SRGB = (214, 206, 194)
IRON_SRGB = (44, 42, 46)
_MARBLES = [(246, 246, 246), (90, 205, 235), (250, 205, 80), (165, 130, 245), (100, 205, 130), (245, 120, 165),
            (80, 135, 245), (250, 150, 70), (200, 240, 255), (130, 230, 120)]
_RAINBOW = [(238, 44, 44), (250, 130, 24), (250, 206, 38), (140, 212, 44), (30, 190, 96), (24, 192, 206),
            (44, 112, 238), (156, 78, 230)]
PALETTES = {
    "brick": dict(keys=[(176, 66, 46), (168, 60, 42), (182, 70, 48)], marbles=_MARBLES),
    "rainbow": dict(keys=_RAINBOW, marbles=_MARBLES),
    "candy": dict(keys=[(236, 40, 110), (255, 150, 200), (255, 235, 245), (255, 150, 200), (236, 40, 110)],
                  marbles=_MARBLES),
    "ocean": dict(keys=[(120, 235, 225), (20, 160, 220), (30, 70, 190), (70, 40, 160)], marbles=_MARBLES),
    "lava": dict(keys=[(255, 222, 80), (255, 140, 20), (226, 40, 24), (130, 12, 24)], marbles=_MARBLES),
}
START_PALETTE = "brick"
ROUND_PALETTES = ["rainbow", "candy", "ocean", "lava", "rainbow"]
BASE_GLOW = 0.05
SEED = 5
CAM_TARGET = np.array([22.2, 18.2, 0.0])
CAM_AZ = math.radians(55.0)
CAM_EL = math.radians(24.0)
CAM_DIST = 143.0
CAM_FOVY = math.radians(30.0)
FOG_START, FOG_DIST = 220.0, 140.0
LOOK = {"hue": -55.0, "sat": 0.9, "bright": 0.8}   # teal studio

PALETTE = os.environ.get("PALETTE", ROUND_PALETTES[0])
BPM = float(os.environ.get("MARBLE_BPM", str(BPM)))
# ================================================================= END SETTINGS

install(globals())
_build = build_mesh
OID_JAR, OID_FEED, OID_MORTAR, OID_SIDE0 = 41, 42, 45, 60
PAINT = [(OID_SIDE0 + k, k) for k in range(T)]
_tile_alb = [None]


def _box(M, mn, mx, m):
    mn, mx = np.asarray(mn, float), np.asarray(mx, float)
    M.box((mn + mx) / 2, ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)), tuple((mx - mn) / 2), m)


def _pier(M, k, mats, m_mortar, rng):
    """One solid brick step: a mortar core and running-bond courses on the sides that can be seen: both long sides of
    the wall, the back of the top step, and the riser above the next step."""
    x, ytop, _ = tile_top(k)
    x0, x1, z0, z1 = x - STEP_HX, x + STEP_HX, -STEP_HZ, STEP_HZ
    yb = ytop - BRICK_H                        # sides stop under the tread course
    _box(M, (x0 + 0.06, 0.0, z0 + 0.06), (x1 - 0.06, ytop - 0.05, z1 - 0.06), m_mortar)
    n = int(math.floor(yb / BRICK_H + 1e-6))
    h0 = yb - n * BRICK_H                      # a short first course at the floor
    edges = [0.0, h0] if h0 > 0.05 else [0.0]
    edges += [h0 + (i + 1) * BRICK_H for i in range(n)]
    riser = tile_top(k + 1)[1] if k + 1 < T else 0.0
    for c in range(len(edges) - 1):
        ya, yb2 = edges[c] + (0 if c == 0 else JOINT / 2), edges[c + 1] - JOINT / 2
        sides = [(0, z1), (0, z0)] + ([(1, x1)] if yb2 > riser - BRICK_H else []) + ([(1, x0)] if k == 0 else [])
        for axis, fixed in sides:
            a0, a1 = (x0, x1) if axis == 0 else (z0, z1)
            s = a0 - 0.5 * BRICK_L * (c % 2) + (0.0 if axis == 1 else 0.05)
            while s < a1 - 1e-6:
                b0, b1 = max(s, a0) + JOINT / 2, min(s + BRICK_L, a1) - JOINT / 2
                s += BRICK_L
                if b1 - b0 < 0.12:
                    continue
                m = mats[rng.integers(len(mats))]
                hi = fixed == z1 if axis == 0 else fixed == x1
                d = (fixed - BRICK_D, fixed) if hi else (fixed, fixed + BRICK_D)
                if axis == 0:
                    _box(M, (b0, ya, d[0]), (b1, yb2, d[1]), m)
                else:
                    _box(M, (d[0], ya, b0), (d[1], yb2, b1), m)


def _tread(M, k, mats, rng):
    """The tread: bricks laid flat in running bond, top faces exactly at the step's height."""
    x, ytop, _ = tile_top(k)
    x0, x1, z0, z1 = x - STEP_HX, x + STEP_HX, -STEP_HZ, STEP_HZ
    rows = int(round((x1 - x0) / PAVER_W))
    w = (x1 - x0) / rows
    for r in range(rows):
        xa = x0 + r * w + (JOINT / 2 if r else 0.0)                # outer faces flush with the sides, no joint
        xb = x0 + (r + 1) * w - (JOINT / 2 if r < rows - 1 else 0.0)
        s = z0 - 0.5 * PAVER_L * (r % 2)
        while s < z1 - 1e-6:
            za = max(s + JOINT / 2, z0)
            zb = min(s + PAVER_L - JOINT / 2, z1)
            s += PAVER_L
            if zb - za > 0.12:
                _box(M, (xa, ytop - BRICK_H + JOINT / 2, za), (xb, ytop, zb), mats[rng.integers(len(mats))])


def extra_mesh(M, mats):
    rng = np.random.default_rng(SEED)
    m_mortar = M.mat(srgb2lin(MORTAR_SRGB), 0.05, 0.8, OID_MORTAR)
    for k in range(T):
        alb = np.asarray(TILE_LIN[k] if _tile_alb[0] is None else _tile_alb[0], float)
        side = [M.mat(np.clip(alb * s, 0, 0.92), 0.12, 0.7, OID_SIDE0 + k) for s in SHADES]
        top = [M.mat(np.clip(alb * s, 0, 0.92), 0.25, 0.55, OID_TILE0 + k) for s in SHADES]
        _pier(M, k, side, m_mortar, rng)
        _tread(M, k, top, rng)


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
