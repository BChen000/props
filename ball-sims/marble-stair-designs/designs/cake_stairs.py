"""The cake staircase: 12 steps cut from one big layer cake (golden sponge, cream, jam), each topped with a thick
chocolate glaze that drips over the edges. The first marble frosts every step it lands on, glaze and drips, in its
own pastel colour; later rounds frost the whole cake again (strawberry, mint, blueberry, rainbow). Sprinkles on top,
a cherry on whipped cream at the back of every step, a glass bowl for the marbles. Pink studio, the classic angle.
Made for GJ's "make 3 more" (Dec 15 2026); rainbow_bricks is the same trick on a brick wall.

The glaze's top is the step's tile (it lights up on a hit); the drips carry OID_DRIP0 + k and take the step's colour
through PAINT. The drips are a height field on each visible side: a wavy lower edge with round drips, thickness
rounded toward the edge, so they catch the light like real glaze.
"""
import math
import os
import sys

import numpy as np
from scipy import ndimage as ndi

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
NAME = "cake_stairs"
T = 12
DX, DY, Y_LAST = 3.0, 3.0, 3.4
STEP_HX, STEP_HZ = 1.5, 3.6


def tile_pos(k):
    return (k * DX, Y_LAST + (T - 1 - k) * DY, 0.0)


def tile_shape(k, inset):
    x, _, z = tile_pos(k)
    return rrect(x, z, STEP_HX + 0.04, STEP_HZ + 0.10, 0.30, 0.0, inset)


TILE_TH, BEVEL, PILLAR, ROD_R, TILE_RAD, COL_INSET = 0.50, 0.20, "none", 0.16, 1.2, 0.3
JAR_GAP, JAR_R, JAR_BASE, JAR_TOP = 8.4, 5.4, 1.2, 5.0
JAR_LIN = np.array(srgb2lin((250, 236, 226)))
FEED_LEN = 24.0
HOP_APEX, DY_REF = 1.7, DY
BPM = 240.0
# the cake's layers from a step's top down, repeating every DY: (thickness, kind)
LAYERS = [(0.5, "sponge"), (0.85, "sponge"), (0.30, "cream"), (1.15, "sponge"), (0.20, "jam")]
SPONGE = [(236, 190, 112), (233, 186, 108), (239, 194, 118), (230, 182, 104)]
CREAM, JAM, CHUTE = (255, 248, 236), (206, 36, 62), (104, 58, 38)
CRUMB = 0.17                                  # size of the sponge's crumb patches
DRIP_T, DRIP_MIN, DRIP_MAX, DRIP_W = 0.26, 0.25, 1.75, 0.95   # glaze thickness, shortest and longest drip, spacing
SPRINKLES = 34                                # per step
SPRINKLE_SRGB = [(255, 80, 120), (255, 190, 40), (70, 190, 250), (120, 220, 110), (255, 255, 255), (170, 100, 240)]
_MARBLES = [(246, 246, 246), (255, 120, 165), (120, 215, 170), (255, 205, 90), (120, 180, 255), (190, 140, 250),
            (255, 160, 110), (255, 245, 170), (235, 70, 110), (150, 230, 240)]
PALETTES = {
    "chocolate": dict(keys=[(92, 48, 30), (84, 43, 27), (96, 51, 32)], marbles=_MARBLES),
    "pastel": dict(keys=[(255, 96, 140), (255, 150, 110), (255, 214, 92), (140, 222, 140), (90, 206, 222),
                         (112, 160, 255), (190, 128, 250)], marbles=_MARBLES),
    "strawberry": dict(keys=[(255, 70, 120), (255, 140, 175), (255, 205, 220), (255, 140, 175), (255, 70, 120)],
                       marbles=_MARBLES),
    "mint": dict(keys=[(200, 250, 215), (110, 222, 170), (30, 180, 150)], marbles=_MARBLES),
    "blueberry": dict(keys=[(205, 190, 255), (140, 130, 250), (76, 84, 220)], marbles=_MARBLES),
}
START_PALETTE = "chocolate"
ROUND_PALETTES = ["pastel", "strawberry", "mint", "blueberry", "pastel"]
BASE_GLOW = 0.04
SEED = 8
CAM_TARGET = np.array([22.2, 18.2, 0.0])
CAM_AZ = math.radians(55.0)
CAM_EL = math.radians(24.0)
CAM_DIST = 143.0
CAM_FOVY = math.radians(30.0)
FOG_START, FOG_DIST = 240.0, 140.0
LOOK = {"hue": 116.0, "sat": 1.15, "bright": 1.35}   # strawberry-pink studio

PALETTE = os.environ.get("PALETTE", ROUND_PALETTES[0])
BPM = float(os.environ.get("MARBLE_BPM", str(BPM)))
# ================================================================= END SETTINGS

