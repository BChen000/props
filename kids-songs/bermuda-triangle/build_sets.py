"""The sets: the conspiracy room (../conspiracy-kit) with a compass on the desk and an outer shell (for the ending, when the
room turns out to be floating at sea); the open ocean (day, storm, dusk and night skies, clouds, a storm wall, five
torpedo bombers, a flying boat, freighters, a tanker, lightning). The sea itself is a dynamic mesh made per frame in shots.py.
Run build_all.py to build these and the man into build/assets.npz."""
import paths  # noqa: F401  (../conspiracy-kit on sys.path)
import math
import os
import numpy as np
from meshkit import M, join, rotx, roty, rotz, box, plane, loft, ring, cyl, uvsphere, tube, jitter, add
import kit_build as K
import kit_vehicles as V
import layout as L

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(HERE, 'build', 'tex')


def room_extras():
    R, o = L.desk_frame()
    t = L.DESK['top']
    cx, cy = L.COMPASS_LOCAL
    c = R @ np.array([cx, cy, 0.0]) + o
    add('compass_body', join(cyl(0.075, 0.07, 0.035, 16, 0.0), cyl(0.012, 0.012, 0.02, 6, 0.035)).moved(c + [0, 0, t]), (0.55, 0.42, 0.18))
    face = M(np.vstack([ring(24, 0.066, 0.066, 0.0), [[0, 0, 0]]]), [(24, k, (k + 1) % 24) for k in range(24)],
             [[(0.5, 0.5), (0.5 + 0.5 * math.cos(2 * math.pi * k / 24), 0.5 + 0.5 * math.sin(2 * math.pi * k / 24)),
               (0.5 + 0.5 * math.cos(2 * math.pi * (k + 1) / 24), 0.5 + 0.5 * math.sin(2 * math.pi * (k + 1) / 24))] for k in range(24)])
    add('compass_face', face.moved(c + [0, 0, t + 0.036]), (1, 1, 1))
    add('needle_n', M(np.array([(0, 0.055, 0), (0.008, 0, 0), (-0.008, 0, 0)]), [(0, 2, 1)]), (0.8, 0.08, 0.06))
    add('needle_s', M(np.array([(0, -0.055, 0), (-0.008, 0, 0), (0.008, 0, 0)]), [(0, 2, 1)]), (0.85, 0.85, 0.85))
    # an outer shell: the room seen from outside is a dark wooden box, open at the front
    add('shell', join(box(0.2, 6.6, 3.9, (-3.3, -1.7, 1.6)), box(0.2, 6.6, 3.9, (3.3, -1.7, 1.6)), box(6.8, 0.2, 3.9, (0, 1.65, 1.6)),
                      box(6.8, 6.6, 0.2, (0, -1.7, 3.55)), box(6.8, 6.6, 0.5, (0, -1.7, -0.3))), (0.06, 0.045, 0.035))


def puffs(n, center, spread, size, seed):
    g = np.random.default_rng(seed)
    ms = []
    for k in range(n):
        p = np.asarray(center, float) + g.normal(0, 1, 3) * spread
        s = size * g.uniform(0.6, 1.3)
        ms.append(jitter(uvsphere(8, 6, 1.0), 0.08, k).scaled((s * 1.6, s * 1.2, s * 0.7)).moved(p))
    return join(*ms)


def sea():
    o = L.SEA
    K.add_smooth_sky('sky_day', ((0.0, (0.70, 0.78, 0.85)), (0.25, (0.40, 0.58, 0.80)), (1.0, (0.18, 0.35, 0.65))), o, 5000)
    K.add_smooth_sky('sky_storm', ((0.0, (0.25, 0.28, 0.30)), (0.2, (0.16, 0.18, 0.21)), (1.0, (0.07, 0.08, 0.10))), o, 5000)
    K.add_glow_sky('sky_dusk', ((0.0, (0.70, 0.42, 0.30)), (0.1, (0.35, 0.25, 0.35)), (0.4, (0.10, 0.12, 0.25)), (1.0, (0.03, 0.04, 0.10))),
                   o, 5000, (-1.0, 0.2, 0.05), (0.8, 0.4, 0.2), 12.0)
    K.add_smooth_sky('sky_night', ((0.0, (0.03, 0.04, 0.07)), (0.3, (0.012, 0.016, 0.035)), (1.0, (0.004, 0.006, 0.015))), o, 5000)
    K.add_stars('stars', o, 4800, 1800, seed=4)
    add('clouds', join(puffs(30, (0, -1500, 900), (900, 600, 120), 140, 1), puffs(20, (1500, 0, 1000), (700, 900, 100), 120, 2)).moved(o), (0.92, 0.93, 0.95))
    add('stormwall', join(puffs(60, (0, -1800, 500), (1400, 150, 350), 260, 3), puffs(30, (0, -1300, 120), (1200, 100, 80), 200, 4)).moved(o), (0.20, 0.21, 0.24))
    av = V.avenger()
    for k, m in av.items():
        add(f'av_{k}', m, {'body': (0.16, 0.22, 0.32), 'canopy': (0.05, 0.07, 0.09), 'prop': (0.06, 0.06, 0.06)}[k])
    mr = V.mariner()
    for k, m in mr.items():
        add(f'mr_{k}', m, {'body': (0.20, 0.25, 0.33), 'props': (0.06, 0.06, 0.06), 'canopy': (0.05, 0.07, 0.09)}[k])
    fr = V.freighter(70)
    for k, m in fr.items():
        add(f'fr_{k}', m, {'hull': (0.12, 0.10, 0.09), 'bridge': (0.80, 0.78, 0.72), 'funnel': (0.70, 0.25, 0.12), 'cranes': (0.55, 0.45, 0.20),
                           'cargo': (0.45, 0.18, 0.12)}[k])
    tk = V.freighter(90, tanker=True)
    for k, m in tk.items():
        add(f'tk_{k}', m, {'hull': (0.10, 0.11, 0.12), 'bridge': (0.82, 0.80, 0.74), 'funnel': (0.15, 0.15, 0.15), 'pipes': (0.4, 0.4, 0.38)}[k])
    add('bolt', V.bolt((0, 0, 900), (60, 30, 0), 3, 2.5), (1, 1, 1))
    add('rbolt', V.bolt((0, 0, 400), (25, 10, 0), 5, 1.0), (1, 1, 1))
    K.add_smooth_sky('room_sky', ((0.0, (0.06, 0.07, 0.09)), (0.25, (0.03, 0.035, 0.05)), (1.0, (0.01, 0.012, 0.02))), (0, 0, 0), 1500)


def build():
    K.room(L, TEX)
    K.fx()
    room_extras()
    sea()
