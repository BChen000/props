"""The Blue Jackal: one scene per narration line, cut like The Pearl Vase (a new set-up every 1-2 s on the caption
beats, slow push-ins and drifts) in its no-outline look, with the ball-head animals of ../myth-kit/mythcast.py.

Places (metres, Z up): the jungle clearing at the origin (the king's rock, a banyan, big trees; by day and by night),
the town at TW (mud houses, a wall and the dyer's yard with its vats and drying cloth; at night and at dawn) and the
pack's hill at HILL (where the jackals howl at the full moon).
Each scene is dict(set=..., draw=fn); fn(lib, t, x, st) returns a shot dict for ../ballhead-toon/episode3d.py.
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import look  # noqa: E402,F401  (no-outline people, soft set, sans captions: before stage is used)
sys.path.insert(0, os.path.join(HERE, '..', 'myth-kit'))
sys.path.insert(0, os.path.join(HERE, '..', 'ballhead-toon'))
import castle3d as C  # noqa: E402
import episode3d as E  # noqa: E402
import fx3d as F  # noqa: E402
import geo  # noqa: E402
import mythcast as MC  # noqa: E402
import props3d as P3  # noqa: E402
import shots as SH  # noqa: E402
import stage  # noqa: E402
from geo import T, S, Rx, Ry, Rz, chain  # noqa: E402
from shots import cam, move, drift, which, shot, pose, face_to, moon_for  # noqa: E402

_m = MC._m

# ---------------------------------------------------------------- places
THRONE = np.array([0.0, 6.0, 0.0])            # the king's rock in the clearing (he faces -Y)
ROCK_TOP = 1.05
TW = np.array([300.0, 0.0, 0.0])              # the town
VAT = TW + np.array([3.0, 6.0, 0.0])          # the blue vat in the dyer's yard
WALL_Y = TW[1] + 3.0                          # the yard wall he jumps (runs along X)
HILL = np.array([30.0, 140.0, 0.0])           # the pack's hill, far behind the clearing
HILL_H = 14.0
HILL_R = (34.0, 22.0)


def hill_z(x, y):
    dx, dy = (x - HILL[0]) / HILL_R[0], (y - HILL[1]) / HILL_R[1]
    return HILL_H * math.sqrt(max(0.0, 1.0 - dx * dx - dy * dy))

# ---------------------------------------------------------------- lights
stage.LIGHT['jg_day'] = dict(sun_dir=(-0.4, -0.45, 0.8), sun_col=(1.85, 1.65, 1.3), amb_top=(0.38, 0.46, 0.6),
                             amb_bot=(0.26, 0.26, 0.16), sky='toon:day', fog_col=(0.6, 0.78, 0.7), fog_d=0.006,
                             fog_start=25, fog_max=0.5, ramp=(-0.45, 0.85), shadow=dict(radius=12.0, soft=2.2))
stage.LIGHT['jg_night'] = dict(sun_dir=(0.35, 0.55, 0.75), sun_col=(0.55, 0.62, 1.05), amb_top=(0.24, 0.28, 0.55),
                               amb_bot=(0.10, 0.10, 0.22), sky='toon:night', fog_col=(0.10, 0.13, 0.3), fog_d=0.012,
                               fog_start=14, fog_max=0.65, ramp=(-0.45, 0.85), rim=0.35, rim_col=(0.6, 0.7, 1.0),
                               shadow=dict(radius=10.0, soft=2.5), head_lit_mul=1.5, head_shade_mul=1.3)
stage.LIGHT['tw_night'] = dict(sun_dir=(0.3, 0.5, 0.8), sun_col=(0.5, 0.58, 1.0), amb_top=(0.26, 0.28, 0.5),
                               amb_bot=(0.14, 0.12, 0.2), sky='toon:night', fog_col=(0.12, 0.13, 0.3), fog_d=0.01,
                               fog_start=12, fog_max=0.6, ramp=(-0.45, 0.85), rim=0.3, rim_col=(0.6, 0.7, 1.0),
                               shadow=dict(radius=9.0, soft=2.5), head_lit_mul=1.5, head_shade_mul=1.3)
stage.LIGHT['tw_dawn'] = dict(sun_dir=(-0.6, -0.4, 0.45), sun_col=(2.2, 1.6, 1.1), amb_top=(0.46, 0.44, 0.66),
                              amb_bot=(0.36, 0.28, 0.24), sky='toon:dawn', fog_col=(0.9, 0.72, 0.7), fog_d=0.006,
                              fog_start=20, fog_max=0.5, ramp=(-0.45, 0.85), shadow=dict(radius=10.0, soft=2.4))


# ---------------------------------------------------------------- sets
def _plane(lib, key, w, d, center, **mat):
    return (lib.mesh(key, lambda: geo.plane(w, d, 1, 1, center=center)), np.eye(4), mat)


JUNGLE_LEAVES = ['#2E8A3E', '#3E9A4A', '#4AA040', '#2A7A3A']


def banyan(lib, M):
    M = np.asarray(M)
    bark = _m('#6A4A32')
    items = [(lib.mesh('bj_banyan_trunk', lambda: geo.cylinder(1.3, 6.0, 20, r2=0.9)), M, bark)]
    ltex = lib.tex('grass', base='#2E8A3E', light='#6AB84A', dark='#1E5A2A', seed=33)
    blob = lib.mesh('bj_banyan_blob', lambda: P3.leaf_blob_mesh(5))
    rng = np.random.default_rng(4)
    for k in range(9):
        a = k / 9 * 2 * math.pi
        r = rng.uniform(3.0, 6.0)
        p = (r * math.cos(a), r * math.sin(a) * 0.7, 6.5 + rng.uniform(-0.5, 1.2))
        items.append((blob, M @ chain(T(*p), S(rng.uniform(2.6, 3.4), rng.uniform(2.2, 2.8), rng.uniform(1.6, 2.2))),
                      dict(tex=ltex, uvx=(0, 0, 2.0, 2.0), tint=(1, 1, 1), edges=1.0, ramp=(-0.25, 0.45))))
        for j in range(2):
            rx, ry = p[0] * rng.uniform(0.5, 1.0), p[1] * rng.uniform(0.5, 1.0)
            root = lib.mesh(f'bj_root{k}{j}', lambda rx=rx, ry=ry: geo.tube([(rx, ry, 6.0), (rx * 1.03, ry, 3.0),
                                                                              (rx * 1.05, ry, 0.0)], 0.07, n=6))
            items.append((root, M, bark))
    return items


def _jungle(lib, night=False):
    items = [_plane(lib, 'bj_ground', 500, 500, (0, 100, 0), tex=lib.tex('grass', base='#4E8E2E', light='#7DB848',
                                                                         dark='#2E6420', seed=7),
                    wsc=0.22, tint=(1, 1, 1), edges=0.0)]
    items += banyan(lib, T(THRONE[0] - 1.5, THRONE[1] + 6.5, 0))
    rock = lib.mesh('bj_rock', lambda: geo.recompute_normals(dict(geo.sphere(1.0, 28, 18), pos=(
        geo.sphere(1.0, 28, 18)['pos'] * np.array([1.0, 1.0, 1.0])).astype(np.float32))))
    items.append((rock, chain(T(THRONE[0], THRONE[1], 0.0), S(1.6, 1.2, ROCK_TOP)), _m('#8A8276', spec=0.05)))
    items.append((lib.mesh('bj_rocktop', lambda: geo.cylinder(1.05, 0.06, 28)), T(THRONE[0], THRONE[1], ROCK_TOP - 0.05),
                  _m('#C8342A', edges=0.0)))
    rng = np.random.default_rng(11)
    for k in range(46):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(11, 46)
        x, y = THRONE[0] + r * math.cos(a), THRONE[1] + 4 + r * math.sin(a)
        if y < THRONE[1] - 16 and abs(x) < 8:
            continue
        items += P3.tree(lib, chain(T(x, y, 0), Rz(rng.uniform(0, 6))), s=rng.uniform(1.9, 3.2),
                         leaf=JUNGLE_LEAVES[k % 4], trunk='#5A3A24', seed=int(rng.integers(100)))
    for k in range(26):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(6, 14)
        x, y = THRONE[0] + r * math.cos(a), THRONE[1] + r * math.sin(a)
        if y < THRONE[1] - 3 and abs(x) < 6:
            continue
        items += P3.bush(lib, T(x, y, 0), s=rng.uniform(1.4, 2.4), leaf=JUNGLE_LEAVES[k % 4], seed=k)
    flower = lib.mesh('bj_flower', lambda: geo.sphere(0.09, 10, 8))
    for k in range(60):
        x, y = rng.uniform(-10, 10), rng.uniform(-8, 12)
        items.append((flower, T(x, y, 0.06), _m(['#F25A8A', '#F2C23A', '#F4F0F0', '#B85AE8'][k % 4], edges=0.0)))
    hill = lib.mesh('bj_hill', lambda: geo.sphere(1.0, 40, 20))
    items.append((hill, chain(T(*HILL), S(HILL_R[0], HILL_R[1], HILL_H)), _m('#2E5E3A' if night else '#4E8E3A',
                                                                          edges=0.0)))
    for k, (x, y, sx, sz, col) in enumerate(((-120, 220, 120, 40, '#4E8E4A'), (120, 240, 140, 50, '#5A9A4A'),
                                             (0, 320, 200, 80, '#6E9AB8'))):
        items.append((hill, chain(T(x, y, -sz * 0.35), S(sx, sx * 0.6, sz)), _m(col, edges=0.0, recv=False,
                                                                                 cast=False)))
    return items


def _jungle_day(lib):
    return _jungle(lib, False), dict(light='jg_day')


def _jungle_night(lib):
    return _jungle(lib, True), dict(light='jg_night')


def vat(lib, M, dye='#1E3EA8', r=0.9, h=1.0):
    M = np.asarray(M)
    pot = lib.mesh(f'bj_vat:{r}:{h}', lambda: geo.lathe([(0, 0), (r * 0.8, 0), (r, h * 0.35), (r * 1.02, h * 0.8),
                                                         (r * 0.92, h), (r * 0.86, h), (r * 0.94, h * 0.8),
                                                         (r * 0.9, h * 0.35), (0, 0.04)], n=40))
    return [(pot, M, _m('#B8683E', spec=0.1)),
            (lib.mesh(f'bj_dye:{r}', lambda: geo.disc(r * 0.88, 36, 0.0)), M @ T(0, 0, h * 0.86),
             _m(dye, spec=0.9, shin=60, edges=0.0))]


def cloth(lib, M, col, w=1.2, h=1.6, sway=0.0):
    m = lib.mesh(f'bj_cloth:{w}:{h}', lambda: geo.plane(w, 0.02, 1, 1, center=(0, 0, 0)))
    q = lib.mesh(f'bj_clothq:{w}:{h}', lambda: geo.quad(w, h, center=(0, 0, -h / 2)))
    return [(q, np.asarray(M) @ Rx(sway), _m(col, edges=0.0))]


def _town(lib, dawn=False):
    tx, ty, _ = TW
    items = [_plane(lib, 'bj_town_ground', 200, 200, (tx, ty + 40, 0), tex=lib.tex('dirt', base='#B08A62'),
                    wsc=0.3, tint=(1, 1, 1), edges=0.0)]
    for k, (dx, dy, rz, wall, roof) in enumerate(((-8.0, -6.0, 0.0, '#E8C08A', '#A8502E'),
                                                  (-14.0, 2.0, 0.3, '#F0D2A0', '#B8603A'),
                                                  (10.0, -4.0, -0.2, '#E4B07A', '#9A4A2A'),
                                                  (14.0, 8.0, -0.4, '#F2D8AE', '#A8502E'),
                                                  (-6.0, 14.0, 0.1, '#E8C08A', '#B8603A'))):
        items += P3.house(lib, chain(T(tx + dx, ty + dy, 0), Rz(rz)), w=5.0, d=4.0, h=3.0, wall=wall, roof=roof,
                          door='#5A7AA8', trim='#F4F0E6', seed=k)
    wall = lib.mesh('bj_wall', lambda: geo.box(10.0, 0.5, 1.6, center=(0, 0, 0.8)))
    items.append((wall, T(tx + 2.0, WALL_Y, 0), dict(tex=lib.tex('plaster', base='#E2C49A'), wsc=0.5, tint=(1, 1, 1),
                                                     edges=1.0)))
    items += vat(lib, T(*VAT), '#1E3EA8', 0.95, 1.05)
    items += vat(lib, T(*(VAT + np.array([2.4, 1.2, 0]))), '#C8342A', 0.75, 0.9)
    items += vat(lib, T(*(VAT + np.array([-2.2, 1.6, 0]))), '#E8B02A', 0.75, 0.9)
    for k, col in enumerate(('#1E3EA8', '#E8B02A', '#C8342A', '#2E9A6A', '#B85AA8')):
        items += cloth(lib, T(tx + 1.0 + k * 1.4, ty + 9.5, 2.6), col)
    items.append((lib.mesh('bj_line', lambda: geo.xform(geo.cylinder(0.015, 8.0, 6), Ry(math.pi / 2))),
                  T(tx + 0.0, ty + 9.5, 2.62), _m('#5A4A3A')))
    for x in (tx - 0.2, tx + 7.8):
        items.append((lib.mesh('bj_pole', lambda: geo.cylinder(0.06, 2.8, 8)), T(x, ty + 9.5, 0), _m('#6A4A30')))
    return items


def _town_night(lib):
    return _town(lib), dict(light='tw_night')


def _town_dawn(lib):
    return _town(lib, True), dict(light='tw_dawn')


LANTERNS = [TW + np.array(p) for p in ((-5.5, -3.6, 2.4), (6.5, -1.6, 2.4), (0.5, 3.4, 2.2))]


def town_lights(lib, c_, t):
    spr, lamps = [], []
    for k, p in enumerate(LANTERNS):
        spr += F.flame(lib, c_, tuple(p), t, size=0.28, seed=k + 2)
        lamps.append(dict(pos=tuple(p + np.array([0, 0, 0.3])), col=(2.6, 1.5, 0.6), range=8.0))
    return spr, lamps


# ---------------------------------------------------------------- props
def platter(lib, M):
    M = np.asarray(M)
    items = [(lib.mesh('bj_plate', lambda: geo.cylinder(0.3, 0.04, 28)), M, _m(MC.GOLD, spec=0.9))]
    fruit = lib.mesh('bj_fruit', lambda: geo.sphere(0.08, 12, 8))
    for k, (x, y, col) in enumerate(((-0.12, 0.0, '#F2A23A'), (0.1, 0.05, '#E83A3A'), (0.0, -0.12, '#7AC23A'),
                                     (0.14, -0.1, '#F2C23A'), (-0.08, 0.13, '#B83A8A'))):
        items.append((fruit, M @ T(x, y, 0.1), _m(col, spec=0.5)))
    items.append((lib.mesh('bj_banana', lambda: geo.tube([(-0.12, 0, 0), (0, 0.04, 0.04), (0.12, 0.08, 0)], 0.04,
                                                          n=8)), M @ T(0.0, 0.0, 0.18), _m('#F2D23A')))
    return items


def leaf_fan(lib, M):
    M = np.asarray(M)
    return [(lib.mesh('bj_fan_stick', lambda: geo.cylinder(0.02, 0.9, 8)), M, _m('#6A4A30')),
            (lib.mesh('bj_fan_leaf', lambda: geo.ellipsoid(0.2, 0.025, 0.32, 20, 12)), M @ T(0, 0, 1.15),
             _m('#3EA04A'))]


def bone(lib, M):
    M = np.asarray(M)
    return [(lib.mesh('bj_bone', lambda: geo.merge(geo.xform(geo.cylinder(0.03, 0.3, 10, z0=-0.15), Ry(math.pi / 2)),
                                                   *[geo.xform(geo.sphere(0.045, 10, 8), T(sx * 0.15, sy * 0.03, 0))
                                                     for sx in (-1, 1) for sy in (-1, 1)])), M, _m('#F4EEDC'))]


def footprints(lib, pts, a=1.0):
    fp = lib.mesh('bj_foot', lambda: geo.disc(1.0, 16, 0.0))
    return [(fp, chain(T(p[0], p[1], 0.02), Rz(p[2] if len(p) > 2 else 0), S(0.17, 0.26, 1)),
             _m('#3A78FF', edges=0.0, unlit=True, emit=(0.25, 0.55, 1.8))) for p in pts]


def king(lib, t, at=None, z=None, yaw=0.0, expr='smug', arms=('hip', 'hip'), sit=True, **kw):
    at = (THRONE[0], THRONE[1] - 0.05) if at is None else at
    z = ROCK_TOP if z is None else z
    if sit:
        return pose(lib, 'jackal_king', at, yaw=yaw, t=t, z=z, expr=expr, arms=arms, sit=0.3, **kw)
    return pose(lib, 'jackal_king', at, yaw=yaw, t=t, z=z, expr=expr, arms=arms, **kw)


COURT = [('lion', (-1.35, 3.3), None), ('tiger', (1.35, 3.2), None), ('elephant', (-2.3, 5.4), None),
         ('monkey', (2.1, 4.9), None), ('deer', (0.1, 2.0), None)]


def court(lib, t, expr='neutral', legs='stand', skip=(), bob=0.0, look=None, only=None, face=None):
    """The animals in a V before the king's rock, facing the rock (or the point face)."""
    items = []
    tgt = (THRONE[0], THRONE[1]) if face is None else face
    for k, (who, at, yw) in enumerate(COURT):
        if who in skip or (only and who not in only):
            continue
        yw = face_to(at, tgt)
        sc = 1.45 if who == 'elephant' else (1.2 if who == 'lion' else 1.0)
        it, _ = pose(lib, who, at, yaw=yw, t=t + k, expr=expr, legs=legs, scale=sc,
                     lean=bob * 0.1 * math.sin(t * 9 + k), look=look or (0, 0))
        items += it
    return items


