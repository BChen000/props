"""The Thieves Who Watered the Garden: one scene per narration line in the no-outline look, cut on the caption beats.

Places (metres, Z up): Tenali's house at the origin, its back door at DOOR facing the garden at +Y; the deep well at
WELL in the garden; the bushes along BUSH_Y where the thieves hide; the inside of the house (one lamp-lit room) at IN.
People face -Y at yaw 0, so anyone in the garden looking at the house has yaw 0, and anyone at the door looking out
has yaw pi.
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import look  # noqa: E402,F401
sys.path.insert(0, os.path.join(HERE, '..', 'myth-kit'))
sys.path.insert(0, os.path.join(HERE, '..', 'ballhead-toon'))
import episode3d as E  # noqa: E402
import fx3d as F  # noqa: E402
import geo  # noqa: E402
import mythcast as MC  # noqa: E402
import props3d as P3  # noqa: E402
import stage  # noqa: E402
from geo import T, S, Rx, Ry, Rz, chain  # noqa: E402
from shots import cam, move, drift, which, shot, pose, face_to, moon_for  # noqa: E402

_m = MC._m
DOOR = np.array([0.0, 2.75, 0.0])
WELL = np.array([3.0, 9.0, 0.0])
WR = 0.62                      # the well's inner radius
DEPTH = 9.0
BUSH_Y = 15.5
IN = np.array([200.0, 0.0, 0.0])
UP = math.pi                   # yaw that faces +Y (out into the garden)

# ---------------------------------------------------------------- lights
stage.LIGHT['tn_hot'] = dict(sun_dir=(-0.3, 0.45, 0.82), sun_col=(2.2, 1.75, 1.2), amb_top=(0.5, 0.48, 0.5),
                             amb_bot=(0.42, 0.32, 0.22), sky='toon:day', fog_col=(0.95, 0.82, 0.62), fog_d=0.007,
                             fog_start=20, fog_max=0.5, ramp=(-0.45, 0.85), shadow=dict(radius=16.0, soft=2.0))
stage.LIGHT['tn_night'] = dict(sun_dir=(0.35, 0.55, 0.75), sun_col=(0.55, 0.62, 1.05), amb_top=(0.26, 0.3, 0.58),
                               amb_bot=(0.12, 0.12, 0.24), sky='toon:night', fog_col=(0.10, 0.13, 0.3), fog_d=0.012,
                               fog_start=16, fog_max=0.6, ramp=(-0.45, 0.85), rim=0.35, rim_col=(0.6, 0.7, 1.0),
                               shadow=dict(radius=14.0, soft=2.5), head_lit_mul=1.5, head_shade_mul=1.3)
stage.LIGHT['tn_dawn'] = dict(sun_dir=(-0.7, 0.3, 0.4), sun_col=(2.3, 1.55, 1.05), amb_top=(0.48, 0.44, 0.68),
                              amb_bot=(0.36, 0.28, 0.26), sky='toon:dawn', fog_col=(0.92, 0.7, 0.66), fog_d=0.008,
                              fog_start=18, fog_max=0.5, ramp=(-0.45, 0.85), shadow=dict(radius=14.0, soft=2.4))
stage.LIGHT['tn_room'] = dict(sun_dir=(0.3, -0.4, 0.85), sun_col=(0.5, 0.36, 0.24), amb_top=(0.3, 0.24, 0.26),
                              amb_bot=(0.16, 0.12, 0.12), sky='toon:night', fog_col=(0.2, 0.14, 0.12), fog_d=0.0,
                              fog_start=40, fog_max=0.0, ramp=(-0.45, 0.85), shadow=dict(radius=6.0, soft=2.0))

# ---------------------------------------------------------------- cast
MC.LOOKS.update({
    'ten': dict(hat='turban', hat_col='#E8B83A', hair='short', hair_col='#1E1A1C', outfit='robe', top='#F4F0E6',
                extra=dict(collar='#C8342A', sash='#C8342A', hem='#C8342A'), build='regular',
                face=dict(mustache='walrus', mustache_col='#1E1A1C'), seed=401),
    'wife': dict(hair='long', hair_col='#1E1A1C', bun=True, hat=None, outfit='robe', top='#C83A7A',
                 extra=dict(collar='#E8B83A', hem='#E8B83A', sash='#E8B83A'), build='short', face=dict(blush=True),
                 seed=403),
    'th1': dict(hat='headband', hat_col='#1E1E24', hair='curly', hair_col='#1E1A1C', outfit='robe', top='#33333E',
                extra=dict(collar='#1E1E24', sash='#5A3A22'), build='big',
                face=dict(mustache='handlebar', mustache_col='#1E1A1C', brow_thick=1.3), seed=405),
    'th2': dict(hat='headband', hat_col='#8A2A22', hair='short', hair_col='#1E1A1C', outfit='robe', top='#3E3A4A',
                extra=dict(collar='#1E1E24', sash='#5A3A22'), build='slim',
                face=dict(beard=True, beard_col='#1E1A1C'), seed=407),
})


# ---------------------------------------------------------------- props
def _plane(lib, key, w, d, center, **mat):
    return (lib.mesh(key, lambda: geo.plane(w, d, 1, 1, center=center)), np.eye(4), mat)


def bucket(lib, M, full=True, s=1.0):
    M = np.asarray(M) @ S(s)
    out = [(lib.mesh('tn_bucket', lambda: geo.lathe([(0.0, 0.0), (0.15, 0.0), (0.19, 0.32), (0.17, 0.32),
                                                     (0.13, 0.03), (0.0, 0.03)], n=28)), M, _m('#8A5A34')),
           (lib.mesh('tn_bucket_band', lambda: geo.torus(0.175, 0.012, 28, 6)), M @ T(0, 0, 0.26), _m('#5A5A60'))]
    if full:
        out.append((lib.mesh('tn_bucket_water', lambda: geo.disc(0.17, 24, 0.0)), M @ T(0, 0, 0.28),
                    _m('#4A9AD8', spec=0.9, shin=60, edges=0.0)))
    return out


def chest(lib, M, lid=0.0, rocks=False):
    """A wooden chest with brass bands, 0.7 m wide; lid opens 0..1."""
    M = np.asarray(M)
    wood, brass = _m('#7A4A2A'), _m('#E8B83A', spec=0.8, shin=60)
    out = [(lib.mesh('tn_chest', lambda: geo.merge(geo.box(0.7, 0.45, 0.05, center=(0, 0, 0.025)),
                                                   geo.box(0.7, 0.05, 0.4, center=(0, -0.2, 0.2)),
                                                   geo.box(0.7, 0.05, 0.4, center=(0, 0.2, 0.2)),
                                                   geo.box(0.05, 0.45, 0.4, center=(-0.325, 0, 0.2)),
                                                   geo.box(0.05, 0.45, 0.4, center=(0.325, 0, 0.2)))), M, wood)]
    for x in (-0.25, 0.25):
        out.append((lib.mesh('tn_band', lambda: geo.box(0.05, 0.47, 0.42, center=(0, 0, 0.21))), M @ T(x, 0, 0), brass))
    L = M @ chain(T(0, 0.225, 0.4), Rx(-lid * 1.9))
    out.append((lib.mesh('tn_lid', lambda: geo.box(0.72, 0.47, 0.1, center=(0, -0.235, 0.05))), L, wood))
    if rocks:
        for k in range(7):
            out += P3.rock(lib, M @ T(-0.22 + 0.075 * k, 0.06 * math.sin(k * 2.3), 0.32), s=0.16 + 0.03 * (k % 3),
                           seed=k + 3)
    return out


def _wellmesh_wall():
    parts = []
    n = 14
    for k in range(n):
        a = k / n * 2 * math.pi
        b = geo.box(2 * math.pi * (WR + 0.08) / n + 0.02, 0.16, DEPTH, center=(0, 0, -DEPTH / 2))
        parts.append(geo.xform(b, chain(Rz(a), T(0, WR + 0.08, 0))))
    return geo.merge(*parts)


def well(lib, water_z=-6.0, rope_end=None, wheel=0.0):
    wx, wy, _ = WELL
    stone = dict(tex=lib.tex('plaster', base='#A89A86'), wsc=0.8, tint=(1, 1, 1), edges=1.0)
    out = [(lib.mesh('tn_well_ring', lambda: geo.lathe([(WR, 0.0), (WR + 0.35, 0.0), (WR + 0.35, 0.8), (WR, 0.8)],
                                                       n=40, close_top=False, close_bottom=False)), T(wx, wy, 0), stone),
           (lib.mesh('tn_well_rim', lambda: geo.torus(WR + 0.17, 0.2, 40, 10)), T(wx, wy, 0.82), stone),
           (lib.mesh('tn_well_shaft', _wellmesh_wall), T(wx, wy, 0), _m('#4A4238', edges=0.0)),
           (lib.mesh('tn_well_water', lambda: geo.disc(WR + 0.1, 32, 0.0)), T(wx, wy, water_z),
            _m('#1E3A5A', spec=0.9, shin=60, edges=0.0))]
    post = lib.mesh('tn_post', lambda: geo.box(0.12, 0.12, 2.4, center=(0, 0, 1.2)))
    for sx in (-1, 1):
        out.append((post, T(wx + sx * (WR + 0.3), wy, 0), _m('#6A4428')))
    out.append((lib.mesh('tn_beam', lambda: geo.box(2 * WR + 0.9, 0.12, 0.12)), T(wx, wy, 2.35), _m('#6A4428')))
    out.append((lib.mesh('tn_wheel', lambda: geo.xform(geo.torus(0.22, 0.04, 24, 8), Ry(math.pi / 2))),
                chain(T(wx, wy, 2.15), Rx(wheel)), _m('#8A5A34')))
    ze = -1.0 if rope_end is None else rope_end
    L = 2.15 - ze
    out.append((lib.mesh('tn_rope', lambda: geo.cylinder(0.012, 1.0, 6)), chain(T(wx + 0.22, wy, ze), S(1, 1, L)),
                _m('#C8A870', edges=0.0)))
    return out


PLANTS = [(x, y) for y in np.arange(5.0, 14.6, 1.6) for x in np.arange(-6.0, 6.1, 1.5)
          if math.hypot(x - WELL[0], y - WELL[1]) > 1.8 and abs(x) > 0.9]


def garden(lib, green=0.0, wet=0.0):
    dry, lush = np.array([184, 160, 74]), np.array([62, 154, 58])
    col = '#%02X%02X%02X' % tuple(int(v) for v in dry + (lush - dry) * green)
    out = []
    rng = np.random.default_rng(3)
    for k, (x, y) in enumerate(PLANTS):
        s = 0.4 + 0.3 * green + 0.08 * rng.uniform()
        out += P3.bush(lib, T(x + rng.uniform(-0.2, 0.2), y + rng.uniform(-0.2, 0.2), -0.05 * (1 - green)), s=s,
                       leaf=col, seed=k % 6)
    rng = np.random.default_rng(9)
    pts = [(rng.uniform(-6.5, 6.5), rng.uniform(4.5, 15.0), rng.uniform(0.6, 1.4)) for _ in range(40)]
    disc = lib.mesh('tn_wet', lambda: geo.disc(1.0, 28, 0.0))
    n = int(len(pts) * wet)
    for x, y, r in pts[:n]:
        out.append((disc, chain(T(x, y, 0.02), S(r, r * 0.8, 1)), _m('#6A4630', edges=0.0, spec=0.4, shin=30)))
    return out


def _world(lib):
    wx, wy, _ = WELL
    dirt = dict(tex=lib.tex('dirt', base='#C8A070'), wsc=0.3, tint=(1, 1, 1), edges=0.0)
    h = WR + 0.1
    items = [_plane(lib, 'tn_g_s', 200, 100 + wy - h, (0, (wy - h - 100) / 2, 0), **dirt),
             _plane(lib, 'tn_g_n', 200, 100 - wy - h, (0, (wy + h + 100) / 2, 0), **dirt),
             _plane(lib, 'tn_g_w', 100, 2 * h, (wx - h - 50, wy, 0), **dirt),
             _plane(lib, 'tn_g_e', 100, 2 * h, (wx + h + 50, wy, 0), **dirt)]
    items += P3.house(lib, Rz(math.pi), w=7.0, d=5.0, h=3.0, wall='#F2E6CC', roof='#B8603A', door='#7A4A2A',
                      trim='#E8B83A', seed=2)
    wall = dict(tex=lib.tex('plaster', base='#D8B48A'), wsc=0.5, tint=(1, 1, 1), edges=1.0)
    for x0, y0, sx, sy in ((0, 18.0, 18, 0.4), (-9.0, 9.5, 0.4, 17), (9.0, 9.5, 0.4, 17)):
        items.append((lib.mesh(f'tn_wall:{sx}:{sy}', lambda sx=sx, sy=sy: geo.box(sx, sy, 1.3, center=(0, 0, 0.65))),
                      T(x0, y0, 0), wall))
    rng = np.random.default_rng(7)
    for k in range(18):
        x = -7.5 + 15.0 * k / 17
        items += P3.bush(lib, T(x, BUSH_Y + rng.uniform(-0.2, 0.3), 0), s=rng.uniform(1.6, 2.2),
                         leaf=['#3E6A34', '#4A7A3A', '#2E5A2E'][k % 3], seed=k)
    for x, y, s in ((-12, 22, 3.0), (-6, 24, 3.4), (4, 23, 3.0), (11, 21, 3.2), (14, 4, 2.8), (-14, 6, 3.0)):
        items += P3.tree(lib, T(x, y, 0), s=s, leaf='#5A7A34', trunk='#5A3A24', seed=int(abs(x) + y))
    hill = lib.mesh('tn_hill', lambda: geo.sphere(1.0, 40, 20))
    for x, y, sx, sz, col in ((-140, 200, 140, 50, '#8A8A5A'), (150, 230, 160, 60, '#9A9A6A'),
                              (0, 320, 220, 90, '#9AA0B8'), (0, -260, 220, 70, '#9AA0B8')):
        items.append((hill, chain(T(x, y, -sz * 0.35), S(sx, sx * 0.6, sz)), _m(col, edges=0.0, recv=False,
                                                                                 cast=False)))
    return items


def _set_day(lib):
    return _world(lib), dict(light='tn_hot')


def _set_night(lib):
    return _world(lib), dict(light='tn_night')


def _set_dawn(lib):
    return _world(lib), dict(light='tn_dawn')


def _room(lib):
    ix, iy, _ = IN
    items = [_plane(lib, 'tn_floor', 12, 12, (ix, iy, 0), tex=lib.tex('dirt', base='#8A6A4A'), wsc=0.4,
                    tint=(1, 1, 1), edges=0.0)]
    wall = dict(tex=lib.tex('plaster', base='#C8AE8A'), wsc=0.5, tint=(1, 1, 1), edges=1.0)
    for x0, y0, sx, sy in ((ix, iy + 2.6, 8, 0.3), (ix - 3.6, iy, 0.3, 6), (ix + 3.6, iy, 0.3, 6)):
        items.append((lib.mesh(f'tn_rw:{sx}:{sy}', lambda sx=sx, sy=sy: geo.box(sx, sy, 3.0, center=(0, 0, 1.5))),
                      T(x0, y0, 0), wall))
    items += P3.window(lib, T(ix + 1.6, iy + 2.44, 1.7), w=1.0, h=1.0, sky='#1A2650', frame_col='#7A4A2A')
    items.append((lib.mesh('tn_mat', lambda: geo.box(2.0, 1.2, 0.05, center=(0, 0, 0.025))), T(ix - 1.4, iy + 1.0, 0),
                  _m('#C8342A', edges=0.0)))
    items.append((lib.mesh('tn_stool', lambda: geo.cylinder(0.2, 0.5, 16)), T(ix + 0.2, iy + 1.9, 0), _m('#7A4A2A')))
    items.append((lib.mesh('tn_lamp', lambda: geo.lathe([(0, 0), (0.12, 0.02), (0.14, 0.06), (0, 0.04)], n=20)),
                  T(ix + 0.2, iy + 1.9, 0.5), _m('#C8783A')))
    for k, c in enumerate(('#B8783E', '#E8B83A', '#4A7AB8')):
        items.append((lib.mesh('tn_pot', lambda: geo.lathe([(0, 0), (0.18, 0.05), (0.22, 0.25), (0.12, 0.45),
                                                            (0.14, 0.5), (0, 0.5)], n=20)),
                      T(ix - 3.0 + 0.5 * k, iy + 2.1, 0), _m(c)))
    return items, dict(light='tn_room')


def _both(lib):
    return _world(lib) + _room(lib)[0], dict(light='tn_night')


LAMP = IN + np.array([0.2, 1.9, 0.56])


def room_shot(lib, t, since, c_, items, dof=0.5):
    spr = F.flame(lib, c_, tuple(LAMP), t, size=0.2, seed=3)
    return shot(lib, t, since, c_, items, sprites=spr, light='tn_room',
                lamps=[dict(pos=tuple(LAMP + np.array([0, 0, 0.3])), col=(1.5, 0.85, 0.35), range=6.0)], dof=dof)


def night_shot(lib, t, since, c_, items, dof=0.4, moon=(0.3, 0.55), windows=1.0, light=None):
    spr = [moon_for(lib, c_, moon[0], moon[1], 12.0)] if moon else []
    lamps = []
    if windows > 0:
        lamps.append(dict(pos=(0.0, 3.4, 1.8), col=(2.4 * windows, 1.4 * windows, 0.5 * windows), range=6.0))
    return shot(lib, t, since, c_, items + glow_windows(lib, windows), sprites=spr, lamps=lamps, dof=dof,
                **({'light': light} if light else {}))


def glow_windows(lib, on):
    if on <= 0:
        return []
    m = lib.mesh('tn_glow', lambda: geo.box(0.9, 0.04, 1.0))
    return [(m, T(x, 2.56, 1.65), dict(tint=(1.0, 0.75, 0.35), unlit=True, emit=(1.4 * on, 0.9 * on, 0.4 * on),
                                       edges=0.0)) for x in (-2.4, 2.4)]


# ---------------------------------------------------------------- people
def thieves(lib, t, at, yaw=0.0, expr=('evil', 'evil'), arms=(('down', 'down'), ('down', 'down')), legs='stand',
            gap=0.9, walk=None, lean=0.0, fx=((), ()), look=((0, 0), (0, 0))):
    items, ans = [], []
    for k, who in enumerate(('th1', 'th2')):
        side = np.array([math.cos(yaw), math.sin(yaw)]) * (k - 0.5) * gap
        it, an = pose(lib, who, (at[0] + side[0], at[1] + side[1]), yaw=yaw, t=t + k, expr=expr[k], arms=arms[k],
                      legs=legs, walk=None if walk is None else walk + k * 1.3, lean=lean, fx=fx[k], look=look[k])
        items += it
        ans.append(an)
    return items, ans


def hiding(lib, t, expr='evil'):
    return thieves(lib, t, (-1.2, BUSH_Y + 0.7), 0.0, (expr, expr), gap=1.0, lean=0.15)[0]


# ---------------------------------------------------------------- scenes
def s_drought(lib, t, x, st):
    k, since, d = which(x, t, 4)
    it, an = pose(lib, 'ten', (-1.5, 7.0), yaw=0.2, t=t, expr='sad', arms=('chin', 'down'), fx=('sweat',))
    g = garden(lib, 0.0, 0.0)
    if k == 0:
        c_ = drift(since, d, (0.0, 9.0, 0.6), 15.0, 13.0, 0.25, 0.15, 0.3, 0.25, 44)
        return shot(lib, t, since, c_, g + it + well(lib), dof=0.1)
    c_ = drift(since, d, (-1.0, 7.3, 0.6), 3.2, 2.7, -0.3, -0.2, 0.08, 0.05, 38)
    return shot(lib, t, since, c_, g + it, dof=0.7)


def s_well(lib, t, x, st):
    k, since, d = which(x, t, 6)
    wx, wy, _ = WELL
    pull = 0.5 + 0.5 * math.sin(t * 3)
    it, an = pose(lib, 'ten', (wx - 1.2, wy - 0.3), yaw=-math.pi / 2 + 0.3, t=t, expr='determined',
                  arms=('up', 'hold') if pull > 0.5 else ('hold', 'up'), lean=0.1 * pull, fx=('sweat',))
    if k == 0:
        c_ = cam((wx + 0.1, wy - 0.3, 2.0), (wx + 0.1, wy, -6.0), 44)
        c_ = move(since, d, c_, cam((wx + 0.1, wy - 0.2, 1.6), (wx + 0.1, wy, -6.0), 36))
        return shot(lib, t, since, c_, well(lib, -6.5, -1.0 - 3 * since) + bucket(lib, T(wx + 0.22, wy, -1.3 - 3 * since)),
                    dof=0.0)
    c_ = drift(since, d, (wx - 0.4, wy, 1.1), 5.5, 4.6, -0.35, -0.25, 0.08, 0.05, 40)
    return shot(lib, t, since, c_, it + well(lib, -6.5, 0.4 + 0.3 * pull, wheel=t * 3) + garden(lib),
                dof=0.4)


def s_shadows(lib, t, x, st):
    k, since, d = which(x, t, 4, 8)
    it, an = pose(lib, 'ten', (DOOR[0], DOOR[1] + 0.4), yaw=UP, t=t, expr='suspicious', arms=('hold', 'down'))
    if k == 0:
        c_ = drift(since, d, (0.0, 3.2, 1.3), 4.5, 3.8, math.pi + 0.3, math.pi + 0.2, 0.05, 0.03, 40)
        return night_shot(lib, t, since, c_, it + garden(lib), dof=0.6)
    c_ = drift(since, d, (-1.2, BUSH_Y, 0.8), 5.0 - k, 4.4 - k, math.pi + 0.15 * k, math.pi + 0.1 * k, 0.05, 0.03, 38)
    c_ = drift(since, d, (-1.2, BUSH_Y + 0.6, 0.75), 6.5 - 2.0 * (k - 1), 5.8 - 2.0 * (k - 1), 0.1, 0.05, 0.05, 0.03, 38)
    return night_shot(lib, t, since, c_, hiding(lib, t) + garden(lib), dof=0.6, moon=None)


def s_guards(lib, t, x, st):
    it, an = pose(lib, 'ten', (DOOR[0], DOOR[1] + 0.4), yaw=UP, t=t, expr='smug_grin', arms=('think', 'down'))
    h = np.array(an['head'])
    c_ = drift(t, x.dur, tuple(h), 2.2, 1.9, math.pi + 0.35, math.pi + 0.25, 0.0, -0.02, 34)
    return night_shot(lib, t, t, c_, it, dof=0.9, moon=None)


def wife(lib, t, expr='neutral', arms=('down', 'down'), talk=False):
    return pose(lib, 'wife', (IN[0] - 1.4, IN[1] + 1.0), yaw=-0.5, t=t, expr=expr, arms=arms, sit=0.25, talk=talk)


def s_inside(lib, t, x, st):
    ix, iy, _ = IN
    px = ix + 2.6 - min(1.0, t / 1.6) * 1.8
    walking = t < 1.6
    it, an = pose(lib, 'ten', (px, iy + 0.2), yaw=-math.pi / 2 if walking else 0.0, t=t, expr='smug',
                  arms=('swing', 'swing') if walking else ('hip', 'down'), legs='walk' if walking else 'stand',
                  walk=t * 5.5)
    w, _ = wife(lib, t, 'happy')
    c_ = drift(t, x.dur, (ix, iy + 0.6, 1.0), 6.0, 5.0, -0.1, 0.05, 0.08, 0.05, 40)
    return room_shot(lib, t, t, c_, it + w, dof=0.3)


def ten_talk(lib, t, expr='talk', arms=('point', 'hip')):
    return pose(lib, 'ten', (IN[0] + 0.8, IN[1] + 0.2), yaw=0.35, t=t, expr=expr, arms=arms, talk=True)


def s_safe(lib, t, x, st):
    k, since, d = which(x, t, 7)
    if k == 0:
        it, an = ten_talk(lib, t, 'talk', ('point', 'face'))
        w, _ = wife(lib, t, 'side_eye')
        c_ = drift(since, d, (IN[0] + 0.0, IN[1] + 0.6, 1.0), 4.6, 4.0, 0.15, 0.25, 0.06, 0.04, 38)
        return room_shot(lib, t, since, c_, it + w, dof=0.4)
    items, ans = thieves(lib, t, (2.4, 3.5), 0.0, ('starry', 'starry'), legs='kneel', gap=0.9)
    c_ = drift(since, d, (2.4, 3.4, 0.9), 3.6, 3.0, math.pi + 0.35, math.pi + 0.25, 0.05, 0.03, 38)
    return night_shot(lib, t, since, c_, items + garden(lib), dof=0.6, moon=None, light='tn_night')


def s_hide(lib, t, x, st):
    k, since, d = which(x, t, 4)
    it, an = ten_talk(lib, t, 'smug_grin' if k else 'talk', ('point_up', 'hip'))
    w, _ = wife(lib, t, 'grin' if k else 'side_eye')
    if k == 0:
        c_ = drift(since, d, tuple(np.array(an['head']) - np.array([0, 0, 0.1])), 2.4, 2.0, -0.4, -0.3, 0.0, 0.0, 34)
        return room_shot(lib, t, since, c_, it + w, dof=0.9)
    c_ = drift(since, d, (IN[0] - 0.4, IN[1] + 0.8, 0.8), 4.8, 4.2, 0.1, 0.0, 0.06, 0.04, 38)
    return room_shot(lib, t, since, c_, it + w, dof=0.4)


def carried(lib, t, at, yaw, expr='smug', lid=0.0, legs='walk'):
    it, an = pose(lib, 'ten', at, yaw=yaw, t=t, expr=expr, arms=('front', 'front'), legs=legs, walk=t * 5,
                  lean=0.12)
    c = np.array(an['chest'])
    fwd = np.array([math.sin(yaw), -math.cos(yaw), 0.0])
    return it + chest(lib, chain(T(*(c + fwd * 0.35 - np.array([0, 0, 0.35]))), Rz(yaw)), lid=lid), an


def s_box(lib, t, x, st):
    k, since, d = which(x, t, 6, 10)
    if k == 0:
        it, an = pose(lib, 'ten', (IN[0] + 0.5, IN[1] + 0.4), yaw=0.0, t=t, expr='smug_grin', arms=('reach', 'down'),
                      lean=0.25)
        h = np.array(an['hand_l'])
        drop = (since * 2.0) % 1.0
        rk = P3.rock(lib, T(h[0], h[1], h[2] - drop * 0.6), s=0.15, seed=4)
        c_ = drift(since, d, (IN[0] + 0.3, IN[1] - 0.2, 0.5), 3.4, 2.9, 0.4, 0.3, 0.25, 0.2, 38)
        return room_shot(lib, t, since, c_, it + rk + chest(lib, T(IN[0] + 0.3, IN[1] - 0.3, 0), lid=1.0,
                                                            rocks=True), dof=0.5)
    wx, wy, _ = WELL
    if k == 1:
        y = 3.4 + 0.9 * since
        it, an = carried(lib, t, (wx - 1.6, y), UP + 0.4)
        c_ = drift(since, d, (wx - 1.4, y + 0.5, 0.9), 6.5, 5.5, math.pi - 0.6, math.pi - 0.5, 0.1, 0.08, 40)
        return night_shot(lib, t, since, c_, it + well(lib) + garden(lib), dof=0.3)
    u = min(1.0, since / 0.6)
    it, an = pose(lib, 'ten', (wx - 1.1, wy), yaw=-math.pi / 2, t=t, expr='smug_grin',
                  arms=('front', 'front') if u < 1 else ('down', 'down'))
    bz = 1.3 - 4.0 * max(0.0, since - 0.6) ** 2 * 4
    box = chest(lib, chain(T(wx, wy, bz), Rz(0.3)), lid=0.0) if bz > -6 else []
    c_ = drift(since, d, (wx - 0.4, wy, 0.9), 4.4, 4.0, -1.0, -0.9, 0.1, 0.12, 40)
    return night_shot(lib, t, since, c_, it + box + well(lib) + hiding(lib, t), dof=0.3, moon=None)


def s_splash(lib, t, x, st):
    wx, wy, _ = WELL
    c_ = cam((wx + 0.05, wy - 0.15, 1.4), (wx + 0.05, wy, -6.0), 40)
    items = well(lib, -6.0) + F.puffs(lib, (wx, wy, -5.9), t, n=8, size=0.3, col='#BFE4FF', life=0.9, rise=0.6,
                                      spread=1.5)
    if t < 0.2:
        items += chest(lib, chain(T(wx, wy, -5.0 - 5 * t), Rz(0.3)))
    return shot(lib, t, t, c_, items, dof=0.0, light='tn_night')


def s_bed(lib, t, x, st):
    off = 1.0 - min(1.0, max(0.0, (t - 1.0) / 0.3))
    c_ = drift(t, x.dur, (0.0, 2.0, 1.8), 16.0, 14.0, math.pi + 0.35, math.pi + 0.3, 0.15, 0.12, 42)
    return night_shot(lib, t, t, c_, garden(lib) + well(lib), dof=0.0, windows=off, moon=(-0.2, 0.6))


def s_crept(lib, t, x, st):
    wx, wy, _ = WELL
    y = BUSH_Y - 1.0 - 1.1 * t
    items, _ = thieves(lib, t, (wx - 0.5, y), 0.0, ('evil', 'suspicious'), (('front', 'front'), ('front', 'down')),
                       legs='walk', walk=t * 4, lean=0.25)
    c_ = drift(t, x.dur, (wx - 0.5, y, 0.8), 6.0, 5.0, -0.7, -0.6, 0.12, 0.1, 40)
    return night_shot(lib, t, t, c_, items + well(lib) + garden(lib), dof=0.3, windows=0.0)


def pulling(lib, t, expr=('determined', 'determined'), fx=((), ()), dawn=False, rope=0.5):
    wx, wy, _ = WELL
    p = 0.5 + 0.5 * math.sin(t * 3.5)
    items = []
    for k, (who, dx) in enumerate((('th1', -1.2), ('th2', 1.25))):
        pk = p if k == 0 else 1 - p
        it, _ = pose(lib, who, (wx + dx, wy - 0.25), yaw=math.pi / 2 * (1 if k == 0 else -1) * -1, t=t + k,
                     expr=expr[k], arms=('up', 'hold') if pk > 0.5 else ('hold', 'up'), lean=0.1 * pk, fx=fx[k])
        items += it
    return items + well(lib, -6.0 - 2.0 * rope, 0.2 + 0.5 * p, wheel=t * 3)


def s_pulling(lib, t, x, st):
    k, since, d = which(x, t, 6)
    wx, wy, _ = WELL
    if k == 0:
        it, an = pose(lib, 'th1', (wx, wy - 1.05), yaw=UP, t=t, expr='shock', arms=('hold', 'hold'), lean=0.35)
        c_ = cam((wx, wy + 1.6, 1.0), (wx, wy - 0.9, 1.0), 40)
        c_ = move(since, d, c_, cam((wx, wy + 1.3, 1.1), (wx, wy - 0.9, 1.0), 36))
        return night_shot(lib, t, since, c_, it + well(lib), dof=0.6, windows=0.0, moon=None)
    c_ = drift(since, d, (wx, wy, 1.1), 6.0, 5.2, 0.15, 0.05, 0.1, 0.08, 40)
    return night_shot(lib, t, since, c_, pulling(lib, t) + garden(lib), dof=0.3, windows=0.0)


def s_bucket(lib, t, x, st):
    k, since, d = which(x, t, 2)
    wx, wy, _ = WELL
    bz = -1.0 + min(1.0, since / 0.6) * 2.0
    items = well(lib, -6.2, bz + 0.45) + bucket(lib, T(wx + 0.22, wy, bz), s=1.1)
    c_ = drift(since, d, (wx + 0.22, wy, 1.0), 2.2, 1.9, 0.5 - 1.0 * k, 0.4 - 1.0 * k, 0.15, 0.12, 38)
    return night_shot(lib, t, since, c_, items + pulling(lib, t)[:0], dof=0.6, windows=0.0, moon=None)


def pourer(lib, t, at, who='th2', wet=0.0, tilt=1.0):
    it, an = pose(lib, who, at, yaw=-0.4, t=t, expr='determined', arms=('front', 'front'), lean=0.15, fx=('sweat',))
    c = np.array(an['chest'])
    b = bucket(lib, chain(T(c[0] + 0.25, c[1] - 0.35, c[2] - 0.2), Ry(-1.6 * tilt)), full=False)
    stream = (lib.mesh('tn_stream', lambda: geo.cylinder(0.05, 1.0, 10)), chain(T(c[0] + 0.62, c[1] - 0.35, 0.0),
                                                                              S(1, 1, max(0.05, c[2] - 0.3))),
              dict(tint=(0.45, 0.7, 0.95), unlit=True, emit=(0.15, 0.25, 0.4), edges=0.0))
    return it + b + ([stream] if tilt > 0.6 else [])


def s_poured(lib, t, x, st):
    k, since, d = which(x, t, 5)
    wet = 0.15 + 0.35 * t / x.dur
    if k == 0:
        items = pourer(lib, t, (-2.5, 8.0))
        c_ = drift(since, d, (-2.3, 7.8, 0.8), 4.0, 3.4, -0.5, -0.4, 0.45, 0.4, 38)
        return night_shot(lib, t, since, c_, items + garden(lib, 0.1, wet), dof=0.5, windows=0.0, moon=None)
    items = pourer(lib, t, (-3.5, 11.0)) + pourer(lib, t + 1, (1.0, 6.0), 'th1')
    c_ = drift(since, d, (0.0, 9.5, 0.4), 16.0, 14.0, math.pi + 0.5, math.pi + 0.4, 0.55, 0.5, 42)
    return night_shot(lib, t, since, c_, items + garden(lib, 0.15, wet) + well(lib), dof=0.0, windows=0.0)


def s_night(lib, t, x, st):
    u = t / x.dur
    items = pulling(lib, t, ('dead', 'sleep'), (('sweat',), ('sweat',)), rope=0.6 + 0.3 * u)
    c_ = drift(t, x.dur, (WELL[0], WELL[1], 1.0), 9.0, 8.0, math.pi + 0.6, math.pi + 0.5, 0.2, 0.18, 42)
    return night_shot(lib, t, t, c_, items + garden(lib, 0.4, 0.6 + 0.3 * u), dof=0.2, windows=0.0,
                      moon=(0.4 - 0.4 * u, 0.6 - 0.1 * u))


def s_reached(lib, t, x, st):
    k, since, d = which(x, t, 4)
    wx, wy, _ = WELL
    if k == 0:
        c_ = drift(since, d, (0.0, 8.0, 1.0), 15.0, 13.0, math.pi + 0.3, math.pi + 0.2, 0.2, 0.15, 42)
        return shot(lib, t, since, c_, pulling(lib, t, ('dead', 'sleep'), rope=0.95) + garden(lib, 0.75, 1.0),
                    dof=0.0)
    bz = -1.2 + min(1.0, since / 1.0) * 2.0
    items = pulling(lib, t, ('starry', 'starry'), rope=1.0)
    items += chest(lib, chain(T(wx, wy, bz), Rz(0.3)))
    c_ = drift(since, d, (wx, wy, 1.2), 6.5, 5.8, -0.3, -0.2, 0.25, 0.22, 38)
    return shot(lib, t, since, c_, items, dof=0.5)


BOXP = WELL + np.array([0.0, -1.6, 0.0])


def kneel_two(lib, t, expr, arms=(('front', 'front'), ('front', 'front'))):
    items = []
    for k, (who, dx) in enumerate((('th1', -0.6), ('th2', 0.65))):
        it, _ = pose(lib, who, (BOXP[0] + dx, BOXP[1] + 0.55), yaw=0.0, t=t + k, expr=expr[k], arms=arms[k],
                     legs='kneel', lean=0.15)
        items += it
    return items


def s_opened(lib, t, x, st):
    lid = min(1.0, max(0.0, (t - 1.2) / 0.5))
    items = kneel_two(lib, t, ('starry', 'starry')) + chest(lib, T(*BOXP), lid=lid, rocks=True)
    c_ = drift(t, x.dur, tuple(BOXP + np.array([0, 0.2, 0.5])), 3.4, 2.8, 0.35, 0.25, 0.42, 0.38, 38)
    return shot(lib, t, t, c_, items + garden(lib, 0.8, 1.0), dof=0.5)


def s_rocks(lib, t, x, st):
    c_ = cam(tuple(BOXP + np.array([0.0, -0.45, 1.0])), tuple(BOXP + np.array([0, 0.05, 0.3])), 40)
    c_ = move(t, x.dur, c_, cam(tuple(BOXP + np.array([0.0, -0.35, 0.8])), tuple(BOXP + np.array([0, 0.05, 0.3])),
                                36))
    return shot(lib, t, t, c_, chest(lib, T(*BOXP), lid=1.0, rocks=True), dof=0.5)


def s_thanks(lib, t, x, st):
    k, since, d = which(x, t, 2)
    items = kneel_two(lib, t, ('dead', 'dead') if k == 0 else ('scared', 'scared')) + chest(lib, T(*BOXP), 1.0, True)
    if k == 0:
        c_ = drift(since, d, tuple(BOXP + np.array([0, 0.5, 0.8])), 3.2, 2.8, -0.2, -0.1, 0.35, 0.3, 38)
        return shot(lib, t, since, c_, items + garden(lib, 0.8, 1.0), dof=0.5)
    it, _ = pose(lib, 'ten', (DOOR[0], DOOR[1] + 0.4), yaw=UP, t=t, expr='smile', arms=('wave', 'hip'))
    c_ = cam(tuple(BOXP + np.array([0.6, 2.0, 1.0])), (0.0, DOOR[1], 1.2), 40)
    return shot(lib, t, since, c_, items + it + garden(lib, 0.8, 1.0), dof=0.3)


def s_door(lib, t, x, st):
    it, an = pose(lib, 'ten', (DOOR[0], DOOR[1] + 0.4), yaw=UP, t=t, expr='smile', arms=('cross', 'cross'))
    w, _ = pose(lib, 'wife', (DOOR[0] + 1.0, DOOR[1] + 0.3), yaw=UP - 0.3, t=t, expr='grin', arms=('hip', 'hip'))
    c_ = drift(t, x.dur, (0.4, DOOR[1] + 0.4, 1.0), 5.0, 4.0, math.pi + 0.15, math.pi + 0.05, 0.05, 0.03, 40)
    return shot(lib, t, t, c_, it + w + garden(lib, 0.85, 1.0), dof=0.5)


def s_weeks(lib, t, x, st):
    k, since, d = which(x, t, 5)
    it, an = pose(lib, 'ten', (DOOR[0], DOOR[1] + 0.4), yaw=UP, t=t, expr='happy', arms=('point', 'hip'), talk=True)
    if k == 0:
        h = np.array(an['head'])
        c_ = drift(since, d, tuple(h), 2.4, 2.0, math.pi - 0.35, math.pi - 0.25, 0.0, -0.02, 34)
        return shot(lib, t, since, c_, it, dof=0.9)
    items = kneel_two(lib, t, ('nervous', 'nervous'), (('down', 'down'), ('face', 'down')))
    c_ = drift(since, d, (0.0, 9.0, 0.5), 15.0, 13.0, math.pi + 0.35, math.pi + 0.25, 0.32, 0.28, 42)
    return shot(lib, t, since, c_, it + items + chest(lib, T(*BOXP), 1.0, True) + garden(lib, 1.0, 1.0) + well(lib),
                dof=0.0)


def s_ran(lib, t, x, st):
    items = []
    for k, (who, dx) in enumerate((('th1', -0.8), ('th2', 0.8))):
        it, _ = pose(lib, who, (0.5 + 0.7 * dx, BOXP[1] + 1.0 + 2.4 * t), yaw=UP, t=t + k, expr='scared',
                     arms=('up', 'up'), legs='run')
        items += it
    for who, dx, ex in (('ten', 0.0, 'laugh'), ('wife', 1.0, 'laugh')):
        it, _ = pose(lib, who, (DOOR[0] + dx, DOOR[1] + 0.4), yaw=UP, t=t, expr=ex, arms=('hip', 'hip'),
                     lean=-0.1 + 0.05 * math.sin(t * 12))
        items += it
    c_ = drift(t, x.dur, (0.5, 6.0, 1.0), 12.0, 13.0, math.pi + 0.2, math.pi + 0.15, 0.2, 0.22, 42)
    return shot(lib, t, t, c_, items + chest(lib, T(*BOXP), 1.0, True) + garden(lib, 1.0, 1.0) + well(lib), dof=0.1)


SET_OF = dict(drought=_set_day, well=_set_day, shadows=_set_night, guards=_set_night, inside=_both, safe=_both,
              hide=_both, box=_both, splash=_set_night, bed=_set_night, crept=_set_night, pulling=_set_night,
              bucket=_set_night, poured=_set_night, night=_set_night, reached=_set_dawn, opened=_set_dawn,
              rocks=_set_dawn, thanks=_set_dawn, door=_set_dawn, weeks=_set_dawn, ran=_set_dawn)
SCENES = {k: dict(set=v, draw=globals()['s_' + k]) for k, v in SET_OF.items()}
