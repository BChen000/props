"""Every setting of the Jupiter marble race. Env overrides: RES, SEED, LAPS, FACES_DIR, EPISODE.

EPISODE=<name> runs episodes/<name>.py after this file, so an episode only lists what it changes.
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))

# --- output -------------------------------------------------------------------------------------------------------
W, H = (int(v) for v in os.environ.get("RES", "1080x1920").split("x"))
FPS = 30
BUILD = os.environ.get("BUILD", os.path.join(HERE, "build"))
OUT_NAME = "Jupiter_Marble_Race.mp4"

# --- racers -------------------------------------------------------------------------------------------------------
# Each racer is a name and a face. Put images in FACES_DIR (faces/<anything>.jpg|png, the file name becomes the
# name, "_" -> " "); with no images there, the built-in cartoon faces below are used (original drawings, no real
# people). The repo never stores face photos: faces/ is gitignored.
FACES_DIR = os.environ.get("FACES_DIR", os.path.join(HERE, "faces"))
CARTOON_RACERS = [            # name, skin, hair, hair style, expression (see faces.py)
    ("Big Tomato", "#E9A27C", "#C8551E", "curly", "grin"),
    ("Captain Bean", "#8D5A3B", "#1E1410", "flat", "shout"),
    ("Professor Pip", "#F1C9A5", "#E8D9B0", "bald", "smirk"),
    ("Nacho Nate", "#C68A5E", "#3A2416", "spiky", "wow"),
    ("Lady Luna", "#F5D2B8", "#7A3E8E", "long", "smile"),
]
MAX_RACERS = 8

# --- the race -----------------------------------------------------------------------------------------------------
SEED = int(os.environ.get("SEED", "7"))
LAPS = int(os.environ.get("LAPS", "3"))
PLANET_NAME = "Jupiter"
BASE_SPEED = 4.2              # units/s along the track (track is about 62 units a lap -> ~15 s a lap)
SPEED_JITTER = 0.10           # slow wander of each marble's speed, fraction of BASE_SPEED
JET_BOOST = 0.32              # a jet stream adds this fraction of speed ...
JET_TIME = 2.2                # ... for this long (s), ramped in and out
JETS_PER_LAP = 2              # jet-stream zones per lap; a marble that rolls through one may catch it
JET_CHANCE = 0.45             # chance that a marble catches a jet stream as it passes a zone
DRAFT = 0.05                  # slipstream: a marble close behind another goes this much faster
PHOTO_FINISH_MAX = 0.35       # SEED search wants the top two within this many seconds (sim.py --search)

# --- set ----------------------------------------------------------------------------------------------------------
PLANET_R = 6.0
TRACK_R = 9.8                 # mean radius of the orbit track around the planet's centre
TRACK_W = 1.25                # road width
MARBLE_R = 0.13
WALL_H = 0.16                 # the beige side ribbons
DASH_EVERY, DASH_LEN, DASH_W = 1.3, 0.42, 0.07
COL_ROAD = "#17101A"
COL_WALL = "#CDB89A"
COL_DASH = "#E0451F"
COL_ARCH = "#F2C9A0"
MOONS = [(-26, 22, 9, 0.55, "#E8E2CC"), (30, 34, -6, 0.42, "#BFC3C9"), (18, -40, 14, 0.35, "#D8C8A8")]  # x, y, z, r, colour
STARS = 9000

# --- timeline (seconds) -------------------------------------------------------------------------------------------
T_PICK = 1.6                  # the "Which face wins?" picker card
T_COUNT = 2.4                 # 3, 2, 1, GO! on the starting grid
WIDE_AT, WIDE_LEN = 11.0, 2.6 # race time of the wide "3 laps around Jupiter" shot
FRONT_AT, FRONT_LEN = 27.0, 2.0       # race time of the head-on shot of the pack
T_RESULTS = 3.5               # the podium card after the finish
FINISH_SLOWMO = 0.45          # the last 1.2 s before the winner's finish play at this speed

# --- text ---------------------------------------------------------------------------------------------------------
CAPTIONS = True               # jet-stream captions and shot titles (Marble Pop's own rules say no captions: EPISODE=marble-pop)
BIG_Y = 330                   # baseline of the countdown numbers (top third, not the middle of the screen)
THUMB_AT = 8.5                # race time of the thumbnail frame (saved without text)
FONT = os.environ.get("FONT", "Poppins")
TITLE = f"Which face wins the\n{PLANET_NAME} marble race?"
WIDE_TEXT = f"{LAPS} laps around {PLANET_NAME}"
JET_TEXT = "{name} catches the jet stream"
WIN_TEXT = "{name} takes the Grand Prix"

EPISODE = os.environ.get("EPISODE")
if EPISODE:
    exec(open(os.path.join(HERE, "episodes", EPISODE + ".py")).read())
