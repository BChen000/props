"""A butterfly instead of the heart (Marble Pop, Dec 17 2026): the marbles spread into blue-rimmed wings, pink inside,
yellow in the middle, with white spots and a dark body. Run with EPISODE=butterfly.

The head sits at the notch, so the wings open outward from it and the last marbles finish the body. Colours are by
region, as for the present, the tree and the snowman. No words on screen.
"""
NO_WORDS = True
FILE = "Marble_Run_Butterfly"
SHAPE = "butterfly"
N_MARBLES = int(os.environ.get("N_MARBLES", 157))
REGION_COLOURS = True
REGION_SRGB = {"rim": (38, 92, 240), "ring": (255, 82, 160), "wing": (255, 204, 44), "spot": (250, 250, 250),
               "body": (38, 34, 46)}
BUTTERFLY = dict(wings=((7.8, 4.0, 7.8, 6.2, -35.0), (5.0, 14.4, 5.4, 4.4, 60.0)), body=(1.1, 14.5),
                 spots=((10.8, 1.4), (11.6, 4.8), (5.4, 15.6)))
CUSP_Z = 5.2
RATE = 7.6
THUMB_FRAME = None
CAM_TARGET = (-2.4, 7.0, -0.5)
CAM_DIST = 131.0
