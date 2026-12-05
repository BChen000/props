"""The Giant King: one scene per narration line, cut like The Pearl Vase (a new set-up every 1-2 s on the caption
beats, slow push-ins and drifts) in its no-outline look.

Places (metres, Z up): the giants' hall at the origin (everything 2.6x: log walls, pillars, a long table, a fire pit
and the giant king's high seat; Thor comes in at -Y), the gate at GT (a stone wall and a giant gate on snowy ground in
the morning mist), the beach at BC (sand, the sea pulled far back, stranded boats) and the world at SP (the globe in
space with the serpent wrapped round it).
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
import episode3d as E  # noqa: E402
import fx3d as F  # noqa: E402
import geo  # noqa: E402
import mythcast as MC  # noqa: E402
import people  # noqa: E402
import props3d as P3  # noqa: E402
import shots as SH  # noqa: E402
import stage  # noqa: E402
from geo import T, S, Rx, Ry, Rz, chain  # noqa: E402
from shots import cam, move, drift, which, shot, pose, face_to  # noqa: E402

_m = MC._m
G = 2.6                                       # giants' scale

# ---------------------------------------------------------------- places
HALL_W, HALL_D, HALL_H = 34.0, 60.0, 20.0
SEAT = np.array([0.0, 22.0, 0.0])             # the giant king's high seat (he faces -Y)
SEAT_Z = 1.6
THOR_AT = np.array([0.0, 13.0, 0.0])          # where Thor stands for the contests (the king is at +Y)
TABLE_X = 7.5                                 # the long table runs along Y at this x
FIRE = np.array([-7.5, 10.0, 0.0])
GT = np.array([400.0, 0.0, 0.0])              # the gate
BC = np.array([800.0, 0.0, 0.0])              # the beach
SP = np.array([1200.0, 0.0, 30.0])            # the world in space
WORLD_R = 10.0
MEAD = '#C8862A'

MC.LOOKS['thor_red'] = dict(MC.LOOKS['thor'], skin='#F2907A', seed=72)

# ---------------------------------------------------------------- lights
stage.LIGHT['gh_hall'] = dict(sun_dir=(-0.5, -0.3, 0.8), sun_col=(1.1, 0.85, 0.62), amb_top=(0.5, 0.4, 0.36),
                              amb_bot=(0.3, 0.2, 0.15), sky=None, fog_col=(0.26, 0.17, 0.12), fog_d=0.012,
                              fog_start=16, fog_max=0.4, ramp=(-0.45, 0.85), rim=0.3, rim_col=(1.0, 0.75, 0.5),
                              shadow=dict(radius=16.0, soft=2.6), head_lit_mul=1.12, head_shade_mul=1.1)
stage.LIGHT['gt_mist'] = dict(sun_dir=(-0.4, -0.5, 0.75), sun_col=(1.6, 1.5, 1.4), amb_top=(0.5, 0.56, 0.7),
                              amb_bot=(0.4, 0.4, 0.44), sky='sky:overcast', fog_col=(0.82, 0.86, 0.92), fog_d=0.01,
                              fog_start=14, fog_max=0.55, ramp=(-0.45, 0.85), shadow=dict(radius=16.0, soft=3.0))
stage.LIGHT['bc_day'] = dict(sun_dir=(-0.35, 0.45, 0.82), sun_col=(1.85, 1.68, 1.4), amb_top=(0.38, 0.46, 0.66),
                             amb_bot=(0.34, 0.3, 0.24), sky='toon:day', fog_col=(0.66, 0.8, 0.96), fog_d=0.003,
                             fog_start=60, fog_max=0.45, ramp=(-0.45, 0.85), shadow=dict(radius=16.0, soft=2.2))
stage.LIGHT['bc_dusk'] = dict(sun_dir=(0.2, 0.9, 0.3), sun_col=(2.2, 1.35, 0.85), amb_top=(0.44, 0.36, 0.6),
                              amb_bot=(0.34, 0.24, 0.24), sky='toon:dawn', fog_col=(0.92, 0.66, 0.62), fog_d=0.003,
                              fog_start=60, fog_max=0.4, ramp=(-0.45, 0.85), shadow=dict(radius=16.0, soft=2.4))
stage.LIGHT['space'] = dict(sun_dir=(-0.6, -0.5, 0.6), sun_col=(2.2, 2.0, 1.8), amb_top=(0.16, 0.18, 0.3),
                            amb_bot=(0.1, 0.1, 0.16), sky='toon:night', fog_col=(0, 0, 0), fog_d=0.0, fog_start=500,
                            fog_max=0.0, ramp=(-0.45, 0.85), shadow=dict(radius=30.0, soft=2.0))


# ---------------------------------------------------------------- sets
def _plane(lib, key, w, d, center, **mat):
    return (lib.mesh(key, lambda: geo.plane(w, d, 1, 1, center=center)), np.eye(4), mat)


def _hall(lib):
    items = [_plane(lib, 'gk_floor', HALL_W, HALL_D, (0, HALL_D / 2 - 10, 0),
                    tex=lib.tex('planks', base='#7A5638', boards=10), wsc=0.18, tint=(1, 1, 1), edges=0.0)]
    logs = dict(tex=lib.tex('planks', base='#6A4A30', boards=8, vertical=False), wsc=0.15, tint=(1, 1, 1), edges=1.0)
    for sx in (-1, 1):
        items.append((lib.mesh(f'gk_wall{sx}', lambda sx=sx: geo.box(1.0, HALL_D, HALL_H, center=(
            sx * (HALL_W / 2 + 0.5), HALL_D / 2 - 10, HALL_H / 2))), np.eye(4), logs))
    items.append((lib.mesh('gk_back', lambda: geo.box(HALL_W + 2, 1.0, HALL_H, center=(0, HALL_D - 10 + 0.5,
                                                                                          HALL_H / 2))),
                  np.eye(4), logs))
    for sx in (-1, 1):       # the front wall either side of the great door
        items.append((lib.mesh(f'gk_front{sx}', lambda sx=sx: geo.box(HALL_W / 2 - 4.5, 1.0, HALL_H, center=(
            sx * (HALL_W / 4 + 2.25), -10.5, HALL_H / 2))), np.eye(4), logs))
    items.append((lib.mesh('gk_lintel', lambda: geo.box(9.0, 1.0, HALL_H - 12.0, center=(0, -10.5, 12.0 + (HALL_H - 12) / 2))),
                  np.eye(4), logs))
    beam = lib.mesh('gk_beam', lambda: geo.box(HALL_W + 1, 0.9, 0.9))
    pillar = lib.mesh('gk_pillar', lambda: geo.cylinder(0.95, HALL_H, 20))
    for k in range(5):
        y = -4.0 + k * 10.0
        items.append((beam, T(0, y, HALL_H - 2.0), _m('#4E3622')))
        for sx in (-1, 1):
            items.append((pillar, T(sx * 12.5, y, 0), _m('#5E4028')))
    for k in range(6):       # round painted shields on the side walls
        for sx in (-1, 1):
            y = -2.0 + k * 8.0
            items.append((lib.mesh('gk_shield', lambda: geo.xform(geo.cylinder(1.4, 0.25, 32), Ry(math.pi / 2))),
                          T(sx * (HALL_W / 2 - 0.15) - sx * 0.25, y, 9.0), _m(['#C8342A', '#2E5EA8', '#E8B83A'][k % 3])))
            items.append((lib.mesh('gk_boss', lambda: geo.sphere(0.35, 14, 10)), T(sx * (HALL_W / 2 - 0.55), y, 9.0),
                          _m('#B8BCC4', spec=0.9)))
    tab = lib.mesh('gk_table', lambda: geo.box(4.4, 26.0, 0.5, center=(0, 0, 2.6)))
    leg = lib.mesh('gk_tleg', lambda: geo.box(0.6, 0.6, 2.4, center=(0, 0, 1.2)))
    items.append((tab, T(TABLE_X, 12.0, 0), _m('#7A5232')))
    for dy in (-11, 0, 11):
        for dx in (-1.6, 1.6):
            items.append((leg, T(TABLE_X + dx, 12.0 + dy, 0), _m('#5A3A24')))
    mug = lib.mesh('gk_mug', lambda: geo.cylinder(0.55, 1.2, 20))
    for k, dy in enumerate((-9, -4, 2, 7, 10)):
        items.append((mug, T(TABLE_X - 0.8 + 1.4 * (k % 2), 12.0 + dy, 2.85), _m('#A8743E')))
        items.append((lib.mesh('gk_bowl', lambda: geo.lathe([(0, 0), (1.0, 0.1), (1.2, 0.6), (1.1, 0.6), (0, 0.15)],
                                                         n=24)), T(TABLE_X + 0.6 - 1.2 * (k % 2), 14.0 + dy, 2.85),
                      _m('#8A5A34')))
    for k in range(3):
        a = k * 2.1
        items.append((lib.mesh('gk_roast', lambda: geo.ellipsoid(1.1, 0.8, 0.6, 20, 12)),
                      T(TABLE_X + 0.4 * math.cos(a), 20.0 + 1.5 * k, 3.3), _m('#9A4A22', spec=0.3)))
    stone = lib.mesh('gk_stone', lambda: geo.sphere(0.45, 10, 8))
    for k in range(14):
        a = k / 14 * 2 * math.pi
        items.append((stone, chain(T(FIRE[0] + 2.2 * math.cos(a), FIRE[1] + 2.2 * math.sin(a), 0.2), S(1, 1, 0.7)),
                      _m('#7A7670')))
    items.append((lib.mesh('gk_coals', lambda: geo.disc(2.0, 24, 0.12)), T(*FIRE), _m('#FF7A2A', unlit=True, edges=0.0,
                                                                                        emit=(2.4, 1.0, 0.3))))
    sx_, sy_, _ = SEAT
    items.append((lib.mesh('gk_dais', lambda: geo.box(10.0, 7.0, SEAT_Z, center=(0, 0, SEAT_Z / 2))), T(sx_, sy_, 0),
                  dict(tex=lib.tex('stones', base='#8A8478', mortar='#5A544A'), wsc=0.4, tint=(1, 1, 1), edges=1.0)))
    items.append((lib.mesh('gk_seat', lambda: geo.rbox(3.6, 3.0, 1.4, 0.15, center=(0, 0, 0.7))),
                  T(sx_, sy_ + 0.2, SEAT_Z), _m('#5A3A24')))
    items.append((lib.mesh('gk_seatback', lambda: geo.rbox(3.6, 0.8, 7.5, 0.2, center=(0, 0, 3.75))),
                  T(sx_, sy_ + 1.6, SEAT_Z), _m('#5A3A24')))
    for sx in (-1, 1):
        items.append((lib.mesh('gk_antler', lambda: geo.tube([(0, 0, 0), (0.8, 0, 1.2), (1.8, 0, 1.6)], 0.16, n=8)),
                      chain(T(sx_ + sx * 1.4, sy_ + 1.6, SEAT_Z + 7.3), S(sx, 1, 1)), _m('#E8DCC0')))
    items.append((lib.mesh('gk_rug', lambda: geo.plane(6.0, 30.0, 1, 1, center=(0, 0, 0.01))), T(0, 6.0, 0),
                  dict(tex=lib.tex('carpet', base='#2E5EA8'), wsc=0.4, tint=(1, 1, 1), edges=0.0)))
    door = lib.mesh('gk_door', lambda: geo.box(4.4, 0.5, 12.0, center=(0, 0, 6.0)))
    for sx in (-1, 1):
        items.append((door, chain(T(sx * 4.5, -10.5, 0), Rz(sx * 1.2), T(-sx * 2.2, 0, 0)), _m('#4E3422')))
    return items, dict(light='gh_hall')


def hall_lights(lib, c_, t):
    spr = F.flame(lib, c_, tuple(FIRE + np.array([0, 0, 0.2])), t, size=2.6, seed=1)
    lamps = [dict(pos=tuple(FIRE + np.array([0, 0, 2.5])), col=(3.0, 1.5, 0.6), range=22.0)]
    for k, p in enumerate(((-15.5, 6.0, 7.0), (15.5, 6.0, 7.0), (-15.5, 26.0, 7.0), (15.5, 26.0, 7.0))):
        spr += F.flame(lib, c_, p, t, size=0.9, seed=k + 3)
        lamps.append(dict(pos=(p[0] * 0.92, p[1], p[2] + 0.6), col=(2.4, 1.3, 0.5), range=14.0))
    lamps.sort(key=lambda l: np.linalg.norm(np.subtract(l['pos'], c_['target'])))
    return spr, lamps[:4]


def _cone(r, h, seed=0):
    rng = np.random.default_rng(seed)
    prof = [(0.0, h)] + [(r * k / 8 * (1 + rng.uniform(-0.08, 0.08)), h * (1 - (k / 8) ** 1.2)) for k in range(1, 9)]
    return geo.lathe(prof + [(0.0, 0.0)], n=40)


def _gate(lib):
    gx, gy, _ = GT
    items = [_plane(lib, 'gk_snow', 300, 300, (gx, gy + 60, 0), **_m('#E8ECF2', edges=0.0, ramp=(-0.6, 0.8)))]
    wall = dict(tex=lib.tex('stones', base='#9A9AA2', mortar='#5E5E66', rows=6, cols=3), wsc=0.2, tint=(1, 1, 1),
                edges=1.0)
    for sx in (-1, 1):
        items.append((lib.mesh(f'gk_cwall{sx}', lambda sx=sx: geo.box(40.0, 4.0, 22.0, center=(sx * 26.0, 0, 11.0))),
                      T(gx, gy + 6.0, 0), wall))
    items.append((lib.mesh('gk_arch', lambda: geo.box(12.0, 4.0, 8.0, center=(0, 0, 18.0))), T(gx, gy + 6.0, 0), wall))
    for sx in (-1, 1):
        items.append((lib.mesh('gk_gatedoor', lambda: geo.box(5.8, 0.6, 14.0, center=(0, 0, 7.0))),
                      chain(T(gx + sx * 6.0, gy + 4.6, 0), Rz(-sx * 1.3), T(-sx * 2.9, 0, 0)), _m('#4E3422')))
    for k, (dx, dy, r, h) in enumerate(((-60, 120, 50, 70), (40, 150, 60, 90), (120, 110, 45, 60), (-130, 160, 55, 80))):
        items.append((lib.mesh(f'gk_mtn{k}', lambda r=r, h=h, k=k: _cone(r, h, k)), T(gx + dx, gy + dy, 0),
                      _m('#F2F4F8', edges=0.0, cast=False, recv=False)))
    rng = np.random.default_rng(3)
    for k in range(14):
        x, y = gx + rng.uniform(-30, 30), gy + rng.uniform(-40, -8)
        items += P3.rock(lib, T(x, y, 0.1), s=rng.uniform(2.0, 4.0), col='#8A8E96', seed=k)
    return items, dict(light='gt_mist')


def boat(lib, M, col='#8A5A34'):
    M = np.asarray(M)
    hull = lib.mesh('gk_hull', lambda: geo.xform(geo.ellipsoid(1.0, 2.8, 0.7, 28, 14), T(0, 0, 0.35)))
    return [(hull, M @ Ry(0.25), _m(col)),
            (lib.mesh('gk_mast', lambda: geo.cylinder(0.07, 3.2, 8)), M @ chain(Ry(0.25), T(0, 0.3, 0.6)), _m('#5A3A24'))]


def fish(lib, M, col='#9AB8D8'):
    M = np.asarray(M)
    return [(lib.mesh('gk_fish', lambda: geo.ellipsoid(0.22, 0.07, 0.1, 16, 10)), M, _m(col, spec=0.6)),
            (lib.mesh('gk_fishtail', lambda: geo.ellipsoid(0.09, 0.015, 0.08, 12, 8)), M @ T(-0.26, 0, 0), _m(col))]


def _beach(lib):
    bx, by, _ = BC
    items = [_plane(lib, 'gk_sand', 380, 400, (bx, by + 120, 0), tex=lib.tex('sand', base='#E2C08A'), wsc=0.2,
                    tint=(1, 1, 1), edges=0.0)]
    items.append(_plane(lib, 'gk_wetsand', 380, 160, (bx, by + 90, 0.01), tex=lib.tex('sand', base='#B89A70', seed=9),
                        wsc=0.2, tint=(1, 1, 1), edges=0.0))
    for k, (dx, dy, rz, col) in enumerate(((-6.0, 30.0, 0.4, '#8A5A34'), (9.0, 46.0, -0.8, '#A86A3A'),
                                           (-14.0, 62.0, 1.2, '#7A4A2E'))):
        items += boat(lib, chain(T(bx + dx, by + dy, 0), Rz(rz)), col)
    rng = np.random.default_rng(5)
    for k in range(10):
        items += P3.rock(lib, T(bx + rng.uniform(-30, 30), by + rng.uniform(15, 110), 0.1), s=rng.uniform(1.5, 4.0),
                         col='#7A7A80', seed=k + 20)
    for k in range(5):
        items += P3.house(lib, chain(T(bx - 16 + 8 * k, by - 18.0 - 3 * (k % 2), 0), Rz(math.pi)), w=5.0, d=4.0, h=3.0,
                          wall='#E8DCC8', roof='#5A6E8A', door='#8A5A34', seed=k)
    return items, dict(light='bc_day')


def _outside(lib):
    return _gate(lib)[0] + _beach(lib)[0], dict(light='gt_mist')


def sea(lib, edge_y, key='gk_sea'):
    """The sea from edge_y (its shore line) out to the horizon."""
    m = lib.mesh(key, lambda: geo.plane(380, 600, 1, 1, center=(0, 300, 0)))
    return [(m, T(BC[0], edge_y, 0.06), _m('#2E7AD0', spec=0.9, shin=60, edges=0.0)),
            (lib.mesh('gk_foam', lambda: geo.plane(600, 1.2, 1, 1, center=(0, 0.6, 0))), T(BC[0], edge_y, 0.07),
             _m('#F4F8FC', edges=0.0))]


def _space(lib):
    return [], dict(light='space')


def globe(lib, M):
    M = np.asarray(M)
    items = [(lib.mesh('gk_globe', lambda: geo.sphere(WORLD_R, 48, 32)), M, _m('#2E7AD0', spec=0.6, shin=40))]
    rng = np.random.default_rng(6)
    land = lib.mesh('gk_land', lambda: geo.sphere(1.0, 24, 16))
    for k in range(9):
        d = rng.normal(size=3)
        d /= np.linalg.norm(d)
        items.append((land, M @ chain(T(*(d * WORLD_R * 0.86)), geo.frame_to(d)[:4, :4] if False else np.eye(4),
                                      S(rng.uniform(3.0, 5.0), rng.uniform(3.0, 5.0), rng.uniform(2.0, 3.5))),
                      _m(['#5AA84A', '#7AB84A', '#C8B070'][k % 3])))
    return items


def serpent(lib, M, lift=0.0, phase=0.0):
    """The world serpent wrapped round the globe at the equator, tail in its mouth; lift raises one coil."""
    M = np.asarray(M)
    n = 90
    pts, rad = [], []
    for k in range(n):
        a = k / (n - 1) * 2 * math.pi * 0.96 + phase
        r = WORLD_R * 1.12
        z = 0.6 * math.sin(a * 3)
        bump = lift * 6.0 * math.exp(-((math.atan2(math.sin(a - 0.4), math.cos(a - 0.4))) / 0.35) ** 2)
        pts.append(((r + bump * 0.6) * math.cos(a), (r + bump * 0.6) * math.sin(a), z + bump))
        rad.append(0.9 * (0.4 + 0.6 * math.sin(math.pi * (k + 2) / (n + 2)) ** 0.4))
    body = lib.dynamic('gk_serpent', geo.tube(pts, np.array(rad), n=14, caps=True))
    items = [(body, M, _m('#3E9A5A', spec=0.4, shin=30))]
    hp = np.array(pts[-1])
    items.append((lib.mesh('gk_shead', lambda: geo.ellipsoid(1.4, 1.0, 0.9, 24, 16)), M @ T(*hp), _m('#3E9A5A')))
    for sx in (-1, 1):
        items.append((lib.mesh('gk_seye', lambda: geo.sphere(0.35, 14, 10)), M @ T(*(hp + np.array([0.6, sx * 0.55,
                                                                                               0.5]))),
                      _m('#F4F0D8')))
        items.append((lib.mesh('gk_spupil', lambda: geo.sphere(0.17, 12, 8)), M @ T(*(hp + np.array([0.85, sx * 0.62,
                                                                                                 0.55]))),
                      _m('#141414')))
    return items


# ---------------------------------------------------------------- people
def thor(lib, t, at=None, yaw=0.0, expr='determined', arms=('hip', 'hold'), hammer=True, red=False, **kw):
    at = tuple(THOR_AT[:2]) if at is None else at
    who = 'thor_red' if red else 'thor'
    it, an = pose(lib, who, at, yaw=yaw, t=t, expr=expr, arms=arms, **kw)
    if hammer:
        it += MC.hammer(lib, chain(T(*an['hand_r']), Ry(0.2)))
    return it, an


def king(lib, t, expr='smug_grin', arms=('hip', 'hip'), sit=True, at=None, z=None, yaw=0.0, **kw):
    at = (SEAT[0], SEAT[1] - 0.3) if at is None else at
    z = SEAT_Z if z is None else z
    if sit:
        return pose(lib, 'giant_king', at, yaw=yaw, t=t, z=z, expr=expr, arms=arms, sit=1.45, scale=G, **kw)
    return pose(lib, 'giant_king', at, yaw=yaw, t=t, z=z, expr=expr, arms=arms, scale=G, **kw)


GIANTS = [('giant1', (-8.0, 16.0)), ('giant2', (-4.8, 19.0)), ('giant3', (4.4, 18.6)), ('giant1', (-3.2, 7.4)),
          ('giant2', (-9.5, 12.0)), ('giant3', (3.6, 8.2))]


def giants(lib, t, expr='laugh', bob=0.0, face=None, n=6, arms=('hip', 'hip')):
    items = []
    tgt = tuple(THOR_AT[:2]) if face is None else face
    for k, (who, at) in enumerate(GIANTS[:n]):
        it, _ = pose(lib, who, at, yaw=face_to(at, tgt), t=t + k * 0.7, expr=expr, arms=arms, scale=G * 0.95,
                     lean=bob * 0.1 * math.sin(t * 9 + k * 1.3))
        items += it
    return items


def thor_horn(lib, t, tilt=0.0, red=False, expr='determined'):
    """Thor drinking from the long horn: its mouth at his face, the long horn reaching back along +Y and down."""
    it, an = thor(lib, t, yaw=0.0, expr=expr, arms=('hold_high', 'hold_high'), hammer=False, red=red, look=(0, 0.25))
    mouth = np.array(an['mouth'])
    M = chain(T(*(mouth + np.array([0, -0.12, 0.0]))), Rx(-(0.35 + tilt)), Rz(math.pi))
    it += MC.horn(lib, M @ S(2.4), length=1.0, fill=0.0)
    return it, an


# ---------------------------------------------------------------- 0-2: the hook
def s_hook(lib, t, x, st):
    k, since, d = which(x, t, 6)
    it, an = thor(lib, t, expr='angry', arms=('fist', 'down'), red=True)
    if k == 0:      # a little god among laughing giants
        c_ = drift(since, d, (THOR_AT[0], THOR_AT[1] + 3.0, 4.0), 22.0, 19.0, 0.35, 0.28, 0.2, 0.18, 46)
        spr, lamps = hall_lights(lib, c_, t)
        return shot(lib, t, since, c_, it + giants(lib, t, bob=1.0) + king(lib, t, expr='laugh')[0], sprites=spr,
                    lamps=lamps, dof=0.0)
    c_ = drift(since, d, tuple(an['head']), 1.6, 1.35, 0.2, 0.15, 0.0, 0.0, 38)
    spr, lamps = hall_lights(lib, c_, t)
    return shot(lib, t, since, c_, it, sprites=spr, lamps=lamps, dof=1.0)


def s_three(lib, t, x, st):
    k, since, d = which(x, t, 2, 4, 7)
    if k <= 1:      # the horn
        it = MC.horn(lib, TABLE_HORN @ S(2.4), fill=1.0)
        c_ = drift(since, d, (TABLE_X - 1.0, 8.6, 3.2), 3.6, 3.1, -0.4, -0.3, 0.25, 0.2, 40)
    elif k == 2:    # the cat
        it = MC.cat(lib, chain(T(2.0, 8.0, 0), Rz(0.6)), t=t, s=1.4)
        c_ = drift(since, d, (2.0, 8.0, 1.6), 5.0, 4.4, 0.6, 0.5, 0.06, 0.05, 40)
    else:           # the old lady
        it, an = pose(lib, 'nanny', (-1.0, 8.0), yaw=-0.3, t=t, expr='smile', arms=('hold', 'down'), scale=0.85)
        it += MC.cane(lib, T(*np.array(an['hand_l'])) @ T(0, 0, -0.85))
        c_ = drift(since, d, tuple(np.array(an['head']) + np.array([0, 0, -0.2])), 2.2, 1.9, -0.3, -0.25, 0.0, 0.0, 38)
    spr, lamps = hall_lights(lib, c_, t)
    return shot(lib, t, since, c_, it, sprites=spr, lamps=lamps, dof=0.8)


def s_thor(lib, t, x, st):
    k, since, d = which(x, t, 8)
    u = t / max(x.dur, 0.5)
    p = (0.0, -6.0 + 16.0 * u)
    it, an = thor(lib, t, at=p, yaw=math.pi, expr='determined', arms=('swing', 'hold'), legs='walk', walk=t * 7)
    if k == 0:      # in through the giant doors
        c_ = drift(since, d, (p[0], p[1] + 4.0, 3.0), 13.0, 11.5, 0.15, 0.1, 0.1, 0.08, 46)
        c_ = dict(c_, eye=tuple(np.array(c_['eye'])))
    else:
        it, an = thor(lib, t, at=p, yaw=0.15, expr='determined', arms=('swing', 'hold'), legs='walk', walk=t * 7)
        c_ = drift(since, d, tuple(np.array(an['head']) + np.array([0, 0, -0.3])), 2.6, 2.2, 0.35, 0.3, -0.2, -0.18, 40)
    spr, lamps = hall_lights(lib, c_, t)
    return shot(lib, t, since, c_, it + giants(lib, t, expr='smug', n=4), sprites=spr, lamps=lamps, dof=0.2)


# ---------------------------------------------------------------- 3-8: the horn
def s_tiny(lib, t, x, st):
    k, since, d = which(x, t, 3)
    kit, an = king(lib, t, expr='laugh', arms=('hip', 'point'), lean=-0.12 + 0.05 * math.sin(t * 10), talk=True)
    if k == 0:
        c_ = drift(since, d, tuple(np.array(an['head']) + np.array([0, 0, -0.5])), 6.5, 5.6, 0.1, 0.05, -0.12, -0.1, 40)
        spr, lamps = hall_lights(lib, c_, t)
        return shot(lib, t, since, c_, kit, sprites=spr, lamps=lamps, dof=0.6)
    c_ = drift(since, d, (0.0, 9.0, 5.0), 16.0, 14.5, -0.4, -0.35, 0.05, 0.05, 46)
    spr, lamps = hall_lights(lib, c_, t)
    return shot(lib, t, since, c_, giants(lib, t, bob=1.0, arms=('hip', 'point')), sprites=spr, lamps=lamps, dof=0.1)


def s_prove(lib, t, x, st):
    kit, an = king(lib, t, expr='smug', arms=('point', 'hip'), talk=True)
    it, a2 = thor(lib, t, yaw=math.pi, expr='determined')
    c_ = move(t, x.dur, cam((0.7, THOR_AT[1] - 2.2, 1.3), tuple(np.array(an['head']) + np.array([0, 0, -1.4])), 44),
              cam((0.6, THOR_AT[1] - 1.9, 1.3), tuple(np.array(an['head']) + np.array([0, 0, -1.4])), 42))
    spr, lamps = hall_lights(lib, c_, t)
    return shot(lib, t, t, c_, kit + it, sprites=spr, lamps=lamps, dof=0.2)


def s_horn(lib, t, x, st):
    u = E.ease(min(1.0, t / max(x.dur * 0.7, 0.4)))
    gp = (2.6, THOR_AT[1] + 2.2)
    git, ga = pose(lib, 'giant2', gp, yaw=face_to(gp, THOR_AT[:2]), t=t, expr='smug_grin', arms=('hold', 'hip'),
                   scale=G * 0.95, lean=-0.25)
    hand = np.array(ga['hand_l'])
    hp = hand + (np.array([THOR_AT[0], THOR_AT[1] - 0.2, 1.3]) - hand) * u
    horn_it = MC.horn(lib, chain(T(*hp), Rz(2.4), Rx(-0.3)) @ S(2.4), fill=1.0)
    it, an = thor(lib, t, yaw=0.4, expr='determined', arms=('hold', 'hip'), hammer=False)
    c_ = drift(t, x.dur, (1.2, THOR_AT[1] + 0.6, 2.4), 8.0, 7.0, 0.55, 0.45, 0.05, 0.04, 44)
    spr, lamps = hall_lights(lib, c_, t)
    return shot(lib, t, t, c_, git + horn_it + it, sprites=spr, lamps=lamps, dof=0.2)


def s_gulp(lib, t, x, st):
    kit, an = king(lib, t, expr='smug_grin', arms=('hold', 'hip'), talk=True)
    c_ = drift(t, x.dur, tuple(an['head']), 5.0, 4.4, -0.2, -0.15, -0.05, -0.04, 38)
    spr, lamps = hall_lights(lib, c_, t)
    return shot(lib, t, t, c_, kit, sprites=spr, lamps=lamps, dof=0.8)


def s_drank(lib, t, x, st):
    k, since, d = which(x, t, 4)
    it, an = thor_horn(lib, t, tilt=0.4 * min(1.0, t), red=t > 0.6, expr='determined')
    if k == 0:
        c_ = drift(since, d, (THOR_AT[0], THOR_AT[1] - 0.8, 1.7), 5.2, 4.6, 1.2, 1.1, 0.05, 0.04, 42)
    else:
        c_ = drift(since, d, tuple(an['head']), 2.0, 1.75, 1.0, 0.9, 0.0, 0.0, 38)
    spr, lamps = hall_lights(lib, c_, t)
    return shot(lib, t, since, c_, it, sprites=spr, lamps=lamps, dof=0.6)


TABLE_HORN = chain(T(TABLE_X - 1.2, 8.0, 3.12), Rz(-0.6), Ry(math.pi))


def s_full(lib, t, x, st):
    it = MC.horn(lib, TABLE_HORN @ S(2.4), fill=1.0)
    mouth = TABLE_HORN[:3, 3]
    out = (TABLE_HORN @ np.array([0, -1.0, 0, 0]))[:3]
    mid = (TABLE_HORN @ np.array([0, 0.6, 0.2, 1.0]))[:3]
    c_ = move(t, x.dur, cam(mouth + out * 2.2 + np.array([-1.4, 0, 1.5]), mid, 42),
              cam(mouth + out * 1.9 + np.array([-1.2, 0, 1.35]), mid, 40))
    spr, lamps = hall_lights(lib, c_, t)
    return shot(lib, t, t, c_, it, sprites=spr, lamps=lamps, dof=1.0)


# ---------------------------------------------------------------- 9-15: the cat, the old lady
CAT_AT = np.array([1.2, THOR_AT[1] + 1.6, 0.0])


def s_cat(lib, t, x, st):
    k, since, d = which(x, t, 3)
    kit, an = king(lib, t, expr='smug', arms=('point', 'hip'), talk=True)
    if k == 0:
        c_ = drift(since, d, tuple(np.array(an['head']) + np.array([0, 0, -0.5])), 6.0, 5.2, 0.25, 0.2, -0.1, -0.08, 40)
        spr, lamps = hall_lights(lib, c_, t)
        return shot(lib, t, since, c_, kit, sprites=spr, lamps=lamps, dof=0.6)
    u = min(1.0, since / max(d, 0.5))
    cp = CAT_AT + np.array([3.0 * (1 - u), 2.0 * (1 - u), 0])
    it = MC.cat(lib, chain(T(*cp), Rz(-1.0 + 0.9 * u)), t=t, s=1.4, look=0.3)
    c_ = drift(since, d, tuple(cp + np.array([0, 0, 1.6])), 6.5, 5.8, -0.5, -0.4, 0.06, 0.05, 42)
    spr, lamps = hall_lights(lib, c_, t)
    return shot(lib, t, since, c_, it, sprites=spr, lamps=lamps, dof=0.3)


def s_pulled(lib, t, x, st):
    arch = E.ease(min(1.0, t / max(x.dur * 0.8, 0.4)))
    it = MC.cat(lib, chain(T(*CAT_AT), Rz(math.pi / 2)), t=t, s=1.4, arch=arch)
    belly = CAT_AT + np.array([0, 0, 1.4 * (0.95 + 0.55 * arch) - 0.3])
    th, an = thor(lib, t, at=(CAT_AT[0] + 0.15, CAT_AT[1] - 0.05), yaw=0.0, expr='angry', red=True,
                  arms=(('world', tuple(belly + np.array([-0.2, 0, -0.1]))), ('world', tuple(belly + np.array([0.2, 0, -0.1])))),
                  hammer=False, legs='wide', fx=('sweat',))
    c_ = drift(t, x.dur, tuple(CAT_AT + np.array([0, 0, 1.6])), 6.0, 5.3, 0.15, 0.1, 0.06, 0.05, 42)
    spr, lamps = hall_lights(lib, c_, t)
    return shot(lib, t, t, c_, it + th, sprites=spr, lamps=lamps, dof=0.2)


def s_paw(lib, t, x, st):
    k, since, d = which(x, t, 4)
    lift = E.ease(min(1.0, max(0.0, (t - 0.2) / 0.5)))
    it = MC.cat(lib, chain(T(*CAT_AT), Rz(math.pi / 2)), t=t, s=1.4, arch=1.0, paw_lift=0.25 * lift)
    if k == 0:      # one paw, barely off the floor
        paw = CAT_AT + np.array([-0.55 * 1.4, 0.22 * 1.4, 0.2])
        c_ = drift(since, d, tuple(paw), 2.0, 1.7, 0.4, 0.35, 0.1, 0.08, 38)
        spr, lamps = hall_lights(lib, c_, t)
        return shot(lib, t, since, c_, it, sprites=spr, lamps=lamps, dof=0.8)
    c_ = drift(since, d, (0.0, 10.0, 5.0), 17.0, 15.5, 0.4, 0.35, 0.1, 0.08, 46)
    spr, lamps = hall_lights(lib, c_, t)
    return shot(lib, t, since, c_, it + giants(lib, t, bob=1.0), sprites=spr, lamps=lamps, dof=0.0)


def s_nanny(lib, t, x, st):
    kit, an = king(lib, t, expr='smug_grin', arms=('face', 'hip'), talk=True)
    c_ = drift(t, x.dur, tuple(an['head']), 4.6, 4.0, 0.3, 0.25, -0.05, -0.04, 38)
    spr, lamps = hall_lights(lib, c_, t)
    return shot(lib, t, t, c_, kit, sprites=spr, lamps=lamps, dof=0.8)


NANNY_AT = np.array([-1.8, THOR_AT[1] + 1.0, 0.0])


def nanny(lib, t, at=None, yaw=None, expr='smile', arms=('hold', 'down'), walk=None, **kw):
    at = tuple(NANNY_AT[:2]) if at is None else at
    yaw = face_to(at, THOR_AT[:2]) if yaw is None else yaw
    it, an = pose(lib, 'nanny', at, yaw=yaw, t=t, expr=expr, arms=arms, scale=0.82, walk=walk, **kw)
    it += MC.cane(lib, chain(T(*np.array(an['hand_l'])), T(0, 0, -0.7)))
    return it, an


def s_lady(lib, t, x, st):
    k, since, d = which(x, t, 5)
    u = min(1.0, t / max(x.dur, 0.5))
    at = (NANNY_AT[0] - 3.0 + 3.0 * u, NANNY_AT[1] + 2.0 - 2.0 * u)
    it, an = nanny(lib, t, at=at, yaw=face_to(at, THOR_AT[:2]), walk=t * 3, lean=-0.15)
    if k == 0:
        c_ = drift(since, d, tuple(np.array(an['head']) + np.array([0, 0, -0.3])), 4.5, 4.0, -1.3, -1.2, 0.05, 0.04, 40)
        th, _ = thor(lib, t, yaw=-0.5, expr='smug', arms=('hip', 'hold'))
        it += th
    else:
        c_ = drift(since, d, tuple(an['head']), 1.4, 1.2, -0.3, -0.25, 0.0, 0.0, 36)
    spr, lamps = hall_lights(lib, c_, t)
    return shot(lib, t, since, c_, it, sprites=spr, lamps=lamps, dof=0.6)


def s_knee(lib, t, x, st):
    k, since, d = which(x, t, 3)
    hit = (x.W[3] - 0.06) if len(x.W) > 3 else 0.8
    down = t > hit
    th, an = thor(lib, t, yaw=-0.9, expr='shock' if down else 'determined', red=True,
                  legs='kneel' if down else 'wide', arms=('up', 'up') if down else ('front', 'front'), hammer=False)
    it, a2 = nanny(lib, t, at=(THOR_AT[0] - 0.75, THOR_AT[1] - 0.45), expr='smile',
                   arms=('front', 'down') if not down else ('hip', 'down'))
    c_ = drift(since, d, (THOR_AT[0] - 0.4, THOR_AT[1] - 0.2, 0.9), 4.2 if k == 0 else 3.4, 3.7 if k == 0 else 3.0,
               -0.2, -0.1, 0.05, 0.04, 42)
    spr, lamps = hall_lights(lib, c_, t)
    if down:
        spr += F.star(lib, c_, (THOR_AT[0] + 0.1, THOR_AT[1] - 0.3, 0.15), 0.6, t=t - hit)
    return shot(lib, t, since, c_, th + it, sprites=spr, lamps=lamps, dof=0.4)


def s_roared(lib, t, x, st):
    c_ = drift(t, x.dur, (0.0, 9.0, 5.0), 18.0, 16.0, -0.15, -0.05, 0.12, 0.1, 46)
    th, _ = thor(lib, t, yaw=0.0, expr='sad', legs='kneel', arms=('down', 'down'), red=True, hammer=False)
    spr, lamps = hall_lights(lib, c_, t)
    return shot(lib, t, t, c_, th + giants(lib, t, bob=1.0, expr='laugh') + king(lib, t, expr='laugh')[0],
                sprites=spr, lamps=lamps, dof=0.0)


# ---------------------------------------------------------------- 16-25: the truth at the gate
GATE_KING = GT + np.array([-2.0, -4.0, 0.0])
GATE_THOR = GT + np.array([1.5, -6.0, 0.0])


def gate_pair(lib, t, k_expr='neutral', t_expr='sad', k_arms=('down', 'down'), t_arms=('down', 'hold'), walk=None,
              off=0.0, talk=False):
    kp = (GATE_KING[0], GATE_KING[1] - off)
    tp = (GATE_THOR[0], GATE_THOR[1] - off)
    kit, ka = pose(lib, 'giant_king', kp, yaw=face_to(kp, tp) if walk is None else 0.0, t=t, expr=k_expr,
                   arms=k_arms, scale=G, walk=walk, talk=talk)
    th, ta = thor(lib, t, at=tp, yaw=face_to(tp, kp) if walk is None else 0.0, expr=t_expr, arms=t_arms, walk=walk)
    return kit + th, ka, ta


def s_gate(lib, t, x, st):
    u = t / max(x.dur, 0.5)
    its, ka, ta = gate_pair(lib, t, k_expr='neutral', walk=t * 4, off=-3.0 + 3.0 * u)
    c_ = drift(t, x.dur, tuple(GT + np.array([0.0, -4.0, 4.0])), 22.0, 19.0, 0.3, 0.2, 0.12, 0.1, 44)
    return shot(lib, t, t, c_, its, dof=0.0)


def s_truth(lib, t, x, st):
    its, ka, ta = gate_pair(lib, t, k_expr='sad')
    c_ = drift(t, x.dur, tuple(ka['head']), 5.0, 4.3, 0.6, 0.5, -0.15, -0.12, 38)
    return shot(lib, t, t, c_, its, dof=0.8)


HORN_TIP = BC + np.array([4.0, 22.0, 0.0])


def big_horn(lib, t):
    """The giant horn running down from the hills into the sea: its narrow end in the water."""
    pts = [HORN_TIP + np.array([-30.0, -60.0, 26.0]), HORN_TIP + np.array([-14.0, -30.0, 16.0]),
           HORN_TIP + np.array([-3.0, -6.0, 5.0]), HORN_TIP + np.array([0.0, 0.0, -0.5])]
    crv = geo.bezier(np.array(pts[0]), np.array(pts[1]), np.array(pts[3]), 20)
    rad = np.linspace(5.0, 0.6, 20)
    return [(lib.mesh('gk_bighorn', lambda: geo.tube(crv, rad, n=24, caps=True)), np.eye(4), _m('#E8D8B0', spec=0.4))]


def s_ocean(lib, t, x, st):
    k, since, d = which(x, t, 4)
    if k == 0:
        its, ka, ta = gate_pair(lib, t, k_expr='worried', t_expr='shock', talk=True)
        c_ = drift(since, d, tuple(ka['head']), 4.8, 4.2, 0.4, 0.35, -0.12, -0.1, 38)
        return shot(lib, t, since, c_, its, dof=0.8)
    items = big_horn(lib, t) + sea(lib, BC[1] + 16.0)
    for j in range(4):
        items += F.puffs(lib, tuple(HORN_TIP + np.array([0, 0, 0.6])), (since * 1.2 + j * 0.3) % 1.2, n=5, size=0.8,
                         seed=j, col='#DDEEFF', life=1.2, rise=0.5, spread=1.2)
    c_ = drift(since, d, tuple(HORN_TIP + np.array([-4.0, -8.0, 4.0])), 26.0, 23.0, -0.3, -0.25, 0.18, 0.15, 44)
    return shot(lib, t, since, c_, items, dof=0.0, light='bc_day')


def villagers_beach(lib, t):
    items = []
    for k, (who, at) in enumerate((('farmer1', (BC[0] - 1.5, BC[1] - 4.0)), ('farmer2', (BC[0] + 0.5, BC[1] - 4.5)),
                                   ('farmer3', (BC[0] + 2.0, BC[1] - 3.8)))):
        it, _ = pose(lib, who, at, yaw=math.pi, t=t + k, expr='shock', arms=('up', 'face'))
        items += it
    return items


def s_beach(lib, t, x, st):
    k, since, d = which(x, t, 6)
    items = sea(lib, BC[1] + 120.0)
    for j in range(6):
        fx_, fy = BC[0] - 8 + 3.2 * j, BC[1] + 20 + 7 * (j % 3)
        items += fish(lib, chain(T(fx_, fy, 0.08 + 0.15 * abs(math.sin(t * 9 + j))), Rz(j), Rx(math.sin(t * 12 + j))))
    if k == 0:
        c_ = move(since, d, cam(BC + np.array([0.0, -9.0, 3.0]), BC + np.array([0.0, 60.0, 0.5]), 46),
                  cam(BC + np.array([0.0, -8.0, 3.2]), BC + np.array([0.0, 60.0, 0.5]), 44))
        return shot(lib, t, since, c_, items + villagers_beach(lib, t), dof=0.0, light='bc_day')
    c_ = drift(since, d, tuple(BC + np.array([-4.0, 30.0, 0.5])), 16.0, 14.0, 0.5, 0.4, 0.35, 0.3, 44)
    return shot(lib, t, since, c_, items, dof=0.0, light='bc_day')


def s_serpent(lib, t, x, st):
    k, since, d = which(x, t, 5)
    items = globe(lib, T(*SP)) + serpent(lib, T(*SP), lift=0.0, phase=t * 0.05)
    if k == 0:
        c_ = drift(since, d, tuple(SP), 58.0, 50.0, 0.2, 0.35, 0.3, 0.28, 40)
    else:
        c_ = drift(since, d, tuple(SP + np.array([WORLD_R * 1.1, 0, 0])), 20.0, 17.0, 1.3, 1.4, 0.25, 0.2, 40)
    return shot(lib, t, since, c_, items, dof=0.0)


def s_sky(lib, t, x, st):
    lift = math.sin(min(1.0, t / max(x.dur * 0.6, 0.4)) * math.pi * 0.5)
    items = globe(lib, T(*SP)) + serpent(lib, T(*SP), lift=lift, phase=0.0)
    hump = SP + np.array([WORLD_R * 1.4 * math.cos(0.4), WORLD_R * 1.4 * math.sin(0.4), 5.0 * lift])
    c_ = drift(t, x.dur, tuple(hump), 34.0, 30.0, 1.9, 1.8, 0.15, 0.12, 40)
    return shot(lib, t, t, c_, items, dof=0.0)


def s_oldage(lib, t, x, st):
    k, since, d = which(x, t, 7)
    if k == 0:
        its, ka, ta = gate_pair(lib, t, k_expr='worried', t_expr='shock', talk=True, k_arms=('point', 'down'))
        c_ = drift(since, d, tuple(ka['head']), 4.6, 4.0, 0.55, 0.5, -0.12, -0.1, 38)
        return shot(lib, t, since, c_, its, dof=0.8)
    it, an = nanny(lib, t, at=(GT[0] - 4.5, GT[1] - 1.5), yaw=0.3, expr='smug', arms=('hold', 'hip'))
    c_ = drift(since, d, tuple(an['head']), 1.4, 1.15, 0.25, 0.2, 0.0, 0.0, 36)
    spr = [MC.sun_glow(lib, c_, tuple(np.array(an['head']) + np.array([0, 1.0, 0])), 0.4, a=0.35, col=(0.9, 0.95, 1.0))]
    return shot(lib, t, since, c_, it, sprites=spr, dof=1.0, light='gt_mist')


def s_terrified(lib, t, x, st):
    its, ka, ta = gate_pair(lib, t, k_expr='nervous', t_expr='angry', talk=True)
    its = list(its)
    c_ = drift(t, x.dur, tuple(ka['head']), 4.4, 3.9, 0.45, 0.4, -0.1, -0.08, 38)
    return shot(lib, t, t, c_, its, dof=0.8)


def s_hammer(lib, t, x, st):
    up = E.ease(min(1.0, t / 0.5))
    tp = (GATE_THOR[0], GATE_THOR[1])
    it, an = pose(lib, 'thor', tp, yaw=face_to(tp, GATE_KING[:2]), t=t, expr='angry', arms=('down', 'up'),
                  legs='wide')
    it += MC.hammer(lib, chain(T(*an['hand_r']), Rx(-0.3 * up)))
    c_ = drift(t, x.dur, tuple(np.array(an['head']) + np.array([0, 0, 0.35])), 4.2, 3.7, -0.35, -0.3, -0.22, -0.2, 42)
    spr = F.sparks(lib, c_, (t % 0.5), tuple(np.array(an['hand_r']) + np.array([0, 0, 0.5])), n=40, seed=7, speed=2.0,
                   life=0.5, size=0.04, key='zap')
    return shot(lib, t, t, c_, it, sprites=spr, dof=0.6)


def s_vanished(lib, t, x, st):
    u = E.ease(min(1.0, t / max(x.dur * 0.8, 0.5)))
    tp = (GATE_THOR[0], GATE_THOR[1])
    it, an = pose(lib, 'thor', tp, yaw=math.pi + 0.3, t=t, expr='shock', arms=('down', 'up'))
    it += MC.hammer(lib, T(*an['hand_r']))
    kit, _ = pose(lib, 'giant_king', (GATE_KING[0], GATE_KING[1]), yaw=0.3, t=t, expr='smug', scale=G,
                  alpha=max(0.0, 1.0 - u * 1.6))
    c_ = drift(t, x.dur, tuple(GT + np.array([0.0, -2.0, 6.0])), 24.0, 21.0, -0.2, -0.15, 0.08, 0.06, 44)
    env = dict(fog_d=0.02 + 0.5 * u, fog_start=10.0 - 6.0 * u, fog_max=0.75 + 0.25 * u)
    return shot(lib, t, t, c_, it + kit, dof=0.0, env_mod=env)


def s_why(lib, t, x, st):
    k, since, d = which(x, t, 5)
    edge = BC[1] + 30.0 + 50.0 * E.ease(min(1.0, t / max(x.dur, 0.5)))
    items = sea(lib, edge)
    c_ = move(since, d, cam(BC + np.array([3.0, -6.0, 4.0]), BC + np.array([0.0, 80.0, 1.0]), 44),
              cam(BC + np.array([3.0, -5.0, 4.2]), BC + np.array([0.0, 80.0, 1.0]), 42))
    return shot(lib, t, since, c_, items, dof=0.0, light='bc_dusk')


def s_refill(lib, t, x, st):
    edge = BC[1] + 70.0 - 20.0 * E.ease(min(1.0, t / max(x.dur, 0.5)))
    items = sea(lib, edge)
    tp = (BC[0] - 0.4, BC[1] + 4.0)
    th, an = pose(lib, 'thor', tp, yaw=math.pi, t=t, expr='smug', arms=('shrug', 'shrug'))
    c_ = drift(t, x.dur, (tp[0], tp[1] + 1.0, 1.5), 5.5, 4.8, 0.3, 0.2, 0.05, 0.04, 42)
    return shot(lib, t, t, c_, items + th, dof=0.2, light='bc_dusk')


SCENES = {
    'hook': dict(set=_hall, draw=s_hook),
    'three': dict(set=_hall, draw=s_three),
    'thor': dict(set=_hall, draw=s_thor),
    'tiny': dict(set=_hall, draw=s_tiny),
    'prove': dict(set=_hall, draw=s_prove),
    'horn': dict(set=_hall, draw=s_horn),
    'gulp': dict(set=_hall, draw=s_gulp),
    'drank': dict(set=_hall, draw=s_drank),
    'full': dict(set=_hall, draw=s_full),
    'cat': dict(set=_hall, draw=s_cat),
    'pulled': dict(set=_hall, draw=s_pulled),
    'paw': dict(set=_hall, draw=s_paw),
    'nanny': dict(set=_hall, draw=s_nanny),
    'lady': dict(set=_hall, draw=s_lady),
    'knee': dict(set=_hall, draw=s_knee),
    'roared': dict(set=_hall, draw=s_roared),
    'gate': dict(set=_outside, draw=s_gate),
    'truth': dict(set=_outside, draw=s_truth),
    'ocean': dict(set=_outside, draw=s_ocean),
    'beach': dict(set=_outside, draw=s_beach),
    'serpent': dict(set=_space, draw=s_serpent),
    'sky': dict(set=_space, draw=s_sky),
    'oldage': dict(set=_outside, draw=s_oldage),
    'terrified': dict(set=_outside, draw=s_terrified),
    'hammer': dict(set=_outside, draw=s_hammer),
    'vanished': dict(set=_outside, draw=s_vanished),
    'why': dict(set=_outside, draw=s_why),
    'refill': dict(set=_outside, draw=s_refill),
}
