"""castle3d: a fairy-tale castle and its props, in the toon look of GJ's cheese-and-pirates reference (Dec 1 2026):
warm painted stone and wood, dark ink edges, glossy props. Built for the practice episode Castle Bees; any medieval
story can use it.

World layout (metres, Z up). The curtain wall runs along X. Its walkway is WALL_Z up, from y = WALK[0] (the outer
parapet with its merlons, facing the field at -Y) to y = WALK[1] (a low inner wall above the courtyard at +Y).
Round towers stand at x = +-TOWER_X, the gate is in the outer face at x = 0, stairs climb the inner face west of the
gate, and the field (grass, a road, trees, hills) lies in front. The hive cellar is a separate room at CELLAR.

  castle(lib, night=False)   -> (items, info)   the wall, towers, gate, stairs, courtyard, field and scenery
  cellar(lib)                -> (items, info)   a stone storeroom with shelves of old straw hives, barrels, a lantern
Props (lists of items placed by M, the front facing -Y):
  skep, crate, padlock, blanket, sword, sword_rack, ladder, horn, torch, lantern, banner, shelf, dipper, pancakes
"""
import math

import numpy as np

import geo
import props3d as P
from geo import T, S, Rx, Ry, Rz, chain, hexrgb

# ---------------------------------------------------------------- settings
WALL_Z = 6.0
WALK = (-1.6, 1.6)
PARAPET_T = 0.5               # outer parapet thickness
PARAPET_H = 0.85              # its height above the walkway
MERLON = (0.95, 0.75, 1.65)   # merlon width, height, pitch (centre to centre)
INNER_H = 0.65                # the low inner wall
LEN = 64.0
TOWER_X = 15.0
TOWER_R = 2.7
TOWER_H = 12.0
CELLAR = (300.0, 0.0)         # the cellar room's centre (far from everything else)
TORCH_X = (-13.5, -7.5, 7.5, 13.5)   # wall torches along the inner wall (kept clear of the middle, where the action is)
STONE = dict(base='#A89275', mortar='#5A4A3A', rows=6, cols=3, var=0.13)
STONE_WSC = 0.36              # 2.8 m per texture repeat: stones ~0.45 m tall
FLOOR = dict(base='#9C8A74', mortar='#4E4238', n=7)
WOOD = '#A9703E'
IRON = '#3A3A40'
GOLD = '#E8B83A'
OUR_BLUE = '#2F5FB8'
ENEMY = '#6A3A9E'


def _m(col, **kw):
    d = dict(tint=hexrgb(col), edges=1.0)
    d.update(kw)
    return d


def _tx(lib, name, wsc, tk, **kw):
    d = dict(tex=lib.tex(name, **tk), wsc=wsc, tint=(1, 1, 1), edges=1.0)
    d.update(kw)
    return d


def _box(lib, key, sx, sy, sz, center):
    return lib.mesh(f'cbox:{key}', lambda: geo.box(sx, sy, sz, center=center))


