"""The sets of The Titanic Switch: the conspiracy room (../conspiracy-kit), and
  the open sea: a four-funnel liner (black hull, red bottom, lit portholes, three propellers, smoke from the three real
    funnels; the fourth was a dummy), HMS Hawke with her ram bow, an iceberg, lifeboats with lanterns, a night harbour quay,
    and day, night and sunset skies;
  the Belfast shipyard: two hulls side by side under the gantry, scaffolding, sheds, and the boards 'YARD No. 400' / '401';
  the sea floor: the stern of the wreck with its rudder, a wing propeller stamped 401, rusticles and debris.
The sea itself is a dynamic mesh made per frame in shots.py, and so is the water that floods the room at the end.
Run build_all.py to build these and the man into build/assets.npz."""
import paths  # noqa: F401  (../conspiracy-kit on sys.path)
import math
import os
import numpy as np
from meshkit import M, join, rotx, roty, rotz, box, plane, cyl, uvsphere, tube, jitter, add
import kit_build as K
import kit_sets as KS
import kit_vehicles as V
import layout as L

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(HERE, 'build', 'tex')
LL = L.HULL_L
BEAM, DEPTH = LL * 0.105, LL * 0.075
DRAFT = DEPTH * 0.38                     # the waterline above the keel (ships are placed with the keel DRAFT below the sea)


def tinted(name, m, col, var=0.08, seed=0):
    """add() with a little per-triangle colour noise, so big flat parts look weathered."""
    tri, _ = m.tris()
    g = np.random.default_rng(seed)
    c = np.clip(np.asarray(col, float) * (1 + var * g.standard_normal((len(tri), 1))), 0, 1)
    add(name, m, c)


def split_faces(m, keep):
    """The faces of m whose centroid passes keep(c) -> a new M (unused vertices are kept; harmless)."""
    fs = [f for f in m.f if keep(m.v[list(f)].mean(0))]
    return M(m.v.copy(), fs)


def side_x(hull_m, y, z):
    """Where the hull's skin is at (y, z): the largest |x| of the hull triangles crossing that line, or None."""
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


def puffs(n, center, spread, size, seed, stretch=(1.6, 1.2, 0.7)):
    g = np.random.default_rng(seed)
    ms = []
    for k in range(n):
        p = np.asarray(center, float) + g.normal(0, 1, 3) * spread
        s = size * g.uniform(0.6, 1.3)
        ms.append(jitter(uvsphere(8, 6, 1.0), 0.08, k).scaled((s * stretch[0], s * stretch[1], s * stretch[2])).moved(p))
    return join(*ms)


def blade_prop(r, blades=3, pitch=0.42, decal=None):
    """A wreck propeller: a hub along Y and flat, pitched blades. decal: (w, h) of a plane on blade 0's +Y face, returned
    separately so it can carry a texture. Returns (prop, decal_plane or None)."""
    hub = cyl(r * 0.22, r * 0.17, r * 0.7, 12, -r * 0.35).rotated(rotx(math.pi / 2))
    out = [hub]
    pts = np.array([(-0.18, 0.14), (0.22, 0.16), (0.46, 0.55), (0.38, 0.93), (0.08, 1.02), (-0.20, 0.80), (-0.27, 0.38)]) * r
    th = 0.05 * r
    n = len(pts)
    v = np.array([(x, 0.0, z) for x, z in pts] + [(x, -th, z) for x, z in pts])
    f = [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)]
    bl = M(v, f)
    dec = None
    for k in range(blades):
        b = bl.rotated(rotz(pitch)).rotated(roty(2 * math.pi * k / blades))
        out.append(b)
    if decal:
        w, h = decal
        dec = plane(w, h).rotated(rotz(math.pi)).moved((0.10 * r, 0.05, 0.58 * r)).rotated(rotz(pitch))
    return join(*out), dec


