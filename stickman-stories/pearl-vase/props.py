"""The Pearl Vase's things and places, built from ../ballhead-toon's geometry (numpy meshes, metres, Z up).

  vase(lib, M, t, drops)        the giant copper vase: eight golden fish round its shoulder, each with a pearl in its
                                mouth over an open clam on the floor. drops: {fish: time} lets pearls fall and clams snap
  vase_inside(lib)              the vase cut away: a heavy pendulum on a rod, eight push rods out to the fish
  hall(lib)                     the great hall: throne on a dais, red curtains, columns, a long carpet, braziers
  banquet(lib, M, n)            a long feast table with plates, cups, candles and a roast
  soup(lib, M)                  the king's soup bowl and spoon
  cart(lib, M)                  a two-wheeled hand cart
  hill(lib)                     a grassy hill outside the walls, with trees, a tent, a campfire ring and a bedroll
  rubble(lib, seed)             the castle after the quake: broken wall stumps and piles of stone
  portcullis(lib, M)            iron bars for the gate at night
  earth_block(lib)              the ground cut away under the castle: strata, a hot crack, a little castle on top
"""
import math

import numpy as np

import geo
from geo import T, S, Rx, Ry, Rz, chain, hexrgb

# --------------------------------------------------------------------------- settings
GOLD = '#F2B83A'
COPPER = '#A0825E'
PEARL = '#F6F2EA'
SHELL = ('#ECE0CE', '#D2BCA2')     # the clams' ribs
FLESH = '#F2A6B6'
N_FISH = 8
FISH_Z, FISH_R, FISH_TILT = 1.60, 0.97, 0.95   # fish centres (height, radius from the vase axis), head-down tilt
PEARL_R = 0.05
CLAM_R = 1.14                      # clams sit on the floor right under the pearls
G = 9.8


def _m(col, **kw):
    d = dict(tint=hexrgb(col), edges=1.0)
    d.update(kw)
    return d


def gold(**kw):
    return _m(GOLD, spec=1.0, shin=36, **kw)


def fish_angle(k):
    """Fish k faces outward at this angle (fish 0 faces the camera's usual side, -Y)."""
    return -math.pi / 2 + k * 2 * math.pi / N_FISH


def fish_matrix(k, M=None):
    a = fish_angle(k)
    F = chain(T(FISH_R * math.cos(a), FISH_R * math.sin(a), FISH_Z), Rz(a), Ry(FISH_TILT))
    return F if M is None else np.asarray(M) @ F


def mouth_pos(k, M=None):
    return (fish_matrix(k, M) @ np.array([0.30, 0.0, -0.01, 1.0]))[:3]


def clam_pos(k, M=None):
    a = fish_angle(k)
    p = np.array([CLAM_R * math.cos(a), CLAM_R * math.sin(a), 0.0, 1.0])
    return ((np.eye(4) if M is None else np.asarray(M)) @ p)[:3]


# --------------------------------------------------------------------------- the vase
def _vase_mesh():
    prof = [(0.0, 2.57), (0.10, 2.56), (0.26, 2.52), (0.40, 2.42), (0.46, 2.31), (0.44, 2.28), (0.54, 2.26),
            (0.52, 2.20), (0.44, 2.12), (0.46, 2.02), (0.60, 1.85), (0.78, 1.62), (0.90, 1.35), (0.95, 1.05),
            (0.92, 0.75), (0.80, 0.45), (0.62, 0.24), (0.58, 0.14), (0.66, 0.06), (0.62, 0.0), (0.0, 0.0)]
    return geo.lathe(prof, n=64)


def _fish_parts():
    """One golden fish, head along +X, as (mesh, material kind) pairs: body, fins and tail, eyes, lips."""
    body = geo.ellipsoid(0.26, 0.085, 0.12, 32, 20)
    tail = geo.merge(*[geo.xform(geo.ellipsoid(0.11, 0.014, 0.065, 16, 10), chain(T(-0.33, 0, sz * 0.06), Ry(sz * 0.6)))
                       for sz in (-1, 1)])
    fins = geo.merge(geo.xform(geo.ellipsoid(0.12, 0.012, 0.07, 16, 10), chain(T(-0.03, 0, 0.11), Ry(0.35))),
                     *[geo.xform(geo.ellipsoid(0.06, 0.012, 0.035, 12, 8), chain(T(0.07, sy * 0.085, -0.05),
                                                                                   Rz(sy * 0.5), Ry(0.5)))
                       for sy in (-1, 1)])
    whites = geo.merge(*[geo.xform(geo.sphere(0.034, 16, 12), T(0.15, sy * 0.066, 0.035)) for sy in (-1, 1)])
    pupils = geo.merge(*[geo.xform(geo.sphere(0.02, 12, 10), T(0.168, sy * 0.09, 0.037)) for sy in (-1, 1)])
    lips = geo.xform(geo.torus(0.045, 0.019, 24, 10), chain(T(0.255, 0, -0.01), Ry(math.pi / 2)))
    hole = geo.xform(geo.disc(0.046, 20), chain(T(0.252, 0, -0.01), Ry(math.pi / 2)))
    return dict(body=body, tail=tail, fins=fins, whites=whites, pupils=pupils, lips=lips, hole=hole)


