"""The sets of The Dancing Plague: the conspiracy room (../conspiracy-kit), and
  Strasbourg, 1518: a cobbled street of half-timbered houses (jettied upper floors, timber frames, steep gables), the square
    with a well, torches and the musicians' stage, and the cathedral's tower and spire beyond;
  dancers: eight townspeople in 1518 colours (some in dresses and headscarves), each with arms down and arms up, plus the woman
    who started it, and three musicians (drum, pipe, fiddle);
  the hillside shrine: a small stone chapel with candles at its door, rocks, pines.
The dancers are drawn per frame from their local origins. Run build_all.py to build these and the man into build/assets.npz."""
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
PLASTER = [(0.86, 0.80, 0.66), (0.80, 0.64, 0.50), (0.85, 0.72, 0.70), (0.76, 0.76, 0.68), (0.88, 0.84, 0.72), (0.74, 0.70, 0.55)]
TIMBER, ROOF, DARK = (0.24, 0.14, 0.08), (0.42, 0.16, 0.10), (0.05, 0.05, 0.06)
CLOTH = [(0.50, 0.16, 0.10), (0.24, 0.32, 0.16), (0.38, 0.28, 0.18), (0.62, 0.54, 0.36), (0.22, 0.24, 0.38), (0.55, 0.48, 0.40)]
HOSE = [(0.25, 0.20, 0.14), (0.18, 0.16, 0.14), (0.35, 0.30, 0.22)]


class Bag:
    """Collects meshes with one colour per mesh (or per triangle), then adds them as one part."""
    def __init__(self):
        self.ms, self.cs = [], []

    def put(self, m, col):
        n = len(m.tris()[0])
        col = np.asarray(col, float)
        self.ms.append(m); self.cs.append(np.tile(col, (n, 1)) if col.ndim == 1 else col)

    def add(self, name, o=(0, 0, 0)):
        if self.ms:
            add(name, join(*self.ms).moved(o), np.vstack(self.cs))


def house(bags, w, d, h1, h2, rh, seed):
    """A half-timbered house facing -Y, its front at y = -d/2, centred on x = 0. Puts its pieces in bags
    (plaster, timber, roof, dark) in local coordinates and returns nothing; the caller moves the bags' new meshes."""
    g = np.random.default_rng(seed)
    pc = np.array(PLASTER[seed % len(PLASTER)]) * g.uniform(0.92, 1.05)
    out = {k: [] for k in ('plaster', 'timber', 'roof', 'dark')}
    out['plaster'].append((box(w, d, h1, (0, 0, h1 / 2)), pc))
    out['plaster'].append((box(w, d + 0.6, h2, (0, -0.3, h1 + h2 / 2)), pc))
    zt = h1 + h2
    yf = -d / 2 - 0.6
    gable = M(np.array([(-w / 2, yf + 0.02, zt), (w / 2, yf + 0.02, zt), (0, yf + 0.02, zt + rh),
                        (-w / 2, d / 2, zt), (w / 2, d / 2, zt), (0, d / 2, zt + rh)]), [(0, 2, 1), (3, 4, 5)])
    out['plaster'].append((gable, pc))
    ov = 0.35
    roof = M(np.array([(-w / 2 - ov, yf - ov, zt - 0.25), (0, yf - ov, zt + rh), (0, d / 2 + ov, zt + rh), (-w / 2 - ov, d / 2 + ov, zt - 0.25),
                       (w / 2 + ov, yf - ov, zt - 0.25), (w / 2 + ov, d / 2 + ov, zt - 0.25)]), [(0, 1, 2, 3), (4, 5, 2, 1)])
    out['roof'].append((join(roof, M(roof.v + [0, 0, -0.12], [f[::-1] for f in roof.f])), np.array(ROOF) * g.uniform(0.8, 1.15)))
    yfr = yf - 0.03
    for z in (h1 + 0.05, zt - 0.08):
        out['timber'].append((box(w, 0.08, 0.18, (0, yfr, z)), TIMBER))
    nposts = 4 if w > 7 else 3
    xs = np.linspace(-w / 2 + 0.1, w / 2 - 0.1, nposts + 1)
    for x in xs:
        out['timber'].append((box(0.18, 0.08, h2, (x, yfr, h1 + h2 / 2)), TIMBER))
    for k in range(nposts):
        if k % 2 == 0:
            out['timber'].append((tube(np.array([(xs[k], yfr, h1 + 0.1), (xs[k + 1], yfr, zt - 0.1)]), 0.06, 4), TIMBER))
        else:
            out['timber'].append((tube(np.array([(xs[k], yfr, zt - 0.1), (xs[k + 1], yfr, h1 + 0.1)]), 0.06, 4), TIMBER))
        out['dark'].append((box(0.7, 0.06, 0.9, ((xs[k] + xs[k + 1]) / 2, yfr - 0.01, h1 + h2 * 0.55)), DARK))
    out['timber'].append((box(0.16, 0.08, rh, (0, yfr + 0.01, zt + rh / 2)), TIMBER))
    out['dark'].append((box(0.5, 0.06, 0.6, (0, yfr - 0.01, zt + rh * 0.35)), DARK))
    out['dark'].append((box(1.1, 0.06, 2.1, (-w * 0.25, -d / 2 - 0.02, 1.05)), (0.20, 0.12, 0.07)))
    out['dark'].append((box(0.9, 0.06, 1.0, (w * 0.22, -d / 2 - 0.02, 1.6)), DARK))
    return out


