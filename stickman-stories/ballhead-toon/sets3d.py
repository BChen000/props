"""sets3d: whole environments for the 3D ball-head Shorts. Each returns (items, info): static toon3d items and a dict
with the lighting preset name and named spots (where people and props go). Build once per scene and reuse the items
every frame; they never change.

  maple_street(lib)   a sunny suburban street: lawns, sidewalks, a two-lane road, houses both sides, trees, fences,
                      lamp posts, mailboxes. The camera looks up the street along +Y from our sidewalk (y = 0).
  bedroom(lib)        a kid's bedroom: wallpaper, wooden floor, bed, window, table (for the piggy bank)
  grocery(lib)        a supermarket aisle: tiled floor, shelves of goods, a produce stand of lemons, ceiling lights
  railroad(lib)       a desert rail line in a red canyon (the railroad reference Short)
  office(lib)         an open-plan office: blue carpet, cubicles, desks, ceiling tiles, windows to a city
"""
import math

import numpy as np

import geo
import props3d as P
from geo import T, S, Rx, Rz, chain, hexrgb


def _ground(lib, key, w, d, center, texname, wsc, z=0.0, **tk):
    m = lib.mesh(f'gplane:{key}', lambda: geo.plane(w, d, 1, 1, center=(center[0], center[1], z)))
    return (m, np.eye(4), dict(tex=lib.tex(texname, **tk), wsc=wsc, tint=(1, 1, 1), edges=0.0))


def _strip(lib, key, w, d, h, center, col, **kw):
    m = lib.mesh(f'strip:{key}', lambda: geo.box(w, d, h, center=center))
    d_ = dict(tint=hexrgb(col), edges=1.0)
    d_.update(kw)
    return (m, np.eye(4), d_)


def maple_street(lib, seed=1, kevin_side=True):
    items = []
    L = 80.0
    # lawns, sidewalks, curbs, the road and its markings
    items.append(_ground(lib, 'lawn_near', L, 34, (0, -18.5), 'grass', 0.25, base='#4E9A32', light='#90CC4A',
                         dark='#2E6A1E'))
    items.append(_ground(lib, 'lawn_far', L, 30, (0, 26.0), 'grass', 0.25, base='#4E9A32', light='#90CC4A',
                         dark='#2E6A1E'))
    walk = lib.tex('sidewalk', base='#D8D2C6', tiles=2)
    for key, cy in (('walk_near', 0.0), ('walk_far', 9.8)):
        m = lib.mesh(f'slab:{key}', lambda cy=cy: geo.box(L, 3.0, 0.12, center=(0, cy, 0.06)))
        items.append((m, np.eye(4), dict(tex=walk, wsc=0.6, tint=(1, 1, 1), edges=1.0)))
    for key, cy in (('curb_near', 1.55), ('curb_far', 8.25)):
        items.append(_strip(lib, key, L, 0.18, 0.16, (0, cy, 0.08), '#B8B4AA'))
    items.append(_ground(lib, 'road', L, 6.6, (0, 4.9), 'asphalt', 0.3, z=0.005, base='#55585E'))
    dash = lib.mesh('dash', lambda: geo.box(1.0, 0.1, 0.012))
    for x in np.arange(-L / 2, L / 2, 1.0):
        items.append((dash, chain(T(x, 4.84, 0.01), S(0.98, 1, 1)), dict(tint=hexrgb('#F2C230'), edges=0.0)))
        items.append((dash, chain(T(x, 4.98, 0.01), S(0.98, 1, 1)), dict(tint=hexrgb('#F2C230'), edges=0.0)))
    # houses across the street and behind us
    rng = np.random.default_rng(seed)
    walls = ['#E8D8B0', '#D8E4EE', '#F0D0C0', '#E4EEDC', '#F2E2C8', '#D8D0E8']
    roofs = ['#8A4A3A', '#4A5A7A', '#7A3A3A', '#5A6A4A', '#6A4A3A', '#4A4A5A']
    doors = ['#4E7AA0', '#B8443A', '#3E8A5E', '#8A5A34', '#2E4A7A', '#C89A3A']
    for side, yy, rot in ((1, 18.0, 0.0), (-1, -14.0, math.pi)):
        x = -30.0
        k = 0
        while x < 30:
            w = rng.uniform(6.5, 8.5)
            i = int(rng.integers(len(walls)))
            items += P.house(lib, chain(T(x + w / 2, yy, 0), Rz(rot)), w=w - 1.2, d=6.0, h=rng.uniform(2.8, 3.4),
                             wall=walls[i], roof=roofs[i], door=doors[(i + k) % len(doors)])
            if rng.random() < 0.8:
                items += P.tree(lib, chain(T(x + w - 0.3, yy - side * 4.2, 0), Rz(rng.uniform(0, 6))),
                                s=rng.uniform(0.95, 1.25), seed=int(rng.integers(100)))
            items += P.bush(lib, T(x + w / 2 - 1.8, yy - side * 3.3, 0), seed=int(rng.integers(100)))
            items += P.fence(lib, chain(T(x + w / 2, yy - side * 6.4, 0), Rz(rot)), n=int(w / 0.26), gap=0.26)
            x += w
            k += 1
    for x in (-14, 0.0, 14):
        items += P.lamp_post(lib, T(x + 3.5, 1.2, 0.12))
        items += P.lamp_post(lib, T(x - 3.5, 8.6, 0.12))
    items += P.mailbox(lib, T(-4.2, -2.0, 0.0))
    items += P.hydrant(lib, T(5.6, 1.1, 0.12))
    info = dict(light='sunny', walk_z=0.12, stand_near=(0.0, 0.0), stand_far=(0.0, 9.6), road_y=4.9)
    return items, info


