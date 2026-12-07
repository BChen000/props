"""The Dragon Under the Hill (the Wawel Dragon): one scene per narration line in the no-outline look.

Places (metres, Z up): Wawel Hill, a big mound centred at HILL with the king's castle (../ballhead-toon/castle3d.py,
scaled to CS) on top, facing the river at -Y; the dragon's cave mouth at CAVE in the hill's front; the river along X at
RIVER_Y (its water drops as the dragon drinks); the town square with a wooden stage at TOWN, west of the hill; the
pasture east of it at FIELD. People face -Y at yaw 0.

Props: dragon(...) a big round-bellied toon dragon (mouth, belly swell, wing flap, burning glow; metal=True gives the
bronze statue), horse, cow, sheep, sack, needle.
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
from geo import T, S, Rx, Ry, Rz, chain  # noqa: E402
from shots import cam, move, drift, which, shot, pose, face_to, moon_for  # noqa: E402

_m = MC._m
HILL = np.array([0.0, 14.0, -5.0])
HILL_R = (42.0, 26.0, 19.0)
CAVE = np.array([6.0, -11.0, 0.0])        # the middle of the cave mouth's floor; the cave runs into +Y
RIVER_Y = (-34.0, -20.0)
TOWN = np.array([-26.0, -12.0, 0.0])
FIELD = np.array([22.0, -12.0, 0.0])
STATUE = CAVE + np.array([-4.2, -2.6, 0.0])
CS = 0.42                                  # the castle's scale

stage.LIGHT['ww_day'] = dict(sun_dir=(-0.4, -0.5, 0.78), sun_col=(1.6, 1.48, 1.24), amb_top=(0.38, 0.46, 0.66),
                             amb_bot=(0.28, 0.27, 0.2), sky='toon:day', fog_col=(0.66, 0.78, 0.86), fog_d=0.004,
                             fog_start=40, fog_max=0.45, ramp=(-0.45, 0.85), shadow=dict(radius=30.0, soft=2.2))
stage.LIGHT['ww_night'] = dict(sun_dir=(0.35, -0.55, 0.75), sun_col=(0.55, 0.62, 1.05), amb_top=(0.26, 0.3, 0.58),
                               amb_bot=(0.12, 0.12, 0.24), sky='toon:night', fog_col=(0.10, 0.13, 0.3), fog_d=0.008,
                               fog_start=20, fog_max=0.6, ramp=(-0.45, 0.85), rim=0.35, rim_col=(0.6, 0.7, 1.0),
                               shadow=dict(radius=14.0, soft=2.5), head_lit_mul=1.5, head_shade_mul=1.3)
stage.LIGHT['ww_dawn'] = dict(sun_dir=(-0.75, -0.4, 0.4), sun_col=(2.3, 1.6, 1.08), amb_top=(0.46, 0.42, 0.66),
                              amb_bot=(0.36, 0.28, 0.24), sky='toon:dawn', fog_col=(0.92, 0.72, 0.68), fog_d=0.006,
                              fog_start=30, fog_max=0.5, ramp=(-0.45, 0.85), shadow=dict(radius=24.0, soft=2.4))
stage.LIGHT['ww_dusk'] = dict(sun_dir=(0.5, -0.6, 0.3), sun_col=(2.2, 1.3, 0.8), amb_top=(0.42, 0.34, 0.58),
                              amb_bot=(0.3, 0.22, 0.22), sky='toon:dawn', fog_col=(0.8, 0.56, 0.52), fog_d=0.006,
                              fog_start=30, fog_max=0.5, ramp=(-0.45, 0.85), shadow=dict(radius=24.0, soft=2.4))

# ---------------------------------------------------------------- cast
MC.LOOKS.update({
    'king': dict(hat='crown', hat_col='#E8B83A', hair='short', hair_col='#C8C0B0', outfit='robe', top='#B8282E',
                 extra=dict(collar='#F4F0E6', sash='#E8B83A', hem='#F4F0E6'), build='big',
                 face=dict(beard=True, beard_col='#C8C0B0', mustache='walrus', mustache_col='#C8C0B0'), seed=501),
    'princess': dict(hat='crown', hat_col='#E8B83A', hair='long', hair_col='#E8C060', outfit='robe', top='#E87AA8',
                     extra=dict(collar='#F4F0E6', hem='#F4F0E6', sash='#E8B83A'), build='short',
                     face=dict(blush=True), seed=503),
    'skuba': dict(hair='curly', hair_col='#8A5A34', hat=None, outfit='robe', top='#8A6A4A',
                  extra=dict(collar='#C8B48A', sash='#5A3A22', hem='#C8B48A'), build='slim', face=dict(blush=True),
                  seed=505),
    'knight1': dict(hat='helmet', hat_col='#B8BEC8', hair='short', hair_col='#3A2A20', outfit='robe', top='#9AA2AE',
                    extra=dict(collar='#C8342A', sash='#C8342A'), build='big', seed=507),
    'knight2': dict(hat='helmet', hat_col='#B8BEC8', hair='short', hair_col='#C89A5A', outfit='robe', top='#9AA2AE',
                    extra=dict(collar='#2E5EA8', sash='#2E5EA8'), build='regular',
                    face=dict(mustache='handlebar', mustache_col='#C89A5A'), seed=509),
    'knight3': dict(hat='helmet', hat_col='#B8BEC8', hair='short', hair_col='#1E1A1C', outfit='robe', top='#9AA2AE',
                    extra=dict(collar='#E8B83A', sash='#E8B83A'), build='regular',
                    face=dict(beard=True, beard_col='#1E1A1C'), seed=511),
    'prince1': dict(hat='crown', hat_col='#E8B83A', hair='short', hair_col='#1E1A1C', outfit='robe', top='#2E5EA8',
                    extra=dict(collar='#F4F0E6', sash='#E8B83A'), build='regular', seed=513),
    'prince2': dict(hat='crown', hat_col='#E8B83A', hair='curly', hair_col='#C8823A', outfit='robe', top='#3E8A4A',
                    extra=dict(collar='#F4F0E6', sash='#E8B83A'), build='slim', seed=515),
    'prince3': dict(hat='crown', hat_col='#E8B83A', hair='short', hair_col='#E8C878', outfit='robe', top='#7A3A8A',
                    extra=dict(collar='#F4F0E6', sash='#E8B83A'), build='big',
                    face=dict(mustache='handlebar', mustache_col='#E8C878'), seed=517),
    'tour1': dict(hat='cap', hat_col='#2E5EA8', hair='short', hair_col='#2A2020', outfit='tee', top='#E8504A',
                  bottom='#3A4A6A', build='regular', seed=519),
    'tour2': dict(hat=None, hair='bob', hair_col='#C8823A', outfit='tee', top='#3AA8A0', bottom='#2A2A34',
                  build='short', face=dict(blush=True), seed=521),
    'tour3': dict(hat='beanie', hat_col='#E8B83A', hair='short', hair_col='#1E1A1C', outfit='tee', top='#6A4AB8',
                  bottom='#3A4A6A', build='slim', seed=523),
})
TOWNS = []
for k in range(8):
    MC.LOOKS[f'tf{k}'] = dict(hair=['short', 'long', 'curly', 'bob'][k % 4],
                              hair_col=['#2A2020', '#8A5A34', '#C8823A', '#1E1A1C'][k % 4], hat=None, outfit='robe',
                              top=['#C8564A', '#4A7AB8', '#E8C24A', '#6A9A4A', '#B86AA8', '#D8884A', '#4AA8A0',
                                   '#8A6A4A'][k], extra=dict(collar='#F4F0E6', hem='#F4F0E6'),
                              build=['regular', 'slim', 'big', 'short'][k % 4],
                              face=dict(blush=True) if k % 2 else dict(beard=k % 3 == 0, beard_col='#2A2020'),
                              seed=600 + k)
    TOWNS.append(f'tf{k}')


# ---------------------------------------------------------------- the dragon
GREEN, BELLY, SPIKE, WING = '#4E9A3A', '#E8D27A', '#E8782A', '#3A7A2E'


def dragon(lib, M, t=0.0, mouth=0.0, belly=1.0, flap=0.0, glow=0.0, metal=False, walk=None, look=0.0, eyes='open',
           head_dip=0.0):
    """A toon dragon about 7 m nose to tail, facing -Y, standing on z=0. mouth 0..1 opens the jaw, belly scales the
    belly round, flap 0..1 beats the wings, glow 0..1 turns the belly fiery, walk is a leg phase. head_dip lowers the
    neck towards the ground (drinking); look turns the head."""
    M = np.asarray(M)
    if metal:
        mat = lambda c: _m('#6A5E50', spec=1.0, shin=60)  # noqa: E731
    else:
        mat = lambda c: _m(c, spec=0.25)  # noqa: E731
    g = np.array([78, 154, 58])
    hot = np.array([232, 80, 40])
    belly_col = '#%02X%02X%02X' % tuple(int(v) for v in np.array([232, 210, 122]) * (1 - glow) + hot * glow)
    body_col = '#%02X%02X%02X' % tuple(int(v) for v in g * (1 - 0.5 * glow) + hot * 0.5 * glow)
    bz = 1.75 + 0.35 * (belly - 1)
    out = [(lib.mesh('ww_body', lambda: geo.ellipsoid(1.0, 1.0, 1.0, 36, 24)), M @ chain(T(0, 0, bz), S(1.4 * belly, 2.3, 1.25 * belly)),
            mat(body_col)),
           (lib.mesh('ww_body', lambda: geo.ellipsoid(1.0, 1.0, 1.0, 36, 24)),
            M @ chain(T(0, -0.35, bz - 0.3 * belly), S(1.25 * belly, 1.9, 1.08 * belly)),
            mat(belly_col) if not metal else mat(None))]
    if glow > 0 and not metal:
        out.append((lib.mesh('ww_body', lambda: geo.ellipsoid(1.0, 1.0, 1.0, 36, 24)),
                    M @ chain(T(0, -0.4, bz - 0.32 * belly), S(1.26 * belly, 1.88, 1.06 * belly)),
                    dict(tint=(1.0, 0.45, 0.15), unlit=True, emit=(1.2 * glow, 0.4 * glow, 0.1 * glow), edges=0.0,
                         mode='add', a=0.5 * glow)))
    leg = lib.mesh('ww_leg', lambda: geo.cylinder(0.32, 1.3, 16, r2=0.28))
    foot = lib.mesh('ww_foot', lambda: geo.ellipsoid(0.38, 0.5, 0.2, 16, 10))
    for k, (sx, sy) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
        ph = 0.0 if walk is None else 0.45 * math.sin(walk + (k in (0, 3)) * math.pi)
        x0, y0 = sx * 1.0 * max(1.0, belly * 0.9), sy * 1.25
        L = M @ chain(T(x0, y0, 1.3), Rx(ph), T(0, 0, -1.3))
        out.append((leg, L, mat(GREEN)))
        out.append((foot, L @ T(0, -0.15, 0.1), mat(GREEN)))
    # tail
    out.append((lib.mesh('ww_tail1', lambda: geo.tube([(0, 2.0, 1.7), (0, 3.4, 1.1), (0.4, 4.6, 0.6)], 0.42, n=14)), M,
                mat(GREEN)))
    out.append((lib.mesh('ww_tail2', lambda: geo.tube([(0.4, 4.5, 0.62), (1.3, 5.4, 0.55), (2.1, 5.5, 0.6)], 0.22,
                                                      n=10)), M, mat(GREEN)))
    out.append((lib.mesh('ww_spade', lambda: geo.xform(geo.extrude([(0, -0.4), (0.55, 0.0), (0, 0.45), (-0.2, 0.0)],
                                                                   0.08, center=(0, -0.04, 0)), Rx(math.pi / 2))),
                M @ chain(T(2.2, 5.5, 0.6), Rz(-1.2)), mat(SPIKE)))
    # wings
    a = 0.25 + flap * 0.7 * (0.5 + 0.5 * math.sin(t * 7.0))
    wpoly = [(0, 0), (1.6, 1.9), (3.0, 1.4), (2.6, 0.5), (2.9, -0.2), (1.8, -0.1), (1.0, -0.5)]
    wing = lib.mesh('ww_wing', lambda: geo.extrude(wpoly, 0.06, center=(0, -0.03, 0)))
    for sx in (-1, 1):
        W = M @ chain(T(sx * 0.9 * belly, 0.0, bz + 0.8), S(sx, 1, 1), Ry(-a), Rz(0.2))
        out.append((wing, W, mat(WING)))
    # spikes down the back
    sp = lib.mesh('ww_spike', lambda: geo.cylinder(0.2, 0.55, 12, r2=0.0))
    for k in range(6):
        y = -1.6 + k * 0.75
        z = bz + 1.25 * belly * math.sqrt(max(0.0, 1 - (y / 2.3) ** 2)) - 0.1
        out.append((sp, M @ T(0, y, z), mat(SPIKE)))
    # neck and head
    dip = head_dip
    nz = 3.6 - 2.6 * dip
    ny = -3.0 - 0.9 * dip
    neck = lib.mesh(f'ww_neck:{round(dip, 2)}', lambda: geo.tube([(0, -1.6, bz + 0.5), (0, -2.5, (bz + 0.5 + nz) / 2 + 0.3),
                                                                  (0, ny + 0.2, nz)], 0.5, n=14))
    out.append((neck, M, mat(GREEN)))
    H = M @ chain(T(0, ny, nz + 0.2), Rz(look), Rx(0.5 * dip))
    out += [(lib.mesh('ww_skull', lambda: geo.sphere(0.8, 28, 20)), H, mat(GREEN)),
            (lib.mesh('ww_snout', lambda: geo.ellipsoid(0.62, 0.75, 0.42, 24, 16)), H @ T(0, -0.75, -0.2), mat(GREEN))]
    J = H @ chain(T(0, -0.25, -0.45), Rx(mouth * 0.75))
    out.append((lib.mesh('ww_jaw', lambda: geo.ellipsoid(0.55, 0.75, 0.2, 24, 12)), J @ T(0, -0.55, 0), mat(BELLY)))
    if mouth > 0.05:
        out.append((lib.mesh('ww_mouth', lambda: geo.ellipsoid(0.45, 0.55, 0.3, 18, 12)), H @ T(0, -0.7, -0.45),
                    _m('#5A1418', edges=0.0)))
        tooth = lib.mesh('ww_tooth', lambda: geo.xform(geo.cylinder(0.07, 0.2, 8, r2=0.0), Rx(math.pi)))
        for k in range(4):
            out.append((tooth, H @ T(-0.33 + 0.22 * k, -1.2 + 0.08 * abs(k - 1.5), -0.48), _m('#F8F4EC')))
    for sx in (-1, 1):
        out.append((lib.mesh('ww_horn', lambda: geo.cylinder(0.14, 0.7, 12, r2=0.0)),
                    H @ chain(T(sx * 0.4, 0.2, 0.55), Rx(0.7), Ry(sx * 0.3)), mat('#F4E8C8')))
        out.append((lib.mesh('ww_nostril', lambda: geo.sphere(0.07, 10, 8)), H @ T(sx * 0.18, -1.48, -0.05),
                    _m('#1E140E', edges=0.0)))
        if metal:
            continue
        ey = H @ T(sx * 0.34, -0.55, 0.38)
        if eyes == 'shut':
            out.append((lib.mesh('ww_lid', lambda: geo.ellipsoid(0.26, 0.16, 0.06, 16, 8)), ey, _m('#2A4A22', edges=0.0)))
        else:
            big = 1.35 if eyes == 'wide' else 1.0
            out.append((lib.mesh('ww_eye', lambda: geo.sphere(0.25, 18, 12)), ey @ S(big), _m('#FFFFFF', edges=0.0)))
            out.append((lib.mesh('ww_pupil', lambda: geo.sphere(0.11, 12, 8)), ey @ T(0, -0.2 * big, 0.0) @ S(0.8 if
                                                                                                  eyes == 'wide' else 1),
                        _m('#141010', edges=0.0)))
            if eyes != 'wide':
                out.append((lib.mesh('ww_brow', lambda: geo.box(0.42, 0.1, 0.09)), ey @ chain(T(0, -0.1, 0.28),
                                                                                               Ry(sx * 0.35)),
                            _m('#1E3A16', edges=0.0)))
    return out


def head_pos(M, belly=1.0, head_dip=0.0):
    bz = 1.75 + 0.35 * (belly - 1)
    p = np.asarray(M) @ np.array([0, -3.0 - 0.9 * head_dip - 0.9, 3.6 - 2.6 * head_dip + 0.1, 1.0])
    return p[:3]


# ---------------------------------------------------------------- animals and props
def cow(lib, M, t=0.0, walk=None, col='#F4F0E6', spot='#3A2A20'):
    M = np.asarray(M)
    out = [(lib.mesh('ww_cow_body', lambda: geo.ellipsoid(0.42, 0.8, 0.42, 22, 14)), M @ T(0, 0, 0.95), _m(col)),
           (lib.mesh('ww_cow_spot', lambda: geo.ellipsoid(0.25, 0.3, 0.2, 14, 10)), M @ T(0.25, 0.15, 1.15), _m(spot)),
           (lib.mesh('ww_cow_head', lambda: geo.ellipsoid(0.24, 0.32, 0.24, 18, 12)), M @ T(0, -0.85, 1.25), _m(col)),
           (lib.mesh('ww_cow_nose', lambda: geo.ellipsoid(0.2, 0.12, 0.15, 14, 10)), M @ T(0, -1.12, 1.17),
            _m('#E8A0A8'))]
    for sx in (-1, 1):
        out.append((lib.mesh('ww_cow_horn', lambda: geo.cylinder(0.04, 0.2, 8, r2=0.0)),
                    M @ chain(T(sx * 0.17, -0.82, 1.45), Ry(sx * 0.7)), _m('#F4E8C8')))
        out.append((lib.mesh('ww_cow_eye', lambda: geo.sphere(0.05, 10, 8)), M @ T(sx * 0.13, -1.08, 1.33),
                    _m('#141010', edges=0.0)))
    leg = lib.mesh('ww_cow_leg', lambda: geo.cylinder(0.07, 0.65, 8))
    for k, (sx, sy) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
        ph = 0.0 if walk is None else 0.4 * math.sin(walk + (k in (0, 3)) * math.pi)
        out.append((leg, M @ chain(T(sx * 0.22, sy * 0.5, 0.65), Rx(ph), T(0, 0, -0.65)), _m('#3A2A20')))
    return out


def sheep(lib, M, t=0.0, walk=None, stuffed=False):
    M = np.asarray(M)
    wool = _m('#F4F2EC')
    out = []
    for k, (x, y, z, r) in enumerate(((0, 0, 0.65, 0.38), (0.2, -0.25, 0.7, 0.28), (-0.2, -0.2, 0.72, 0.28),
                                      (0.18, 0.25, 0.68, 0.28), (-0.18, 0.28, 0.68, 0.28), (0, 0.05, 0.9, 0.3))):
        out.append((lib.mesh('ww_wool', lambda: geo.sphere(1.0, 16, 12)), M @ chain(T(x, y, z), S(r)), wool))
    out.append((lib.mesh('ww_sh_head', lambda: geo.ellipsoid(0.16, 0.22, 0.16, 14, 10)), M @ T(0, -0.52, 0.82),
                _m('#2A2420')))
    for sx in (-1, 1):
        out.append((lib.mesh('ww_sh_eye', lambda: geo.sphere(0.045, 10, 8)), M @ T(sx * 0.09, -0.66, 0.88),
                    _m('#FFFFFF', edges=0.0)))
        out.append((lib.mesh('ww_sh_ear', lambda: geo.ellipsoid(0.1, 0.04, 0.05, 8, 6)), M @ T(sx * 0.18, -0.48, 0.86),
                    _m('#2A2420')))
    if stuffed:     # stitches down its back and yellow sulfur poking out
        for k in range(5):
            out.append((lib.mesh('ww_stitch', lambda: geo.box(0.14, 0.025, 0.025)), M @ T(0, -0.2 + 0.1 * k, 1.21),
                        _m('#3A2A20', edges=0.0)))
        out.append((lib.mesh('ww_sulf', lambda: geo.sphere(0.07, 10, 8)), M @ T(0.05, 0.25, 1.17), _m('#F2D82A')))
    leg = lib.mesh('ww_sh_leg', lambda: geo.cylinder(0.04, 0.4, 8))
    for k, (sx, sy) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
        ph = 0.0 if walk is None else 0.5 * math.sin(walk + (k in (0, 3)) * math.pi)
        out.append((leg, M @ chain(T(sx * 0.15, sy * 0.25, 0.42), Rx(ph), T(0, 0, -0.42)), _m('#2A2420')))
    return out


def horse(lib, M, walk=None, col='#8A5A34'):
    M = np.asarray(M)
    out = [(lib.mesh('ww_h_body', lambda: geo.ellipsoid(0.36, 0.85, 0.4, 22, 14)), M @ T(0, 0, 1.15), _m(col)),
           (lib.mesh('ww_h_neck', lambda: geo.tube([(0, -0.6, 1.3), (0, -0.85, 1.7), (0, -0.95, 1.9)], 0.17, n=10)),
            M, _m(col)),
           (lib.mesh('ww_h_head', lambda: geo.ellipsoid(0.16, 0.36, 0.17, 14, 10)), M @ chain(T(0, -1.12, 1.88),
                                                                                              Rx(-0.5)), _m(col)),
           (lib.mesh('ww_h_mane', lambda: geo.tube([(0, -0.55, 1.5), (0, -0.82, 1.9), (0, -0.95, 2.08)], 0.07, n=8)),
            M, _m('#2A1A14')),
           (lib.mesh('ww_h_tail', lambda: geo.tube([(0, 0.82, 1.25), (0, 1.0, 1.0), (0, 1.05, 0.7)], 0.08, n=8)), M,
            _m('#2A1A14')),
           (lib.mesh('ww_h_cloth', lambda: geo.box(0.8, 0.9, 0.05)), M @ T(0, 0, 1.52), _m('#C8342A', edges=0.0))]
    leg = lib.mesh('ww_h_leg', lambda: geo.cylinder(0.06, 0.95, 8))
    for k, (sx, sy) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
        ph = 0.0 if walk is None else 0.55 * math.sin(walk + (k in (0, 3)) * math.pi)
        out.append((leg, M @ chain(T(sx * 0.2, sy * 0.55, 0.95), Rx(ph), T(0, 0, -0.95)), _m(col)))
    return out


def rider(lib, who, at, yaw, t, expr='determined', walk=None, arms=('hold', 'point_up')):
    """A knight or prince on horseback at (x, y), facing yaw."""
    out = horse(lib, chain(T(at[0], at[1], 0.0), Rz(yaw)), walk=walk)
    it, an = pose(lib, who, at, yaw=yaw, t=t, z=0.9, sit=0.62, expr=expr, arms=arms)
    return out + it + sword(lib, an), an


def sword(lib, an, side='hand_r'):
    h = np.array(an[side])
    return [(lib.mesh('ww_blade', lambda: geo.box(0.05, 0.015, 0.8, center=(0, 0, 0.45))), T(*h), _m('#D8DCE4', spec=1.0,
                                                                                                    shin=80)),
            (lib.mesh('ww_guard', lambda: geo.box(0.22, 0.04, 0.04)), T(*h), _m('#E8B83A'))]


def sulfur_sack(lib, M, open_=True):
    M = np.asarray(M)
    out = [(lib.mesh('ww_sack', lambda: geo.lathe([(0, 0), (0.25, 0.02), (0.3, 0.25), (0.22, 0.5), (0.16, 0.55),
                                                   (0, 0.55)], n=24)), M, _m('#C8A878'))]
    if open_:
        out.append((lib.mesh('ww_sulfur', lambda: geo.sphere(1.0, 16, 10)), M @ chain(T(0, 0, 0.52), S(0.17, 0.17, 0.08)),
                    _m('#F2D82A', edges=0.0)))
    return out


def needle(lib, M):
    return [(lib.mesh('ww_needle', lambda: geo.cylinder(0.012, 0.35, 6, r2=0.003)), np.asarray(M) @ Ry(math.pi / 2),
             _m('#D8DCE4', spec=1.0, shin=80))]


def sheepskin(lib, M):
    return [(lib.mesh('ww_skin', lambda: geo.ellipsoid(0.5, 0.35, 0.06, 18, 10)), np.asarray(M) @ T(0, 0, 0.05),
             _m('#F4F2EC'))]


# ---------------------------------------------------------------- the world
def _plane(lib, key, w, d, center, **mat):
    return (lib.mesh(key, lambda: geo.plane(w, d, 1, 1, center=center)), np.eye(4), mat)


def _cave_mouth():
    poly = [(-2.6, 0.0), (2.6, 0.0)] + [(2.6 * math.cos(a), 3.6 * math.sin(a)) for a in np.linspace(0.0, math.pi, 20)][1:-1]
    poly = [(-2.6, 0.0), (2.6, 0.0)] + [(2.6 * math.cos(a), 3.4 * math.sin(a)) for a in np.linspace(0.05, math.pi - 0.05, 18)]
    return geo.extrude(poly, 0.1)


def world(lib, river=1.0, modern=False):
    grass = dict(tex=lib.tex('grass', base='#5A8040', light='#78985A', dark='#3E6030', seed=4), wsc=0.2,
                 tint=(1, 1, 1), edges=0.0)
    ry0, ry1 = RIVER_Y
    items = [_plane(lib, 'ww_g_n', 400, 200, (0, ry1 + 100, 0), **grass),
             _plane(lib, 'ww_g_s', 400, 200, (0, ry0 - 100, 0), **grass),
             _plane(lib, 'ww_bed', 400, ry1 - ry0 + 2, (0, (ry0 + ry1) / 2, -2.2), tex=lib.tex('dirt', base='#8A6A4A'),
                    wsc=0.3, tint=(1, 1, 1), edges=0.0)]
    for sy, y in ((1, ry1), (-1, ry0)):     # the banks
        items.append((lib.mesh(f'ww_bankb{sy}', lambda y=y, sy=sy: geo.box(400, 1.6, 2.3, center=(0, y - sy * 0.8, -1.15))),
                      np.eye(4), _m('#8A7050', edges=0.0)))
    if river > 0:
        wz = -2.15 + 1.95 * river
        items.append((lib.mesh('ww_water', lambda: geo.plane(400, ry1 - ry0, 1, 1, center=(0, (ry0 + ry1) / 2, 0))),
                      T(0, 0, wz), _m('#3E86C8', spec=0.9, shin=60, edges=0.0)))
    hill = lib.mesh('ww_hill', lambda: geo.sphere(1.0, 56, 32))
    items.append((hill, chain(T(*HILL), S(*HILL_R)), dict(tex=lib.tex('grass', base='#587A3C', light='#728E52',
                                                                      dark='#3A5A2C', seed=6), wsc=0.15,
                                                          tint=(1, 1, 1), edges=0.0)))
    top = HILL[2] + HILL_R[2]
    cast, _ = C.castle(lib, field=False)
    Mc = chain(T(HILL[0], HILL[1] - 6.0, top - 1.6), S(CS))
    items += [(m, Mc @ np.asarray(M_), mat) for (m, M_, mat) in cast]
    # the cave: a black tunnel into the hill, framed by rocks
    items.append((lib.mesh('ww_cave', lambda: geo.ellipsoid(2.6, 0.25, 3.4, 36, 18)), chain(T(CAVE[0], CAVE[1] - 0.35, 0.0), Rx(-0.42)),
                  _m('#0E0A0A', edges=0.0, recv=False, cast=False)))
    for k, (dx, dz, s) in enumerate(((-2.9, 0.4, 1.0), (-2.7, 2.2, 0.9), (-1.6, 3.6, 0.9), (0.0, 4.0, 1.0),
                                     (1.7, 3.6, 0.9), (2.8, 2.1, 0.9), (3.0, 0.4, 1.0))):
        items += P3.rock(lib, T(CAVE[0] + dx, CAVE[1] - 0.5, dz), s=s, col='#8A8276', seed=k)
    # the town square and its stage
    for k, (dx, dy, rz, wall, roof) in enumerate(((-9, 6, 0.0, '#F0E2C4', '#B8603A'), (-1, 9, 0.1, '#E8D6B0', '#A8502E'),
                                                  (7, 8, -0.1, '#F2E8D0', '#B8603A'), (-12, -4, 0.3, '#E8D6B0', '#9A4A2A'),
                                                  (-16, 10, 0.2, '#F2E8D0', '#A8502E'))):
        items += P3.house(lib, chain(T(TOWN[0] + dx, TOWN[1] + dy, 0), Rz(rz)), w=5.0, d=4.0, h=3.2, wall=wall,
                          roof=roof, door='#6A4428', trim='#F4F0E6', seed=k)
    items.append((lib.mesh('ww_stage', lambda: geo.box(6.0, 3.0, 1.0, center=(0, 0, 0.5))), T(TOWN[0], TOWN[1] + 3.0, 0),
                  dict(tex=lib.tex('planks', base='#9A6A3E', boards=6), wsc=0.6, tint=(1, 1, 1), edges=1.0)))
    items += P3.flag(lib, T(TOWN[0] - 2.6, TOWN[1] + 4.2, 1.0), col='#C8342A')
    items += P3.flag(lib, T(TOWN[0] + 2.6, TOWN[1] + 4.2, 1.0), col='#F4F0E6')
    rng = np.random.default_rng(3)
    for k in range(40):
        x = rng.uniform(-80, 80)
        y = rng.uniform(-80, -40) if k % 2 else rng.uniform(45, 90)
        items += P3.tree(lib, T(x, y, 0), s=rng.uniform(2.4, 3.4), leaf=['#3E7A3A', '#4E8A3E', '#5A8E3A'][k % 3],
                         trunk='#5A3A24', seed=k)
    for k in range(10):
        items += P3.tree(lib, T(rng.uniform(14, 40), rng.uniform(0, 10), 0), s=rng.uniform(2.2, 3.0),
                         leaf='#4E8A3E', trunk='#5A3A24', seed=k + 50)
    items += P3.fence(lib, T(FIELD[0] - 6, FIELD[1] + 4.0, 0), n=30, h=0.8, col='#B8946A')
    hill2 = lib.mesh('ww_far', lambda: geo.sphere(1.0, 40, 20))
    for x, y, sx, sz, col in ((-160, 240, 160, 60, '#7A9A6A'), (170, 260, 170, 70, '#8AA0B8'),
                              (0, -260, 220, 70, '#8AA0B8')):
        items.append((hill2, chain(T(x, y, -sz * 0.35), S(sx, sx * 0.6, sz)), _m(col, edges=0.0, recv=False,
                                                                                  cast=False)))
    if modern:
        items += statue_base(lib)
    return items


def statue_base(lib):
    return [(lib.mesh('ww_plinth', lambda: geo.cylinder(1.6, 1.4, 10, r2=1.3)), T(*STATUE), _m('#7A7468'))] + \
        P3.sign(lib, chain(T(CAVE[0] + 3.6, CAVE[1] - 2.0, 0), Rz(-0.3)), 'SMOCZA JAMA', w=1.6, h=0.5)


def _day(lib):
    return world(lib), dict(light='ww_day')


def _night(lib):
    return world(lib), dict(light='ww_night')


def _dawn(lib):
    return world(lib), dict(light='ww_dawn')


def _low(lib):
    return world(lib, river=0.45), dict(light='ww_day')


def _gone(lib):
    return world(lib, river=0.45), dict(light='ww_day')


def _modern(lib):
    return world(lib, modern=True), dict(light='ww_day')


# ---------------------------------------------------------------- helpers
DRAGON_HOME = CAVE + np.array([0.0, 1.0, 0.0])


def dragon_at(lib, t, p, yaw=0.0, s=0.75, **kw):
    M = chain(T(*p), Rz(yaw), S(s))
    return dragon(lib, M, t, **kw), M


def townsfolk(lib, t, center, n=8, face=None, expr='happy', arms=None, rows=2):
    items = []
    for k in range(n):
        p = (center[0] - 3.0 + 6.0 * (k % (n // rows)) / max(1, n // rows - 1) + 0.4 * (k // (n // rows)),
             center[1] - 1.2 * (k // (n // rows)))
        yaw = 0.0 if face is None else face_to(p, face)
        a = arms or (('cheer', 'cheer') if k % 2 else ('wave', 'down'))
        it, _ = pose(lib, TOWNS[k % 8], p, yaw=yaw, t=t + k * 0.4, expr=expr, arms=a)
        items += it
    return items


# ---------------------------------------------------------------- scenes
def s_cave(lib, t, x, st):
    k, since, d = which(x, t, 6)
    if k == 0:
        c_ = drift(since, d, (2.0, 4.0, 6.0), 70.0, 62.0, 0.12, 0.05, 0.12, 0.1, 44)
        return shot(lib, t, since, c_, [], dof=0.0)
    blink = 0.15 if (since % 1.6) < 0.12 else 1.0
    eye = lib.mesh('ww_glow_eye', lambda: geo.sphere(0.2, 14, 10))
    items = [(eye, chain(T(CAVE[0] + sx * 0.55, CAVE[1] - 0.25, 1.7), S(1.3, 1, blink)),
              dict(tint=(1.0, 0.85, 0.2), unlit=True, emit=(1.6, 1.2, 0.2), edges=0.0)) for sx in (-1, 1)]
    c_ = drift(since, d, tuple(CAVE + np.array([0, 0, 2.2])), 11.0, 9.0, 0.1, 0.05, 0.05, 0.03, 40)
    return shot(lib, t, since, c_, items, dof=0.3)


def s_cattle(lib, t, x, st):
    k, since, d = which(x, t, 5)
    p = CAVE + np.array([3.0 + 2.2 * t, -3.0 - 0.8 * t, 0.0])
    items, M = dragon_at(lib, t, p, yaw=1.2, walk=t * 4, mouth=0.4 + 0.3 * math.sin(t * 5))
    cows = []
    for j in range(5):
        q = FIELD + np.array([-4.0 + 2.0 * j + 1.0 * t, -1.0 + 0.8 * (j % 2), 0])
        cows += cow(lib, chain(T(*q), Rz(math.pi / 2)), t, walk=t * 9 + j, col=['#F4F0E6', '#8A5A34'][j % 2])
    if k == 0:
        c_ = drift(since, d, tuple(p + np.array([0, 0, 2.0])), 16.0, 14.0, -0.5, -0.4, 0.12, 0.1, 42)
        return shot(lib, t, since, c_, items + cows, dof=0.1)
    c_ = drift(since, d, tuple(FIELD + np.array([0.5 + since, -0.5, 1.0])), 13.0, 11.0, -0.3, -0.2, 0.15, 0.12, 42)
    return shot(lib, t, since, c_, items + cows, dof=0.1)


def s_sheep(lib, t, x, st):
    k, since, d = which(x, t, 5)
    if k == 0:
        c_ = drift(since, d, tuple(FIELD + np.array([0, 0, 0.8])), 12.0, 11.0, 0.2, 0.1, 0.15, 0.12, 42)
        return shot(lib, t, since, c_, [], dof=0.1)
    p = FIELD + np.array([-6.0, 3.0, 0.0])
    m = 0.5 + 0.5 * math.sin(since * 6)
    items, M = dragon_at(lib, t, p, yaw=0.9, mouth=m)
    sh = []
    for j in range(6):
        q = FIELD + np.array([-3.0 + 1.3 * j + 1.5 * since, -1.5 + 0.9 * (j % 3), 0])
        sh += sheep(lib, chain(T(*q), Rz(math.pi / 2)), t, walk=t * 10 + j)
    c_ = drift(since, d, tuple(FIELD + np.array([-3.5, 0.5, 1.5])), 13.0, 11.0, -0.2, -0.1, 0.12, 0.1, 42)
    return shot(lib, t, since, c_, items + sh, dof=0.1)


def s_knights(lib, t, x, st):
    k, since, d = which(x, t, 6)
    items = []
    for j, who in enumerate(('knight1', 'knight2', 'knight3')):
        y = CAVE[1] - 10.0 - 3.5 * j + 3.0 * t
        if y > CAVE[1] + 1.0:
            continue
        it, _ = rider(lib, who, (CAVE[0], y), math.pi, t + j, walk=t * 8 + j)
        items += it
    c_ = drift(since, d, tuple(CAVE + np.array([0.0, -6.0, 1.6])), 13.0 - 3 * k, 11.0 - 3 * k, -0.6 + 0.9 * k,
               -0.5 + 0.9 * k, 0.12, 0.1, 42)
    return shot(lib, t, since, c_, items, dof=0.1)


def s_noneback(lib, t, x, st):
    items = []
    if t > 0.6:
        u = t - 0.6
        hp = CAVE + np.array([0.6 * u, -1.0 - 2.5 * u, 0.2 + abs(math.sin(u * 7)) * 0.5 * math.exp(-u)])
        items.append((lib.mesh('ww_helm', lambda: geo.sphere(0.25, 16, 10)), chain(T(*hp), Rx(u * 6), S(1, 1, 0.8)),
                      _m('#B8BEC8', spec=0.9, shin=60)))
    items += F.puffs(lib, CAVE + np.array([0, -0.6, 1.5]), t - 0.4, n=6, size=0.35, col='#9A9A9A', life=1.2, rise=0.8)
    c_ = drift(t, x.dur, tuple(CAVE + np.array([0, -1.0, 1.2])), 7.0, 6.0, 0.25, 0.15, 0.08, 0.06, 40)
    return shot(lib, t, t, c_, items, dof=0.3)


def king_on_stage(lib, t, expr='talk', arms=('point_up', 'hip'), talk=True):
    return pose(lib, 'king', (TOWN[0] - 0.6, TOWN[1] + 3.0), yaw=0.0, t=t, z=1.0, expr=expr, arms=arms, talk=talk)


def princess_on_stage(lib, t, expr='happy', arms=('hold', 'hold')):
    return pose(lib, 'princess', (TOWN[0] + 0.9, TOWN[1] + 3.2), yaw=-0.3, t=t, z=1.0, expr=expr, arms=arms)


def crowd(lib, t, expr='worried', arms=(('down', 'down'),)):
    return townsfolk(lib, t, TOWN + np.array([0.0, -0.8, 0.0]), n=8, face=tuple(TOWN[:2] + np.array([0, 3.0])),
                     expr=expr, arms=arms[0] if len(arms) == 1 else None)


def s_promise(lib, t, x, st):
    it, an = king_on_stage(lib, t)
    c_ = drift(t, x.dur, tuple(TOWN + np.array([0.0, 2.0, 1.6])), 10.0, 8.5, 0.15, 0.05, 0.08, 0.06, 42)
    return shot(lib, t, t, c_, it + crowd(lib, t), dof=0.2)


def s_daughter(lib, t, x, st):
    k, since, d = which(x, t, 5)
    it, an = king_on_stage(lib, t, arms=('point', 'hip'))
    pr, pan = princess_on_stage(lib, t, 'happy' if k == 0 else 'shock')
    if k == 0:
        c_ = drift(since, d, tuple(np.array(an['head']) + np.array([0.6, 0, -0.4])), 3.6, 3.0, 0.2, 0.1, 0.0, 0.0, 38)
        return shot(lib, t, since, c_, it + pr, dof=0.7)
    c_ = drift(since, d, tuple(np.array(pan['head']) - np.array([0, 0, 0.1])), 2.2, 1.9, -0.2, -0.1, 0.0, 0.0, 34)
    return shot(lib, t, since, c_, it + pr, dof=0.9)


def s_princes(lib, t, x, st):
    k, since, d = which(x, t, 5)
    items = []
    if k == 0:
        for j, who in enumerate(('prince1', 'prince2', 'prince3')):
            it, _ = rider(lib, who, (CAVE[0] - 3.0 + 3.0 * j, CAVE[1] - 12.0 + 1.6 * since), math.pi, t + j,
                          'determined', walk=since * 8 + j)
            items += it
        c_ = drift(since, d, tuple(CAVE + np.array([0, -10.0, 1.6])), 12.0, 10.0, -0.25, -0.15, 0.1, 0.08, 42)
        return shot(lib, t, since, c_, items, dof=0.1)
    for j, who in enumerate(('prince1', 'prince2', 'prince3')):
        y = CAVE[1] - 1.0 - 4.5 * since - 1.2 * j
        it, _ = pose(lib, who, (CAVE[0] - 1.5 + 1.5 * j, y), yaw=0.0, t=t + j, expr='scared', arms=('up', 'up'),
                     legs='run', fx=('steam',))
        items += it
    items += F.puffs(lib, CAVE + np.array([0, -0.6, 1.5]), since, n=8, size=0.7, col='#7A7A7A', life=1.4, rise=0.8)
    c_ = drift(since, d, tuple(CAVE + np.array([0, -4.0, 1.2])), 11.0, 10.0, 0.25, 0.15, 0.06, 0.04, 42)
    return shot(lib, t, since, c_, items, dof=0.1)


def s_apprentice(lib, t, x, st):
    y = CAVE[1] - 22.0 + 1.0 * t
    it, an = pose(lib, 'skuba', (CAVE[0] - 8.0, y), yaw=math.pi, t=t, expr='determined', arms=('swing', 'swing'),
                  legs='walk', walk=t * 5.5)
    k, since, d = which(x, t, 5)
    if k == 0:
        c_ = drift(since, d, (CAVE[0] - 8.0, y, 1.0), 5.0, 4.4, math.pi + 0.4, math.pi + 0.3, 0.06, 0.04, 40)
    else:
        c_ = drift(since, d, (CAVE[0] - 8.0, y + 10.0, 4.0), 24.0, 22.0, -0.1, -0.05, 0.08, 0.06, 44)
    return shot(lib, t, since, c_, it, dof=0.2)


BENCH = TOWN + np.array([8.0, -3.0, 0.0])


def s_nosword(lib, t, x, st):
    k, since, d = which(x, t, 5)
    it, an = pose(lib, 'skuba', (BENCH[0] - 0.9, BENCH[1] + 0.4), yaw=0.3, t=t, expr='smug' if k else 'neutral',
                  arms=('shrug', 'shrug') if k == 0 else ('point', 'hip'))
    props = sheepskin(lib, T(BENCH[0] + 0.4, BENCH[1], 0.0)) + needle(lib, T(BENCH[0] + 0.3, BENCH[1] - 0.55, 0.05)) + \
        sulfur_sack(lib, T(BENCH[0] + 1.3, BENCH[1] + 0.1, 0.0))
    if k == 0:
        c_ = drift(since, d, tuple(np.array(an['head']) - np.array([0, 0, 0.3])), 3.0, 2.6, 0.3, 0.2, 0.0, 0.0, 38)
        return shot(lib, t, since, c_, it + props, dof=0.8)
    c_ = drift(since, d, (BENCH[0] + 0.5, BENCH[1], 0.4), 3.2, 2.7, -0.2, -0.1, 0.35, 0.3, 38)
    return shot(lib, t, since, c_, it + props, dof=0.5)


def s_stuffed(lib, t, x, st):
    it, an = pose(lib, 'skuba', (BENCH[0] - 0.6, BENCH[1] + 0.4), yaw=0.2, t=t, expr='smug_grin',
                  arms=('reach', 'front'), legs='kneel')
    props = sheep(lib, chain(T(BENCH[0] + 0.5, BENCH[1], 0.0), Rz(math.pi / 2)), stuffed=True) + \
        sulfur_sack(lib, T(BENCH[0] + 1.4, BENCH[1] + 0.3, 0.0))
    lant = C.lantern(lib, T(BENCH[0] + 0.2, BENCH[1] + 0.9, 0.0), on=1.0)
    c_ = drift(t, x.dur, (BENCH[0] + 0.1, BENCH[1] + 0.2, 0.7), 5.2, 4.4, 0.3, 0.2, 0.15, 0.12, 40)
    lamp = dict(pos=tuple(BENCH + np.array([0.2, 0.9, 0.6])), col=(1.3, 0.75, 0.3), range=5.0)
    return shot(lib, t, t, c_, it + props + lant, lamps=[lamp], dof=0.5, light='ww_night',
                sprites=[moon_for(lib, c_, 0.25, 0.6, 10.0)])


def s_dawn(lib, t, x, st):
    sp = CAVE + np.array([0.0, -2.2, 0.0])
    sh = sheep(lib, chain(T(*sp), Rz(0.3)), stuffed=True)
    it, an = pose(lib, 'skuba', (sp[0] - 1.6 - 0.8 * t, sp[1] - 1.2 - 0.6 * t), yaw=-0.93, t=t, expr='nervous',
                  arms=('front', 'down'), legs='walk', walk=t * 3, lean=0.2)
    c_ = drift(t, x.dur, tuple(sp + np.array([-1.0, -0.5, 1.0])), 9.0, 8.0, -0.4, -0.3, 0.12, 0.1, 40)
    return shot(lib, t, t, c_, it + sh, dof=0.3)


def s_swallowed(lib, t, x, st):
    sp = CAVE + np.array([0.0, -2.2, 0.0])
    sniff = t < 1.6
    chomp = min(1.0, max(0.0, (t - 1.6) / 0.3))
    p = CAVE + np.array([0.0, 2.4 - 1.4 * min(1.0, t / 1.6), 0.0])
    m = 0.9 if 1.3 < t < 1.9 else (0.05 if t >= 1.9 else 0.0)
    items, M = dragon_at(lib, t, p, s=0.75, mouth=m, head_dip=0.55, eyes='open' if sniff else 'shut')
    if t < 1.75:
        items += sheep(lib, chain(T(*sp), Rz(0.3)), stuffed=True)
    c_ = drift(t, x.dur, tuple(sp + np.array([0.0, 0.5, 1.4])), 8.0, 7.0, -0.45, -0.35, 0.08, 0.06, 40)
    return shot(lib, t, t, c_, items, dof=0.3)


def s_burn(lib, t, x, st):
    g = min(1.0, t / 2.0)
    p = CAVE + np.array([0.0, -1.0, 0.0])
    items, M = dragon_at(lib, t, p, s=0.75, glow=g, eyes='wide', mouth=0.3 * g, flap=g)
    hp = head_pos(M)
    items += F.puffs(lib, hp + np.array([0, -0.3, 0.6]), (t % 0.9), n=5, size=0.3, col='#8A8A8A', life=0.9, rise=1.0)
    c_ = drift(t, x.dur, tuple(p + np.array([0, -1.0, 2.0])), 9.0, 7.5, -0.3, -0.2, 0.05, 0.03, 40)
    return shot(lib, t, t, c_, items, dof=0.3)


RIVER_SPOT = np.array([10.0, RIVER_Y[1] + 2.2, 0.0])


def drinking(lib, t, belly, river):
    items, M = dragon_at(lib, t, RIVER_SPOT, s=0.75, belly=belly, glow=0.5, head_dip=1.0, mouth=0.3,
                         eyes='shut', flap=0.2)
    return items


def s_river(lib, t, x, st):
    k, since, d = which(x, t, 4)
    if k == 0:
        p = CAVE + np.array([1.0 + 1.0 * since, -4.0 - 4.0 * since, 0.0])
        items, M = dragon_at(lib, t, p, yaw=-0.2, s=0.75, glow=0.8, eyes='wide', walk=t * 7, mouth=0.4, flap=1.0)
        c_ = drift(since, d, tuple(p + np.array([0, 0, 2.0])), 16.0, 15.0, 0.6, 0.5, 0.1, 0.08, 42)
        return shot(lib, t, since, c_, items, dof=0.1)
    c_ = drift(since, d, tuple(RIVER_SPOT + np.array([0, -3.0, 1.0])), 13.0, 11.0, -0.7, -0.6, 0.12, 0.1, 42)
    return shot(lib, t, since, c_, drinking(lib, t, 1.05, 1.0), dof=0.1)


def s_drank1(lib, t, x, st):
    c_ = drift(t, x.dur, tuple(RIVER_SPOT + np.array([0, 0.5, 1.8])), 10.0, 9.0, 0.7, 0.75, 0.1, 0.08, 40)
    return shot(lib, t, t, c_, drinking(lib, t, 1.15 + 0.1 * t, 0.9), dof=0.2)


def s_drank2(lib, t, x, st):
    c_ = drift(t, x.dur, tuple(RIVER_SPOT + np.array([0, -1.0, 1.5])), 10.0, 9.0, -0.9, -0.95, 0.1, 0.08, 40)
    return shot(lib, t, t, c_, drinking(lib, t, 1.35 + 0.1 * t, 0.75), dof=0.2)


def s_half(lib, t, x, st):
    c_ = drift(t, x.dur, tuple(RIVER_SPOT + np.array([0, -4.0, 1.0])), 30.0, 26.0, -0.4, -0.3, 0.32, 0.28, 44)
    return shot(lib, t, t, c_, drinking(lib, t, 1.6 + 0.05 * t, 0.45), dof=0.0)


def s_bang(lib, t, x, st):
    k, since, d = which(x, t, 5)
    tb = x.W[5] if len(x.W) > 5 else 1.5
    items = []
    if t < tb:
        b = 1.65 + 0.25 * (t / tb) ** 2 + 0.04 * math.sin(t * 40) * (t / tb)
        items, M = dragon_at(lib, t, RIVER_SPOT, s=0.75, belly=b, glow=1.0, eyes='wide', mouth=0.2)
    else:
        u = t - tb
        items += F.puffs(lib, RIVER_SPOT + np.array([0, 0, 1.8]), u, n=14, size=1.6, col='#E8E0D0', life=1.6,
                         rise=1.2, spread=2.4)
        items += F.puffs(lib, RIVER_SPOT + np.array([0, 0, 1.4]), u, n=10, size=1.1, col='#F2A03A', life=0.8,
                         rise=0.8, spread=2.0)
        items += townsfolk(lib, t, RIVER_SPOT + np.array([-10.0, 6.0, 0]), n=8, face=tuple(RIVER_SPOT[:2]),
                           expr='joy') if u > 1.2 else []
    c_ = drift(t, x.dur, tuple(RIVER_SPOT + np.array([-2.0, 0.0, 2.0])), 15.0, 13.0, -0.4, -0.35, 0.1, 0.08, 44)
    c_ = E.shake(c_, t, amp=0.15 if 0 < t - tb < 0.8 else 0.0)
    return shot(lib, t, t, c_, items, dof=0.1)


def s_married(lib, t, x, st):
    items = []
    for who, dx, arms in (('skuba', -0.5, ('hold', 'wave')), ('princess', 0.5, ('hold', 'cheer'))):
        it, _ = pose(lib, who, (TOWN[0] + dx, TOWN[1] + 3.0), yaw=0.0, t=t, z=1.0, expr='joy', arms=arms)
        items += it
    it, _ = pose(lib, 'king', (TOWN[0] + 2.0, TOWN[1] + 3.6), yaw=-0.4, t=t, z=1.0, expr='happy', arms=('cheer', 'hip'))
    items += it + crowd(lib, t, 'joy', arms=(('cheer', 'cheer'),))
    c_ = drift(t, x.dur, tuple(TOWN + np.array([0.0, 2.0, 1.6])), 9.0, 7.5, -0.15, -0.05, 0.08, 0.06, 42)
    return shot(lib, t, t, c_, items, dof=0.2)


def tourists(lib, t, phones=False):
    items = []
    for k, (who, dx, dy) in enumerate((('tour1', -3.0, -6.0), ('tour2', -1.5, -6.6), ('tour3', 0.4, -6.2))):
        p = (STATUE[0] + dx + 2.0, STATUE[1] + dy)
        it, _ = pose(lib, who, p, yaw=face_to(p, STATUE[:2]), t=t + k, expr='starry' if phones else 'happy',
                     arms=('phone', 'phone') if phones else ('point', 'down'))
        items += it
    return items


def statue(lib, t, fire=0.0):
    M = chain(T(*(STATUE + np.array([0, 0, 1.4]))), Rz(-0.5), S(0.55))
    return dragon(lib, M, t, metal=True, mouth=0.6, belly=1.0), M


def s_still(lib, t, x, st):
    k, since, d = which(x, t, 5)
    items, M = statue(lib, t)
    if k == 0:
        c_ = drift(since, d, tuple(CAVE + np.array([0, -1.0, 1.8])), 12.0, 10.0, 0.2, 0.1, 0.08, 0.06, 42)
        return shot(lib, t, since, c_, items + tourists(lib, t), dof=0.1)
    c_ = drift(since, d, (2.0, 4.0, 8.0), 66.0, 58.0, -0.12, -0.05, 0.12, 0.1, 44)
    return shot(lib, t, since, c_, items + tourists(lib, t), dof=0.0)


def s_statue(lib, t, x, st):
    k, since, d = which(x, t, 6)
    items, M = statue(lib, t)
    hp = head_pos(M)
    fire = 1.0 if since > 0.4 and k == 1 else 0.0
    spr = []
    c_ = None
    if k == 0:
        c_ = drift(since, d, tuple(STATUE + np.array([0, 0, 2.6])), 8.0, 7.0, -0.6, -0.5, 0.05, 0.03, 40)
    else:
        c_ = drift(since, d, tuple(STATUE + np.array([-0.5, -1.0, 2.8])), 10.0, 9.0, -0.15, -0.05, 0.02, 0.0, 42)
    fwd = np.asarray(M)[:3, 1] * -1
    fwd = fwd / np.linalg.norm(fwd)
    if fire:
        for j in range(7):
            q = hp + fwd * (0.3 + 0.45 * j) + np.array([0, 0, -0.1 * j])
            spr += F.flame(lib, c_, tuple(q), t + j * 0.1, size=0.3 + 0.12 * j, seed=j, glow=j == 3)
    lamps = [dict(pos=tuple(hp + fwd * 1.5), col=(1.6, 0.9, 0.3), range=8.0)] if fire else []
    return shot(lib, t, since, c_, items + tourists(lib, t, phones=True), sprites=spr, lamps=lamps, dof=0.2)


SET_OF = dict(cave=_day, cattle=_day, sheep=_day, knights=_day, noneback=_day, promise=_day, daughter=_day,
              princes=_day, apprentice=_day, nosword=_day, stuffed=_night, dawn=_dawn, swallowed=_dawn, burn=_dawn,
              river=_day, drank1=_day, drank2=_day, half=_low, bang=_low, married=_day, still=_modern,
              statue=_modern)
SCENES = {k: dict(set=v, draw=globals()['s_' + k]) for k, v in SET_OF.items()}
