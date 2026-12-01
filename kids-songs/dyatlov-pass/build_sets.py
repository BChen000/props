"""The sets: the conspiracy room (../conspiracy-kit) with a slit for the ending, and the mountain at night: a snowy slope
rising to a ridge, the tent dug into it (cut open), footprints down to the forest, the cedar with a burned-out fire, the
slab of snow for the avalanche, a ring of ridges and a starry sky. Run build_all.py to build these and the man."""
import paths  # noqa: F401  (../conspiracy-kit on sys.path)
import math
import os
import sys
import numpy as np
from meshkit import M, join, rotx, roty, rotz, box, plane, loft, ring, cyl, uvsphere, jitter, add
import kit_build as K
import kit_sets as KS
import layout as L

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(HERE, 'build', 'tex')
sys.path.insert(0, os.path.join(HERE, '..', 'lowpoly-sets'))
import sets as S  # noqa: E402

SNOW = np.array([0.60, 0.64, 0.72])


def ground_z(x, y):
    """Height of the snow at (x, y), mountain-local: a 23-degree slope above the tent, gentler below it."""
    y = np.asarray(y, float); x = np.asarray(x, float)
    base = np.where(y >= -30, 0.42 * y, -12.6 + 0.12 * (y + 30))
    n = KS.noise2(x, y, 5, ((0.012, 2.2), (0.04, 0.7), (0.11, 0.25)))
    near = np.exp(-((x ** 2 + y ** 2) / 18.0))
    return base + n * (1 - near)


def snow_cols(cx, cy, cz, nz):
    g = np.random.default_rng(1)
    v = 0.86 + 0.14 * nz + g.normal(0, 0.03, len(cx))
    return SNOW[None] * v[:, None]


def mountain():
    o = L.MOUNT
    xs = np.concatenate([np.linspace(-260, -40, 12), np.linspace(-36, 36, 37), np.linspace(40, 260, 12)])
    ys = np.concatenate([np.linspace(-320, -140, 10), np.linspace(-136, -20, 40), np.linspace(-18, 18, 25), np.linspace(22, 300, 30)])
    m, c = KS.heightfield(xs, ys, ground_z, snow_cols)
    add('m_snow', m.moved(o), c)
    mt, mc = S.mountains(1100, 200, (60, 220), 9)
    add('m_ridges', mt.moved(o + [0, 0, -20]), np.clip(mc * 0.4 + SNOW * 0.55, 0, 1))
    K.add_smooth_sky('m_sky', ((0.0, (0.05, 0.07, 0.14)), (0.12, (0.025, 0.035, 0.08)), (1.0, (0.004, 0.006, 0.02))), o, 1600)
    K.add_stars('m_stars', o, 1500, 1600, seed=7)
    # the tent, dug in: a flattened platform, a snow wall on the uphill side
    t = KS.ridge_tent(4.0, 1.8, 1.1)
    add('m_tent', t['canvas'].moved(o), (0.28, 0.27, 0.20))
    add('m_tent_ends', t['ends'].moved(o), (0.24, 0.23, 0.17))
    add('m_tent_poles', t['poles'].moved(o), (0.10, 0.08, 0.06))
    add('m_slit', t['slit'].moved(o), (0.01, 0.01, 0.012))
    a, b = t['flap_hinge']
    add('m_flap', t['flap'], (0.30, 0.29, 0.22), pivot=(a + b) / 2)
    add('m_drift', jitter(join(box(4.8, 0.9, 0.35, (0, 1.25, 0.12)), box(0.8, 2.6, 0.3, (-2.5, 0, 0.1)), box(0.8, 2.6, 0.25, (2.5, 0.2, 0.08))), 0.05, 2).moved(o),
        SNOW * 0.95)
    add('m_skis', join(*[box(0.08, 2.0, 0.03, (-1.0 + 0.25 * k, 1.75, 0.55 + 0.02 * k)).rotated(rotx(0.5), about=(0, 1.75, 0.5)) for k in range(4)]).moved(o),
        (0.25, 0.14, 0.07))
    # footprints from the tent down to the forest
    g = np.random.default_rng(3)
    prints = []
    for lane in range(4):
        x0 = -1.2 + 0.8 * lane
        y = -1.4
        while y > -108:
            x = x0 + 0.04 * (-y) + 1.2 * math.sin(-y * 0.04 + lane) + g.normal(0, 0.05)
            z = float(ground_z(x, y)) + 0.015
            p = ring(6, 0.11, 0.16, 0.0) + g.normal(0, 0.006, (6, 3)) * [1, 1, 0]
            prints.append(M(np.vstack([p, p.mean(0)]) + [x, y, z], [(6, k, (k + 1) % 6) for k in range(6)]))
            y -= g.uniform(0.7, 0.95)
    add('m_prints', join(*prints).moved(o), SNOW * 0.48)
    # forest below, the cedar and the fire
    trees, pts = [KS.conifer(s, 11.0, 5, snow=0.25) for s in range(6)], []
    g = np.random.default_rng(11)
    for k in range(520):
        x = g.uniform(-240, 240); y = g.uniform(-300, -116)
        if abs(x - L.CEDAR[0]) < 6 and abs(y - L.CEDAR[1]) < 6:
            continue
        pts.append((x, y, float(ground_z(x, y)) - 0.3, g.uniform(0, 6.3), g.uniform(0.6, 1.25)))
    for k in range(40):
        x = g.uniform(-120, 120); y = g.uniform(-112, -60)
        yaw, sc = g.uniform(0, 6.3), g.uniform(0.4, 0.8)
        if math.hypot(x - L.CEDAR[0] - 1.4, y - L.CEDAR[1] - 7.8) < 5.0:      # keep the cedar shot's camera clear
            continue
        pts.append((x, y, float(ground_z(x, y)) - 0.3, yaw, sc))
    fm, fc = KS.scatter(trees, pts)
    add('m_forest', fm.moved(o), fc)
    cx, cy = L.CEDAR
    cz = float(ground_z(cx, cy))
    cm, cc = KS.conifer(42, 16.0, 6, r0=0.30, green=(0.04, 0.09, 0.05), snow=0.15, cedar=True)
    add('m_cedar', cm.moved(o + [cx, cy, cz - 0.2]), cc)
    add('m_logs', KS.logs(6, 0.05, 0.7).moved(o + [cx - 1.4, cy + 1.6, cz]), (0.03, 0.02, 0.015))
    add('m_embers', jitter(uvsphere(6, 4, 0.18).scaled((1.4, 1.4, 0.35)), 0.03, 4).moved(o + [cx - 1.4, cy + 1.6, cz + 0.04]), (1, 1, 1))
    ash = ring(8, 0.6, 0.6, 0.0)
    add('m_ash', M(np.vstack([ash, [[0, 0, 0]]]), [(8, k, (k + 1) % 8) for k in range(8)]).moved(o + [cx - 1.4, cy + 1.6, cz + 0.02]),
        (0.06, 0.06, 0.07))
    # the slab of snow (slides in the avalanche scene) and a cut wall above the tent
    add('m_slab', jitter(box(3.0, 3.0, 0.5, (0, 0, 0.0)), 0.04, 9), np.array([0.66, 0.72, 0.86]))


def room_extras():
    add('slit', plane(1.0, 1.0, (0, 0, 0)), (1, 1, 1))


def build():
    K.room(L, TEX)
    K.fx()
    room_extras()
    mountain()
