"""The sets of The Philadelphia Experiment: the conspiracy room (../conspiracy-kit), and
  a destroyer escort (haze grey, red below the waterline, hull number 173, a few deck lights), with its degaussing coils
    and the loops of its magnetic field;
  a navy dock (quay, warehouses, a portal crane, lamp posts, bollards, a far shore with lights), drawn at Philadelphia by
    night and at Norfolk at dawn;
  the ship's deck at night: deck plates and rivets, a bulkhead with a door and a work lamp, a gun mount, the rail, a sailor
    standing by the door and a sailor stuck waist-deep in the steel;
  the open sea: a day sky, the sea surface seen from below, and a moored magnetic mine.
The sea is a dynamic mesh made per frame in shots.py. Run build_all.py to build these and the man into build/assets.npz."""
import paths  # noqa: F401  (../conspiracy-kit on sys.path)
import math
import os
import numpy as np
from meshkit import M, join, rotx, roty, rotz, box, plane, cyl, uvsphere, tube, jitter, add
import kit_build as K
import kit_vehicles as V
import sets as LS
import layout as L

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(HERE, 'build', 'tex')
SL = L.SHIP_L
BEAM, DEPTH = SL * 0.115, SL * 0.07
DRAFT = DEPTH * 0.40


def split_faces(m, keep):
    return M(m.v.copy(), [f for f in m.f if keep(m.v[list(f)].mean(0))])


def side_x(hull_m, y, z):
    """The largest |x| where the line {y, z} crosses the hull's triangles, or None."""
    tri, _ = hull_m.tris()
    P = hull_m.v[tri]
    A, B, C = P[:, 0], P[:, 1], P[:, 2]
    v0, v1 = (B - A)[:, 1:], (C - A)[:, 1:]
    v2 = np.array([y, z]) - A[:, 1:]
    den = v0[:, 0] * v1[:, 1] - v1[:, 0] * v0[:, 1]
    ok = np.abs(den) > 1e-9
    den = np.where(ok, den, 1.0)
    a = (v2[:, 0] * v1[:, 1] - v1[:, 0] * v2[:, 1]) / den
    b = (v0[:, 0] * v2[:, 1] - v2[:, 0] * v0[:, 1]) / den
    ins = ok & (a >= -1e-6) & (b >= -1e-6) & (a + b <= 1 + 1e-6)
    if not ins.any():
        return None
    x = A[:, 0] + a * (B - A)[:, 0] + b * (C - A)[:, 0]
    return float(np.abs(x[ins]).max())


def tinted(name, m, col, var=0.08, seed=0):
    tri, _ = m.tris()
    g = np.random.default_rng(seed)
    add(name, m, np.clip(np.asarray(col, float) * (1 + var * g.standard_normal((len(tri), 1))), 0, 1))


def gable(w, d, h, rh, c):
    """A shed: a box w x d x h with a pitched roof rh high, centred at c on the ground."""
    x, y, z = c
    roof = M(np.array([(-w / 2, -d / 2, h), (w / 2, -d / 2, h), (0, -d / 2, h + rh), (-w / 2, d / 2, h), (w / 2, d / 2, h), (0, d / 2, h + rh)]),
             [(0, 2, 1), (3, 4, 5), (0, 3, 5, 2), (1, 2, 5, 4)])
    return join(box(w, d, h, (0, 0, h / 2)), roof).moved((x, y, z))


