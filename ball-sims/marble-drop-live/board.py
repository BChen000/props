"""Marble Drop HQ: the peg board's geometry, shared by the path-traced set (scene.py), the bake (bake.py) and the
live game (marble_drop_hq.py).

Units: the marble radius is 1. x right, y up, z toward the camera; the board's front face is z = 0 and marble
centres roll down at z = Z_MARBLE. Marbles appear on the drop line at one of 9 spots, bounce down 13 rows of brass
diamond pegs, land in one of 9 bins and drain through a slot in the bin's sloped floor.
"""
BINS = 9
VALUES = [100, 30, 10, 5, 50, 5, 10, 30, 100]
DX = 4.4                 # bin width = peg spacing in a row
DY = 4.0                 # row spacing
ROWS = 13                # rows alternate 8 pegs in line with the bin walls (top and bottom rows) and 7 at bin centres
PEG_HALF = 0.62          # pegs are square posts turned 45 degrees (diamonds): half the side
PEG_DEPTH = 2.6          # how far pegs, walls and rails stand out of the board
Z_MARBLE = 1.05          # marble centres, just in front of the board
WALL_T = 0.45            # bin walls
RAIL_T = 1.3             # side rails
BUMP_HALF = 1.8          # half-diamond bumps on the rails, on the bin-centre rows, push marbles back in;
                         # sized so 2 marbles fit side by side past them (no jams by the rails)
PLINTH_TOP = 4.0         # top of the plinth = bottom of the bins
FLOOR_RISE = 0.9         # each bin floor slopes down from its walls to a drain slot in the middle
FLOOR_T = 0.35
SLOT = 2.6               # drain slot width (a marble is 2 wide)
BIN_H = 6.5              # bin walls, above the plinth
GAP_PEGS_BINS = 2.6      # from the bin tops up to the lowest peg row
DROP_GAP = 3.1           # from the top peg row up to the drop line
HEADER_GAP = 3.0         # from the drop line up to the sign
HEADER_H = 8.5           # the sign across the top, where the title is drawn
BOARD_MARGIN = 1.2
BOARD_T = 1.0
PLINTH_OVER = 0.6        # how far the plinth sticks out past the board on each side
PLINTH_FRONT = 1.6       # and in front of the pegs

import os as _os                                             # BOARD_<NAME>=value overrides, for trying layouts
for _k in ("DX", "DY", "ROWS", "PEG_HALF", "BUMP_HALF", "GAP_PEGS_BINS"):
    if _os.environ.get("BOARD_" + _k):
        globals()[_k] = type(globals()[_k])(float(_os.environ["BOARD_" + _k]))

HALF = BINS * DX / 2                                         # inner faces of the rails
BIN_X = [(k - (BINS - 1) / 2) * DX for k in range(BINS)]     # bin centres = the 9 drop spots
WALL_X = [(k - BINS / 2) * DX for k in range(BINS + 1)]      # WALL_X[0] and WALL_X[-1] are the rail faces
BIN_TOP = PLINTH_TOP + BIN_H
ROW_Y = [BIN_TOP + GAP_PEGS_BINS + (ROWS - 1 - r) * DY for r in range(ROWS)]
DROP_Y = ROW_Y[0] + DROP_GAP
HEADER_Y0 = DROP_Y + HEADER_GAP
TOP_Y = HEADER_Y0 + HEADER_H
OUTER_X = HALF + RAIL_T + BOARD_MARGIN                       # board edge
BOARD_TOP = TOP_Y + BOARD_MARGIN


def wall_row(r):
    """Rows in line with the bin walls: the top and bottom rows and every other row between."""
    return (ROWS - 1 - r) % 2 == 0


def pegs():
    """(x, y, row) of every peg. Bin-centre rows skip their outermost spots, so a marble can't wedge by a rail."""
    out = []
    for r, y in enumerate(ROW_Y):
        xs = WALL_X[1:-1] if wall_row(r) else BIN_X[1:-1]
        out += [(x, y, r) for x in xs]
    return out


PEGS = pegs()
BUMPS = [(sx * HALF, y, r) for r, y in enumerate(ROW_Y) if not wall_row(r) for sx in (-1, 1)]


def floor_pieces():
    """Each bin floor as two slopes, from the walls down to the slot edges: (x0, y0, x1, y1) of the top surface."""
    out = []
    for k, cx in enumerate(BIN_X):
        xl = WALL_X[k] + (WALL_T / 2 if k > 0 else 0.0)
        xr = WALL_X[k + 1] - (WALL_T / 2 if k < BINS - 1 else 0.0)
        out.append((xl, PLINTH_TOP + FLOOR_RISE, cx - SLOT / 2, PLINTH_TOP))
        out.append((cx + SLOT / 2, PLINTH_TOP, xr, PLINTH_TOP + FLOOR_RISE))
    return out


FLOORS = floor_pieces()
