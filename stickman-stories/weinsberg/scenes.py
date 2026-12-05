"""The Women of Weinsberg: one scene per narration line in the no-outline look, cut on the caption beats.

Places (metres, Z up): the castle at the origin (../ballhead-toon/castle3d.py: the wall along X, the gate at (0, GY)
facing the field at -Y, the starving courtyard at +Y); the king's camp on the road at KING; the hill at HILL, far out
in the field. The gate doors are drawn per frame so they can open.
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
import castle3d as C  # noqa: E402
import episode3d as E  # noqa: E402
import fx3d as F  # noqa: E402
import geo  # noqa: E402
import mythcast as MC  # noqa: E402
import props3d as P3  # noqa: E402
import stage  # noqa: E402
from geo import T, S, Rx, Rz, chain  # noqa: E402
from shots import cam, move, drift, which, shot, pose, face_to  # noqa: E402

_m = MC._m
GY = -2.12                                    # the gate's outer face
KING = np.array([3.2, -15.0, 0.0])            # the king by the road, facing the gate
HILL = np.array([0.0, -60.0, 0.0])
UP = math.pi                                  # yaw that faces +Y (towards the castle)

MC.LOOKS.update({
    'wb_king': dict(hat='crown', hat_col='#E8B83A', hair='short', hair_col='#6A3E22', outfit='robe', top='#A82A2E',
                    extra=dict(collar='#F4F0E6', sash='#E8B83A', hem='#F4F0E6'), build='big',
                    face=dict(beard=True, beard_col='#6A3E22', mustache='walrus', mustache_col='#6A3E22',
                              brow_thick=1.2), seed=101),
    'wb_officer': dict(hat='helmet', hat_col='#8E949C', hair='short', hair_col='#2A2020', outfit='robe', top='#2E4A7A',
                       extra=dict(collar='#C8B89A', sash='#5A3A22'), build='regular',
                       face=dict(mustache='handlebar', mustache_col='#2A2020'), seed=103),
    'wb_soldier1': dict(hat='helmet', hat_col='#8E949C', hair='short', hair_col='#3A2A20', outfit='robe',
                        top='#3E5A8A', extra=dict(collar='#C8B89A', sash='#3A2A22'), build='regular', seed=105),
    'wb_soldier2': dict(hat='helmet', hat_col='#9AA0A8', hair='short', hair_col='#C89A5A', outfit='robe',
                        top='#3E5A8A', extra=dict(collar='#C8B89A', sash='#3A2A22'), build='big',
                        face=dict(beard=True, beard_col='#C89A5A'), seed=107),
    'wb_soldier3': dict(hat='helmet', hat_col='#8E949C', hair='short', hair_col='#1E1A1C', outfit='robe',
                        top='#3E5A8A', extra=dict(collar='#C8B89A', sash='#3A2A22'), build='slim', seed=109),
    'wb_wife1': dict(hair='long', hair_col='#C8823A', hat=None, outfit='robe', top='#6A8A4A',
                     extra=dict(collar='#F4F0E6', hem='#4A6A34'), build='regular', face=dict(blush=True), seed=111),
    'wb_wife2': dict(hair='bob', hair_col='#2A2020', bun=True, hat=None, outfit='robe', top='#B8564A',
                     extra=dict(collar='#F4F0E6', hem='#8A3A30'), build='short', face=dict(blush=True), seed=113),
    'wb_wife3': dict(hair='long', hair_col='#E8C878', hat=None, outfit='robe', top='#4A6AA8',
                     extra=dict(collar='#F4F0E6', hem='#34508A'), build='regular', face=dict(blush=True), seed=115),
    'wb_wife4': dict(hair='bob', hair_col='#8A5A34', hat=None, outfit='robe', top='#8A5A8A',
                     extra=dict(collar='#F4F0E6', hem='#5A3A5A'), build='short', face=dict(blush=True), seed=117),
    'wb_man1': dict(hair='short', hair_col='#3A2A20', hat=None, outfit='robe', top='#8A7A5A',
                    extra=dict(collar='#C8B89A', sash='#5A3A22'), build='slim',
                    face=dict(beard=True, beard_col='#3A2A20'), seed=121),
    'wb_man2': dict(hair='short', hair_col='#C89A5A', hat='flatcap', hat_col='#5A4A3A', outfit='robe', top='#6A7A8A',
                    extra=dict(collar='#C8B89A', sash='#3A2A22'), build='slim', seed=123),
    'wb_man3': dict(hair='curly', hair_col='#1E1A1C', hat=None, outfit='robe', top='#7A5A3A',
                    extra=dict(collar='#C8B89A', sash='#3A2A22'), build='big',
                    face=dict(mustache='walrus', mustache_col='#1E1A1C'), seed=125),
    'wb_man4': dict(hair='short', hair_col='#E8E4DC', hat=None, outfit='robe', top='#5A6A4A',
                    extra=dict(collar='#C8B89A', sash='#3A2A22'), build='regular',
                    face=dict(beard=True, beard_col='#E8E4DC', wrinkles=True), seed=127),
})
WIVES = ['wb_wife1', 'wb_wife2', 'wb_wife3', 'wb_wife4']
MEN = ['wb_man1', 'wb_man2', 'wb_man3', 'wb_man4']
SOLDIERS = ['wb_soldier1', 'wb_soldier2', 'wb_soldier3']

stage.LIGHT['wb_dawn'] = dict(stage.LIGHT['castle_dawn'])
stage.LIGHT['wb_dusk'] = dict(sun_dir=(0.3, 0.9, 0.25), sun_col=(2.3, 1.35, 0.85), amb_top=(0.46, 0.38, 0.62),
                              amb_bot=(0.34, 0.26, 0.24), sky='toon:dawn', fog_col=(0.92, 0.68, 0.6), fog_d=0.004,
                              fog_start=40, fog_max=0.4, ramp=(-0.45, 0.85), shadow=dict(radius=24.0, soft=2.4))


# ---------------------------------------------------------------- sets
def _tent(lib, M, col):
    m = lib.mesh('wb_tent', lambda: geo.lathe([(0.0, 3.0), (0.3, 2.7), (2.2, 0.0), (0.0, 0.0)], n=8))
    return [(m, M, _m(col)), (lib.mesh('wb_pole', lambda: geo.cylinder(0.05, 1.0, 6)), M @ T(0, 0, 3.0),
                              _m('#5A3A24'))] + P3.flag(lib, M @ T(0, 0, 3.9), col='#A82A2E')


def _field(lib):
    items, info = C.castle(lib)
    items = [it for it in items if not str(it[0]).startswith('gate_')]
    rng = np.random.default_rng(4)
    for k in range(16):       # the army's tents in a ring out in the field
        a = -math.pi * (0.1 + 0.8 * k / 15)
        p = (34.0 * math.cos(a), -6.0 + 24.0 * math.sin(a))
        items += _tent(lib, chain(T(p[0], p[1], 0), Rz(rng.uniform(0, 3))), ['#E8DCC0', '#C8B48A', '#A82A2E'][k % 3])
    return items, dict(info, light='castle_day')


def gate(lib, open_=0.0):
    return C.gate(lib, T(0, GY + 0.0, 0), open_=open_)


# ---------------------------------------------------------------- people
def king(lib, t, at=None, yaw=UP, expr='smug', arms=('hip', 'hip'), **kw):
    at = tuple(KING[:2]) if at is None else at
    return pose(lib, 'wb_king', at, yaw=yaw, t=t, expr=expr, arms=arms, **kw)


ARMY = [(sx * (2.4 + 1.3 * (k % 2)), -6.0 - 2.0 * k) for k in range(8) for sx in (-1, 1)]


def army(lib, t, expr='smug', n=16, face=(0.0, GY), arms=('hold', 'down'), bob=0.0):
    items = []
    for k, at in enumerate(ARMY[:n]):
        who = SOLDIERS[k % 3]
        it, an = pose(lib, who, at, yaw=face_to(at, face), t=t + k * 0.37, expr=expr, arms=arms,
                      lean=bob * 0.08 * math.sin(t * 9 + k))
        items += it + spear(lib, an)
    return items


def spear(lib, an):
    h = np.array(an['hand_r'])
    m = lib.mesh('wb_spear', lambda: geo.cylinder(0.025, 2.2, 6))
    tip = lib.mesh('wb_tip', lambda: geo.lathe([(0, 0.25), (0.06, 0.0), (0, 0.0)], n=8))
    return [(m, T(h[0], h[1], h[2] - 1.0), _m('#7A5232')), (tip, T(h[0], h[1], h[2] + 1.2), _m('#C8CCD4', spec=0.8))]


def couple(lib, k, at, yaw, t, walk=True, expr=('determined', 'nervous'), happy=False):
    """A wife bent forward carrying her husband piggyback."""
    w, h = WIVES[k % 4], MEN[k % 4]
    wk = t * 5.5 + k if walk else None
    it, an = pose(lib, w, at, yaw=yaw, t=t, expr=expr[0], arms=('behind', 'behind'), lean=-0.42,
                  legs='walk' if walk else 'stand', walk=wk)
    back = np.array([-math.sin(yaw), math.cos(yaw)]) * 0.33
    bob = 0.03 * abs(math.sin(wk)) if walk else 0.0
    hp = (at[0] + back[0], at[1] + back[1])
    it2, an2 = pose(lib, h, hp, yaw=yaw, t=t + 0.5, z=0.5 + bob, sit=0.42, expr=expr[1],
                    arms=('cheer', 'cheer') if happy else ('front', 'front'), lean=-0.25)
    return it + it2, an, an2


def line_of_couples(lib, t, n, start=GY - 1.0, gap=2.6, speed=0.9, x=0.0, happy=False, yaw=0.0):
    items = []
    for k in range(n):
        y = start - speed * t + k * gap
        if y > GY + 1.5:
            continue
        it, _, _ = couple(lib, k, (x + 0.3 * math.sin(k * 2.1), y), yaw, t + k * 0.4, happy=happy)
        items += it
    return items


# ---------------------------------------------------------------- scenes
def s_siege(lib, t, x, st):
    c_ = drift(t, x.dur, (0.0, -6.0, 4.0), 46.0, 40.0, -0.35, -0.2, 0.32, 0.26, 44)
    return shot(lib, t, t, c_, gate(lib) + army(lib, t) + king(lib, t)[0], dof=0.0)


def s_starve(lib, t, x, st):
    yi = st[1]['inner_y']
    items = []
    for k, (who, p) in enumerate(zip(MEN + WIVES, ((-2.4, 3.6), (-0.6, 4.2), (1.2, 3.4), (2.8, 4.4), (-1.6, 5.6),
                                                     (0.4, 5.8), (2.2, 6.0), (-3.0, 5.2)))):
        it, an = pose(lib, who, (p[0], yi + p[1]), yaw=math.pi + 0.3 * math.sin(k), t=t + k, expr='sad',
                      arms=('hold', 'down') if k % 2 else ('down', 'down'), lean=0.12)
        items += it
        if k % 2:
            items += P3.cup(lib, T(*np.array(an['hand_l'])) @ S(1.3), fill='#E8E4DC', straw=None) if False else []
    c_ = drift(t, x.dur, (0.0, yi + 4.6, 0.8), 7.5, 6.5, math.pi + 0.2, math.pi + 0.1, 0.18, 0.14, 40)
    return shot(lib, t, t, c_, items, dof=0.3)


def s_gaveup(lib, t, x, st):
    u = E.ease(min(1.0, t / max(x.dur * 0.6, 0.4)))
    z = C.WALL_Z
    xm = C.crenel_xs(-1.5, 1.5)[0]
    it, an = pose(lib, 'wb_man1', (xm, -1.25), yaw=0.0, t=t, z=z, expr='sad', arms=('up', 'down'))
    h = np.array(an['hand_r'])
    pole = lib.mesh('wb_fpole', lambda: geo.cylinder(0.035, 2.4, 8))
    it += [(pole, T(h[0], h[1], h[2] - 1.0 + 0.6 * u), _m('#7A5232'))]
    it += P3.flag(lib, T(h[0], h[1], h[2] + 1.0 + 0.6 * u), col='#F4F4F0', t=t)
    c_ = drift(t, x.dur, (xm, -1.0, z + 1.4), 7.0, 5.5, 0.15, 0.05, 0.12, 0.1, 40)
    return shot(lib, t, t, c_, gate(lib) + it, dof=0.3)


def s_furious(lib, t, x, st):
    it, an = king(lib, t, expr='furious', arms=('fist', 'fist'), lean=0.05 * math.sin(t * 20))
    c_ = move(t, x.dur, cam(np.array(an['head']) + np.array([0.5, 3.0, -0.1]), an['head'], 34),
              cam(np.array(an['head']) + np.array([0.35, 2.0, -0.1]), an['head'], 32))
    return shot(lib, t, t, c_, it, dof=0.9)


def s_swore(lib, t, x, st):
    it, an = king(lib, t, expr='angry', arms=('point', 'fist'), talk=True)
    c_ = drift(t, x.dur, (KING[0] - 1.0, KING[1] + 6.0, 3.0), 11.0, 9.5, -0.5, -0.4, 0.12, 0.1, 44)
    c_ = cam(np.array(an['head']) + np.array([1.2, -2.6, 0.5]), (0.0, GY, 3.5), 46)
    c_ = move(t, x.dur, c_, cam(np.array(an['head']) + np.array([0.9, -2.2, 0.4]), (0.0, GY, 3.5), 44))
    return shot(lib, t, t, c_, it + gate(lib) + army(lib, t, expr='angry', n=10), dof=0.2)


def _wall_women(lib, t, expr='worried'):
    items = []
    for k, xw in enumerate((-2.2, -0.8, 0.7, 2.1)):
        it, _ = pose(lib, WIVES[k], (xw, -0.9), yaw=0.0, t=t + k, z=C.WALL_Z, expr=expr,
                     arms=('chin', 'down') if k % 2 else ('down', 'down'))
        items += it
    return items


def s_promise(lib, t, x, st):
    k, since, d = which(x, t, 4)
    it, an = king(lib, t, expr='smug', arms=('point_up', 'hip'), talk=True)
    if k == 0:
        c_ = drift(since, d, tuple(np.array(an['head']) + np.array([0, 0, -0.3])), 3.0, 2.6, math.pi + 0.5, math.pi + 0.4, 0.0, 0.0, 38)
        return shot(lib, t, since, c_, it, dof=0.8)
    c_ = drift(since, d, (0.0, -0.9, C.WALL_Z + 1.0), 6.0, 5.2, -0.1, 0.05, 0.05, 0.04, 40)
    return shot(lib, t, since, c_, _wall_women(lib, t), dof=0.4)


def s_leave(lib, t, x, st):
    k, since, d = which(x, t, 4)
    it, an = king(lib, t, expr='smug_grin', arms=('point', 'hip'), talk=True)
    if k == 0:
        c_ = drift(since, d, tuple(an['head']), 2.4, 2.1, math.pi - 0.4, math.pi - 0.3, 0.0, 0.0, 36)
        return shot(lib, t, since, c_, it, dof=0.9)
    it2, an2 = pose(lib, 'wb_wife1', (KING[0], KING[1] + 2.4), yaw=0.0, t=t, expr='worried', arms=('behind', 'down'))
    c_ = cam(np.array(an['head']) + np.array([0.7, -1.6, 0.25]), np.array(an2['head']) + np.array([0, 0, -0.3]), 38)
    return shot(lib, t, since, c_, it + it2 + gate(lib), dof=0.4, light='wb_dawn')


def s_gates(lib, t, x, st):
    u = E.ease(min(1.0, t / max(x.dur * 0.85, 0.5)))
    c_ = move(t, x.dur, cam((0.0, GY - 9.0, 1.2), (0.0, GY, 2.4), 44), cam((0.0, GY - 7.0, 1.1), (0.0, GY, 2.4), 42))
    return shot(lib, t, t, c_, gate(lib, 0.95 * u) + army(lib, t, n=4), dof=0.1, light='wb_dawn')


def _treasure(lib, kind):
    rng = np.random.default_rng({'gold': 1, 'silver': 2, 'jewels': 3}[kind])
    items = []
    coin = lib.mesh('wb_coin', lambda: geo.cylinder(1.0, 0.18, 24))
    gem = lib.mesh('wb_gem', lambda: geo.sphere(1.0, 8, 6))
    for k in range(70):
        r, a = 0.6 * math.sqrt(rng.uniform()), rng.uniform(0, 2 * math.pi)
        z = 0.05 + 0.4 * (1 - r / 0.6) * rng.uniform(0.5, 1.0)
        M = chain(T(r * math.cos(a), r * math.sin(a), z), Rx(rng.uniform(-0.6, 0.6)), S(0.07))
        if kind == 'jewels':
            items.append((gem, M, _m(['#E83A5A', '#3AA8E8', '#3AC86A', '#B85AE8'][k % 4], spec=1.0, shin=80)))
        else:
            items.append((coin, M, _m('#F2C230' if kind == 'gold' else '#D8DCE4', spec=0.9, shin=60)))
    return [(it[0], T(0, GY - 6.0, 0) @ it[1], it[2]) for it in items]


def s_expect(lib, t, x, st):
    k, since, d = which(x, t, 3, 4, 5)
    if k == 0:
        c_ = drift(since, d, (2.8, -9.0, 1.4), 4.5, 3.8, -0.6, -0.5, 0.05, 0.03, 40)
        return shot(lib, t, since, c_, army(lib, t, expr='starry', n=8) + gate(lib, 0.95), dof=0.5, light='wb_dawn')
    kind = ['gold', 'silver', 'jewels'][k - 1]
    c_ = drift(since, d, (0.0, GY - 6.0, 0.25), 2.2, 1.8, 0.3 * k, 0.3 * k + 0.2, 0.45, 0.4, 38)
    return shot(lib, t, since, c_, _treasure(lib, kind), dof=0.6, light='wb_dawn')


def s_first(lib, t, x, st):
    y = GY + 0.6 - 0.8 * t
    it, an = pose(lib, 'wb_wife1', (0.0, y), yaw=0.0, t=t, expr='determined', arms=('behind', 'behind'), lean=-0.42,
                  legs='walk', walk=t * 5.5)
    c_ = move(t, x.dur, cam((0.0, GY - 7.5, 0.7), (0.0, GY, 1.4), 40), cam((0.0, GY - 6.5, 0.7), (0.0, y, 1.2), 38))
    dark = (0, 0, 0)
    return shot(lib, t, t, c_, it + gate(lib, 0.95) + army(lib, t, expr='suspicious', n=4), dof=0.4, light='wb_dawn')


def s_husband(lib, t, x, st):
    y = GY - 0.4 - 0.8 * (t + 1.5)
    it, an, an2 = couple(lib, 0, (0.0, y), 0.0, t, expr=('determined', 'nervous'))
    tg = (0.0, y + 0.2, 1.05)
    c_ = drift(t, x.dur, tg, 3.6, 3.1, 1.25, 1.1, 0.06, 0.04, 40)
    return shot(lib, t, t, c_, it + gate(lib, 0.95), dof=0.5, light='wb_dawn')


def s_more(lib, t, x, st):
    k, since, d = which(x, t, 3)
    items = line_of_couples(lib, t + 1.0 + 1.2 * k, 3 + k, start=GY - 3.0)
    c_ = drift(since, d, (0.0, GY - 2.5, 1.0), 9.0, 8.0, -0.35 + 0.7 * k, -0.25 + 0.7 * k, 0.1, 0.08, 42)
    return shot(lib, t, since, c_, items + gate(lib, 0.95), dof=0.2, light='wb_dawn')


def s_every(lib, t, x, st):
    items = line_of_couples(lib, t + 6.0, 9, start=GY - 4.0, gap=2.4)
    c_ = drift(t, x.dur, (0.0, -10.0, 1.0), 26.0, 22.0, 0.55, 0.45, 0.42, 0.36, 44)
    return shot(lib, t, t, c_, items + gate(lib, 0.95) + army(lib, t, expr='shock'), dof=0.0, light='wb_dawn')


def s_shout(lib, t, x, st):
    k, since, d = which(x, t, 3)
    at = (KING[0] - 1.2, KING[1] + 0.8)
    it, an = pose(lib, 'wb_officer', at, yaw=UP + 0.5, t=t, expr='furious', arms=('point', 'fist'), talk=True,
                  lean=0.06 * math.sin(t * 16))
    it += spear(lib, an)
    if k == 0:
        c_ = drift(since, d, tuple(an['head']), 2.6, 2.2, math.pi - 0.2, math.pi - 0.1, 0.0, 0.0, 38)
        return shot(lib, t, since, c_, it, dof=0.8, light='wb_dawn')
    c_ = drift(since, d, (0.0, -8.0, 1.4), 9.0, 7.8, -0.9, -0.8, 0.1, 0.08, 42)
    return shot(lib, t, since, c_, it + army(lib, t, expr='angry', arms=('point', 'fist'), bob=1.0) +
                line_of_couples(lib, t + 8.0, 5, start=GY - 5.0), dof=0.2, light='wb_dawn')


def s_raised(lib, t, x, st):
    u = min(1.0, t / 0.5)
    it, an = king(lib, t, expr='neutral', arms=('up' if u > 0.5 else 'hip', 'hip'))
    c_ = move(t, x.dur, cam(np.array(an['head']) + np.array([-1.0, 3.6, 0.0]), np.array(an['head']) + np.array(
        [0, 0, 0.2]), 40), cam(np.array(an['head']) + np.array([-0.8, 3.0, -0.1]), np.array(an['head']) + np.array(
            [0, 0, 0.2]), 40))
    return shot(lib, t, t, c_, it + army(lib, t, expr='shock', n=6), dof=0.6, light='wb_dawn')


def s_word(lib, t, x, st):
    it, an = king(lib, t, expr='smile', arms=('up', 'hip'), talk=True)
    c_ = drift(t, x.dur, tuple(an['head']), 2.2, 1.9, math.pi + 0.35, math.pi + 0.3, -0.02, -0.02, 34)
    return shot(lib, t, t, c_, it, dof=1.0, light='wb_dawn')


def s_laugh(lib, t, x, st):
    it, an = king(lib, t, expr='laugh', arms=('hip', 'hip'), lean=-0.15 + 0.06 * math.sin(t * 12))
    c_ = drift(t, x.dur, (KING[0], KING[1], 1.3), 5.5, 4.4, math.pi + 0.4, math.pi + 0.2, 0.06, 0.04, 40)
    return shot(lib, t, t, c_, it + army(lib, t, expr='laugh', n=8, bob=1.0) +
                line_of_couples(lib, t + 10.0, 4, start=GY - 7.0, happy=True), dof=0.3, light='wb_dawn')


def s_free(lib, t, x, st):
    items = line_of_couples(lib, t + 12.0, 7, start=GY - 6.0, gap=2.4, happy=True)
    c_ = drift(t, x.dur, (0.0, GY - 12.0, 1.0), 9.0, 8.0, -0.25, 0.0, 0.08, 0.06, 42)
    return shot(lib, t, t, c_, items + army(lib, t, expr='happy', n=8), dof=0.2, light='wb_dusk')


def s_hill(lib, t, x, st):
    items = []
    for k in range(6):
        y = HILL[1] + 6.0 - 1.4 * t - k * 2.2
        it, _, _ = couple(lib, k, (HILL[0] + 0.5 * math.sin(k * 1.9), y), 0.0, t + k, happy=True)
        items += it
    c_ = drift(t, x.dur, (0.0, HILL[1] + 2.0, 1.0), 16.0, 26.0, 0.0, 0.1, 0.1, 0.3, 44)
    return shot(lib, t, t, c_, items, dof=0.0, light='wb_dusk')


SCENES = {k: dict(set=_field, draw=globals()['s_' + k]) for k in (
    'siege', 'starve', 'gaveup', 'furious', 'swore', 'promise', 'leave', 'gates', 'expect', 'first', 'husband',
    'more', 'every', 'shout', 'raised', 'word', 'laugh', 'free', 'hill')}
