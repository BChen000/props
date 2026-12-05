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
DURATION = 22.0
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
RECOVER = 0.35
SIDE_TOUGH = 1.3
NEAR_D = 0.022
FAR_MULT = 6.0
FAR_MULT_LATE = 1.3
LATE_T = 16.6
PEEL_EPS = 0.075
PACE_T0 = 1.0
PACE_T1 = 18.8
PACE_SLACK = 4
CRACK_GAP = 0.18
SUBSTEPS = 16
GROUND_MU = 0.9
FINGER_MU = 0.6

# wax coat
COAT_T = 0.0011
N_SHARDS = 52
SHARD_MIN_D = 0.022
CRACK_EPS = (0.020, 0.040)
RELEASE_EPS = 0.055
RELEASE_DELAY = (0.6, 2.5)
RELEASE_VMAX = 0.05
RELEASE_POP = 0.006
RELEASE_SPIN = 0.4
KICK_SCALE = 0.0
SHIFT_RELEASE = 0.004
MAX_CRACKS_PER_FRAME = 1
CHOREO = os.environ.get('CHOREO', 'squeeze')
SEED = 7

# camera
CAM_TARGET = (0.0, 0.022, 0.012)
CAM_EL = 47.0
CAM_DIST = 0.55
CAM_LENS = 50.0

SPP = int(os.environ.get('SPP', '8'))
GLUE_LIFT = 0.00025
CRACK_GAP_M = 0.0009
CATCHER_SPP = int(os.environ.get('SPP', '8'))
GLUE_LIFT = 0.00025
CRACK_GAP_M = 0.0009
CATCHER_DIV = 6
MAIN_SCALE = 0.7
CHUNK = 40

THUMB_FRAME = 205
THUMB_ZOOM = 1.25
THUMB_CENTER = (540, 1050)

CRACK_RIGID = 1
TILT_DEG = (3.0, 7.5)
AUDIO_LUFS = float(os.environ.get('AUDIO_LUFS', '-27'))
AUDIO_PEAK = 0.40
CLIP_GAIN = 4.0
