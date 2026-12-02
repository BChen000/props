"""The sets: the conspiracy room (../conspiracy-kit) and the Moon: a cratered grey plain under a black, starry sky with the
Earth hanging low, the Apollo lander's descent stage, the ascent stage (it flies off and crashes), the seismometer; and in
space, the Moon whole, cut away to show a hollow glowing inside, and halved to show its layers and iron core.
Run build_all.py to build these and the man into build/assets.npz."""
import paths  # noqa: F401  (../conspiracy-kit on sys.path)
import math
import os
import numpy as np
import meshkit
from meshkit import M, join, rotx, roty, rotz, box, plane, loft, ring, cyl, uvsphere, tube, jitter, add
import kit_build as K
import kit_sets as KS
import layout as L

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(HERE, 'build', 'tex')
G_ = np.random.default_rng(12)
CRATERS = [(G_.uniform(-500, 500), G_.uniform(-250, 1200), G_.uniform(3, 45)) for _ in range(140)]
CRATERS += [(-14.0, 9.0, 6.0), (11.0, 16.0, 3.5), (-6.0, -14.0, 2.6), (20.0, -4.0, 4.5)]


def lunar_z(X, Y):
    z = 0.8 * KS.noise2(X, Y, 3, ((0.004, 3.0), (0.015, 1.0), (0.05, 0.25)))
    for cx, cy, r in CRATERS:
        d = np.sqrt((X - cx) ** 2 + (Y - cy) ** 2) / r
        bowl = np.where(d < 1.0, (d ** 2 - 1.0) * 0.22 * r, 0.0)
        rim = 0.06 * r * np.exp(-((d - 1.0) / 0.25) ** 2)
        z = z + bowl + rim
    near = np.exp(-((X ** 2 + Y ** 2) / 60.0))
    return z * (1 - near)


def lunar_cols(cx, cy, cz, nz):
    g = np.random.default_rng(2)
    v = 0.30 + 0.06 * KS.noise2(cx, cy, 8, ((0.01, 1.0),)) + g.normal(0, 0.012, len(cx))
    return np.stack([v, v, v * 1.02], 1)


def lander():
    gold, foil = (0.72, 0.50, 0.12), (0.30, 0.30, 0.32)
    body = loft([ring(8, 2.0, 2.0, 1.05, phase=math.pi / 8), ring(8, 2.0, 2.0, 2.55, phase=math.pi / 8)], True, True)
    add('lm_body', body, gold)
    add('lm_panels', join(*[box(0.9, 0.05, 1.1, (0, -1.87, 1.8)).rotated(rotz(k * math.pi / 2)) for k in range(4)]), (0.08, 0.08, 0.09))
    legs = []
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        u = np.array([math.cos(a), math.sin(a), 0.0])
        top = u * 1.9 + [0, 0, 2.2]; foot = u * 4.2 + [0, 0, 0.35]
        legs += [tube([top, foot], 0.09, 6), tube([u * 2.0 + [0, 0, 1.1], foot + [0, 0, 0.2]], 0.05, 5),
                 cyl(0.45, 0.42, 0.12, 10, 0.0).moved(u * 4.3)]
    add('lm_legs', join(*legs), foil)
    lad = [box(0.05, 0.05, 2.0, (sx * 0.25, -2.55, 1.2)).rotated(rotx(-0.45), about=(0, -2.55, 0.2)) for sx in (-1, 1)]
    add('lm_ladder', join(*lad, *[box(0.5, 0.04, 0.03, (0, -2.55, 0.5 + 0.3 * k)).rotated(rotx(-0.45), about=(0, -2.55, 0.2)) for k in range(6)]), foil)
    # the ascent stage: an angular cabin with dark windows, a docking tunnel on top
    cab = jitter(join(loft([ring(6, 1.55, 1.3, 0.0, phase=0.5), ring(6, 1.7, 1.5, 1.4, phase=0.5), ring(6, 1.2, 1.0, 2.6, phase=0.5)], True, True),
                      cyl(0.45, 0.45, 0.6, 8, 2.5)), 0.03, 5)
    add('asc_body', cab, (0.62, 0.62, 0.64))
    add('asc_win', join(M(np.array([(-0.55, -1.42, 1.55), (0.0, -1.62, 1.1), (0.55, -1.42, 1.55)]), [(0, 1, 2)]),
                        box(0.6, 0.05, 0.4, (0, -1.55, 0.6))), (0.02, 0.02, 0.03))
    add('asc_dish', join(cyl(0.02, 0.02, 0.8, 4, 2.6).moved((1.0, 0.4, 0)), cyl(0.35, 0.05, 0.15, 10, 3.4).moved((1.0, 0.4, 0))), (0.85, 0.85, 0.85))


