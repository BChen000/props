"""Solid, Liquid, Gas: a thin glass tank of marbles standing on a walnut heater, with a thermometer beside it.

The marbles move in one plane (z = 0) between a felt back panel and the front glass; their motion comes from
sim.py. The heater's coil sits in a window in the base, under a copper plate that is the tank's floor; both glow
orange while it heats and ice blue while it cools. The back panel is cut into bands that warm up from the bottom.
The thermometer's column is a stack of segments that light up red as the marbles' temperature rises, with an
ice-blue ring where the crystal melts and an orange ring where the liquid boils. No words anywhere.

Triangle mesh for ../marble-raytrace-kit/meshtrace.c (Y up, Z toward the camera, marble radius = 1 unit).
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PROPS = os.environ.get("PROPS", os.path.normpath(os.path.join(HERE, "..", "..")))   # the repo root
KIT = os.path.join(PROPS, "ball-sims", "marble-raytrace-kit")
sys.path.insert(0, KIT)
sys.path.insert(0, HERE)
import look

look.set_hue(float(os.environ.get("HUE", "20")), float(os.environ.get("SAT", "0.85")),
             float(os.environ.get("BRIGHT", "0.55")))
from look import (W, H, FPS, R, LIGHT_ANG, LIGHT_COL, SKY_Z, SKY_H, EXPOSURE, FLOOR_LIN, DARK_LIN,  # noqa: E402
                  srgb2lin, vignette, tonemap)
from meshkit import Mesh                                                                            # noqa: E402
import sim                                                                                          # noqa: E402

# ===================================================================== SETTINGS
TANK_W, TANK_H = sim.TANK_W, sim.TANK_H   # inside of the tank (from the sim)
Y0 = 8.0                       # the tank's inside floor: the top of the copper plate
BACK_Z = -1.1                  # front face of the back panel (marbles sit at z = 0)
GLASS_Z = 1.1                  # inside face of the front glass
POST_W = 1.1                   # the walnut posts either side of the tank
FRAME_Z = -0.25                # front face of the walnut frame (posts and cap): behind the marbles' plane
BASE_X = (-13.4, 15.2)         # the walnut heater base; its top is the plate's bottom
BASE_Z = (-3.4, 3.4)
WIN = (-8.6, 8.6, 1.5, 5.9)    # the heater window in the base's front: x0, x1, y0, y1
COIL_Y = (2.35, 3.35, 4.35, 5.35)
COIL_R = 0.30
THERMO_X, THERMO_Z = 13.15, 0.6
THERMO_Y = (Y0 + 2.2, Y0 + 29.0)   # bottom and top of the thermometer's column
N_SEG = 20                     # the column's segments
T_MAX = 640.0                  # temperature at the top of the column (it reads sqrt(T / T_MAX))
MELT_T, BOIL_T = 36.0, 130.0   # where the ice-blue and orange rings sit (where the sim melts and starts to boil)
N_BAND = 16                    # the back panel's bands, which warm up from the bottom
BACK_SRGB = (40, 52, 84)       # the felt behind the marbles
COLORS = [(150, 80, 222), (52, 112, 236), (56, 186, 88), (246, 204, 48), (246, 138, 38), (232, 56, 60)]  # rows, bottom up

OID_COIL, OID_PLATE, OID_BULB = 1, 2, 3
OID_SEG0 = 10                  # 10 .. 10 + N_SEG - 1
OID_WOOD, OID_BRASS, OID_DARK, OID_GLASS, OID_TICK, OID_MELT, OID_BOIL = 40, 41, 42, 44, 45, 46, 47
OID_BAND0 = 60                 # 60 .. 60 + N_BAND - 1

CAM_TARGET = np.array([float(os.environ.get("CAM_TX", "0.9")), float(os.environ.get("CAM_TY", "21.0")), 0.0])
CAM_AZ = math.radians(float(os.environ.get("CAM_AZ", "5")))
CAM_EL = math.radians(float(os.environ.get("CAM_EL", "12")))
CAM_DIST = float(os.environ.get("CAM_DIST", "104"))
CAM_FOVY = math.radians(30.0)
CAM_SHIFT = (0.0, float(os.environ.get("CAM_SY", "0.0")))
FOG_START, FOG_DIST = 400.0, 300.0
# ================================================================= END SETTINGS

HW = TANK_W / 2


def level(T):
    """Thermometer reading, 0..1, for a temperature."""
    return float(np.clip(math.sqrt(max(T, 0.0) / T_MAX), 0.0, 1.0))


def seg_y(k):
    """Bottom and top of column segment k."""
    y0, y1 = THERMO_Y
    h = (y1 - y0) / N_SEG
    return y0 + k * h, y0 + (k + 1) * h


def level_y(T):
    y0, y1 = THERMO_Y
    return y0 + level(T) * (y1 - y0)


def world(p2):
    """Sim coordinates (x, y above the tank floor) -> world point at z = 0."""
    return np.array([p2[0], Y0 + p2[1], 0.0])


def camera():
    return look.camera_from(CAM_TARGET, CAM_AZ, CAM_EL, CAM_DIST)


def light_dir():
    return look.light_dir_for(camera())


def project(p, w=W, h=H):
    return look.project_with(camera(), CAM_FOVY, CAM_SHIFT, p, w, h)


def build_mesh():
    M = Mesh()
    m_wood = M.mat(srgb2lin((118, 70, 42)), 0.9, 0.24, OID_WOOD)
    m_dwood = M.mat(srgb2lin((72, 42, 28)), 0.9, 0.26, OID_WOOD)
    m_brass = M.mat(srgb2lin((226, 176, 86)), 1.5, 0.15, OID_BRASS)
    m_dark = M.mat(srgb2lin((24, 22, 26)), 0.6, 0.4, OID_DARK)
    m_coil = M.mat(srgb2lin((92, 84, 80)), 1.2, 0.2, OID_COIL)
    m_plate = M.mat(srgb2lin((200, 116, 74)), 1.5, 0.14, OID_PLATE)
    m_glass = M.mat((0.86, 0.92, 1.0), 0.0, 0.04, OID_GLASS, 1.0)
    m_tube = M.mat((0.86, 0.92, 1.0), 0.0, 0.04, OID_GLASS, 1.0)
    m_col = [M.mat(srgb2lin((70, 60, 64)), 0.4, 0.3, OID_SEG0 + k) for k in range(N_SEG)]
    m_bulb = M.mat(srgb2lin((214, 40, 36)), 1.2, 0.18, OID_BULB)
    m_tick = M.mat(srgb2lin((226, 176, 86)), 1.5, 0.15, OID_TICK)
    m_melt = M.mat(srgb2lin((120, 200, 255)), 1.0, 0.2, OID_MELT)
    m_boil = M.mat(srgb2lin((255, 140, 40)), 1.0, 0.2, OID_BOIL)
    m_band = [M.mat(srgb2lin(BACK_SRGB), 0.2, 0.6, OID_BAND0 + k) for k in range(N_BAND)]

    # the heater base: a walnut block with a window in its front for the coil, brass trim
    M.mark("base")
    bx0, bx1 = BASE_X
    bz0, bz1 = BASE_Z
    top = Y0 - 0.5
    wx0, wx1, wy0, wy1 = WIN
    zr = bz1 - 1.1                                     # the window's back wall
    M.aabox((bx0, 0.0, bz0), (bx1, top, zr), m_wood)
    M.aabox((bx0, 0.0, zr), (wx0, top, bz1), m_wood)
    M.aabox((wx1, 0.0, zr), (bx1, top, bz1), m_wood)
    M.aabox((wx0, 0.0, zr), (wx1, wy0, bz1), m_wood)
    M.aabox((wx0, wy1, zr), (wx1, top, bz1), m_wood)
    M.aabox((wx0, wy0, zr - 0.02), (wx1, wy1, zr + 0.02), m_dark)
    M.aabox((bx0 - 0.3, top - 0.35, bz0 - 0.3), (bx1 + 0.3, top, bz1 + 0.3), m_brass)
    M.aabox((bx0 - 0.3, 0.0, bz0 - 0.3), (bx1 + 0.3, 0.45, bz1 + 0.3), m_dwood)
    for (a, b) in (((wx0 - 0.35, wy0 - 0.35), (wx1 + 0.35, wy0)), ((wx0 - 0.35, wy1), (wx1 + 0.35, wy1 + 0.35)),
                   ((wx0 - 0.35, wy0), (wx0, wy1)), ((wx1, wy0), (wx1 + 0.35, wy1))):
        M.aabox((a[0], a[1], bz1), (b[0], b[1], bz1 + 0.12), m_brass)
    # the coil: a serpentine heating element in the window
    M.mark("coil")
    zc = zr + 0.55
    xa, xb = wx0 + 0.9, wx1 - 0.9
    for i, y in enumerate(COIL_Y):
        M.tube((xa, y, zc), (xb, y, zc), COIL_R, m_coil, n=14)
        if i + 1 < len(COIL_Y):
            xe = xb if i % 2 == 0 else xa
            sgn = 1 if i % 2 == 0 else -1
            yc = 0.5 * (y + COIL_Y[i + 1])
            rr = 0.5 * (COIL_Y[i + 1] - y)
            pts = [(xe + sgn * rr * math.sin(math.pi * u / 8), yc - rr * math.cos(math.pi * u / 8)) for u in range(9)]
            for (x0, y0_), (x1, y1_) in zip(pts[:-1], pts[1:]):
                M.tube((x0, y0_, zc), (x1, y1_, zc), COIL_R, m_coil, n=14)
    x_end = xa if len(COIL_Y) % 2 == 0 else xb          # the two leads go into the back wall
    M.tube((xa, COIL_Y[0], zc), (xa, COIL_Y[0], zr), COIL_R, m_coil, n=12)
    M.tube((x_end, COIL_Y[-1], zc), (x_end, COIL_Y[-1], zr), COIL_R, m_coil, n=12)
    for x in np.linspace(wx0 + 0.2, wx1 - 0.2, 5):
        M.aabox((x - 0.18, wy0, zr), (x + 0.18, wy0 + 0.25, zc), m_brass)   # little brass coil rests

    # the copper plate: the tank's floor
    M.mark("plate")
    M.aabox((-HW - 0.02, Y0 - 0.5, BACK_Z - 0.05), (HW + 0.02, Y0, GLASS_Z + 0.2), m_plate)

    # the tank: back panel in bands, walnut posts and cap, the front glass
    M.mark("tank")
    hb = (TANK_H + 0.6) / N_BAND
    for k in range(N_BAND):
        y0_, y1_ = Y0 - 0.5 + k * hb, Y0 - 0.5 + (k + 1) * hb
        M.aabox((-HW - 0.3, y0_, BACK_Z - 0.5), (HW + 0.3, y1_, BACK_Z), m_band[k])
    # the walnut frame stands behind the marbles' plane, so the key light (from the upper right and a little in
    # front) reaches every marble through the glass
    for sgn in (-1, 1):
        xi, xo = sgn * HW, sgn * (HW + POST_W)
        M.aabox((min(xi, xo), Y0 - 0.5, BACK_Z - 0.6), (max(xi, xo), Y0 + TANK_H + 0.2, FRAME_Z), m_wood)
        M.aabox((min(xi, xo) - 0.06, Y0 + 0.4, FRAME_Z), (max(xi, xo) + 0.06, Y0 + 0.8, FRAME_Z + 0.12), m_brass)
        M.aabox((min(xi, xo) - 0.06, Y0 + TANK_H - 1.0, FRAME_Z), (max(xi, xo) + 0.06, Y0 + TANK_H - 0.6, FRAME_Z + 0.12),
                m_brass)
    M.aabox((-HW - POST_W - 0.4, Y0 + TANK_H + 0.16, BACK_Z - 0.9), (HW + POST_W + 0.4, Y0 + TANK_H + 1.4, FRAME_Z),
            m_wood)
    M.aabox((-HW - POST_W - 0.5, Y0 + TANK_H + 1.4, BACK_Z - 1.0), (HW + POST_W + 0.5, Y0 + TANK_H + 1.7, FRAME_Z + 0.1),
            m_brass)
    M.mark("glass")
    M.aabox((-HW, Y0, GLASS_Z), (HW, Y0 + TANK_H, GLASS_Z + 0.16), m_glass)             # front
    for sgn in (-1, 1):                                                                 # sides
        M.aabox((min(sgn * HW, sgn * (HW + 0.16)), Y0, BACK_Z), (max(sgn * HW, sgn * (HW + 0.16)), Y0 + TANK_H,
                                                                     GLASS_Z + 0.16), m_glass)
    M.aabox((-HW - 0.16, Y0 + TANK_H, BACK_Z), (HW + 0.16, Y0 + TANK_H + 0.16, GLASS_Z + 0.16), m_glass)   # lid

    # the thermometer: a glass tube with a red bulb and a column of segments, brass ticks, two coloured rings
    M.mark("thermometer")
    tx, tz = THERMO_X, THERMO_Z
    ty0, ty1 = THERMO_Y
    M.lathe((tx, tz), [(0.0, top), (1.75, top), (1.75, top + 0.35), (1.0, top + 0.6), (0.0, top + 0.6)], m_brass, n=40)
    bulb_c = (tx, top + 0.6 + 1.25, tz)
    M.lathe((tx, tz), [(0.0, bulb_c[1] - 1.1)] + [(1.1 * math.sin(math.pi * u / 12), bulb_c[1] - 1.1 * math.cos(math.pi * u / 12))
                                                 for u in range(1, 12)] + [(0.0, bulb_c[1] + 1.1)], m_bulb, n=36)
    M.lathe((tx, tz), [(0.0, bulb_c[1] - 1.3)] + [(1.3 * math.sin(math.pi * u / 12), bulb_c[1] - 1.3 * math.cos(math.pi * u / 12))
                                                 for u in range(1, 9)] + [(0.72, bulb_c[1] + 1.0), (0.72, ty1 + 0.4),
                                                                          (0.5, ty1 + 0.85), (0.0, ty1 + 0.95)],
            m_tube, n=36)
    M.tube((tx, bulb_c[1] + 0.9, tz), (tx, ty0, tz), 0.36, m_bulb, n=20)
    for k in range(N_SEG):
        a, b = seg_y(k)
        M.tube((tx, a + 0.02, tz), (tx, b - 0.02, tz), 0.36, m_col[k], n=20, caps=True)
    for k in range(11):
        y = ty0 + k * (ty1 - ty0) / 10
        M.lathe((tx, tz), [(0.74, y - 0.07), (0.86, y - 0.07), (0.86, y + 0.07), (0.74, y + 0.07)], m_tick, n=28)
    for T, m in ((MELT_T, m_melt), (BOIL_T, m_boil)):
        y = level_y(T)
        M.lathe((tx, tz), [(0.74, y - 0.16), (1.0, y - 0.16), (1.0, y + 0.16), (0.74, y + 0.16)], m, n=32)
    for y in (ty0 + 3.0, ty1 - 2.0):          # brass clips to the post
        M.aabox((HW + POST_W - 0.05, y - 0.3, FRAME_Z - 0.35), (tx - 0.6, y + 0.3, tz + 0.25), m_brass)
        M.lathe((tx, tz), [(0.74, y - 0.35), (0.92, y - 0.35), (0.92, y + 0.35), (0.74, y + 0.35)], m_brass, n=28)
    M.mark("end")
    return M


def write_scene(path, meshpath, w, h, ns, na):
    with open(path, "w") as f:
        look.write_scene_header(f, camera(), CAM_FOVY, CAM_SHIFT, w, h, ns, na, FOG_START, FOG_DIST)
        f.write(f"mesh {meshpath}\n")


if __name__ == "__main__":
    m = build_mesh()
    print("tris", len(m.tris))
    for name, p in {"tankTL": (-HW, Y0 + TANK_H, 0), "tankBR": (HW, Y0, 0), "baseL": (BASE_X[0], 0, BASE_Z[1]),
                    "baseR": (BASE_X[1], 0, BASE_Z[1]), "thermoTop": (THERMO_X, THERMO_Y[1] + 1, THERMO_Z),
                    "capTop": (0, Y0 + TANK_H + 1.6, 0)}.items():
        x, y, _ = project(p)
        print(f"{name}: ({x / W:.3f}, {y / H:.3f})")
    x0, _, _ = project((0, 20, 0)); x1, _, _ = project((1, 20, 0))
    print("marble radius px", round(abs(x1 - x0), 1))
