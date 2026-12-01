"""A Christmas tree instead of the heart: the marbles build a green tree with ornaments, a brown trunk and a gold
star on red felt. Run with EPISODE=tree.

The tree's tip sits at the notch, so the spots nearest it are the last ones filled: the gold star is made by the
last marbles off the run, and it's the final thing to drop into place. Colours are by region, as for the present,
so every marble wears the colour of the spot it settles on (one matching group, so nothing jams).
"""
FILE = "Marble_Run_Christmas_Tree"
SHAPE = "tree"
N_MARBLES = int(os.environ.get("N_MARBLES", 96))
REGION_COLOURS = True
REGION_SRGB = {"tree": (34, 150, 62), "trunk": (124, 74, 38), "star": (252, 200, 40), "red": (230, 34, 44),
               "gold": (252, 200, 40), "blue": (56, 128, 246), "white": (246, 246, 246)}
TREE = dict(height=16.0, half_w=10.5, trunk_half=2.0, trunk_len=2.8, star_n=6, clear_top=3.5, ornament_gap=2.1,
            ornaments=("red", "gold", "blue", "red", "gold", "white"))
CUSP_Z = 2.3
MAT_SRGB = (150, 30, 40)            # red felt, so the green tree stands out
RATE = 5.6                          # fewer marbles than the heart, so they come a little slower
WATERMARK_Y = 0.98
THUMB_FRAME = None
CAM_TARGET = (-2.4, 7.0, -2.0)      # a little further back and lower than the heart's camera: the tree is deeper,
CAM_DIST = 128.0                    # and its trunk would otherwise reach the bottom edge of the frame
