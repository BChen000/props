"""Every setting of the marble table games, in one place (shipped values).

Three games share one engine (physics on a flat felt table, a path-traced static set, marbles painted on by the
kit's compositor): GAME = "curling" (closest to the centre wins), "pool" (the last coloured marble on the table wins)
and "golf" (the first marble in the hole wins). The shipped values are the curling Short; EPISODE=<name> runs
episodes/<name>.py at the end of this file, and episodes/pool.py and episodes/golf.py turn it into the other two.

Units: the marble radius R is 1. y is up, x to the right, z toward the camera. The felt is at y = FELT_Y.
"""
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.environ.get("BUILD_DIR", os.path.join(HERE, "build_preview" if os.environ.get("PREVIEW") else "build"))

# ----------------------------------------------------------------------------------------------- video
W, H, FPS = 1080, 1920, 30
if os.environ.get("PREVIEW"):
    W, H = 540, 960
GAME = "curling"
FILE = "Marble_Curling"
WATERMARK = os.environ.get("WATERMARK", "Marble Pop")
WATERMARK_Y = 0.972
WORKERS = int(os.environ.get("WORKERS", "2"))
CRF = int(os.environ.get("CRF", "17"))
STATIC_SAMPLES = (25, 36)
if os.environ.get("PREVIEW"):
    STATIC_SAMPLES = (9, 16)

# ----------------------------------------------------------------------------------------------- marbles
R = 1.0
MARBLES = [("RED", (236, 65, 68)), ("BLUE", (61, 131, 247)), ("GREEN", (50, 198, 100)), ("YELLOW", (251, 201, 50)),
           ("PURPLE", (167, 91, 237)), ("ORANGE", (247, 139, 44)), ("PINK", (255, 105, 180)), ("CYAN", (40, 205, 220))]
CUE = None                    # pool: the white cue marble's (name, sRGB); it is marble 0 when set

# ----------------------------------------------------------------------------------------------- the table
FELT_Y = 1.2                  # felt top above the floor (the tracer's ground plane)
X0, X1 = -11.0, 11.0          # inside of the rails (where a marble's surface touches them)
Z0, Z1 = -17.0, 30.0          # back rail .. front edge (curling: open at the front, beyond the bottom of the frame)
OPEN_FRONT = True
RAIL_H = 1.5                  # rail height above the felt
RAIL_T = 1.8                  # rail thickness
FRAME_T = 0.0                 # extra wooden frame outside the rails (pool)
POCKETS = []                  # pool: (x, z) of each pocket centre
POCKET_R = 2.0                # a marble whose centre comes this close to a pocket centre drops in
POCKET_DRAW_R = 2.05          # the hole as drawn
POCKET_MAX_V = 1e9            # a marble faster than this skips over a pocket (golf)
BUMPERS = []                  # golf: wooden blocks on the course, (x0, z0, x1, z1)
NEAR_HOLE = 1.9               # golf: a pass this close to the hole that doesn't drop counts as SO CLOSE!
TEE = (0.0, 14.0)             # golf: where every putt starts (x spread by TEE_SPREAD)
TEE_SPREAD = 1.5
AIM_ERR_DEG = 2.0             # pool and golf: aiming error (degrees)
PUTT_SPARE = (1.5, 7.5)       # golf: how far past the hole a putt would roll if it missed
FLAG_SRGB = (230, 36, 44)
TARGET = (0.0, -4.0)          # curling: the centre of the house
RINGS = [(8.0, "blue"), (5.8, "white"), (3.6, "red"), (1.5, "button")]    # ring radii, outside in
MC_STEP = 0.1

# ----------------------------------------------------------------------------------------------- physics
SEED = int(os.environ.get("SEED", "0"))           # 0: use SHIPPED_SEED
SHIPPED_SEED = 142
SIM_T = 40.0
CRR = 14.0                   # rolling resistance on felt (radii per s^2)
GAM = 0.05                   # linear drag (1/s)
BALL_E = 0.92                # marble-marble restitution
RAIL_E = 0.6                 # restitution off the rails
V_STOP = 0.35                # below this speed everything counts as stopped
GAP_AFTER_STOP = 0.35        # sim seconds between everything stopping and the next shot
FIRST_SHOT = 0.8             # sim time of the first shot
# curling shots: each colour rolls in from the front edge, aimed at the button with some error
SHOT_ORDER = None            # None: the order of MARBLES
AIM_SIGMA = 1.5              # sideways spread of where a shot is aimed (radii, at the target)
DIST_SIGMA = 1.9             # spread of where it would stop along the lane if it hit nothing (radii)
ENTRY_X = 3.5                # entry points are spread over -ENTRY_X..ENTRY_X across the front edge
RACK_JITTER = 0.0            # pool: random offset of the racked marbles (radii)
BREAK_ERR_DEG = 1.2          # pool: aiming error of the break (degrees)
ENTRY_Z = 24.0               # where a shot starts (below the bottom of the frame, which is at z ~ 17)

# ----------------------------------------------------------------------------------------------- timing
FAST = 2.2                   # playback speed while everything rolls slowly / waits
SLOWMO = 0.6                 # playback speed for the last shot's impact
HOLD_S = 3.4                 # winner card at the end
INTRO_S = 1.2                # title and chips before the first shot

# ----------------------------------------------------------------------------------------------- colours (sRGB)
FELT_SRGB = (204, 218, 232)  # curling: pale ice-blue felt
RING_SRGB = {"blue": (40, 96, 200), "white": (240, 244, 248), "red": (214, 40, 48), "button": (240, 244, 248)}
RAIL_SRGB = (150, 98, 58)
FRAME_SRGB = (96, 60, 36)
POCKET_SRGB = (8, 7, 6)
FLOOR_SRGB = (214, 196, 168)
WALL_SRGB = (206, 208, 210)

# ----------------------------------------------------------------------------------------------- camera and light
CAM_TARGET = (0.0, 0.0, -2.6)
CAM_AZ = math.radians(0.0)
CAM_EL = math.radians(60.0)
CAM_DIST = 72.0
CAM_FOVY = math.radians(31.0)
CAM_SHIFT = (0.0, 0.0)
LIGHT_FROM = (-0.45, 1.0, 0.25)
LIGHT_ANG = math.radians(16.0)
LIGHT_COL = (2.05, 1.98, 1.86)
SKY_Z = (0.90, 0.93, 0.98)
SKY_H = (0.78, 0.80, 0.84)
EXPOSURE = 0.86
VIG = 0.12
FOG_START, FOG_DIST = 400.0, 200.0

# ----------------------------------------------------------------------------------------------- light-ups
BUTTON_GLOW = (0.5, 0.45)     # curling: the button glows in the leader's colour (strength, decay s per pulse)
GLOW_HOLD = 0.3               # how brightly it stays lit while that colour leads

# ----------------------------------------------------------------------------------------------- text
TITLE1, TITLE2 = "CLOSEST TO THE", "CENTER WINS"
TITLE_Y = 0.050
CHIPS_Y = 0.148
STATUS_Y = 0.80
TEXT_FILL = (255, 255, 255)
HIGHLIGHT = (255, 214, 80)

# ----------------------------------------------------------------------------------------------- sound
SOUND_SEED = 7
TAME_LIMIT = 0.70             # limiter level for a second mux when the AAC true peak comes out above -1 dBFS

EPISODE = os.environ.get("EPISODE", "")
if EPISODE:
    _ep = os.path.join(HERE, "episodes", EPISODE + ".py")
    with open(_ep, encoding="utf-8") as _f:
        exec(compile(_f.read(), _ep, "exec"))