# ---------------------------------------------------------------- 0-2: the hook
def s_hook(lib, t, x, st):
    k, since, d = which(x, t, 8)
    kit, an = king(lib, t, expr='smug', arms=('hip', 'hip'))
    if k == 0:      # the clearing: a blue jackal on the king's rock, the animals bowing
        c_ = drift(since, d, (THRONE[0], THRONE[1] - 2.2, 1.0), 9.5, 8.5, 0.22, 0.12, 0.3, 0.26, 46)
        return shot(lib, t, since, c_, kit + court(lib, t, expr='worried', legs='kneel'), dof=0.2)
    c_ = drift(since, d, tuple(an['head']), 2.4, 2.0, 0.1, 0.05, 0.02, 0.02, 38)
    return shot(lib, t, since, c_, kit + court(lib, t, expr='worried', legs='kneel'), dof=0.8)


def s_blue(lib, t, x, st):
    kit, an = king(lib, t, expr='smug_grin', arms=('hip', 'chin'))
    c_ = drift(t, x.dur, tuple(an['head']), 1.35, 1.15, -0.15, -0.1, 0.0, 0.0, 36)
    return shot(lib, t, t, c_, kit, dof=1.0)


def s_breakfast(lib, t, x, st):
    k, since, d = which(x, t, 3)
    u = min(1.0, t / max(x.dur * 0.9, 0.5))
    lp = (THRONE[0] + 0.3, THRONE[1] - 3.4 + 1.6 * u)
    it, an = pose(lib, 'lion', lp, yaw=math.pi + 0.1, t=t, expr='unimpressed', arms=('hold_high', 'hold_high'),
                  legs='walk', walk=t * 6, scale=1.2)
    it += platter(lib, T(*(np.array(an['hand_l']) / 2 + np.array(an['hand_r']) / 2 + np.array([0, 0, 0.05]))))
    kit, ka = king(lib, t, expr='smug_grin', arms=('hip', 'point'))
    if k == 0:
        c_ = drift(since, d, (lp[0], lp[1] + 0.5, 1.4), 6.5, 5.6, 0.55, 0.45, 0.08, 0.06, 42)
        return shot(lib, t, since, c_, it + kit, dof=0.3)
    it, an = pose(lib, 'lion', lp, yaw=0.15, t=t, expr='unimpressed', arms=('hold_high', 'hold_high'), legs='walk',
                  walk=t * 6, scale=1.2)
    it += platter(lib, T(*(np.array(an['hand_l']) / 2 + np.array(an['hand_r']) / 2 + np.array([0, 0, 0.05]))))
    c_ = drift(since, d, tuple(an['head']), 2.4, 2.0, 0.2, 0.15, 0.0, 0.0, 38)
    return shot(lib, t, since, c_, it, dof=0.8)


