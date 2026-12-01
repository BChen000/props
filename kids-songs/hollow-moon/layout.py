"""Where everything sits. The room is at the origin (the man stands at 0,0 facing -Y); the Moon sets are 3 km away."""
import numpy as np

WALL_Y = 1.40
BOARD = dict(cx=0.0, cz=1.62, w=2.6, h=1.6, y=WALL_Y - 0.03)
CORK_Y = BOARD['y'] - 0.012
# board items: name -> (x, z, rot_deg, height); width follows the texture's aspect
ITEMS = {
    'p_header': (0.02, 2.24, -1.5, 0.20),
    'p_seis': (-0.98, 1.90, 4, 0.28),
    'p_clip': (-0.52, 1.47, -3, 0.44),
    'p_lm': (-1.02, 1.12, -2, 0.27),
    'p_moon': (0.60, 1.95, 3, 0.26),
    'p_core': (0.68, 1.46, 2, 0.32),
    'p_date': (1.06, 1.10, -4, 0.22),
    'p_q': (1.12, 1.93, 6, 0.24),
    'p_ring': (-0.24, 0.99, 3, 0.22),
    'n_bell': (-0.36, 2.02, -6, 0.13),
    'n_hollow': (0.22, 1.66, 5, 0.13),
    'n_who': (-1.10, 1.58, 8, 0.12),
    'n_min': (0.36, 1.07, -5, 0.13),
    'n_ship': (1.17, 1.56, 4, 0.12),
}
PIN_COL = {'p_header': (0.75, 0.05, 0.05), 'p_seis': (0.85, 0.85, 0.85), 'p_clip': (0.75, 0.05, 0.05),
           'p_lm': (0.85, 0.7, 0.1), 'p_moon': (0.1, 0.3, 0.8), 'p_core': (0.75, 0.05, 0.05),
           'p_date': (0.1, 0.6, 0.2), 'p_q': (0.85, 0.85, 0.85), 'p_ring': (0.1, 0.3, 0.8)}
STRINGS = [('p_header', 'p_seis'), ('p_seis', 'p_clip'), ('p_clip', 'p_lm'), ('p_clip', 'p_ring'), ('p_header', 'p_moon'),
           ('p_moon', 'p_core'), ('p_core', 'p_date'), ('p_moon', 'p_q'), ('p_ring', 'p_core'), ('p_seis', 'p_moon'),
           ('p_lm', 'p_ring'), ('p_q', 'p_date')]

LAMP = np.array([0.0, -0.42, 2.50])        # bulb centre
DESK = dict(x=1.30, y=0.45, rot=-24.0, top=0.76)
PHONE_LOCAL = (-0.38, -0.12)                # phone on the desk, desk-local xy

MOON = np.array([3000.0, 0.0, 0.0])       # the lunar surface; the lander stands at MOON
SPACE = np.array([-3000.0, 0.0, 0.0])     # the Moon seen from space (cutaway, layers, the hatch)
IMPACT = np.array([-60.0, 900.0])         # where the ascent stage hits, on the horizon (MOON-local)
SEISMO = np.array([5.5, -7.0])            # the seismometer, MOON-local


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
