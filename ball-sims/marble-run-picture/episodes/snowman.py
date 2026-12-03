"""A snowman instead of the heart (Marble Pop, Dec 2 2026): the marbles build a round white face with coal eyes, a
carrot nose, a coal smile, rosy cheeks and a red hat with a white pompom. Run with EPISODE=snowman.

The face is a circle whose top touches the notch, so it grows as a scaled copy, and the pompom (the spots nearest the
notch) is made by the last marbles off the run. Colours are by region, as for the present and the tree. No words on
screen.
"""
NO_WORDS = True
FILE = "Marble_Run_Snowman"
SHAPE = "snowman"
N_MARBLES = int(os.environ.get("N_MARBLES", 121))
REGION_COLOURS = True
REGION_SRGB = {"face": (246, 246, 246), "pompom": (246, 246, 246), "hat": (226, 34, 44), "eye": (30, 30, 36),
               "mouth": (30, 30, 36), "nose": (247, 128, 30), "cheek": (250, 128, 168)}
SNOWMAN = dict(r=12.0, hat_y=-0.40, pompom_n=3,           # feature points in face units: x right, y down, -1..1
               eyes=((-0.34, -0.10), (0.34, -0.10)),
               nose=((0.0, 0.13), (0.19, 0.13)),
               mouth=((-0.44, 0.33), (-0.23, 0.46), (0.0, 0.51), (0.23, 0.46), (0.44, 0.33)),
               cheeks=((-0.66, 0.20), (0.66, 0.20)))
CUSP_Z = 2.6
THUMB_FRAME = None
CAM_TARGET = (-2.4, 7.0, 0.0)       # further back than the tree's camera: the round face reaches further toward
CAM_DIST = 134.0                    # the camera, and the smile has to stay clear of the bottom of the frame
