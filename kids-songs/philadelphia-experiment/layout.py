"""Where everything sits. The room is at the origin (the man stands at 0,0 facing -Y); the Philadelphia dock is 3 km east,
the Norfolk dock 3 km east and 3 km north, the ship's deck 3 km north, and the open sea (above and below) 3 km west."""
import numpy as np

WALL_Y = 1.40
BOARD = dict(cx=0.0, cz=1.62, w=2.6, h=1.6, y=WALL_Y - 0.03)
CORK_Y = BOARD['y'] - 0.012
# board items: name -> (x, z, rot_deg, height); width follows the texture's aspect
ITEMS = {
    'p_header': (0.02, 2.24, -1.5, 0.20),
    'p_ship': (-0.60, 1.84, -3, 0.30),
    'p_letter': (0.64, 1.60, 3, 0.54),
    'p_ufo': (-1.02, 1.28, 4, 0.36),
    'p_log': (-0.50, 1.18, -2, 0.38),
    'p_date': (1.10, 2.06, 5, 0.22),
    'p_map': (1.08, 1.10, -3, 0.30),
    'p_q': (-1.14, 2.02, 6, 0.20),
    'n_sick': (-0.06, 1.42, -5, 0.15),
    'n_mad': (0.20, 1.08, 4, 0.15),
    'n_steel': (0.18, 1.78, 3, 0.13),
    'n_mines': (-0.30, 2.02, -4, 0.12),
}
PIN_COL = {'p_header': (0.75, 0.05, 0.05), 'p_ship': (0.85, 0.85, 0.85), 'p_letter': (0.1, 0.3, 0.8), 'p_ufo': (0.1, 0.6, 0.2),
           'p_log': (0.85, 0.7, 0.1), 'p_date': (0.75, 0.05, 0.05), 'p_map': (0.85, 0.85, 0.85), 'p_q': (0.85, 0.85, 0.85)}
STRINGS = [('p_header', 'p_ship'), ('p_ship', 'p_ufo'), ('p_ship', 'p_log'), ('p_header', 'p_date'), ('p_date', 'p_map'),
           ('p_q', 'p_ship'), ('p_ufo', 'p_log'), ('p_header', 'p_letter'), ('p_q', 'p_ufo')]

LAMP = np.array([0.0, -0.42, 2.50])        # bulb centre
DESK = dict(x=1.30, y=0.45, rot=-24.0, top=0.76)
PHONE_LOCAL = (-0.38, -0.12)                # phone on the desk, desk-local xy

DOCK = np.array([3000.0, 0.0, 0.0])        # Philadelphia, a night in October 1943
NORF = np.array([3000.0, 3000.0, 0.0])     # Norfolk, Virginia, at dawn (the same kind of dock)
DECK = np.array([0.0, 3000.0, 0.0])        # the ship's deck at night (the sailor stuck in the steel)
OPEN = np.array([-3000.0, 0.0, 0.0])       # the open sea: the ship, its magnetic field, a mine below
SHIP_L = 60.0                               # destroyer escort length (scaled down, like the other ships)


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
