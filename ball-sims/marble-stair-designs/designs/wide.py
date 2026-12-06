"""The wide staircase: 12 long, wide steps on dark risers, like a grand staircase, wide enough for a whole row of
marbles to hop down side by side. Marbles that enter on the same beat ride in a row (LAT, LAT_STEP: ../choreo.py),
so a row lands on one step together and plays the melody note with its chord. A wide ramp at the top feeds the rows;
a wide dark tray at the bottom catches them.

Design interface: see spiral_ring.py; this design adds LAT and LAT_STEP (side-by-side rows).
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
NAME = "wide"
T = 12
DX = 2.9                    # step along the stairs
DY = 1.45                   # drop per step
Y_LAST = 3.0                # top of the bottom step
Y0 = Y_LAST + (T - 1) * DY
TILE_HX = 1.30              # half depth of a step (along the stairs)
W_HALF = 7.4                # half width of a step (across the stairs)
TILE_TH, BEVEL = 0.62, 0.10
RISER_HX = 0.95             # the dark riser under each step
LAT = (0.0, 0.0, 1.0)       # rows of marbles line up across the stairs
LAT_STEP = 2.55
EXIT_JITTER = 0.5
TRAY_X = ((T - 1) * DX + 2.6, (T - 1) * DX + 12.0)
TRAY_Z = (-W_HALF - 0.6, W_HALF + 0.6)
TRAY_FLOOR, TRAY_TOP, TRAY_WALL = 0.5, 2.1, 0.5
FEED_SLOPE = math.radians(7.0)
FEED_LEN = 18.0
FEED_IN_HW, FEED_WALL_T, FEED_WALL_H, FEED_FLOOR_T = W_HALF - 0.4, 0.34, 1.0, 0.40

BPM = float(os.environ.get("MARBLE_BPM", "132"))
TAU = 60.0 / BPM
HOP_APEX = 1.5

PALETTES = {
    "royal": dict(keys=[(255, 214, 70), (255, 160, 50), (240, 90, 80), (214, 60, 140), (150, 60, 210),
                        (90, 80, 230)],
                  marbles=[(246, 246, 246), (60, 210, 240), (255, 220, 90), (120, 236, 150), (255, 140, 200),
                           (150, 170, 255), (255, 170, 70)]),
    "mint": dict(keys=[(170, 255, 200), (60, 230, 190), (40, 200, 230), (60, 140, 250), (130, 100, 250),
                       (200, 90, 240)],
                 marbles=[(246, 246, 246), (255, 196, 60), (255, 110, 110), (255, 160, 210), (255, 236, 130),
                          (250, 140, 60), (200, 255, 120)]),
    "rainbow": dict(keys=[(240, 60, 60), (255, 150, 40), (255, 222, 50), (90, 220, 80), (40, 190, 230),
                          (80, 110, 250), (170, 80, 240)],
                    marbles=[(246, 246, 246), (232, 46, 56), (255, 196, 48), (40, 180, 100), (60, 120, 250),
                             (214, 80, 210), (255, 132, 40)]),
}
ROUND_PALETTES = ["royal", "mint", "rainbow"]
PALETTE = os.environ.get("PALETTE", ROUND_PALETTES[0])
BASE_GLOW = 0.16

OID_TILE0 = 1
OID_RISER, OID_TRAY, OID_FEED = 40, 41, 42

CAM_TARGET = np.array([19.0, 8.0, 0.0])
CAM_AZ = math.radians(56.0)
CAM_EL = math.radians(30.0)
CAM_DIST = 118.0
CAM_FOVY = math.radians(30.0)
CAM_SHIFT = (0.0, 0.0)
FOG_START, FOG_DIST = 170.0, 120.0
LOOK = {"hue": 25.0, "sat": 1.2, "bright": 0.34}     # deep navy studio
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
    """Top centre of step k (k = -1 is the virtual step the ramp lines up with)."""
    return np.array([k * DX, Y0 - k * DY, 0.0])


def land(k):
    return tile_top(k) + np.array([0.0, R, 0.0])


def exit_land():
    """The hop off the bottom step goes on into the middle of the tray (each row keeps its spread)."""
    return np.array([(T - 1) * DX + 6.0, TRAY_FLOOR + R, 0.0])


CATCHER = dict(kind="box", x=TRAY_X, z=TRAY_Z, floor=TRAY_FLOOR, top=TRAY_TOP)

G = ((math.sqrt(2 * HOP_APEX) + math.sqrt(2 * HOP_APEX + 2 * DY)) / TAU) ** 2

# ----------------------------------------------------------------------------------------- feeder ramp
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
    m_riser = M.mat(DARK_LIN, 0.5, 0.45, OID_RISER)
    m_tray = M.mat(DARK_LIN, 0.5, 0.42, OID_TRAY)
    m_feed = M.mat(DARK_LIN, 0.5, 0.45, OID_FEED)
    I3 = ((1, 0, 0), (0, 1, 0), (0, 0, 1))
    box = lambda a, b, m: M.box(0.5 * (np.array(a) + np.array(b)), I3, 0.5 * (np.array(b) - np.array(a)), m)
    for k in range(T):
        x, y, z = tile_top(k)
        full = _rect(x, z, TILE_HX, W_HALF)
        ins = _rect(x, z, TILE_HX - BEVEL, W_HALF - BEVEL)
        M.prism(full, ins, y, TILE_TH, BEVEL, tile_m[k], centre=(x, z))
        box((x - RISER_HX, 0.0, -W_HALF + 0.5), (x + RISER_HX, y - TILE_TH + 0.02, W_HALF - 0.5), m_riser)
    (x0, x1), (z0, z1) = TRAY_X, TRAY_Z
    w = TRAY_WALL
    box((x0 - w, 0.0, z0 - w), (x1 + w, TRAY_FLOOR, z1 + w), m_tray)
    for a, b in (((x0 - w, 0.0, z0 - w), (x0, TRAY_TOP, z1 + w)), ((x1, 0.0, z0 - w), (x1 + w, TRAY_TOP, z1 + w)),
                 ((x0, 0.0, z0 - w), (x1, TRAY_TOP, z0)), ((x0, 0.0, z1), (x1, TRAY_TOP, z1 + w))):
        box(a, b, m_tray)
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
    for px in (6.0, 14.0):              # legs under the ramp
        c = base - FEED_DIR * px
        yb = float(c[1]) - FEED_FLOOR_T
        for s in (-1, 1):
            q = c + side * s * (hw - 0.8)
            box((q[0] - 0.5, 0.0, q[2] - 0.5), (q[0] + 0.5, yb, q[2] + 0.5), m_feed)
    return M


def write_scene(path, meshpath, w, h, ns, na):
    with open(path, "w") as f:
        look.write_scene_header(f, camera(), CAM_FOVY, CAM_SHIFT, w, h, ns, na, FOG_START, FOG_DIST)
        f.write(f"mesh {meshpath}\n")


def spill(k, c):
    x, y, z = tile_top(k)
    if abs(c[1] - R - y) > 4.0:
        return None
    return np.array([min(max(c[0], x - TILE_HX), x + TILE_HX), y, min(max(c[2], -W_HALF), W_HALF)])


def pan(k):
    x, _, _ = project(tile_top(k))
    return float(np.clip((x / W - 0.5) * 1.3, -0.6, 0.6))


def extra_glows(tl):
    return []
