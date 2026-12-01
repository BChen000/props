"""Where everything sits. The room is at the origin (the man stands at 0,0 facing -Y); Strasbourg (a street, the square with
its stage, the cathedral beyond) is 3 km east and the hillside shrine 3 km west."""
import numpy as np

WALL_Y = 1.40
BOARD = dict(cx=0.0, cz=1.62, w=2.6, h=1.6, y=WALL_Y - 0.03)
CORK_Y = BOARD['y'] - 0.012
# board items: name -> (x, z, rot_deg, height); width follows the texture's aspect
ITEMS = {
    'p_header': (0.02, 2.24, -1.5, 0.20),
    'p_city': (-0.60, 1.80, -3, 0.32),
    'p_doctor': (0.64, 1.70, 3, 0.42),
    'p_famine': (-0.98, 1.18, 3, 0.38),
    'p_vitus': (0.66, 1.12, -2, 0.40),
    'p_date': (1.10, 2.06, 5, 0.22),
    'p_q': (-1.14, 2.02, 6, 0.20),
    'n_cure': (-0.06, 1.42, -5, 0.15),
    'n_curse': (0.22, 1.10, 4, 0.15),
    'n_bread': (-0.32, 1.06, -3, 0.15),
    'n_400': (0.16, 1.78, 3, 0.13),
    'n_died': (-0.28, 2.02, -4, 0.12),
}
PIN_COL = {'p_header': (0.75, 0.05, 0.05), 'p_city': (0.85, 0.85, 0.85), 'p_doctor': (0.1, 0.3, 0.8), 'p_famine': (0.85, 0.7, 0.1),
           'p_vitus': (0.75, 0.05, 0.05), 'p_date': (0.1, 0.6, 0.2), 'p_q': (0.85, 0.85, 0.85)}
STRINGS = [('p_header', 'p_city'), ('p_header', 'p_doctor'), ('p_header', 'p_date'), ('p_q', 'p_city'), ('p_city', 'p_famine'),
           ('p_date', 'p_doctor'), ('p_q', 'p_famine'), ('p_famine', 'p_vitus')]

LAMP = np.array([0.0, -0.42, 2.50])        # bulb centre
DESK = dict(x=1.30, y=0.45, rot=-24.0, top=0.76)
PHONE_LOCAL = (-0.38, -0.12)                # phone on the desk, desk-local xy

CITY = np.array([3000.0, 0.0, 0.0])        # Strasbourg: the street runs along +Y into the square, the cathedral beyond
SQUARE = CITY + np.array([0.0, 62.0, 0.0])  # the middle of the square
STAGE = CITY + np.array([0.0, 80.0, 0.0])   # the musicians' stage (front edge faces -Y)
SHRINE = np.array([-3000.0, 0.0, 0.0])     # the hillside shrine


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