def bedroom(lib):
    items = []
    floor = lib.mesh('br_floor', lambda: geo.plane(6, 6, 1, 1, center=(0, 1.0, 0)))
    items.append((floor, np.eye(4), dict(tex=lib.tex('planks', base='#B88A5A', boards=8, seed=31), wsc=0.7,
                                         tint=(1, 1, 1), edges=0.0)))
    wp = lib.tex('wallpaper', base='#8FC4E0', stripe='#7EB4D2', n=10)
    for key, M in (('br_back', chain(T(0, 3.0, 1.5), Rx(math.pi / 2))), ('br_left', chain(T(-3.0, 1.0, 1.5),
                                                                                         Rz(math.pi / 2),
                                                                                         Rx(math.pi / 2))),
                   ('br_right', chain(T(3.0, 1.0, 1.5), Rz(-math.pi / 2), Rx(math.pi / 2)))):
        m = lib.mesh(f'wall6x3:{key}', lambda: geo.plane(6, 3, 1, 1, uv_m=True))
        items.append((m, M, dict(tex=wp, uvx=(0, 0, 0.5, 0.5), tint=(1, 1, 1), edges=1.0)))
    base = lib.mesh('br_baseboard', lambda: geo.box(6, 0.04, 0.14, center=(0, 2.97, 0.07)))
    items.append((base, np.eye(4), dict(tint=hexrgb('#F4F4F0'), edges=1.0)))
    items += P.bed(lib, chain(T(1.8, 1.5, 0), Rz(0)))
    items += P.window(lib, T(-0.8, 2.96, 1.55))
    items += P.table(lib, T(-0.2, 1.0, 0), w=1.0, d=0.6, h=0.5, col='#C89A64')
    rug = lib.mesh('rug', lambda: geo.disc(1.0, 40, z=0.006))
    items.append((rug, chain(T(-0.2, 0.6, 0), S(1.3, 0.9, 1)), dict(tint=hexrgb('#E8504A'), edges=0.0)))
    poster = lib.mesh('poster', lambda: geo.quad(0.6, 0.8))
    items.append((poster, T(1.0, 2.97, 1.8), dict(tint=hexrgb('#F2C230'), edges=1.0)))
    info = dict(light='warm_room', table=(-0.2, 1.0, 0.5))
    return items, info


