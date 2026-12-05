"""Anansi Buys the Stories: one scene per narration line in the no-outline look, cut on the caption beats.

Places (metres, Z up): the village and forest at the origin (grass, trees, palms, Anansi's hut, the fallen palm
branch at BR, the leopard's path and pit at PIT, the hornets' tree at NEST), and the Sky God's court on the clouds at
SKY (his seat at SEAT, the golden box at BOX). Anansi is a small dark spider-person with four extra legs.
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
SKY = np.array([500.0, 0.0, 0.0])
SEAT = SKY + np.array([0.0, 5.0, 0.0])
BOX = SKY + np.array([1.6, 2.2, 0.0])
HUT = np.array([-6.0, 6.0, 0.0])
BR = np.array([4.0, -2.0, 0.0])               # the fallen palm branch, along X
PIT = np.array([-4.0, -12.0, 0.0])
NEST = np.array([10.0, -10.0, 0.0])
AS = 0.62                                     # Anansi's scale
G = 1.7                                       # the Sky God's scale

MC.LOOKS.update({
    'anansi': dict(skin='#3A2E36', hat=None, hair=None, outfit='fur', top='#3A2E36', extra=dict(belly='#C8342A'),
                   build='slim', pants=False, face=dict(nose='#1E161C'), seed=201),
    'skygod': dict(skin='#7A4E36', hat='crown', hat_col='#E8B83A', hair='long', hair_col='#F2F4F8', outfit='robe',
                   top='#E8B83A', extra=dict(collar='#2E8A4A', sash='#C8342A', hem='#2E8A4A'), build='big',
                   face=dict(beard=True, beard_col='#F2F4F8', brow_thick=1.2), seed=203),
    'leopard': dict(skin='#E8B04A', hat='round_ears', hat_col='#E8B04A', hat_trim='#F6E2B8', hair=None, outfit='fur',
                    top='#E8B04A', extra=dict(belly='#F6E2B8', spots='#3A2A1A'), build='regular', pants=False,
                    face=dict(nose='#3A2A1A', muzzle='#F6E2B8', whiskers=True), seed=205),
    'kid1': dict(skin='#6A4430', hair='curly', hair_col='#1E1A1C', hat=None, outfit='robe', top='#2E8A4A',
                 extra=dict(collar='#E8B83A', sash='#C8342A'), build='kid', seed=207),
    'kid2': dict(skin='#5A3A2A', hair='bob', hair_col='#1E1A1C', bun=True, hat=None, outfit='robe', top='#C8342A',
                 extra=dict(collar='#E8B83A', sash='#2E5EA8'), build='kid', seed=209),
    'kid3': dict(skin='#7A5038', hair='short', hair_col='#1E1A1C', hat=None, outfit='robe', top='#E8B83A',
                 extra=dict(collar='#2E8A4A', sash='#3A2A22'), build='kid', seed=211),
})
MC.LOOKS['leopard']['tail'] = None
import shots as _SH  # noqa: E402
_SH.TAILS['leopard'] = ('striped', '#E8B04A', '#3A2A1A')

stage.LIGHT['an_sky'] = dict(sun_dir=(-0.4, -0.5, 0.75), sun_col=(1.9, 1.75, 1.45), amb_top=(0.55, 0.6, 0.8),
                             amb_bot=(0.5, 0.5, 0.56), sky='toon:day', fog_col=(0.85, 0.9, 1.0), fog_d=0.006,
                             fog_start=30, fog_max=0.5, ramp=(-0.45, 0.85), shadow=dict(radius=16.0, soft=2.6))
stage.LIGHT['an_night'] = dict(sun_dir=(-0.3, 0.4, 0.8), sun_col=(0.3, 0.36, 0.7), amb_top=(0.16, 0.18, 0.36),
                               amb_bot=(0.12, 0.1, 0.14), sky=None, fog_col=(0.05, 0.06, 0.13), fog_d=0.03,
                               fog_start=8, fog_max=0.85, ramp=(-0.45, 0.85), shadow=dict(radius=16.0, soft=2.0))


# ---------------------------------------------------------------- props
def palm(lib, M, h=7.0):
    M = np.asarray(M)
    out = [(lib.mesh(f'an_palm{h}', lambda: geo.tube([(0, 0, 0), (0.4, 0, h * 0.5), (1.0, 0, h)], 0.22, n=10)), M,
            _m('#8A6440'))]
    leaf = lib.mesh('an_leaf', lambda: geo.ellipsoid(1.9, 0.38, 0.06, 18, 8))
    for k in range(7):
        a = k / 7 * 2 * math.pi
        out.append((leaf, M @ chain(T(1.0, 0, h), Rz(a), Ry(0.35), T(1.6, 0, 0)), _m('#3E9A3A')))
    return out


def branch(lib, M):
    M = np.asarray(M)
    out = [(lib.mesh('an_branch', lambda: geo.cylinder(0.09, 5.0, 10)), M @ chain(T(0, 0, 0.1), Ry(math.pi / 2)),
            _m('#9A7A4A'))]
    leaf = lib.mesh('an_frond', lambda: geo.ellipsoid(0.55, 0.12, 0.03, 12, 6))
    for k in range(18):
        sy = 1 if k % 2 else -1
        out.append((leaf, M @ chain(T(0.3 + k * 0.25, sy * 0.4, 0.06), Rz(sy * 1.1)), _m('#4EA83E')))
    return out


def box(lib, M, lid=0.0):
    M = np.asarray(M)
    gold = _m('#E8B83A', spec=0.9, shin=50)
    out = [(lib.mesh('an_box', lambda: geo.rbox(1.2, 0.8, 0.7, 0.05, center=(0, 0, 0.35))), M, gold),
           (lib.mesh('an_band', lambda: geo.box(1.24, 0.84, 0.08, center=(0, 0, 0.35))), M, _m('#B8862A', spec=0.6))]
    out.append((lib.mesh('an_lid', lambda: geo.rbox(1.26, 0.86, 0.16, 0.05, center=(0, 0.43, 0.08))),
                M @ chain(T(0, -0.43, 0.7), Rx(-lid * 1.9)), gold))
    out.append((lib.mesh('an_lock', lambda: geo.box(0.16, 0.06, 0.2, center=(0, 0, 0))), M @ T(0, -0.42, 0.62),
                _m('#7A5A2A')))
    return out


def gourd(lib, M):
    m = lib.mesh('an_gourd', lambda: geo.lathe([(0, 0), (0.3, 0.05), (0.38, 0.3), (0.2, 0.55), (0.12, 0.62),
                                                (0.13, 0.85), (0.0, 0.9)], n=24))
    return [(m, np.asarray(M), _m('#C8A04A', spec=0.3))]


def orbs(lib, center, t, n=24, spread=1.0, rise=0.0, seed=4):
    """Glowing story lights (warm), drifting up and out."""
    rng = np.random.default_rng(seed)
    m = lib.mesh('an_orb', lambda: geo.sphere(1.0, 12, 8))
    out = []
    for k in range(n):
        a = rng.uniform(0, 2 * math.pi) + t * rng.uniform(0.4, 1.0)
        r = spread * rng.uniform(0.2, 1.0) * (0.3 + rise)
        z = rise * rng.uniform(1.0, 4.0) + 0.3 * math.sin(t * 2 + k)
        col = ['#FFD86A', '#FF9A5A', '#9AE0FF', '#FFFFFF'][k % 4]
        out.append((m, chain(T(center[0] + r * math.cos(a), center[1] + r * math.sin(a), center[2] + z),
                             S(0.09 + 0.05 * (k % 3))), _m(col, unlit=True, edges=0.0, emit=(2.2, 2.0, 1.4))))
    return out


def python_body(lib, pts, key, head_dir=None):
    pts = np.asarray(pts, float)
    n = len(pts)
    rad = np.array([0.16 * (0.35 + 0.65 * math.sin(math.pi * (k + 2) / (n + 2)) ** 0.5) for k in range(n)])
    items = [(lib.dynamic(key, geo.tube(pts, rad, n=12, caps=True)), np.eye(4), _m('#7A8A3A', spec=0.4))]
    hp = pts[-1]
    d = (pts[-1] - pts[-2]) / np.linalg.norm(pts[-1] - pts[-2]) if head_dir is None else np.asarray(head_dir)
    items.append((lib.mesh('an_phead', lambda: geo.ellipsoid(0.32, 0.22, 0.16, 18, 10)),
                  chain(T(*(hp + d * 0.15)), Rz(math.atan2(d[1], d[0]))), _m('#7A8A3A')))
    side = np.array([-d[1], d[0], 0.0])
    for sx in (-1, 1):
        items.append((lib.mesh('an_peye', lambda: geo.sphere(0.07, 10, 8)), T(*(hp + d * 0.28 + side * sx * 0.1 +
                                                                                 np.array([0, 0, 0.1]))),
                      _m('#F4F0D8')))
        items.append((lib.mesh('an_ppup', lambda: geo.sphere(0.035, 8, 6)), T(*(hp + d * 0.33 + side * sx * 0.1 +
                                                                                 np.array([0, 0, 0.12]))),
                      _m('#141414')))
    return items


# ---------------------------------------------------------------- sets
def _world(lib):
    items = [plane(lib, 'an_grass', 300, 300, (0, 0, 0), 'grass', 0.22, base='#5A9A34', light='#86C04A',
                   dark='#3A7024')]
    path = lib.mesh('an_path', lambda: geo.plane(2.4, 40, 1, 1, center=(0, 0, 0.01)))
    items.append((path, T(PIT[0], PIT[1], 0), dict(tex=lib.tex('dirt', base='#B88A5A'), wsc=0.3, tint=(1, 1, 1),
                                                   edges=0.0)))
    items += P3.house(lib, chain(T(*HUT), Rz(math.pi)), w=3.6, d=3.4, h=2.4, wall='#C89A6A', roof='#8A6A3A',
                      door='#5A3A22')
    rng = np.random.default_rng(2)
    for k in range(22):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(14, 40)
        p = (r * math.cos(a), r * math.sin(a) + 6)
        if k % 2:
            items += palm(lib, chain(T(p[0], p[1], 0), Rz(rng.uniform(0, 6))), h=rng.uniform(6, 9))
        else:
            items += P3.tree(lib, chain(T(p[0], p[1], 0), Rz(rng.uniform(0, 6))), s=rng.uniform(1.4, 2.2),
                             seed=int(rng.integers(100)))
    items += branch(lib, T(*BR))
    items += P3.tree(lib, T(*NEST), s=2.0, seed=12)
    items.append((lib.mesh('an_pit', lambda: geo.disc(1.1, 28, 0.02)), T(PIT[0], PIT[1], 0.02), _m('#1E140E',
                                                                                                   edges=0.0)))
    # the sky court: a cloud floor far away
    blob = lib.mesh('an_cloud', lambda: geo.sphere(1.0, 20, 12))
    for k in range(40):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(0, 22)
        items.append((blob, chain(T(SKY[0] + r * math.cos(a), SKY[1] + r * math.sin(a), -0.6), S(
            rng.uniform(2.5, 4.5), rng.uniform(2.5, 4.5), rng.uniform(0.8, 1.4))), _m('#F8FAFF', edges=0.0)))
    items.append((lib.mesh('an_cfloor', lambda: geo.disc(30.0, 40, 0.01)), T(SKY[0], SKY[1], -0.02),
                  _m('#EEF2FA', edges=0.0)))
    sx_, sy_ = SEAT[0], SEAT[1]
    items.append((lib.mesh('an_dais', lambda: geo.cylinder(2.6, 0.6, 32)), T(sx_, sy_, 0), _m('#E8D8A8')))
    items.append((lib.mesh('an_throne', lambda: geo.rbox(1.8, 1.4, 0.7, 0.1, center=(0, 0, 0.35))),
                  T(sx_, sy_ + 0.2, 0.6), _m('#E8B83A', spec=0.8)))
    items.append((lib.mesh('an_tback', lambda: geo.rbox(1.8, 0.4, 3.0, 0.12, center=(0, 0, 1.5))),
                  T(sx_, sy_ + 0.9, 0.6), _m('#E8B83A', spec=0.8)))
    return items, dict(light='sunny')


# ---------------------------------------------------------------- people
def anansi(lib, at, yaw=0.0, t=0.0, z=0.0, expr='smug_grin', arms=('hip', 'hip'), walk=None, **kw):
    it, an = pose(lib, 'anansi', at, yaw=yaw, t=t, z=z, expr=expr, arms=arms, scale=AS,
                  legs='walk' if walk is not None else kw.pop('legs', 'stand'), walk=walk, **kw)
    c = np.array([at[0], at[1], z + 0.62 * AS])
    sd = np.array([math.cos(yaw), math.sin(yaw), 0.0])
    fw = np.array([math.sin(yaw), -math.cos(yaw), 0.0])
    legs = []
    for k in range(4):
        sx = 1 if k % 2 else -1
        off = fw * (0.05 if k < 2 else -0.05)
        w = 0.06 * math.sin(t * 9 + k * 1.7)
        knee = c + off + sd * sx * 0.2 + np.array([0, 0, 0.1 + w])
        foot = c + off * 2 + sd * sx * 0.32 + np.array([0, 0, -c[2] + z + 0.02])
        legs.append(geo.tube([c + off, knee, foot], 0.022, n=6))
    it += [(lib.dynamic(f'an_legs{lib.limb_key()}', geo.merge(*legs)), np.eye(4), _m('#2A2228'))]
    return it, an


def skygod(lib, t, expr='smug', arms=('hip', 'hip'), **kw):
    return pose(lib, 'skygod', (SEAT[0], SEAT[1] - 0.2), yaw=0.0, t=t, z=0.6, expr=expr, arms=arms, sit=0.75 * G,
                scale=G, **kw)


def leopard(lib, at, yaw, t, z=0.0, expr='smug', **kw):
    return pose(lib, 'leopard', at, yaw=yaw, t=t, z=z, expr=expr, **kw)


def hornets(lib, t, center, n=26, radius=0.8, key='h'):
    p, h = F.swarm(n, t, center, radius, seed=3, speed=1.4)
    return F.bees(lib, key, p, h, t, s=1.6)


def nest(lib):
    tp = NEST + np.array([1.4, 0.0, 2.6])
    return [(lib.mesh('an_nest', lambda: geo.ellipsoid(0.45, 0.45, 0.6, 20, 14)), T(*tp), _m('#9A9488')),
            (lib.mesh('an_nestring', lambda: geo.cylinder(0.47, 0.06, 20)), T(*(tp + np.array([0, 0, -0.1]))),
             _m('#7A746A'))], tp


# ---------------------------------------------------------------- scenes
def s_sky(lib, t, x, st):
    it, an = skygod(lib, t, expr='smug', arms=('hip', 'hold'))
    c_ = drift(t, x.dur, (SEAT[0], SEAT[1], 2.4), 14.0, 10.0, 0.25, 0.1, 0.2, 0.12, 44)
    return shot(lib, t, t, c_, it + box(lib, T(*BOX)) + orbs(lib, BOX + np.array([0, 0, 0.9]), t, n=10, spread=0.6,
                                                                rise=0.1), dof=0.0, light='an_sky')


def s_box(lib, t, x, st):
    c_ = move(t, x.dur, cam(BOX + np.array([0.6, -3.2, 1.6]), BOX + np.array([0, 0, 0.45]), 38),
              cam(BOX + np.array([0.3, -2.4, 1.2]), BOX + np.array([0, 0, 0.45]), 36))
    lid = 0.08 * max(0.0, math.sin(t * 6)) if t < 1.0 else 0.0
    return shot(lib, t, t, c_, box(lib, T(*BOX), lid=lid) + skygod(lib, t)[0], dof=0.6, light='an_sky')


def s_climb(lib, t, x, st):
    k, since, d = which(x, t, 7)
    if k == 0:
        it, an = anansi(lib, (0.0, 0.0), yaw=0.3, t=t, expr='determined', walk=t * 7)
        c_ = drift(since, d, (0.0, 0.0, 0.5), 3.2, 2.6, 0.5, 0.35, 0.15, 0.1, 40)
        return shot(lib, t, since, c_, it, dof=0.5)
    z = 1.0 + 6.0 * since
    it, an = anansi(lib, (0.0, 0.0), yaw=0.0, t=t, z=z, expr='determined', arms=('up', 'up'), legs='jump')
    thread = [(lib.mesh('an_thread', lambda: geo.cylinder(0.012, 80.0, 6)), T(0, 0.05, 0), _m('#F4F4F8',
                                                                                             unlit=True))]
    c_ = cam((0.0, -4.5, z - 1.5), (0.0, 0.0, z + 1.0), 42)
    return shot(lib, t, since, c_, it + thread, dof=0.2)


def s_laughed(lib, t, x, st):
    k, since, d = which(x, t, 4)
    it, an = skygod(lib, t, expr='laugh' if k == 0 else 'smug', arms=('hip', 'hip'), talk=k > 0,
                    lean=-0.12 + 0.05 * math.sin(t * 10) if k == 0 else 0.0)
    a_it, aa = anansi(lib, (SEAT[0] - 0.6, SEAT[1] - 3.6), yaw=math.pi, t=t, expr='nervous')
    if k == 0:
        c_ = drift(since, d, tuple(an['head']), 4.5, 3.8, 0.2, 0.15, -0.05, -0.04, 40)
        return shot(lib, t, since, c_, it, dof=0.7, light='an_sky')
    c_ = cam(np.array(aa['head']) + np.array([0.5, -1.4, 0.2]), np.array(an['head']) + np.array([0, 0, -0.6]), 42)
    return shot(lib, t, since, c_, it + a_it + box(lib, T(*BOX)), dof=0.3, light='an_sky')


def s_price(lib, t, x, st):
    it, an = anansi(lib, (SEAT[0] - 0.6, SEAT[1] - 3.6), yaw=0.15, t=t, expr='determined', arms=('point_up', 'hip'),
                    talk=True)
    c_ = drift(t, x.dur, tuple(an['head']), 1.5, 1.25, 0.2, 0.15, 0.05, 0.05, 38)
    return shot(lib, t, t, c_, it, dof=0.8, light='an_sky')


def s_bring(lib, t, x, st):
    k, since, d = which(x, t, 3, 5, 8)
    if k == 0:
        it, an = skygod(lib, t, expr='smug_grin', arms=('point', 'hip'), talk=True)
        c_ = drift(since, d, tuple(an['head']), 3.6, 3.0, -0.25, -0.2, 0.0, 0.0, 38)
        return shot(lib, t, since, c_, it, dof=0.8, light='an_sky')
    if k == 1:      # the python, coiled by the branch
        pts = [(BR[0] + 1.5 + 0.7 * math.cos(a) * (1 - a / 20), BR[1] - 1.5 + 0.7 * math.sin(a) * (1 - a / 20),
                0.15 + a * 0.012) for a in np.linspace(0, 14, 50)]
        c_ = drift(since, d, (BR[0] + 1.5, BR[1] - 1.5, 0.4), 3.0, 2.6, 0.3, 0.2, 0.35, 0.3, 40)
        return shot(lib, t, since, c_, python_body(lib, pts, 'an_py_c'), dof=0.5)
    if k == 2:
        it, an = leopard(lib, (PIT[0] + 0.5, PIT[1] - 5.0), 0.2, t, expr='smug', arms=('hip', 'hip'))
        c_ = drift(since, d, tuple(an['head']), 2.6, 2.2, 0.3, 0.2, 0.0, 0.0, 40)
        return shot(lib, t, since, c_, it, dof=0.6)
    nt, tp = nest(lib)
    c_ = drift(since, d, tuple(tp), 3.4, 2.8, 0.3, 0.2, -0.05, -0.05, 40)
    return shot(lib, t, since, c_, nt + hornets(lib, t, tp, radius=1.0), dof=0.5)


def s_plan(lib, t, x, st):
    it, an = anansi(lib, (HUT[0] + 0.4, HUT[1] - 2.6), yaw=0.2, t=t, expr='suspicious' if t < x.dur * 0.5 else
                    'evil', arms=('chin', 'hip'))
    c_ = drift(t, x.dur, tuple(an['head']), 2.2, 1.6, 0.35, 0.25, 0.05, 0.03, 40)
    return shot(lib, t, t, c_, it, dof=0.7)


def _coil(t):
    return [(BR[0] + 1.5 + 0.7 * math.cos(a + t) * (1 - a / 20), BR[1] - 1.5 + 0.7 * math.sin(a + t) * (1 - a / 20),
             0.15 + a * 0.012) for a in np.linspace(0, 14, 50)]


def s_bet(lib, t, x, st):
    k, since, d = which(x, t, 4)
    it, an = anansi(lib, (BR[0] - 0.4, BR[1] - 2.8), yaw=-0.4, t=t, expr='smug_grin', arms=('point', 'hip'),
                    talk=True)
    py = python_body(lib, _coil(0.0), 'an_py_b')
    if k == 0:
        c_ = drift(since, d, (BR[0] + 0.6, BR[1] - 2.0, 0.5), 5.0, 4.4, 0.4, 0.3, 0.25, 0.2, 42)
    else:
        c_ = drift(since, d, tuple(an['head']), 1.6, 1.4, -0.5, -0.4, 0.05, 0.05, 38)
    return shot(lib, t, since, c_, it + py + branch(lib, T(*BR))[:0], dof=0.4)


def s_tied(lib, t, x, st):
    u = E.ease(min(1.0, t / max(x.dur * 0.45, 0.4)))
    coil = np.array(_coil(0.0))
    line = np.array([(BR[0] + 0.1 + 4.8 * k / 49, BR[1] + 0.02 * math.sin(k), 0.3) for k in range(50)])
    pts = coil + (line - coil) * u
    items = python_body(lib, pts, 'an_py_t', head_dir=(1, 0, 0) if u > 0.9 else None)
    nb = int(max(0.0, (t - x.dur * 0.5) / (x.dur * 0.45)) * 6)
    band = lib.mesh('an_vine', lambda: geo.cylinder(0.2, 0.08, 16))
    for k in range(min(nb, 6)):
        items.append((band, chain(T(BR[0] + 0.5 + 0.8 * k, BR[1], 0.22), Ry(math.pi / 2)), _m('#3E7A2A')))
    ax = BR[0] + 0.5 + 0.8 * min(max(nb, 0), 5)
    it, an = anansi(lib, (ax, BR[1] - 0.6), yaw=0.0, t=t, expr='smug_grin' if nb else 'smile',
                    arms=('front', 'front') if nb else ('hip', 'hip'))
    c_ = drift(t, x.dur, (BR[0] + 2.5, BR[1], 0.3), 5.8, 5.0, 0.15, 0.05, 0.45, 0.4, 42)
    return shot(lib, t, t, c_, items + it, dof=0.2)


def s_pit(lib, t, x, st):
    k, since, d = which(x, t, 8)
    if k == 0:
        it, an = anansi(lib, (PIT[0] + 1.4, PIT[1]), yaw=0.6, t=t, expr='determined', arms=('front', 'front'))
        pile = [(lib.mesh('an_dirt', lambda: geo.sphere(1.0, 16, 8)), chain(T(PIT[0] + 2.2, PIT[1] + 0.8, 0),
                                                                             S(0.6, 0.5, 0.35)), _m('#8A5A34'))]
        c_ = drift(since, d, (PIT[0] + 0.8, PIT[1], 0.4), 4.0, 3.4, -0.4, -0.3, 0.35, 0.3, 40)
        return shot(lib, t, since, c_, it + pile, dof=0.4)
    walk = min(since, 0.5)
    y = PIT[1] - 2.0 + 4.0 * walk
    z = -2.5 * max(0.0, since - 0.5) ** 2 * 6
    it, an = leopard(lib, (PIT[0], min(y, PIT[1])), math.pi, t, z=max(z, -2.5), expr='shock' if since > 0.5 else
                     'smug', arms=('up', 'up') if since > 0.5 else ('swing', 'swing'), walk=since * 8)
    c_ = drift(since, d, (PIT[0], PIT[1], 0.4), 5.0, 4.6, math.pi + 0.3, math.pi + 0.25, 0.3, 0.35, 42)
    return shot(lib, t, since, c_, it, dof=0.2)


def s_water(lib, t, x, st):
    k, since, d = which(x, t, 7)
    nt, tp = nest(lib)
    at = (tp[0] - 0.9, tp[1] - 0.6)
    it, an = anansi(lib, at, yaw=-0.6, t=t, z=0.0, expr='evil' if k == 0 else 'shock',
                    arms=('hold_high', 'hold_high') if k == 0 else ('up', 'cheer'), talk=k == 1)
    gd = gourd(lib, T(at[0] + 0.5, at[1] - 0.3, 0)) if k else []
    drops = []
    if k == 0:
        m = lib.mesh('an_drop', lambda: geo.sphere(1.0, 8, 6))
        for j in range(14):
            ph = (since * 2 + j / 14) % 1.0
            drops.append((m, chain(T(tp[0] - 0.2 + 0.1 * math.sin(j * 3), tp[1] - 0.1 + 0.08 * math.cos(j * 5),
                                     tp[2] + 0.9 - 2.4 * ph), S(0.05)), _m('#6AB8F0', spec=0.9)))
        bucket = [(lib.mesh('an_bucket', lambda: geo.cylinder(0.18, 0.28, 16, r2=0.22)),
                   chain(T(*an['hand_r']), Ry(-1.2)), _m('#8A5A34'))]
        drops += bucket
    c_ = drift(since, d, (tp[0] - 0.4, tp[1], 1.6 if k == 0 else 0.9), 4.4, 3.8, -0.3, -0.2, 0.0, 0.05, 42)
    return shot(lib, t, since, c_, nt + it + gd + drops + hornets(lib, t, tp, radius=1.2 + 0.4 * k), dof=0.3,
                light='sunny')


def s_inside(lib, t, x, st):
    nt, tp = nest(lib)
    at = (tp[0] - 0.9, tp[1] - 0.6)
    g = np.array([at[0] + 0.5, at[1] - 0.3, 0.0])
    u = E.ease(min(1.0, t / max(x.dur * 0.7, 0.4)))
    c0 = tp + (g + np.array([0, 0, 0.9]) - tp) * u
    n = int(26 * (1 - u)) + 1
    it, an = anansi(lib, at, yaw=-0.6, t=t, expr='smug_grin', arms=('hip', 'point'))
    cork = [(lib.mesh('an_cork', lambda: geo.cylinder(0.1, 0.14, 12)), T(g[0], g[1], 0.9), _m('#8A6440'))] if u > 0.95 \
        else []
    c_ = drift(t, x.dur, tuple(g + np.array([0, 0, 0.8])), 3.2, 2.6, -0.3, -0.2, 0.15, 0.1, 40)
    return shot(lib, t, t, c_, nt + it + gourd(lib, T(*g)) + cork + hornets(lib, t, c0, n=n, radius=1.0 - 0.8 * u),
                dof=0.3)


def s_back(lib, t, x, st):
    z = 1.0 + 3.0 * t
    it, an = anansi(lib, (0.0, 0.0), yaw=0.0, t=t, z=z, expr='smug_grin', arms=('up', 'hold'), legs='jump')
    thread = [(lib.mesh('an_thread', lambda: geo.cylinder(0.012, 80.0, 6)), T(0, 0.05, 0), _m('#F4F4F8', unlit=True))]
    load = gourd(lib, chain(T(*an['hand_l']), T(0, 0, -0.95), S(0.8)))
    load += [(lib.mesh('an_rope', lambda: geo.cylinder(0.02, 1.4, 6)), T(an['hand_l'][0], an['hand_l'][1],
                                                                          an['hand_l'][2] - 1.45), _m('#C8A870'))]
    for j in range(3):
        load += [(lib.mesh('an_cocoon', lambda: geo.ellipsoid(0.35, 0.35, 0.7, 16, 10)),
                  T(an['hand_l'][0] + 0.15 * j - 0.15, an['hand_l'][1] + 0.1, z - 1.7 - 0.5 * j), _m('#F2F2F4'))]
    py = python_body(lib, [(0.2, 0.2, z - 1.0 - 0.3 * k) for k in range(12)], 'an_py_up')
    lp, _ = leopard(lib, (-0.5, 0.2), 0.3, t, z=z - 4.2, expr='shock', arms=('up', 'up'), scale=0.8)
    c_ = cam((0.0, -6.5, z - 1.4), (0.0, 0.0, z - 1.0), 44)
    return shot(lib, t, t, c_, it + thread + load[:2] + py + lp, dof=0.2)


def s_quiet(lib, t, x, st):
    it, an = skygod(lib, t, expr='shock' if t < 0.6 else 'unimpressed', arms=('hip', 'hip'))
    a_it, aa = anansi(lib, (SEAT[0] - 0.6, SEAT[1] - 3.6), yaw=math.pi, t=t, expr='smug', arms=('hip', 'hip'))
    lp, _ = leopard(lib, (SEAT[0] + 1.2, SEAT[1] - 3.2), math.pi - 0.3, t, expr='sad', scale=0.8)
    py = python_body(lib, [(SEAT[0] - 2.0 + 0.1 * k, SEAT[1] - 3.4 + 0.05 * math.sin(k), 0.15) for k in range(30)],
                     'an_py_q')
    gd = gourd(lib, T(SEAT[0] - 0.1, SEAT[1] - 3.8, 0))
    c_ = drift(t, x.dur, (SEAT[0], SEAT[1] - 1.6, 1.8), 9.0, 7.8, -0.1, 0.0, 0.18, 0.15, 42)
    return shot(lib, t, t, c_, it + a_it + lp + py + gd, dof=0.0, light='an_sky')


def s_opened(lib, t, x, st):
    u = E.ease(min(1.0, t / max(x.dur * 0.4, 0.3)))
    c_ = drift(t, x.dur, tuple(BOX + np.array([0, 0, 1.0 + 0.6 * u])), 4.2, 5.4, 0.3, 0.2, 0.15, 0.22, 42)
    return shot(lib, t, t, c_, box(lib, T(*BOX), lid=u) + orbs(lib, BOX + np.array([0, 0, 0.8]), t, n=40,
                                                               spread=1.5, rise=u * (0.4 + t)) + skygod(lib, t,
                                                                                                         expr='smile')[0],
                dof=0.2, light='an_sky')


KIDS = [('kid1', (-1.2, -1.6)), ('kid2', (0.0, -2.0)), ('kid3', (1.2, -1.6)), ('kid2', (-2.0, -0.4)),
        ('kid1', (2.0, -0.5))]


def _fire_scene(lib, t, c_):
    fire = np.array([HUT[0] + 0.5, HUT[1] - 6.0, 0.0])
    items = []
    for who, p in KIDS:
        q = (fire[0] + p[0], fire[1] + p[1])
        it, _ = pose(lib, who, q, yaw=face_to(q, (fire[0] + 1.7, fire[1] + 0.5)), t=t + p[0], expr='starry',
                     arms=('chin', 'down'), sit=0.32, legs='sit')
        items += it
    ap = (fire[0] + 1.7, fire[1] + 0.5)
    it, an = anansi(lib, ap, yaw=-0.6, t=t, z=0.35, expr='smug_grin', arms=('cheer', 'point_up'), talk=True)
    items += it + [(lib.mesh('an_stool', lambda: geo.cylinder(0.3, 0.35, 16)), T(ap[0], ap[1], 0), _m('#8A5A34'))]
    items += orbs(lib, fire + np.array([0, 0.6, 1.6]), t, n=16, spread=1.2, rise=0.3)
    spr = F.flame(lib, c_, tuple(fire + np.array([0, 0, 0.1])), t, size=0.9, seed=1)
    lamps = [dict(pos=tuple(fire + np.array([0, 0, 1.0])), col=(3.0, 1.6, 0.6), range=10.0)]
    return items, an, fire, spr, lamps


def s_why(lib, t, x, st):
    fire = np.array([HUT[0] + 0.5, HUT[1] - 6.0, 0.0])
    c_ = drift(t, x.dur, tuple(fire + np.array([0.6, 0.3, 0.8])), 6.5, 5.0, -0.3, -0.1, 0.45, 0.35, 42)
    items, an, fire, spr, lamps = _fire_scene(lib, t, c_)
    return shot(lib, t, t, c_, items, sprites=spr, lamps=lamps, dof=0.2, light='golden')


def s_belong(lib, t, x, st):
    fire = np.array([HUT[0] + 0.5, HUT[1] - 6.0, 0.0])
    head = fire + np.array([1.7, 0.5, 0.35 + 0.95 * AS])
    c_ = drift(t, x.dur, tuple(head), 2.4, 1.8, -0.75, -0.65, 0.05, 0.04, 38)
    items, an, fire, spr, lamps = _fire_scene(lib, t, c_)
    return shot(lib, t, t, c_, items, sprites=spr, lamps=lamps, dof=0.6, light='golden')


SCENES = {k: dict(set=_world, draw=globals()['s_' + k]) for k in (
    'sky', 'box', 'climb', 'laughed', 'price', 'bring', 'plan', 'bet', 'tied', 'pit', 'water', 'inside', 'back',
    'quiet', 'opened', 'why', 'belong')}
