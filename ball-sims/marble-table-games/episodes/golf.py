"""Marble mini golf: one hole at the far end of a green felt course, a wooden wall across the middle with a gap in
it, and every colour putts once from the tee, in turn. Marbles that stop stay on the course, in the way of later
putts; a putt that is too fast skips over the hole. The first marble to drop in wins. Run with EPISODE=golf.
"""
GAME = "golf"
FILE = "Marble_Mini_Golf"
SHIPPED_SEED = 143
BUILD = os.environ.get("BUILD_DIR", os.path.join(HERE, "build_preview_golf" if os.environ.get("PREVIEW") else "build_golf"))

X0, X1 = -10.0, 10.0
Z0, Z1 = -18.0, 20.0
OPEN_FRONT = False
RAIL_H = 1.4
RAIL_T = 1.6
FRAME_T = 0.0
POCKETS = [(0.0, -10.0)]                       # the hole
POCKET_R = 1.05                                # a marble whose centre passes this close drops in ...
POCKET_MAX_V = 13.0                            # ... unless it is faster than this
POCKET_DRAW_R = 1.4
NEAR_HOLE = 1.9                                # a pass this close that doesn't drop is a SO CLOSE!
BUMPERS = [(-10.0, -0.9, -2.4, 0.9), (2.4, -0.9, 10.0, 0.9),   # the wall with its gap
           (3.2, -14.6, 5.6, -12.6)]                           # a block beside the hole
TEE = (0.0, 14.5)
TEE_SPREAD = 1.6
AIM_ERR_DEG = 2.4
PUTT_SPARE = (1.5, 7.5)                        # how far past the hole a putt would roll (radii)

CRR = 6.5
GAM = 0.08
RAIL_E = 0.62
BALL_E = 0.92
V_STOP = 0.35
GAP_AFTER_STOP = 0.35
FIRST_SHOT = 0.9
FAST = 2.2
INTRO_S = 1.2
HOLD_S = 3.4

FELT_SRGB = (44, 152, 72)
RAIL_SRGB = (150, 98, 58)
FRAME_SRGB = (92, 58, 34)
POCKET_SRGB = (8, 8, 8)
FLAG_SRGB = (230, 36, 44)

CAM_TARGET = (0.0, 0.0, -0.5)
CAM_EL = math.radians(60.0)
CAM_DIST = 92.0

TITLE1, TITLE2 = "FIRST MARBLE IN", "THE HOLE WINS"
STATUS_Y = 0.865
WATERMARK_Y = 0.975