# ---------------------------------------------------------------- 3-7: the town at night, the vat
def s_scraps(lib, t, x, st):
    k, since, d = which(x, t, 6)
    u = t / max(x.dur, 0.5)
    jp = (TW[0] - 3.0 + 3.0 * u, TW[1] - 2.0)
    it, an = pose(lib, 'jackal', jp, yaw=-math.pi / 2 + 0.3, t=t, expr='smug_grin', arms=('hold', 'down'),
                  legs='walk', walk=t * 9, lean=-0.15)
    it += bone(lib, chain(T(*an['hand_l']), Rz(0.3)))
    if k == 0:      # sneaking down the street with a bone
        c_ = drift(since, d, (jp[0], jp[1], 1.0), 7.5, 6.5, -0.25, -0.15, 0.12, 0.1, 44)
    else:
        c_ = drift(since, d, tuple(an['head']), 1.9, 1.6, -0.6, -0.5, 0.0, 0.0, 38)
    spr, lamps = town_lights(lib, c_, t)
    spr.append(moon_for(lib, c_, 0.25, 0.55, 12.0))
    return shot(lib, t, since, c_, it, sprites=spr, lamps=lamps, dof=0.3 if k == 0 else 0.9)


def dogs(lib, t, at=(0.0, 0.0), yaw=0.0, expr='angry', legs='stand', walk=None, talk=True):
    items = []
    for k, (who, dx) in enumerate((('dog1', -0.55), ('dog2', 0.55))):
        it, _ = pose(lib, who, (at[0] + dx * math.cos(yaw), at[1] + dx * math.sin(yaw)), yaw=yaw, t=t + k * 0.4,
                     expr=expr, arms=('fist', 'fist'), legs=legs, walk=walk, talk=talk)
        items += it
    return items


