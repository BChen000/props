"""The pillar spiral: 15 square pillars, each with a rainbow cap, wind 1.2 turns inward and down around a dark
square tray, from a tall red pillar at the back right to a short magenta one beside the tray. The camera looks
steeply down from high above with a wide lens, so the tall pillars lean out toward the edges of the frame. Marbles
hop onto the red cap out of the top of the frame, hop from cap to cap, one per beat, and drop into the tray.
Lavender studio. Modelled on GJ's reference recording of Dec 12 2026: the camera, pillar positions and heights were
fitted to it (about 3 px off at 1080x1920, see README).

The design interface comes from pathbase.install(); this module then swaps the jar for the square tray, the chute
for an entry hop from above the frame, and builds square pillars.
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

# ===================================================================== SETTINGS (shipped values)
NAME = "pillar_spiral"
T = 15
SPIRAL_C = (0.84, 0.66)             # centre of the spiral (the tray is centred on the origin)
A0, DA = math.radians(-72.47), math.radians(30.86)   # angle of pillar 0, then this much per pillar
R0, R1 = 26.08, 10.96               # radius of pillar 0 and of the last pillar
Y0, Y1 = 42.07, 7.53                # cap top of pillar 0 and of the last pillar
HALF = 1.57                         # half the side of a pillar (a marble's radius is 1)
TILE_TH, BEVEL, COL_INSET = 0.45, 0.05, 0.06
TRAY_HALF, TRAY_H, TRAY_WALL, TRAY_FLOOR = 6.62, 2.58, 0.55, 0.40
ENTRY_UP = 34.0                     # the entry hop starts this far above the top cap (out of the frame)


def tile_pos(k):
    u = k / (T - 1)
    a, r = A0 + DA * k, R0 + (R1 - R0) * u
    return (SPIRAL_C[0] + r * math.cos(a), Y0 + (Y1 - Y0) * u, SPIRAL_C[1] + r * math.sin(a))


def tile_shape(k, inset):
    x, _, z = tile_pos(k)
    return MK.polygon(x, z, (HALF - inset) * math.sqrt(2.0), 4, math.pi / 4)


PILLAR, ROD_R, TILE_RAD = "column", 0.15, 1.1
JAR_GAP, JAR_R, JAR_BASE, JAR_TOP = 5.0, 4.0, TRAY_FLOOR, TRAY_H     # unused: the tray replaces the jar
HOP_APEX, DY_REF = 2.6, (Y0 - Y1) / (T - 1)
BPM = 180.0
_RAINBOW = [(253, 76, 62), (253, 132, 60), (252, 192, 60), (237, 233, 56), (154, 219, 54), (80, 208, 55),
            (41, 202, 74), (41, 204, 145), (41, 210, 214), (45, 182, 249), (51, 126, 250), (53, 76, 253),
            (102, 72, 252), (171, 77, 253), (253, 86, 253)]
_MARBLES = [(246, 246, 246), (90, 205, 235), (245, 120, 165), (250, 150, 70), (165, 130, 245), (80, 135, 245),
            (250, 205, 80), (100, 205, 130), (240, 95, 95), (200, 240, 255)]
PALETTES = {"rainbow": dict(keys=_RAINBOW, marbles=_MARBLES)}
ROUND_PALETTES = ["rainbow"] * 5
BASE_GLOW = 0.18
CAM_TARGET = np.array([-2.64, 0.0, -8.42])
CAM_AZ = math.radians(50.1)
CAM_EL = math.radians(66.61)
CAM_DIST = 118.2
CAM_FOVY = math.radians(62.16)
FOG_START, FOG_DIST = 400.0, 200.0
LOOK = {"hue": 32.0, "sat": 0.8, "bright": 1.25}    # soft lavender studio
PILLAR_SRGB = (68, 66, 66)          # the pillars and the tray: charcoal (the lavender light tints it)
LIGHT_FROM = (0.86, 0.08, 1.25)     # key light: camera right, toward the camera, up (long shadows to the left)
LIGHT_ANG = math.radians(34.0)      # a big soft key light
SUN_SCALE, SKY_SCALE = 0.75, 1.6    # key light and sky fill against look.py's, for soft, light shadows
FLOOR_RAMP = (0.72, 1.10)           # floor brightness from the top left corner to the bottom right one
CAP_SAT = 1.15                      # cap colours are pushed this much further from grey than _RAINBOW

PALETTE = os.environ.get("PALETTE", ROUND_PALETTES[0])
BPM = float(os.environ.get("MARBLE_BPM", str(BPM)))
# ================================================================= END SETTINGS


def _saturate(c, k):
    lin = np.array(srgb2lin(c))
    lum = 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]
    lin = np.clip(lum + k * (lin - lum), 0.0, 1.0)
    s = np.where(lin <= 0.0031308, 12.92 * lin, 1.055 * np.power(lin, 1 / 2.4) - 0.055)
    return tuple(int(round(v * 255)) for v in s)


PALETTES["rainbow"]["keys"] = [_saturate(c, CAP_SAT) for c in _RAINBOW]
# this design's light: a softer key and more sky fill (look.py is per process, and the scene header reads it)
look.LIGHT_COL = look.LIGHT_COL * SUN_SCALE
look.SKY_Z, look.SKY_H = look.SKY_Z * SKY_SCALE, look.SKY_H * SKY_SCALE
LIGHT_COL, SKY_Z, SKY_H = look.LIGHT_COL, look.SKY_Z, look.SKY_H

install(globals())

OID_TRAY = 41
CATCHER = dict(kind="box", x=(-TRAY_HALF + TRAY_WALL, TRAY_HALF - TRAY_WALL),
               z=(-TRAY_HALF + TRAY_WALL, TRAY_HALF - TRAY_WALL), floor=TRAY_FLOOR, top=TRAY_H)
EXIT_JITTER = 2.6


def exit_land():
    """The last hop lands a third of the way from the last pillar's side of the tray to its middle."""
    x, _, z = tile_top(T - 1)
    d = np.array([x, z]) / math.hypot(x, z)
    c = d * (TRAY_HALF - TRAY_WALL) * 0.35
    return np.array([c[0], TRAY_FLOOR + R, c[1]])


