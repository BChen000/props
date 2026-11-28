"""The sets of Phantom Time: the conspiracy room (../conspiracy-kit) and
  a throne hall: stone floor and walls, columns, banners, candles, two thrones with an emperor and a pope, a plaque 'ANNO DOMINI M';
  a courtyard with a stone statue of Charlemagne on a pedestal (it shatters: shots.py explodes it);
  a scriptorium: a monk at a slanted desk with an open book and a candle, shelves of books, a window;
  a hilltop town at night under the stars (Halley's comet is drawn in shots.py);
  a seven-tier Tang pagoda and a gate at dusk;
  a felled oak's stump showing its rings, in a clearing.
Run build_all.py to build these and the man into build/assets.npz."""
import paths  # noqa: F401  (../conspiracy-kit on sys.path)
import math
import os
import numpy as np
from meshkit import M, join, rotx, roty, rotz, box, plane, cyl, uvsphere, tube, jitter, add
import kit_build as K
import kit_sets as KS
import sets as LS
import layout as L

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(HERE, 'build', 'tex')
STONE = (0.52, 0.49, 0.44)


class Bag:
    def __init__(self):
        self.ms, self.cs = [], []

    def put(self, m, col):
        n = len(m.tris()[0])
        col = np.asarray(col, float)
        self.ms.append(m); self.cs.append(np.tile(col, (n, 1)) if col.ndim == 1 else col)

    def add(self, name, o=(0, 0, 0), var=0.0, seed=0):
        if not self.ms:
            return
        c = np.vstack(self.cs)
        if var > 0:
            c = np.clip(c * (1 + var * np.random.default_rng(seed).standard_normal((len(c), 1))), 0, 1)
        add(name, join(*self.ms).moved(o), c)


def figure(seed, robe, s=1.0, hat=None, robe_r=0.32):
    """A robed figure built on lowpoly-sets' person: a long robe cone over the legs, optional headwear."""
    m, c = LS.person(seed)
    h = np.random.default_rng(seed).uniform(0.92, 1.06)
    b = Bag()
    skin = np.array(LS.SKIN, float)
    c = np.asarray(c, float)
    is_skin = (np.abs(c[:, None, :] - skin[None]).sum(-1) < 1e-6).any(1)
    b.put(m, np.where(is_skin[:, None], c, np.array(robe)))
    b.put(cyl(robe_r, 0.20, 1.25 * h, 10, 0.0), robe)
    if hat == 'crown':
        b.put(cyl(0.12, 0.13, 0.10, 8, 1.66 * h), (0.85, 0.68, 0.20))
        for k in range(8):
            a = 2 * math.pi * k / 8
            b.put(cyl(0.025, 0.0, 0.07, 4, 1.76 * h).moved((0.12 * math.cos(a), 0.12 * math.sin(a), 0)), (0.85, 0.68, 0.20))
    elif hat == 'mitre':
        b.put(cyl(0.11, 0.03, 0.32, 6, 1.64 * h).scaled((1.0, 0.6, 1.0)), (0.92, 0.90, 0.84))
    elif hat == 'hood':
        b.put(uvsphere(8, 6, 0.15).scaled((1.0, 1.1, 1.05)).moved((0, 0.02, 1.58 * h)), robe)
    out = join(*b.ms).scaled((s, s, s))
    return out, np.vstack(b.cs)


