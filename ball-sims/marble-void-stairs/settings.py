"""Marble Void Stairs: every setting in one place.

Marbles burst out of doors in a dreamy teal shaft, cascade down floating wooden
flights with cable railings and fall into a dark void, while the camera moves
around, looks straight down, dives through the stream and ends falling backward
into the dark, looking up.

Units are metres and seconds, z is up. The shaft is the square |x|, |y| < S.
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.environ.get("BUILD", os.path.join(HERE, "build"))

# ------------------------------------------------------------------ video
W, H, FPS = 1080, 1920, 30
if os.environ.get("RES"):
    W, H = (int(v) for v in os.environ["RES"].split("x"))
DURATION = 25.5                   # seconds
FADE_OUT = (24.6, 25.5)           # to black

# ------------------------------------------------------------------ shaft
S = 2.5                           # half width of the square shaft
Z_TOP = 6.5                       # the bright opening at the top
WALL_RGB = (150, 214, 210)        # sRGB albedo of the teal walls
# how much light reaches each height: section A, a dark band of void, section B lit again, then the void
LIGHT_PROFILE = [(8.0, 1.0), (-11.0, 1.0), (-22.0, 0.0), (-44.0, 0.0), (-51.0, 1.0), (-62.0, 1.0), (-66.0, 0.85),
                 (-84.0, 0.0)]
MARBLE_MIN_LIGHT = (0.55, -68.0, -74.0)   # below these heights the falling marbles keep this much light
LIGHT_B_ON = (9.25, 10.3)         # section B's light comes on during the dive (so the void looks bottomless before)

# ------------------------------------------------------------------ stairs
R = 0.085                         # marble radius
RISE, RUN = 0.17, 0.28            # step size
STAIR_W = 1.0                     # flight width
STEP_DEPTH = RISE + 0.06          # step block height below its tread
LANDING_TILT = 4.0                # degrees: landings lean toward their exit so marbles keep rolling
STEP_TILT = 4.0                   # degrees: treads lean forward too, so stairs drain instead of parking marbles
RAIL_H = 0.92                     # handrail height above the nosing line
WIRE_H = (0.20, 0.34, 0.48, 0.62, 0.76)

# ------------------------------------------------------------------ doors
# wall: N (y=+S), S (y=-S), E (x=+S), W (x=-S); u is x on N/S walls and y on E/W walls
DOOR_W, DOOR_H, DOOR_DEPTH = 0.92, 1.95, 0.8
DOORS = [
    # name, wall, u, palette, open time, emit seconds, burst rate, steady rate, speed, hinge (-1 or 1)
    # kill: marbles from this door vanish below this height (inside a dark band, so nobody sees it)
    dict(name="A1", wall="N", u=-1.62, pal="rainbow", t=0.30, dur=4.6, burst=170, rate=95, speed=2.2, kill=-23.5),
    dict(name="A2", wall="E", u=-1.78, pal="rainbow", t=2.50, dur=3.6, burst=150, rate=70, speed=1.8, kill=-23.5),
    dict(name="BN", wall="N", u=0.0, pal="warm", t=10.80, dur=5.2, burst=160, rate=80, speed=1.7, kill=-140.0),
    dict(name="BS", wall="S", u=0.0, pal="cool", t=10.92, dur=5.2, burst=160, rate=80, speed=1.7, kill=-140.0),
    dict(name="F", wall="E", u=0.0, pal="rainbow", t=19.55, dur=1.6, burst=320, rate=200, speed=3.2, kill=-140.0),
]
SECTION_B_Z = -58.4               # top of section B's door landings
FINAL_DOOR_Z = -66.6              # threshold of the last door (no stairs, it just sprays into the void)

PALETTES = {                      # sRGB
    "rainbow": [(235, 38, 52), (255, 140, 20), (255, 214, 30), (60, 205, 70), (20, 200, 225),
                (40, 105, 240), (150, 60, 235), (255, 80, 170)],
    "warm": [(235, 38, 52), (255, 110, 40), (255, 160, 60), (255, 80, 150), (230, 50, 110), (255, 120, 120)],
    "cool": [(30, 140, 245), (40, 200, 235), (130, 140, 255), (110, 220, 230), (70, 100, 230), (165, 150, 250)],
}

# ------------------------------------------------------------------ clouds on the walls: wall, u, z, size
CLOUDS = [
    ("N", 0.75, 2.75, 0.8), ("N", -0.6, 4.3, 0.65), ("E", 1.3, 1.2, 0.72), ("E", -0.6, 3.4, 0.9),
    ("W", 0.6, 2.2, 0.8), ("W", -1.3, 4.6, 0.6), ("S", -0.8, 1.9, 0.85), ("S", 1.3, 4.1, 0.65),
    ("E", 0.4, -1.0, 0.7), ("N", 0.5, -2.4, 0.72), ("W", 0.3, -3.4, 0.8), ("S", 0.4, -6.4, 0.72),
    ("W", -0.6, -7.4, 0.66), ("E", 0.8, -6.0, 0.78), ("N", -1.0, -7.7, 0.72), ("S", -1.4, -10.2, 0.66),
    ("E", -1.4, -53.0, 0.72), ("W", 1.4, -53.5, 0.8), ("N", 1.4, -52.4, 0.6), ("S", -1.5, -52.8, 0.66),
    ("E", 1.3, -56.2, 0.66), ("W", -1.2, -56.8, 0.72), ("N", -1.6, -55.6, 0.66), ("S", 1.6, -56.0, 0.6),
    ("E", 0.0, -63.6, 0.8), ("W", 0.2, -62.6, 0.72), ("N", -0.8, -64.6, 0.66), ("S", 0.9, -65.4, 0.72),
    ("E", 1.5, -68.8, 0.62), ("W", -1.2, -68.5, 0.66), ("N", 1.2, -69.5, 0.66),
]

# ------------------------------------------------------------------ physics
SIM = dict(
    dt=1 / 3000.0, k=1.5e5, e_wood=0.42, e_ball=0.55, e_wall=0.45, mu_wood=0.35, mu_ball=0.18,
    mu_metal=0.15, gamma_t=300.0, roll_damp=0.3, seed=11,
)

# ------------------------------------------------------------------ look
LIGHT_DIR = (0.16, 0.26, 1.0)     # key light, from above
LIGHT_ANGLE = 7.0                 # degrees, softness of its shadows
KEY = 1.05                        # key light strength
AMB = 0.62                        # ambient (sky + teal bounce) strength
AMB_TINT = (0.88, 1.0, 1.0)       # the bounce off the teal walls
SKY = 9.0                         # brightness of the opening at the top
EXPOSURE = 1.08
VFOV = 74.0                       # degrees

# ------------------------------------------------------------------ camera
# (time, position, yaw, pitch) — yaw 0 looks along +x, 90 along +y; pitch -90 looks straight down.
# Positions use Catmull-Rom between keys, angles ease between keys.
CAMERA = [
    (0.0, (0.2, -2.05, 1.2), 108.0, -14.0),
    (2.2, (0.3, -1.6, 0.6), 93.0, -23.0),
    (4.6, (0.05, -1.05, -0.45), 58.0, -36.0),
    (6.8, (-0.35, -0.25, -1.75), 20.0, -58.0),
    (8.6, (0.05, 0.0, -3.2), 6.0, -86.0),
    (9.3, (0.0, 0.0, -7.5), 4.0, -89.0),
    (10.6, (-0.4, 0.0, -50.4), 2.0, -89.5),
    (11.3, (-0.6, 0.0, -54.0), 1.0, -89.5),
    (13.8, (-0.8, 0.0, -54.75), -6.0, -89.5),
    (16.6, (-0.85, 0.0, -55.45), -14.0, -89.5),
    (17.6, (-1.1, -1.3, -57.4), -10.0, -89.0),
    (18.5, (-1.15, -1.15, -61.4), -2.0, -80.0),
    (19.6, (-1.05, -0.35, -65.6), 0.0, -12.0),
    (20.6, (-0.6, 0.1, -67.4), 0.0, 32.0),
    (21.6, (0.3, 0.6, -69.8), 0.0, 84.0),
    (22.6, (0.8, 0.9, -73.0), 0.0, 89.5),
    (25.5, (1.05, 1.05, -103.0), 0.0, 89.5),
]
CAM_ACCEL_FROM = 22.6             # after this the fall follows z0 - v0 t - a t^2 / 2 (no spline)
CAM_FALL = dict(v0=4.2, a=6.4)

# ------------------------------------------------------------------ render
AA_EXTRA = 4                      # extra samples on edge pixels
MOTION_BLUR = [(9.0, 11.0, 4), (16.8, 19.5, 5), (19.5, 21.8, 8), (21.8, 25.5, 4)]   # (from, to, subframes)
SHUTTER = 0.4                    # of a frame
THUMB_T = 15.2                    # a text-free thumbnail frame (the T junction)