def seismometer():
    sx, sy = L.SEISMO
    o = L.MOON + [sx, sy, float(lunar_z(np.array(sx), np.array(sy))) - 0.02]
    add('se_body', join(cyl(0.22, 0.22, 0.32, 10, 0.0), cyl(0.12, 0.12, 0.1, 8, 0.32)).moved(o), (0.85, 0.80, 0.55))
    skirt = M(np.vstack([ring(12, 0.22, 0.22, 0.05), ring(12, 0.75, 0.75, 0.01)]), [(i, (i + 1) % 12, 12 + (i + 1) % 12, 12 + i) for i in range(12)])
    add('se_skirt', jitter(skirt, 0.01, 3).moved(o), (0.75, 0.75, 0.78))
    add('se_station', join(box(0.7, 0.45, 0.35, (2.2, 1.5, 0.18)), cyl(0.02, 0.02, 1.0, 4, 0.35).moved((2.2, 1.5, 0)),
                           cyl(0.4, 0.05, 0.12, 10, 1.3).moved((2.2, 1.5, 0))).moved(o), (0.80, 0.80, 0.82))
    add('se_cable', tube([o + [0.2, 0.1, 0.03], o + [1.1, 0.9, 0.03], o + [2.0, 1.4, 0.03]], 0.012, 4), (0.15, 0.15, 0.15))


def earth(name, o, r):
    s = uvsphere(36, 18, r)
    tri, _ = s.tris()
    P = s.v[tri]
    c = P.mean(1) / r
    g = np.random.default_rng(4)
    land = KS.noise2(c[:, 0] * 40, c[:, 1] * 40 + c[:, 2] * 30, 6, ((0.05, 1.0), (0.12, 0.4))) > 0.25
    cloud = KS.noise2(c[:, 2] * 50 + c[:, 0] * 10, c[:, 1] * 50, 9, ((0.06, 1.0), (0.15, 0.5))) > 0.35
    col = np.where(land[:, None], np.array([0.20, 0.30, 0.12]), np.array([0.05, 0.14, 0.42]))
    col = np.where(cloud[:, None], np.array([0.85, 0.87, 0.9]), col)
    col = np.where((np.abs(c[:, 2]) > 0.85)[:, None], np.array([0.9, 0.92, 0.95]), col)
    add(name, s.moved(o), col)


def moon_surface():
    o = L.MOON
    xs = np.concatenate([np.linspace(-700, -60, 18), np.linspace(-56, 56, 50), np.linspace(60, 700, 18)])
    ys = np.concatenate([np.linspace(-400, -60, 14), np.linspace(-56, 80, 60), np.linspace(85, 1400, 40)])
    m, c = KS.heightfield(xs, ys, lunar_z, lunar_cols)
    add('mo_ground', m.moved(o), c)
    K.add_smooth_sky('mo_sky', ((0.0, (0.0, 0.0, 0.0)), (1.0, (0.0, 0.0, 0.0))), o, 2500)
    K.add_stars('mo_stars', o, 2400, 2600, seed=3, size=(0.0008, 0.0024), bright=(0.3, 1.8))
    earth('mo_earth', o + np.array([-420.0, 1500.0, 360.0]), 95.0)
    lander()
    seismometer()


def moon_sphere(r=2.0, nu=56, nv=28):
    s = uvsphere(nu, nv, r)
    tri, _ = s.tris()
    P = s.v[tri]
    c = P.mean(1) / r
    mare = KS.noise2(c[:, 0] * 30, c[:, 1] * 30 + c[:, 2] * 20, 2, ((0.05, 1.0), (0.11, 0.4))) > 0.3
    g = np.random.default_rng(3)
    v = np.where(mare, 0.22, 0.42) + g.normal(0, 0.02, len(c))
    return P, np.stack([v, v, v * 1.03], 1)


