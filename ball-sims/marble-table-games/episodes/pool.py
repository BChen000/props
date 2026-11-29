"""Marble pool: a white cue marble breaks a rack of eight coloured marbles on a small felt table with six pockets,
then keeps going for the easiest pot until one coloured marble is left; that one wins. Run with EPISODE=pool.

The cue's shots are chosen by sim.choose_shot (ghost-ball aiming, clear paths, cut angles under MAX_CUT) with a
small aiming error, so it misses sometimes, and real physics decides what drops. A scratch puts the cue back on the
head spot.
"""
GAME = "pool"
FILE = "Marble_Pool"
CUE = ("WHITE", (246, 246, 246))
SHIPPED_SEED = 139

X0, X1 = -8.5, 8.5
Z0, Z1 = -16.0, 16.0
OPEN_FRONT = False
RAIL_H = 1.3
RAIL_T = 1.6
FRAME_T = 1.4
_PI = 1.45                                     # pocket centres sit this far inside the rails' corner / side
POCKETS = [(X0 + _PI, Z0 + _PI), (X1 - _PI, Z0 + _PI), (X0 + _PI * 0.75, 0.0), (X1 - _PI * 0.75, 0.0),
           (X0 + _PI, Z1 - _PI), (X1 - _PI, Z1 - _PI)]
POCKET_AIM = POCKETS
POCKET_R = 1.8                                # a marble whose centre comes this close to a pocket centre drops in
POCKET_DRAW_R = 1.8
FOOT_SPOT = (0.0, -7.0)                        # the rack's front marble
HEAD_SPOT = (0.0, 9.0)                        # where the cue starts (and comes back after a scratch)
RACK_ROWS = (1, 2, 3, 2)
RACK_JITTER = 0.04                             # radii
BREAK_ERR_DEG = 2.5

CRR = 6.5                                      # rolling resistance (radii per s^2): marbles roll longer than in curling
GAM = 0.08
RAIL_E = 0.72
BALL_E = 0.92
V_STOP = 0.4
GAP_AFTER_STOP = 0.35
FIRST_SHOT = 0.9
BREAK_V = 56.0
MAX_CUT = 62.0                                 # degrees
AIM_ERR_DEG = 2.3
POT_SPARE = 5.0                                # the object marble should reach the pocket with this much distance spare
V_MAX = 52.0
MAX_SHOTS = 14
FAST = 2.4
INTRO_S = 1.3
HOLD_S = 3.2

FELT_SRGB = (28, 128, 74)
RAIL_SRGB = (124, 78, 44)
FRAME_SRGB = (74, 46, 28)
POCKET_SRGB = (6, 6, 6)

CAM_TARGET = (0.0, 0.0, 0.6)
CAM_EL = math.radians(66.0)
CAM_DIST = 88.0

TAME_LIMIT = 0.80                              # the delivered file's second mux (+0.5 dBFS true peak before it)
TITLE1, TITLE2 = "LAST MARBLE ON", "THE TABLE WINS"
STATUS_Y = 0.865
WATERMARK_Y = 0.975
BUILD = os.environ.get("BUILD_DIR", os.path.join(HERE, "build_preview_pool" if os.environ.get("PREVIEW") else "build_pool"))