install(globals())
OID_CAKE, OID_SPRINKLE, OID_CHERRY, OID_DRIP0 = 44, 45, 46, 60
PAINT = [(OID_DRIP0 + k, k) for k in range(T)]
_build = build_mesh
_tile_alb = [None]


def wall(M, axis, fixed, sgn, a0, a1, y0, y1, mats, rng):
    """One flat side of the cake from a0 to a1 along x (axis 0) or z (axis 1), y0 to y1: its layers, the sponge in
    crumb patches of slightly different golds."""
    nrm = (0.0, 0.0, sgn) if axis == 0 else (sgn, 0.0, 0.0)
    P = lambda a, y: (a, y, fixed) if axis == 0 else (fixed, y, a)

    def rect(b0, b1, ya, yb, m):
        M.quad(P(b0, ya), P(b1, ya), P(b1, yb), P(b0, yb), nrm, nrm, nrm, nrm, m)

    top = Y_LAST + (T - 1) * DY
    y = top
    while y > y0:
        for th, kind in LAYERS:
            ya, yb = max(y - th, y0), min(y, y1)
            y -= th
            if yb - ya < 1e-4:
                continue
            if kind == "sponge":
                na, ny = max(1, int(round((a1 - a0) / CRUMB))), max(1, int(round((yb - ya) / CRUMB)))
                for i in range(na):
                    for j in range(ny):
                        rect(a0 + (a1 - a0) * i / na, a0 + (a1 - a0) * (i + 1) / na, ya + (yb - ya) * j / ny,
                             ya + (yb - ya) * (j + 1) / ny, mats["sponge"][rng.integers(len(SPONGE))])
            else:
                rect(a0, a1, ya, yb, mats[kind])


def drips(M, axis, fixed, sgn, a0, a1, ytop, longest, m, rng, ends=()):
    """Glaze hanging over one edge: from ytop down to a wavy line with round drips, DRIP_T thick, rounded off at its
    edge. Built as a grid of small quads with smooth normals. ends: (a, length) drips that sit on an end of the edge.
    Returns the glaze's thickness down its far end, so the corner can be turned to match."""
    h = 0.075
    na, ny = int(round((a1 - a0) / h)), int(round((longest + 0.1) / h))
    aa = np.linspace(a0, a1, na + 1)
    low = np.full(na + 1, 0.30)
    s = a0 + rng.uniform(0.2, 0.6) * DRIP_W
    while s < a1 - 0.15:
        ln, hw = rng.uniform(DRIP_MIN, longest) if rng.random() < 0.75 else DRIP_MIN, rng.uniform(0.26, 0.36)
        if any(abs(s - e) < 0.8 for e, _ in ends):      # keep clear of a corner's drip
            ln = DRIP_MIN
        u = np.abs(aa - s) / hw
        low = np.maximum(low, np.where(u < 1, ln - hw + hw * np.sqrt(np.clip(1 - u * u, 0, 1)), 0.0))
        s += DRIP_W * rng.uniform(0.75, 1.2)
    for s, ln in ends:
        u = np.abs(aa - s) / 0.34
        low = np.maximum(low, np.where(u < 1, ln - 0.34 + 0.34 * np.sqrt(np.clip(1 - u * u, 0, 1)), 0.0))
    k = 5                                     # fillets between neighbouring drips
    low = np.maximum(low, ndi.uniform_filter1d(low, k, mode="nearest"))
    yy = np.arange(ny + 1) * h
    inside = yy[:, None] <= low[None, :]
    pad = np.pad(inside, ((6, 1), (6, 6)), mode="edge")
    pad[-1] = False
    dist = (ndi.distance_transform_edt(pad)[6:-1, 6:-6]) * h
    e = np.clip(dist / DRIP_T, 0, 1)
    out = DRIP_T * np.sqrt(np.clip(1 - (1 - e) ** 2, 0, 1)) * (0.8 + 0.2 * np.clip(yy / 1.2, 0, 1))[:, None]
    out = ndi.gaussian_filter(out, 0.7, mode="nearest") * inside
    gy, ga = np.gradient(out, h)
    P = lambda i, j: ((aa[j], ytop - yy[i], fixed + sgn * out[i, j]) if axis == 0
                      else (fixed + sgn * out[i, j], ytop - yy[i], aa[j]))

    def N(i, j):
        n = np.array([-ga[i, j], gy[i, j], 1.0])          # along a, up (y grows down the grid), out
        n /= np.linalg.norm(n)
        return (n[0], n[1], sgn * n[2]) if axis == 0 else (sgn * n[2], n[1], n[0])

    for i in range(ny):
        for j in range(na):
            if inside[i, j] or inside[i, j + 1] or inside[i + 1, j] or inside[i + 1, j + 1]:
                if max(out[i, j], out[i, j + 1], out[i + 1, j], out[i + 1, j + 1]) < 0.02:
                    continue
                M.quad(P(i, j), P(i, j + 1), P(i + 1, j + 1), P(i + 1, j), N(i, j), N(i, j + 1), N(i + 1, j + 1),
                       N(i + 1, j), m)
    return [(float(out[i, -1]), ytop - yy[i]) for i in range(ny + 1) if out[i, -1] > 0.02]