def space():
    o = L.SPACE
    R, Ri = 2.0, 1.7
    P, col = moon_sphere(R)
    c = P.mean(1)
    bite = (c[:, 0] > 0) & (c[:, 1] < 0) & (c[:, 2] > 0)
    K._put_raw('sp_whole', P + o, col)
    K._put_raw('sp_cut', P[~bite] + o, col[~bite])
    s = uvsphere(56, 28, Ri)
    tri, _ = s.tris()
    Pi = s.v[tri][:, ::-1]
    ci = Pi.mean(1)
    keep = (ci[:, 0] > -0.2) & (ci[:, 1] < 0.2) & (ci[:, 2] > -0.2)
    K._put_raw('sp_inner', Pi[keep] + o, np.tile([0.05, 0.08, 0.1], (keep.sum(), 1)))
    walls = []
    n = 12
    for axis in range(3):
        for i in range(n):
            a0, a1 = (math.pi / 2) * i / n, (math.pi / 2) * (i + 1) / n
            def pt(rr, a):
                u, v = rr * math.cos(a), rr * math.sin(a)
                if axis == 0:
                    return (0.0, -u, v)          # the x = 0 face of the bite
                if axis == 1:
                    return (u, 0.0, v)           # y = 0
                return (u, -v, 0.0)              # z = 0
            q = [pt(Ri, a0), pt(R, a0), pt(R, a1), pt(Ri, a1)]
            walls.append(M(np.array(q), [(0, 1, 2, 3)]))
    add('sp_walls', join(*walls).moved(o), (0.28, 0.27, 0.27))
    for k in range(8):
        a = 2 * math.pi * k / 8
        d = np.array([math.cos(a) * 0.7, math.sin(a) * 0.7, 0.35 * math.sin(3 * a)])
        add('sp_struts', tube([np.zeros(3), d * 1.6], 0.035, 5).moved(o), (0.30, 0.32, 0.36))
        add('sp_pods', box(0.16, 0.16, 0.16, tuple(d * 1.6)).moved(o), (0.25, 0.27, 0.3))
    add('sp_core', uvsphere(14, 8, 0.32).moved(o), (1, 1, 1))
    # the Moon halved: back half of the shell and the layered cut face (y = 0, facing -Y)
    keep = c[:, 1] > 0.0
    K._put_raw('sp_half', P[keep] + o + [0, 0, -6.0], col[keep])
    layers = ((R, 0.92 * R, (0.40, 0.40, 0.40)), (0.92 * R, 0.30 * R, (0.42, 0.20, 0.08)), (0.30 * R, 0.18 * R, (0.90, 0.42, 0.06)),
              (0.18 * R, 0.0, (1.0, 0.80, 0.25)))
    for k, (r1, r0, cc) in enumerate(layers):
        nn = 48
        qs = []
        for i in range(nn):
            a0, a1 = 2 * math.pi * i / nn, 2 * math.pi * (i + 1) / nn
            p = lambda rr, a: (rr * math.cos(a), -0.002 * k, rr * math.sin(a))
            qs.append(M(np.array([p(r0, a0), p(r1, a0), p(r1, a1), p(r0, a1)]), [(0, 1, 2, 3)]) if r0 > 0 else
                      M(np.array([p(0, 0), p(r1, a0), p(r1, a1)]), [(0, 1, 2)]))
        add(f'sp_layer{k}', join(*qs).moved(o + [0, 0, -6.0]), cc)
    K.add_stars('sp_stars', o, 900, 1200, seed=9, size=(0.0010, 0.0028), bright=(0.3, 1.6))
    earth('sp_earth', o + np.array([-9.0, 22.0, -2.0]), 1.4)
    add('sp_hatch', plane(1.0, 1.0, (0, 0, 0)), (1, 1, 1))


def build():
    K.room(L, TEX)
    K.fx()
    moon_surface()
    space()