def hall():
    o = L.HALL
    b = Bag()
    for i in range(8):
        for j in range(10):
            b.put(box(1.5, 1.5, 0.1, (-6 + 1.5 * i + 0.75, -7 + 1.5 * j + 0.75, -0.05)), (0.42, 0.40, 0.36) if (i + j) % 2 else (0.30, 0.28, 0.26))
    b.add('h_floor', o, 0.05, 1)
    w = Bag()
    w.put(box(12, 0.6, 9, (0, 8.0, 4.5)), STONE)
    for sx in (-1, 1):
        w.put(box(0.6, 16, 9, (sx * 6.3, 0, 4.5)), STONE)
        for y in (-4.0, 0.0, 4.0):
            w.put(cyl(0.45, 0.4, 7.5, 10, 0.0).moved((sx * 4.4, y, 0)), (0.58, 0.55, 0.50))
            w.put(box(1.1, 1.1, 0.4, (sx * 4.4, y, 7.6)), (0.58, 0.55, 0.50))
    w.put(box(12, 16, 0.5, (0, 0, 9.2)), (0.30, 0.22, 0.16))
    w.add('h_walls', o, 0.06, 2)
    d = Bag()
    d.put(box(6, 3.5, 0.6, (0, 6.0, 0.3)), (0.40, 0.20, 0.16))
    d.put(box(5, 3.0, 0.3, (0, 6.2, 0.75)), (0.35, 0.18, 0.14))
    for x in (-1.2, 1.2):
        d.put(box(1.1, 0.9, 0.55, (x, 6.4, 1.15)), (0.55, 0.40, 0.15))
        d.put(box(1.1, 0.2, 2.2, (x, 6.85, 1.9)), (0.55, 0.40, 0.15))
    d.add('h_dais', o)
    em, ec = figure(11, (0.55, 0.10, 0.12), 1.0, 'crown', 0.36)
    add('h_emperor', em.moved((-1.2, 6.2, 0.95)).moved(o), ec)
    pm, pc = figure(12, (0.90, 0.88, 0.82), 1.0, 'mitre', 0.36)
    add('h_pope', pm.moved((1.2, 6.2, 0.95)).moved(o), pc)
    bn = Bag()
    for k, x in enumerate((-3.2, 3.2, -5.4, 5.4)):
        bn.put(box(1.2, 0.05, 3.2, (x, 7.65 if abs(x) < 4 else 4.0, 5.0)) if abs(x) < 4 else box(0.05, 1.2, 3.2, (math.copysign(5.95, x), 2.0, 5.0)),
               (0.60, 0.10, 0.10) if k % 2 == 0 else (0.15, 0.20, 0.45))
    bn.add('h_banners', o)
    add('h_plaque', plane(2.8, 1.4, (0, 7.66, 4.7)).moved(o), (1, 1, 1))
    cs = Bag()
    for x in (-2.6, 2.6, -2.2, 2.2):
        cs.put(cyl(0.05, 0.05, 1.2, 6, 0.0).moved((x, 5.2 if abs(x) > 2.4 else 4.6, 0)), (0.30, 0.22, 0.12))
        cs.put(cyl(0.04, 0.04, 0.2, 6, 1.2).moved((x, 5.2 if abs(x) > 2.4 else 4.6, 0)), (0.92, 0.90, 0.82))
    cs.add('h_candles', o)


def court():
    o = L.COURT
    g = Bag()
    g.put(box(40, 40, 0.2, (0, 0, -0.1)), (0.50, 0.48, 0.44))
    for sx in (-1, 1):
        g.put(box(1.0, 40, 8, (sx * 12, 0, 4)), STONE)
    g.put(box(24, 1.0, 10, (0, 14, 5)), STONE)
    for x in np.arange(-9, 9.1, 3.0):
        g.put(box(2.0, 1.2, 4.0, (x, 13.5, 2.0)), (0.18, 0.16, 0.14))
    g.add('c_court', o, 0.06, 3)
    st = Bag()
    st.put(box(2.4, 2.4, 2.2, (0, 0, 1.1)), (0.60, 0.58, 0.54))
    st.put(box(2.8, 2.8, 0.3, (0, 0, 2.35)), (0.60, 0.58, 0.54))
    st.add('c_pedestal', o, 0.04, 4)
    km, kc = figure(21, (0.62, 0.60, 0.56), 1.7, 'crown', 0.40)
    kb = Bag()
    kb.put(km, np.tile([0.64, 0.62, 0.58], (len(kc), 1)))
    kb.put(box(0.08, 0.08, 1.4, (0.42, -0.28, 1.25)), (0.60, 0.58, 0.54))
    kb.put(uvsphere(8, 6, 0.13).moved((-0.45, -0.25, 1.75)), (0.60, 0.58, 0.54))
    kb.add('statue', o + np.array([0, 0, 2.5]), 0.05, 5)


