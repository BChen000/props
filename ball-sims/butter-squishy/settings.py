"""Settings for the butter squishy cracking Short.

A jumbo butter-stick squishy (soft creamy filling under a brittle wax coat) lies on a wooden board.
Fingers press, pinch and squish it; the coat cracks into shards that pop off and pile up on the board.
The same simulation renders twice: with procedural hands (HANDS=1) or handless (HANDS=0, invisible fingers).
Everything generated goes to build/ (gitignored).
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.environ.get('BUTTER_BUILD', os.path.join(HERE, 'build'))
SIM = os.path.join(BUILD, 'sim.npz')
GEOM = os.path.join(BUILD, 'geom.npz')
PLATES = os.path.join(BUILD, 'plates')
OUT = os.path.join(BUILD, 'out')

HANDS = int(os.environ.get('HANDS', '0'))
FRAMES_DIR = os.path.join(BUILD, 'frames_hands' if HANDS else 'frames_nohands')

FPS = 30
DURATION = 21.0
N_FRAMES = int(round(DURATION * FPS))
WIDTH, HEIGHT = (int(v) for v in os.environ.get('RES', '1080x1920').split('x'))

# butter stick (metres): x = length, y = depth (front face at -y faces the camera), z = up; board top at z = 0
BL, BW, BH = 0.160, 0.046, 0.044
CORNER_R = 0.007
NX, NY, NZ = 46, 13, 13

# material
RHO = 450.0
COAT_STIFF = 9.0
SOFT_COMP = 0.02
YIELD_IN = 0.06
YIELD_COAT = 0.16
DAMP = 6.0
RECOVER = 0.75
SIDE_TOUGH = 1.3
NEAR_D = 0.013
FAR_MULT = 2.6
FAR_MULT_LATE = 1.15
LATE_T = 15.2
SUBSTEPS = 16
GROUND_MU = 0.9
FINGER_MU = 0.6

# wax coat
COAT_T = 0.0016
N_SHARDS = 175
SHARD_MIN_D = 0.0098
CRACK_EPS = (0.022, 0.042)
RELEASE_EPS = 0.030
RELEASE_DELAY = (0.35, 2.4)
SEED = 7

# camera
CAM_TARGET = (0.0, 0.022, 0.012)
CAM_EL = 47.0
CAM_DIST = 0.47
CAM_LENS = 50.0

SPP = int(os.environ.get('SPP', '6'))
CATCHER_SPP = int(os.environ.get('SPP', '6'))
CATCHER_DIV = 6
MAIN_SCALE = 0.7
CHUNK = 40

THUMB_FRAME = 205
THUMB_ZOOM = 1.25
THUMB_CENTER = (540, 1050)
