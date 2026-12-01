"""Where everything sits. The room is at the origin (the man stands at 0,0 facing -Y); the 1950s lab, the bar, the New York
hotel, the alley with the burn barrel and the archive are each 3 km away."""
import numpy as np

WALL_Y = 1.40
BOARD = dict(cx=0.0, cz=1.62, w=2.6, h=1.6, y=WALL_Y - 0.03)
CORK_Y = BOARD['y'] - 0.012
# board items: name -> (x, z, rot_deg, height); width follows the texture's aspect
ITEMS = {
    'p_header': (0.02, 2.24, -1.5, 0.20),
    'p_mk': (-0.60, 1.74, -3, 0.46),
    'p_date': (1.10, 2.06, 5, 0.22),
    'p_safe': (0.64, 1.74, 3, 0.34),
    'p_unis': (0.66, 1.14, -2, 0.40),
    'p_olson': (-0.98, 1.16, 3, 0.40),
    'p_q': (-1.14, 2.02, 6, 0.20),
    'n_lsd': (-0.20, 2.02, -4, 0.13),
    'n_coffee': (0.16, 1.04, 5, 0.15),
    'n_20k': (1.12, 1.56, -4, 0.13),
    'n_1973': (-0.30, 1.30, 4, 0.14),
}
PIN_COL = {'p_header': (0.75, 0.05, 0.05), 'p_mk': (0.75, 0.05, 0.05), 'p_date': (0.1, 0.6, 0.2), 'p_safe': (0.85, 0.85, 0.85),
           'p_unis': (0.1, 0.3, 0.8), 'p_olson': (0.85, 0.7, 0.1), 'p_q': (0.85, 0.85, 0.85)}
STRINGS = [('p_header', 'p_mk'), ('p_header', 'p_safe'), ('p_header', 'p_date'), ('p_q', 'p_mk'), ('p_date', 'p_safe'),
           ('p_olson', 'p_unis'), ('p_q', 'p_olson'), ('p_date', 'p_unis')]

LAMP = np.array([0.0, -0.42, 2.50])        # bulb centre
DESK = dict(x=1.30, y=0.45, rot=-24.0, top=0.76)
PHONE_LOCAL = (-0.38, -0.12)                # phone on the desk, desk-local xy

LAB = np.array([3000.0, 0.0, 0.0])         # a 1950s lab bench
BAR = np.array([3000.0, 3000.0, 0.0])      # a bar at night: the dropper over a glass, people who didn't know
HOTEL = np.array([0.0, 3000.0, 0.0])       # a New York hotel at night, one window open high up
ALLEY = np.array([-3000.0, 0.0, 0.0])      # 1973: files burning in a barrel
ARCHIVE = np.array([-3000.0, 3000.0, 0.0]) # 1977: the misfiled boxes
GLASS = np.array([0.30, 0.95, 1.11])       # bar-local: the cocktail glass on the counter
OPEN_WIN = np.array([6.8, 0.6, 45.0])      # hotel-local: the open window (13th floor)
MUG_LOCAL = (0.36, -0.22)                   # desk-local: the coffee mug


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
