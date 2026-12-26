"""Every setting of the 3D marble hide-and-seek Short, in one place (shipped values).

Units: the marble radius is 1. y is up, x to the right, z toward the camera; the floor is y = 0 and the felt mat
covers the play area. Override any value per episode with EPISODE=<name> (episodes/<name>.py runs at the end of this
file and only reassigns what differs).
"""
import math
import os
import runpy

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.environ.get("BUILD_DIR", os.path.join(HERE, "build_preview" if os.environ.get("PREVIEW") else "build"))

# ----------------------------------------------------------------------------------------------- video
W, H, FPS = 1080, 1920, 30
if os.environ.get("PREVIEW"):            # quarter-size set and frames for quick checks
    W, H = 540, 960
R = 1.55                         # bigger than the kit's usual 1.0, so the seeker's eyes read on a phone
FILE = "Marble_Hide_and_Seek"
WATERMARK = os.environ.get("WATERMARK", "Marble Pop")
WATERMARK_Y = 0.968
WORKERS = int(os.environ.get("WORKERS", "2"))
CRF = int(os.environ.get("CRF", "17"))
STATIC_SAMPLES = (25, 36)        # key-light / ambient samples per pixel of the static path trace (2x size)
if os.environ.get("PREVIEW"):
    STATIC_SAMPLES = (9, 16)

# ----------------------------------------------------------------------------------------------- the cast
# (name, sRGB) of the six hiders, in chip order (the channel's ball colours, ../style-kit)
HIDERS = [("RED", (236, 65, 68)), ("BLUE", (61, 131, 247)), ("GREEN", (50, 198, 100)),
          ("YELLOW", (251, 201, 50)), ("PURPLE", (167, 91, 237)), ("ORANGE", (247, 139, 44))]
SEEKER_SRGB = (246, 246, 244)    # the seeker: a white marble with big googly eyes
EYE = dict(apart=0.42, up=0.70, size=0.43, pupil=0.21, ring=0.07, gaze=0.55)   # angles in radians on the sphere

# who hides where (spot names from layout.SPOTS). The seeker checks the spots in a fixed order: bridge, pen, the empty
# arch, corner, stack, tunnel; the hider at "base" (right behind the tower it counts against) is never found and wins.
HIDE_AT = {"GREEN": "bridge", "RED": "pen", "YELLOW": "corner", "ORANGE": "stack", "BLUE": "tunnel",
           "PURPLE": "base"}

# "right behind you" (episodes/behind.py): the winner never hides. It creeps up behind the counting seeker, stays at
# its back the whole search, sliding round whenever the seeker turns, and hops out over its shoulder at TIME'S UP.
BEHIND = False
SEEKER_FORWARD = 0.0             # moves the seeker's counting spot toward the camera, leaving room behind it
BEHIND_GAP = 0.45                # gap between the winner and the seeker's back
BEHIND_LAG_S = 0.07              # how far the winner's slide-round lags the seeker's turn
BEHIND_TURN_S = 1.3              # READY OR NOT! becomes a slow turn, and the winner creeps round with it
BEHIND_SNEAK = (1.0, 1.0)        # starts creeping this long after GO, for this long
BEHIND_LAND = (3.9, 3.6)         # where it lands after hopping out, relative to the seeker
BEHIND_HOP_H = 4.6

# "in plain sight" (episodes/plain-sight.py): the winner doesn't hide at all. It rolls a few lengths into the open
# field and sits still, coloured like the felt, while the seeker searches everywhere else (and looks right past it).
# At TIME'S UP its colour comes back and it hops.
CAMO = False
CAMO_AT = (2.2, 6.8)             # where it sits (x, z), in the open in front of the seeker's counting spot
CAMO_SRGB = None                 # its colour while it's hiding; None = the felt's colour (MAT_SRGB)
CAMO_REVEAL_S = 0.5              # its colour comes back over this long at TIME'S UP