# ---------------------------------------------------------------- the castle
def castle(lib, night=False, field=True, gate_open=0.0):
    items = []
    st = _tx(lib, 'stones', STONE_WSC, STONE)
    # the wall body (seen from the field), the walkway floor, the parapet and its merlons, the inner wall
    yo, yi = WALK[0] - PARAPET_T, WALK[1] + 0.35
    items.append((_box(lib, 'body', LEN, yi - yo, WALL_Z, (0, (yo + yi) / 2, WALL_Z / 2)), np.eye(4), st))
    fl = lib.mesh('walkway', lambda: geo.plane(LEN, WALK[1] - WALK[0], 1, 1, center=(0, sum(WALK) / 2, WALL_Z + 0.004)))
    items.append((fl, np.eye(4), _tx(lib, 'flagstones', 0.42, FLOOR, edges=0.0)))
    items.append((_box(lib, 'parapet', LEN, PARAPET_T, PARAPET_H, (0, WALK[0] - PARAPET_T / 2, WALL_Z + PARAPET_H / 2)),
                  np.eye(4), st))
    mw, mh, mp = MERLON
    mer = _box(lib, 'merlon', mw, PARAPET_T + 0.04, mh, (0, 0, 0))
    xs = [x for x in merlon_xs() if abs(abs(x) - TOWER_X) >= TOWER_R + 0.3]
    for half, sel in (('w', [x for x in xs if x < 0]), ('e', [x for x in xs if x >= 0])):
        mm = lib.mesh(f'merlons:{half}', lambda sel=sel: geo.merge(*[geo.box(mw, PARAPET_T + 0.04, mh, center=(
            x, WALK[0] - PARAPET_T / 2, WALL_Z + PARAPET_H + mh / 2)) for x in sel]))
        items.append((mm, np.eye(4), st))
        cm = lib.mesh(f'mcaps:{half}', lambda sel=sel: geo.merge(*[geo.box(mw + 0.08, PARAPET_T + 0.12, 0.08, center=(
            x, WALK[0] - PARAPET_T / 2, WALL_Z + PARAPET_H + mh + 0.04)) for x in sel]))
        items.append((cm, np.eye(4), _m('#9E8C74')))
        if night:
            sm = lib.mesh(f'msnow:{half}', lambda sel=sel: geo.merge(*[geo.rbox(mw + 0.1, PARAPET_T + 0.14, 0.12, r=0.05,
                                                                                center=(x, WALK[0] - PARAPET_T / 2,
                                                                                        WALL_Z + PARAPET_H + mh + 0.12))
                                                                       for x in sel]))
            items.append((sm, np.eye(4), _m('#F2F6FF', ink=0.004, cast=False)))
    if night:   # snow on the walkway, the parapet and the inner wall
        snow = lib.mesh('walk_snow', lambda: geo.plane(LEN, WALK[1] - WALK[0], 1, 1,
                                                       center=(0, sum(WALK) / 2, WALL_Z + 0.012)))
        items.append((snow, np.eye(4), dict(tex=lib.tex('flagstones', base='#E8EEF8', mortar='#B8C4DC', n=7), wsc=0.42,
                                            tint=(1, 1, 1), edges=0.0)))
        for key, y, z, w_ in (('ps', WALK[0] - PARAPET_T / 2, WALL_Z + PARAPET_H + 0.09, PARAPET_T + 0.12),
                              ('is', WALK[1] + 0.175, WALL_Z + INNER_H + 0.1, 0.47)):
            items.append((lib.mesh(f'snowcap:{key}', lambda y=y, z=z, w_=w_: geo.rbox(LEN, w_, 0.1, r=0.04,
                                                                                    center=(0, y, z))),
                          np.eye(4), _m('#F2F6FF', cast=False)))
    items.append((_box(lib, 'ptop', LEN, PARAPET_T + 0.1, 0.07, (0, WALK[0] - PARAPET_T / 2, WALL_Z + PARAPET_H + 0.035)),
                  np.eye(4), _m('#9E8C74')))
    items.append((_box(lib, 'inner', LEN, 0.35, INNER_H, (0, WALK[1] + 0.175, WALL_Z + INNER_H / 2)), np.eye(4), st))
    items.append((_box(lib, 'icap', LEN, 0.45, 0.07, (0, WALK[1] + 0.175, WALL_Z + INNER_H + 0.035)), np.eye(4),
                  _m('#9E8C74')))
    # towers with crenellated tops and pointed roofs, a door onto the walkway, a flag on top
    for sx in (-1, 1):
        x0 = sx * TOWER_X
        tw = lib.mesh('tower', lambda: geo.cylinder(TOWER_R, TOWER_H, 40, caps=True))
        items.append((tw, T(x0, 0.0, 0.0), st))
        ring = lib.mesh('tower_ring', lambda: geo.cylinder(TOWER_R + 0.25, 0.5, 40, caps=True))
        items.append((ring, T(x0, 0, TOWER_H - 0.1), _m('#9E8C74')))
        for k in range(12):
            a = k / 12 * 2 * math.pi
            items.append((mer, chain(T(x0 + (TOWER_R + 0.05) * math.sin(a), -(TOWER_R + 0.05) * math.cos(a),
                                       TOWER_H + 0.4 + mh / 2), Rz(a)), st))
        roof = lib.mesh('roof', lambda: geo.cylinder(TOWER_R + 0.15, 5.2, 40, caps=True, r2=0.0))
        items.append((roof, T(x0, 0, TOWER_H + 0.4), _m('#C8423A' if sx < 0 else OUR_BLUE, spec=0.25, shin=20)))
        items += P.flag(lib, T(x0, 0, TOWER_H + 5.5), col=OUR_BLUE if sx < 0 else '#F2C230')
        door = lib.mesh('tdoor', lambda: geo.extrude(_arch(1.2, 2.2), 0.12))
        items.append((door, chain(T(x0 - sx * TOWER_R * 0.98, 0.0, WALL_Z), Rz(-sx * math.pi / 2)), _tx(
            lib, 'planks', 0.9, dict(base='#7A4E2C', boards=4, vertical=True))))
    # the gate in the outer face: an arched wooden door with iron bands and a stone arch
    items += gate(lib, T(0, yo - 0.02, 0), open_=gate_open)
    # stairs up the inner face, west of the gate: solid stone steps
    for k in range(24):
        z = (k + 1) * WALL_Z / 24
        stp = lib.mesh(f'step:{k}', lambda z=z: geo.box(0.42, 1.3, z, center=(0, 0, z / 2)))
        items.append((stp, T(-4.0 - (24 - k) * 0.42 + 0.21, yi + 0.65, 0), _tx(lib, 'stones', 0.7, STONE)))
    # the courtyard below, and its houses
    items.append(_ground(lib, 'court', LEN, 30, (0, yi + 15), 'flagstones', 0.25, base='#9C8A72', mortar='#5A4C3E', n=6))
    for k, x in enumerate((-9.0, 3.0, 9.5)):
        items += P.house(lib, chain(T(x, yi + 10.0, 0), Rz(math.pi)), w=5.0, d=4.5, h=3.2,
                         wall=['#E8D8B0', '#F0E2C8', '#E2D0B4'][k], roof=['#A8443A', '#7A4A3A', '#4A5A7A'][k],
                         door=['#6A4428', '#4E3A2A', '#7A5434'][k])
    # torches along the inner wall, barrels, banners down the outer face
    for x in TORCH_X:
        items += torch(lib, T(x, WALK[1] + 0.2, WALL_Z + INNER_H))
    for x in (-24.0, -8.0, 8.0, 24.0):
        items += banner(lib, chain(T(x, yo - 0.06, WALL_Z - 0.2), Rz(0.0)), col=OUR_BLUE)
    if field:
        items += field_scene(lib)
    info = dict(light='castle_day' if not night else 'castle_night', walk_z=WALL_Z, wall_y=WALK, outer_y=yo,
                gate=(0.0, yo), stairs_x=(-14.08, -4.0), inner_y=yi)
    return items, info