# ------------------------------------------------------------------ the ship
def ship():
    wp = V.warship(SL)
    h = wp['hull']
    wl = DRAFT + 0.1
    add('de_hull', split_faces(h, lambda c: c[2] >= wl), (0.40, 0.43, 0.46))
    add('de_red', split_faces(h, lambda c: c[2] < wl), (0.36, 0.10, 0.08))
    for k, col in (('sup', (0.46, 0.49, 0.52)), ('funnel', (0.38, 0.40, 0.42)), ('mast', (0.30, 0.31, 0.32)), ('guns', (0.33, 0.35, 0.37))):
        add(f'de_{k}', wp[k], col)
    y, z = -SL * 0.36, DEPTH * 0.72
    x = side_x(h, y, z) or BEAM * 0.4
    add('de_173', join(plane(3.2, 1.6).rotated(rotz(math.pi / 2)).moved((x + 0.04, y, z)),
                       plane(3.2, 1.6).rotated(rotz(-math.pi / 2)).moved((-x - 0.04, y, z))), (1, 1, 1))
    lights = [box(0.25, 0.25, 0.25, (sx * BEAM * 0.24, yy, DEPTH * 1.55)) for sx in (-1, 1) for yy in (-SL * 0.12, -SL * 0.02)]
    lights += [box(0.3, 0.3, 0.3, (0, -SL * 0.10, DEPTH * 2.6)), box(0.2, 0.2, 0.2, (0, SL * 0.45, DEPTH * 1.2))]
    add('de_lights', join(*lights), (1.0, 0.85, 0.6))
    # degaussing coils: two loops around the hull
    loops = []
    for zz in (DEPTH * 0.55, DEPTH * 0.78):
        side = []
        for yy in np.linspace(-SL * 0.44, SL * 0.44, 40):
            xx = side_x(h, yy, zz)
            if xx is not None:
                side.append((xx + 0.12, yy, zz))
        pts = side + [(-p[0], p[1], p[2]) for p in side[::-1]] + [side[0]]
        loops.append(tube(np.array(pts), 0.16, 4))
    add('de_coil', join(*loops), (1.0, 0.55, 0.15))
    # the magnetic field: dipole loops along the ship's axis, r = R sin^2(theta)
    fl = []
    for R in (24.0, 36.0, 50.0):
        for phi in np.linspace(0, 2 * math.pi, 8, endpoint=False):
            th = np.linspace(0.10 * math.pi, 0.90 * math.pi, 28)
            r = R * np.sin(th) ** 2
            pts = np.stack([r * np.sin(th) * math.cos(phi), r * np.cos(th), r * np.sin(th) * math.sin(phi) + DRAFT], 1)
            fl.append(tube(pts, 0.22, 4, caps=False))
    add('field', join(*fl), (0.3, 0.65, 1.0))


# ------------------------------------------------------------------ the dock (local; drawn at DOCK and at NORF)
def dock():
    q = [box(53, 320, 6, (33.5, 0, -1.0))]
    q.append(gable(24, 60, 12, 5, (44, -40, 2)))
    q.append(gable(24, 50, 10, 4, (44, 32, 2)))
    q.append(gable(20, 40, 14, 5, (46, 100, 2)))
    add('d_quay', join(*q), (0.32, 0.30, 0.28))
    cr = []
    for lx in (11.0, 17.0):
        for ly in (-15.0, -9.0):
            cr.append(box(0.8, 0.8, 18, (lx, ly, 11)))
    cr += [box(8, 8, 2.2, (14, -12, 21)), box(4, 4, 4, (14, -12, 24)), tube([(13, -12, 25), (-6, -18, 33)], 0.5, 4),
           tube([(-6, -18, 33), (-6, -18, 22)], 0.06, 4), box(1.2, 1.2, 1.2, (-6, -18, 21.5))]
    add('d_crane', join(*cr), (0.55, 0.40, 0.16))
    posts, heads, bol = [], [], []
    for y in np.arange(-140, 150, 18):
        posts.append(cyl(0.18, 0.14, 7.5, 6, 2.0).moved((9.5, y, 0)))
        heads.append(box(0.7, 0.7, 0.5, (9.5, y, 9.7)))
    for y in np.arange(-60, 70, 10):
        bol.append(cyl(0.35, 0.3, 0.7, 8, 2.0).moved((7.9, y, 0)))
    add('d_posts', join(*posts, *bol), (0.12, 0.12, 0.12))
    add('d_lamps', join(*heads), (1.0, 0.85, 0.55))
    g = np.random.default_rng(4)
    shore, sl = [box(60, 2400, 5, (-520, 0, 0.5))], []
    for k in range(40):
        y = g.uniform(-1100, 1100)
        hh = g.uniform(6, 30)
        shore.append(box(g.uniform(15, 40), g.uniform(20, 60), hh, (-515, y, hh / 2 + 3)))
        for j in range(int(g.integers(1, 4))):
            sl.append(box(1.5, 1.5, 1.5, (-494, y + g.uniform(-10, 10), g.uniform(4, hh + 2))))
    add('d_shore', join(*shore), (0.10, 0.10, 0.11))
    add('d_shorelights', join(*sl), (1.0, 0.8, 0.5))


# ------------------------------------------------------------------ the deck at night
def sailor(seed, arms_up=False):
    m, cols = LS.person(seed, arms_up)
    h = np.random.default_rng(seed).uniform(0.92, 1.06)
    skin = np.array(LS.SKIN, float)
    cols = np.asarray(cols, float)
    is_skin = (np.abs(cols[:, None, :] - skin[None]).sum(-1) < 1e-6).any(1)
    cols = np.where(is_skin[:, None], cols, np.array([0.10, 0.13, 0.22]))
    cap = cyl(0.10, 0.115, 0.06, 8, 1.56 * h + 0.07)
    capc = np.tile([0.88, 0.88, 0.86], (len(cap.tris()[0]), 1))
    return join(m, cap), np.vstack([cols, capc])


