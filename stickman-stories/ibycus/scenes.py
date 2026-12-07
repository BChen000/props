"""The Cranes of Ibycus: one scene per narration line in the no-outline look, cut on the caption beats.

Places (metres, Z up): the forest road to Corinth at the origin (running along Y); the agora of Corinth at AG (the
temple of Apollo's columns behind a square); the open-air theater at TH (the orchestra at TH, stone tiers rising
towards +Y, the stage building at -Y). Seated people face -Y (yaw 0), towards the stage.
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
import geo  # noqa: E402
import mythcast as MC  # noqa: E402
import props3d as P3  # noqa: E402
import stage  # noqa: E402
from geo import T, S, Rx, Ry, Rz, chain  # noqa: E402
from shots import cam, move, drift, which, shot, pose, face_to  # noqa: E402

_m = MC._m
AG = np.array([400.0, 0.0, 0.0])
TH = np.array([-400.0, 0.0, 0.0])
TIER_H, TIER_D, TIER_R0, NT = 0.42, 0.95, 7.0, 14
ARC = math.radians(100)

# ---------------------------------------------------------------- lights
stage.LIGHT['ib_day'] = dict(sun_dir=(-0.4, -0.45, 0.8), sun_col=(1.85, 1.68, 1.35), amb_top=(0.38, 0.46, 0.64),
                             amb_bot=(0.28, 0.27, 0.2), sky='toon:day', fog_col=(0.66, 0.78, 0.74), fog_d=0.006,
                             fog_start=25, fog_max=0.5, ramp=(-0.45, 0.85), shadow=dict(radius=14.0, soft=2.2))
stage.LIGHT['ib_dusk'] = dict(sun_dir=(0.3, 0.9, 0.25), sun_col=(2.2, 1.3, 0.8), amb_top=(0.42, 0.34, 0.58),
                              amb_bot=(0.3, 0.22, 0.22), sky='toon:dawn', fog_col=(0.8, 0.56, 0.52), fog_d=0.008,
                              fog_start=18, fog_max=0.55, ramp=(-0.45, 0.85), shadow=dict(radius=14.0, soft=2.4))
stage.LIGHT['ib_morning'] = dict(sun_dir=(-0.6, -0.4, 0.45), sun_col=(2.0, 1.6, 1.15), amb_top=(0.5, 0.52, 0.68),
                                 amb_bot=(0.34, 0.3, 0.26), sky='toon:dawn', fog_col=(0.86, 0.84, 0.86), fog_d=0.014,
                                 fog_start=8, fog_max=0.6, ramp=(-0.45, 0.85), shadow=dict(radius=12.0, soft=2.6))
stage.LIGHT['ib_city'] = dict(sun_dir=(-0.35, -0.5, 0.8), sun_col=(1.9, 1.7, 1.38), amb_top=(0.4, 0.48, 0.68),
                              amb_bot=(0.34, 0.3, 0.24), sky='toon:day', fog_col=(0.72, 0.8, 0.9), fog_d=0.004,
                              fog_start=40, fog_max=0.45, ramp=(-0.45, 0.85), shadow=dict(radius=26.0, soft=2.2))

# ---------------------------------------------------------------- cast
ROBE = dict(collar='#F4F0E6', hem='#C8B48A')
MC.LOOKS.update({
    'iby': dict(hair='short', hair_col='#8A8A8E', hat='headband', hat_col='#4E9A3A', outfit='robe', top='#F2EEE4',
                extra=dict(collar='#2E5EA8', sash='#2E5EA8', hem='#2E5EA8'), build='regular', seed=201),
    'rob1': dict(hair='curly', hair_col='#1E1A1C', hat='headband', hat_col='#8A2A22', outfit='robe', top='#5A4632',
                 extra=dict(collar='#3A2A1E', sash='#2A1E16'), build='big',
                 face=dict(beard=True, beard_col='#1E1A1C', brow_thick=1.3), seed=203),
    'rob2': dict(hair='short', hair_col='#6A3E22', hat=None, outfit='robe', top='#4A5236',
                 extra=dict(collar='#2E3222', sash='#2A1E16'), build='slim',
                 face=dict(mustache='handlebar', mustache_col='#6A3E22'), seed=205),
    'guard': dict(hat='helmet', hat_col='#C8A24A', hair='short', hair_col='#2A2020', outfit='robe', top='#A82A2E',
                  extra=dict(collar='#E8B83A', sash='#5A3A22'), build='big', seed=207),
    'judge': dict(hair='short', hair_col='#E8E4DC', hat='headband', hat_col='#E8B83A', outfit='robe', top='#6A3A8A',
                  extra=dict(collar='#E8B83A', hem='#E8B83A'), build='big',
                  face=dict(beard=True, beard_col='#E8E4DC', wrinkles=True), seed=209),
})
CROWD_COLS = ['#C8564A', '#4A7AB8', '#E8C24A', '#6A9A4A', '#B86AA8', '#E8E0CC', '#D8884A', '#4AA8A0']
HAIR = [('short', '#2A2020'), ('long', '#6A3E22'), ('curly', '#1E1A1C'), ('bob', '#C8823A'), ('short', '#E8E4DC'),
        ('long', '#1E1A1C'), ('curly', '#8A5A34'), ('bob', '#2A2020')]
for k in range(16):
    h = HAIR[k % 8]
    MC.LOOKS[f'c{k}'] = dict(hair=h[0], hair_col=h[1], hat=None, outfit='robe', top=CROWD_COLS[(k * 3) % 8],
                             extra=dict(collar='#F4F0E6', hem='#F4F0E6'),
                             build=['regular', 'slim', 'big', 'short'][k % 4],
                             face=dict(beard=k % 3 == 0, beard_col=h[1]) if k % 2 == 0 else dict(blush=True),
                             seed=300 + k)
CROWD = [f'c{k}' for k in range(16)]


# ---------------------------------------------------------------- props
def lyre(lib, M, s=1.0):
    """A lyre about 0.5 m tall, its face towards -Y, standing on its sound box at the origin."""
    M = np.asarray(M) @ S(s)
    wood, gold = _m('#B8783E', spec=0.3), _m('#E8B83A', spec=0.8, shin=60)
    out = [(lib.mesh('ib_lyre_box', lambda: geo.ellipsoid(0.13, 0.05, 0.08, 20, 12)), M @ T(0, 0, 0.08), wood)]
    for sx in (-1, 1):
        arm = lib.mesh(f'ib_lyre_arm{sx}', lambda sx=sx: geo.tube(
            [(sx * 0.09, 0, 0.1), (sx * 0.17, 0, 0.26), (sx * 0.12, 0, 0.4), (sx * 0.15, 0, 0.5)], 0.016, n=8))
        out.append((arm, M, wood))
    out.append((lib.mesh('ib_lyre_bar', lambda: geo.xform(geo.cylinder(0.014, 0.34, 8), chain(T(-0.17, 0, 0.44),
                                                                                              Ry(math.pi / 2)))),
                M, gold))
    for k in range(5):
        x = -0.06 + 0.03 * k
        out.append((lib.mesh('ib_lyre_str', lambda: geo.cylinder(0.003, 0.3, 4)), M @ T(x, -0.01, 0.13),
                    _m('#F4F0E6', edges=0.0)))
    return out


def held_lyre(lib, an, yaw, s=0.8):
    h = np.array(an['hand_l'])
    return lyre(lib, chain(T(h[0], h[1], h[2] - 0.12), Rz(yaw)), s)


def club(lib, an, side='hand_r', up=0.0):
    h = np.array(an[side])
    m = lib.mesh('ib_club', lambda: geo.cylinder(0.035, 0.75, 10, r2=0.07))
    return [(m, chain(T(h[0], h[1], h[2] - 0.1), Rx(-0.3 - up)), _m('#6A4428'))]


def spear(lib, an):
    h = np.array(an['hand_r'])
    m = lib.mesh('ib_spear', lambda: geo.cylinder(0.025, 2.2, 6))
    tip = lib.mesh('ib_tip', lambda: geo.lathe([(0, 0.25), (0.06, 0.0), (0, 0.0)], n=8))
    return [(m, T(h[0], h[1], h[2] - 1.0), _m('#7A5232')), (tip, T(h[0], h[1], h[2] + 1.2), _m('#E8C84A', spec=0.8))]


def sack(lib, an):
    h = np.array(an['hand_l'])
    return [(lib.mesh('ib_sack', lambda: geo.ellipsoid(0.16, 0.14, 0.2, 16, 12)), T(h[0], h[1] + 0.05, h[2] - 0.15),
             _m('#C8A878'))]


def crane(lib, M, t=0.0, flap=1.0, seed=0):
    """A flying crane facing -Y: long neck forward, legs trailing, about 1.3 m long and 2 m across the wings."""
    M = np.asarray(M)
    body, black, red = _m('#E8E8EC', spec=0.2), _m('#26262C'), _m('#D8342A', edges=0.0)
    out = [(lib.mesh('ib_cr_body', lambda: geo.ellipsoid(0.13, 0.32, 0.12, 22, 14)), M, body),
           (lib.mesh('ib_cr_neck', lambda: geo.tube([(0, -0.25, 0.02), (0, -0.48, 0.05), (0, -0.7, 0.06)], 0.035,
                                                     n=8)), M, black),
           (lib.mesh('ib_cr_head', lambda: geo.sphere(0.055, 14, 10)), M @ T(0, -0.73, 0.07), black),
           (lib.mesh('ib_cr_crown', lambda: geo.sphere(0.03, 10, 8)), M @ T(0, -0.74, 0.115), red),
           (lib.mesh('ib_cr_beak', lambda: geo.xform(geo.cylinder(0.018, 0.17, 8, r2=0.0), Rx(math.pi / 2))),
            M @ T(0, -0.78, 0.065), _m('#5A5248')),
           (lib.mesh('ib_cr_legs', lambda: geo.tube([(0, 0.25, -0.03), (0, 0.55, -0.05), (0, 0.78, -0.06)], 0.014,
                                                     n=6)), M, black)]
    a = flap * 0.55 * math.sin(t * 5.0 + seed * 1.7)
    for sx in (-1, 1):
        W = M @ chain(T(sx * 0.1, 0.0, 0.03), Ry(sx * a))
        out.append((lib.mesh('ib_cr_wing', lambda: geo.ellipsoid(0.55, 0.2, 0.025, 22, 10)), W @ T(sx * 0.5, 0, 0),
                    body))
        out.append((lib.mesh('ib_cr_tip', lambda: geo.ellipsoid(0.22, 0.13, 0.03, 16, 8)), W @ T(sx * 0.92, 0.05, 0),
                    black))
    return out


def flock(lib, t, center, heading=0.0, n=9, speed=4.0, spread=1.6, s=1.0):
    """A V of cranes around center, flying towards heading (yaw, 0 = -Y) at speed m/s."""
    fwd = np.array([math.sin(heading), -math.cos(heading), 0.0])
    side = np.array([math.cos(heading), math.sin(heading), 0.0])
    c = np.asarray(center, float) + fwd * speed * t
    out = []
    for k in range(n):
        row = (k + 1) // 2
        sx = 0 if k == 0 else (1 if k % 2 else -1)
        p = c - fwd * row * spread * 0.8 * s + side * sx * row * spread * s + np.array([0, 0, 0.15 * math.sin(k)])
        out += crane(lib, chain(T(*p), Rz(heading), S(s)), t, seed=k)
    return out


# ---------------------------------------------------------------- sets
def _plane(lib, key, w, d, center, **mat):
    return (lib.mesh(key, lambda: geo.plane(w, d, 1, 1, center=center)), np.eye(4), mat)


LEAVES = ['#3E7A3A', '#4E8A3E', '#5A8E3A', '#2E6A34']


def _road(lib):
    items = [_plane(lib, 'ib_grass', 400, 400, (0, 0, 0), tex=lib.tex('grass', base='#4E7E2E', light='#7AA848',
                                                                      dark='#2E5420', seed=9), wsc=0.22,
                    tint=(1, 1, 1), edges=0.0),
             _plane(lib, 'ib_path', 3.2, 300, (0, 0, 0.01), tex=lib.tex('dirt', base='#B8946A'), wsc=0.35,
                    tint=(1, 1, 1), edges=0.0)]
    rng = np.random.default_rng(21)
    for k in range(70):
        y = rng.uniform(-70, 70)
        x = rng.choice([-1, 1]) * rng.uniform(3.6, 22)
        items += P3.tree(lib, chain(T(x, y, 0), Rz(rng.uniform(0, 6))), s=rng.uniform(1.8, 3.0),
                         leaf=LEAVES[k % 4], trunk='#5A3A24', seed=int(rng.integers(100)))
    for k in range(30):
        y = rng.uniform(-40, 40)
        x = rng.choice([-1, 1]) * rng.uniform(2.2, 6)
        items += P3.bush(lib, T(x, y, 0), s=rng.uniform(1.0, 1.8), leaf=LEAVES[k % 4], seed=k)
    for k in range(10):
        items += P3.rock(lib, T(rng.choice([-1, 1]) * rng.uniform(1.8, 3.0), rng.uniform(-30, 30), 0),
                         s=rng.uniform(0.3, 0.6), seed=k)
    hill = lib.mesh('ib_hill', lambda: geo.sphere(1.0, 40, 20))
    for x, y, sx, sz, col in ((-140, 200, 140, 50, '#5A8A4A'), (150, 230, 160, 60, '#6A9A5A'),
                              (0, 320, 220, 90, '#7A9AB8'), (-160, -220, 160, 50, '#5A8A4A'),
                              (160, -240, 160, 60, '#6A9A5A')):
        items.append((hill, chain(T(x, y, -sz * 0.35), S(sx, sx * 0.6, sz)), _m(col, edges=0.0, recv=False,
                                                                                 cast=False)))
    return items


def _road_day(lib):
    return _road(lib), dict(light='ib_day')


def _road_dusk(lib):
    return _road(lib), dict(light='ib_dusk')


def _road_morning(lib):
    return _road(lib), dict(light='ib_morning')


def column(lib, M, h=6.0, r=0.42):
    marble = _m('#EDE6D6', spec=0.15)
    return [(lib.mesh(f'ib_col:{h}', lambda: geo.cylinder(r, h, 20, r2=r * 0.85)), M, marble),
            (lib.mesh('ib_cap', lambda: geo.box(r * 2.4, r * 2.4, 0.22, center=(0, 0, 0.11))), M @ T(0, 0, h),
             marble)]


def temple(lib, M, ncol=6, w=16.0, h=6.0):
    marble = _m('#EDE6D6', spec=0.15)
    out = [(lib.mesh('ib_t_base', lambda: geo.box(w + 2, 10, 1.0, center=(0, 0, 0.5))), M, _m('#D8CEB8')),
           (lib.mesh('ib_t_step', lambda: geo.box(w + 3, 11, 0.5, center=(0, 0, 0.25))), M, _m('#CCC2AA')),
           (lib.mesh('ib_t_arch', lambda: geo.box(w + 1.2, 9.2, 1.2, center=(0, 0, 0.6))), M @ T(0, 0, 1 + h + 0.22),
            marble),
           (lib.mesh('ib_t_cella', lambda: geo.box(w - 4, 6, h, center=(0, 0, h / 2))), M @ T(0, 1.0, 1.0),
            _m('#D8C8A8'))]
    ped = lib.mesh('ib_t_ped', lambda: geo.extrude([(-(w + 1.2) / 2, 0), ((w + 1.2) / 2, 0), (0, 2.2)], 9.2,
                                                   center=(0, -4.6, 0)))
    out.append((ped, M @ T(0, 0, 1 + h + 1.42), marble))
    out.append((lib.mesh('ib_t_frieze', lambda: geo.box(w + 1.25, 0.1, 0.35, center=(0, 0, 0))),
                M @ T(0, -4.62, 1 + h + 0.8), _m('#2E5EA8', edges=0.0)))
    for k in range(ncol):
        x = -w / 2 + w * k / (ncol - 1)
        out += column(lib, M @ T(x, -4.0, 1.0), h)
    return out


def _agora(lib):
    ax, ay, _ = AG
    items = [_plane(lib, 'ib_ag_ground', 300, 300, (ax, ay + 40, 0), tex=lib.tex('dirt', base='#D4BC92'), wsc=0.3,
                    tint=(1, 1, 1), edges=0.0)]
    items += temple(lib, T(ax, ay + 14, 0))
    for k, (dx, dy, rz, wall, roof) in enumerate(((-18, 4, 0.2, '#F0E2C4', '#B8603A'), (18, 6, -0.2, '#E8D6B0',
                                                                                         '#A8502E'),
                                                  (-22, 18, 0.4, '#F2E8D0', '#B8603A'), (22, 20, -0.3, '#E8D6B0',
                                                                                          '#9A4A2A'))):
        items += P3.house(lib, chain(T(ax + dx, ay + dy, 0), Rz(rz)), w=6.0, d=5.0, h=3.4, wall=wall, roof=roof,
                          door='#5A7AA8', trim='#F4F0E6', seed=k)
    hill = lib.mesh('ib_hill', lambda: geo.sphere(1.0, 40, 20))
    items.append((hill, chain(T(ax + 30, ay + 160, -20), S(120, 60, 70)), _m('#8AA0B8', edges=0.0, recv=False,
                                                                             cast=False)))
    return items, dict(light='ib_city')


def _tier_mesh(k):
    r0, r1 = TIER_R0 + k * TIER_D, TIER_R0 + (k + 1) * TIER_D + 0.02
    n = 40
    outer = [(r1 * math.sin(a), -(r1 * math.cos(a))) for a in np.linspace(-ARC, ARC, n)]
    inner = [(r0 * math.sin(a), -(r0 * math.cos(a))) for a in np.linspace(ARC, -ARC, n)]
    m = geo.extrude(outer + inner, (k + 1) * TIER_H)
    return geo.xform(m, Rx(math.pi / 2))


def _theater(lib):
    tx, ty, _ = TH
    items = [_plane(lib, 'ib_th_ground', 300, 300, (tx, ty, 0), tex=lib.tex('grass', base='#7A8A4A', light='#9AAA5A',
                                                                            dark='#5A6A34', seed=3), wsc=0.22,
                    tint=(1, 1, 1), edges=0.0),
             (lib.mesh('ib_orch', lambda: geo.disc(TIER_R0, 48, 0.02)), T(tx, ty, 0), _m('#D8C8A4', edges=0.0))]
    stone = dict(tex=lib.tex('plaster', base='#D8CCB4'), wsc=0.6, tint=(1, 1, 1), edges=1.0)
    for k in range(NT):
        items.append((lib.mesh(f'ib_tier{k}', lambda k=k: _tier_mesh(k)), T(tx, ty, 0), stone))
    items.append((lib.mesh('ib_skene', lambda: geo.box(16, 3, 4.2, center=(0, 0, 2.1))), T(tx, ty - 10.5, 0),
                  _m('#E4D8C0')))
    items.append((lib.mesh('ib_stage', lambda: geo.box(16, 3.5, 1.0, center=(0, 0, 0.5))), T(tx, ty - 7.8, 0),
                  _m('#C8B48E')))
    for k in range(7):
        items += column(lib, T(tx - 6 + 2 * k, ty - 8.8, 1.0), 3.2, 0.2)
    rng = np.random.default_rng(5)
    for k in range(18):
        a = rng.uniform(-1.4, 1.4)
        r = rng.uniform(TIER_R0 + NT * TIER_D + 3, 40)
        items += P3.tree(lib, T(tx + r * math.sin(a), ty + r * math.cos(a), 0), s=rng.uniform(2.0, 3.0),
                         leaf=LEAVES[k % 4], trunk='#5A3A24', seed=k)
    hill = lib.mesh('ib_hill', lambda: geo.sphere(1.0, 40, 20))
    for x, y, sx, sz, col in ((-140, -200, 160, 70, '#8AA0B8'), (140, -230, 160, 60, '#9AAEC4'),
                              (0, 200, 200, 60, '#6A8A4A')):
        items.append((hill, chain(T(tx + x, ty + y, -sz * 0.35), S(sx, sx * 0.6, sz)),
                      _m(col, edges=0.0, recv=False, cast=False)))
    # the far crowd: heads and shoulders as plain shapes
    head = lib.mesh('ib_dot_head', lambda: geo.sphere(0.15, 10, 8))
    body = lib.mesh('ib_dot_body', lambda: geo.ellipsoid(0.17, 0.12, 0.22, 10, 8))
    rng = np.random.default_rng(8)
    for k in range(NT):
        r = TIER_R0 + k * TIER_D + 0.45
        z = (k + 1) * TIER_H
        for a in np.arange(-ARC + 0.05, ARC - 0.05, 0.42 / r):
            if k in (2, 3, 4) and abs(a) < 0.45:
                continue                            # the real people sit here
            a2 = a + rng.uniform(-0.02, 0.02)
            px, py = tx + r * math.sin(a2), ty + r * math.cos(a2)
            col = CROWD_COLS[int(rng.integers(8))]
            items.append((body, T(px, py, z + 0.2), _m(col, edges=0.0)))
            items.append((head, T(px, py, z + 0.55), _m('#F4EEE6', edges=0.0)))
    return items, dict(light='ib_city')


# ---------------------------------------------------------------- the theater's seated people
def seat(k, a):
    """(x, y, z) of a seat on tier k at angle a (0 = the middle, + to screen-right for the audience's view)."""
    r = TIER_R0 + k * TIER_D + 0.35
    return TH[0] + r * math.sin(a), TH[1] + r * math.cos(a), (k + 1) * TIER_H - 0.43


def _yaw_at(a):
    return -a


ROB = [(3, -0.035), (3, 0.035)]      # rob1 then rob2, side by side
FRONT = [(2, -0.03), (2, -0.12), (2, 0.1)]   # the man in front of rob1, then the next ones
SEATED = [(k, a) for k in (2, 3, 4) for a in np.arange(-0.42, 0.43, 0.085)
          if all(abs(a - b) > 0.05 for kk, b in ROB + FRONT if kk == k)]


def audience(lib, t, turned=(), expr='happy', rob_expr=('smile', 'smile'), rob_arms=(('hip', 'hip'), ('hip', 'hip')),
             rob_look=((0, 0), (0, 0)), skip_far=False, front_expr='suspicious', crowd_look=None):
    items = []
    for j, (k, a) in enumerate(SEATED):
        if skip_far and k == 4:
            continue
        x, y, z = seat(k, a)
        e = expr if crowd_look is None else 'suspicious'
        yaw = _yaw_at(a) if crowd_look is None else face_to((x, y), crowd_look)
        it, _ = pose(lib, CROWD[(j * 5) % 16], (x, y), yaw=yaw, t=t + j * 0.31, z=z, sit=0.43, expr=e,
                     arms=('down', 'down') if j % 3 else ('hip', 'down'))
        items += it
    for j, (k, a) in enumerate(FRONT):
        x, y, z = seat(k, a)
        u = turned[j] if j < len(turned) else 0.0
        yaw = _yaw_at(a) + math.pi * E.ease(u)
        it, _ = pose(lib, ['c3', 'c10', 'c7'][j], (x, y), yaw=yaw, t=t + j, z=z, sit=0.43,
                     expr=front_expr if u > 0.5 else expr, arms=('down', 'down'))
        items += it
    ans = []
    for j, (k, a) in enumerate(ROB):
        x, y, z = seat(k, a)
        it, an = pose(lib, ['rob1', 'rob2'][j], (x, y), yaw=_yaw_at(a), t=t + 3 + j, z=z, sit=0.43, expr=rob_expr[j],
                      arms=rob_arms[j], look=rob_look[j])
        items += it
        ans.append(an)
    return items, ans


def actors(lib, t):
    items = []
    for k, (who, dx, arms) in enumerate((('c9', -1.5, ('up', 'point')), ('c14', 1.6, ('chin', 'down')))):
        it, _ = pose(lib, who, (TH[0] + dx, TH[1] - 7.6), yaw=math.pi + face_to((dx, -7.6), (0, 8)) - math.pi, t=t,
                     z=1.0, expr='shock' if k else 'talk', arms=arms, talk=k == 0, scale=1.1)
        items += it
    return items


# ---------------------------------------------------------------- road people
def poet_walk(lib, t, y, expr='happy', yaw=0.0):
    it, an = pose(lib, 'iby', (0.2, y), yaw=yaw, t=t, expr=expr, arms=('hold', 'swing'), legs='walk', walk=t * 5.5)
    return it + held_lyre(lib, an, yaw), an


def robbers(lib, t, at, yaw, expr='evil', up=0.0, legs='stand', jump=0.0):
    items, ans = [], []
    for k, (who, dx) in enumerate((('rob1', -0.6), ('rob2', 0.6))):
        z = jump * max(0.0, math.sin(min(1.0, t / 0.5) * math.pi)) * 0.5
        it, an = pose(lib, who, (at[0] + dx, at[1]), yaw=yaw, t=t + k, z=z, expr=expr,
                      arms=('up' if up > 0.5 else 'hold', 'fist'), legs=legs)
        items += it + club(lib, an, 'hand_l', up)
        ans.append(an)
    return items, ans


# ---------------------------------------------------------------- scenes
def s_poet(lib, t, x, st):
    k, since, d = which(x, t, 4)
    ax, ay, _ = AG
    it, an = pose(lib, 'iby', (ax, ay + 7.0), yaw=0.0, t=t, z=1.0, expr='happy', arms=('hold', 'wave'), talk=True)
    it += held_lyre(lib, an, 0.0)
    fans = []
    for j in range(10):
        p = (ax - 4.5 + j, ay + 1.0 - 1.2 * (j % 2))
        f, _ = pose(lib, CROWD[j], p, yaw=math.pi + face_to(p, (ax, ay + 7)) - math.pi, t=t + j, expr='joy',
                    arms=('cheer', 'cheer') if j % 2 else ('wave', 'down'))
        fans += f
    if k == 0:
        c_ = drift(since, d, (ax, ay + 7.0, 1.9), 3.6, 3.0, 0.35, 0.25, 0.05, 0.03, 38)
        return shot(lib, t, since, c_, it + fans, dof=0.6)
    c_ = drift(since, d, (ax, ay + 8.0, 4.0), 22.0, 19.0, -0.2, -0.1, 0.12, 0.08, 44)
    return shot(lib, t, since, c_, it + fans, dof=0.1)


def s_walking(lib, t, x, st):
    y = 6.0 - 1.0 * t
    it, an = poet_walk(lib, t, y)
    k, since, d = which(x, t, 5)
    if k == 0:
        c_ = drift(since, d, (0.2, y, 1.1), 5.5, 4.8, 0.6, 0.5, 0.08, 0.06, 40)
    else:
        c_ = drift(since, d, (0.0, y - 4, 1.0), 26.0, 22.0, 0.15, 0.1, 0.42, 0.36, 44)
    return shot(lib, t, since, c_, it, dof=0.3)


def s_robbers(lib, t, x, st):
    k, since, d = which(x, t, 5)
    y = 2.0
    it, an = pose(lib, 'iby', (0.2, y), yaw=0.0, t=t, expr='shock' if k else 'neutral', arms=('hold', 'face' if k else 'swing'),
                  legs='stand' if k else 'walk', walk=t * 5.5)
    it += held_lyre(lib, an, 0.0)
    if k == 0:
        c_ = drift(since, d, (0.0, 2.0, 1.0), 9.0, 8.0, 0.5, 0.4, 0.1, 0.08, 42)
        return shot(lib, t, since, c_, it, dof=0.2, light='ib_dusk')
    r, _ = robbers(lib, since, (0.2, y - 2.4), math.pi, 'evil', up=1.0, jump=1.0)
    c_ = move(since, d, cam((5.0, y - 7.0, 1.5), (0.2, y - 1.0, 1.0), 44), cam((4.2, y - 6.0, 1.4), (0.2, y - 1.0, 1.0), 42))
    return shot(lib, t, since, c_, it + r, dof=0.3, light='ib_dusk')


def s_alone(lib, t, x, st):
    y = 2.0
    it, an = pose(lib, 'iby', (0.2, y), yaw=0.0, t=t, expr='scared', arms=('hold', 'face'))
    it += held_lyre(lib, an, 0.0)
    r, _ = robbers(lib, t, (0.2, y - 2.4), math.pi, 'evil', up=1.0)
    k, since, d = which(x, t, 5)
    if k == 0:
        c_ = drift(since, d, tuple(np.array(an['head']) + np.array([0, 0, -0.1])), 2.6, 2.2, 0.3, 0.2, 0.02, 0.0, 36)
        return shot(lib, t, since, c_, it + r, dof=0.8, light='ib_dusk')
    c_ = drift(since, d, (0.2, y - 1.2, 0.5), 34.0, 40.0, 0.0, 0.08, 1.05, 1.1, 40)
    return shot(lib, t, since, c_, it + r, dof=0.0, light='ib_dusk')


def s_cranes(lib, t, x, st):
    k, since, d = which(x, t, 5)
    if k == 0:
        c_ = cam((0.2, 3.5, 1.0), (0.2, -6.0, 9.0), 46)
        c_ = move(since, d, c_, cam((0.2, 3.5, 1.0), (0.6, -6.0, 9.6), 44))
        return shot(lib, t, since, c_, flock(lib, t, (-1.0, 8.0, 12.0), heading=-0.25, speed=3.0), dof=0.0,
                    light='ib_dusk')
    it, an = pose(lib, 'iby', (0.2, 2.0), yaw=0.0, t=t, expr='worried', arms=('hold', 'down'), look=(0, 0.5))
    r, _ = robbers(lib, t, (0.2, -0.4), math.pi, 'evil', up=1.0)
    c_ = drift(since, d, (0.2, 1.0, 4.0), 12.0, 10.5, 0.45, 0.35, -0.12, -0.15, 46)
    return shot(lib, t, since, c_, it + held_lyre(lib, an, 0) + r + flock(lib, t, (-2.0, 10.0, 11.0), -0.25, speed=3.0),
                dof=0.0, light='ib_dusk')


def s_fell(lib, t, x, st):
    it, an = pose(lib, 'iby', (0.2, 2.0), yaw=0.0, t=t, expr='sad', arms=('down', 'reach'), legs='kneel',
                  look=(0, 0.5))
    r, _ = robbers(lib, t, (0.2, -0.6), math.pi, 'evil', up=1.0)
    c_ = drift(t, x.dur, (0.2, 0.8, 0.9), 8.0, 6.5, -0.75, -0.65, 0.22, 0.18, 42)
    return shot(lib, t, t, c_, it + r + flock(lib, t + 4, (-2.0, 10.0, 11.0), -0.25, speed=3.0), dof=0.3,
                light='ib_dusk')


def s_witness(lib, t, x, st):
    k, since, d = which(x, t, 4)
    it, an = pose(lib, 'iby', (0.2, 2.0), yaw=0.0, t=t, expr='determined', arms=('down', 'point_up'), legs='kneel',
                  look=(0, 0.5), talk=True)
    if k == 0:
        h = np.array(an['head'])
        c_ = move(since, d, cam(h + np.array([0.5, -2.2, -0.5]), h + np.array([0, 0, 0.1]), 36),
                  cam(h + np.array([0.35, -1.7, -0.45]), h + np.array([0, 0, 0.1]), 34))
        return shot(lib, t, since, c_, it, dof=0.9, light='ib_dusk')
    c_ = move(since, d, cam((0.2, 2.6, 0.9), (0.0, -8.0, 11.0), 50), cam((0.2, 2.6, 0.9), (0.0, -8.0, 11.0), 44))
    return shot(lib, t, since, c_, it + flock(lib, t + 6, (-3.0, 4.0, 13.0), -0.25, speed=3.0), dof=0.0,
                light='ib_dusk')


def s_laughed(lib, t, x, st):
    k, since, d = which(x, t, 3, 7)
    if k < 2:
        items, ans = [], []
        for j, (who, dx) in enumerate((('rob1', -0.5), ('rob2', 0.5))):
            it, an = pose(lib, who, (dx, -1.0), yaw=math.pi, t=t + j, expr='laugh',
                          arms=('hold', 'hip') if j == 0 else ('hip', 'hold'), lean=-0.1 + 0.05 * math.sin(t * 12))
            items += it
            ans.append(an)
        items += club(lib, ans[1], 'hand_l') + sack(lib, ans[0])
        items += lyre(lib, chain(T(*np.array(ans[1]['hand_r']) - np.array([0, 0, 0.2])), Rz(math.pi)), 0.7) if k == 1 else []
        c_ = drift(since, d, (0.0, -1.0, 1.2), 4.0, 3.4, math.pi + 0.3 - 0.5 * k, math.pi + 0.2 - 0.5 * k, 0.06, 0.04, 40)
        return shot(lib, t, since, c_, items, dof=0.5, light='ib_dusk')
    items = []
    for j, (who, dx) in enumerate((('rob1', -0.5), ('rob2', 0.5))):
        it, an = pose(lib, who, (dx, -3.0 - 1.2 * since), yaw=0.0, t=t + j, expr='smug', arms=('hold', 'swing'),
                      legs='walk', walk=since * 5.5 + j)
        items += it
    c_ = drift(since, d, (0.0, -3.0, 1.0), 11.0, 13.0, math.pi, math.pi, 0.25, 0.3, 40)
    return shot(lib, t, since, c_, items, dof=0.1, light='ib_dusk')


def s_found(lib, t, x, st):
    k, since, d = which(x, t, 3)
    items = lyre(lib, chain(T(0.3, 1.6, 0.06), Rx(-math.pi / 2 + 0.1), Rz(0.4)), 0.9)
    if k == 0:
        c_ = drift(since, d, (0.3, 1.8, 0.1), 1.6, 1.3, 0.4, 0.3, 0.35, 0.3, 38)
        return shot(lib, t, since, c_, items, dof=0.9, light='ib_morning')
    it, an = pose(lib, 'c4', (0.4, 0.2), yaw=0.0, t=t, expr='shock', arms=('face', 'face'))
    c_ = drift(since, d, (0.3, 1.0, 0.8), 5.5, 4.8, 0.5, 0.4, 0.12, 0.1, 40)
    return shot(lib, t, since, c_, items + it, dof=0.4, light='ib_morning')


def angry_crowd(lib, t, n=14):
    ax, ay, _ = AG
    items = []
    for j in range(n):
        p = (ax - 5.0 + (j % 7) * 1.6 + 0.4 * (j // 7), ay + 2.0 - 1.6 * (j // 7))
        it, _ = pose(lib, CROWD[j % 16], p, yaw=math.pi + 0.15 * math.sin(j), t=t + j * 0.4, expr='angry',
                     arms=('fist', 'point_up') if j % 2 else ('fist', 'fist'), lean=0.05 * math.sin(t * 9 + j))
        items += it
    return items


def s_angry(lib, t, x, st):
    k, since, d = which(x, t, 5)
    ax, ay, _ = AG
    if k == 0:
        c_ = drift(since, d, (ax, ay + 1.0, 1.2), 9.0, 7.5, math.pi + 0.3, math.pi + 0.15, 0.08, 0.05, 42)
        return shot(lib, t, since, c_, angry_crowd(lib, t), dof=0.2)
    it, an = pose(lib, 'c6', (ax, ay + 2.0), yaw=math.pi, t=t, expr='worried', arms=('shrug', 'shrug'), talk=True)
    c_ = drift(since, d, tuple(np.array(an['head']) + np.array([0, 0, -0.2])), 2.8, 2.4, math.pi - 0.3, math.pi - 0.2,
               0.02, 0.0, 38)
    return shot(lib, t, since, c_, angry_crowd(lib, t) + it, dof=0.8)


def s_never(lib, t, x, st):
    ax, ay, _ = AG
    items = angry_crowd(lib, t)
    ans = []
    for j, (who, dx) in enumerate((('rob1', -0.45), ('rob2', 0.45))):
        it, an = pose(lib, who, (ax + 4.0 + dx, ay + 5.2), yaw=math.pi + 0.3, t=t + j, expr='side_eye' if j else 'smug',
                      arms=('cross', 'cross') if j else ('fist', 'hip'))
        items += it
        ans.append(an)
    c_ = drift(t, x.dur, (ax + 4.0, ay + 5.2, 1.3), 5.0, 3.6, math.pi + 0.1, math.pi + 0.25, 0.03, 0.02, 38)
    return shot(lib, t, t, c_, items, dof=0.6)


def s_theater(lib, t, x, st):
    tx, ty, _ = TH
    items, _ = audience(lib, t)
    c_ = drift(t, x.dur, (tx, ty + 6.0, 2.0), 34.0, 28.0, 0.0, 0.12, 0.42, 0.34, 44)
    return shot(lib, t, t, c_, items + actors(lib, t), dof=0.0)


def s_crowd(lib, t, x, st):
    k, since, d = which(x, t, 5)
    items, ans = audience(lib, t, rob_expr=('smile', 'smug'))
    x0, y0, z0 = seat(3, 0.0)
    if k == 0:
        c_ = drift(since, d, (x0, y0, z0 + 1.0), 9.0, 7.5, -0.5, -0.3, 0.12, 0.1, 42)
        return shot(lib, t, since, c_, items, dof=0.2)
    c_ = move(since, d, cam((x0 + 0.2, y0 - 4.2, z0 + 1.3), (x0, y0, z0 + 1.0), 40),
              cam((x0 + 0.1, y0 - 2.8, z0 + 1.2), (x0, y0, z0 + 1.0), 38))
    return shot(lib, t, since, c_, items, dof=0.6)


def s_flock(lib, t, x, st):
    k, since, d = which(x, t, 6)
    tx, ty, _ = TH
    items, _ = audience(lib, t)
    birds = flock(lib, t - x.W[6] if len(x.W) > 6 else t, (tx + 1.0, ty + 6.0, 13.0), heading=0.1, speed=3.5, n=11,
                  spread=2.0)
    if k == 0:
        c_ = drift(since, d, (tx, ty - 7.6, 2.2), 6.0, 5.0, math.pi - 0.2, math.pi - 0.1, -0.05, -0.05, 40)
        return shot(lib, t, since, c_, actors(lib, t) + items, dof=0.4)
    x0, y0, z0 = seat(6, 0.3)
    c_ = move(since, d, cam((x0, y0 + 0.5, z0 + 1.6), (tx, ty - 6.0, 11.0), 58),
              cam((x0, y0 + 0.5, z0 + 1.6), (tx - 1.0, ty - 8.0, 11.0), 54))
    return shot(lib, t, since, c_, items + birds, dof=0.0)


def _rob_cam(near=True):
    x0, y0, z0 = seat(3, 0.0)
    if near:
        return cam((x0 + 0.5, y0 - 2.6, z0 + 1.0), (x0, y0, z0 + 0.85), 36)
    return cam((x0 + 0.8, y0 - 4.2, z0 + 1.3), (x0, y0, z0 + 0.8), 38)


def s_lookup(lib, t, x, st):
    tx, ty, _ = TH
    up = min(1.0, t / 0.6)
    laugh = t > x.W[5] if len(x.W) > 5 else t > 1.2
    items, _ = audience(lib, t, rob_expr=('laugh' if laugh else 'shock', 'smile'),
                        rob_arms=(('point_up', 'hip'), ('hip', 'hip')), rob_look=((0, 0.5 * up), (0, 0)), skip_far=True)
    c_ = move(t, x.dur, _rob_cam(False), _rob_cam(True))
    birds = flock(lib, t + 3, (tx + 1.0, ty + 6.0, 13.0), heading=0.1, speed=3.5, n=11, spread=2.0)
    return shot(lib, t, t, c_, items + birds, dof=0.6)


def s_blurt(lib, t, x, st):
    k, since, d = which(x, t, 4)
    items, ans = audience(lib, t, rob_expr=('laugh', 'nervous'), rob_arms=(('point_up', 'hip'), ('down', 'down')),
                          rob_look=((0.4, 0.3), (0, 0)), skip_far=True)
    h = np.array(ans[0]['head'])
    if k == 0:
        c_ = move(since, d, cam(h + np.array([0.9, -1.9, 0.1]), h + np.array([0.15, 0, -0.05]), 36),
                  cam(h + np.array([0.7, -1.6, 0.1]), h + np.array([0.15, 0, -0.05]), 34))
        return shot(lib, t, since, c_, items, dof=0.8)
    h2 = np.array(ans[1]['head'])
    c_ = drift(since, d, tuple(h2 - np.array([0.15, 0, 0.05])), 2.0, 1.7, 0.25, 0.15, 0.04, 0.02, 34)
    return shot(lib, t, since, c_, items, dof=0.9)


def s_turned(lib, t, x, st):
    u = min(1.0, max(0.0, (t - 0.5) / 0.6))
    items, ans = audience(lib, t, turned=(u,), rob_expr=('smile', 'nervous'), skip_far=True)
    x0, y0, z0 = seat(2, -0.03)
    h = np.array(ans[0]['head'])
    c_ = move(t, x.dur, cam(h + np.array([-1.4, 0.9, 0.35]), (x0, y0, z0 + 0.8), 40),
              cam(h + np.array([-1.1, 0.7, 0.3]), (x0, y0, z0 + 0.8), 36))
    return shot(lib, t, t, c_, items, dof=0.6)


def s_next(lib, t, x, st):
    k, since, d = which(x, t, 3, 6)
    u2 = min(1.0, max(0.0, (t - x.W[3] if len(x.W) > 3 else t - 0.8) / 0.5))
    u3 = min(1.0, max(0.0, (t - x.W[6] if len(x.W) > 6 else t - 1.5) / 0.5))
    items, ans = audience(lib, t, turned=(1.0, u2, u3), rob_expr=('nervous', 'nervous'), skip_far=True)
    j = [0, 1, 2][k]
    x0, y0, z0 = seat(*FRONT[j])
    h = np.array(ans[0]['head'])
    c_ = drift(since, d, (x0, y0, z0 + 0.8), 2.4, 2.0, math.pi + 0.2 * (j - 1), math.pi + 0.15 * (j - 1), 0.55, 0.5, 38)
    return shot(lib, t, since, c_, items, dof=0.7)


def s_nobody(lib, t, x, st):
    x0, y0, z0 = seat(3, 0.0)
    items, ans = audience(lib, t, turned=(1.0, 1.0, 1.0), rob_expr=('scared', 'nervous'),
                          rob_arms=(('face', 'down'), ('down', 'down')), crowd_look=(x0, y0))
    k, since, d = which(x, t, 5)
    if k == 0:
        c_ = drift(since, d, (x0, y0, z0 + 0.6), 12.0, 10.0, 0.0, 0.1, 0.35, 0.3, 42)
    else:
        h = np.array(ans[0]['head'])
        c_ = drift(since, d, tuple(h + np.array([0.3, 0, -0.1])), 2.6, 2.2, -0.15, -0.05, 0.02, 0.0, 36)
    return shot(lib, t, since, c_, items, dof=0.3 + 0.5 * k)


def s_taken(lib, t, x, st):
    ax, ay, _ = AG
    items = []
    y = ay + 4.0 - 0.9 * t
    for j, (who, dx) in enumerate((('rob1', -0.8), ('rob2', 0.8))):
        it, _ = pose(lib, who, (ax + dx, y), yaw=0.0, t=t + j, expr='sad', arms=('behind', 'behind'), legs='walk',
                     walk=t * 5 + j)
        items += it
        for g, gx in enumerate((-0.75, 0.75)):
            p = (ax + dx + gx * 0.9, y + 0.4)
            it, an = pose(lib, 'guard', p, yaw=0.0, t=t + j + g, expr='determined', arms=('hold', 'swing'),
                          legs='walk', walk=t * 5 + g)
            items += it + spear(lib, an)
    c_ = drift(t, x.dur, (ax, y - 1.0, 1.2), 9.0, 7.0, 0.2, 0.05, 0.08, 0.05, 42)
    return shot(lib, t, t, c_, items + angry_crowd(lib, t, 7), dof=0.3)


def s_confessed(lib, t, x, st):
    ax, ay, _ = AG
    it, an = pose(lib, 'judge', (ax, ay + 8.0), yaw=0.0, t=t, z=1.0, expr='angry', arms=('point', 'hip'))
    items = list(it)
    for j, (who, dx) in enumerate((('rob1', -0.7), ('rob2', 0.7))):
        r, _ = pose(lib, who, (ax + dx, ay + 4.0), yaw=math.pi, t=t + j, expr='cry', arms=('face', 'face'),
                    legs='kneel')
        items += r
    c_ = drift(t, x.dur, (ax, ay + 5.0, 1.4), 7.0, 5.8, 0.35, 0.25, 0.12, 0.1, 42)
    return shot(lib, t, t, c_, items, dof=0.3)


def s_after(lib, t, x, st):
    tx, ty, _ = TH
    birds = flock(lib, t, (tx + 2.0, ty + 2.0, 14.0), heading=-0.3, speed=3.0, n=11, spread=2.0)
    c_ = drift(t, x.dur, (tx + 3.0, ty - 2.0, 12.0), 22.0, 26.0, math.pi + 0.3, math.pi + 0.2, 0.15, 0.2, 44,
               t1=(tx + 5.0, ty - 9.0, 13.0))
    return shot(lib, t, t, c_, birds, dof=0.0, light='ib_dusk')


SET_OF = dict(poet=_agora, walking=_road_day, robbers=_road_dusk, alone=_road_dusk, cranes=_road_dusk,
              fell=_road_dusk, witness=_road_dusk, laughed=_road_dusk, found=_road_morning, angry=_agora,
              never=_agora, theater=_theater, crowd=_theater, flock=_theater, lookup=_theater, blurt=_theater,
              turned=_theater, next=_theater, nobody=_theater, taken=_agora, confessed=_agora, after=_theater)
SCENES = {k: dict(set=v, draw=globals()['s_' + k]) for k, v in SET_OF.items()}
