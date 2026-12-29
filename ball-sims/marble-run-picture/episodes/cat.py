"""A cat's face instead of the heart (Marble Pop, Dec 25 2026): ginger fur with a few stripes, huge round eyes with white glints, a small pink
nose, a smile like a w, pink cheeks and ears, on lavender felt with walnut blocks. The marbles come out between the ears. Run with EPISODE=cat.
No words on screen.
"""
NO_WORDS = True
FILE = "Marble_Run_Cat"
SHAPE = "cat"
N_MARBLES = int(os.environ.get("N_MARBLES", 207))
REGION_COLOURS = True
REGION_SRGB = {"fur": (255, 126, 18), "stripe": (196, 78, 14), "eye": (30, 26, 36), "glint": (255, 255, 255), "mouth": (70, 26, 24), "cheek": (255, 120, 140), "nose": (255, 96, 150),
               "muzzle": (250, 248, 242), "ear": (255, 150, 178)}
CAT = dict(head=(11.6, 14.0, 12.0), ear=((13.6, 9.0), (11.6, -5.2), (2.4, 0.6)),
           # the finished picture row by row, from the ears down (the rows N_MARBLES gives: `python3 pile.py` lists them)
           rows=("FF", "FFFFFFFF", "FPFFFFFFFFPF", "FPPFSFSFSFPPF", "FFFFFFFFFFFFFF", "FFFFFFSFFFFFF", "FFEEEFFFFEEEFF",
                 "FFGGEEFFFGGEEFF", "FEGEEEFFEGEEEF", "FFEEGEFFFEEGEFF", "FFEEEFFFFEEEFF", "FCCFFFFNFFFFCCF",
                 "FCFFMFMMFMFFCF", "FFFFMMFMMFFFF", "FFFFFFFFFFFF", "FFFFFFFFFFF", "FFFFFFFF"),
           names=dict(F="fur", S="stripe", P="ear", E="eye", G="glint", C="cheek", W="muzzle", N="nose", M="mouth"))
CUSP_Z = 6.4
RATE = 8.6
THUMB_FRAME = None
CAM_TARGET = (-2.4, 7.0, 0.5)
CAM_DIST = 133.0
WOOD_SRGB = (168, 116, 78)
MAT_SRGB = (150, 128, 206)
WALL_SRGB = (232, 214, 220)
FLOOR_SRGB = (206, 186, 176)