def s_dogs(lib, t, x, st):
    k, since, d = which(x, t, 4)
    jp = (TW[0], TW[1] - 2.0)
    dp = (TW[0] + 2.2, TW[1] - 3.4)
    if k == 0:      # two dogs blocking the street, growling
        it = dogs(lib, t, dp, yaw=0.9)
        c_ = drift(since, d, (dp[0], dp[1], 0.9), 3.6, 3.1, 0.2, 0.15, 0.05, 0.05, 40)
    else:           # the jackal freezes
        it, an = pose(lib, 'jackal', jp, yaw=-0.9, t=t, expr='shock', arms=('up', 'up'), fx=('sweat',))
        c_ = drift(since, d, tuple(an['head']), 1.7, 1.45, -0.7, -0.6, 0.0, 0.0, 38)
    spr, lamps = town_lights(lib, c_, t)
    return shot(lib, t, since, c_, it, sprites=spr, lamps=lamps, dof=0.6)


def s_ran(lib, t, x, st):
    u = min(1.0, t / max(x.dur, 0.4))
    jx = TW[0] + 2.0 + 0.6 * u
    hop = math.sin(math.pi * min(1.0, u * 1.2)) * 1.8
    jy = WALL_Y - 1.6 + 3.2 * u
    it, an = pose(lib, 'jackal', (jx, jy), yaw=math.pi, z=hop, t=t, expr='scared', arms=('up', 'up'), legs='jump')
    it += dogs(lib, t, (TW[0] + 2.4, WALL_Y - 3.2 + 0.8 * u), yaw=math.pi, legs='run', walk=t * 12)
    c_ = drift(t, x.dur, (TW[0] + 2.3, WALL_Y, 1.5), 5.2, 4.6, -1.25, -1.15, 0.05, 0.04, 44)
    spr, lamps = town_lights(lib, c_, t)
    spr.append(moon_for(lib, c_, -0.2, 0.6, 12.0))
    return shot(lib, t, t, c_, it, sprites=spr, lamps=lamps, dof=0.2)


