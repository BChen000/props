"""The Christmas hourglass (Marble Pop, Dec 2 2026): red, green, gold, white, ice and pink marbles on a dark green
board with a cream frame and a burgundy base, seen from the other side (11 degrees), the same six notes, and no words
on screen: the last colour up top pops in as one big crowned marble.

    EPISODE=xmas python3 make_video.py      # -> build/Marble_Christmas_Hourglass.mp4
"""
import math

NO_WORDS = True
FILE = "Marble_Christmas_Hourglass"
SEED = int(os.environ.get("SEED", 30))     # the posted race
COLOURS = [("RED", (232, 44, 52)), ("GREEN", (36, 168, 84)), ("GOLD", (246, 190, 40)), ("WHITE", (238, 240, 244)),
           ("ICE", (120, 200, 250)), ("PINK", (249, 89, 170))]
BOARD_SRGB = (22, 64, 48)
RAIL_SRGB = (236, 224, 200)
BASE_SRGB = (120, 32, 40)
CAM_AZ = math.radians(11.0)
NOTES = {"RED": 72, "GREEN": 74, "GOLD": 76, "WHITE": 79, "ICE": 81, "PINK": 84}