def merlon_xs():
    mw, mh, mp = MERLON
    return list(np.arange(-LEN / 2 + mp / 2, LEN / 2, mp))


def crenel_xs(lo=-12.0, hi=12.0):
    """x of the gaps between merlons (where the hives sit), between lo and hi."""
    mp = MERLON[2]
    return [x + mp / 2 for x in merlon_xs() if lo <= x + mp / 2 <= hi]


def _arch(w, h):
    """An arch outline (X-Z polygon): straight sides, a round top."""
    pts = [(-w / 2, 0.0), (w / 2, 0.0), (w / 2, h - w / 2)]
    for a in np.linspace(0, math.pi, 17)[1:-1]:
        pts.append((w / 2 * math.cos(a), h - w / 2 + w / 2 * math.sin(a)))
    pts.append((-w / 2, h - w / 2))
    return pts


def _arch_half(w, h, side):
    """One leaf of an arched double door (X-Z polygon): side -1 is the left leaf, +1 the right."""
    arc = [(w / 2 * math.cos(a), h - w / 2 + w / 2 * math.sin(a)) for a in np.linspace(0, math.pi, 25)]
    if side > 0:
        return [(0.0, 0.0), (w / 2, 0.0)] + [p for p in arc if p[0] >= -1e-9] + [(0.0, h)]
    return [(-w / 2, 0.0), (0.0, 0.0), (0.0, h)] + [p for p in arc if p[0] <= 1e-9][1:]


def gate(lib, M, w=3.2, h=4.3, open_=0.0):
    items = []
    st = _tx(lib, 'stones', 0.8, dict(base='#A8957A', mortar='#5E4E3E', rows=4, cols=2, var=0.08))
    frame = lib.mesh('gate_frame', lambda: geo.extrude(_arch(w + 0.9, h + 0.45), 0.25))
    items.append((frame, M @ T(0, -0.2, 0), st))
    hole = lib.mesh('gate_hole', lambda: geo.extrude(_arch(w, h), 0.05))
    items.append((hole, M @ T(0, -0.23, 0.0), _m('#1E1612', edges=0.0)))
    wood = _tx(lib, 'planks', 0.7, dict(base='#6E4426', boards=5, vertical=True))
    for sx in (-1, 1):
        half = lib.mesh(f'gate_half:{w}:{h}:{sx}', lambda sx=sx: geo.extrude(_arch_half(w, h, sx), 0.16))
        ang = sx * open_ * 1.4
        items.append((half, M @ chain(T(sx * w / 2, -0.3, 0), Rz(ang), T(-sx * w / 2, 0, 0)), wood))
        band = lib.mesh('gate_band', lambda: geo.box(w / 2 - 0.15, 0.05, 0.16))
        for z in (0.8, 2.2, 3.4):
            items.append((band, M @ chain(T(sx * w / 2, -0.3, 0), Rz(ang), T(-sx * w / 4, -0.04, z)), _m(IRON, spec=0.5)))
    return items


