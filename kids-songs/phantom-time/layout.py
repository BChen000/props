"""Where everything sits. The room is at the origin (the man stands at 0,0 facing -Y); the throne hall, Charlemagne's
courtyard, the scriptorium, the town under the comet, the Tang pagoda and the tree stump are each 3-6 km away."""
import numpy as np

WALL_Y = 1.40
BOARD = dict(cx=0.0, cz=1.62, w=2.6, h=1.6, y=WALL_Y - 0.03)
CORK_Y = BOARD['y'] - 0.012
# board items: name -> (x, z, rot_deg, height); width follows the texture's aspect
ITEMS = {
    'p_header': (0.02, 2.24, -1.5, 0.20),
    'p_claim': (-0.60, 1.76, -3, 0.42),
    'p_timeline': (0.60, 1.88, 2, 0.20),
    'p_year': (0.64, 1.40, 2, 0.40),
    'p_ruins': (-0.98, 1.20, 3, 0.34),
    'p_calendar': (-0.44, 1.14, -2, 0.34),
    'p_tang': (1.06, 1.02, -3, 0.30),
    'p_q': (-1.14, 2.02, 6, 0.20),
    'n_proof': (-0.06, 1.46, -5, 0.15),
    'n_charl': (0.20, 1.02, 4, 0.15),
    'n_1729': (0.16, 1.80, 3, 0.13),
}
PIN_COL = {'p_header': (0.75, 0.05, 0.05), 'p_claim': (0.75, 0.05, 0.05), 'p_timeline': (0.85, 0.85, 0.85), 'p_year': (0.1, 0.3, 0.8),
           'p_ruins': (0.85, 0.7, 0.1), 'p_calendar': (0.1, 0.6, 0.2), 'p_tang': (0.75, 0.05, 0.05), 'p_q': (0.85, 0.85, 0.85)}
STRINGS = [('p_header', 'p_claim'), ('p_header', 'p_timeline'), ('p_q', 'p_claim'), ('p_claim', 'p_ruins'), ('p_timeline', 'p_tang'),
           ('p_q', 'p_ruins'), ('p_claim', 'p_calendar')]

LAMP = np.array([0.0, -0.42, 2.50])        # bulb centre
DESK = dict(x=1.30, y=0.45, rot=-24.0, top=0.76)
PHONE_LOCAL = (-0.38, -0.12)                # phone on the desk, desk-local xy

HALL = np.array([3000.0, 0.0, 0.0])        # the throne hall: an emperor and a pope, the year 1000
COURT = np.array([3000.0, 3000.0, 0.0])    # Charlemagne's statue in a courtyard
SCRIPT = np.array([0.0, 3000.0, 0.0])      # the scriptorium: a monk, a candle, an open book
TOWN = np.array([-3000.0, 0.0, 0.0])       # a medieval town at night under Halley's comet
PAGODA = np.array([-3000.0, 3000.0, 0.0])  # a Tang pagoda at dusk
STUMP = np.array([6000.0, 0.0, 0.0])       # a felled oak's stump: its rings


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