def place_house(bags, out, yaw, pos):
    R = rotz(yaw)
    for k, lst in out.items():
        for m, col in lst:
            bags[k].put(m.rotated(R).moved(pos), col)


def city():
    o = L.CITY
    bags = {k: Bag() for k in ('plaster', 'timber', 'roof', 'dark')}
    g = np.random.default_rng(1)
    seed = 0
    for side in (-1, 1):                                   # the street: two rows of houses along Y, fronts at x = +-3.6
        y = -70.0
        while y < 36.0:
            w = g.uniform(6.0, 8.5); d = g.uniform(8.0, 10.0)
            h1, h2, rh = g.uniform(3.0, 3.6), g.uniform(2.8, 3.4), g.uniform(4.0, 6.0)
            out = house(bags, w, d, h1, h2, rh, seed); seed += 1
            place_house(bags, out, -side * math.pi / 2, (side * (3.6 + d / 2 + 0.6), y + w / 2, 0))
            y += w + 0.05
    for side in (-1, 1):                                   # the square's sides
        y = 40.0
        while y < 96.0:
            w = g.uniform(7.0, 9.0); d = 10.0
            out = house(bags, w, d, g.uniform(3.2, 3.8), g.uniform(3.0, 3.6), g.uniform(5.0, 7.0), seed); seed += 1
            place_house(bags, out, -side * math.pi / 2, (side * (28.0 + d / 2), y + w / 2, 0))
            y += w + 0.05
    for x0 in (-28.0, 8.0):                                # the back of the square, leaving a gap towards the cathedral
        x = x0
        while x < x0 + 20.0:
            w = g.uniform(6.5, 8.5)
            out = house(bags, w, 10.0, 3.4, 3.2, g.uniform(5.0, 7.0), seed); seed += 1
            place_house(bags, out, 0.0, (x + w / 2, 106.0, 0))
            x += w + 0.05
    for k, b in bags.items():
        b.add(f'c_{k}', o)
    xs, ys = np.arange(-34.0, 34.1, 1.6), np.arange(-74.0, 112.1, 1.6)
    m, cols = KS.heightfield(xs, ys, lambda X, Y: 0.02 * np.sin(X * 3.1) * np.sin(Y * 2.7),
                             lambda X, Y, Z, nz: np.clip(np.stack([0.42 + 0.0 * X, 0.39 + 0.0 * X, 0.34 + 0.0 * X], -1)
                                                         * (0.8 + 0.25 * np.random.default_rng(3).random((len(X), 1))), 0, 1))
    add('c_ground', m.moved(o), cols)
    # the cathedral beyond the square: nave, the north tower and its spire
    cb = Bag()
    stone = (0.64, 0.44, 0.40)
    cb.put(box(30, 50, 30, (8, 175, 15)), stone)
    cb.put(M(np.array([(-7, 150, 30), (23, 150, 30), (8, 150, 44), (-7, 200, 30), (23, 200, 30), (8, 200, 44)]), [(0, 2, 1), (3, 4, 5), (0, 3, 5, 2), (1, 2, 5, 4)]),
           (0.40, 0.22, 0.18))
    cb.put(box(16, 16, 66, (-12, 158, 33)), stone)
    cb.put(cyl(7.0, 4.5, 22, 8, 66).moved((-12, 158, 0)), stone)
    cb.put(cyl(4.5, 0.4, 26, 8, 88).moved((-12, 158, 0)), stone)
    for x in np.arange(-19, -4.9, 2.3):
        cb.put(box(0.6, 0.6, 64, (x, 149.9, 33)), (0.56, 0.38, 0.35))
    cb.put(cyl(5.0, 5.0, 0.4, 16, 0).rotated(rotx(math.pi / 2)).moved((8, 149.8, 22)), (0.25, 0.14, 0.14))
    cb.add('c_cathedral', o)
    wb = Bag()
    wb.put(cyl(1.3, 1.3, 0.9, 12, 0.0, caps=False), (0.50, 0.48, 0.44))
    wb.put(cyl(1.1, 1.1, 0.1, 12, 0.6), (0.06, 0.07, 0.09))
    for sx in (-1, 1):
        wb.put(box(0.15, 0.15, 2.6, (sx * 1.1, 0, 1.3)), TIMBER)
    wb.put(M(np.array([(-1.6, -1.2, 2.5), (1.6, -1.2, 2.5), (0, -1.2, 3.3), (-1.6, 1.2, 2.5), (1.6, 1.2, 2.5), (0, 1.2, 3.3)]),
             [(0, 2, 1), (3, 4, 5), (0, 3, 5, 2), (1, 2, 5, 4)]), ROOF)
    wb.add('c_well', L.SQUARE + np.array([-8.0, -4.0, 0.0]))
    tb, fl = Bag(), Bag()
    for x, y in TORCHES:
        tb.put(cyl(0.08, 0.06, 2.6, 6, 0.0).moved((x, y, 0)), TIMBER)
        fl.put(cyl(0.16, 0.0, 0.45, 6, 2.6).moved((x, y, 0)), (1.0, 0.6, 0.2))
    tb.add('c_torches', L.SQUARE)
    fl.add('c_flames', L.SQUARE)
    sb = Bag()
    wood = (0.45, 0.30, 0.16)
    sb.put(box(10, 5, 1.2, (0, 0, 0.6)), wood)
    for sx in (-1, 1):
        for sy in (-1, 1):
            sb.put(box(0.2, 0.2, 4.0, (sx * 4.8, sy * 2.3, 3.2)), TIMBER)
    sb.put(box(10.6, 5.6, 0.12, (0, 0, 5.2)), (0.62, 0.16, 0.12))
    for k in range(4):
        sb.put(box(2.0, 0.5, 0.3, (0, -2.75 - 0.5 * k, 0.9 - 0.3 * k)), wood)
    sb.add('c_stage', L.STAGE)


