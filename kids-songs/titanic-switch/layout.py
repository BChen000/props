"""Where everything sits. The room is at the origin (the man stands at 0,0 facing -Y); the open sea is 3 km east, the
Belfast shipyard 3 km west and the wreck on the sea floor 3 km north."""
import numpy as np

WALL_Y = 1.40
BOARD = dict(cx=0.0, cz=1.62, w=2.6, h=1.6, y=WALL_Y - 0.03)
CORK_Y = BOARD['y'] - 0.012
# board items: name -> (x, z, rot_deg, height); width follows the texture's aspect
ITEMS = {
    'p_header': (0.02, 2.24, -1.5, 0.20),
    'p_ships': (-0.58, 1.80, -3, 0.34),
    'p_blame': (-0.98, 1.24, 3, 0.40),
    'p_book': (0.64, 1.74, 4, 0.42),
    'p_insure': (0.66, 1.15, -2, 0.36),
    'p_date': (1.12, 2.06, 5, 0.22),
    'p_q': (-1.12, 1.98, 6, 0.22),
    'n_sink': (-0.30, 1.30, -6, 0.15),
    'n_money': (0.14, 1.04, 5, 0.15),
    'n_401': (1.12, 1.52, -4, 0.13),
    'n_1500': (0.20, 1.66, 3, 0.12),
    'n_ice': (-0.22, 2.02, -4, 0.12),
}
PIN_COL = {'p_header': (0.75, 0.05, 0.05), 'p_ships': (0.85, 0.85, 0.85), 'p_blame': (0.75, 0.05, 0.05),
           'p_book': (0.1, 0.3, 0.8), 'p_insure': (0.85, 0.7, 0.1), 'p_date': (0.1, 0.6, 0.2), 'p_q': (0.85, 0.85, 0.85)}
STRINGS = [('p_header', 'p_ships'), ('p_ships', 'p_blame'), ('p_header', 'p_book'), ('p_header', 'p_date'), ('p_q', 'p_ships'),
           ('p_date', 'p_book'), ('p_blame', 'p_insure'), ('p_q', 'p_blame'), ('p_ships', 'p_insure')]

LAMP = np.array([0.0, -0.42, 2.50])        # bulb centre
DESK = dict(x=1.30, y=0.45, rot=-24.0, top=0.76)
PHONE_LOCAL = (-0.38, -0.12)                # phone on the desk, desk-local xy

SEA = np.array([3000.0, 0.0, 0.0])         # the open sea (the sisters, the Hawke, the iceberg, the Olympic at sunset)
YARD = np.array([-3000.0, 0.0, 0.0])       # Harland & Wolff, Belfast: two hulls under the gantry
DEEP = np.array([0.0, 3000.0, 0.0])        # the sea floor: the stern of the wreck and its propeller
HULL_L = 88.0                               # liner length (scaled down, like the Bermuda ships)


def item_size(name, tex_wh):
    x, z, rot, h = ITEMS[name]
    w = h * tex_wh[0] / tex_wh[1]
    return w, h


def pin_pos(name, tex_wh):
    x, z, rot, h = ITEMS[name]
    w, h = item_size(name, tex_wh)
    a = np.radians(rot)
    top = np.array([0.0, h / 2 - 0.025])
    dx = top[0] * np.cos(a) - top[1] * np.sin(a)
    dz = top[0] * np.sin(a) + top[1] * np.cos(a)
    return np.array([x + dx, CORK_Y - 0.018, z + dz])


def desk_frame():
    a = np.radians(DESK['rot'])
    R = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
    return R, np.array([DESK['x'], DESK['y'], 0.0])
