"""Every setting of the Galton board explainer Short (how the bell curve appears from coin-flip bounces), in one place.

A navy board stands upright with a triangle of silver pegs (8 rows) over 9 bins. Marbles drop one by one from a
hopper at the top centre; at every row a fair coin sends each one half a bin left or right (every peg hit flashes
the peg and rings a note), and they pile up in the bins into a binomial bell, which a gold curve traces at the end.
No words on screen.

Units: the marble radius is 1. x right, y up, z toward the camera; the board's front face is z = 0 and marble centres
roll down at z = Z_MARBLE. Override values per episode with EPISODE=<name> (episodes/<name>.py runs at the end).
"""
import math
import os
import runpy

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.environ.get("BUILD_DIR", os.path.join(HERE, "build_preview" if os.environ.get("PREVIEW") else "build"))

# ----------------------------------------------------------------------------------------------- video
W, H, FPS = 1080, 1920, 30
if os.environ.get("PREVIEW"):
    W, H = 540, 960
FILE = "Marble_Galton_Board_Bell_Curve"
WORKERS = int(os.environ.get("WORKERS", "2"))
CRF = int(os.environ.get("CRF", "17"))
STATIC_SAMPLES = (36, 49) if not os.environ.get("PREVIEW") else (9, 16)
HOLD_S = 4.2                     # after the last marble lands: the curve sweeps in and glows

# ----------------------------------------------------------------------------------------------- board
BINS = 9
DX = 5.0                         # peg spacing in a row = bin width
DY = 4.33                        # row spacing
ROWS = 8                         # rows alternate 7 pegs (one at x = 0) and 6 pegs (in line with the bin walls)
PEG_HALF = 0.62                  # pegs are square posts turned 45 degrees (diamonds), half the side
PEG_DEPTH = 2.6                  # how far the pegs and walls stand out of the board
Z_MARBLE = 1.05                  # marble centres (just in front of the board)
BIN_FLOOR_Y = 3.0
BIN_H = 33.0                     # bin walls
WALL_T = 0.5                     # bin walls and the side rails
GAP_PEGS_BINS = 3.2              # from the bin tops to the lowest peg row
HOPPER_GAP = 5.2                 # from the top peg row up to the hopper mouth
HOPPER_W = 7.0                   # hopper box, outside width and height
HOPPER_H = 6.0
BOARD_MARGIN = 2.2               # board edge beyond the side rails
BOARD_T = 1.0

# ----------------------------------------------------------------------------------------------- colours (sRGB)
BOARD_SRGB = (34, 46, 92)        # deep navy board
RAIL_SRGB = (226, 230, 240)      # white rails, bin walls, hopper
PEG_SRGB = (205, 212, 225)       # silver pegs
PEG_GLOW_SRGB = (140, 225, 255)  # a peg's flash when a marble hits it
BASE_SRGB = (190, 196, 210)
MARBLE_SRGB = [(236, 52, 52), (250, 138, 28), (250, 206, 38), (60, 200, 90), (40, 170, 235), (70, 100, 240),
               (160, 90, 230), (245, 90, 170)]

# ----------------------------------------------------------------------------------------------- marbles and motion
N = 110
RATE = 5.0                       # marbles per second out of the hopper once the pour is up to speed
T_FIRST = 0.45                   # the first marble, alone (s)
T_FLOOD = 5.4                    # the rest start pouring (s)
RAMP_S = 3.0                     # the pour speeds up from 2 per second to RATE over this long
SEED = int(os.environ.get("SEED", 275))   # `sim.py --search 1-300`: piles 1 4 14 23 30 22 12 3 1
HOP_T = 0.30                     # s from one peg to the next
HOP_T_FIRST = 0.46               # the first marble hops slower, so its path is easy to follow
HOP_APEX = 0.55                  # how high a marble bounces up off a peg
TOUCH_X = 0.42                   # a marble touches a peg this far off its top corner, on the side it will go
DROP_G = 160.0                   # gravity for the drop out of the hopper and the settling bounces
SLOT_DX = 1.12                   # two marbles to a layer in a bin
LAYER_DY = 1.92
SETTLE_BOUNCES = (0.35, 0.10)    # little bounces after landing on the pile
REC_HZ = 120
# ----------------------------------------------------------------------------------------------- camera and light
CAM_AZ = math.radians(10.0)      # a little from the right, so the pegs show their depth
CAM_EL = math.radians(4.0)
CAM_FOVY = math.radians(30.0)
CAM_SHIFT = (0.0, 0.0)
FRAME_PAD = 1.04                 # framing: board height times this fills the frame height (room for the watermark)
FOG_START, FOG_DIST = 400.0, 200.0

# ----------------------------------------------------------------------------------------------- explainer overlay (no words)
TRAIL_SRGB = (255, 236, 150)     # the first marble's path, drawn as it falls
HEAT_SRGB = (120, 220, 255)      # pegs glow by how many marbles have hit them
HEAT_MAX = 0.85
CURVE_SRGB = (255, 214, 90)      # the bell curve fitted to the piles
CURVE_DELAY = 0.45               # s after the last landing
CURVE_SWEEP = 1.4                # s to draw it left to right
BIN_COLORS = [(235, 60, 70), (250, 130, 40), (250, 200, 40), (120, 210, 70), (40, 200, 150), (40, 170, 235),
              (70, 110, 240), (150, 90, 230), (235, 90, 190)]

# ----------------------------------------------------------------------------------------------- sound
SOUND_SEED = 5
SCALE = [69, 72, 74, 76, 79, 81, 84, 86, 88, 91, 93]   # pentatonic, low row to high row
PEG_GAIN = 0.15
LAND_GAIN = 0.55

EPISODE = os.environ.get("EPISODE", "")
if EPISODE:
    _ep = os.path.join(HERE, "episodes", EPISODE + ".py")
    for _k, _v in runpy.run_path(_ep, init_globals=dict(globals())).items():
        if not _k.startswith("_") and _k.isupper():
            globals()[_k] = _v