# ------------------------------------------------------------------ the liner
def liner_parts():
    """Returns {part: (mesh, colour)} for the liner in its own frame: keel at z = 0, bow towards -Y."""
    lp = V.liner(LL, 4)
    h = lp['hull']
    wl = DRAFT + 0.15
    out = {'hull': (split_faces(h, lambda c: c[2] >= wl), (0.035, 0.035, 0.04)),
           'red': (split_faces(h, lambda c: c[2] < wl), (0.40, 0.07, 0.05)),
           'white': (lp['white'], (0.88, 0.86, 0.80)), 'funnels': (lp['funnels'], (0.78, 0.52, 0.22)),
           'funnel_tops': (lp['funnel_tops'], (0.03, 0.03, 0.03)), 'masts': (lp['masts'], (0.30, 0.24, 0.18)),
           'band': (lp['band'], (0.80, 0.64, 0.28))}
    # portholes: three rows down each side of the hull, two rows of windows on the deckhouses
    wins = []
    for z in (DEPTH * 0.56, DEPTH * 0.70, DEPTH * 0.84):
        for y in np.arange(-LL * 0.33, LL * 0.38, 1.25):
            x = side_x(h, y, z)
            if x is None:
                continue
            for sx in (-1, 1):
                wins.append(box(0.08, 0.30, 0.30, (sx * (x + 0.02), y, z)))
    for half, z, y0, y1 in ((BEAM * 0.42, DEPTH * 1.15, -LL * 0.29, LL * 0.33), (BEAM * 0.36, DEPTH * 1.42, -LL * 0.20, LL * 0.28)):
        for y in np.arange(y0, y1, 1.15):
            for sx in (-1, 1):
                wins.append(box(0.06, 0.55, 0.38, (sx * (half + 0.02), y, z)))
    out['win'] = (join(*wins), (0.95, 0.80, 0.45))
    # three propellers and the rudder at the stern
    pr, _ = blade_prop(1.6)
    props = [pr.moved((0, LL * 0.47, DEPTH * 0.18))] + [pr.moved((sx * BEAM * 0.30, LL * 0.43, DEPTH * 0.20)) for sx in (-1, 1)]
    out['props'] = (join(*props), (0.55, 0.38, 0.16))
    out['rudder'] = (box(0.25, 2.6, DEPTH * 0.55, (0, LL * 0.495, DEPTH * 0.32)), (0.40, 0.07, 0.05))
    # smoke blown back from the three working funnels (the fourth was a dummy)
    fz = DEPTH + DEPTH * 0.54 + DEPTH * 0.75
    sm = []
    for k in range(3):
        y = -LL * 0.17 + k * LL * 0.12 + 0.6
        for j in range(7):
            sm.append(puffs(2, (0, y + 2.5 + 5.5 * j, fz + 0.8 + 0.9 * j), (0.4 + 0.25 * j, 1.0, 0.3), 0.9 + 0.45 * j, 100 * k + j,
                            (1.0, 1.5, 0.7)))
    out['smoke'] = (join(*sm), (0.46, 0.44, 0.42))
    # the hole HMS Hawke tore in the Olympic's starboard quarter
    y, z = LL * 0.26, DEPTH * 0.45
    x = side_x(h, y, z) or BEAM * 0.45
    gash = M(np.array([(0, -2.2, 0.3), (0, -0.6, 1.5), (0, 1.0, 1.2), (0, 2.4, 0.2), (0, 1.1, -1.1), (0, -1.0, -1.3)]) + (x + 0.06, y, z),
             [(5, 4, 3, 2, 1, 0)])
    out['gash'] = (gash, (0.01, 0.01, 0.01))
    return out


def sea():
    o = L.SEA
    for k, (m, col) in liner_parts().items():
        add(f'lin_{k}', m, col)
    cr = V.cruiser(70)
    for k, m in cr.items():
        add(f'cr_{k}', m, {'hull': (0.30, 0.32, 0.34), 'sup': (0.42, 0.44, 0.46), 'funnel': (0.36, 0.37, 0.38), 'guns': (0.25, 0.26, 0.27)}[k])
    tinted('berg', V.iceberg(7, 14.0), (0.80, 0.88, 0.95), 0.06, 3)
    add('boat', V.hull(7.5, 2.2, 1.0, 0.3), (0.82, 0.82, 0.78))
    add('spray', puffs(9, (0, 0, 1.0), (1.3, 1.3, 1.1), 1.2, 21, (1.0, 1.0, 1.0)), (0.92, 0.95, 0.97))
    add('lantern', box(0.25, 0.25, 0.35, (0, 0, 1.35)), (1.0, 0.8, 0.4))
    # a night harbour: a quay on each side of the basin, lamps and sheds
    qs = []
    lamps = []
    for sx in (-1, 1):
        qs.append(box(40, 420, 6, (sx * 64, 0, -1.0)))
        qs.append(box(20, 60, 12, (sx * 76, -120, 8)))
        qs.append(box(20, 80, 10, (sx * 76, 20, 7)))
        qs.append(box(20, 50, 14, (sx * 76, 140, 9)))
        for y in np.arange(-190, 200, 30):
            qs.append(cyl(0.3, 0.25, 9, 5, 2.0).moved((sx * 47, y, 0)))
            lamps.append(box(1.4, 1.4, 1.0, (sx * 47, y, 11.2)))
    add('quay', join(*qs), (0.30, 0.29, 0.27))
    add('qlamps', join(*lamps), (1.0, 0.85, 0.55))
    K.add_smooth_sky('sky_day', ((0.0, (0.72, 0.79, 0.86)), (0.25, (0.42, 0.60, 0.82)), (1.0, (0.20, 0.38, 0.68))), o, 5000)
    K.add_smooth_sky('sky_night', ((0.0, (0.035, 0.045, 0.08)), (0.3, (0.012, 0.016, 0.035)), (1.0, (0.004, 0.006, 0.015))), o, 5000)
    K.add_stars('stars', o, 4800, 2200, seed=8)
    K.add_glow_sky('sky_sunset', ((0.0, (0.95, 0.55, 0.28)), (0.08, (0.80, 0.42, 0.32)), (0.3, (0.38, 0.30, 0.42)), (1.0, (0.10, 0.12, 0.25))),
                   o, 5000, (0.8, -0.6, 0.06), (1.0, 0.62, 0.30), 10.0)
    add('clouds', join(puffs(30, (0, -1500, 900), (900, 600, 120), 140, 1), puffs(20, (1500, 0, 1000), (700, 900, 100), 120, 2)).moved(o),
        (0.93, 0.93, 0.95))
    add('sunclouds', join(puffs(18, (2200, -1800, 420), (900, 500, 60), 150, 5), puffs(12, (1200, -2600, 600), (700, 300, 50), 130, 6)).moved(o),
        (0.85, 0.55, 0.45))