def grocery(lib, empty_lemons=False):
    items = []
    floor = lib.mesh('gs_floor', lambda: geo.plane(16, 20, 1, 1, center=(0, 5, 0)))
    items.append((floor, np.eye(4), dict(tex=lib.tex('tiles', a='#EEEEEA', b='#DCDCD6', n=4, checker=True), wsc=0.6,
                                         tint=(1, 1, 1), edges=0.0)))
    ceil = lib.mesh('gs_ceil', lambda: geo.xform(geo.plane(16, 20, 1, 1, center=(0, 5, 0)), T(0, 0, 3.4)))
    items.append((ceil, np.eye(4), dict(tex=lib.tex('ceiling'), wsc=0.5, tint=(1, 1, 1), edges=0.0)))
    for key, M in (('gs_back', chain(T(0, 12, 1.7), Rx(math.pi / 2))),
                   ('gs_front', chain(T(0, -5, 1.7), Rx(-math.pi / 2))),
                   ('gs_left', chain(T(-8, 3.5, 1.7), Rz(-math.pi / 2), Rx(math.pi / 2))),
                   ('gs_right', chain(T(8, 3.5, 1.7), Rz(math.pi / 2), Rx(math.pi / 2)))):
        m = lib.mesh(f'gs_wall:{key}', lambda: geo.plane(20, 3.4, 1, 1))
        items.append((m, M, dict(tint=hexrgb('#E8E2D4'), edges=0.0)))
    stripe = lib.mesh('gs_stripe', lambda: geo.box(16, 0.02, 0.25, center=(0, 11.98, 2.6)))
    items.append((stripe, np.eye(4), dict(tint=hexrgb('#3E9A5A'), edges=0.0)))
    light = lib.mesh('gs_lightpanel', lambda: geo.box(0.6, 1.6, 0.05))
    for x in (-3, 0, 3):
        for y in (0, 4, 8):
            items.append((light, T(x, y, 3.36), dict(tint=(1, 1, 1), unlit=True, emit=(2.2, 2.2, 2.1), edges=0.0)))
    for x in (-3.2, 3.2):
        for y in (2.0, 6.5):
            items += P.shelf_unit(lib, chain(T(x, y, 0), Rz(math.pi / 2 if x < 0 else -math.pi / 2)), w=4.0,
                                  seed=int(abs(x * 10 + y)))
    # the produce stand: crates of lemons on a tilted table
    items += P.table(lib, T(0, 4.0, 0), w=2.4, d=1.0, h=0.8, col='#7A5A3A', top='#A8744A')
    for i, x in enumerate((-0.8, 0.0, 0.8)):
        items += P.crate(lib, T(x, 4.0, 0.8), w=0.75, d=0.85, h=0.22, lemons=0 if empty_lemons else 34, seed=40 + i)
    items += P.sign(lib, T(0, 4.6, 1.65), 'LEMONS', w=1.0, h=0.32, bg='#F2C230', post=False, size=170)
    info = dict(light='store', produce=(0, 4.0, 0.8))
    return items, info


