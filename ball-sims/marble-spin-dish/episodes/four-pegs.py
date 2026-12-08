"""Four-Peg Spin (Marble Pop, Dec 8 2026): four walnut pegs in a diamond, no words on screen.

    EPISODE=four-pegs python3 make_video.py      # -> build/Marble_Four_Peg_Spin.mp4
"""
import math

NO_WORDS = True
PEGS = [(9.6 * math.cos(math.radians(45 + 90 * k)), 9.6 * math.sin(math.radians(45 + 90 * k))) for k in range(4)]
FILE = "Marble_Four_Peg_Spin"
SHIPPED_SEED = 129
