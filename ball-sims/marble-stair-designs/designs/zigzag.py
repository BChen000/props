"""The zigzag staircase: 24 chunky hexagon tiles on dark hexagon pillars in four rows of six that switch back and
forth. Each row runs the other way from the one above and stands one lane nearer the camera, so the stairs come
down toward you like a mountain road: across, turn, back across, turn. A chute feeds the back row from the left; a
clear glass trough at the front catches the marbles.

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
NAME = "zigzag"
ROWS, PER_ROW = 4, 6
T = ROWS * PER_ROW
DX = 3.45                   # step along a row
DY = 1.55                   # drop per step within a row
DY_TURN = 1.1               # drop from the end of one row onto the start of the next
DZ = 4.4                    # each row stands this much nearer the camera than the one above
Z_BACK = -1.5 * DZ          # the back (top) row
X_L = -2.5 * DX             # left and right ends of every row
Y_LAST = 3.2                # top of the last tile
Y0 = Y_LAST + ROWS * (PER_ROW - 1) * DY + (ROWS - 1) * DY_TURN
HEX_R = 1.78                # tile circumradius (corners point along the row)
TILE_TH, BEVEL = 0.80, 0.11
PIL_R = 1.36                # hexagon pillar under each tile
TROUGH_X = (X_L - 2.5, -X_L + 2.5)
TROUGH_Z = (Z_BACK + (ROWS - 1) * DZ + 2.0, Z_BACK + (ROWS - 1) * DZ + 7.0)
TROUGH_BASE, TROUGH_WALL_H, TROUGH_GLASS_T = 0.5, 1.4, 0.12
FEED_SLOPE = math.radians(6.0)
FEED_LEN = 34.0
FEED_IN_HW, FEED_WALL_T, FEED_WALL_H, FEED_FLOOR_T = 1.18, 0.30, 0.95, 0.38

BPM = float(os.environ.get("MARBLE_BPM", "210"))
TAU = 60.0 / BPM
HOP_APEX = 1.35

PALETTES = {
    "ice": dict(keys=[(180, 255, 240), (60, 236, 226), (40, 190, 250), (60, 130, 252), (110, 92, 248),
                      (170, 76, 240), (236, 80, 220)],
                marbles=[(246, 246, 246), (255, 196, 60), (255, 120, 90), (255, 150, 200), (255, 232, 120),
                         (250, 90, 120), (255, 170, 60), (200, 255, 120), (255, 210, 230), (255, 120, 40)]),
    "candy": dict(keys=[(255, 120, 200), (255, 110, 140), (255, 150, 80), (255, 212, 60), (150, 236, 80),
                        (60, 226, 200), (90, 170, 255)],
                  marbles=[(246, 246, 246), (130, 90, 250), (40, 200, 240), (255, 90, 160), (255, 220, 90),
                           (90, 230, 160), (180, 120, 255), (255, 140, 60), (120, 210, 255), (250, 250, 200)]),
    "neon": dict(keys=[(255, 60, 160), (255, 80, 80), (255, 160, 40), (255, 232, 60), (110, 240, 70),
                       (40, 230, 220), (70, 120, 255), (160, 80, 255)],
                 marbles=[(246, 246, 246), (255, 196, 48), (60, 220, 230), (255, 110, 150), (140, 240, 110),
                          (120, 150, 255), (255, 150, 60), (200, 160, 255), (255, 240, 170), (90, 230, 190)]),
}
ROUND_PALETTES = ["ice", "candy", "neon"]   # round r paints the stairs with this gradient
PALETTE = os.environ.get("PALETTE", ROUND_PALETTES[0])
BASE_GLOW = 0.16            # tiles glow this much all the time (hits add on top)

OID_TILE0 = 1
OID_PILLAR, OID_TROUGH, OID_FEED, OID_GLASS = 40, 41, 42, 50

CAM_TARGET = np.array([0.6, 18.6, 1.0])
CAM_AZ = math.radians(10.0)
CAM_EL = math.radians(25.0)
CAM_DIST = 104.0
CAM_FOVY = math.radians(30.0)
CAM_SHIFT = (0.0, 0.0)
FOG_START, FOG_DIST = 170.0, 120.0
LOOK = {"hue": 75.0, "sat": 1.0, "bright": 0.30}     # dark plum studio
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


def row_of(k):
    return k // PER_ROW, k % PER_ROW


def tile_top(k):
    """Top centre of tile k (k = -1 is the virtual tile the chute lines up with)."""
    if k < 0:
        return np.array([X_L + k * DX, Y0 - k * DY, Z_BACK])
    r, j = row_of(k)
    x = X_L + j * DX if r % 2 == 0 else -X_L - j * DX
    y = Y0 - (r * (PER_ROW - 1) + j) * DY - r * DY_TURN
    return np.array([x, y, Z_BACK + r * DZ])


def land(k):
    return tile_top(k) + np.array([0.0, R, 0.0])


def exit_land():
    """The hop off the last tile goes toward the camera, into the glass trough."""
    last = tile_top(T - 1)
    return np.array([last[0] + 3.0, TROUGH_BASE + R, 0.5 * (TROUGH_Z[0] + TROUGH_Z[1])])


CATCHER = dict(kind="box", x=TROUGH_X, z=TROUGH_Z, floor=TROUGH_BASE, top=TROUGH_BASE + TROUGH_WALL_H,
               slope=(4.0, 0.0))   # the trough floor tips a hair to the right, so marbles fill it from the right end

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


# ----------------------------------------------------------------------------------------- geometry
def build_mesh(tile_alb=None):
    """tile_alb: one albedo for every tile (the white and black passes of ../palette.py); None: the gradient."""
    M = MK.Mesh()
    tile_m = [M.mat(TILE_LIN[k] if tile_alb is None else tile_alb, 1.0, 0.20, OID_TILE0 + k) for k in range(T)]
    m_pil = M.mat(DARK_LIN, 0.5, 0.45, OID_PILLAR)
    m_base = M.mat(DARK_LIN, 0.5, 0.40, OID_TROUGH)
    m_feed = M.mat(DARK_LIN, 0.5, 0.45, OID_FEED)
    m_glass = M.mat((0.85, 0.92, 1.0), 0.0, 0.05, OID_GLASS, 1.0)
    m_rim = M.mat(srgb2lin((214, 224, 236)), 0.8, 0.2, OID_TROUGH)
    for k in range(T):
        x, y, z = tile_top(k)
        full = MK.polygon(x, z, HEX_R, 6, 0.0)
        ins = MK.polygon(x, z, HEX_R, 6, 0.0, inset=BEVEL)
        M.prism(full, ins, y, TILE_TH, BEVEL, tile_m[k], centre=(x, z))
        pil = MK.polygon(x, z, PIL_R, 6, 0.0)
        yb = y - TILE_TH + 0.02
        M.prism(pil, pil, yb, yb, 0.0, m_pil, centre=(x, z))
    (x0, x1), (z0, z1) = TROUGH_X, TROUGH_Z
    g = TROUGH_GLASS_T
    I3 = ((1, 0, 0), (0, 1, 0), (0, 0, 1))
    box = lambda a, b, m: M.box(0.5 * (np.array(a) + np.array(b)), I3, 0.5 * (np.array(b) - np.array(a)), m)
    box((x0 - g, 0.0, z0 - g), (x1 + g, TROUGH_BASE, z1 + g), m_base)
    yt = TROUGH_BASE + TROUGH_WALL_H
    for a, b in (((x0 - g, TROUGH_BASE, z0 - g), (x0, yt, z1 + g)), ((x1, TROUGH_BASE, z0 - g), (x1 + g, yt, z1 + g)),
                 ((x0, TROUGH_BASE, z0 - g), (x1, yt, z0)), ((x0, TROUGH_BASE, z1), (x1, yt, z1 + g))):
        box(a, b, m_glass)
    for a, b in (((x0 - g, yt, z0 - g), (x0, yt + 0.06, z1 + g)), ((x1, yt, z0 - g), (x1 + g, yt + 0.06, z1 + g)),
                 ((x0, yt, z0 - g), (x1, yt + 0.06, z0)), ((x0, yt, z1), (x1, yt + 0.06, z1 + g))):
        box(a, b, m_rim)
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
    return M


def write_scene(path, meshpath, w, h, ns, na):
    with open(path, "w") as f:
        look.write_scene_header(f, camera(), CAM_FOVY, CAM_SHIFT, w, h, ns, na, FOG_START, FOG_DIST)
        f.write(f"mesh {meshpath}\n")


def spill(k, c):
    x, y, z = tile_top(k)
    if abs(c[1] - R - y) > 4.0:
        return None
    d = np.array([c[0] - x, 0.0, c[2] - z])
    n = np.linalg.norm(d)
    lim = HEX_R * 0.866
    if n > lim:
        d *= lim / n
    return np.array([x + d[0], y, z + d[2]])


def pan(k):
    x, _, _ = project(tile_top(k))
    return float(np.clip((x / W - 0.5) * 1.3, -0.6, 0.6))


def extra_glows(tl):
    return []
