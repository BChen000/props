"""The rainbow the marbles paint: a tall stepped arch of 15 slices, all white at first, standing on two clouds. The
marbles hop UP one side and DOWN the other and drop into a pot of gold. Each round's first marble paints the next
colour band of the arch, slice by slice as it lands: red on the outside first, then orange, yellow, green, blue,
indigo, violet, so the rainbow is whole only when the last round sets off. Sky studio. Made for GJ's "make 3 more"
(Dec 15 2026); rainbow_arch is the older, low bridge on dark columns.

Bands follow concentric arcs (radii ROUT - j * BAND, stretched upward by STRETCH), cut at each slice. The top of a
slice is its tile (it lights up on a hit); every band below is a part with its own object id, coloured by
part_colors() without a glow of its own, but the whole slice brightens for a moment on a hit.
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
NAME = "rainbow_bands"
T = 15
DX = 3.0
ROUT, BAND, NBANDS, STRETCH = 26.5, 1.75, 7, 1.38    # the arch: outer radius, band width, bands, upward stretch
HALF_Z = 2.7                                         # half the arch's depth
XC = (T - 1) / 2 * DX


def tile_pos(k):
    return (k * DX, STRETCH * math.sqrt(ROUT ** 2 - (k * DX - XC) ** 2), 0.0)


def tile_shape(k, inset):
    x, _, z = tile_pos(k)
    return rrect(x, z, 1.32, HALF_Z + 0.06, 0.28, 0.0, inset)


TILE_TH, BEVEL, PILLAR, ROD_R, TILE_RAD, COL_INSET = 0.62, 0.16, "none", 0.16, 1.2, 0.3
JAR_DRAWN = False
JAR_GAP, JAR_R, JAR_BASE, JAR_TOP = 8.4, 5.2, 6.0, 9.4      # the pot: inner radius, coin level, invisible wall's top
POT_RIM = 7.3
FEED_LEN = 22.0
HOP_APEX, DY_REF = 1.7, 2.5
EXIT_BEATS = 1.6                              # the drop from the last slice into the pot takes longer than a hop
BPM = 240.0
BANDS = [(238, 40, 44), (252, 130, 24), (253, 214, 40), (46, 190, 84), (40, 140, 245), (74, 78, 214),
         (166, 72, 224)]
WHITE_SRGB = (236, 239, 246)
_MARBLES = [(238, 60, 64), (252, 140, 40), (253, 214, 60), (70, 200, 100), (60, 150, 245), (110, 100, 230),
            (180, 90, 230), (246, 246, 246)]
PALETTES = {"paint": dict(keys=[WHITE_SRGB, WHITE_SRGB], marbles=_MARBLES)}
ROUND_PALETTES = ["paint"]
BASE_GLOW = 0.03
HIT_FLASH, HIT_DECAY = 0.55, 0.22             # a slice brightens this much on a hit (a painting hit: twice that)
CAM_TARGET = np.array([27.0, 18.0, -2.2])
CAM_AZ = math.radians(48.0)
CAM_EL = math.radians(20.0)
CAM_DIST = 165.0
CAM_FOVY = math.radians(30.0)
FOG_START, FOG_DIST = 260.0, 160.0
LOOK = {"hue": -8.0, "sat": 1.25, "bright": 1.35}   # sky-blue studio
CLOUD_SEED = 4

PALETTE = os.environ.get("PALETTE", ROUND_PALETTES[0])
BPM = float(os.environ.get("MARBLE_BPM", str(BPM)))
# ================================================================= END SETTINGS

install(globals())
OID_CLOUD, OID_POT, OID_GOLD, OID_PART0 = 44, 45, 46, 60


def band_span(k, j):
    """Band j's part of slice k: (top, bottom) heights, or None where the arc has come down to the ground."""
    x = k * DX - XC
    top = ROUT - j * BAND
    if abs(x) >= top:
        return None
    y1 = STRETCH * math.sqrt(top * top - x * x)
    bot = top - BAND
    y0 = STRETCH * math.sqrt(bot * bot - x * x) if abs(x) < bot else 0.0
    if j == 0:
        y1 -= TILE_TH - 0.01
    return (y1, y0) if y1 - y0 > 0.05 else None