# ------------------------------------------------------------------ Belfast
def yard():
    o = L.YARD
    add('y_ground', box(600, 330, 2, (0, -105, -1.0)).moved(o), (0.27, 0.26, 0.24))
    add('y_water', box(600, 500, 1, (0, 310, -2.0)).moved(o), (0.10, 0.13, 0.14))
    h = V.hull(LL, BEAM, DEPTH, LL * 0.012)
    wl = DRAFT + 0.15
    hull_top = split_faces(h, lambda c: c[2] >= wl)
    hull_bot = split_faces(h, lambda c: c[2] < wl)
    HX = 10.5
    for nm, sx, col in (('y_hull400', -1, (0.50, 0.51, 0.52)), ('y_hull401', 1, (0.05, 0.05, 0.055))):
        tinted(nm, hull_top.moved((sx * HX, 0, 1.2)).moved(o), col, 0.05, 1 + sx)
        add(nm + '_red', hull_bot.moved((sx * HX, 0, 1.2)).moved(o), (0.38, 0.09, 0.06))
    blocks, scaff = [], []
    for sx in (-1, 1):
        for y in np.arange(-38, 40, 6):
            blocks.append(box(2.0, 1.2, 1.2, (sx * HX, y, 0.6)))
        for y in np.arange(-42, 44, 4):
            for side in (-1, 1):
                x = sx * HX + side * (BEAM / 2 + 1.4)
                scaff.append(box(0.18, 0.18, DEPTH + 3.0, (x, y, (DEPTH + 3.0) / 2)))
        for z in (2.5, 5.0, 7.5):
            for side in (-1, 1):
                x = sx * HX + side * (BEAM / 2 + 1.6)
                scaff.append(box(0.9, 86, 0.12, (x, 0, z)))
    add('y_blocks', join(*blocks).moved(o), (0.32, 0.22, 0.12))
    add('y_scaff', join(*scaff).moved(o), (0.35, 0.28, 0.20))
    # the gantry: three rows of lattice towers, girders on top and two working decks, X-braces on the outer rows
    g = []
    XS = (-21.0, 0.0, 21.0)
    YS = np.arange(-50.0, 51.0, 10.0)
    H = 27.0
    for x in XS:
        for y in YS:
            g.append(box(0.7, 0.7, H, (x, y, H / 2)))
        for z in (9.0, 18.0, H):
            g.append(box(0.8, 100.7, 0.9, (x, 0, z)))
    for y in YS:
        g.append(box(42.7, 0.6, 1.0, (0, y, H)))
    for x in (XS[0], XS[2]):
        for k in range(len(YS) - 1):
            for z0, z1 in ((0.0, 9.0), (9.0, 18.0), (18.0, H)):
                g.append(tube([(x, YS[k], z0), (x, YS[k + 1], z1)], 0.14, 4))
                g.append(tube([(x, YS[k + 1], z0), (x, YS[k], z1)], 0.14, 4))
    for y in (-30.0, 10.0, 40.0):
        g.append(box(4.0, 3.0, 2.5, (-12.0, y, H + 1.7)))
        g.append(box(12.0, 0.4, 0.4, (-6.0, y, H + 3.0)))
        g.append(box(4.0, 3.0, 2.5, (12.0, y - 15, H + 1.7)))
        g.append(box(12.0, 0.4, 0.4, (6.0, y - 15, H + 3.0)))
    add('gantry', join(*g).moved(o), (0.15, 0.15, 0.16))
    for nm, sx in (('sign400', -1), ('sign401', 1)):
        add(nm, plane(7.2, 4.2, (sx * HX, -50.7, 14.0)).moved(o), (1, 1, 1))
    add('sign_wires', join(*[tube([(sx * HX + dx, -50.65, 16.1), (sx * HX + dx, -50.65, 18.0)], 0.05, 4) for sx in (-1, 1) for dx in (-3.0, 3.0)]).moved(o),
        (0.1, 0.1, 0.1))
    sheds = []
    for sx in (-1, 1):
        for y0, ln in ((-160, 70), (-80, 60), (-10, 50)):
            sheds.append(box(30, ln, 12, (sx * 75, y0, 6)))
            sheds.append(M(np.array([(-15, -ln / 2, 12), (15, -ln / 2, 12), (0, -ln / 2, 18), (-15, ln / 2, 12), (15, ln / 2, 12), (0, ln / 2, 18)]),
                           [(0, 2, 1), (3, 4, 5), (0, 3, 5, 2), (1, 2, 5, 4)]).moved((sx * 75, y0, 0)))
    add('y_sheds', join(*sheds).moved(o), (0.42, 0.34, 0.28))
    K.add_smooth_sky('yard_sky', ((0.0, (0.70, 0.72, 0.74)), (0.25, (0.56, 0.60, 0.65)), (1.0, (0.40, 0.45, 0.52))), o, 3000)


