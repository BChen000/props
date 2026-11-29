"""The sets: the conspiracy room (../conspiracy-kit); the Siberian taiga on a summer morning (rolling ground, a forest, six
tree shapes for the trees that fall, a morning sky, the space rock); the flattened forest seen from above (trunks lying
radially around ground zero, a few dead trees still standing in the middle, scorched ground); and a hilltop observatory in
Ireland under a glowing night sky, an astronomer outside with a newspaper. Run build_all.py to build these and the man."""
import paths  # noqa: F401  (../conspiracy-kit on sys.path)
import math
import os
import sys
import numpy as np
from meshkit import M, join, rotx, roty, rotz, box, plane, loft, ring, cyl, uvsphere, tube, jitter, add
import kit_build as K
import kit_sets as KS
import layout as L

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(HERE, 'build', 'tex')
sys.path.insert(0, os.path.join(HERE, '..', 'lowpoly-sets'))
import sets as S  # noqa: E402


def taiga_z(X, Y):
    return 6.0 * KS.noise2(X, Y, 4, ((0.0015, 2.0), (0.006, 0.6), (0.02, 0.12))) - 4.0 * np.exp(-((X ** 2 + (Y + 30) ** 2) / 4000.0))


def flat_z(X, Y):
    return 2.0 * KS.noise2(X, Y, 6, ((0.004, 1.0), (0.02, 0.3)))


def green_cols(cx, cy, cz, nz):
    g = np.random.default_rng(1)
    v = 0.85 + 0.25 * g.random(len(cx))
    return np.stack([0.07 * v, 0.12 * v, 0.05 * v], 1)


def scorched_cols(cx, cy, cz, nz):
    g = np.random.default_rng(2)
    r = np.sqrt(cx ** 2 + cy ** 2)
    burn = np.clip(1.0 - r / 900.0, 0, 1)
    v = 0.8 + 0.3 * g.random(len(cx))
    base = np.array([0.12, 0.10, 0.06]) * (1 - burn[:, None] * 0.6) + np.array([0.05, 0.045, 0.04]) * burn[:, None]
    return base * v[:, None]


TREE_SEEDS = (3, 7, 11, 19, 23, 31)


def taiga():
    o = L.TAIGA
    xs = np.concatenate([np.linspace(-1800, -200, 14), np.linspace(-190, 190, 40), np.linspace(200, 1800, 14)])
    ys = np.concatenate([np.linspace(-600, -60, 10), np.linspace(-55, 600, 60), np.linspace(620, 3200, 30)])
    m, c = KS.heightfield(xs, ys, taiga_z, green_cols)
    add('t_ground', m.moved(o), c)
    trees = [KS.conifer(s, 16.0, 5, green=(0.05, 0.10, 0.05)) for s in TREE_SEEDS]
    for k, (tm, tc) in enumerate(trees):
        add(f'tv{k}', tm, tc)
    trees = [KS.conifer(s, 16.0, 3, green=(0.05, 0.10, 0.05), n=6) for s in TREE_SEEDS]
    g = np.random.default_rng(8)
    pts = []
    for k in range(1700):
        r = 60 + 1800 * g.random() ** 1.6
        a = g.uniform(-1.4, 1.4) + math.pi / 2
        x, y = r * math.cos(a), r * math.sin(a) - 30
        if abs(x) < 160 and 15 < y < 520:
            continue                      # the trees that fall in the blast are drawn one by one
        pts.append((x, y, float(taiga_z(np.array(x), np.array(y))) - 0.4, g.uniform(0, 6.3), g.uniform(0.7, 1.3)))
    fm, fc = KS.scatter(trees, pts)
    add('t_forest', fm.moved(o), fc)
    K.add_glow_sky('t_sky', ((0.0, (0.80, 0.62, 0.45)), (0.08, (0.55, 0.62, 0.75)), (0.35, (0.25, 0.42, 0.70)), (1.0, (0.10, 0.22, 0.50))),
                   o, 4000, (0.9, 0.2, 0.12), (0.9, 0.5, 0.2), 10.0)
    add('t_rock', jitter(uvsphere(10, 7, 1.0), 0.12, 5), (0.30, 0.27, 0.24))