def s_vat(lib, t, x, st):
    k, since, d = which(x, t, 3)
    splash = x.W[7] - 0.06 if len(x.W) > 7 else 1.2
    items = []
    if t < splash:
        u = min(1.0, t / max(splash, 0.3))
        p = VAT + np.array([0.0, -1.2 * (1 - u), 2.6 - 1.8 * u])
        it, _ = pose(lib, 'jackal', tuple(p[:2]), yaw=0.2, z=p[2], t=t, expr='scared', arms=('up', 'up'), legs='jump',
                     roll=u * 0.8)
        items += it
    else:
        items += F.puffs(lib, tuple(VAT + np.array([0, 0, 1.0])), t - splash, n=10, size=0.45, seed=3, col='#2E5EE0',
                         life=0.9, rise=1.2, spread=1.6)
    if k == 0:
        c_ = drift(since, d, tuple(VAT + np.array([0, 0, 1.6])), 6.0, 5.2, 0.4, 0.3, 0.12, 0.1, 44)
    else:
        c_ = drift(since, d, tuple(VAT + np.array([0, 0, 1.1])), 3.4, 3.0, 0.2, 0.15, 0.3, 0.32, 40)
    spr, lamps = town_lights(lib, c_, t)
    if t >= splash:
        spr += F.sparks(lib, c_, t - splash, tuple(VAT + np.array([0, 0, 1.0])), n=50, seed=4, speed=3.0, life=0.7,
                        size=0.05, key='splash')
    return shot(lib, t, since, c_, items, sprites=spr, lamps=lamps, dof=0.4)


def s_morning(lib, t, x, st):
    k, since, d = which(x, t, 4)
    it, an = pose(lib, 'jackal_blue', tuple((VAT + np.array([0.0, -0.1, 0]))[:2]), yaw=0.1, z=0.55, t=t,
                  expr='shock' if k else 'blank', arms=('front', 'front'), fx=('sweat',))
    drip = []
    for j in range(4):
        ph = (t * 1.6 + j * 0.25) % 1.0
        drip.append((lib.mesh('drop', MC.people.drop_mesh), chain(T(*(np.array(an['hip']) + np.array(
            [-0.15 + 0.1 * j, -0.12, -0.2 - ph * 0.6]))), S(0.035)), _m('#2E5EE0', spec=0.8)))
    if k == 0:
        c_ = drift(since, d, tuple(VAT + np.array([0, 0, 1.5])), 5.5, 4.8, -0.3, -0.25, 0.1, 0.08, 42)
    else:
        c_ = drift(since, d, tuple(an['head']), 1.6, 1.35, 0.25, 0.2, 0.02, 0.02, 38)
    return shot(lib, t, since, c_, it + drip, dof=0.4 if k == 0 else 0.9)


# ---------------------------------------------------------------- 8-12: back in the jungle
ENTRY = (0.4, -2.4)


def s_froze(lib, t, x, st):
    k, since, d = which(x, t, 6)
    u = min(1.0, t / max(x.dur, 0.6))
    jp = (ENTRY[0], ENTRY[1] - 3.0 + 2.0 * u)
    it, an = pose(lib, 'jackal_blue', jp, yaw=math.pi, t=t, expr='nervous', arms=('front', 'front'), legs='walk',
                  walk=t * 5, lean=-0.1)
    if k == 0:      # he tiptoes into the clearing
        c_ = drift(since, d, (jp[0], jp[1] + 1.5, 1.0), 5.0, 4.4, -0.3, -0.25, 0.1, 0.08, 42)
        return shot(lib, t, since, c_, it + court(lib, t, expr='neutral'), dof=0.3)
    c_ = drift(since, d, (THRONE[0], THRONE[1] - 2.0, 1.0), 8.5, 7.8, math.pi - 0.25, math.pi - 0.18, 0.22, 0.2,
               46)                                                                         # they all freeze
    it, _ = pose(lib, 'jackal_blue', ENTRY, yaw=math.pi, t=t, expr='nervous', arms=('front', 'front'))
    return shot(lib, t, since, c_, it + court(lib, t, expr='shock', face=ENTRY), dof=0.2)


def s_never(lib, t, x, st):
    k, since, d = which(x, t, 4)
    who = ['tiger', 'elephant'][k]
    at = [c[1] for c in COURT if c[0] == who][0]
    yw = face_to(at, ENTRY)
    sc = 1.45 if who == 'elephant' else 1.0
    it, an = pose(lib, who, at, yaw=yw, t=t, expr='shock', scale=sc, arms=('face', 'face'))
    c_ = drift(since, d, tuple(an['head']), 1.9 * sc, 1.6 * sc, yw + 0.3 * (1 if k else -1),
               yw + 0.25 * (1 if k else -1), 0.0, 0.0, 38)
    return shot(lib, t, since, c_, it, dof=1.0)


def s_chest(lib, t, x, st):
    u = E.ease(min(1.0, t / max(x.dur * 0.6, 0.4)))
    it, an = pose(lib, 'jackal_blue', ENTRY, yaw=0.0, t=t, expr='smug', arms=('hip', 'hip'), lean=0.18 * u,
                  squash=0.08 * u)
    c_ = drift(t, x.dur, (ENTRY[0], ENTRY[1], 1.0), 2.8, 2.4, 0.3, 0.25, 0.0, 0.0, 40)
    return shot(lib, t, t, c_, it, dof=0.8)


def s_gods(lib, t, x, st):
    k, since, d = which(x, t, 5)
    kit, an = king(lib, t, expr='wide_grin', arms=('cheer', 'cheer'), sit=False, talk=True, legs='wide')
    kit = [(m, M, mt) for m, M, mt in kit]
    if k == 0:
        c_ = drift(since, d, tuple(an['head']), 2.2, 1.9, 0.1, 0.05, -0.12, -0.1, 38)
        return shot(lib, t, since, c_, kit, dof=0.8)
    c_ = drift(since, d, (THRONE[0], THRONE[1] - 1.0, 1.8), 8.5, 7.5, 0.0, 0.05, -0.02, -0.02, 44)
    spr = F.burst(lib, c_, tuple(an['head']), dist=3.0, size=7.0, t=t, col='#FFE6A0')
    return shot(lib, t, since, c_, kit + court(lib, t, expr='shock'), sprites=spr, dof=0.2)