PARTS = [(k, j) for k in range(T) for j in range(NBANDS) if band_span(k, j) is not None]
PAINT = [(OID_PART0 + i, T + i) for i in range(len(PARTS))]
assert OID_PART0 + len(PARTS) < 255


def extra_mesh(M, mats):
    white_pass = _tile_alb[0]
    for i, (k, j) in enumerate(PARTS):
        y1, y0 = band_span(k, j)
        alb = srgb2lin(WHITE_SRGB) if white_pass is None else white_pass
        m = M.mat(alb, 0.8, 0.3, OID_PART0 + i)
        x = k * DX
        g = 0.05
        sh, ins = rrect(x, 0.0, 1.3, HALF_Z, 0.22), rrect(x, 0.0, 1.3, HALF_Z, 0.22, 0.0, 0.07)
        M.prism(ins if j else sh, ins if j else sh, y1 - (g if j else 0.0), max(0.02, y1 - y0 - 2 * g * (j > 0)), 0.0, m,
                centre=(x, 0.0))
    # clouds round both feet
    m_c = M.mat(srgb2lin((244, 247, 252)), 0.0, 0.9, OID_CLOUD)
    rng = np.random.default_rng(CLOUD_SEED)
    for foot, side in ((tile_pos(0)[0], -1), (tile_pos(T - 1)[0], 1)):
        for (dx, dz, r, dy) in ((0.0, 3.6, 3.3, 0.8), (-3.4, 2.4, 2.9, 0.4), (3.2, 2.6, 2.7, 0.2), (-2.2, -3.4, 3.2, 0.9),
                                (2.4, -3.6, 2.9, 0.6), (-5.4, -0.6, 2.4, 0.0), (5.2 * (side < 0) + 0.2, -5.0, 2.2, 0.0),
                                (-3.8, 5.0, 2.0, 0.0), (1.8, 5.6, 2.1, 0.0)):
            if side > 0 and dx > 1.5:
                dx = 1.4                       # the pot stands on this side
            M.sphere((foot + dx + rng.uniform(-0.3, 0.3), dy + 0.35 * r, dz + rng.uniform(-0.3, 0.3)), r, m_c, 36, 0.92,
                     0.0)
    # the pot: a black iron cauldron, coins in it up to the level the marbles land on
    m_pot = M.mat(srgb2lin((30, 30, 36)), 0.9, 0.28, OID_POT)
    r, rim = JAR_R, POT_RIM
    M.lathe(JAR_C, [(0.0, 0.5), (r * 0.62, 0.5), (r * 0.95, 1.5), (r + 0.75, 3.4), (r + 0.75, 4.6), (r + 0.35, 6.0),
                    (r + 0.30, 6.5), (r + 0.95, 6.75), (r + 1.0, 7.05), (r + 0.75, rim), (r + 0.15, rim),
                    (r, rim - 0.25), (r, JAR_BASE - 0.4)], m_pot)
    for a in (0.6, 2.7, 4.8):
        c = (JAR_C[0] + 3.6 * math.cos(a), JAR_C[1] + 3.6 * math.sin(a))
        M.cylinder(c, 0.6, 0.0, 1.4, m_pot)
    m_g = [M.mat(srgb2lin(c), 0.8, 0.22, OID_GOLD) for c in ((255, 214, 70), (255, 198, 44), (255, 226, 110))]
    M.cylinder(JAR_C, r + 0.05, JAR_BASE - 0.6, JAR_BASE - 0.16, m_g[1])
    for i in range(130):                       # coins lying on the gold, some tilted
        a, q = rng.uniform(0, 2 * math.pi), (r - 0.7) * math.sqrt(rng.uniform(0, 1))
        coin(M, (JAR_C[0] + q * math.cos(a), JAR_BASE - 0.12 + rng.uniform(-0.05, 0.05), JAR_C[1] + q * math.sin(a)),
             0.62, 0.07, rng.normal(0, 0.14, 2), m_g[i % 3])
    for a in (1.15, 1.9, 0.2, 5.6):            # and a few spilled on the floor
        q = r + rng.uniform(2.0, 3.6)
        coin(M, (JAR_C[0] + q * math.cos(a), 0.08, JAR_C[1] + q * math.sin(a)), 0.62, 0.07, (0.0, 0.0), m_g[0])