# "lights out" (episodes/flashlight.py): after READY OR NOT! the lamps go out and the seeker searches with a flashlight
# (flashlight.py); at TIME'S UP they come back on
FLASHLIGHT = False
LIGHTS_OFF_AFTER, LIGHTS_ON_AFTER = 0.45, 0.15    # s after READY / TIME'S UP
FLASH = dict(inner=21.0, outer=30.0,              # the cone's bright and dark edge, degrees from the middle
             reach=17.0, beam=2.9, lift=3.2,      # half-brightness distance, strength, the lamp's height above the seeker's centre
             look=0.42,                           # how far the beam follows the eyes, radians
             night=(0.030, 0.040, 0.085), warm=(1.0, 0.93, 0.76), samples=5,
             found=0.28)                          # how brightly a found marble keeps shining
THUMB_EVENT = None               # thumbnail at this story event (+ THUMB_AFTER s) instead of just after READY
THUMB_AFTER = 0.0

# ----------------------------------------------------------------------------------------------- blocks and room
B = 6.4                          # cube size
ROUND = 0.16                     # rounded block edges
MC_STEP = 0.1                    # marching-cubes grid for carved pieces
RT = 2.15                        # tunnel radius
WALL_H = 2.6                     # low walls of the pen and the corner
WALL_T = 1.2
ROOM_WALL_Z = -46.0
ROOM_WALL_H = 120.0
BASEBOARD_H, BASEBOARD_D = 2.6, 0.45
MAT = (-21.0, 21.0, -34.0, 24.0)  # felt mat x0, x1, z0, z1
MAT_T = 0.22

# ----------------------------------------------------------------------------------------------- colours (sRGB)
WOOD_SRGB = (224, 200, 166)
FLOOR_SRGB = (214, 208, 200)
WALL_SRGB = (206, 208, 210)
BASEBOARD_SRGB = (238, 238, 236)
MAT_SRGB = (90, 148, 74)

# ----------------------------------------------------------------------------------------------- story timing (s)
COUNT_FROM = 5                   # the seeker counts 5..1 with its eyes shut
T_COUNT = 0.6                    # "5" appears
T_READY = T_COUNT + COUNT_FROM   # "READY OR NOT!"
SEEK_SPEED = 13.0                # seeker rolling speed (radii per second)
HIDE_SPEED = 13.5
LOOK_S = 0.9                     # the seeker pauses this long at a spot it checks
HOLD_S = 3.2                     # winner card held at the end

# ----------------------------------------------------------------------------------------------- camera and light
CAM_TARGET = (0.0, 0.0, -10.5)
CAM_AZ = math.radians(0.0)
CAM_EL = math.radians(58.0)
CAM_DIST = 120.0
CAM_FOVY = math.radians(31.0)
CAM_SHIFT = (0.0, 0.0)
LIGHT_FROM = (-0.45, 1.0, 0.18)
LIGHT_ANG = math.radians(16.0)
LIGHT_COL = (2.05, 1.98, 1.86)
SKY_Z = (0.90, 0.93, 0.98)
SKY_H = (0.78, 0.80, 0.84)
EXPOSURE = 0.92
VIG = 0.10
FOG_START, FOG_DIST = 400.0, 200.0

# ----------------------------------------------------------------------------------------------- text
# NO_WORDS=1 (or NO_WORDS = True in an episode): no title, status line, chips, pop-up words or watermark. A white ring
# bursts round each marble as it's found, and the winner gets the crown and confetti (Marble Pop's rule since Dec 2026).
NO_WORDS = os.environ.get("NO_WORDS", "") not in ("", "0")
TITLE = "HIDE AND SEEK"
TITLE_Y = 0.055
STATUS_Y = 0.128
CHIPS_Y = 0.200
TEXT_FILL = (255, 255, 255)
HIGHLIGHT = (255, 214, 80)       # ../style-kit HIGHLIGHT

# ----------------------------------------------------------------------------------------------- sound
SOUND_SEED = 7
MUSIC_GAIN = 0.55
MUSIC_BPM = (104, 132, 160)      # Hall of the Mountain King: sneaking, then faster as hiders are found
MUSIC_SONG = None                # another tune as [(midi, eighth notes)]; None = the Mountain King

EPISODE = os.environ.get("EPISODE", "")
if EPISODE:
    _ep = os.path.join(HERE, "episodes", EPISODE + ".py")
    for _k, _v in runpy.run_path(_ep, init_globals=dict(globals())).items():
        if not _k.startswith("_") and _k.isupper():
            globals()[_k] = _v
if NO_WORDS:
    WATERMARK = ""
WINNER = next(nm for nm, spot in HIDE_AT.items() if spot == "base")