def s_believed(lib, t, x, st):
    kit, an = king(lib, t, expr='smug_grin', arms=('hip', 'hip'), sit=False)
    c_ = drift(t, x.dur, (THRONE[0], THRONE[1] - 2.2, 1.0), 9.0, 8.2, -0.3, -0.2, 0.32, 0.28, 46)
    return shot(lib, t, t, c_, kit + court(lib, t, expr='happy', legs='kneel'), dof=0.2)


# ---------------------------------------------------------------- 13-15: the royal life
def s_lion(lib, t, x, st):
    kit, ka = king(lib, t, expr='smug', arms=('hip', 'point'))
    lp = (THRONE[0] + 0.2, THRONE[1] - 1.9)
    it, an = pose(lib, 'lion', lp, yaw=math.pi, t=t, expr='unimpressed', arms=('hold_high', 'hold_high'), legs='kneel',
                  scale=1.2)
    it += platter(lib, T(*(np.array(an['hand_l']) / 2 + np.array(an['hand_r']) / 2 + np.array([0, 0, 0.05]))))
    c_ = drift(t, x.dur, (THRONE[0] + 0.1, THRONE[1] - 1.0, 1.3), 4.4, 3.8, 0.75, 0.65, 0.05, 0.04, 40)
    return shot(lib, t, t, c_, kit + it, dof=0.4)


def s_tiger(lib, t, x, st):
    kit, ka = king(lib, t, expr='happy', arms=('hip', 'hip'))
    tp = (THRONE[0] + 1.25, THRONE[1] + 0.5)
    sw = math.sin(t * 7) * 0.35
    it, an = pose(lib, 'tiger', tp, yaw=-0.8, t=t, expr='unimpressed', arms=('hold_high', 'down'))
    it += leaf_fan(lib, chain(T(*an['hand_l']), Ry(-0.5 + sw)))
    c_ = drift(t, x.dur, (THRONE[0] + 0.55, THRONE[1] + 0.1, 1.6), 4.4, 3.9, 0.15, 0.1, 0.03, 0.02, 40)
    return shot(lib, t, t, c_, kit + it, dof=0.5)


def s_elephant(lib, t, x, st):
    u = t / max(x.dur, 0.5)
    ep = (THRONE[0] - 5.0 + 4.0 * u, THRONE[1] - 4.0)
    it, an = pose(lib, 'elephant', ep, yaw=-math.pi / 2, t=t, expr='unimpressed', legs='walk', walk=t * 4,
                  scale=1.45)
    top = an['top']
    kit, ka = pose(lib, 'jackal_king', (top[0], top[1]), yaw=-math.pi / 2 + 0.6, t=t, z=top[2] - 0.12,
                   expr='happy', arms=('wave', 'hip'), sit=0.3)
    c_ = drift(t, x.dur, (ep[0] + 0.3, ep[1], 2.2), 5.6, 5.0, -0.05, 0.05, 0.04, 0.03, 44)
    return shot(lib, t, t, c_, it + kit, dof=0.2)


# ---------------------------------------------------------------- 16-19: the problem, the banishment
def s_problem(lib, t, x, st):
    kit, an = king(lib, t, expr='worried', arms=('chin', 'hip'))
    c_ = drift(t, x.dur, tuple(an['head']), 1.5, 1.3, -0.2, -0.15, 0.0, 0.0, 38)
    return shot(lib, t, t, c_, kit, dof=1.0)


EDGE = (THRONE[0] - 6.5, THRONE[1] - 9.0)


def pack(lib, t, at=EDGE, yaw=0.6, expr='suspicious', legs='stand', walk=None, look=(0, 0), arms=('down', 'down'),
         z=None, n=2, mouth=None):
    """The jackal pack (z=None stands them on the ground; on the hill, on its surface)."""
    items = []
    for k, who in enumerate(('pack1', 'pack2', 'pack1')[:n]):
        p = (at[0] + (k - 0.5) * 0.9, at[1] + 0.3 * k)
        zz = (hill_z(*p) - 0.02) if z == 'hill' else (z or 0.0)
        it, _ = pose(lib, who, p, yaw=yaw, t=t + k * 0.5, expr=expr, legs=legs, walk=walk, look=look, arms=arms, z=zz,
                     mouth=mouth)
        items += it
    return items


def s_smell(lib, t, x, st):
    k, since, d = which(x, t, 3)
    it = pack(lib, t, expr='suspicious', look=(0, 0.25 + 0.1 * math.sin(t * 6)))
    if k == 0:
        c_ = drift(since, d, (EDGE[0], EDGE[1], 1.0), 4.2, 3.6, 0.6, 0.5, 0.05, 0.04, 40)
    else:
        c_ = drift(since, d, (EDGE[0] - 0.4, EDGE[1], 1.32), 1.5, 1.3, 0.55, 0.5, 0.0, 0.0, 36)
    return shot(lib, t, since, c_, it, dof=0.8)


def s_banish(lib, t, x, st):
    k, since, d = which(x, t, 5)
    if k == 0:      # the king points them out
        kit, an = king(lib, t, expr='angry', arms=('point', 'hip'), sit=False, talk=True)
        c_ = drift(since, d, tuple(an['head']), 2.4, 2.1, -0.35, -0.3, 0.0, 0.0, 38)
        return shot(lib, t, since, c_, kit, dof=0.8)
    u = since / max(d, 0.6)       # the lion and the tiger chase them out of the jungle
    px = EDGE[0] - 2.0 - 5.0 * u
    it = pack(lib, t, at=(px, EDGE[1] - 1.0), yaw=-math.pi / 2 + 0.3, expr='scared', legs='run', walk=t * 12,
              arms=('up', 'up'))
    li, _ = pose(lib, 'lion', (px + 2.4, EDGE[1] - 0.6), yaw=-math.pi / 2, t=t, expr='angry', legs='run', walk=t * 12,
                 arms=('fist', 'fist'), scale=1.2)
    ti, _ = pose(lib, 'tiger', (px + 3.4, EDGE[1] - 1.6), yaw=-math.pi / 2, t=t, expr='angry', legs='run', walk=t * 12,
                 arms=('fist', 'fist'))
    c_ = drift(since, d, (px + 1.0, EDGE[1] - 1.0, 1.0), 8.0, 7.5, -0.35, -0.45, 0.05, 0.05, 44)
    return shot(lib, t, since, c_, it + li + ti, dof=0.2)