def coin(M, c, r, h, tilt, m, n=20):
    nrm = np.array([tilt[0], 1.0, tilt[1]])
    nrm /= np.linalg.norm(nrm)
    u = np.cross(nrm, [0.0, 0.0, 1.0])
    u /= np.linalg.norm(u)
    v = np.cross(nrm, u)
    c = np.asarray(c, float)
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        d0, d1 = math.cos(a0) * u + math.sin(a0) * v, math.cos(a1) * u + math.sin(a1) * v
        p0, p1 = c + r * d0, c + r * d1
        M.tri(c + h * nrm, p1 + h * nrm, p0 + h * nrm, nrm, nrm, nrm, m)
        M.quad(p0 - h * nrm, p1 - h * nrm, p1 + h * nrm, p0 + h * nrm, d0, d1, d1, d0, m)


GOLD_GLOW, GOLD_PULSE = 0.28, (0.55, 0.35)    # the gold's own glow, and the pulse as a marble drops in


def extra_glows(tl):
    """The pot of gold glows softly the whole time and flares as each marble drops in."""
    end = tl["n_frames"] / FPS + 1.0
    land_t = [tl["t0"] + (b + T - 1 + EXIT_BEATS) * tl["tau"] for _, b in tl["entries"]]
    ev = [(-1.0, 0.0, 1.0)] + [(t, *GOLD_PULSE) for t in land_t] + [(tl["finale_t"] + 0.6, 1.0, 0.9)]
    return [dict(oid=OID_GOLD, col=srgb2lin((255, 186, 40)), events=ev, hold=[(-1.0, end)], level=GOLD_GLOW)]


_build = build_mesh
_tile_alb = [None]


def build_mesh(tile_alb=None):
    _tile_alb[0] = tile_alb
    return _build(tile_alb)


def part_colors(tl):
    """t -> colours of the T tiles and then of every part: white until round j's first marble lands on the slice, which
    paints band j; the slice brightens on every hit, and most on the painting one."""
    import palette
    white = palette._lin(WHITE_SRGB)
    cols = np.array([palette._lin(c) for c in BANDS])
    kb = [(k, 0) for k in range(T)] + PARTS
    ks, js = np.array([k for k, _ in kb]), np.array([j for _, j in kb])
    tau, t0 = tl["tau"], tl["t0"]
    rounds = {}
    for r, b in tl["entries"]:
        rounds[r] = min(b, rounds.get(r, 1e9))
    paint_t = np.array([t0 + (rounds.get(j, 1e9) + k) * tau for k, j in kb])
    hits = [np.array(sorted({h["t"] for h in tl["hits"] if h["tile"] == k})) for k in range(T)]
    fin = tl["finale_t"]

    def colors(t):
        u = np.clip((t - (paint_t - palette.LEAD)) / palette.XFADE, 0, 1)
        w = (u * u * (3 - 2 * u))[:, None]
        c = white * (1 - w) + cols[js] * w
        amp = np.zeros(len(kb))
        for k in range(T):
            h = hits[k]
            i = int(np.searchsorted(h, t, "right")) - 1
            if i >= 0:
                amp[ks == k] += HIT_FLASH * math.exp(-(t - h[i]) / HIT_DECAY)
            tf = fin + 0.035 + k * 0.03
            if t > tf:
                amp[ks == k] += 0.8 * math.exp(-(t - tf) / 0.55)
        painted = w[:, 0] > 0.02
        new = painted & (t - paint_t < 1.5)
        amp = np.where(painted, amp, 0.25 * amp) + np.where(new, HIT_FLASH * np.exp(-np.maximum(t - paint_t, 0) / 0.35), 0.0)
        return np.round(c * (1 + amp)[:, None], 4)

    return colors


def part_state(n):
    """The colours with the first n bands painted, for previews."""
    import palette
    return np.array([palette._lin(BANDS[j] if j < n else WHITE_SRGB) for _, j in [(k, 0) for k in range(T)] + PARTS])