TORCHES = [(-22.0, -18.0), (22.0, -18.0), (-22.0, 14.0), (22.0, 14.0), (-10.0, 26.0), (10.0, 26.0), (-26.0, -2.0), (26.0, -2.0)]


# ------------------------------------------------------------------ people
def recolour(seed, cols, dress=None):
    skin = np.array(LS.SKIN, float); hose = np.array(LS.PANTS, float)
    cols = np.asarray(cols, float)
    is_skin = (np.abs(cols[:, None, :] - skin[None]).sum(-1) < 1e-6).any(1)
    is_hose = (np.abs(cols[:, None, :] - hose[None]).sum(-1) < 1e-6).any(1)
    g = np.random.default_rng(seed)
    shirt = np.array(CLOTH[g.integers(len(CLOTH))]) if dress is None else np.array(dress)
    pants = np.array(HOSE[g.integers(len(HOSE))])
    return np.where(is_skin[:, None], cols, np.where(is_hose[:, None], pants, shirt)), shirt


def townsperson(seed, arms_up, woman=False, dress=None):
    m, c = LS.person(seed, arms_up)
    h = np.random.default_rng(seed).uniform(0.92, 1.06)
    cols, shirt = recolour(seed + 1000, c, dress)
    parts, cs = [m], [cols]
    if woman:
        sk = cyl(0.30, 0.18, 0.86 * h, 9, 0.0)
        parts.append(sk); cs.append(np.tile(shirt * 0.9, (len(sk.tris()[0]), 1)))
        hs = uvsphere(8, 5, 0.125).scaled((1.0, 1.05, 0.9)).moved((0, 0.01, 1.60 * h))
        parts.append(hs); cs.append(np.tile([0.90, 0.88, 0.82], (len(hs.tris()[0]), 1)))
    else:
        cap = cyl(0.12, 0.10, 0.07, 8, 1.62 * h)
        parts.append(cap); cs.append(np.tile(np.array(CLOTH[seed % len(CLOTH)]) * 0.7, (len(cap.tris()[0]), 1)))
    return join(*parts), np.vstack(cs)