def scriptorium():
    o = L.SCRIPT
    r = Bag()
    r.put(box(8, 8, 0.1, (0, 0, -0.05)), (0.36, 0.33, 0.29))
    r.put(box(8, 0.4, 4, (0, 3.2, 2)), STONE)
    r.put(box(0.4, 8, 4, (-3.2, 0, 2)), STONE)
    r.put(box(8, 8, 0.3, (0, 0, 4.0)), (0.28, 0.20, 0.14))
    r.add('s_room', o, 0.06, 6)
    add('s_window', box(0.9, 0.1, 1.4, (1.4, 3.0, 2.3)).moved(o), (1.0, 0.95, 0.80))
    dk = Bag()
    top = box(1.2, 0.8, 0.06, (0, 0, 0)).rotated(rotx(0.35))
    dk.put(top.moved((0, 1.6, 1.05)), (0.40, 0.25, 0.13))
    for sx in (-1, 1):
        dk.put(box(0.08, 0.08, 1.0, (sx * 0.5, 1.6, 0.5)), (0.35, 0.22, 0.12))
    dk.put(box(0.5, 0.5, 0.45, (0, 0.9, 0.225)), (0.35, 0.22, 0.12))
    for y in (-1.0, 0.0, 1.0):
        dk.put(box(0.4, 1.6, 0.05, (-2.8, y * 1.6 / 1.6 * 0.0 - 0.8, 0.8 + 0.7 * (y + 1))), (0.32, 0.20, 0.11))
    g = np.random.default_rng(8)
    for k in range(3):
        y0 = -1.6
        while y0 < 0.0:
            wdt = g.uniform(0.06, 0.12)
            dk.put(box(0.25, wdt - 0.01, g.uniform(0.25, 0.35), (-2.85, y0 + wdt / 2, 0.83 + 0.7 * k + 0.15)), tuple(np.array((0.45, 0.20, 0.12)) * g.uniform(0.6, 1.3)))
            y0 += wdt
    dk.add('s_desk', o)
    bm = plane(0.62, 0.44).rotated(rotx(-math.pi / 2 + 0.35)).moved((0, 1.6, 1.1))
    add('s_book', bm.moved(o), (1, 1, 1))
    add('s_candle', join(cyl(0.035, 0.035, 0.22, 8, 0.0), cyl(0.06, 0.06, 0.02, 8, 0.0)).moved((0.5, 1.45, 1.1)).moved(o), (0.92, 0.88, 0.75))
    add('s_flame', uvsphere(6, 5, 0.025).scaled((1.0, 1.0, 1.8)).moved((0.5, 1.45, 1.37)).moved(o), (1.0, 0.75, 0.35))
    mm, mc = figure(31, (0.34, 0.24, 0.16), 1.0, 'hood', 0.34)
    add('s_monk', mm.rotated(rotz(math.pi)).moved((0.0, 0.95, 0.0)).moved(o), mc)


def town():
    o = L.TOWN

    def zf(X, Y):
        return 0.04 * np.maximum(Y, 0.0) + 0.6 * KS.noise2(X, Y, 2)

    xs, ys = np.linspace(-200, 200, 50), np.linspace(-80, 300, 50)
    m, cols = KS.heightfield(xs, ys, zf, lambda X, Y, Z, nz: np.stack([0.10 + 0 * X, 0.12 + 0 * X, 0.10 + 0 * X], -1))
    add('t_ground', m.moved(o), cols)
    b = Bag()
    g = np.random.default_rng(5)
    for k in range(22):
        x, y = g.uniform(-45, 45), g.uniform(70, 110)
        w, d, hh = g.uniform(5, 8), g.uniform(5, 8), g.uniform(4, 8)
        z = float(zf(np.array(x), np.array(y))) - 0.5
        b.put(box(w, d, hh, (x, y, z + hh / 2)), (0.12, 0.11, 0.12))
        b.put(M(np.array([(-w / 2, -d / 2, hh), (w / 2, -d / 2, hh), (0, -d / 2, hh + 3), (-w / 2, d / 2, hh), (w / 2, d / 2, hh), (0, d / 2, hh + 3)]),
                [(0, 2, 1), (3, 4, 5), (0, 3, 5, 2), (1, 2, 5, 4)]).moved((x, y, z)), (0.09, 0.08, 0.09))
    z = float(zf(np.array(5.0), np.array(95.0)))
    b.put(box(6, 6, 22, (5, 95, z + 11)), (0.12, 0.11, 0.12))
    b.put(cyl(4.2, 0.2, 10, 4, z + 22).rotated(rotz(math.pi / 4)).moved((5, 95, 0)), (0.09, 0.08, 0.09))
    b.add('t_town', o)
    lw = [box(0.5, 0.2, 0.7, (g.uniform(-40, 40), g.uniform(66, 70), float(zf(np.array(0.0), np.array(68.0))) + g.uniform(1.5, 4.0))) for k in range(14)]
    add('t_windows', join(*lw).moved(o), (1.0, 0.75, 0.40))
    K.add_smooth_sky('t_sky', ((0.0, (0.05, 0.06, 0.10)), (0.25, (0.015, 0.02, 0.045)), (1.0, (0.004, 0.006, 0.016))), o, 2500)
    K.add_stars('t_stars', o, 2400, 2200, seed=21)


