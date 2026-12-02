"""Every knob of the face marble race, with the shipped values. Each one can be overridden from the environment,
e.g.  PLANET=Saturn SEED=7 RES=540x960 python3 make_video.py
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def env(name, default, cast=None):
    v = os.environ.get(name)
    if v is None:
        return default
    cast = cast or type(default)
    return cast(v)


# --- video ---------------------------------------------------------------------------------------------------------
W, H = (int(x) for x in env("RES", "1080x1920").split("x"))
S = W / 1080.0                       # every pixel size below is written for 1080x1920 and scaled by S
FPS = env("FPS", 30)
BUILD = env("BUILD", os.path.join(HERE, "build"))
FONTS = os.path.join(HERE, "fonts")

# --- story ---------------------------------------------------------------------------------------------------------
PLANET = env("PLANET", "Jupiter")    # title: "Which face wins the <PLANET> marble race?"
TITLE = env("TITLE", f"Which face wins the\n{PLANET} marble race?")
WIN_LINE = env("WIN_LINE", "{name} takes the Grand Prix")
BOOST_LINE = env("BOOST_LINE", "{name} catches the jet stream")
FACES_DIR = env("FACES_DIR", os.path.join(HERE, "faces"))   # your own images; empty -> built-in cartoon faces
N_RACERS = env("N_RACERS", 5)        # used only with the built-in cartoon faces
MID_TEXT = env("MID_TEXT", 0)        # 1: 3-2-1, GO! and "Photo finish..." mid-screen, as in the reference (off: channel rule)

# --- timeline (seconds) --------------------------------------------------------------------------------------------
INTRO_S = env("INTRO_S", 2.8)        # "Which face wins..." card
COUNT_S = env("COUNT_S", 1.5)        # 3-2-1 on the grid, clock at 0.00
AFTER_S = env("AFTER_S", 2.4)        # finish-line camera after the winner crosses ("Photo finish...")
PODIUM_S = env("PODIUM_S", 8.0)      # podium card
FADE_S = 0.35

# --- race ----------------------------------------------------------------------------------------------------------
SEED = env("SEED", 35)               # race seed (sim.py --search lists good ones)
TRACK_SEED = env("TRACK_SEED", 3)    # shape of the ribbon
TRACK_LEN = env("TRACK_LEN", 1500.0) # finish line, in track units (marble radius = 1)
ROAD_W = 14.0                        # road width; the cream wall rises on the left edge
WALL_R = 2.2                         # radius of the curved cream wall
R = 1.0                              # marble radius
GRAV = 60.0                          # pull down the slope
DRAG = 0.0052                        # air drag, sets a top speed of ~30 units/s on the average slope
DRAFT = 0.12                         # drag saved tucked in 1.5-9 units behind another marble
BANK = 4.0                           # sideways pull toward the wall (the road leans left)
PASS = 16.0                          # sideways push of a marble pulling out to pass
FORM = 2.0                           # strength of each marble's random form (units/s^2)
JET_RATE = 1 / 11.0                  # jet streams per marble per second
JET_LEN = 2.6                        # seconds
JET_PUSH = 5.0                       # units/s^2 while in the jet stream

# --- look ----------------------------------------------------------------------------------------------------------
FOV = env("FOV", 62.0)               # vertical field of view, degrees
SKY = (6, 5, 10)
ROAD = (46, 38, 60)                  # dark violet road
ROAD_BAND = 0.86                     # every other 12-unit band is this much darker
DASH = (226, 72, 40)                 # orange-red centre dashes
WALL = (214, 198, 172)               # cream wall
WALL_EDGE = (246, 240, 228)          # bright line where road meets wall
ARCH = (252, 220, 186)               # finish arch
CREAM = (246, 232, 214)              # text
ACCENT = (232, 84, 52)               # progress bar end
ACCENT2 = (244, 186, 146)            # progress bar start
PANEL = (18, 16, 22)
