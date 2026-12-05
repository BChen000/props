"""Urashima Taro: one scene per narration line in the no-outline look, cut on the caption beats.

Places (metres, Z up): the beach and his old village at the origin (the sea at +Y, thatched huts at -Y), the same
beach 300 years later at NEW (other houses, other people) and the sea palace at PAL (blue water light, coral, red
pillars). The turtle is built here from ellipsoids.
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
from shots import cam, move, drift, which, shot, pose, face_to, plane  # noqa: E402

_m = MC._m
NEW = np.array([200.0, 0.0, 0.0])
PAL = np.array([600.0, 0.0, 0.0])
SHORE = 6.0                                   # the waterline (y)
SEA = math.pi                                 # yaw facing the sea (+Y)

MC.LOOKS.update({
    'taro': dict(hat='douli', hat_col='#D8A447', hair='short', hair_col='#1E1A1C', outfit='robe', top='#2E5EA8',
                 extra=dict(collar='#F4F0E6', sash='#C8342A'), bottom='#3A3A44', build='regular', seed=301),
    'taro_old': dict(hat='douli', hat_col='#D8A447', hair='long', hair_col='#F2F4F8', outfit='robe', top='#2E5EA8',
                     extra=dict(collar='#F4F0E6', sash='#C8342A'), bottom='#3A3A44', build='regular',
                     face=dict(beard=True, beard_col='#F2F4F8', mustache='walrus', mustache_col='#F2F4F8',
                               wrinkles=True), seed=301),
    'otohime': dict(hat=None, hair='long', hair_col='#1E1A1C', bun=True, outfit='robe', top='#E86A9A',
                    extra=dict(collar='#F4F0E6', sash='#E8B83A', hem='#B84A7A'), build='regular',
                    face=dict(blush=True), seed=303),
    'kidA': dict(hat=None, hair='short', hair_col='#1E1A1C', bun=True, outfit='robe', top='#5A8A4A',
                 extra=dict(collar='#F4F0E6', sash='#4A3A2A'), build='kid', seed=305),
    'kidB': dict(hat=None, hair='bob', hair_col='#2A2020', outfit='robe', top='#B8564A',
                 extra=dict(collar='#F4F0E6', sash='#3A2A22'), build='kid', seed=307),
    'kidC': dict(hat=None, hair='short', hair_col='#1E1A1C', outfit='robe', top='#C8A04A',
                 extra=dict(collar='#F4F0E6', sash='#3A2A22'), build='kid', seed=309),
    'elder': dict(hat='flatcap', hat_col='#5A4A3A', hair='short', hair_col='#D8DCE4', outfit='robe', top='#6A4A7A',
                  extra=dict(collar='#E8E2D4', sash='#3A2A22'), build='short',
                  face=dict(mustache='walrus', mustache_col='#D8DCE4', wrinkles=True), seed=311),
    'new1': dict(hat='bowler', hat_col='#2A2A30', hair='short', hair_col='#3A2A20', outfit='robe', top='#3A6A8A',
                 extra=dict(collar='#F4F0E6', sash='#E8B83A'), build='regular', seed=313),
    'new2': dict(hat=None, hair='long', hair_col='#8A5A34', outfit='robe', top='#E8B83A',
                 extra=dict(collar='#F4F0E6', sash='#2E5EA8'), build='short', face=dict(blush=True), seed=315),
    'new3': dict(hat='cap', hat_col='#C8342A', hair='short', hair_col='#1E1A1C', outfit='robe', top='#4A8A6A',
                 extra=dict(collar='#F4F0E6', sash='#3A2A22'), build='slim', seed=317),
})

stage.LIGHT['ur_water'] = dict(sun_dir=(-0.2, -0.3, 0.92), sun_col=(1.1, 1.4, 1.6), amb_top=(0.3, 0.5, 0.7),
                               amb_bot=(0.2, 0.32, 0.45), sky=None, fog_col=(0.12, 0.42, 0.62), fog_d=0.04,
                               fog_start=6, fog_max=0.75, ramp=(-0.45, 0.85), shadow=dict(radius=16.0, soft=2.6))
stage.LIGHT['ur_dusk'] = dict(sun_dir=(0.2, 0.9, 0.3), sun_col=(2.2, 1.35, 0.85), amb_top=(0.44, 0.36, 0.6),
                              amb_bot=(0.34, 0.24, 0.24), sky='toon:dawn', fog_col=(0.92, 0.66, 0.62), fog_d=0.003,
                              fog_start=60, fog_max=0.4, ramp=(-0.45, 0.85), shadow=dict(radius=16.0, soft=2.4))


# ---------------------------------------------------------------- props
def turtle(lib, M, t=0.0, swim=0.0, look_up=0.0, s=1.0):
    M = np.asarray(M) @ S(s)
    out = [(lib.mesh('ur_shell', lambda: geo.ellipsoid(0.75, 0.95, 0.38, 28, 16)), M @ T(0, 0, 0.3),
            _m('#4E8A3A', spec=0.3)),
           (lib.mesh('ur_belly', lambda: geo.ellipsoid(0.7, 0.9, 0.14, 24, 10)), M @ T(0, 0, 0.18), _m('#E8D8A0'))]
    for k, (x, y) in enumerate(((0.0, 0.0), (-0.35, 0.35), (0.35, 0.35), (-0.35, -0.3), (0.35, -0.3))):
        out.append((lib.mesh('ur_scute', lambda: geo.ellipsoid(0.22, 0.22, 0.05, 14, 8)), M @ T(x, y, 0.62 - 0.12 *
                                                                                                (k > 0)),
                    _m('#3A6E2A')))
    head = M @ chain(T(0, -1.05, 0.38 + 0.1 * look_up), Rx(-0.3 * look_up))
    out.append((lib.mesh('ur_head', lambda: geo.ellipsoid(0.26, 0.32, 0.24, 18, 12)), head, _m('#8AB860')))
    for sx in (-1, 1):
        out.append((lib.mesh('ur_eye', lambda: geo.sphere(0.07, 10, 8)), head @ T(sx * 0.14, -0.2, 0.1), _m('#FFFFFF')))
        out.append((lib.mesh('ur_pup', lambda: geo.sphere(0.04, 8, 6)), head @ T(sx * 0.15, -0.26, 0.11), _m('#141414')))
    for sx in (-1, 1):
        for sy, ln in ((-1, 0.55), (1, 0.35)):
            a = 0.5 * math.sin(t * 6 * (swim + 0.3) + sx * sy)
            out.append((lib.mesh(f'ur_fl{ln}', lambda ln=ln: geo.ellipsoid(ln, 0.18, 0.05, 14, 8)),
                        M @ chain(T(sx * 0.65, sy * 0.55, 0.22), Rz(sx * sy * 0.5), Ry(sx * a), T(sx * ln * 0.7, 0, 0)),
                        _m('#8AB860')))
    return out


def lbox(lib, M, lid=0.0):
    M = np.asarray(M)
    out = [(lib.mesh('ur_box', lambda: geo.rbox(0.3, 0.3, 0.22, 0.02, center=(0, 0, 0.11))), M, _m('#1E1A1C', spec=0.9,
                                                                                                    shin=60)),
           (lib.mesh('ur_cord', lambda: geo.box(0.32, 0.04, 0.24, center=(0, 0, 0.11))), M, _m('#C8342A'))]
    out.append((lib.mesh('ur_lid', lambda: geo.rbox(0.32, 0.32, 0.06, 0.02, center=(0, 0.16, 0.03))),
                M @ chain(T(0, -0.16, 0.22), Rx(-lid * 1.8)), _m('#C8342A', spec=0.8)))
    return out


def fish(lib, M, col):
    M = np.asarray(M)
    return [(lib.mesh('ur_fish', lambda: geo.ellipsoid(0.3, 0.09, 0.16, 16, 10)), M, _m(col, spec=0.6)),
            (lib.mesh('ur_ftail', lambda: geo.ellipsoid(0.12, 0.02, 0.12, 12, 8)), M @ T(-0.36, 0, 0), _m(col))]


def school(lib, t, center, n=10, r=2.0, dance=0.0):
    out = []
    for k in range(n):
        a = t * (0.6 + 0.4 * dance) + k / n * 2 * math.pi
        z = center[2] + 0.4 * math.sin(t * 3 + k) + dance * 0.5 * math.sin(t * 6 + k * 1.3)
        p = (center[0] + r * math.cos(a), center[1] + r * math.sin(a), z)
        out += fish(lib, chain(T(*p), Rz(a + math.pi / 2), Rx(dance * 0.5 * math.sin(t * 8 + k))),
                    ['#F2A03A', '#E8504A', '#F2D43A', '#5AC8E8'][k % 4])
    return out


def bubbles(lib, t, center, n=20, seed=2):
    rng = np.random.default_rng(seed)
    m = lib.mesh('ur_bub', lambda: geo.sphere(1.0, 10, 8))
    out = []
    for k in range(n):
        ph = (t * rng.uniform(0.2, 0.4) + rng.uniform()) % 1.0
        out.append((m, chain(T(center[0] + rng.uniform(-3, 3), center[1] + rng.uniform(-2, 2), center[2] + ph * 6),
                             S(0.05 + 0.04 * rng.uniform())), _m('#D8F4FF', spec=1.0, alpha=0.6)))
    return out


def sea(lib, base):
    m = lib.mesh('ur_sea', lambda: geo.plane(400, 300, 1, 1, center=(0, 150, 0)))
    return [(m, T(base[0], SHORE, 0.05), _m('#2E8AD0', spec=0.9, shin=60, edges=0.0)),
            (lib.mesh('ur_foam', lambda: geo.plane(400, 0.8, 1, 1, center=(0, 0.4, 0))), T(base[0], SHORE, 0.06),
             _m('#F4F8FC', edges=0.0))]


def _hut(lib, M, wall='#C8A878', roof='#B89A5A'):
    M = np.asarray(M)
    return [(lib.mesh('ur_hutb', lambda: geo.box(3.0, 2.6, 2.0, center=(0, 0, 1.0))), M, _m(wall)),
            (lib.mesh('ur_hutr', lambda: geo.lathe([(0, 1.6), (2.4, 0.0), (0.0, 0.0)], n=4)), M @ chain(T(0, 0, 2.0),
                                                                                                    Rz(math.pi / 4)),
             _m(roof)),
            (lib.mesh('ur_hutd', lambda: geo.box(0.8, 0.05, 1.4, center=(0, 0, 0.7))), M @ T(0, -1.32, 0),
             _m('#4E3422'))]


def _house(lib, M, wall, roof):
    M = np.asarray(M)
    return [(lib.mesh('ur_hsb', lambda: geo.box(4.0, 3.2, 3.0, center=(0, 0, 1.5))), M, _m(wall)),
            (lib.mesh('ur_hsr', lambda: geo.lathe([(0, 1.2), (3.4, 0.1), (3.4, 0.0), (0.0, 0.0)], n=4)),
             M @ chain(T(0, 0, 3.0), Rz(math.pi / 4)), _m(roof)),
            (lib.mesh('ur_hsr2', lambda: geo.lathe([(0, 0.8), (2.0, 0.0), (0.0, 0.0)], n=4)),
             M @ chain(T(0, 0, 4.2), Rz(math.pi / 4)), _m(roof)),
            (lib.mesh('ur_hsd', lambda: geo.box(1.0, 0.05, 1.8, center=(0, 0, 0.9))), M @ T(0, -1.62, 0),
             _m('#2A2A30'))]


# ---------------------------------------------------------------- sets
def _world(lib):
    items = []
    for base in (np.zeros(3), NEW):
        items.append(plane(lib, f'ur_sand{base[0]}', 400, 200, (base[0], -94, 0), 'sand', 0.2, base='#E8CC94'))
        items += sea(lib, base)
        rng = np.random.default_rng(3)
        for k in range(6):
            items += P3.rock(lib, T(base[0] + rng.uniform(-30, 30), rng.uniform(-6, 4), 0.1), s=rng.uniform(0.6, 1.4),
                             seed=k)
    for k, x in enumerate((-12, -6, 0, 6, 12)):          # the old village: thatched huts
        items += _hut(lib, chain(T(x, -16 - 2 * (k % 2), 0), Rz(math.pi)))
    for k, x in enumerate((-14, -7, 0, 7, 14)):          # the new one: tall houses with tiled roofs, lanterns
        items += _house(lib, chain(T(NEW[0] + x, -17 - 2 * (k % 2), 0), Rz(math.pi)),
                        ['#F4ECDC', '#E8DCC8', '#F0E2C8', '#E2D0B4', '#F4F0E6'][k], ['#3A4A5A', '#5A3A3A'][k % 2])
        items += P3.lamp_post(lib, T(NEW[0] + x + 3.4, -12.0, 0), on=0.4)
    # the sea palace
    px, py, _ = PAL
    items.append(plane(lib, 'ur_seabed', 200, 200, (px, py, 0), 'sand', 0.2, base='#C8B890'))
    for k in range(8):
        a = (k + 0.5) / 8 * 2 * math.pi
        items.append((lib.mesh('ur_pillar', lambda: geo.cylinder(0.35, 6.0, 16)),
                      T(px + 6.0 * math.cos(a), py + 10.0 + 4.0 * math.sin(a), 0), _m('#D83A3A')))
    items.append((lib.mesh('ur_proof', lambda: geo.lathe([(0, 2.5), (8.5, 0.3), (8.5, 0.0), (0, 0)], n=8)),
                  T(px, py + 10.0, 6.0), _m('#2E8A7A', spec=0.5)))
    items.append((lib.mesh('ur_dome', lambda: geo.sphere(80.0, 32, 16)), T(px, py, 0), _m('#2A7AB0', unlit=True, edges=0.0, cast=False, recv=False)))
    items.append((lib.mesh('ur_pfloor', lambda: geo.cylinder(7.0, 0.4, 32)), T(px, py + 10.0, 0), _m('#F4E8D0')))
    rng = np.random.default_rng(9)
    for k in range(30):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(9, 30)
        p = (px + r * math.cos(a), py + 8 + r * math.sin(a))
        h = rng.uniform(1.5, 4.0)
        if k % 2:
            items.append((lib.mesh(f'ur_weed{k}', lambda h=h, k=k: geo.tube([(0, 0, 0), (0.3, 0, h * 0.4),
                                                                             (-0.2, 0.1, h * 0.75), (0.2, 0, h)],
                                                                            0.08, n=6)), T(p[0], p[1], 0), _m('#3EA85A')))
        else:
            items.append((lib.mesh('ur_coral', lambda: geo.sphere(1.0, 14, 10)), chain(T(p[0], p[1], 0.2), S(
                rng.uniform(0.6, 1.2), rng.uniform(0.6, 1.2), rng.uniform(0.6, 1.4))),
                          _m(['#F27A9A', '#F2A03A', '#B85AE8'][k % 3])))
    tab = (px, py + 9.0)
    items.append((lib.mesh('ur_table', lambda: geo.box(4.0, 1.4, 0.5, center=(0, 0, 0.6))), T(*tab, 0.4), _m('#8A3A2A')))
    for k in range(5):
        items.append((lib.mesh('ur_dish', lambda: geo.lathe([(0, 0), (0.35, 0.02), (0.4, 0.12), (0, 0.05)], n=20)),
                      T(tab[0] - 1.6 + 0.8 * k, tab[1], 1.27), _m('#F4F0E6')))
        items.append((lib.mesh('ur_food', lambda: geo.ellipsoid(0.22, 0.18, 0.12, 14, 8)),
                      T(tab[0] - 1.6 + 0.8 * k, tab[1], 1.36), _m(['#F2864A', '#F4F0E6', '#E8504A', '#9AC84A',
                                                                    '#F2D43A'][k])))
    return items, dict(light='sunny')


# ---------------------------------------------------------------- people
def taro(lib, at, yaw, t, old=False, **kw):
    return pose(lib, 'taro_old' if old else 'taro', at, yaw=yaw, t=t, **kw)


def riding(lib, at, yaw, t, z=0.0, swim=1.0, expr='joy', tilt=0.0):
    M = chain(T(at[0], at[1], z), Rz(yaw), Rx(tilt))
    tu = turtle(lib, M, t, swim=swim, s=1.3)
    hp = M @ np.array([0, 0.15, 0.85, 1.0])
    it, an = taro(lib, (hp[0], hp[1]), yaw, t, z=hp[2] - 0.45, sit=0.45, expr=expr, arms=('front', 'front'))
    return tu + it, an


# ---------------------------------------------------------------- scenes
def s_saved(lib, t, x, st):
    k, since, d = which(x, t, 7)
    tu = turtle(lib, chain(T(0.0, 2.0, 0), Rz(0.4)), t, s=1.0)
    items = []
    for j, (who, p) in enumerate((('kidA', (-1.4, 1.2)), ('kidB', (1.3, 1.0)), ('kidC', (0.2, 3.4)))):
        if k == 1:
            p = (p[0] * 3 + (j - 1) * since * 3, p[1] - since * 5)
        it, _ = pose(lib, who, p, yaw=face_to(p, (0, 2.0)) + (math.pi if k else 0), t=t + j, expr='laugh' if k == 0
                     else 'scared', arms=('point', 'hip') if k == 0 else ('up', 'up'), legs='run' if k else 'stand',
                     walk=t * 10 if k else None)
        items += it
    tp = (0.4, -1.6) if k == 0 else (0.3, 0.5)
    ti, an = taro(lib, tp, face_to(tp, (0, 2.0)), t, expr='angry' if k == 0 else 'smile',
                  arms=('point', 'hip') if k == 0 else ('front', 'front'))
    c_ = drift(since, d, (0.0, 1.2, 0.6), 7.0, 6.0, math.pi + 0.35, math.pi + 0.25, 0.25, 0.2, 44)
    return shot(lib, t, since, c_, tu + items + ti, dof=0.1)


def s_next(lib, t, x, st):
    u = E.ease(min(1.0, t / max(x.dur * 0.8, 0.5)))
    tp = (0.0, SHORE + 6.0 - 7.0 * u)
    tu = turtle(lib, chain(T(tp[0], tp[1], -0.25 * (1 - u)), Rz(0.0)), t, swim=1.0 - u, look_up=u)
    ti, an = taro(lib, (0.6, -2.5), SEA, t, expr='shock' if u > 0.6 else 'neutral', arms=('down', 'down'))
    c_ = drift(t, x.dur, (0.3, 0.5, 0.5), 7.0, 6.0, math.pi + 0.35, math.pi + 0.25, 0.18, 0.12, 42)
    return shot(lib, t, t, c_, tu + ti, dof=0.1)


def s_princess(lib, t, x, st):
    k, since, d = which(x, t, 3)
    tu = turtle(lib, T(0.0, -1.0, 0), t, look_up=1.0 + 0.2 * math.sin(t * 8))
    if k == 0:
        c_ = drift(since, d, (0.0, -2.0, 0.6), 2.4, 2.0, 0.2, 0.1, 0.25, 0.2, 38)
        return shot(lib, t, since, c_, tu, dof=0.6)
    # the princess, imagined: a glimpse of her palace
    it, an = pose(lib, 'otohime', (PAL[0], PAL[1] + 4.0), yaw=0.0, t=t, expr='smile', arms=('wave', 'down'))
    c_ = drift(since, d, (PAL[0], PAL[1] + 5.0, 1.8), 8.0, 6.5, 0.1, 0.0, 0.08, 0.06, 42)
    return shot(lib, t, since, c_, it + school(lib, t, (PAL[0], PAL[1] + 6, 2.5), n=8) + bubbles(lib, t, PAL),
                dof=0.1, light='ur_water')


def s_down(lib, t, x, st):
    k, since, d = which(x, t, 6)
    if k == 0:
        u = since / max(d, 0.5)
        it, an = riding(lib, (0.0, SHORE + 2.0 + 5.0 * u), SEA, t, z=-1.2 * u, tilt=-0.3 * u)
        c_ = drift(since, d, (0.0, SHORE + 3.0, 0.6), 7.0, 8.0, 0.4, 0.3, 0.2, 0.15, 44)
        return shot(lib, t, since, c_, it, dof=0.1)
    u = since / max(d, 0.5)
    it, an = riding(lib, (PAL[0], PAL[1] - 10 + 8 * u), SEA, t, z=6.0 - 4.5 * u, tilt=-0.15)
    c_ = drift(since, d, (PAL[0], PAL[1] - 4 + 8 * u, 4.0 - 2.0 * u), 12.0, 10.0, -0.4, -0.2, 0.15, 0.1, 46)
    return shot(lib, t, since, c_, it + bubbles(lib, t, PAL) + school(lib, t, (PAL[0], PAL[1] + 3, 3.0)), dof=0.0,
                light='ur_water')


def s_feast(lib, t, x, st):
    k, since, d = which(x, t, 3, 5)
    tab = (PAL[0], PAL[1] + 9.0)
    tp = (tab[0] - 0.8, tab[1] - 1.3)
    it, an = taro(lib, tp, 0.0, t, expr='joy', arms=('cheer', 'hold'), sit=0.7, legs='sit')
    ot, _ = pose(lib, 'otohime', (tab[0] + 1.0, tab[1] - 1.4), yaw=0.0, t=t, expr='smile', arms=('wave', 'down'))
    if k == 0:
        c_ = drift(since, d, (tab[0] - 0.3, tab[1] - 1.2, 1.1), 5.5, 4.8, 0.25, 0.15, 0.32, 0.28, 42)
        return shot(lib, t, since, c_, it + ot + bubbles(lib, t, PAL + np.array([0, 9, 0])), dof=0.3,
                    light='ur_water')
    if k == 1:      # music: the princess's two maids playing drums
        items = []
        for j in (-1, 1):
            p = (tab[0] + j * 2.6, tab[1] - 3.0)
            mi, ma = pose(lib, 'otohime', p, yaw=-j * 0.4, t=t + j, expr='happy',
                          arms=('up', 'front') if math.sin(t * 10 + j) > 0 else ('front', 'up'), scale=0.85)
            items += mi + [(lib.mesh('ur_drum', lambda: geo.cylinder(0.32, 0.5, 20)), T(p[0], p[1] - 0.5, 0.0),
                            _m('#C8342A'))]
        c_ = drift(since, d, (tab[0], tab[1] - 3.0, 0.9), 6.0, 5.2, -0.2, -0.1, 0.15, 0.1, 42)
        return shot(lib, t, since, c_, items, dof=0.2, light='ur_water')
    c_ = drift(since, d, (tab[0], tab[1] - 2.0, 2.4), 6.0, 5.0, 0.3, 0.6, 0.05, 0.05, 44)
    return shot(lib, t, since, c_, school(lib, t, (tab[0], tab[1] - 2.0, 2.4), n=12, r=1.6, dance=1.0) + it,
                dof=0.2, light='ur_water')


def s_missed(lib, t, x, st):
    tp = (PAL[0] + 4.0, PAL[1] + 4.0)
    it, an = taro(lib, tp, -0.4, t, expr='sad', arms=('chin', 'down'), sit=0.4, legs='sit')
    c_ = drift(t, x.dur, tuple(an['head']), 2.6, 2.1, -0.3, -0.2, 0.0, 0.0, 38)
    return shot(lib, t, t, c_, it + bubbles(lib, t, PAL + np.array([4, 4, 0])), dof=0.7, light='ur_water')


def s_gift(lib, t, x, st):
    u = E.ease(min(1.0, t / max(x.dur * 0.6, 0.4)))
    op = (PAL[0] + 0.7, PAL[1] + 1.0)
    tp = (PAL[0] - 0.7, PAL[1] + 1.0)
    ot, oa = pose(lib, 'otohime', op, yaw=face_to(op, tp), t=t, expr='smile', arms=('hold', 'down'))
    it, an = taro(lib, tp, face_to(tp, op), t, expr='happy', arms=('hold', 'hold') if u > 0.9 else ('down', 'down'))
    h0, h1 = np.array(oa['hand_l']), (np.array(an['hand_l']) + np.array(an['hand_r'])) / 2
    bp = h0 + (h1 - h0) * u
    c_ = drift(t, x.dur, tuple(bp), 3.0, 2.4, 0.0, 0.1, 0.12, 0.1, 38)
    return shot(lib, t, t, c_, ot + it + lbox(lib, T(*(bp - np.array([0, 0, 0.12])))), dof=0.5, light='ur_water')


def s_never(lib, t, x, st):
    op = (PAL[0] + 0.7, PAL[1] + 1.0)
    ot, oa = pose(lib, 'otohime', op, yaw=face_to(op, (PAL[0] - 0.7, PAL[1] + 1.0)), t=t, expr='worried',
                  arms=('point_up', 'down'), talk=True)
    c_ = drift(t, x.dur, tuple(oa['head']), 1.8, 1.5, -0.6, -0.5, 0.0, 0.0, 36)
    return shot(lib, t, t, c_, ot, dof=0.9, light='ur_water')


def s_home(lib, t, x, st):
    u = E.ease(min(1.0, t / max(x.dur, 0.5)))
    it, an = riding(lib, (NEW[0], SHORE + 10.0 - 9.0 * u), 0.0, t, z=-0.25 * (1 - u), expr='happy')
    it += lbox(lib, T(*an['hand_l']) @ T(0, -0.1, -0.1))
    c_ = drift(t, x.dur, (NEW[0], SHORE + 2.0, 0.8), 10.0, 8.0, 0.15, 0.05, 0.18, 0.12, 44)
    return shot(lib, t, t, c_, it, dof=0.0, light='golden')


STRANGERS = [('new1', (-3.0, -9.0)), ('new2', (2.5, -8.0)), ('new3', (5.5, -11.0)), ('new1', (-6.5, -12.0))]


def s_different(lib, t, x, st):
    tp = (NEW[0], -2.0)
    it, an = taro(lib, tp, 0.0, t, expr='worried', arms=('down', 'down'))
    it += lbox(lib, T(*an['hand_l']) @ T(0, -0.1, -0.1))
    c_ = move(t, x.dur, cam((NEW[0] + 1.0, 4.0, 2.6), (NEW[0], -14.0, 2.0), 46),
              cam((NEW[0] - 1.0, 3.2, 2.4), (NEW[0], -14.0, 2.2), 44))
    return shot(lib, t, t, c_, it, dof=0.0, light='golden')


def s_face(lib, t, x, st):
    items = []
    tp = (NEW[0], -6.5)
    for j, (who, p) in enumerate(STRANGERS):
        q = (NEW[0] + p[0], p[1])
        i2, _ = pose(lib, who, q, yaw=face_to(q, tp), t=t + j, expr='suspicious', arms=('cross', 'cross'))
        items += i2
    it, an = taro(lib, tp, 0.6 * math.sin(t * 1.5), t, expr='nervous', arms=('down', 'down'))
    c_ = drift(t, x.dur, (NEW[0], -7.5, 1.0), 7.0, 6.0, -0.3, 0.3, 0.2, 0.15, 44)
    return shot(lib, t, t, c_, items + it, dof=0.1, light='golden')


ELDER = (NEW[0] - 1.0, -11.0)
TARO2 = (NEW[0] + 0.0, -10.0)


def s_asked(lib, t, x, st):
    el, ea = pose(lib, 'elder', ELDER, yaw=face_to(ELDER, TARO2), t=t, expr='neutral', arms=('behind', 'behind'))
    it, an = taro(lib, TARO2, face_to(TARO2, ELDER), t, expr='worried', arms=('front', 'down'), talk=True)
    c_ = drift(t, x.dur, ((ELDER[0] + TARO2[0]) / 2, (ELDER[1] + TARO2[1]) / 2, 1.1), 4.0, 3.4, 0.3, 0.2, 0.05,
               0.04, 40)
    return shot(lib, t, t, c_, el + it, dof=0.3, light='golden')


def s_frowned(lib, t, x, st):
    k, since, d = which(x, t, 3)
    el, ea = pose(lib, 'elder', ELDER, yaw=face_to(ELDER, TARO2), t=t, expr='suspicious' if k == 0 else 'worried',
                  arms=('behind', 'behind') if k == 0 else ('point', 'behind'), talk=k == 1)
    c_ = drift(since, d, tuple(ea['head']), 1.8 if k == 0 else 2.6, 1.5 if k == 0 else 2.2, 2.3, 2.4, 0.0, 0.0, 36)
    return shot(lib, t, since, c_, el, dof=0.9, light='golden')


def s_years(lib, t, x, st):
    it, an = taro(lib, TARO2, face_to(TARO2, ELDER), t, expr='shock', arms=('face', 'face'))
    c_ = move(t, x.dur, cam(np.array(an['head']) + np.array([-1.5, -1.2, 0.0]), an['head'], 40),
              cam(np.array(an['head']) + np.array([-0.6, -0.5, 0.0]), an['head'], 34))
    return shot(lib, t, t, c_, it, dof=0.9, light='golden')


SAND = (NEW[0] + 0.5, SHORE - 2.0)


def s_sat(lib, t, x, st):
    it, an = taro(lib, SAND, SEA, t, expr='sad', arms=('hold', 'hold'), sit=0.3, legs='sit')
    bp = (np.array(an['hand_l']) + np.array(an['hand_r'])) / 2
    c_ = drift(t, x.dur, (SAND[0], SAND[1] + 1.0, 0.7), 6.0, 5.0, math.pi + 0.5, math.pi + 0.4, 0.15, 0.12, 42)
    return shot(lib, t, t, c_, it + lbox(lib, T(*(bp - np.array([0, 0, 0.12])))), dof=0.2, light='ur_dusk')


def _sitting(lib, t, old=False, expr='worried', lid=0.0):
    it, an = taro(lib, SAND, SEA, t, old=old, expr=expr, arms=('hold', 'hold'), sit=0.3, legs='sit')
    bp = (np.array(an['hand_l']) + np.array(an['hand_r'])) / 2
    return it, an, lbox(lib, T(*(bp - np.array([0, 0, 0.12]))), lid=lid), bp


def s_opened(lib, t, x, st):
    u = E.ease(min(1.0, t / max(x.dur * 0.7, 0.3)))
    it, an, bx, bp = _sitting(lib, t, expr='nervous', lid=u)
    c_ = drift(t, x.dur, tuple(bp + np.array([0, 0, 0.1])), 1.6, 1.3, math.pi + 0.3, math.pi + 0.2, 0.35, 0.3, 36)
    return shot(lib, t, t, c_, it + bx, dof=0.7, light='ur_dusk')


def s_cloud(lib, t, x, st):
    it, an, bx, bp = _sitting(lib, t, expr='shock', lid=1.0)
    pf = []
    for j in range(5):
        pf += F.puffs(lib, tuple(bp + np.array([0, 0, 0.3 + 0.35 * j])), t - j * 0.18, n=8, size=0.35 + 0.08 * j,
                      seed=j, life=2.5, rise=0.8, spread=1.0 + 0.3 * j)
    c_ = drift(t, x.dur, tuple(bp + np.array([0, 0, 0.6])), 3.6, 3.0, math.pi + 0.3, math.pi + 0.2, 0.15, 0.12, 40)
    return shot(lib, t, t, c_, it + bx + pf, dof=0.3, light='ur_dusk')


def s_old(lib, t, x, st):
    old = t > 0.35
    it, an, bx, bp = _sitting(lib, t, old=old, expr='shock' if old else 'shock', lid=1.0)
    pf = F.puffs(lib, tuple(np.array(an['head'])), t, n=10, size=0.4, seed=9, life=0.8, rise=0.3, spread=1.2)
    c_ = drift(t, x.dur, tuple(an['head']), 2.0, 1.6, math.pi + 0.2, math.pi + 0.15, 0.0, 0.0, 36)
    return shot(lib, t, t, c_, it + bx + pf, dof=0.8, light='ur_dusk')


def s_holding(lib, t, x, st):
    it, an, bx, bp = _sitting(lib, t, old=True, expr='sad', lid=1.0)
    c_ = drift(t, x.dur, (SAND[0], SAND[1] + 3.0, 1.0), 6.0, 14.0, math.pi + 0.6, math.pi + 0.2, 0.15, 0.3, 44)
    return shot(lib, t, t, c_, it + bx, dof=0.0, light='ur_dusk')


SCENES = {k: dict(set=_world, draw=globals()['s_' + k]) for k in (
    'saved', 'next', 'princess', 'down', 'feast', 'missed', 'gift', 'never', 'home', 'different', 'face', 'asked',
    'frowned', 'years', 'sat', 'opened', 'cloud', 'old', 'holding')}