def deck():
    o = L.DECK
    add('dk_plate', box(18, 12, 0.3, (0, 0, -0.15)).moved(o), (0.30, 0.32, 0.34))
    rv = [box(0.05, 0.05, 0.02, (x, y, 0.01)) for x in np.arange(-8.5, 8.6, 1.5) for y in (-4.5, -1.5, 1.5)]
    rv += [box(17.8, 0.04, 0.015, (0, y, 0.008)) for y in (-3.0, 0.0, 3.0)]
    add('dk_rivets', join(*rv).moved(o), (0.22, 0.23, 0.25))
    bh = [box(18, 0.4, 3.2, (0, 4.2, 1.6)), box(18, 6, 0.3, (0, 7.0, 3.3))]
    add('dk_bulkhead', join(*bh).moved(o), (0.42, 0.45, 0.48))
    add('dk_door', join(box(1.0, 0.1, 1.9, (-2.0, 3.98, 0.95)), box(0.12, 0.12, 0.12, (-1.6, 3.9, 1.0))).moved(o), (0.18, 0.19, 0.2))
    add('dk_ports', join(*[cyl(0.18, 0.18, 0.06, 10, 0).rotated(rotx(math.pi / 2)).moved((x, 3.98, 2.1)) for x in (1.0, 3.0, 5.0, -5.0)]).moved(o),
        (0.9, 0.8, 0.55))
    add('dk_lamp', join(box(0.3, 0.3, 0.35, (0.0, 3.85, 2.75)), box(0.06, 0.4, 0.06, (0.0, 4.0, 2.95))).moved(o), (1.0, 0.85, 0.55))
    rail = []
    for x in np.arange(-8.5, 8.6, 1.7):
        rail.append(box(0.06, 0.06, 1.0, (x, -5.8, 0.5)))
    for zz in (0.5, 1.0):
        rail.append(box(17.2, 0.05, 0.05, (0, -5.8, zz)))
    add('dk_rail', join(*rail).moved(o), (0.35, 0.37, 0.4))
    gun = join(cyl(1.1, 1.0, 0.8, 10, 0.0), box(1.4, 1.2, 0.9, (0, 0, 1.2)), box(0.18, 3.4, 0.18, (0, -2.1, 1.3))).moved((5.5, -1.0, 0))
    add('dk_gun', gun.moved(o), (0.36, 0.38, 0.40))
    m, c = sailor(3, True)
    stuck = m.rotated(rotx(math.radians(8)) @ rotz(math.radians(-25))).moved((-1.0, -1.2, -0.92))
    add('dk_stuck', stuck.moved(o), c)
    m2, c2 = sailor(7, False)
    add('dk_sailor', m2.rotated(rotz(math.radians(160))).moved((-3.2, 2.9, 0.0)).moved(o), c2)
    K.add_smooth_sky('deck_sky', ((0.0, (0.03, 0.05, 0.06)), (0.3, (0.012, 0.018, 0.03)), (1.0, (0.004, 0.006, 0.015))), o, 1500)
    K.add_stars('deck_stars', o, 1450, 1200, seed=12)


# ------------------------------------------------------------------ the open sea and below it
def open_sea():
    o = L.OPEN
    add('surf', box(1600, 1600, 0.05, (0, 0, 0)).moved(o), (0.30, 0.55, 0.60))
    add('mine', V.mine().scaled((1.3, 1.3, 1.3)).moved((16, -14, -9)).moved(o), (0.14, 0.13, 0.12))
    add('chain', tube([(16, -14, -9.8), (16.4, -14, -60)], 0.07, 4).moved(o), (0.10, 0.10, 0.10))
    K.add_smooth_sky('open_sky', ((0.0, (0.70, 0.78, 0.86)), (0.25, (0.42, 0.60, 0.82)), (1.0, (0.22, 0.40, 0.70))), o, 4000)


def skies():
    o = L.DOCK
    K.add_smooth_sky('sky_night', ((0.0, (0.05, 0.06, 0.09)), (0.25, (0.015, 0.02, 0.04)), (1.0, (0.004, 0.006, 0.015))), o, 4000)
    K.add_stars('stars', o, 3800, 1600, seed=9)
    K.add_glow_sky('sky_dawn', ((0.0, (0.92, 0.62, 0.45)), (0.10, (0.70, 0.55, 0.60)), (0.35, (0.35, 0.42, 0.62)), (1.0, (0.12, 0.20, 0.42))),
                   L.NORF, 4000, (-0.5, -0.85, 0.05), (1.0, 0.70, 0.40), 9.0)


def build():
    K.room(L, TEX)
    K.fx()
    ship()
    dock()
    deck()
    open_sea()
    skies()