def field_scene(lib):
    items = []
    items.append(_ground(lib, 'field', 400, 400, (0, -202), 'grass', 0.22, base='#4C8A2E', light='#7DB848',
                         dark='#2E6420'))
    road = lib.mesh('road', lambda: geo.plane(5.0, 160, 1, 1, center=(0, -82, 0.01)))
    items.append((road, np.eye(4), dict(tex=lib.tex('dirt', base='#94704C'), wsc=0.3, tint=(1, 1, 1), edges=0.0)))
    rng = np.random.default_rng(12)
    for k in range(28):
        side = 1 if k % 2 else -1
        x = side * rng.uniform(8, 70)
        y = -rng.uniform(12, 150)
        if abs(x) < 6:
            continue
        items += P.tree(lib, chain(T(x, y, 0), Rz(rng.uniform(0, 6))), s=rng.uniform(1.3, 2.1),
                        leaf=['#4E9A3A', '#3E8A34', '#5AA640'][k % 3], seed=int(rng.integers(100)))
    hill = lib.mesh('hill', lambda: geo.sphere(1.0, 40, 20))
    for k, (x, y, sx, sz, col) in enumerate(((-90, -230, 120, 34, '#4E8E34'), (60, -260, 150, 46, '#5A9A3C'),
                                             (180, -220, 110, 30, '#4A8A30'), (-200, -250, 140, 40, '#56963A'),
                                             (0, -320, 200, 70, '#6E9AB8'))):
        items.append((hill, chain(T(x, y, -sz * 0.35), S(sx, sx * 0.6, sz)), _m(col, edges=0.0, recv=False, cast=False)))
    return items


def _ground(lib, key, w, d, center, texname, wsc, z=0.0, **tk):
    m = lib.mesh(f'cg:{key}', lambda: geo.plane(w, d, 1, 1, center=(center[0], center[1], z)))
    return (m, np.eye(4), dict(tex=lib.tex(texname, **tk), wsc=wsc, tint=(1, 1, 1), edges=0.0))


# ---------------------------------------------------------------- the cellar
def cellar(lib):
    """A stone storeroom: shelves of old straw hives under cobwebs, barrels, sacks, a lantern, stairs going up.
    Centred at CELLAR; the back wall at +Y (y0 + 2.6), the camera side at -Y."""
    items = []
    cx, cy = CELLAR
    W_, D_, H_ = 9.0, 6.0, 3.6
    st = _tx(lib, 'stones', 0.55, dict(base='#8E7C66', mortar='#4A3C30', rows=5, cols=3, var=0.12))
    items.append(_ground(lib, 'cellar_floor', W_, D_, (cx, cy), 'flagstones', 0.5, base='#857561', mortar='#463A30', n=6))
    for key, sx, sy, center in (('cb', W_, 0.3, (cx, cy + D_ / 2, H_ / 2)), ('cl', 0.3, D_, (cx - W_ / 2, cy, H_ / 2)),
                                ('cr', 0.3, D_, (cx + W_ / 2, cy, H_ / 2))):
        items.append((_box(lib, key, sx, sy, H_, center), np.eye(4), st))
    items.append((_box(lib, 'ceil', W_, D_, 0.2, (cx, cy, H_ + 0.1)), np.eye(4), _m('#4A3426', edges=0.0)))
    beam = _box(lib, 'beam', 0.25, D_, 0.3, (0, 0, 0))
    for x in np.arange(-W_ / 2 + 1.0, W_ / 2, 1.6):
        items.append((beam, T(cx + x, cy, H_ - 0.15), _m('#5E402A')))
    # shelves along the back wall, full of old hives
    for k, x in enumerate((-2.6, 0.2, 3.0)):
        items += shelf(lib, T(cx + x, cy + D_ / 2 - 0.45, 0), w=2.4, rows=3)
        for row in range(3):
            for j in range(3):
                if (k * 7 + row * 3 + j) % 5 == 4:
                    continue
                items += skep(lib, chain(T(cx + x - 0.8 + j * 0.8, cy + D_ / 2 - 0.45, 0.06 + row * 0.95 + 0.04),
                                         Rz((j - 1) * 0.3)), s=0.75, dusty=0.6)
    for k, (x, y) in enumerate(((-3.9, 1.5), (-3.3, 1.9), (3.9, 0.8))):
        items += P.barrel(lib, chain(T(cx + x, cy + y, 0), Rz(k)), col='#7A4E2E')
    items += stairs_up(lib, T(cx - W_ / 2 + 0.6, cy - 0.5, 0))
    items += lantern(lib, T(cx + 0.4, cy + 0.4, H_ - 0.3), on=1.0, hanging=True)
    info = dict(light='cellar', lamp=(cx + 0.4, cy + 0.4, H_ - 0.75), floor_z=0.0, back_y=cy + D_ / 2)
    return items, info


def stairs_up(lib, M, n=10):
    items = []
    stp = lib.mesh('cstep', lambda: geo.box(0.9, 0.36, 0.3))
    for k in range(n):
        items.append((stp, M @ T(0, -k * 0.36 + 1.6, 0.15 + k * 0.3), _tx(
            lib, 'planks', 1.2, dict(base='#6E4A2C', boards=2))))
    return items


