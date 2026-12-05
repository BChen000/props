"""The spiral staircase: 24 chunky wedge steps on dark wedge pillars wind three quarters of the way round a circle,
from the top at the back right, round the back and the left, down to the front, like the rainbow staircase bent into
a ring. Marbles drop out of a tube onto the top step and leap from the bottom step into a glass dish in the middle
of the ring.

Design interface (used by ../make_video.py, ../choreo.py and ../music.py): look values from look.py, the camera,
T tiles with tile_top(k)/land(k), exit_land(), feeder(), hidden(), the catcher (CATCHER), build_mesh(),
spill(k, c), pan(k), extra_glows(tl), TILE_SRGB/TILE_LIN, MARBLE_SRGB, PALETTES.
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
from designs import gradient

# ===================================================================== SETTINGS (shipped values)
NAME = "spiral_ring"
T = 24
SPAN = math.radians(276.0)          # the stairs go this far round; the gap faces the right
DTH = SPAN / (T - 1)
TH0 = math.radians(180.0) + SPAN / 2  # top step at the back right (camera looks from +z)
DIR = -1                            # then round the back, the left side and the front
DY = 1.0                            # drop per step
Y_LAST = 3.4                        # top of the bottom step
Y0 = Y_LAST + (T - 1) * DY
R_IN, R_OUT = 8.4, 13.6             # inner and outer edge of the steps
R_LAND = 11.0                       # marbles land on this circle
GAP_DEG = 1.1                       # angular gap between neighbouring steps
STEP_TH, BEVEL = 0.85, 0.12         # chunky steps (the old staircase: 0.7)
PIL_IN, PIL_OUT, PIL_GAP_DEG = 8.9, 13.0, 2.6    # the dark pillar under each step
DISH_R, DISH_BASE, DISH_WALL_H, DISH_GLASS_T = 5.6, 0.55, 1.5, 0.12
TUBE_R, TUBE_LEN = 1.45, 30.0       # feeder tube straight above the top step
DROP_H = 4.0                        # marbles fall this far out of the tube onto the top step

BPM = float(os.environ.get("MARBLE_BPM", "162"))
TAU = 60.0 / BPM
HOP_APEX = 1.45

PALETTES = {    # tile gradient key colours (top step first) and marble colours
    "sunset": dict(keys=[(255, 214, 64), (255, 160, 40), (255, 100, 64), (250, 70, 120), (220, 64, 190),
                         (156, 70, 236), (96, 92, 246)],
                   marbles=[(246, 246, 246), (60, 220, 230), (120, 236, 140), (255, 230, 90), (90, 150, 255),
                            (255, 140, 200), (190, 240, 255), (255, 186, 90), (150, 120, 255), (90, 230, 190)]),
    "aurora": dict(keys=[(120, 255, 190), (40, 226, 200), (30, 190, 240), (60, 130, 250), (120, 92, 246),
                         (190, 80, 236), (246, 80, 196)],
                   marbles=[(246, 246, 246), (255, 196, 60), (255, 120, 90), (255, 150, 200), (255, 230, 120),
                            (250, 90, 120), (255, 170, 60), (255, 210, 230), (200, 255, 120), (255, 120, 40)]),
    "rainbow-gold": dict(keys=[(255, 206, 40), (170, 220, 40), (40, 204, 110), (30, 196, 200), (50, 140, 250),
                               (130, 84, 240), (220, 70, 200), (246, 56, 90)],
                         marbles=[(246, 246, 246), (232, 40, 52), (255, 196, 48), (40, 170, 96), (60, 120, 250),
                                  (214, 80, 210), (255, 132, 40), (88, 210, 230), (186, 140, 255), (255, 110, 150)]),
}
ROUND_PALETTES = ["sunset", "aurora", "rainbow-gold"]   # round r paints the stairs with this gradient
PALETTE = os.environ.get("PALETTE", ROUND_PALETTES[0])
BASE_GLOW = 0.16                    # tiles glow this much all the time (hits add on top)

OID_TILE0 = 1
OID_PILLAR, OID_DISH, OID_TUBE, OID_GLASS = 40, 41, 42, 50

CAM_TARGET = np.array([0.0, 11.6, 0.6])
CAM_AZ = math.radians(6.0)
CAM_EL = math.radians(33.0)
CAM_DIST = 93.0
CAM_FOVY = math.radians(30.0)
CAM_SHIFT = (0.0, 0.0)
FOG_START, FOG_DIST = 170.0, 120.0
LOOK = {"hue": -40.0, "sat": 1.1, "bright": 0.30}    # deep teal studio
# ================================================================= END SETTINGS

for _k in ("CAM_AZ", "CAM_EL"):
    if os.environ.get(_k):
        globals()[_k] = math.radians(float(os.environ[_k]))
if os.environ.get("CAM_DIST"):
    CAM_DIST = float(os.environ["CAM_DIST"])
if os.environ.get("CAM_TARGET"):
    CAM_TARGET = np.array([float(v) for v in os.environ["CAM_TARGET"].split(",")])

TILE_SRGB = gradient(PALETTES[PALETTE]["keys"], T)
TILE_LIN = [srgb2lin(c) for c in TILE_SRGB]
MARBLE_SRGB = PALETTES[PALETTE]["marbles"]


def camera():
    return look.camera_from(CAM_TARGET, CAM_AZ, CAM_EL, CAM_DIST)


def light_dir():
    return look.light_dir_for(camera())


def project(p, w=W, h=H):
    return look.project_with(camera(), CAM_FOVY, CAM_SHIFT, p, w, h)


def theta(k):
    return TH0 + DIR * k * DTH


def y_top(k):
    return Y0 - k * DY


def tile_top(k):
    th = theta(k)
    return np.array([R_LAND * math.cos(th), y_top(k), R_LAND * math.sin(th)])


def land(k):
    return tile_top(k) + np.array([0.0, R, 0.0])


def exit_land():
    """The hop off the bottom step leaps into the glass dish in the middle."""
    th = theta(T - 1)
    return np.array([1.6 * math.cos(th), DISH_BASE + R, 1.6 * math.sin(th)])


CATCHER = dict(kind="ring", centre=(0.0, 0.0), r_in=0.0, r_out=DISH_R, floor=DISH_BASE,
               top=DISH_BASE + DISH_WALL_H)

G = ((math.sqrt(2 * HOP_APEX) + math.sqrt(2 * HOP_APEX + 2 * DY)) / TAU) ** 2
FALL_H = DROP_H
FALL_T = math.sqrt(2 * FALL_H / G)
TUBE_MOUTH = land(0)[1] + FALL_H - R - 0.05      # a waiting marble sits just inside the mouth


def feeder(t_to_land):
    """Straight down out of the tube onto the top step; waiting marbles queue up inside the tube."""
    p0 = land(0)
    if t_to_land >= FALL_T:
        return p0 + np.array([0.0, FALL_H + 2.1 * (t_to_land - FALL_T) / TAU, 0.0]), np.zeros(3)
    tf = FALL_T - t_to_land
    return p0 + np.array([0.0, FALL_H - 0.5 * G * tf * tf, 0.0]), np.array([0.0, -G * tf, 0.0])


def hidden(c):
    """Inside the tube (above its mouth, over the top step)."""
    p0 = land(0)
    return math.hypot(c[0] - p0[0], c[2] - p0[2]) < TUBE_R and c[1] - R > TUBE_MOUTH - 0.01


# ----------------------------------------------------------------------------------------- geometry
def build_mesh(tile_alb=None):
    """tile_alb: one albedo for every tile (the white and black passes of ../palette.py); None: the gradient."""
    M = MK.Mesh()
    tile_m = [M.mat(TILE_LIN[k] if tile_alb is None else tile_alb, 1.0, 0.22, OID_TILE0 + k) for k in range(T)]
    m_pil = M.mat(DARK_LIN, 0.5, 0.45, OID_PILLAR)
    m_dish = M.mat(DARK_LIN, 0.5, 0.40, OID_DISH)
    m_tube = M.mat(DARK_LIN, 0.6, 0.35, OID_TUBE)
    m_glass = M.mat((0.85, 0.92, 1.0), 0.0, 0.05, OID_GLASS, 1.0)
    m_rim = M.mat(srgb2lin((214, 224, 236)), 0.8, 0.2, OID_DISH)
    g = math.radians(GAP_DEG) / 2
    pg = math.radians(PIL_GAP_DEG) / 2
    for k in range(T):
        th = theta(k)
        a0, a1 = th - DTH / 2 + g, th + DTH / 2 - g
        full, nrm = MK.wedge(R_IN, R_OUT, a0, a1)
        ins, _ = MK.wedge(R_IN, R_OUT, a0, a1, inset=BEVEL)
        rc = 0.5 * (R_IN + R_OUT)
        cen = (rc * math.cos(th), rc * math.sin(th))
        M.prism(full, ins, y_top(k), STEP_TH, BEVEL, tile_m[k], smooth_sides=nrm, centre=cen)
        pf, pn = MK.wedge(PIL_IN, PIL_OUT, th - DTH / 2 + pg, th + DTH / 2 - pg)
        yb = y_top(k) - STEP_TH + 0.02
        M.prism(pf, pf, yb, yb, 0.0, m_pil, smooth_sides=pn, centre=cen)
    # glass dish in the middle: dark base, clear wall, light rim
    M.cylinder((0.0, 0.0), DISH_R + DISH_GLASS_T, 0.0, DISH_BASE, m_dish)
    n = 96
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        for r, sgn in ((DISH_R, -1.0), (DISH_R + DISH_GLASS_T, 1.0)):
            p = lambda a, y: (r * math.cos(a), y, r * math.sin(a))
            n0, n1 = (sgn * math.cos(a0), 0.0, sgn * math.sin(a0)), (sgn * math.cos(a1), 0.0, sgn * math.sin(a1))
            M.quad(p(a0, DISH_BASE), p(a1, DISH_BASE), p(a1, DISH_BASE + DISH_WALL_H), p(a0, DISH_BASE + DISH_WALL_H),
                   n0, n1, n1, n0, m_glass)
        y = DISH_BASE + DISH_WALL_H
        q = lambda r, a: (r * math.cos(a), y, r * math.sin(a))
        M.flatquad(q(DISH_R, a0), q(DISH_R + DISH_GLASS_T, a0), q(DISH_R + DISH_GLASS_T, a1), q(DISH_R, a1), m_rim)
    # feeder tube straight above the top step, open at the bottom
    p0 = land(0)
    for i in range(48):
        a0, a1 = 2 * math.pi * i / 48, 2 * math.pi * (i + 1) / 48
        for r, sgn in ((TUBE_R, 1.0), (TUBE_R - 0.18, -1.0)):
            p = lambda a, y: (p0[0] + r * math.cos(a), y, p0[2] + r * math.sin(a))
            n0, n1 = (sgn * math.cos(a0), 0.0, sgn * math.sin(a0)), (sgn * math.cos(a1), 0.0, sgn * math.sin(a1))
            M.quad(p(a0, TUBE_MOUTH), p(a1, TUBE_MOUTH), p(a1, TUBE_MOUTH + TUBE_LEN), p(a0, TUBE_MOUTH + TUBE_LEN),
                   n0, n1, n1, n0, m_tube)
        p = lambda r, a: (p0[0] + r * math.cos(a), TUBE_MOUTH, p0[2] + r * math.sin(a))
        M.flatquad(p(TUBE_R - 0.18, a0), p(TUBE_R, a0), p(TUBE_R, a1), p(TUBE_R - 0.18, a1), m_tube)
    return M


def write_scene(path, meshpath, w, h, ns, na):
    with open(path, "w") as f:
        look.write_scene_header(f, camera(), CAM_FOVY, CAM_SHIFT, w, h, ns, na, FOG_START, FOG_DIST)
        f.write(f"mesh {meshpath}\n")


def spill(k, c):
    """Nearest point of step k's top face to a marble centre."""
    yk = y_top(k)
    if abs(c[1] - R - yk) > 4.0:
        return None
    r = min(max(math.hypot(c[0], c[2]), R_IN), R_OUT)
    a = math.atan2(c[2], c[0])
    th = theta(k)
    da = (a - th + math.pi) % (2 * math.pi) - math.pi
    da = max(-DTH / 2, min(DTH / 2, da))
    return np.array([r * math.cos(th + da), yk, r * math.sin(th + da)])


def pan(k):
    x, _, _ = project(tile_top(k))
    return float(np.clip((x / W - 0.5) * 1.3, -0.6, 0.6))


def extra_glows(tl):
    return []
