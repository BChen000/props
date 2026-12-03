"""Five-Peg Spin (Marble Pop, Dec 2 2026): five walnut pegs in a ring instead of three, more bounces, no words on screen.

    EPISODE=five-pegs python3 make_video.py      # -> build/Marble_Five_Peg_Spin.mp4
SHIPPED_SEED is the race in the posted Short. `EPISODE=five-pegs python3 sim.py --search 1-400` ranks others (14 s), then
SEED=<n>.
"""
import math

NO_WORDS = True
PEGS = [(9.6 * math.cos(math.radians(90 + 72 * k)), 9.6 * math.sin(math.radians(90 + 72 * k))) for k in range(5)]
SHIPPED_SEED = 126
FILE = "Marble_Five_Peg_Spin"
