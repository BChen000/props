"""Settings for the wax keyboard squishy Short.

A keyboard-shaped squishy: mint and dark-chocolate keycaps, each a soft glossy goo under a brittle wax shell,
on a tan waffle-textured case on a white desk. Invisible pads press the keys one by one; each key dents,
its shell cracks into plates that tilt apart, and goo bulges up through the cracks.
Everything generated goes to build/ (gitignored).
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.environ.get('KB_BUILD', os.path.join(HERE, 'build'))
CROPS = os.path.join(BUILD, 'crops')
FRAMES = os.path.join(BUILD, 'frames')
OUT = os.path.join(BUILD, 'out')

FPS = 30
DURATION = float(os.environ.get('DURATION', '22.0'))
N_FRAMES = int(round(DURATION * FPS))
WIDTH, HEIGHT = (int(v) for v in os.environ.get('RES', '1080x1920').split('x'))
SPP = int(os.environ.get('SPP', '16'))

# keyboard (metres): rows from the back (row 0) to the front (row 4); (width in units, kind) with kind M=mint, D=dark
U = 0.019
GAP = 0.0019
KEY_H = 0.0125
TAPER = 0.0016
KEY_R = 0.0024
CELL = 0.001
ROWS = [
    [(1, 'D')] + [(1, 'M')] * 10 + [(2, 'D')],
    [(1.5, 'D')] + [(1, 'M')] * 9 + [(2.5, 'D')],
    [(1.75, 'D')] + [(1, 'M')] * 8 + [(3.25, 'D')],
    [(2.25, 'D')] + [(1, 'M')] * 8 + [(2.75, 'D')],
    [(1.5, 'D'), (1.5, 'D'), (7, 'M'), (1.5, 'D'), (1.5, 'D')],
]
CASE_PAD = 0.009
CASE_H = 0.016
PLATE_Z = 0.012          # top of the key well; keys stand on it
KB_ROT = 66.0            # keyboard yaw in the world, degrees

# wax shell
SHELL_T = 0.0010
PLATES_M = 6             # plates on a 1u mint key (more on wider keys)
PLATES_D = 11            # dark keys crack finer, like the reference
CRACK_GAP = 0.0008
TILT_DEG = (2.5, 8.0)
LIFT = 0.00025
OOZE = 0.0011
SMOOTH_ITERS = 8
SEED = 11

# press
PAD_SIGMA = 0.0050
DEPTH_M = 0.62           # dent depth as a fraction of key height
DEPTH_D = 0.50
BULGE = 0.22
T_IN, T_HOLD, T_OUT, RECOVER = 0.30, 0.30, 0.40, 0.15
T_ACTIVE = T_IN + T_HOLD + T_OUT + 0.05
CRACK_THR = (0.10, 0.30)
CRACK_RAMP = 0.07

# camera
CAM_TARGET = (0.002, 0.006, 0.010)
CAM_EL = 52.0
CAM_AZ = 0.0
CAM_DIST = 0.45
CAM_LENS = 50.0
FSTOP = 8.0

THUMB_FRAME = int(os.environ.get('THUMB_FRAME', '560'))
AUDIO_LUFS = -27.0
AUDIO_PEAK = 0.40