# ---------------------------------------------------------------- props
def skep_mesh():
    """A straw skep: a domed coil hive, ~0.55 m across and 0.55 m tall (s=1), standing on its rim."""
    rings = 7
    prof = [(0.0, 0.55)]
    for k in range(1, rings * 6 + 1):
        u = 1 - k / (rings * 6)
        z = 0.55 * u
        r = 0.27 * math.sqrt(max(0.0, 1 - u ** 2.2)) * (1 + 0.035 * math.cos(u * rings * 2 * math.pi))
        prof.append((max(r, 0.01), z))
    prof.append((0.0, 0.0))
    return geo.lathe(prof, n=40)


def skep(lib, M, s=1.0, dusty=0.0, base=True, hole=True, col='#D8A447'):
    items = []
    m = lib.mesh('skep', skep_mesh)
    k = lib.tex('straw', base=col if not dusty else _mix(col, '#B8AC98', dusty * 0.5))
    items.append((m, M @ S(s), dict(tex=k, tint=(1, 1, 1), edges=1.0, ink=0.006 * s, spec=0.05)))
    if base:
        bd = lib.mesh('skep_board', lambda: geo.cylinder(0.31, 0.04, 28, z0=-0.04))
        items.append((bd, M @ S(s), _m('#8A5A34')))
    if hole:
        hm = lib.mesh('skep_hole', lambda: geo.xform(geo.ellipsoid(0.075, 0.03, 0.045, 14, 8), T(0, -0.255, 0.03)))
        items.append((hm, M @ S(s), _m('#1A120C', edges=0.0)))
    return items


def _mix(a, b, k):
    ca, cb = np.array(hexrgb(a)), np.array(hexrgb(b))
    c = ca * (1 - k) + cb * k
    return '#%02X%02X%02X' % tuple(int(v * 255) for v in c)


CRATE_WALL = 0.05       # wall and floor thickness of the hollow crate


def crate(lib, M, w=1.0, d=0.8, h=0.75, lid=0.0, lock=True, lid_off=0.0, hollow=False):
    """A sturdy wooden crate with iron corner bands and a padlock on the front. lid: open angle (0 shut; 1.6 hangs it
    down the front from its front hinge); lid_off lifts the lid away (metres). hollow: real walls and a floor
    (CRATE_WALL thick, inside (w - 0.1) x (d - 0.1) x (0.86 h - 0.05)) so something can go in; otherwise a solid
    block with a dark top."""
    items = []
    wood = _tx(lib, 'planks', 1.6, dict(base='#A86E3C', boards=4))
    H, tw = h * 0.86, CRATE_WALL
    if hollow:
        parts = [((w, d, tw), (0, 0, tw / 2))]
        for sy in (-1, 1):
            parts.append(((w, tw, H), (0, sy * (d - tw) / 2, H / 2)))
        for sx in (-1, 1):
            parts.append(((tw, d - 2 * tw, H), (sx * (w - tw) / 2, 0, H / 2)))
        for k, (dims, c) in enumerate(parts):
            pm = lib.mesh(f'crate_part{k}:{w}:{d}:{h}', lambda dims=dims, c=c: geo.box(*dims, center=c))
            items.append((pm, M, dict(wood, ink=0.008)))
        floor = lib.mesh(f'crate_floor:{w}:{d}', lambda: geo.box(w - 2 * tw - 0.004, d - 2 * tw - 0.004, 0.004,
                                                                 center=(0, 0, tw + 0.002)))
        items.append((floor, M, _m('#4A2E1A', edges=0.0)))
        for z in (0.12, h * 0.7):
            for sy in (-1, 1):
                bar = lib.mesh(f'crate_barx:{w}', lambda: geo.box(w + 0.03, 0.035, 0.06))
                items.append((bar, M @ T(0, sy * (d / 2 - 0.0025), z), _m(IRON, spec=0.4)))
            for sx in (-1, 1):
                bar = lib.mesh(f'crate_bary:{d}', lambda: geo.box(0.035, d + 0.03, 0.06))
                items.append((bar, M @ T(sx * (w / 2 - 0.0025), 0, z), _m(IRON, spec=0.4)))
    else:
        body = lib.mesh(f'crate:{w}:{d}:{h}', lambda: geo.rbox(w, d, H, r=0.025, center=(0, 0, h * 0.43)))
        items.append((body, M, dict(wood, ink=0.008)))
        inside = lib.mesh(f'crate_in:{w}:{d}:{h}', lambda: geo.box(w - 0.1, d - 0.1, 0.02, center=(0, 0, H + 0.002)))
        items.append((inside, M, _m('#3A2416', edges=0.0)))
        band = lib.mesh(f'crate_band:{w}:{d}', lambda: geo.box(w + 0.03, d + 0.03, 0.06))
        for z in (0.12, h * 0.7):
            items.append((band, M @ T(0, 0, z), _m(IRON, spec=0.4)))
    for sx in (-1, 1):
        for sy in (-1, 1):
            cb = lib.mesh(f'crate_corner:{h}', lambda: geo.box(0.07, 0.07, h * 0.88, center=(0, 0, h * 0.44)))
            items.append((cb, M @ T(sx * (w / 2 - 0.01), sy * (d / 2 - 0.01), 0), _m(IRON, spec=0.4)))
    lidm = lib.mesh(f'crate_lid:{w}:{d}', lambda: geo.rbox(w + 0.04, d + 0.04, h * 0.16, r=0.025,
                                                           center=(0, d / 2 + 0.02, h * 0.08)))
    LM = M @ chain(T(0, -d / 2 - 0.02, h * 0.86 + lid_off), Rx(-lid))
    items.append((lidm, LM, dict(wood, ink=0.008)))
    items.append((lib.mesh(f'lid_band:{w}', lambda: geo.box(w + 0.07, 0.07, 0.07, center=(0, d * 0.5, h * 0.08))), LM,
                  _m(IRON, spec=0.4)))
    if lock:
        items += padlock(lib, M @ chain(T(0, -d / 2 - 0.05, h * 0.78), S(1.0)), open_=0.0)
    return items