_P0 = land(0)


def feeder(t_to_land):
    """Before tile 0 the marble falls straight down onto the top cap from ENTRY_UP above it, landing at the speed of
    a hop; earlier than that it waits far away (hidden)."""
    vy = (land(1)[1] - _P0[1] + 0.5 * G * TAU ** 2) / TAU
    v_land = G * TAU - vy                           # downward speed a hop lands with
    t_fall = (-v_land + math.sqrt(v_land ** 2 + 2 * G * ENTRY_UP)) / G
    if t_to_land > t_fall:
        return _P0 + np.array([0.0, 1e4, 0.0]), np.zeros(3)
    t = t_to_land
    return _P0 + np.array([0.0, v_land * t + 0.5 * G * t * t, 0.0]), np.array([0.0, -(v_land + G * t), 0.0])


def hidden(c):
    return c[1] > 5e3


def light_dir():
    pos, fwd, right, up = camera()
    toward = -np.array([fwd[0], 0.0, fwd[2]])
    toward /= np.linalg.norm(toward)
    rh = np.array([right[0], 0.0, right[2]])
    rh /= np.linalg.norm(rh)
    d = LIGHT_FROM[0] * rh + LIGHT_FROM[1] * toward + np.array([0.0, LIGHT_FROM[2], 0.0])
    return d / np.linalg.norm(d)


def write_scene(path, meshpath, w, h, ns, na):
    """look.write_scene_header with this design's own key light (direction and size)."""
    keep = look.light_dir_for, look.LIGHT_ANG
    look.light_dir_for, look.LIGHT_ANG = (lambda cam: light_dir()), LIGHT_ANG
    try:
        with open(path, "w") as f:
            look.write_scene_header(f, camera(), CAM_FOVY, CAM_SHIFT, w, h, ns, na, FOG_START, FOG_DIST)
            f.write(f"mesh {meshpath}\n")
    finally:
        look.light_dir_for, look.LIGHT_ANG = keep


def vignette(sx, sy):
    """A soft diagonal ramp (the floor gets lighter toward the bottom right) on top of look.py's vignette."""
    u = np.clip(0.55 * sx + 0.45 * sy, 0.0, 1.0)
    u = u * u * (3 - 2 * u)
    return look.vignette(sx, sy) * (FLOOR_RAMP[0] + (FLOOR_RAMP[1] - FLOOR_RAMP[0]) * u)


def build_mesh(tile_alb=None):
    M = MK.Mesh()
    tile_m = [M.mat(TILE_LIN[k] if tile_alb is None else tile_alb, 1.0, 0.25, OID_TILE0 + k) for k in range(T)]
    m_col = M.mat(srgb2lin(PILLAR_SRGB), 0.35, 0.55, 40)
    m_tray = M.mat(srgb2lin(PILLAR_SRGB), 0.35, 0.55, OID_TRAY)
    for k in range(T):
        x, y, z = tile_top(k)
        M.prism(tile_shape(k, 0.0), tile_shape(k, BEVEL), y, TILE_TH, BEVEL, tile_m[k], centre=(x, z))
        sh = tile_shape(k, COL_INSET)
        M.prism(sh, sh, y - TILE_TH + 0.01, y - TILE_TH + 0.01, 0.0, m_col, centre=(x, z))
    h, w = TRAY_HALF, TRAY_WALL
    ax = (np.array([1.0, 0, 0]), np.array([0, 1.0, 0]), np.array([0, 0, 1.0]))
    M.box(np.array([0.0, TRAY_FLOOR / 2, 0.0]), ax, (h, TRAY_FLOOR / 2, h), m_tray)
    for s in (-1, 1):
        M.box(np.array([s * (h - w / 2), TRAY_H / 2, 0.0]), ax, (w / 2, TRAY_H / 2, h), m_tray)
        M.box(np.array([0.0, TRAY_H / 2, s * (h - w / 2)]), ax, (h - w, TRAY_H / 2, w / 2), m_tray)
    return M


def pan(k):
    x, _, _ = project(tile_top(k))
    return float(np.clip((x / W - 0.5) * 1.1, -0.5, 0.5))
