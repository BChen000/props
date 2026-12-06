"""The thin staircase: 24 thin, narrow slats, each floating on one needle-thin rod, in a long straight line from high
up down to a glass jar. The slats are barely wider than a marble and a quarter as thick as the old tiles, so the
marbles look like they hop down a staircase of glowing cards. A narrow chute feeds the top slat; the jar at the
bottom catches the marbles.

Design interface: see spiral_ring.py.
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
NAME = "thin"
T = 24
DX = 2.05                   # step along the stairs
DY = 1.0                    # drop per step
Y_LAST = 9.0                # top of the bottom slat (the jar sits below it)
Y0 = Y_LAST + (T - 1) * DY
SLAT_HX, SLAT_HZ = 0.80, 1.30   # half depth (along) and half width (across): barely wider than a marble
SLAT_TH, BEVEL = 0.20, 0.05
ROD_R = 0.13
JAR_C = ((T - 1) * DX + 4.6, 0.0)
JAR_R, JAR_BASE, JAR_TOP, JAR_GLASS_T = 3.1, 0.6, 7.2, 0.12
FEED_SLOPE = math.radians(6.0)
FEED_LEN = 22.0
FEED_IN_HW, FEED_WALL_T, FEED_WALL_H, FEED_FLOOR_T = 1.18, 0.24, 0.85, 0.30

BPM = float(os.environ.get("MARBLE_BPM", "176"))
TAU = 60.0 / BPM
HOP_APEX = 1.1

PALETTES = {    # night to sunrise, round by round
    "night": dict(keys=[(70, 90, 255), (110, 80, 250), (150, 80, 240), (90, 150, 255), (60, 210, 240)],
                  marbles=[(246, 246, 246), (255, 214, 90), (255, 150, 200), (140, 240, 170), (255, 170, 90),
                           (200, 220, 255), (255, 120, 140)]),
    "dawn": dict(keys=[(120, 120, 255), (200, 110, 240), (255, 110, 190), (255, 140, 140), (255, 190, 120)],
                 marbles=[(246, 246, 246), (90, 200, 255), (150, 120, 255), (120, 236, 200), (255, 230, 120),
                          (90, 140, 255), (255, 150, 220)]),
    "sunrise": dict(keys=[(255, 120, 120), (255, 160, 80), (255, 210, 70), (255, 240, 140), (200, 240, 120)],
                    marbles=[(246, 246, 246), (255, 120, 80), (255, 200, 60), (255, 150, 190), (120, 210, 255),
                             (180, 140, 255), (255, 236, 150)]),
}
ROUND_PALETTES = ["night", "dawn", "sunrise"]
PALETTE = os.environ.get("PALETTE", ROUND_PALETTES[0])
BASE_GLOW = 0.22            # thin slats: a little more constant glow so they read

OID_TILE0 = 1
OID_ROD, OID_JAR, OID_FEED, OID_GLASS = 40, 41, 42, 50

CAM_TARGET = np.array([28.0, 10.0, 0.0])
CAM_AZ = math.radians(64.0)
CAM_EL = math.radians(16.0)
CAM_DIST = 120.0
CAM_FOVY = math.radians(30.0)
CAM_SHIFT = (0.0, 0.0)
FOG_START, FOG_DIST = 170.0, 120.0
LOOK = {"hue": 95.0, "sat": 0.8, "bright": 0.62}     # soft rose dawn studio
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


def tile_top(k):
    """Top centre of slat k (k = -1 is the virtual slat the chute lines up with)."""
    return np.array([k * DX, Y0 - k * DY, 0.0])


def land(k):
    return tile_top(k) + np.array([0.0, R, 0.0])


def exit_land():
    """The hop off the bottom slat drops into the glass jar."""
    return np.array([JAR_C[0] - 0.4, JAR_BASE + R, JAR_C[1]])


CATCHER = dict(kind="ring", centre=JAR_C, r_in=0.0, r_out=JAR_R, floor=JAR_BASE, top=JAR_TOP)
EXIT_JITTER = 1.2

G = ((math.sqrt(2 * HOP_APEX) + math.sqrt(2 * HOP_APEX + 2 * DY)) / TAU) ** 2

# ----------------------------------------------------------------------------------------- feeder chute
_P0, _Pm = land(0), land(-1)
_u = (_P0 - _Pm) * np.array([1.0, 0.0, 1.0])
FEED_U = _u / np.linalg.norm(_u)
FEED_VX = float(np.linalg.norm(_u)) / TAU
_vup = (land(1)[1] - _P0[1] + 0.5 * G * TAU * TAU) / TAU
V_LAND = G * TAU - _vup
FEED_TF = (V_LAND - FEED_VX * math.tan(FEED_SLOPE)) / G
FEED_EXIT = _P0 - FEED_U * FEED_VX * FEED_TF + np.array(
    [0.0, FEED_VX * math.tan(FEED_SLOPE) * FEED_TF + 0.5 * G * FEED_TF ** 2, 0.0])
FEED_DIR = FEED_U * math.cos(FEED_SLOPE) - np.array([0.0, math.sin(FEED_SLOPE), 0.0])


def feeder(t_to_land):
    if t_to_land > FEED_TF:
        s = (t_to_land - FEED_TF) * FEED_VX / math.cos(FEED_SLOPE)
        return FEED_EXIT - s * FEED_DIR, FEED_DIR * FEED_VX / math.cos(FEED_SLOPE)
    dt = FEED_TF - t_to_land
    v0 = FEED_U * FEED_VX - np.array([0.0, FEED_VX * math.tan(FEED_SLOPE), 0.0])
    return FEED_EXIT + v0 * dt - np.array([0.0, 0.5 * G * dt * dt, 0.0]), v0 - np.array([0.0, G * dt, 0.0])


def hidden(c):
    return float((c - FEED_EXIT) @ FEED_DIR) < -FEED_LEN + 3.0


def _rect(x, z, hx, hz):
    return [(x - hx, z - hz), (x + hx, z - hz), (x + hx, z + hz), (x - hx, z + hz)][::-1]


# ----------------------------------------------------------------------------------------- geometry
def build_mesh(tile_alb=None):
    M = MK.Mesh()
    tile_m = [M.mat(TILE_LIN[k] if tile_alb is None else tile_alb, 1.0, 0.20, OID_TILE0 + k) for k in range(T)]
    m_rod = M.mat(DARK_LIN, 0.9, 0.30, OID_ROD)
    m_jar = M.mat(DARK_LIN, 0.5, 0.40, OID_JAR)
    m_feed = M.mat(DARK_LIN, 0.5, 0.45, OID_FEED)
    m_glass = M.mat((0.85, 0.92, 1.0), 0.0, 0.05, OID_GLASS, 1.0)
    m_rim = M.mat(srgb2lin((214, 224, 236)), 0.8, 0.2, OID_JAR)
    for k in range(T):
        x, y, z = tile_top(k)
        M.prism(_rect(x, z, SLAT_HX, SLAT_HZ), _rect(x, z, SLAT_HX - BEVEL, SLAT_HZ - BEVEL), y, SLAT_TH, BEVEL,
                tile_m[k], centre=(x, z))
        M.cylinder((x, z), ROD_R, 0.0, y - SLAT_TH + 0.01, m_rod, cap_top=False)
        M.cylinder((x, z), 0.55, 0.0, 0.16, m_rod)          # a small foot
    # the glass jar: dark base, clear wall, light rim
    cx, cz = JAR_C
    M.cylinder(JAR_C, JAR_R + JAR_GLASS_T + 0.25, 0.0, JAR_BASE, m_jar)
    n = 96
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        for r, sgn in ((JAR_R, -1.0), (JAR_R + JAR_GLASS_T, 1.0)):
            p = lambda a, y: (cx + r * math.cos(a), y, cz + r * math.sin(a))
            n0, n1 = (sgn * math.cos(a0), 0.0, sgn * math.sin(a0)), (sgn * math.cos(a1), 0.0, sgn * math.sin(a1))
            M.quad(p(a0, JAR_BASE), p(a1, JAR_BASE), p(a1, JAR_TOP), p(a0, JAR_TOP), n0, n1, n1, n0, m_glass)
        q = lambda r, a: (cx + r * math.cos(a), JAR_TOP, cz + r * math.sin(a))
        M.flatquad(q(JAR_R, a0), q(JAR_R + JAR_GLASS_T, a0), q(JAR_R + JAR_GLASS_T, a1), q(JAR_R, a1), m_rim)
    # the chute
    side = np.cross(FEED_DIR, [0.0, 1.0, 0.0])
    side /= np.linalg.norm(side)
    nrm_up = np.cross(side, FEED_DIR)
    base = FEED_EXIT - nrm_up * R
    top_end = base - FEED_DIR * FEED_LEN
    hw = FEED_IN_HW
    M.box(0.5 * (base + top_end) - nrm_up * FEED_FLOOR_T / 2, (FEED_DIR, nrm_up, side),
          (FEED_LEN / 2, FEED_FLOOR_T / 2, hw + FEED_WALL_T), m_feed)
    for s in (-1, 1):
        c = 0.5 * (base + top_end) + nrm_up * (FEED_WALL_H - FEED_FLOOR_T) / 2 + side * s * (hw + FEED_WALL_T / 2)
        M.box(c, (FEED_DIR, nrm_up, side), (FEED_LEN / 2, (FEED_WALL_H + FEED_FLOOR_T) / 2, FEED_WALL_T / 2), m_feed)
    for px in (5.0, 15.0):              # thin legs under the chute
        c = base - FEED_DIR * px
        M.cylinder((float(c[0]), float(c[2])), ROD_R * 1.4, 0.0, float(c[1]) - FEED_FLOOR_T, m_rod, cap_top=False)
    return M


def write_scene(path, meshpath, w, h, ns, na):
    with open(path, "w") as f:
        look.write_scene_header(f, camera(), CAM_FOVY, CAM_SHIFT, w, h, ns, na, FOG_START, FOG_DIST)
        f.write(f"mesh {meshpath}\n")


def spill(k, c):
    x, y, z = tile_top(k)
    if abs(c[1] - R - y) > 3.0:
        return None
    return np.array([min(max(c[0], x - SLAT_HX), x + SLAT_HX), y, min(max(c[2], z - SLAT_HZ), z + SLAT_HZ)])


def pan(k):
    x, _, _ = project(tile_top(k))
    return float(np.clip((x / W - 0.5) * 1.3, -0.6, 0.6))


def extra_glows(tl):
    return []