# ------------------------------------------------------------------ the wreck
def deep():
    o = L.DEEP
    xs = np.linspace(-150, 150, 76)
    ys = np.linspace(-150, 150, 76)

    def zf(X, Y):
        return 0.9 * KS.noise2(X, Y, 3)

    def colf(X, Y, Z, nz):
        n = KS.noise2(X, Y, 11, ((0.08, 1.0), (0.3, 0.5)))
        return np.stack([0.20 + 0.04 * n, 0.19 + 0.035 * n, 0.16 + 0.03 * n], -1) * (0.75 + 0.25 * nz)[:, None]
    m, cols = KS.heightfield(xs, ys, zf, colf, (0.2, 0.19, 0.16))
    add('seabed', m.moved(o), cols)
    # the stern: the aft 70 m of a big hull, keel 5 m under the mud, stern tip at y = 0
    h = V.hull(200.0, 28.0, 18.0, 1.5)
    st = split_faces(h, lambda c: c[1] > 30.0).moved((0, -100.0, -5.0))
    tinted('w_stern', st.moved(o), (0.24, 0.13, 0.07), 0.18, 4)
    tinted('w_rudder', box(0.9, 7.0, 15.0, (0.0, 1.5, 4.5)).moved(o), (0.22, 0.12, 0.07), 0.15, 5)
    prop, dec = blade_prop(3.6, decal=(1.55, 0.78))
    PX, PY, PZ = 9.0, -9.0, 4.2
    add('w_shaft', join(cyl(0.7, 0.7, 14.0, 10, -7.0).rotated(rotx(math.pi / 2)).moved((PX - 1.5, PY - 7.5, PZ)),
                        box(1.2, 10, 2.0, (PX - 3.2, PY - 9, PZ - 0.3))).moved(o), (0.20, 0.12, 0.07))
    tinted('w_prop', prop.moved((PX, PY, PZ)).moved(o), (0.27, 0.19, 0.10), 0.15, 6)
    add('w_401', dec.moved((PX, PY, PZ)).moved(o), (1, 1, 1))
    g = np.random.default_rng(9)
    rust = []
    for k in range(160):
        y = g.uniform(-60, -1)
        z = g.uniform(3.0, 13.0)
        x = side_x(st, y, z)
        if x is None:
            continue
        ln = g.uniform(0.25, 1.1)
        rust.append(cyl(0.01, 0.10 + 0.08 * ln, ln, 5, -ln).moved((x + 0.05, y, z)))
    tinted('w_rusticles', join(*rust).moved(o), (0.30, 0.13, 0.05), 0.2, 7)
    deb = []
    for k in range(70):
        p = (g.uniform(-40, 40), g.uniform(-40, 30), 0.0)
        if abs(p[0]) < 14 and p[1] < 3:
            continue
        deb.append(box(g.uniform(0.5, 3.0), g.uniform(0.5, 2.0), g.uniform(0.08, 0.3)).rotated(rotz(g.uniform(0, 6.3)) @ rotx(g.uniform(-0.4, 0.4)))
                   .moved((p[0], p[1], zf(np.array(p[0]), np.array(p[1])) + 0.1)))
    tinted('w_debris', join(*deb).moved(o), (0.20, 0.12, 0.07), 0.25, 8)
    K.add_smooth_sky('deep_sky', ((0.0, (0.0, 0.010, 0.014)), (0.5, (0.0, 0.014, 0.020)), (1.0, (0.0, 0.022, 0.03))), o, 1500)


def build():
    K.room(L, TEX)
    K.fx()
    sea()
    yard()
    deep()