def fallen_forest():
    o = L.FLAT
    xs = np.linspace(-1400, 1400, 70); ys = np.linspace(-1400, 1400, 70)
    m, c = KS.heightfield(xs, ys, flat_z, scorched_cols)
    add('f_ground', m.moved(o), c)
    g = np.random.default_rng(5)
    trunks, cols = [], []
    proto = KS.fallen_trunk(30.0, 0.8, 1, stubs=0, sides=5)
    nf = KS.nfaces(proto)
    for k in range(8500):                 # dense near the middle, where the aerial and the expedition shots look
        r = 70 + 900 * math.sqrt(g.random()) if k < 7000 else 970 + 380 * math.sqrt(g.random())
        a = g.uniform(0, 2 * math.pi)
        x, y = r * math.cos(a), r * math.sin(a)
        yaw = a + g.normal(0, 0.06)
        s = g.uniform(0.8, 1.4)
        trunks.append(proto.scaled((s, s, s)).rotated(rotz(yaw)).moved((x, y, float(flat_z(np.array(x), np.array(y))) + 0.2)))
        v = g.uniform(0.7, 1.1)
        cols.append(np.tile(np.array([0.50, 0.45, 0.37]) * v, (nf, 1)))
    add('f_trunks', join(*trunks).moved(o), np.concatenate(cols))
    snags = []
    for k in range(60):
        r = 60 * math.sqrt(g.random()); a = g.uniform(0, 6.3)
        x, y = r * math.cos(a), r * math.sin(a)
        snags.append(KS.standing_snag(g.uniform(14, 24), 0.7, k).moved((x, y, float(flat_z(np.array(x), np.array(y))))))
    add('f_snags', join(*snags).moved(o), (0.12, 0.10, 0.08))
    alive, pts = [KS.conifer(s, 16.0, 3, green=(0.05, 0.10, 0.05), n=6) for s in TREE_SEEDS[:3]], []
    for k in range(700):
        r = 1350 + 400 * g.random(); a = g.uniform(0, 6.3)
        x, y = r * math.cos(a), r * math.sin(a)
        pts.append((x, y, float(flat_z(np.array(x), np.array(y))) - 0.3, g.uniform(0, 6.3), g.uniform(0.7, 1.2)))
    am, ac = KS.scatter(alive, pts)
    add('f_alive', am.moved(o), ac)
    K.add_smooth_sky('f_sky', ((0.0, (0.60, 0.62, 0.62)), (0.25, (0.38, 0.50, 0.68)), (1.0, (0.16, 0.28, 0.55))), o, 4000)
    kp, kc = S.person(77)
    add('f_kulik', kp, kc)


def ireland():
    o = L.IRELAND
    xs = np.linspace(-900, 900, 60); ys = np.linspace(-400, 1500, 60)
    zf = lambda X, Y: 25 * np.exp(-((X ** 2 + Y ** 2) / 9000.0)) + 4 * KS.noise2(X, Y, 3, ((0.004, 1.0), (0.02, 0.3)))
    m, c = KS.heightfield(xs, ys, zf, lambda cx, cy, cz, nz: np.tile([0.05, 0.10, 0.05], (len(cx), 1)) * (0.8 + 0.3 * nz[:, None]))
    add('i_ground', m.moved(o), c)
    top = float(zf(np.array(0.0), np.array(0.0)))
    L_top = top
    add('i_obs', join(cyl(3.0, 3.0, 4.0, 16, 0), box(1.2, 0.3, 2.2, (0, -3.0, 1.1))).moved(o + [3.2, 15.0, top - 0.6]), (0.75, 0.73, 0.68))
    dome = loft([ring(16, 3.1, 3.1, 0.0), ring(16, 2.6, 2.6, 1.4), ring(16, 1.5, 1.5, 2.5), ring(16, 0.3, 0.3, 3.0)], False, True)
    add('i_dome', dome.moved(o + [3.2, 15.0, top + 3.4]), (0.55, 0.57, 0.6))
    add('i_slit', box(0.8, 0.2, 2.6, (0, -2.8, 1.3)).rotated(rotx(-0.5), about=(0, -2.8, 0)).moved(o + [3.2, 15.0, top + 3.5]), (0.03, 0.03, 0.04))
    pp, pc = S.person(5)
    add('i_person', pp.moved(o + [0.0, 0.0, top - 0.05]), pc)
    add('i_paper', join(plane(0.42, 0.3, (0, 0, 0)).rotated(rotx(0.5)).moved((-0.2, -0.32, 1.25)),
                        plane(0.42, 0.3, (0, 0, 0)).rotated(rotx(0.5)).rotated(rotz(0.35)).moved((0.2, -0.3, 1.25))).moved(o + [0, 0, top - 0.05]),
        (0.85, 0.84, 0.80))
    K.add_glow_sky('i_sky', ((0.0, (0.22, 0.10, 0.08)), (0.08, (0.10, 0.06, 0.12)), (0.35, (0.03, 0.03, 0.08)), (1.0, (0.008, 0.01, 0.025))),
                   o, 3000, (0.0, 1.0, 0.05), (0.85, 0.42, 0.22), 60.0)
    K.add_stars('i_stars', o, 2900, 700, seed=2, bright=(0.2, 0.8))
    with open(os.path.join(HERE, 'build', 'ireland_top.txt'), 'w') as fh:
        fh.write(str(L_top))


def build():
    K.room(L, TEX)
    K.fx()
    taiga()
    fallen_forest()
    ireland()
