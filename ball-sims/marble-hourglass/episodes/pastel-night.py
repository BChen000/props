"""The pastel hourglass (Marble Pop, Dec 8 2026): six pastel colours on a midnight-blue board with a walnut frame,
no words on screen: the last colour up top pops in as one big crowned marble.

    EPISODE=pastel-night python3 make_video.py      # -> build/Marble_Pastel_Hourglass.mp4
"""
import math

NO_WORDS = True
FILE = "Marble_Pastel_Hourglass"
SEED = int(os.environ.get("SEED", 13))
COLOURS = [("PEACH", (255, 160, 122)), ("MINT", (110, 228, 176)), ("LEMON", (255, 228, 92)),
           ("LILAC", (186, 140, 255)), ("SKY", (110, 190, 255)), ("ROSE", (255, 120, 180))]
BOARD_SRGB = (20, 30, 66)
RAIL_SRGB = (120, 78, 50)
BASE_SRGB = (60, 40, 30)
CAM_AZ = math.radians(6.0)
NOTES = {"PEACH": 72, "MINT": 74, "LEMON": 76, "LILAC": 79, "SKY": 81, "ROSE": 84}