def padlock(lib, M, s=1.0, open_=0.0):
    items = []
    body = lib.mesh('lock_body', lambda: geo.rbox(0.16, 0.06, 0.14, r=0.02, center=(0, 0, -0.07)))
    items.append((body, M @ S(s), _m(GOLD, spec=1.0, shin=40, ink=0.004)))
    hole = lib.mesh('lock_hole', lambda: geo.xform(geo.cylinder(0.018, 0.01, 12), chain(T(0, -0.031, -0.075),
                                                                                       Rx(math.pi / 2))))
    items.append((hole, M @ S(s), _m('#1A120C', edges=0.0)))
    sh = lib.mesh('lock_shackle', lambda: geo.xform(geo.torus(0.055, 0.014, 24, 8), chain(Rx(math.pi / 2))))
    items.append((sh, M @ chain(S(s), T(0, 0, 0.02 + open_ * 0.05), Rz(open_ * 1.2)), _m('#9AA0A8', spec=1.0,
                                                                                         ink=0.003)))
    return items


def blanket(lib, M, w=1.0, d=0.8, h=0.75, col='#D23A34', lumps=0.0):
    """A thick red blanket thrown over a crate: a soft rounded top and skirts hanging down the sides."""
    items = []
    fab = dict(tex=lib.tex('fabric', base=col, check=_mix(col, '#000000', 0.25), n=6), tint=(1, 1, 1), edges=1.0,
               ink=0.008, spec=0.08)
    top = lib.mesh(f'blk_top:{w}:{d}', lambda: geo.rbox(w + 0.16, d + 0.16, 0.16, r=0.07, center=(0, 0, 0)))
    items.append((top, M @ T(0, 0, h + 0.02), fab))
    skirt = lib.mesh(f'blk_skirt:{w}:{d}:{h}', lambda: _skirt(w + 0.18, d + 0.18, h * 0.82))
    items.append((skirt, M @ T(0, 0, h + 0.02), fab))
    return items


def _skirt(w, d, drop, n=18):
    """Four cloth panels hanging from a rectangle, flaring out and wavy at the hem."""
    parts = []
    for k, (cx, cy, rot, ln) in enumerate(((0, -d / 2, 0, w), (w / 2, 0, math.pi / 2, d), (0, d / 2, math.pi, w),
                                           (-w / 2, 0, -math.pi / 2, d))):
        P_, N_, U_, I_ = [], [], [], []
        for i in range(n + 1):
            for j in range(4):
                u, v = i / n, j / 3
                x = (u - 0.5) * ln
                y = -v * 0.08 - 0.03 * math.sin(u * 9 + k) * v
                z = -v * drop
                P_.append((x, y, z))
                N_.append((0, -1, 0))
                U_.append((u, v))
        for i in range(n):
            for j in range(3):
                a, b = i * 4 + j, (i + 1) * 4 + j
                I_ += [(a, b, a + 1), (a + 1, b, b + 1)]
        m = geo.mesh(np.array(P_), np.array(N_), np.array(U_), np.array(I_))
        parts.append(geo.xform(m, chain(T(cx, cy, 0), Rz(rot))))
    return geo.recompute_normals(geo.merge(*parts))