def extra_mesh(M, mats):
    rng = np.random.default_rng(SEED)
    white_pass = _tile_alb[0]
    cm = dict(sponge=[M.mat(srgb2lin(c), 0.0, 0.9, OID_CAKE) for c in SPONGE],
              cream=M.mat(srgb2lin(CREAM), 0.3, 0.5, OID_CAKE), jam=M.mat(srgb2lin(JAM), 1.0, 0.2, OID_CAKE))
    m_spr = [M.mat(srgb2lin(c), 0.7, 0.3, OID_SPRINKLE) for c in SPRINKLE_SRGB]
    m_cher, m_cream = M.mat(srgb2lin((200, 16, 40)), 1.4, 0.12, OID_CHERRY), M.mat(srgb2lin(CREAM), 0.3, 0.5, OID_CHERRY)
    m_stem = M.mat(srgb2lin((86, 120, 48)), 0.3, 0.6, OID_CHERRY)
    for k in range(T):
        x, y, _ = tile_top(k)
        x0, x1, z0, z1 = x - STEP_HX, x + STEP_HX, -STEP_HZ, STEP_HZ
        ytop = y - 0.22                       # the cake's own top, hidden in the glaze
        ynext = tile_top(k + 1)[1] - 0.22 if k + 1 < T else 0.0
        wall(M, 0, z1, 1.0, x0, x1, 0.0, ytop, cm, rng)
        wall(M, 0, z0, -1.0, x0, x1, 0.0, ytop, cm, rng)
        wall(M, 1, x1, 1.0, z0, z1, ynext, ytop, cm, rng)
        if k == 0:
            wall(M, 1, x0, -1.0, z0, z1, 0.0, ytop, cm, rng)
        m_drip = M.mat(TILE_LIN[k] if white_pass is None else white_pass, 1.1, 0.16, OID_DRIP0 + k)
        ln, lb = rng.uniform(0.6, 1.35), rng.uniform(0.5, 1.2)     # the drips on the front and back corners
        xe, ze = x1 + 0.02, z1 + 0.04
        edge = drips(M, 0, ze, 1.0, x0, xe, y - BEVEL, DRIP_MAX, m_drip, rng, [(xe, ln)])
        drips(M, 1, xe, 1.0, z0, ze, y - BEVEL, 1.55, m_drip, rng, [(ze, ln), (z0, lb)])
        for zc, d in ((ze, 0.0), (z0, lb - ln)):                   # each corner: the curtain's edge turned round it
            f = 1 + d / ln
            prof = [(r, y - BEVEL + (yy - (y - BEVEL)) * f) for r, yy in edge]
            M.lathe((xe, zc), [(0.0, prof[-1][1] - 0.02)] + prof[::-1] + [(0.0, prof[0][1])], m_drip, math.radians(12))
        n = 0                                 # sprinkles: little rods lying on the glaze, clear of where the marble lands
        while n < SPRINKLES:
            sx, sz = rng.uniform(-STEP_HX + 0.25, STEP_HX - 0.25), rng.uniform(-STEP_HZ + 1.3, STEP_HZ - 0.3)
            if math.hypot(sx, sz) < 0.75:
                continue
            a = rng.uniform(0, math.pi)
            d = np.array([math.cos(a), 0.0, math.sin(a)])
            c = np.array([x + sx, y + 0.045, sz])
            M.segment_box(c - 0.15 * d, c + 0.15 * d, 0.05, 0.05, m_spr[rng.integers(len(m_spr))])
            n += 1
        cx, cz = x + rng.uniform(-0.12, 0.12), z0 + 0.85      # whipped cream and a cherry at the back of the step
        for r, dy in ((0.66, 0.10), (0.50, 0.42), (0.32, 0.70)):
            M.sphere((cx, y + dy, cz), r, m_cream, 24, 0.6)
        M.sphere((cx, y + 1.12, cz), 0.42, m_cher, 24)
        M.segment_box((cx, y + 1.5, cz), (cx + 0.18, y + 2.15, cz - 0.1), 0.035, 0.035, m_stem)


def build_mesh(tile_alb=None):
    keep = look.DARK_LIN
    look.DARK_LIN = np.array(srgb2lin(CHUTE))
    _tile_alb[0] = tile_alb
    try:
        return _build(tile_alb)
    finally:
        look.DARK_LIN = keep