NDANCERS = 8


def people():
    for k in range(NDANCERS):
        woman = k % 3 == 0
        for up in (False, True):
            m, c = townsperson(100 + k, up, woman)
            add(f"{'up' if up else 'dn'}{k}", m, c)
    for up in (False, True):
        m, c = townsperson(77, up, True, dress=(0.60, 0.12, 0.10))
        add(f"woman_{'up' if up else 'dn'}", m, c)
    # musicians on the stage: a drummer, a piper and a fiddler
    for k, kind in enumerate(('drum', 'pipe', 'fiddle')):
        m, c = townsperson(200 + k, False)
        extra = Bag()
        if kind == 'drum':
            extra.put(cyl(0.24, 0.24, 0.34, 12, 0.0).rotated(rotx(math.pi / 2)).moved((0, -0.32, 0.95)), (0.60, 0.42, 0.22))
            extra.put(tube(np.array([(-0.15, -0.35, 1.3), (-0.05, -0.45, 1.05)]), 0.012, 4), (0.8, 0.75, 0.6))
        elif kind == 'pipe':
            extra.put(tube(np.array([(0.0, -0.10, 1.52), (0.02, -0.45, 1.30)]), 0.02, 5), (0.55, 0.40, 0.22))
        else:
            extra.put(box(0.10, 0.36, 0.05, (0.12, -0.25, 1.40)).rotated(rotx(-0.4), about=(0.12, -0.25, 1.40)), (0.45, 0.22, 0.10))
            extra.put(tube(np.array([(-0.20, -0.30, 1.25), (0.25, -0.40, 1.45)]), 0.008, 4), (0.75, 0.70, 0.6))
        extra.ms.insert(0, m); extra.cs.insert(0, c)
        extra.add(f'mus{k}')