def s_worked(lib, t, x, st):
    kit, an = king(lib, t, expr='happy', arms=('hip', 'chin'), lean=0.12)
    tp = (THRONE[0] + 1.25, THRONE[1] + 0.5)
    it, a2 = pose(lib, 'tiger', tp, yaw=-0.8, t=t, expr='unimpressed', arms=('hold_high', 'down'))
    it += leaf_fan(lib, chain(T(*a2['hand_l']), Ry(-0.5 + math.sin(t * 7) * 0.35)))
    c_ = drift(t, x.dur, (THRONE[0] + 0.4, THRONE[1] + 0.1, 1.5), 5.2, 4.6, -0.2, -0.12, 0.08, 0.06, 42)
    return shot(lib, t, t, c_, kit + it, dof=0.3)


# ---------------------------------------------------------------- 20-27: the full moon
def s_moon(lib, t, x, st):
    u = E.ease(min(1.0, t / max(x.dur, 0.5)))
    c_ = move(t, x.dur, cam((THRONE[0], THRONE[1] - 16.0, 1.6), (THRONE[0], THRONE[1] + 20.0, 10.0), 44),
              cam((THRONE[0], THRONE[1] - 16.0, 1.6), (THRONE[0], THRONE[1] + 20.0, 22.0), 44))
    return shot(lib, t, t, c_, [], sprites=[moon_for(lib, c_, 0.0, 0.1 + 0.35 * u, 22.0)], dof=0.0)


def s_howl(lib, t, x, st):
    k, since, d = which(x, t, 3)
    top = HILL + np.array([0, -3.0, hill_z(HILL[0], HILL[1] - 3.0)])
    it = pack(lib, t, at=(top[0], top[1]), yaw=0.2, expr='sleep', z='hill', look=(0, 1.4), n=3, arms=('down', 'down'),
              mouth='o')
    if k == 0:      # far away on the hill
        c_ = move(since, d, cam((HILL[0] - 6.0, HILL[1] - 60.0, 6.0), top + np.array([0, 0, 3.0]), 22),
                  cam((HILL[0] - 6.0, HILL[1] - 57.0, 6.0), top + np.array([0, 0, 3.0]), 20))
    else:
        c_ = drift(since, d, tuple(top + np.array([0, 0, 1.0])), 5.0, 4.4, 0.2, 0.15, -0.1, -0.08, 40)
    return shot(lib, t, since, c_, it, sprites=[moon_for(lib, c_, 0.1, 0.45, 26.0)], dof=0.0)


def s_twitch(lib, t, x, st):
    jerk = 0.15 * math.sin(min(t, 0.3) * 30) if t < 0.3 else 0.0
    kit, an = king(lib, t, expr='wide', arms=('hip', 'hip'), look=(0.4 + jerk, 0.1), head_tilt=jerk)
    c_ = drift(t, x.dur, tuple(an['head'] + np.array([0, 0, 0.1])), 1.2, 1.05, 0.15, 0.1, 0.0, 0.0, 36)
    return shot(lib, t, t, c_, kit, dof=1.0)


def s_itch(lib, t, x, st):
    kit, an = king(lib, t, expr='nervous', arms=('chin', 'hip'), fx=('sweat',))
    c_ = drift(t, x.dur, tuple(an['head'] + np.array([0, 0, -0.1])), 1.6, 1.4, -0.25, -0.2, 0.0, 0.0, 38)
    return shot(lib, t, t, c_, kit, dof=1.0)


def s_look(lib, t, x, st):
    u = E.ease(min(1.0, t / max(x.dur * 0.6, 0.4)))
    at = [c[1] for c in COURT if c[0] == 'lion'][0]
    yw = face_to(at, (THRONE[0], THRONE[1]))
    it, an = pose(lib, 'lion', at, yaw=yw - 0.9 + 0.9 * u, t=t, expr='suspicious', scale=1.2, look=(0.0, 0.1))
    c_ = drift(t, x.dur, tuple(an['head']), 2.2, 1.8, yw - 0.4, yw - 0.3, 0.0, 0.0, 38)
    return shot(lib, t, t, c_, it, dof=1.0)


def s_held(lib, t, x, st):
    sh = 0.03 * math.sin(t * 40)
    kit, an = king(lib, t, expr='nervous', arms=('face', 'face'), fx=('sweat',), squash=0.04 + 0.02 * math.sin(t * 20),
                   head_tilt=sh)
    c_ = drift(t, x.dur, tuple(an['head']), 1.4, 1.25, 0.1, 0.08, 0.0, 0.0, 36)
    return shot(lib, t, t, c_, kit, dof=1.0)


def s_heldmore(lib, t, x, st):
    sh = 0.06 * math.sin(t * 46)
    kit, an = king(lib, t, expr='nervous', arms=('face', 'face'), fx=('sweat',), squash=0.08 + 0.03 * math.sin(t * 25),
                   head_tilt=sh)
    c_ = drift(t, x.dur, tuple(an['head']), 1.0, 0.9, -0.08, -0.06, 0.0, 0.0, 34)
    return shot(lib, t, t, c_, kit, dof=1.2)


def s_aoo(lib, t, x, st):
    k, since, d = which(x, t, 6)
    up = E.ease(min(1.0, t / 0.5))
    kit, an = king(lib, t, expr='blank' if t > 0.45 else 'nervous', arms=('up', 'up'), sit=False,
                   look=(0, 0.9 * up), mouth='o' if t > 0.45 else None, lean=0.25 * up)
    if k == 0:
        c_ = drift(since, d, tuple(an['head']), 2.0, 1.7, 1.2, 1.1, -0.3, -0.25, 40)
    else:
        c_ = drift(since, d, (THRONE[0], THRONE[1] - 0.2, 2.2), 6.0, 5.5, 0.7, 0.6, -0.28, -0.25, 44)
    return shot(lib, t, since, c_, kit, sprites=[moon_for(lib, c_, -0.15, 0.4, 18.0)], dof=0.4)


def s_silent(lib, t, x, st):
    kit, an = king(lib, t, expr='nervous', arms=('face', 'face'), sit=False, fx=('sweat',))
    c_ = drift(t, x.dur, (THRONE[0], THRONE[1] - 2.2, 1.1), 9.5, 8.8, 0.15, 0.08, 0.26, 0.24, 46)
    return shot(lib, t, t, c_, kit + court(lib, t, expr='unimpressed'), dof=0.2)


