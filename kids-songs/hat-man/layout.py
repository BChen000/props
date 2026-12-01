"""Where everything sits. The room is at the origin (the man stands at 0,0 facing -Y); the bedroom is 3 km away."""
import numpy as np

WALL_Y = 1.40
BOARD = dict(cx=0.0, cz=1.62, w=2.6, h=1.6, y=WALL_Y - 0.03)
CORK_Y = BOARD['y'] - 0.012
# board items: name -> (x, z, rot_deg, height); width follows the texture's aspect
ITEMS = {
    'p_header': (0.02, 2.24, -1.5, 0.20),
    'p_clock': (0.60, 1.95, 3, 0.26),
    'p_sketch': (-0.52, 1.47, -3, 0.44),
    'p_names': (-1.02, 1.12, -2, 0.27),
    'p_stat': (-0.98, 1.90, 4, 0.30),
    'p_rem': (1.06, 1.10, -4, 0.22),
    'p_map': (0.68, 1.46, 2, 0.32),
    'p_hand': (-0.24, 0.99, 3, 0.27),
    'p_q': (1.12, 1.93, 6, 0.24),
    'n_333': (-0.36, 2.02, -6, 0.13),
    'n_move': (0.22, 1.66, 5, 0.13),
    'n_same': (-1.10, 1.58, 8, 0.12),
    'n_hat': (0.36, 1.07, -5, 0.13),
    'n_eyes': (1.17, 1.56, 4, 0.12),
}
PIN_COL = {'p_header': (0.75, 0.05, 0.05), 'p_clock': (0.85, 0.85, 0.85), 'p_sketch': (0.75, 0.05, 0.05),
           'p_names': (0.1, 0.3, 0.8), 'p_stat': (0.85, 0.7, 0.1), 'p_rem': (0.75, 0.05, 0.05),
           'p_map': (0.75, 0.05, 0.05), 'p_hand': (0.1, 0.6, 0.2), 'p_q': (0.85, 0.85, 0.85)}
STRINGS = [('p_header', 'p_clock'), ('p_clock', 'p_sketch'), ('p_sketch', 'p_names'), ('p_sketch', 'p_stat'), ('p_header', 'p_rem'),
           ('p_rem', 'p_map'), ('p_map', 'p_hand'), ('p_rem', 'p_q'), ('p_stat', 'p_map'), ('p_clock', 'p_rem'),
           ('p_names', 'p_stat'), ('p_q', 'p_hand')]

LAMP = np.array([0.0, -0.42, 2.50])        # bulb centre
DESK = dict(x=1.30, y=0.45, rot=-24.0, top=0.76)
PHONE_LOCAL = (-0.38, -0.12)                # phone on the desk, desk-local xy

BEDROOM = np.array([3000.0, 0.0, 0.0])     # the bedroom: floor at z=0, walls at x=+-2.0, y=+-2.2, ceiling 2.6
BED = dict(x=-0.45, y0=-2.12, w=1.45, l=2.05, top=0.56)    # headboard at y0, against the front wall
HEAD_ON_PILLOW = np.array([-0.45, -1.78, 0.70])            # the sleeper's head, bedroom-local
CORNER_MAN = np.array([1.35, 1.55, 0.0])                   # where the Hat Man stands, bedroom-local
WINDOW = dict(x=-0.45, y=-2.2, z0=1.30, z1=2.25, w=1.15)    # on the front wall, above the headboard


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
