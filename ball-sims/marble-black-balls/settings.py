"""Settings for "More Black Balls Every Round" (Marble Pop): eight marbles on a treadmill of cream tiles, black
balls drop from the sky and smash holes, the marbles dodge, anyone over a hole falls out to its pad, more black
balls every round, the last marble left wins. Every value here is the shipped one; env vars override a few.
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PROPS = os.path.abspath(os.path.join(HERE, "..", ".."))
KIT = os.path.join(PROPS, "ball-sims", "marble-raytrace-kit")
sys.path.insert(0, KIT)
import look  # noqa: E402

# ===================================================================== SETTINGS (shipped values)
W, H, FPS = 1080, 1920, 30
R = 1.0                                   # marble radius
TEAM = [("RED", (242, 52, 46)), ("ORANGE", (250, 138, 28)), ("YELLOW", (252, 214, 40)), ("GREEN", (58, 206, 78)),
        ("TEAL", (26, 194, 186)), ("BLUE", (54, 112, 246)), ("PURPLE", (152, 64, 236)), ("PINK", (246, 92, 178))]
NCOL = 8
T = 3.0                                   # tile pitch
GAP = 0.13                                # grout gap between tiles
HT = 0.42                                 # tile thickness
LHW = NCOL * T / 2                        # lane half width (12)
ZFRONT, ZFAR = 0.0, -460.0
TILE_SRGB = (236, 224, 196)               # cream tiles
WOOD_SRGB = (104, 64, 40)                 # walnut rails, apron, shelf
RAIL = (LHW, LHW + 1.6, -3.6, 0.75, ZFAR, 1.9)          # x0 x1 y0 y1 z0 z1 (left rail mirrored)
APRON = (-3.6, 0.5, 0.0, 1.9, LHW + 1.6)                # y0 y1 z0 z1 x-half
CHUTE = (-2.35, 1.12, 0.26)               # chute centre y, radius, brass ring width (on the apron's front face)
SHELF = (-5.0, -4.45, 1.9, 5.7, LHW + 1.6)              # y0 y1 z0 z1 x-half
PAD_SP, PAD_Z, PAD_Y0, PAD_Y1, PAD_R = 2.72, 3.75, -4.45, -4.27, 1.16
LEGS = (LHW + 0.35, LHW + 1.25, -15.0, -3.6, 0.45, 26.0, -22.0, 17)   # x0 x1 y0 y1 half-depth spacing z-start count
FLOOR_Y = -15.0                           # studio floor
FOG = (170.0, 140.0)
CAM_TARGET = (0.0, -2.0, -12.0)
CAM_EL = math.radians(float(os.environ.get("CAM_EL", "28.5")))
CAM_DIST = float(os.environ.get("CAM_DIST", "46.5"))
CAM_FOVY = math.radians(float(os.environ.get("CAM_FOVY", "64")))
CAM_SHIFT = (0.0, -0.10)
SAMPLES = tuple(int(v) for v in os.environ.get("SAMPLES", "24,32").split(","))   # static: key-light, ambient

# the game
V_SCROLL = 7.0                            # treadmill speed, units/s
Z_LINE = -5.0                             # the marbles roll in place on this line
X_MIN, X_MAX = -LHW + R + 0.05, LHW - R - 0.05
SPACING = 2 * R + 0.06
FALL_MARGIN = 0.22                        # a marble falls once its centre is this far inside a hole
SAFE_MARGIN = 0.32                        # the planner keeps centres this far outside a hole
HORIZON = 1.8                             # how far ahead (s) a marble sees holes coming
HARD = 0.95                               # holes arriving sooner than this are walls to the planner
BLIND = 0.16                              # the round's victim sees its hole this late
CENTER_PULL = 0.6                         # marbles settle back to the middle of a tile when nothing is coming
VICTIM_PULL = 8.0                         # the round's victim sits squarely on a tile
VMAX, ACC = 7.5, 55.0                     # sideways speed and acceleration
BALL_R = 1.28                             # black balls
DROP_H = 30.0                             # black balls start this high
G_DROP = 62.0
LEAD = (2.55, 3.25)                       # impact-to-arrival time range
ROUND_LEN = 4.0
VOLLEYS = [                               # per round: (impact time in the round, balls); the first holds the aimed one
    [(0.55, 1), (1.45, 2)],
    [(0.35, 2), (1.25, 2)],
    [(0.35, 3), (1.25, 3)],
    [(0.35, 4), (1.25, 4)],
    [(0.35, 5), (1.25, 5)],
    [(0.35, 6), (1.25, 6)],
    [(0.35, 7), (1.15, 7), (1.85, 6)],
]
VICTIMS = os.environ.get("VICTIMS", "YELLOW,RED,TEAL,GREEN,BLUE,ORANGE,PURPLE").split(",")
SEED = int(os.environ.get("SEED", "11"))
TRIES = 14                                # volley re-draws until only the scripted marble falls
WIN_HOLD = 3.6                            # celebration after the last fall
LOOP_FADE = 0.5                           # crossfade back to the first frame, so it loops
# studio colour per round (hue turn, saturation, brightness): blue-gray, violet, teal, rose, forest, indigo, ember;
# the winner's colour after the last fall
ROUND_HUES = [(0, 1.0, 1.0), (60, 1.0, 0.85), (300, 0.85, 0.8), (110, 1.0, 0.8), (255, 0.85, 0.75),
              (30, 1.1, 0.75), (140, 1.0, 0.7)]
# ================================================================= END SETTINGS

FILE = "Marble_More_Black_Balls"


def srgb2lin(c):
    return look.srgb2lin(c)


def camera():
    return look.camera_from(np.array(CAM_TARGET, float), 0.0, CAM_EL, CAM_DIST)


def light_dir():
    return look.light_dir_for(camera())


def col_x(c):
    return (c + 0.5) * T - LHW


def pad_x(k):
    return (k - (NCOL - 1) / 2) * PAD_SP


def palette(hue=0, sat=1.0, bright=1.0, glow=None):
    """The studio colours turned like look.set_hue (BG_TOP, BG_BOT, BG_GLOW, SKY_Z, SKY_H, FLOOR, DARK)."""
    a, b = math.cos(math.radians(hue)), math.sin(math.radians(hue))
    m = np.array([[0.213 + 0.787 * a - 0.213 * b, 0.715 - 0.715 * a - 0.715 * b, 0.072 - 0.072 * a + 0.928 * b],
                  [0.213 - 0.213 * a + 0.143 * b, 0.715 + 0.285 * a + 0.140 * b, 0.072 - 0.072 * a - 0.283 * b],
                  [0.213 - 0.213 * a - 0.787 * b, 0.715 - 0.715 * a + 0.715 * b, 0.072 + 0.928 * a + 0.072 * b]])
    base = [look.BG_TOP, look.BG_BOT, look.BG_GLOW, look.SKY_Z, look.SKY_H, look.FLOOR_LIN, look.DARK_LIN]
    out = []
    for c in base:
        c = m @ c
        lum = 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
        out.append(np.maximum(lum + sat * (c - lum), 0.0) * bright)
    if glow is None:
        glow = 1.0 if hue == 0 else 0.62
    out[2] = out[2] * glow
    return np.concatenate(out)


def write_scene(path, ns, na):
    pos, fwd, right, up = camera()
    L = light_dir()
    with open(path, "w") as f:
        f.write(f"res {W} {H}\n")
        f.write("cam " + " ".join(f"{v:.9g}" for v in [*pos, *fwd, *right, *up, math.tan(CAM_FOVY / 2), *CAM_SHIFT]) + "\n")
        f.write("light " + " ".join(f"{v:.9g}" for v in [*L, look.LIGHT_ANG, *look.LIGHT_COL]) + "\n")
        f.write(f"tile {T} {GAP} {HT} {NCOL} {LHW} {ZFRONT} {ZFAR}\n")
        f.write("tilecol " + " ".join(f"{v:.6g}" for v in srgb2lin(TILE_SRGB)) + "\n")
        f.write("woodcol " + " ".join(f"{v:.6g}" for v in srgb2lin(WOOD_SRGB)) + "\n")
        f.write("rail " + " ".join(f"{v:.6g}" for v in RAIL) + "\n")
        f.write("apron " + " ".join(f"{v:.6g}" for v in APRON) + "\n")
        f.write("chute " + " ".join(f"{v:.6g}" for v in CHUTE) + "\n")
        f.write("shelf " + " ".join(f"{v:.6g}" for v in SHELF) + "\n")
        f.write(f"pad {NCOL} {PAD_SP} {PAD_Z} {PAD_Y0} {PAD_Y1} {PAD_R}\n")
        f.write("legs " + " ".join(f"{v:.6g}" for v in LEGS) + "\n")
        f.write(f"floor {FLOOR_Y}\n")
        f.write(f"fog {FOG[0]} {FOG[1]}\n")
        f.write("bg " + " ".join(f"{v:.6g}" for v in [*look.BG_GLOW_POS, look.BG_GLOW_RAD, look.VIG, look.EXPOSURE]) + "\n")
        f.write("palette " + " ".join(f"{v:.6g}" for v in palette()) + "\n")
        f.write(f"samples {ns} {na}\n")