def sword(lib, M, s=1.0):
    items = []
    blade = lib.mesh('blade', lambda: geo.extrude([(-0.028, 0.0), (0.028, 0.0), (0.028, 0.66), (0.0, 0.74),
                                                   (-0.028, 0.66)], 0.012, center=(0, -0.006, 0)))
    items.append((blade, M @ S(s), _m('#D8DEE6', spec=1.0, shin=60, ink=0.003)))
    guard = lib.mesh('guard', lambda: geo.rbox(0.2, 0.04, 0.035, r=0.012, center=(0, 0, -0.01)))
    items.append((guard, M @ S(s), _m(GOLD, spec=0.9, ink=0.003)))
    grip = lib.mesh('grip', lambda: geo.cylinder(0.018, 0.14, 10, z0=-0.17))
    items.append((grip, M @ S(s), _m('#5A3A22', ink=0.003)))
    pom = lib.mesh('pommel', lambda: geo.xform(geo.sphere(0.028, 12, 8), T(0, 0, -0.18)))
    items.append((pom, M @ S(s), _m(GOLD, spec=0.9, ink=0.003)))
    return items


def sword_rack(lib, M, n=5, present=None):
    """A wooden rack with n swords standing point-up. present: which slots still hold a sword (default all)."""
    items = []
    wood = _m('#8A5A34', ink=0.005)
    for sx in (-1, 1):
        items.append((lib.mesh('rack_leg', lambda: geo.box(0.08, 0.3, 1.0, center=(0, 0, 0.5))), M @ T(sx * 0.75, 0, 0), wood))
    items.append((lib.mesh('rack_bar', lambda: geo.box(1.6, 0.1, 0.08)), M @ T(0, 0, 0.75), wood))
    items.append((lib.mesh('rack_base', lambda: geo.box(1.6, 0.34, 0.08)), M @ T(0, 0, 0.04), wood))
    for k in range(n):
        if present is not None and not present[k]:
            continue
        x = -0.6 + 1.2 * k / max(n - 1, 1)
        items += sword(lib, M @ chain(T(x, 0, 0.27), Ry(0.0)))
    return items


def ladder(lib, M, h=6.5, w=0.55):
    items = []
    wood = _m('#9A6A3C', ink=0.006)
    rail = lib.mesh(f'lrail:{h}', lambda: geo.box(0.07, 0.07, h, center=(0, 0, h / 2)))
    for sx in (-1, 1):
        items.append((rail, M @ T(sx * w / 2, 0, 0), wood))
    rung = lib.mesh(f'lrung:{w}', lambda: geo.cylinder(0.025, w, 8))
    for z in np.arange(0.35, h, 0.35):
        items.append((rung, M @ chain(T(-w / 2, 0, z), Ry(math.pi / 2)), wood))
    return items


def horn(lib, M, s=1.0):
    pts = [(0, 0, 0), (0, -0.12, 0.05), (0, -0.28, 0.16), (0, -0.4, 0.34)]
    m = lib.mesh('horn', lambda: geo.merge(
        geo.tube(geo.bezier(np.array(pts[0], float), np.array(pts[1], float) * 2 - (np.array(pts[0], float) +
                                                                                     np.array(pts[3], float)) / 2,
                            np.array(pts[3], float), 12), np.linspace(0.018, 0.06, 12), n=14),
        geo.xform(geo.cylinder(0.06, 0.05, 20, r2=0.12), geo.frame_to((0, -0.5, 0.8), pts[3]))))
    return [(m, M @ S(s), _m(GOLD, spec=1.0, shin=50, ink=0.004))]


def torch(lib, M, h=0.9):
    """A wall torch: a dark pole with an iron cup on top (its flame and light come from fx3d / the scene)."""
    items = []
    items.append((lib.mesh(f'tpole:{h}', lambda: geo.cylinder(0.035, h, 10)), M, _m('#4A3022', ink=0.004)))
    items.append((lib.mesh('tcup', lambda: geo.cylinder(0.06, 0.12, 14, r2=0.1)), M @ T(0, 0, h), _m(IRON, spec=0.5,
                                                                                                    ink=0.004)))
    return items


def lantern(lib, M, on=1.0, hanging=False):
    items = []
    if hanging:
        items.append((lib.mesh('lchain', lambda: geo.cylinder(0.01, 0.3, 6)), M, _m(IRON)))
    fr = lib.mesh('lframe', lambda: geo.box(0.2, 0.2, 0.3, center=(0, 0, -0.18)))
    items.append((fr, M, _m(IRON, spec=0.5, ink=0.004)))
    glow = lib.mesh('lglow', lambda: geo.box(0.16, 0.16, 0.22, center=(0, 0, -0.18)))
    items.append((glow, M @ S(1.04, 1.04, 1.0), dict(tint=hexrgb('#FFD27A'), emit=(2.6 * on, 1.9 * on, 0.9 * on),
                                                      unlit=True, edges=0.0, cast=False)))
    items.append((lib.mesh('lroof', lambda: geo.cylinder(0.16, 0.08, 4, r2=0.02)), M @ chain(T(0, 0, -0.03), Rz(math.pi / 4)),
                  _m(IRON, spec=0.5)))
    return items