def s_nojackal(lib, t, x, st):
    k, since, d = which(x, t, 3)
    at = [c[1] for c in COURT if c[0] == 'lion'][0]
    yw = face_to(at, (THRONE[0], THRONE[1]))
    it, an = pose(lib, 'lion', at, yaw=yw, t=t, expr='angry', arms=('point', 'hip'), scale=1.2, talk=True)
    c_ = drift(since, d, tuple(an['head']), 2.4 if k == 0 else 1.7, 2.0 if k == 0 else 1.5, yw - 0.3 + 0.5 * k,
               yw - 0.25 + 0.5 * k, 0.0, 0.0, 38)
    return shot(lib, t, since, c_, it, dof=1.0)


RUN_PTS = [(THRONE[0] + 0.5 - 0.9 * k, THRONE[1] - 2.5 - 1.3 * k, 0.35 * (-1) ** k) for k in range(14)]


def s_bolted(lib, t, x, st):
    k, since, d = which(x, t, 4)
    u = since / max(d, 0.5)
    if k == 0:      # he bolts, the crown flying off
        jp = (THRONE[0] + 0.3 - 2.5 * u, THRONE[1] - 2.0 - 4.0 * u)
        it, an = pose(lib, 'jackal_blue', jp, yaw=0.5, t=t, expr='scared', legs='run', walk=t * 14,
                      arms=('up', 'up'))
        cr = P3.crown(lib, chain(T(jp[0] + 0.6 * u, jp[1] + 1.2 * u, 1.9 + 1.2 * u - 3.0 * u * u), Ry(u * 6)))
        c_ = drift(since, d, (jp[0], jp[1], 1.0), 5.0, 4.6, 0.4, 0.3, 0.08, 0.06, 42)
        return shot(lib, t, since, c_, it + cr + footprints(lib, RUN_PTS[:int(2 + 5 * u)]), dof=0.3)
    c_ = move(since, d, cam((THRONE[0] + 1.8, THRONE[1] - 1.0, 1.6), (THRONE[0] - 3.0, THRONE[1] - 7.5, 0.0), 44),
              cam((THRONE[0] + 1.5, THRONE[1] - 1.6, 1.5), (THRONE[0] - 3.5, THRONE[1] - 8.5, 0.0), 44))   # the trail
    return shot(lib, t, since, c_, footprints(lib, RUN_PTS), dof=0.3)


def s_color(lib, t, x, st):
    cp = (THRONE[0] - 0.6, THRONE[1] - 3.2)
    cr = P3.crown(lib, chain(T(cp[0], cp[1], 0.0), Rx(1.3), Rz(0.6)))
    c_ = drift(t, x.dur, (cp[0], cp[1], 0.08), 1.5, 1.25, 0.35, 0.25, 0.55, 0.5, 40)
    return shot(lib, t, t, c_, cr + footprints(lib, RUN_PTS[:6]), dof=0.8)


def s_whoyouare(lib, t, x, st):
    top = HILL + np.array([0, -3.0, hill_z(HILL[0], HILL[1] - 3.0)])
    it = pack(lib, t, at=(top[0] - 0.5, top[1]), yaw=0.2, expr='sleep', z='hill', look=(0, 1.4), n=3, mouth='o')
    bp = (top[0] + 1.1, top[1] - 0.3)
    bj, _ = pose(lib, 'jackal_blue', bp, yaw=0.2, t=t, z=hill_z(*bp) - 0.02, expr='sleep', look=(0, 1.4), mouth='o')
    c_ = move(t, x.dur, cam((HILL[0] - 1.0, HILL[1] - 30.0, 16.0), top + np.array([0, 0, 1.2]), 26),
              cam((HILL[0] - 1.0, HILL[1] - 34.0, 16.5), top + np.array([0, 0, 1.5]), 28))
    return shot(lib, t, t, c_, it + bj, sprites=[moon_for(lib, c_, 0.05, 0.42, 26.0)], dof=0.0)


SCENES = {
    'hook': dict(set=_jungle_day, draw=s_hook),
    'blue': dict(set=_jungle_day, draw=s_blue),
    'breakfast': dict(set=_jungle_day, draw=s_breakfast),
    'scraps': dict(set=_town_night, draw=s_scraps),
    'dogs': dict(set=_town_night, draw=s_dogs),
    'ran': dict(set=_town_night, draw=s_ran),
    'vat': dict(set=_town_night, draw=s_vat),
    'morning': dict(set=_town_dawn, draw=s_morning),
    'froze': dict(set=_jungle_day, draw=s_froze),
    'never': dict(set=_jungle_day, draw=s_never),
    'chest': dict(set=_jungle_day, draw=s_chest),
    'gods': dict(set=_jungle_day, draw=s_gods),
    'believed': dict(set=_jungle_day, draw=s_believed),
    'lion': dict(set=_jungle_day, draw=s_lion),
    'tiger': dict(set=_jungle_day, draw=s_tiger),
    'elephant': dict(set=_jungle_day, draw=s_elephant),
    'problem': dict(set=_jungle_day, draw=s_problem),
    'smell': dict(set=_jungle_day, draw=s_smell),
    'banish': dict(set=_jungle_day, draw=s_banish),
    'worked': dict(set=_jungle_day, draw=s_worked),
    'moon': dict(set=_jungle_night, draw=s_moon),
    'howl': dict(set=_jungle_night, draw=s_howl),
    'twitch': dict(set=_jungle_night, draw=s_twitch),
    'itch': dict(set=_jungle_night, draw=s_itch),
    'look': dict(set=_jungle_night, draw=s_look),
    'held': dict(set=_jungle_night, draw=s_held),
    'heldmore': dict(set=_jungle_night, draw=s_heldmore),
    'aoo': dict(set=_jungle_night, draw=s_aoo),
    'silent': dict(set=_jungle_night, draw=s_silent),
    'nojackal': dict(set=_jungle_night, draw=s_nojackal),
    'bolted': dict(set=_jungle_night, draw=s_bolted),
    'color': dict(set=_jungle_night, draw=s_color),
    'whoyouare': dict(set=_jungle_night, draw=s_whoyouare),
}