def _clam_shell():
    prof = [(0.0, 0.075), (0.05, 0.07), (0.10, 0.055), (0.14, 0.032), (0.17, 0.0)]
    return geo.lathe(prof, n=40, sy=0.86)


def clam(lib, M, open_=1.0, pearl=False):
    """A clam on the floor: the lower shell, pink inside, and the upper shell hinged at the back (+Y), open_ 0..1."""
    items = []
    sh = lib.mesh('pv_clam_shell', _clam_shell)
    rib = dict(tex=lib.tex('stripes', a=SHELL[0], b=SHELL[1], n=14, vertical=True), tint=(1, 1, 1), edges=1.0,
               spec=0.25, shin=20)
    items.append((sh, np.asarray(M) @ chain(T(0, 0, 0.075), Rx(math.pi)), rib))
    fl = lib.mesh('pv_clam_flesh', lambda: geo.disc(0.155, 32))
    items.append((fl, np.asarray(M) @ chain(T(0, 0, 0.062), S(1.0, 0.86, 1.0)), _m(FLESH, spec=0.4)))
    ang = -1.05 * max(0.0, min(1.0, open_))
    H = np.asarray(M) @ chain(T(0, 0.146, 0.075), Rx(ang), T(0, -0.146, 0))
    items.append((sh, H, rib))
    items.append((fl, H @ chain(T(0, 0, 0.004), S(1.0, 0.86, 1.0), Rx(math.pi)), _m(FLESH, spec=0.4)))
    if pearl:
        items.append((lib.mesh('pv_pearl', lambda: geo.sphere(PEARL_R, 24, 16)), np.asarray(M) @ T(0, -0.02, 0.1),
                      _m(PEARL, spec=1.0, shin=60)))
    return items


def vase(lib, M=None, t=0.0, drops=None, shake=0.0, bands=True, empty=()):
    """The vase with its eight fish, pearls and clams at time t (scene seconds). drops: {fish index: time its mouth
    pops open}; each pearl then falls into its clam (G) and the clam snaps shut 0.08 s after it lands."""
    M = np.eye(4) if M is None else np.asarray(M, float)
    items = []
    if shake:
        M = M @ T(0.012 * shake * math.sin(t * 61), 0.01 * shake * math.sin(t * 47 + 1), 0)
    vm = lib.mesh('pv_vase', _vase_mesh)
    items.append((vm, M, _m(COPPER, spec=0.55, shin=24)))
    if bands:
        for z, r in ((0.45, 0.81), (1.05, 0.958), (1.85, 0.61), (2.2, 0.535)):
            items.append((lib.mesh(f'pv_vband:{r}', lambda r=r: geo.torus(r, 0.022, 64, 8)), M @ T(0, 0, z), gold()))
    knob = lib.mesh('pv_vknob', lambda: geo.sphere(0.1, 20, 14))
    items.append((knob, M @ T(0, 0, 2.66), gold()))
    parts = {k: lib.mesh(f'pv_fish_{k}', lambda k=k: _fish_parts()[k]) for k in
             ('body', 'tail', 'fins', 'whites', 'pupils', 'lips', 'hole')}
    pearl = lib.mesh('pv_pearl', lambda: geo.sphere(PEARL_R, 24, 16))
    pm = _m(PEARL, spec=1.0, shin=60)
    drops = drops or {}
    for k in range(N_FISH):
        F = fish_matrix(k, M)
        td = drops.get(k)
        since = None if td is None else t - td
        opened = 0.0 if since is None or since < 0 else min(1.0, since / 0.08)
        for part in ('body', 'tail', 'fins'):
            items.append((parts[part], F, gold()))
        items.append((parts['whites'], F, _m('#FFFFFF', spec=0.6)))
        items.append((parts['pupils'], F, _m('#141014')))
        Ml = F @ chain(T(0.255, 0, -0.01), S(1.0, 1.0 + 0.35 * opened, 1.0 + 0.45 * opened), T(-0.255, 0, 0.01))
        items.append((parts['lips'], Ml, gold()))
        items.append((parts['hole'], Ml, _m('#2A140C', edges=0.0)))
        mp = (F @ np.array([0.30, 0.0, -0.01, 1.0]))[:3]
        cp = clam_pos(k, M)
        rest = cp[2] + 0.1
        landed = None
        if since is None or since < 0:
            if k not in empty:
                items.append((pearl, T(*mp), pm))
        else:
            fall = 0.5 * G * since ** 2
            z = mp[2] - fall
            if z > rest:
                u = fall / max(mp[2] - rest, 1e-6)
                p = mp + (cp - mp) * np.array([u, u, 0.0])
                items.append((pearl, T(p[0], p[1], z), pm))
            else:
                landed = since - math.sqrt(2 * (mp[2] - rest) / G)
        a = fish_angle(k)
        C = chain(T(*cp), Rz(a + math.pi / 2))
        op = 1.0 if landed is None else max(0.0, 1.0 - max(0.0, landed - 0.0) / 0.08)
        items += clam(lib, C, open_=op, pearl=landed is not None)
    return items