def banner(lib, M, col=OUR_BLUE, w=1.3, h=2.6, crest='#F2C230'):
    """A long cloth banner hanging flat against a wall, swallow-tailed, with a round crest."""
    key = f'banner_tex:{col}:{crest}'
    if not lib.r.texture(key):
        lib.r.texture(key, _banner_tex(col, crest), repeat=False)
    m = lib.mesh(f'banner:{w}:{h}', lambda: geo.quad(w, h, center=(0, 0, -h / 2)))
    return [(m, M, dict(tex=key, tmode=3, tint=(1, 1, 1), edges=0.0, cast=False))]


def _banner_tex(col, crest, W_=256, H_=512):
    import skia
    from faces import _rgb
    arr = np.zeros((H_, W_, 4), np.uint8)
    s = skia.Surface(arr)
    c = s.getCanvas()
    pth = skia.Path()
    pth.moveTo(6, 0)
    pth.lineTo(W_ - 6, 0)
    pth.lineTo(W_ - 6, H_ - 6)
    pth.lineTo(W_ / 2, H_ - 90)
    pth.lineTo(6, H_ - 6)
    pth.close()
    c.drawPath(pth, skia.Paint(AntiAlias=True, Color=skia.Color(*_rgb(col))))
    st = skia.Paint(AntiAlias=True, Color=skia.Color(*_rgb('#1C1410')), Style=skia.Paint.kStroke_Style, StrokeWidth=8)
    c.drawPath(pth, st)
    c.drawRect(skia.Rect.MakeLTRB(6, 0, W_ - 6, 34), skia.Paint(AntiAlias=True, Color=skia.Color(*_rgb(GOLD))))
    c.drawCircle(W_ / 2, 190, 62, skia.Paint(AntiAlias=True, Color=skia.Color(*_rgb(crest))))
    c.drawCircle(W_ / 2, 190, 62, st)
    for k in range(3):                     # a little bee: striped body, wings
        c.drawRect(skia.Rect.MakeXYWH(W_ / 2 - 26 + k * 18, 172, 9, 36), skia.Paint(AntiAlias=True,
                                                                                  Color=skia.Color(*_rgb('#1C1410'))))
    return arr


def shelf(lib, M, w=2.4, rows=3, gap=0.95, d=0.5):
    items = []
    wood = _tx(lib, 'planks', 1.4, dict(base='#7A5232', boards=2), ink=0.005)
    pl = lib.mesh(f'shelf_plank:{w}', lambda: geo.box(w, d, 0.06))
    for r in range(rows):
        items.append((pl, M @ T(0, 0, 0.03 + r * gap), wood))
    post = lib.mesh(f'shelf_post:{rows}', lambda: geo.box(0.07, 0.07, rows * gap + 0.1, center=(0, 0, (rows * gap + 0.1) / 2)))
    for sx in (-1, 1):
        for sy in (-1, 1):
            items.append((post, M @ T(sx * (w / 2 - 0.04), sy * (d / 2 - 0.04), 0), wood))
    return items


def dipper(lib, M, s=1.0):
    items = []
    items.append((lib.mesh('dip_stick', lambda: geo.cylinder(0.012, 0.3, 8)), M @ S(s), _m('#C89A5A', ink=0.003)))
    knob = lib.mesh('dip_knob', lambda: geo.lathe([(0, 0.42), (0.035, 0.41), (0.045, 0.38), (0.03, 0.365),
                                                    (0.045, 0.35), (0.03, 0.335), (0.045, 0.32), (0.03, 0.3),
                                                    (0.0, 0.29)], n=16))
    items.append((knob, M @ S(s), _m('#E8A82A', spec=0.9, ink=0.003)))
    return items


def pancakes(lib, M, n=4, s=1.0):
    items = []
    pk = lib.mesh('pancake', lambda: geo.cylinder(0.13, 0.03, 24))
    for k in range(n):
        items.append((pk, M @ chain(S(s), T(0, 0, 0.02 + k * 0.032), Rz(k)), _m('#E2A64E', ink=0.003)))
    items.append((lib.mesh('plate', lambda: geo.cylinder(0.17, 0.02, 24)), M @ S(s), _m('#F2F2EE', ink=0.003)))
    drip = lib.mesh('syrup', lambda: geo.xform(geo.ellipsoid(0.1, 0.1, 0.02, 16, 8), T(0, 0, 0.0)))
    items.append((drip, M @ chain(S(s), T(0, 0, 0.02 + n * 0.032 + 0.005)), _m('#C8781E', spec=1.0)))
    return items