def railroad(lib):
    items = []
    items.append(_ground(lib, 'desert', 120, 120, (0, 30), 'sand', 0.15, base='#D8874E'))
    bed = lib.mesh('rr_bed', lambda: geo.extrude([(-1.6, 0), (1.6, 0), (1.1, 0.22), (-1.1, 0.22)], 100))
    items.append((bed, chain(T(0, -10, 0), Rz(0)), dict(tex=lib.tex('gravel', palette='desert'), wsc=0.5,
                                                         tint=(1, 1, 1), edges=0.0)))
    tie = lib.mesh('rr_tie', lambda: geo.box(2.4, 0.22, 0.14))
    for y in np.arange(-10, 90, 0.62):
        items.append((tie, T(0, y, 0.25), dict(tex=lib.tex('planks', base='#8A7A6A', boards=2, seed=44), wsc=1.0,
                                               tint=(1, 1, 1), edges=1.0)))
    rail = lib.mesh('rr_rail', lambda: geo.extrude([(-0.035, 0), (0.035, 0), (0.035, 0.02), (0.012, 0.03),
                                                    (0.012, 0.1), (0.04, 0.11), (0.04, 0.15), (-0.04, 0.15),
                                                    (-0.04, 0.11), (-0.012, 0.1), (-0.012, 0.03), (-0.035, 0.02)],
                                                   100))
    for x in (-0.72, 0.72):
        items.append((rail, T(x, -10, 0.31), dict(tint=hexrgb('#9A8E86'), spec=0.8, shin=40, edges=1.0)))
    wall = lib.mesh('rr_wall', lambda: geo.xform(geo.plane(120, 30, 1, 1), chain(T(0, 0, 15), Rx(math.pi / 2))))
    items.append((wall, chain(T(5.5, 30, 0), Rz(-math.pi / 2)), dict(tex=lib.tex('strata'), wsc=0.08,
                                                                       tint=(1, 1, 1), edges=0.0)))
    info = dict(light='desert')
    return items, info


def office(lib):
    items = []
    floor = lib.mesh('of_floor', lambda: geo.plane(20, 20, 1, 1, center=(0, 4, 0)))
    items.append((floor, np.eye(4), dict(tex=lib.tex('carpet', base='#2A52C0', pattern='squares'), wsc=0.5,
                                         tint=(1, 1, 1), edges=0.0)))
    ceil = lib.mesh('of_ceil', lambda: geo.xform(geo.plane(20, 20, 1, 1, center=(0, 4, 0)), T(0, 0, 3.0)))
    items.append((ceil, np.eye(4), dict(tex=lib.tex('ceiling'), wsc=0.5, tint=(1, 1, 1), edges=0.0)))
    for x in (-2.6, 0.0, 2.6):
        for y in (1.5, 4.5):
            items += P.desk(lib, T(x, y, 0), w=1.6)
            items += P.chair(lib, T(x, y - 0.6, 0), col='#3A3E48')
            scr = lib.mesh('monitor', lambda: geo.rbox(0.55, 0.05, 0.35, 0.02))
            items.append((scr, T(x - 0.2, y + 0.15, 0.98), dict(tint=hexrgb('#1E2228'), edges=1.0)))
    for x in (-3, 0, 3):
        for y in (0, 4, 8):
            items.append((lib.mesh('of_light', lambda: geo.box(0.6, 1.2, 0.04)), T(x, y, 2.98),
                          dict(tint=(1, 1, 1), unlit=True, emit=(2.0, 2.0, 2.0), edges=0.0)))
    wall = lib.tex('blocks', base='#E8EEF0', mortar='#C8D0D4')
    for key, M in (('of_back', chain(T(0, 9, 1.5), Rx(math.pi / 2))), ('of_front', chain(T(0, -4, 1.5), Rx(-math.pi / 2))),
                   ('of_left', chain(T(-6, 2.5, 1.5), Rz(-math.pi / 2), Rx(math.pi / 2))),
                   ('of_right', chain(T(6, 2.5, 1.5), Rz(math.pi / 2), Rx(math.pi / 2)))):
        m = lib.mesh(f'of_wall:{key}', lambda: geo.plane(20, 3.0, 1, 1))
        items.append((m, M, dict(tex=wall, uvx=(0, 0, 0.5, 0.5), tint=(1, 1, 1), edges=0.0)))
    win = lib.mesh('of_window', lambda: geo.box(10, 0.05, 1.4))
    items.append((win, T(0, 8.96, 1.6), dict(tint=hexrgb('#7AB8E8'), unlit=True, emit=(0.0, 0.0, 0.0), edges=1.0)))
    for x in np.arange(-5, 5.1, 1.25):
        items.append((lib.mesh('of_mullion', lambda: geo.box(0.06, 0.08, 1.45)), T(x, 8.92, 1.6),
                      dict(tint=hexrgb('#3A4048'), edges=1.0)))
    info = dict(light='office')
    return items, info