# --------------------------------------------------------------------------- inside the vase
def vase_inside(lib, origin=(600.0, 0.0, 0.0), swing=(0.0, 0.0), pushed=None, push=0.0):
    """The vase cut open: its inner wall, a heavy pendulum on a rod from the lid, and eight push rods from a ring
    round the pendulum out to the wall, one per fish. swing: the bob's offset (x, y) in metres; pushed: the rod
    the bob hits, pushed out by push (0..1)."""
    O = np.asarray(origin, float)
    items = []
    def build_inner():                       # no dome: the camera looks in from where the lid was
        m = geo.lathe([(0.74, 1.62), (0.86, 1.35), (0.92, 1.05), (0.9, 0.45), (0.6, 0.02), (0.0, 0.02)], n=64,
                      close_top=False)
        m['nrm'] = -m['nrm']                     # seen from inside
        return m
    inner = lib.mesh('pv_vase_in', build_inner)
    items.append((inner, T(*O), dict(tex=lib.tex('stripes', a='#7A4424', b='#6A3A1E', n=32, vertical=True),
                                     tint=(1, 1, 1), edges=1.0, spec=0.3)))
    bx, by = swing
    top = O + np.array([0.0, 0.0, 1.95])
    items.append((lib.mesh('pv_pend_bar', lambda: geo.box(1.7, 0.08, 0.08)), T(*(O + [0, 0, 1.97])), gold()))
    bob = O + np.array([bx, by, 0.9])
    items.append((lib.mesh('pv_pend_rod', lambda: geo.cylinder(0.025, 1.0, 12)), _seg(top, bob), _m('#2E2A28', spec=0.6)))
    items.append((lib.mesh('pv_pend_bob', lambda: geo.sphere(0.2, 32, 20)), T(*bob), _m('#8C5A2E', spec=0.8, shin=30)))
    items.append((lib.mesh('pv_pend_mount', lambda: geo.cylinder(0.09, 0.08, 20)), T(*(top - [0, 0, 0.04])), gold()))
    for k in range(N_FISH):
        a = fish_angle(k)
        d = np.array([math.cos(a), math.sin(a), 0.0])
        out = 0.12 * push if pushed == k else 0.0
        p0 = O + d * (0.34 + out) + np.array([0, 0, 0.9])
        p1 = O + d * (0.86 + out) + np.array([0, 0, 0.9])
        items.append((lib.mesh('pv_push_rod', lambda: geo.cylinder(0.022, 1.0, 12)), _seg(p0, p1), gold()))
        items.append((lib.mesh('pv_push_cap', lambda: geo.sphere(0.04, 12, 10)), T(*p0), gold()))
        gp = O + d * 0.62 + np.array([0, 0, 0.84])
        items.append((lib.mesh('pv_rod_guide', lambda: geo.box(0.07, 0.07, 0.1)), chain(T(*gp), Rz(a)),
                      _m('#3A3030', spec=0.5)))
    return items