def pagoda():
    o = L.PAGODA
    gb = Bag()
    gb.put(box(200, 200, 0.2, (0, 0, -0.1)), (0.36, 0.33, 0.26))
    gb.put(box(16, 16, 1.2, (0, 40, 0.6)), (0.55, 0.52, 0.46))
    gb.add('p_ground', o, 0.05, 7)
    walls, roofs = Bag(), Bag()
    z = 1.2
    for k in range(7):
        s = 9.0 * (1 - 0.09 * k)
        hh = 4.2 if k == 0 else 2.6
        walls.put(box(s, s, hh, (0, 40, z + hh / 2)), (0.62, 0.18, 0.12) if k % 2 == 0 else (0.70, 0.62, 0.50))
        z += hh
        rr = s * 0.95
        roofs.put(cyl(rr, rr * 0.55, 1.1, 4, z).rotated(rotz(math.pi / 4)).moved((0, 40, 0)), (0.14, 0.13, 0.13))
        for sx in (-1, 1):
            for sy in (-1, 1):
                roofs.put(cyl(0.18, 0.04, 0.9, 4, 0).rotated(roty(0.9 * sx) @ rotx(-0.9 * sy)).moved((sx * rr * 0.7, 40 + sy * rr * 0.7, z + 0.1)), (0.14, 0.13, 0.13))
        z += 1.1
    roofs.put(cyl(0.25, 0.05, 5.0, 6, z).moved((0, 40, 0)), (0.75, 0.60, 0.25))
    walls.add('p_walls', o, 0.04, 8)
    roofs.add('p_roofs', o)
    gt = Bag()
    for sx in (-1, 1):
        gt.put(cyl(0.35, 0.35, 7.0, 8, 0.0).moved((sx * 4.0, 14, 0)), (0.65, 0.15, 0.10))
    gt.put(box(11, 1.0, 0.8, (0, 14, 7.2)), (0.65, 0.15, 0.10))
    gt.put(cyl(7.0, 5.0, 1.0, 4, 7.6).rotated(rotz(math.pi / 4)).scaled((1.0, 0.25, 1.0)).moved((0, 14, 0)), (0.14, 0.13, 0.13))
    gt.add('p_gate', o)
    trees = [KS.conifer(s, 9.0, 5, green=(0.10, 0.16, 0.08)) for s in range(3)]
    g = np.random.default_rng(3)
    pts = [(g.uniform(-70, 70), g.uniform(30, 90), -0.2, g.uniform(0, 6), g.uniform(0.7, 1.3)) for k in range(50)]
    pts = [p for p in pts if abs(p[0]) > 14 or p[1] > 60]
    fm, fc = KS.scatter(trees, pts)
    add('p_trees', fm.moved(o), fc)
    K.add_glow_sky('p_sky', ((0.0, (0.95, 0.62, 0.36)), (0.1, (0.70, 0.45, 0.42)), (0.4, (0.28, 0.24, 0.40)), (1.0, (0.08, 0.10, 0.22))),
                   o, 2500, (0.5, 1.0, 0.08), (1.0, 0.60, 0.30), 8.0)


def stump():
    o = L.STUMP

    def zf(X, Y):
        return 0.4 * KS.noise2(X, Y, 9)

    xs, ys = np.linspace(-80, 80, 46), np.linspace(-80, 80, 46)
    m, cols = KS.heightfield(xs, ys, zf, lambda X, Y, Z, nz: np.stack([0.24 + 0 * X, 0.34 + 0 * X, 0.14 + 0 * X], -1) * (0.7 + 0.3 * nz)[:, None])
    add('r_ground', m.moved(o), cols)
    z0 = float(zf(np.array(0.0), np.array(0.0)))
    add('r_bark', cyl(1.15, 1.0, 0.85, 20, -0.15, caps=False).moved((0, 0, z0)).moved(o), (0.30, 0.20, 0.12))
    add('r_top', plane(2.0, 2.0).rotated(rotx(-math.pi / 2)).moved((0, 0, z0 + 0.70)).moved(o), (1, 1, 1))
    lg = Bag()
    for k, (x, y, a) in enumerate(((3.0, 1.5, 0.3), (2.6, 3.4, -0.2), (-3.2, 2.2, 1.2))):
        lg.put(cyl(0.45, 0.42, 4.0, 10, -2.0).rotated(rotx(math.pi / 2)).rotated(rotz(a)).moved((x, y, z0 + 0.4)), (0.30, 0.20, 0.12))
    lg.add('r_logs', o)
    trees = [KS.conifer(s, 12.0, 6) for s in range(4)]
    g = np.random.default_rng(13)
    pts = []
    for k in range(90):
        x, y = g.uniform(-75, 75), g.uniform(-75, 75)
        if math.hypot(x, y) < 14:
            continue
        pts.append((x, y, float(zf(np.array(x), np.array(y))) - 0.2, g.uniform(0, 6), g.uniform(0.7, 1.3)))
    fm, fc = KS.scatter(trees, pts)
    add('r_trees', fm.moved(o), fc)
    K.add_smooth_sky('r_sky', ((0.0, (0.75, 0.80, 0.84)), (0.25, (0.50, 0.64, 0.82)), (1.0, (0.28, 0.45, 0.72))), o, 1500)


def build():
    K.room(L, TEX)
    K.fx()
    hall()
    court()
    scriptorium()
    town()
    pagoda()
    stump()