# ------------------------------------------------------------------ the shrine
def shrine():
    o = L.SHRINE

    def zf(X, Y):
        return 0.10 * np.maximum(Y + 10.0, 0.0) + 1.2 * KS.noise2(X, Y, 4)

    xs, ys = np.linspace(-90, 90, 46), np.linspace(-60, 120, 46)
    m, cols = KS.heightfield(xs, ys, zf, lambda X, Y, Z, nz: np.stack([0.28 + 0 * X, 0.30 + 0 * X, 0.18 + 0 * X], -1) * (0.6 + 0.4 * nz)[:, None])
    add('s_ground', m.moved(o), cols)
    cz = float(zf(np.array(0.0), np.array(30.0)))
    cb = Bag()
    stone = (0.55, 0.52, 0.46)
    cb.put(box(6.0, 8.0, 4.2, (0, 30, cz + 2.1)), stone)
    cb.put(M(np.array([(-3.4, 25.6, cz + 4.2), (3.4, 25.6, cz + 4.2), (0, 25.6, cz + 7.0), (-3.4, 34.4, cz + 4.2), (3.4, 34.4, cz + 4.2),
                       (0, 34.4, cz + 7.0)]), [(0, 2, 1), (3, 4, 5), (0, 3, 5, 2), (1, 2, 5, 4)]), (0.30, 0.20, 0.16))
    cb.put(box(1.5, 1.5, 3.0, (0, 33.0, cz + 7.2)), stone)
    cb.put(box(0.15, 0.15, 1.2, (0, 25.5, cz + 7.6)), (0.25, 0.22, 0.2))
    cb.put(box(0.7, 0.15, 0.15, (0, 25.5, cz + 7.85)), (0.25, 0.22, 0.2))
    cb.add('s_chapel', o)
    add('s_door', box(1.4, 0.1, 2.3, (0, 25.95, cz + 1.15)).moved(o), (0.03, 0.025, 0.02))
    add('s_candles', join(*[cyl(0.04, 0.04, 0.25 + 0.05 * (k % 3), 6, 0.0).moved((-1.6 + 0.35 * k + (1.4 if k > 3 else 0), 25.6, cz))
                            for k in range(8)]).moved(o), (0.95, 0.92, 0.82))
    rocks = [jitter(uvsphere(6, 4, 1.0), 0.25, k).scaled((1.4, 1.1, 0.8)).moved((x, y, float(zf(np.array(x), np.array(y))) + 0.2))
             for k, (x, y) in enumerate(((-7, 22), (6, 18), (-10, 36), (9, 40), (-4, 12), (12, 28)))]
    tinted_add('s_rocks', join(*rocks).moved(o), (0.45, 0.43, 0.40))
    trees = [KS.conifer(s, 10.0, 5) for s in range(4)]
    g = np.random.default_rng(6)
    pts = []
    for k in range(70):
        x, y = g.uniform(-80, 80), g.uniform(10, 110)
        if abs(x) < 12 and y < 50:
            continue
        pts.append((x, y, float(zf(np.array(x), np.array(y))) - 0.2, g.uniform(0, 6.3), g.uniform(0.7, 1.3)))
    fm, fc = KS.scatter(trees, pts)
    add('s_trees', fm.moved(o), fc)
    K.add_glow_sky('s_sky', ((0.0, (0.85, 0.55, 0.35)), (0.12, (0.55, 0.40, 0.45)), (0.4, (0.20, 0.22, 0.38)), (1.0, (0.06, 0.08, 0.18))),
                   o, 1500, (0.3, 1.0, 0.08), (1.0, 0.6, 0.3), 8.0)


def tinted_add(name, m, col, var=0.1, seed=0):
    tri, _ = m.tris()
    g = np.random.default_rng(seed)
    add(name, m, np.clip(np.asarray(col, float) * (1 + var * g.standard_normal((len(tri), 1))), 0, 1))


def skies():
    o = L.CITY
    K.add_glow_sky('sky_day', ((0.0, (0.90, 0.86, 0.72)), (0.2, (0.62, 0.72, 0.85)), (1.0, (0.30, 0.48, 0.78))), o, 2500,
                   (0.4, -0.5, 0.75), (1.0, 0.92, 0.70), 14.0)
    K.add_glow_sky('sky_dusk', ((0.0, (0.95, 0.55, 0.30)), (0.12, (0.62, 0.36, 0.38)), (0.4, (0.22, 0.20, 0.36)), (1.0, (0.06, 0.07, 0.16))),
                   o, 2500, (-0.2, 1.0, 0.06), (1.0, 0.55, 0.25), 8.0)
    K.add_smooth_sky('sky_night', ((0.0, (0.05, 0.05, 0.09)), (0.25, (0.015, 0.02, 0.045)), (1.0, (0.004, 0.006, 0.016))), o, 2500)
    K.add_stars('stars', o, 2400, 1600, seed=14)


def build():
    K.room(L, TEX)
    K.fx()
    city()
    people()
    shrine()
    skies()