def _seg(a, b):
    """A unit-height Z cylinder stretched from a to b."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    L = float(np.linalg.norm(d))
    zf = geo.frame_to(d / L, a)
    return zf @ S(1.0, 1.0, L)


# --------------------------------------------------------------------------- the great hall
HALL = (400.0, 0.0)          # the hall's floor centre; the throne is at +Y, the doors at -Y
HALL_W, HALL_D, HALL_H = 13.0, 22.0, 8.0
THRONE = (HALL[0], HALL[1] + 8.4)
VASE_AT = (HALL[0] - 2.3, HALL[1] + 2.6)


def hall(lib):
    hx, hy = HALL
    items = []
    floor = lib.mesh('pv_hall_floor', lambda: geo.plane(HALL_W, HALL_D, 1, 1, center=(hx, hy, 0.0)))
    items.append((floor, np.eye(4), dict(tex=lib.tex('flagstones', base='#B8A68E', mortar='#6A5C4C', n=7), wsc=0.45,
                                        tint=(1, 1, 1), edges=0.0)))
    rug = lib.mesh('pv_hall_rug', lambda: geo.plane(2.4, HALL_D - 3.0, 1, 1, center=(hx, hy - 1.0, 0.006)))
    items.append((rug, np.eye(4), dict(tex=lib.tex('carpet', base='#B8222A'), wsc=0.5, tint=(1, 1, 1), edges=0.0)))
    for sx in (-1, 1):
        edge = lib.mesh(f'pv_rug_edge{sx}', lambda sx=sx: geo.plane(0.14, HALL_D - 3.0, 1, 1,
                                                                 center=(hx + sx * 1.2, hy - 1.0, 0.008)))
        items.append((edge, np.eye(4), _m('#E8B83A', edges=0.0)))
    stone = dict(tex=lib.tex('stones', base='#B8A486', mortar='#6E604E', rows=6, cols=3, var=0.12), wsc=0.36,
                 tint=(1, 1, 1), edges=1.0)
    for sx in (-1, 1):
        w = lib.mesh(f'pv_hall_wall{sx}', lambda sx=sx: geo.box(0.6, HALL_D, HALL_H, center=(hx + sx * (HALL_W / 2 + 0.3),
                                                                                          hy, HALL_H / 2)))
        items.append((w, np.eye(4), stone))
    for sy in (-1, 1):
        w = lib.mesh(f'pv_hall_end{sy}', lambda sy=sy: geo.box(HALL_W + 1.2, 0.6, HALL_H,
                                                          center=(hx, hy + sy * (HALL_D / 2 + 0.3), HALL_H / 2)))
        items.append((w, np.eye(4), stone))
    ceil = lib.mesh('pv_hall_ceil', lambda: geo.box(HALL_W + 1.2, HALL_D + 1.2, 0.3, center=(hx, hy, HALL_H + 0.15)))
    items.append((ceil, np.eye(4), dict(tex=lib.tex('planks', base='#5A3A24', boards=8), wsc=0.5, tint=(1, 1, 1),
                                        edges=1.0)))
    col = lib.mesh('pv_hall_col', lambda: geo.cylinder(0.36, HALL_H, 28))
    cap = lib.mesh('pv_hall_cap', lambda: geo.box(0.95, 0.95, 0.3))
    for sx in (-1, 1):
        for k in range(5):
            y = hy - 7.5 + k * 3.6
            items.append((col, T(hx + sx * 4.4, y, 0), dict(stone, wsc=0.5)))
            items.append((cap, T(hx + sx * 4.4, y, 0.15), _m('#A89272')))
            items.append((cap, T(hx + sx * 4.4, y, HALL_H - 0.15), _m('#A89272')))
    for sx in (-1, 1):          # tall bright windows high on the side walls
        for k in range(4):
            y = hy - 6.0 + k * 4.0
            win = lib.mesh('pv_hall_win', lambda: geo.box(0.08, 1.3, 3.0))
            items.append((win, T(hx + sx * (HALL_W / 2 - 0.02), y, 4.6), _m('#FFF2C8', unlit=True, edges=0.0,
                                                                          emit=(2.2, 1.9, 1.3))))
            arch = lib.mesh('pv_hall_arch', lambda: geo.xform(geo.cylinder(0.65, 0.08, 24), Ry(math.pi / 2)))
            items.append((arch, T(hx + sx * (HALL_W / 2 - 0.06), y, 6.1), _m('#FFF2C8', unlit=True, edges=0.0,
                                                                            emit=(2.2, 1.9, 1.3))))
    items += curtains(lib, chain(T(THRONE[0], hy + HALL_D / 2 - 0.05, 0)), w=6.5, h=7.2)
    items += dais(lib, T(THRONE[0], THRONE[1] - 0.6, 0))
    items += throne(lib, T(THRONE[0], THRONE[1], 0.5))
    for sx in (-1, 1):
        items += brazier(lib, T(THRONE[0] + sx * 3.0, THRONE[1] - 1.8, 0))
        items += brazier(lib, T(hx + sx * 3.3, hy - 3.5, 0))
    return items, dict(light='hall')


def curtains(lib, M, w=6.0, h=7.0, col='#A8182A'):
    """Heavy red curtains in folds against a wall (+Y behind), with a gold rail and a swag on top."""
    def build():
        n = 64
        xs = np.linspace(-w / 2, w / 2, n)
        pts = np.stack([xs, -0.12 * np.abs(np.sin(xs * 2 * math.pi / 0.55)), np.zeros(n)], 1)
        P = np.stack([pts + [0, 0, z] for z in np.linspace(0, h, 6)], 0)
        N = np.zeros_like(P)
        N[..., 1] = -1
        U = np.stack(np.meshgrid(np.linspace(0, w, n), np.linspace(0, h, 6)), -1)
        return geo.grid_surface(P, N, U)
    items = [(lib.mesh(f'pv_curtain:{w}:{h}', build), np.asarray(M) @ T(0, -0.2, 0),
              dict(tex=lib.tex('stripes', a=col, b='#7A0E1C', n=24, vertical=True), tint=(1, 1, 1), edges=1.0))]
    items.append((lib.mesh(f'pv_crail:{w}', lambda: geo.box(w + 0.4, 0.2, 0.25)), np.asarray(M) @ T(0, -0.3, h),
                  gold()))
    return items


def dais(lib, M):
    items = []
    for k, (w, d, z) in enumerate(((6.0, 3.4, 0.25), (4.6, 2.6, 0.5))):
        m = lib.mesh(f'pv_dais{k}', lambda w=w, d=d, z=z: geo.box(w, d, 0.25, center=(0, 0, z - 0.125)))
        items.append((m, np.asarray(M), _m('#9A8A76' if k == 0 else '#A8977F')))
        r = lib.mesh(f'pv_daisrug{k}', lambda w=w, d=d, z=z: geo.box(w - 0.6, d - 0.6, 0.02, center=(0, 0, z + 0.01)))
        items.append((r, np.asarray(M), _m('#B8222A', edges=0.0)))
    return items


def throne(lib, M):
    """A tall gold-trimmed throne with a red cushion and back, facing -Y. Seat top at 0.5 above M."""
    M = np.asarray(M)
    red = _m('#B21E2C')
    items = [(lib.mesh('pv_thr_base', lambda: geo.rbox(1.3, 0.95, 0.5, r=0.05, center=(0, 0, 0.25))), M, gold()),
             (lib.mesh('pv_thr_cush', lambda: geo.rbox(1.05, 0.8, 0.14, r=0.06, center=(0, -0.04, 0.55))), M, red),
             (lib.mesh('pv_thr_back', lambda: geo.rbox(1.3, 0.22, 2.5, r=0.06, center=(0, 0.38, 1.25))), M, gold()),
             (lib.mesh('pv_thr_backpad', lambda: geo.rbox(0.95, 0.06, 1.9, r=0.05, center=(0, 0.26, 1.35))), M, red)]
    for sx in (-1, 1):
        items.append((lib.mesh('pv_thr_arm', lambda: geo.rbox(0.16, 0.9, 0.42, r=0.05, center=(0, -0.02, 0.71))),
                      M @ T(sx * 0.6, 0, 0), gold()))
        items.append((lib.mesh('pv_thr_finial', lambda: geo.sphere(0.11, 16, 12)), M @ T(sx * 0.58, 0.38, 2.6), gold()))
    items.append((lib.mesh('pv_thr_crown', lambda: geo.sphere(0.16, 18, 12)), M @ T(0, 0.36, 2.66), gold()))
    return items


def brazier(lib, M):
    M = np.asarray(M)
    items = [(lib.mesh('pv_braz_leg', lambda: geo.cylinder(0.05, 1.0, 10)), M @ T(0, 0, 0), _m('#2E2A28')),
             (lib.mesh('pv_braz_foot', lambda: geo.cylinder(0.3, 0.06, 16)), M, _m('#2E2A28')),
             (lib.mesh('pv_braz_bowl', lambda: geo.lathe([(0.0, 1.0), (0.32, 1.32), (0.36, 1.36), (0.0, 1.06)],
                                                      n=24)), M, gold()),
             (lib.mesh('pv_braz_coal', lambda: geo.disc(0.3, 20, 1.3)), M, _m('#FF8A2A', unlit=True, edges=0.0,
                                                                              emit=(2.4, 1.1, 0.3)))]
    return items


BRAZIERS = [(THRONE[0] + sx * 3.0, THRONE[1] - 1.8) for sx in (-1, 1)] + [(HALL[0] + sx * 3.3, HALL[1] - 3.5)
                                                                           for sx in (-1, 1)]


# --------------------------------------------------------------------------- tables, food, soup
def banquet(lib, M, length=4.2, roast=True, seed=3):
    """A long feast table along X with plates, cups, candles and a roast in the middle."""
    M = np.asarray(M)
    items = []
    wood = dict(tex=lib.tex('planks', base='#8A5A34', boards=5), wsc=0.6, tint=(1, 1, 1), edges=1.0)
    items.append((lib.mesh(f'pv_bq_top:{length}', lambda: geo.rbox(length, 1.0, 0.08, r=0.02, center=(0, 0, 0.78))),
                  M, wood))
    for sx in (-1, 1):
        items.append((lib.mesh('pv_bq_leg', lambda: geo.box(0.12, 0.8, 0.74, center=(0, 0, 0.37))),
                      M @ T(sx * (length / 2 - 0.3), 0, 0), wood))
    cloth = lib.mesh(f'pv_bq_cloth:{length}', lambda: geo.box(length - 0.4, 0.5, 0.01, center=(0, 0, 0.825)))
    items.append((cloth, M, _m('#E8DCC0', edges=0.0)))
    rng = np.random.default_rng(seed)
    plate = lib.mesh('pv_bq_plate', lambda: geo.cylinder(0.14, 0.02, 24))
    cup = lib.mesh('pv_bq_cup', lambda: geo.lathe([(0.0, 0.18), (0.05, 0.18), (0.045, 0.06), (0.015, 0.03),
                                               (0.05, 0.0), (0.0, 0.0)], n=18))
    for k, x in enumerate(np.linspace(-length / 2 + 0.5, length / 2 - 0.5, 5)):
        for sy in (-1, 1):
            items.append((plate, M @ T(x + rng.uniform(-0.1, 0.1), sy * 0.3, 0.82), _m('#F2F0EA')))
            items.append((cup, M @ T(x + 0.22, sy * 0.36, 0.82), gold()))
        if k % 2 == 1:
            items.append((lib.mesh('pv_candle', lambda: geo.cylinder(0.035, 0.28, 12)), M @ T(x, 0, 0.82),
                          _m('#F4ECD8')))
            items.append((lib.mesh('pv_candle_fl', lambda: geo.ellipsoid(0.025, 0.025, 0.05, 10, 8)),
                          M @ T(x, 0, 1.14), _m('#FFC85A', unlit=True, emit=(2.5, 1.6, 0.5), edges=0.0)))
    if roast:
        items.append((lib.mesh('pv_roast', lambda: geo.ellipsoid(0.22, 0.15, 0.12, 24, 16)), M @ T(0, 0, 0.92),
                      _m('#A85A28', spec=0.6)))
        items.append((lib.mesh('pv_roast_dish', lambda: geo.cylinder(0.32, 0.04, 28)), M @ T(0, 0, 0.82), gold()))
    return items


def soup(lib, M, ripple=0.0, t=0.0):
    """A gold-rimmed soup bowl with orange soup and a spoon resting in it. ripple: ring waves (0 for dead still)."""
    M = np.asarray(M)
    items = [(lib.mesh('pv_bowl', lambda: geo.lathe([(0.168, 0.112), (0.18, 0.115), (0.17, 0.06), (0.09, 0.0),
                                                     (0.0, 0.0)], n=40, close_top=False)), M, _m('#F4F0E8', spec=0.6)),
             (lib.mesh('pv_bowl_rim', lambda: geo.torus(0.175, 0.008, 40, 8)), M @ T(0, 0, 0.114), gold())]
    surf = lib.mesh('pv_soup_surf', lambda: geo.disc(0.16, 48))
    items.append((surf, M @ T(0, 0, 0.09), _m('#E07A2A', spec=0.9, shin=60)))
    def spoon():
        handle = geo.xform(geo.cylinder(0.008, 0.24, 8), chain(T(0, 0.04, 0.005), Rx(-1.2)))
        return geo.merge(geo.ellipsoid(0.035, 0.05, 0.012, 14, 8), handle)
    items.append((lib.mesh('pv_spoon', spoon), M @ chain(T(0.06, -0.02, 0.095), Rz(0.6)), _m('#C8CCD2', spec=1.0)))
    return items


# --------------------------------------------------------------------------- outside
def cart(lib, M, t=0.0, roll=0.0):
    """A two-wheeled hand cart, bed top at 0.62, pull handles towards +X. roll: wheel turn (radians)."""
    M = np.asarray(M)
    wood = dict(tex=lib.tex('planks', base='#9A683E', boards=4), wsc=0.7, tint=(1, 1, 1), edges=1.0)
    items = [(lib.mesh('pv_cart_bed', lambda: geo.box(1.9, 1.7, 0.1, center=(0, 0, 0.57))), M, wood)]
    for sy in (-1, 1):
        items.append((lib.mesh('pv_cart_side', lambda: geo.box(1.9, 0.06, 0.18, center=(0, 0, 0.71))),
                      M @ T(0, sy * 0.82, 0), wood))
        W = M @ chain(T(0, sy * 0.95, 0.48), Rz(0), Rx(math.pi / 2), Rz(roll))
        items.append((lib.mesh('pv_wheel', lambda: geo.torus(0.42, 0.05, 32, 10)), W, _m('#6A4428')))
        items.append((lib.mesh('pv_wheel_hub', lambda: geo.cylinder(0.08, 0.14, 14, z0=-0.07)), W, _m('#3A3030')))
        for k in range(6):
            items.append((lib.mesh('pv_spoke', lambda: geo.box(0.8, 0.04, 0.04)), W @ Rz(k * math.pi / 6), _m('#6A4428')))
        items.append((lib.mesh('pv_handle', lambda: geo.box(1.4, 0.06, 0.06, center=(0.7, 0, 0))),
                      M @ chain(T(0.95, sy * 0.55, 0.62), Ry(0.35)), wood))
    items.append((lib.mesh('pv_handle_bar', lambda: geo.box(0.06, 1.16, 0.06)), M @ T(2.2, 0, 0.18), wood))
    items.append((lib.mesh('pv_axle', lambda: geo.box(0.08, 1.9, 0.08)), M @ T(0, 0, 0.48), _m('#3A3030')))
    return items


HILL = (24.0, -46.0)       # the hill outside the walls (the castle runs along X at y 0, the field is at -Y)
HILL_H = 3.2


def hill_z(x, y):
    d2 = ((x - HILL[0]) ** 2 + (y - HILL[1]) ** 2) / 11.0 ** 2
    return HILL_H * math.exp(-d2 * 1.6)


RUN_PATH = ((HILL[0] - 10.0, HILL[1] + 9.0), (HILL[0] - 16.0, HILL[1] + 17.0))   # his night run toward the gates


def _seg_dist(p, a, b):
    ax, ay = a
    dx, dy = b[0] - ax, b[1] - ay
    u = min(1.0, max(0.0, ((p[0] - ax) * dx + (p[1] - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(p[0] - ax - u * dx, p[1] - ay - u * dy)


def hill(lib, night=False):
    """A round grassy hill with a few trees, a tent, a ring of stones for a fire and a bedroll on top."""
    items = []

    def build():
        n = 72
        xs = np.linspace(-34, 34, n)
        P = np.zeros((n, n, 3))
        for i, yy in enumerate(xs):
            for j, xx in enumerate(xs):
                P[i, j] = (HILL[0] + xx, HILL[1] + yy, hill_z(HILL[0] + xx, HILL[1] + yy) - 0.02)
        N = np.zeros_like(P)
        N[..., 2] = 1
        U = P[..., :2] - P[0, 0, :2]
        m = geo.grid_surface(P, N, U)
        return geo.recompute_normals(m)
    hm = lib.mesh('pv_hill', build)
    items.append((hm, np.eye(4), dict(tex=lib.tex('grass'), wsc=0.25, tint=(1, 1, 1), edges=1.0)))
    import props3d as P3
    rng = np.random.default_rng(4)
    for k in range(9):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(9.0, 16.0)
        x, y = HILL[0] + r * math.cos(a), HILL[1] + r * math.sin(a)
        if y > HILL[1] + 6 and abs(x - HILL[0]) < 8:
            continue
        s = rng.uniform(1.0, 1.4)
        if _seg_dist((x, y), *RUN_PATH) < 4.5:      # keep the night run down the hill clear of trees
            continue
        items += P3.tree(lib, T(x, y, hill_z(x, y) - 0.1), s=s, seed=k)
    top = (HILL[0], HILL[1], HILL_H)
    items += tent(lib, chain(T(top[0] + 1.9, top[1] + 1.2, top[2] - 0.08), Rz(-0.5)))
    items += fire_ring(lib, T(top[0] - 0.6, top[1] - 1.0, top[2] - 0.02))
    items.append((lib.mesh('pv_bedroll', lambda: geo.capsule((-0.85, 0, 0.1), (0.85, 0, 0.1), 0.13, 14)),
                  T(top[0] - 1.8, top[1] - 0.2, top[2] - 0.05), _m('#5A6E8A')))
    return items


def tent(lib, M, w=1.8, d=2.2, h=1.5):
    def build():
        P = [(-w / 2, -d / 2, 0), (w / 2, -d / 2, 0), (0, -d / 2, h), (-w / 2, d / 2, 0), (w / 2, d / 2, 0),
             (0, d / 2, h)]
        tris = [(0, 2, 5), (0, 5, 3), (1, 4, 5), (1, 5, 2), (0, 1, 2), (3, 5, 4)]
        pos, nrm, uv, idx = [], [], [], []
        for a, b, c in tris:
            pa, pb, pc = (np.array(P[i], float) for i in (a, b, c))
            n = np.cross(pb - pa, pc - pa)
            n /= np.linalg.norm(n)
            for p in (pa, pb, pc):
                pos.append(p)
                nrm.append(n)
                uv.append((p[0] + p[1], p[2]))
            idx.append((len(pos) - 3, len(pos) - 2, len(pos) - 1))
        return geo.mesh(np.array(pos), np.array(nrm), np.array(uv), np.array(idx))
    return [(lib.mesh(f'pv_tent:{w}:{d}:{h}', build), np.asarray(M),
             dict(tex=lib.tex('stripes', a='#D8C8A0', b='#C2AE84', n=8, vertical=True), tint=(1, 1, 1), edges=1.0))]


def fire_ring(lib, M, lit=True):
    M = np.asarray(M)
    items = []
    for k in range(9):
        a = k * 2 * math.pi / 9
        items.append((lib.mesh('pv_fire_stone', lambda: geo.ellipsoid(0.1, 0.08, 0.06, 12, 8)),
                      M @ T(0.35 * math.cos(a), 0.35 * math.sin(a), 0.04), _m('#7A7068')))
    for k in range(3):
        items.append((lib.mesh('pv_log', lambda: geo.capsule((-0.25, 0, 0), (0.25, 0, 0), 0.045, 8)),
                      M @ chain(T(0, 0, 0.08), Rz(k * math.pi / 3), Ry(-0.25)), _m('#5A3A22')))
    if lit:
        items.append((lib.mesh('pv_embers', lambda: geo.disc(0.2, 16)), M @ T(0, 0, 0.06),
                      _m('#FF7A2A', unlit=True, emit=(2.6, 1.0, 0.3), edges=0.0)))
    return items


def rubble(lib, seed=5, x0=-20.0, x1=20.0, y=0.0):
    """The castle after the quake, seen from far away: broken stumps of wall and tower and heaps of fallen stone
    along the line the wall stood on (X, at y)."""
    rng = np.random.default_rng(seed)
    st = dict(tex=lib.tex('stones', base='#A89275', mortar='#5A4A3A', rows=6, cols=3, var=0.13), wsc=0.36,
              tint=(1, 1, 1), edges=1.0)
    items = []
    x = x0
    while x < x1:
        w = rng.uniform(2.0, 4.0)
        h = rng.uniform(0.8, 3.2) if rng.random() < 0.55 else rng.uniform(0.2, 0.6)
        m = lib.mesh(f'pv_stump:{seed}:{x:.2f}', lambda w=w, h=h: _jagged_box(w, 3.2, h, rng_seed=int(w * 100)))
        items.append((m, chain(T(x + w / 2, y, 0), Rz(rng.uniform(-0.08, 0.08))), st))
        x += w + rng.uniform(0.2, 1.2)
    blk = lib.mesh('pv_rubble_block', lambda: geo.rbox(0.7, 0.55, 0.45, r=0.06))
    for k in range(140):
        bx = rng.uniform(x0, x1)
        by = y + rng.normal(0, 2.6)
        items.append((blk, chain(T(bx, by, rng.uniform(0.1, 0.5)), Rz(rng.uniform(0, 6.3)), Rx(rng.uniform(-0.5, 0.5)),
                                 S(rng.uniform(0.6, 1.6))), st))
    for tx in (-15.0, 15.0):
        m = lib.mesh(f'pv_tower_stump:{tx}', lambda tx=tx: _jagged_tower(2.7, rng_seed=int(abs(tx))))
        items.append((m, T(tx, y, 0), st))
    return items


def _jagged_box(w, d, h, rng_seed=0):
    rng = np.random.default_rng(rng_seed)
    n = 9
    xs = np.linspace(-w / 2, w / 2, n)
    top = h + rng.uniform(-0.45, 0.35, n) * min(1.0, h)
    pos = []
    for i in range(n - 1):
        x0_, x1_ = xs[i], xs[i + 1]
        hz = max(0.05, (top[i] + top[i + 1]) / 2)
        pos.append(geo.box(x1_ - x0_, d, hz, center=((x0_ + x1_) / 2, 0, hz / 2)))
    return geo.merge(*pos)


def _jagged_tower(r, rng_seed=0):
    rng = np.random.default_rng(rng_seed)
    parts = [geo.cylinder(r, 2.2, 32)]
    for k in range(10):
        a = k * 2 * math.pi / 10
        h = rng.uniform(0.3, 2.4)
        parts.append(geo.box(1.4, 0.7, h, center=((r - 0.35) * math.cos(a), (r - 0.35) * math.sin(a), 2.2 + h / 2)))
    return geo.merge(*parts)


def portcullis(lib, M, w=3.2, h=4.3, down=1.0):
    """Iron bars filling the gate arch (lowered by down 0..1)."""
    M = np.asarray(M) @ T(0, 0, h * (1 - down))
    items = []
    bar = lib.mesh(f'pv_pc_bar:{h}', lambda: geo.box(0.07, 0.07, h, center=(0, 0, h / 2)))
    for k in range(9):
        x = -w / 2 + 0.2 + k * (w - 0.4) / 8
        items.append((bar, M @ T(x, 0, 0), _m('#2E2C30', spec=0.6)))
    hb = lib.mesh(f'pv_pc_hbar:{w}', lambda: geo.box(w, 0.08, 0.08))
    for z in np.linspace(0.6, h - 0.4, 5):
        items.append((hb, M @ T(0, 0.02, z), _m('#2E2C30', spec=0.6)))
    return items


# --------------------------------------------------------------------------- under the ground
EARTH = (800.0, 0.0)       # the cut-away block's front-top centre


def earth_block(lib, t=0.0, glow=1.0):
    """The ground cut away: a block 14 m wide and 7 m deep, in coloured layers, with grass on top, a little castle
    standing on it and a bright crack running up from a glowing pocket right under the castle."""
    ex, ey = EARTH
    items = []
    layers = [('#5E9A3A', 0.35), ('#8A5A36', 1.1), ('#A8743E', 1.3), ('#7A4A2E', 1.2), ('#9C5A34', 1.4),
              ('#5E3A28', 1.6)]
    z = 0.0
    for k, (col, th) in enumerate(layers):
        m = lib.mesh(f'pv_layer{k}', lambda th=th: geo.box(14.0, 6.0, th, center=(0, 0, -th / 2)))
        items.append((m, T(ex, ey + 3.0, z), _m(col)))
        z -= th
    base = z
    # the hot pocket and the crack up to the castle
    items.append((lib.mesh('pv_magma', lambda: geo.ellipsoid(2.6, 1.6, 0.9, 32, 18)), T(ex, ey + 1.0, base + 0.6),
                  _m('#FF6A1A', unlit=True, emit=(3.0 * glow, 1.0 * glow, 0.2 * glow), edges=0.0)))
    rng = np.random.default_rng(9)
    pts = [(ex, ey - 0.02, base + 1.2)]
    zz = base + 1.2
    while zz < -0.5:
        zz += rng.uniform(0.35, 0.6)
        pts.append((ex + rng.uniform(-0.45, 0.45), ey - 0.02, min(zz, -0.4)))
    crack = lib.mesh('pv_crack', lambda: geo.tube(np.array(pts), 0.07, 8))
    items.append((crack, np.eye(4), _m('#FFD24A', unlit=True, emit=(3.2 * glow, 2.2 * glow, 0.6 * glow), edges=0.0)))
    # the castle on top, small
    st = dict(tex=lib.tex('stones', base='#B8A486', mortar='#6E604E', rows=6, cols=3, var=0.12), wsc=0.9,
              tint=(1, 1, 1), edges=1.0)
    items.append((lib.mesh('pv_mini_wall', lambda: geo.box(5.0, 0.5, 1.2, center=(0, 0, 0.6))), T(ex, ey + 1.6, 0), st))
    for sx in (-1, 1):
        items.append((lib.mesh('pv_mini_tower', lambda: geo.cylinder(0.55, 2.2, 24)), T(ex + sx * 2.6, ey + 1.6, 0), st))
        items.append((lib.mesh('pv_mini_roof', lambda: geo.cylinder(0.7, 1.0, 24, r2=0.0)),
                      T(ex + sx * 2.6, ey + 1.6, 2.2), _m('#3A5AA8')))
    items.append((lib.mesh('pv_mini_keep', lambda: geo.box(1.8, 1.4, 2.0, center=(0, 0, 1.0))), T(ex, ey + 2.6, 0), st))
    items.append((lib.mesh('pv_mini_keep_roof', lambda: geo.cylinder(1.1, 1.2, 4, r2=0.0)),
                  chain(T(ex, ey + 2.6, 2.0), Rz(math.pi / 4)), _m('#3A5AA8')))
    return items, base
