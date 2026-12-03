"""props3d: set pieces and hand props for the 3D ball-head Shorts. Each returns a list of toon3d items placed by M
(a 4x4 matrix; Z up, the front faces -Y). Meshes are built once per process and cached in the Lib.

  Market:   stand (lemonade stall with awning, sign and price), neon_sign, crate, lemon, lemons_pile, pitcher, cup,
            jar, coin, coins, cash_stack, piggy (breaks with broken=), crown, price_tag, shopping_cart, shelf_unit
  Street:   house, tree, bush, fence, lamp_post, street_sign, mailbox, hydrant, car, bench
  Indoors:  table, chair, desk, bed, door, window, wall_clock, poster, rug, shelf, lamp, plant, box
  General:  sign (any text), flag, barrel, rock, toolbox, umbrella, tumbleweed
Colours are '#RRGGBB'. Wood, metal and fabric get toon shading; the screen-space ink pass draws their edges.
"""
import math

import numpy as np

import geo
from geo import T, S, Rx, Ry, Rz, chain, hexrgb

INK_PROP = 0.006


def _m(tint, **kw):
    d = dict(tint=hexrgb(tint), edges=1.0)
    d.update(kw)
    return d


def _mk(lib, key, builder):
    return lib.mesh(key, builder)


# ---------------------------------------------------------------- food and money
def lemon_mesh():
    prof = [(0, 0.5), (0.05, 0.48), (0.22, 0.38), (0.34, 0.2), (0.38, 0.0), (0.34, -0.2), (0.22, -0.38), (0.05, -0.48),
            (0, -0.5)]
    m = geo.lathe(prof, n=24)
    return geo.xform(m, Ry(math.pi / 2))


def lemon(lib, M, s=1.0, ripe='#F6D33A'):
    k = _mk(lib, 'lemon', lemon_mesh)
    return [(k, M @ S(0.085 * s), _m(ripe, ink=INK_PROP * 0.8, spec=0.35, shin=30, ramp=(-0.3, 0.5)))]


def lemons_pile(lib, M, n=40, w=0.5, d=0.3, h=0.18, seed=1):
    rng = np.random.default_rng(seed)
    out = []
    for i in range(n):
        x, y = rng.uniform(-w / 2, w / 2), rng.uniform(-d / 2, d / 2)
        z = h * (1 - (2 * x / w) ** 2) * (1 - (2 * y / d) ** 2) * rng.uniform(0.6, 1.0)
        out += lemon(lib, M @ chain(T(x, y, z + 0.035), Rz(rng.uniform(0, 6.3)), Rx(rng.uniform(-0.4, 0.4))))
    return out


def coin_mesh():
    return geo.cylinder(1.0, 0.16, 32, z0=-0.08)


def coin(lib, M, r=0.03):
    k = _mk(lib, 'coin', coin_mesh)
    return [(k, M @ S(r), _m('#F2C230', spec=0.9, shin=50, ink=INK_PROP * 0.5))]


def coins(lib, M, n=12, spread=0.25, seed=2):
    rng = np.random.default_rng(seed)
    out = []
    for i in range(n):
        out += coin(lib, M @ chain(T(rng.normal(0, spread / 2), rng.normal(0, spread / 3), 0.006 + i * 0.002),
                                   Rx(rng.uniform(-0.2, 0.2))))
    return out


def cash_stack(lib, M, n=5):
    k = _mk(lib, 'cash', lambda: geo.rbox(0.16, 0.07, 0.02, 0.004))
    out = []
    for i in range(n):
        out.append((k, M @ chain(T(0, 0, 0.01 + i * 0.021), Rz(0.05 * math.sin(i * 3.1))),
                    _m('#6ABE5A', ink=INK_PROP * 0.5)))
    band = _mk(lib, 'cashband', lambda: geo.rbox(0.03, 0.074, n * 0.021 + 0.004, 0.003))
    out.append((band, M @ T(0, 0, n * 0.0105 + 0.002), _m('#F4F0E0')))
    return out


def cup(lib, M, s=1.0, col='#F4F4F0', fill='#F6E27A', straw='#E8505A'):
    body = _mk(lib, 'cup', lambda: geo.cylinder(0.04, 0.11, 24, z0=0.0, r2=0.05))
    juice = _mk(lib, 'cupjuice', lambda: geo.disc(0.047, 24, z=0.095))
    stw = _mk(lib, 'straw', lambda: geo.tube([(0, 0, 0.05), (0.01, 0, 0.16), (0.03, 0, 0.18)], 0.005, n=6))
    return [(body, M @ S(s), _m(col, ink=INK_PROP * 0.6)), (juice, M @ S(s), _m(fill)),
            (stw, M @ S(s), _m(straw))]


def pitcher(lib, M, fill='#F6E27A'):
    """A pitcher of lemonade (no glass shell: toon3d has no transparency, so the juice is the pitcher)."""
    juice = _mk(lib, 'pitcherjuice', lambda: geo.cylinder(0.07, 0.15, 28, z0=0.005, r2=0.064))
    handle = _mk(lib, 'pitcherhandle', lambda: geo.tube([(0.07, 0, 0.17), (0.12, 0, 0.15), (0.12, 0, 0.06),
                                                         (0.07, 0, 0.04)], 0.009, n=8))
    return [(juice, M, _m(fill, ink=INK_PROP * 0.6, spec=0.5)), (handle, M, _m('#DDEFF4'))]


def jar(lib, M, fill=0.4, coins_col='#F2C230'):
    g = _mk(lib, 'jar', lambda: geo.lathe([(0, 0.2), (0.05, 0.2), (0.055, 0.17), (0.075, 0.15), (0.08, 0.02),
                                           (0.07, 0.0), (0, 0.0)], n=28))
    lid = _mk(lib, 'jarlid', lambda: geo.cylinder(0.058, 0.03, 24, z0=0.195))
    out = [(g, M, _m('#CFE8EE', spec=0.8, shin=60, ink=INK_PROP * 0.7, sh_amt=0.3)), (lid, M, _m('#C8343A'))]
    if fill > 0:
        f = _mk(lib, 'jarfill', lambda: geo.cylinder(0.072, 1.0, 24, z0=0.0))
        out.append((f, M @ chain(T(0, 0, 0.012), S(1, 1, 0.15 * fill)), _m(coins_col, spec=0.6)))
    return out


def crown(lib, M, s=1.0):
    out = []
    for k, (m, c, ex) in enumerate(lib.hat('crown', '#F2C230', None)):
        mm = _m(c, ink=INK_PROP, **ex)
        out.append((m, M @ S(0.25 * s), mm))
    return out


def piggy(lib, M, broken=0.0, col='#F4A0B4', seed=3):
    """A pink piggy bank (0.3 m long). broken in 0..1 blows it apart into shards and coins."""
    body = _mk(lib, 'pig_body', lambda: geo.ellipsoid(0.15, 0.11, 0.1, 32, 20))
    snout = _mk(lib, 'pig_snout', lambda: geo.xform(geo.cylinder(0.04, 0.03, 20, z0=0), Rx(math.pi / 2)))
    leg = _mk(lib, 'pig_leg', lambda: geo.cylinder(0.022, 0.06, 12, z0=0))
    ear = _mk(lib, 'pig_ear', lambda: geo.cylinder(0.03, 0.015, 3, z0=0, r2=0.0))
    eye = _mk(lib, 'pig_eye', lambda: geo.sphere(0.012, 10, 8))
    slot = _mk(lib, 'pig_slot', lambda: geo.box(0.06, 0.012, 0.006))
    mat = _m(col, ink=INK_PROP * 1.2, spec=0.4, shin=30, ramp=(-0.3, 0.5))
    out = []
    if broken <= 0:
        out += [(body, M @ T(0, 0, 0.16), mat), (snout, M @ chain(T(0, -0.11, 0.17), Rx(math.pi)), mat),
                (slot, M @ T(0, 0, 0.26), _m('#4A2A30'))]
        for x in (-0.08, 0.08):
            for y in (-0.05, 0.05):
                out.append((leg, M @ T(x, y, 0.0), mat))
        for x in (-0.05, 0.05):
            out.append((ear, M @ chain(T(x, -0.05, 0.25), Rx(-0.5)), mat))
            out.append((eye, M @ T(x * 0.9, -0.1, 0.2), _m('#1C1614')))
    else:
        rng = np.random.default_rng(seed)
        shard = _mk(lib, 'pig_shard', lambda: geo.xform(geo.sphere(0.05, 6, 4), S(1, 0.4, 0.8)))
        for i in range(14):
            d = np.array([rng.normal(), rng.normal(), abs(rng.normal()) + 0.6])
            d /= np.linalg.norm(d)
            p = np.array([0, 0, 0.16]) + d * broken * rng.uniform(0.3, 0.8)
            p[2] = max(0.02, p[2] - 1.5 * broken ** 2 * 0.3)
            out.append((shard, M @ chain(T(*p), Rz(rng.uniform(0, 6)), Rx(broken * rng.uniform(-6, 6))), mat))
        for i in range(18):
            d = np.array([rng.normal(), rng.normal(), abs(rng.normal()) + 0.8])
            d /= np.linalg.norm(d)
            p = np.array([0, 0, 0.16]) + d * broken * rng.uniform(0.2, 0.7)
            p[2] = max(0.01, p[2] - 1.2 * broken ** 2 * 0.3)
            out += coin(lib, M @ chain(T(*p), Rx(broken * rng.uniform(-9, 9)), Ry(rng.uniform(0, 3))), 0.028)
    return out


def price_tag(lib, M, text='$2', col='#FFFFFF', ink='#C8343A', w=0.3):
    k = lib.text_tex(text, ink, '#1C1614', 220, stroke=0, w=400, h=260)
    board = _mk(lib, 'tagboard', lambda: geo.rbox(1.0, 0.04, 0.65, 0.04))
    q = _mk(lib, 'quad', lambda: geo.quad(1, 1))
    return [(board, M @ S(w, 1, w), _m(col, ink=INK_PROP)),
            (q, M @ chain(T(0, -0.025, 0), S(w * 0.95, 1, w * 0.62)), dict(tex=k, tmode=3, tint=(1, 1, 1), edges=0.0,
                                                                         recv=False))]


# ---------------------------------------------------------------- the lemonade stand
def stand(lib, M, awning=('#F2C230', '#FFFFFF'), sign='LEMONADE', price='50¢', wood='#C98A4E', w=1.3,
          sign_col='#FFF6D6', ink='#2A2420', post_col=None, big=1.0):
    """A wooden market stall: counter box, two posts, a striped scalloped awning, a hand-painted sign."""
    out = []
    w *= big
    hgt = 0.52 * big
    ptex = lib.tex('planks', base=wood, boards=5, vertical=True, seed=21)
    counter = _mk(lib, f'stand_counter:{w:.2f}', lambda: geo.box(w, 0.45, hgt))
    out.append((counter, M @ T(0, 0, hgt / 2), dict(tex=ptex, uvx=(0, 0, 1.2, 1.2), edges=1.0, tint=(1, 1, 1))))
    top = _mk(lib, f'stand_top:{w:.2f}', lambda: geo.rbox(w + 0.12, 0.55, 0.05, 0.015))
    out.append((top, M @ T(0, 0, hgt + 0.025), _m(post_col or '#8A5A34')))
    post = _mk(lib, 'stand_post', lambda: geo.box(0.07, 0.07, 1.0))
    ph = 1.75 * big
    for x in (-w / 2 + 0.04, w / 2 - 0.04):
        out.append((post, M @ chain(T(x, 0.18, hgt + ph / 2 - 0.4), S(1, 1, ph)), _m(post_col or '#8A5A34')))
    # awning: a sloped striped roof with a scalloped front edge
    atex = lib.tex('stripes', a=awning[0], b=awning[1], n=7, vertical=True)
    roof = _mk(lib, f'stand_roof:{w:.2f}', lambda: geo.box(w + 0.3, 0.75, 0.025))
    za = hgt + ph - 0.38
    out.append((roof, M @ chain(T(0, -0.02, za), Rx(-0.32)), dict(tex=atex, uvx=(0, 0, 1 / (w + 0.3) * 1.0, 1),
                                                                  edges=1.0, tint=(1, 1, 1), ink=0.0)))
    n_sc = 7
    sc = _mk(lib, 'scallop', lambda: geo.extrude([(math.cos(a), -math.sin(a)) for a in np.linspace(0, math.pi, 13)],
                                                  0.02))
    for i in range(n_sc):
        x = -(w + 0.3) / 2 + (i + 0.5) * (w + 0.3) / n_sc
        col = awning[i % 2]
        out.append((sc, M @ chain(T(x, -0.385, za - 0.115), S((w + 0.3) / n_sc / 2, 1, 0.1)), _m(col)))
    if sign:
        tk = lib.text_tex(sign, '#E8A21A', ink, 200, stroke=26)
        board = _mk(lib, f'signboard:{w:.2f}', lambda: geo.rbox(w * 0.9, 0.04, 0.28, 0.03))
        q = _mk(lib, 'quad', lambda: geo.quad(1, 1))
        out.append((board, M @ T(0, -0.245, hgt * 0.62), _m(sign_col, ink=INK_PROP)))
        out.append((q, M @ chain(T(0, -0.268, hgt * 0.62), S(w * 0.82, 1, 0.24)),
                    dict(tex=tk, tmode=3, tint=(1, 1, 1), edges=0.0)))
    if price:
        out += price_tag(lib, M @ chain(T(w / 2 - 0.12, -0.3, hgt + 0.16), Rx(-0.15)), price, w=0.22)
    return out


def neon_sign(lib, M, text='25¢', col=(1.0, 0.3, 0.6), on=1.0, w=0.8):
    """A glowing neon sign: emissive text on a dark backing board (blooms in post)."""
    k = lib.text_tex(text, '#FFFFFF', '#FFFFFF', 220, stroke=0)
    board = _mk(lib, 'neonboard', lambda: geo.rbox(1.0, 0.05, 0.5, 0.04))
    q = _mk(lib, 'quad', lambda: geo.quad(1, 1))
    e = 3.5 * on
    return [(board, M @ S(w, 1, w), _m('#1E1A2A', ink=INK_PROP)),
            (q, M @ chain(T(0, -0.03, 0), S(w * 0.9, 1, w * 0.45)),
             dict(tex=k, tmode=2, emit=(e, 0, 0), tint=(1, 1, 1), edges=0.0, unlit=False, recv=False)),
            ]


def crate(lib, M, w=0.5, d=0.35, h=0.3, wood='#B07A48', lemons=0, seed=4):
    ptex = lib.tex('planks', base=wood, boards=3, seed=22)
    k = _mk(lib, f'crate:{w}:{d}:{h}', lambda: geo.box(w, d, h))
    out = [(k, M @ T(0, 0, h / 2), dict(tex=ptex, uvx=(0, 0, 1.6, 1.6), edges=1.0, tint=(1, 1, 1)))]
    if lemons:
        out += lemons_pile(lib, M @ T(0, 0, h - 0.04), n=lemons, w=w * 0.9, d=d * 0.9, h=0.08, seed=seed)
    return out


def shopping_cart(lib, M, load=None, s=1.0):
    """A wire shopping cart (handle at 0.86 m; s=0.8 suits kids)."""
    out = []
    M = M @ S(s)
    wire = '#B8C0C8'
    basket = _mk(lib, 'cart_basket', lambda: geo.box(0.5, 0.8, 0.4))
    out.append((basket, M @ T(0, 0, 0.62), dict(tex=lib.tex('wire'), tmode=3, uvx=(0, 0, 6, 6), tint=hexrgb(wire),
                                                spec=0.7, edges=0.0, cast=True)))
    for x in (-0.22, 0.22):
        for y in (-0.33, 0.33):
            wh = _mk(lib, 'cart_wheel', lambda: geo.xform(geo.cylinder(0.05, 0.03, 16, z0=-0.015), Ry(math.pi / 2)))
            out.append((wh, M @ T(x, y, 0.05), _m('#2A2A30')))
            pole = _mk(lib, 'cart_leg', lambda: geo.tube([(0, 0, 0.05), (0, 0, 0.42)], 0.012, n=6))
            out.append((pole, M @ T(x, y, 0), _m(wire)))
    handle = _mk(lib, 'cart_handle', lambda: geo.tube([(-0.25, 0.45, 0.86), (0.25, 0.45, 0.86)], 0.018, n=8))
    out.append((handle, M, _m('#E8404A')))
    if load == 'lemons':
        out += lemons_pile(lib, M @ T(0, 0, 0.8), n=60, w=0.45, d=0.75, h=0.25, seed=9)
    return out


def shelf_unit(lib, M, w=2.0, h=1.8, d=0.45, rows=4, items='boxes', seed=5, empty=None, col='#E8E8EC'):
    rng = np.random.default_rng(seed)
    out = []
    side = _mk(lib, f'shelfside:{h}:{d}', lambda: geo.box(0.04, d, h))
    plank = _mk(lib, f'shelfplank:{w}:{d}', lambda: geo.box(w, d, 0.03))
    back = _mk(lib, f'shelfback:{w}:{h}', lambda: geo.box(w, 0.02, h))
    out += [(side, M @ T(-w / 2, 0, h / 2), _m(col)), (side, M @ T(w / 2, 0, h / 2), _m(col)),
            (back, M @ T(0, d / 2, h / 2), _m('#D8D8DE'))]
    pal = ['#E8404A', '#3A78D8', '#F2C230', '#4EB86A', '#F28A2A', '#9A5AC8', '#F4F0E6', '#E86AA0']
    box = _mk(lib, 'prodbox', lambda: geo.rbox(1, 1, 1, 0.06))
    for r_ in range(rows):
        z = 0.1 + r_ * (h - 0.15) / rows
        out.append((plank, M @ T(0, 0, z), _m(col)))
        if empty is not None and r_ in empty:
            continue
        x = -w / 2 + 0.08
        while x < w / 2 - 0.12:
            bw = rng.uniform(0.1, 0.2)
            bh = rng.uniform(0.15, (h - 0.15) / rows - 0.06)
            c = pal[rng.integers(len(pal))]
            if items == 'lemons':
                out += lemons_pile(lib, M @ T(x + 0.2, -0.02, z + 0.015), n=10, w=0.4, d=d * 0.8, h=0.06,
                                   seed=int(rng.integers(1000)))
                x += 0.45
                continue
            out.append((box, M @ chain(T(x + bw / 2, -0.03, z + 0.015 + bh / 2), S(bw * 0.92, d * 0.7, bh)),
                        _m(c, ink=INK_PROP * 0.5)))
            x += bw
    return out


# ---------------------------------------------------------------- street
def house(lib, M, w=6.0, d=5.0, h=3.0, wall='#E8D8B0', roof='#8A4A3A', door='#4E7AA0', trim='#FFFFFF', seed=6):
    out = []
    body = _mk(lib, f'house:{w}:{d}:{h}', lambda: geo.box(w, d, h))
    out.append((body, M @ T(0, 0, h / 2), dict(tex=lib.tex('plaster', base=wall), wsc=0.5, tint=(1, 1, 1),
                                               edges=1.0)))
    rh = h * 0.55
    prism = _mk(lib, f'roof:{w}:{d}:{rh}', lambda: geo.extrude([(-d / 2 - 0.3, 0), (d / 2 + 0.3, 0), (0, rh)],
                                                                w + 0.4))
    out.append((prism, M @ chain(T(-(w + 0.4) / 2, 0, h), Rz(-math.pi / 2), T(0, 0, 0)),
                dict(tex=lib.tex('bricks', base=roof, mortar='#5A2E26', rows=10, cols=3), wsc=0.7, tint=(1, 1, 1),
                     edges=1.0)))
    win = _mk(lib, 'window_pane', lambda: geo.rbox(0.9, 0.06, 1.0, 0.02))
    frame = _mk(lib, 'window_frame', lambda: geo.rbox(1.06, 0.05, 1.16, 0.02))
    for x in (-w / 2 + 1.1, w / 2 - 1.1):
        out.append((frame, M @ T(x, -d / 2 - 0.02, h * 0.55), _m(trim)))
        out.append((win, M @ T(x, -d / 2 - 0.04, h * 0.55), _m('#6AA8D8', spec=0.9, shin=80)))
    dr = _mk(lib, 'door', lambda: geo.rbox(0.95, 0.08, 2.0, 0.03))
    out.append((dr, M @ T(0, -d / 2 - 0.03, 1.0), _m(door)))
    knob = _mk(lib, 'knob', lambda: geo.sphere(0.04, 10, 8))
    out.append((knob, M @ T(0.32, -d / 2 - 0.09, 1.0), _m('#E8C04A', spec=0.8)))
    return out


def leaf_blob_mesh(seed=0):
    rng = np.random.default_rng(seed)
    m = geo.sphere(1.0, 28, 18)
    p = m['pos']
    bump = np.zeros(len(p))
    for _ in range(14):
        d = rng.normal(size=3)
        d /= np.linalg.norm(d)
        bump += 0.09 * np.clip(p @ d - 0.55, 0, None) ** 1.2 * 4
    p = p * (1 + bump[:, None] - 0.05)
    return geo.recompute_normals(dict(m, pos=p.astype(np.float32)))


def tree(lib, M, s=1.0, leaf='#4E9A3A', trunk='#6A4A30', seed=7):
    rng = np.random.default_rng(seed)
    out = []
    tr = _mk(lib, 'trunk', lambda: geo.cylinder(0.18, 2.2, 14, z0=0, r2=0.12))
    out.append((tr, M @ S(s), _m(trunk, ink=INK_PROP)))
    ltex = lib.tex('grass', base=leaf, light='#9ADA5A', dark='#2E5E1E', seed=12)
    for i in range(9):
        a = i / 9 * 2 * math.pi + rng.uniform(-0.3, 0.3)
        r = rng.uniform(0.5, 0.78)
        p = (math.cos(a) * 0.62, math.sin(a) * 0.62, 2.35 + rng.uniform(-0.25, 0.65))
        k = _mk(lib, f'leafblob:{i % 4}', lambda i=i: leaf_blob_mesh(i))
        out.append((k, M @ chain(S(s), T(*p), S(r)), dict(tex=ltex, uvx=(0, 0, 2.0, 2.0), tint=(1, 1, 1),
                                                         ink=INK_PROP * 1.6, edges=1.0, ramp=(-0.25, 0.45))))
    k = _mk(lib, 'leafblob:0', lambda: leaf_blob_mesh(0))
    out.append((k, M @ chain(S(s), T(0, 0, 3.05), S(0.92)), dict(tex=ltex, uvx=(0, 0, 2.0, 2.0), tint=(1, 1, 1),
                                                                  ink=INK_PROP * 1.6, edges=1.0, ramp=(-0.25, 0.45))))
    return out


def bush(lib, M, s=1.0, leaf='#4A8E36', seed=8):
    rng = np.random.default_rng(seed)
    blob = _mk(lib, 'leafblob', lambda: geo.sphere(1.0, 24, 16))
    out = []
    for i in range(4):
        p = (rng.uniform(-0.35, 0.35), rng.uniform(-0.15, 0.15), 0.25)
        out.append((blob, M @ chain(S(s), T(*p), S(rng.uniform(0.3, 0.42))), _m(leaf, ink=INK_PROP * 1.5,
                                                                                 ramp=(-0.2, 0.4))))
    return out


def fence(lib, M, n=10, gap=0.25, h=0.9, col='#F4F0E6'):
    def build():
        pk = geo.extrude([(-0.045, 0), (0.045, 0), (0.045, h - 0.06), (0, h), (-0.045, h - 0.06)], 0.025)
        parts = [geo.xform(pk, T(-n * gap / 2 + i * gap + gap / 2, 0.0, 0)) for i in range(n)]
        for z in (h * 0.3, h * 0.72):
            parts.append(geo.box(n * gap, 0.03, 0.06, center=(0, 0.04, z)))
        return geo.merge(*parts)
    k = _mk(lib, f'fence:{n}:{gap}:{h}', build)
    return [(k, M, _m(col))]


def lamp_post(lib, M, h=3.2, col='#2A3A3A', on=0.0):
    pole = _mk(lib, f'lamppole:{h}', lambda: geo.cylinder(0.05, h, 12, z0=0, r2=0.04))
    head = _mk(lib, 'lamphead', lambda: geo.lathe([(0, 0.3), (0.12, 0.25), (0.14, 0.0), (0, 0.0)], n=16))
    out = [(pole, M, _m(col)), (head, M @ T(0, 0, h), _m('#FFF4C8', emit=(2.5 * on, 2.2 * on, 1.4 * on)))]
    return out


def street_sign(lib, M, text='MAPLE ST', col='#2E7A4E', h=2.3):
    pole = _mk(lib, f'signpole:{h}', lambda: geo.cylinder(0.035, h + 0.1, 10, z0=0))
    board = _mk(lib, 'streetboard', lambda: geo.rbox(1.0, 0.04, 0.22, 0.02))
    k = lib.text_tex(text, '#FFFFFF', col, 160, stroke=0, w=900, h=200)
    q = _mk(lib, 'quad', lambda: geo.quad(1, 1))
    return [(pole, M, _m('#8A9098')), (board, M @ T(0, 0, h), _m(col)),
            (q, M @ chain(T(0, -0.025, h), S(0.95, 1, 0.21)), dict(tex=k, tmode=3, tint=(1, 1, 1), edges=0.0))]


def car(lib, M, col='#D8403A', seed=9):
    out = []
    body = _mk(lib, 'car_body', lambda: geo.rbox(1.8, 4.0, 0.7, 0.18))
    cab = _mk(lib, 'car_cab', lambda: geo.rbox(1.6, 2.1, 0.6, 0.2))
    glass = _mk(lib, 'car_glass', lambda: geo.rbox(1.64, 1.9, 0.42, 0.15))
    wheel = _mk(lib, 'car_wheel', lambda: geo.xform(geo.cylinder(0.34, 0.24, 24, z0=-0.12), Ry(math.pi / 2)))
    out += [(body, M @ T(0, 0, 0.62), _m(col, spec=0.6, shin=40, ink=INK_PROP * 1.5)),
            (cab, M @ T(0, 0.2, 1.15), _m(col, spec=0.6, shin=40, ink=INK_PROP * 1.5)),
            (glass, M @ T(0, 0.2, 1.17), _m('#4A6A8A', spec=1.0, shin=80))]
    for x in (-0.86, 0.86):
        for y in (-1.25, 1.3):
            out.append((wheel, M @ T(x, y, 0.34), _m('#1E1E22')))
    return out


def bench(lib, M, w=1.6, col='#8A5A34'):
    seat = _mk(lib, f'bench_seat:{w}', lambda: geo.rbox(w, 0.45, 0.06, 0.02))
    back = _mk(lib, f'bench_back:{w}', lambda: geo.rbox(w, 0.05, 0.4, 0.02))
    leg = _mk(lib, 'bench_leg', lambda: geo.box(0.06, 0.4, 0.45))
    return [(seat, M @ T(0, 0, 0.45), _m(col)), (back, M @ chain(T(0, 0.22, 0.72), Rx(0.15)), _m(col)),
            (leg, M @ T(-w / 2 + 0.1, 0, 0.22), _m('#2A2A30')), (leg, M @ T(w / 2 - 0.1, 0, 0.22), _m('#2A2A30'))]


def mailbox(lib, M, col='#3A6AC8'):
    post = _mk(lib, 'mbpost', lambda: geo.box(0.08, 0.08, 1.0))
    box = _mk(lib, 'mbbox', lambda: geo.rbox(0.25, 0.45, 0.25, 0.1))
    flag = _mk(lib, 'mbflag', lambda: geo.box(0.02, 0.12, 0.06))
    return [(post, M @ T(0, 0, 0.5), _m('#6A4A30')), (box, M @ T(0, 0, 1.1), _m(col, spec=0.4)),
            (flag, M @ T(0.14, 0.05, 1.2), _m('#E8403A'))]


def hydrant(lib, M):
    b = _mk(lib, 'hydrant', lambda: geo.merge(geo.cylinder(0.12, 0.5, 16, z0=0), geo.xform(geo.sphere(0.12, 16, 10),
                                                                                         T(0, 0, 0.5))))
    return [(b, M, _m('#D8343A', spec=0.5, ink=INK_PROP))]


# ---------------------------------------------------------------- indoors
def table(lib, M, w=1.2, d=0.7, h=0.75, col='#A8744A', top=None):
    t = _mk(lib, f'tabletop:{w}:{d}', lambda: geo.rbox(w, d, 0.05, 0.015))
    leg = _mk(lib, f'tableleg:{h}', lambda: geo.box(0.06, 0.06, h - 0.05))
    out = [(t, M @ T(0, 0, h - 0.025), _m(top or col))]
    for x in (-w / 2 + 0.06, w / 2 - 0.06):
        for y in (-d / 2 + 0.06, d / 2 - 0.06):
            out.append((leg, M @ T(x, y, (h - 0.05) / 2), _m(col)))
    return out


def chair(lib, M, col='#A8744A', h=0.45):
    seat = _mk(lib, 'chair_seat', lambda: geo.rbox(0.42, 0.42, 0.05, 0.015))
    back = _mk(lib, 'chair_back', lambda: geo.rbox(0.42, 0.04, 0.42, 0.015))
    leg = _mk(lib, 'chair_leg', lambda: geo.box(0.04, 0.04, 0.45))
    out = [(seat, M @ T(0, 0, h), _m(col)), (back, M @ T(0, 0.19, h + 0.24), _m(col))]
    for x in (-0.18, 0.18):
        for y in (-0.18, 0.18):
            out.append((leg, M @ T(x, y, 0.225), _m(col)))
    return out


def desk(lib, M, w=1.4, d=0.7, col='#C8C8CC', top='#E4E4E8'):
    out = table(lib, M, w, d, 0.75, col, top)
    drawers = _mk(lib, 'drawers', lambda: geo.box(0.4, d * 0.9, 0.6))
    out.append((drawers, M @ T(w / 2 - 0.25, 0, 0.36), _m(col)))
    return out


def bed(lib, M, col='#3A6AC8', frame='#A8744A'):
    base = _mk(lib, 'bed_base', lambda: geo.rbox(1.0, 2.0, 0.35, 0.04))
    mat = _mk(lib, 'bed_mat', lambda: geo.rbox(0.95, 1.95, 0.18, 0.08))
    pillow = _mk(lib, 'bed_pillow', lambda: geo.rbox(0.7, 0.35, 0.12, 0.06))
    head = _mk(lib, 'bed_head', lambda: geo.rbox(1.05, 0.08, 0.9, 0.04))
    return [(base, M @ T(0, 0, 0.17), _m(frame)), (mat, M @ T(0, 0, 0.43), _m(col)),
            (pillow, M @ T(0, 0.7, 0.56), _m('#F4F4F0')), (head, M @ T(0, 1.0, 0.45), _m(frame))]


def door(lib, M, col='#8A5A34', open_=0.0):
    fr = _mk(lib, 'doorframe', lambda: geo.merge(geo.box(0.1, 0.12, 2.2, center=(-0.5, 0, 1.1)),
                                                 geo.box(0.1, 0.12, 2.2, center=(0.5, 0, 1.1)),
                                                 geo.box(1.1, 0.12, 0.1, center=(0, 0, 2.2))))
    d = _mk(lib, 'doorleaf', lambda: geo.rbox(0.9, 0.06, 2.1, 0.02, center=(0.45, 0, 1.05)))
    knob = _mk(lib, 'knob', lambda: geo.sphere(0.04, 10, 8))
    out = [(fr, M, _m('#F4F0E6')), (d, M @ chain(T(-0.45, 0, 0), Rz(-open_ * 1.4)), _m(col))]
    out.append((knob, M @ chain(T(-0.45, 0, 0), Rz(-open_ * 1.4), T(0.78, -0.06, 1.0)), _m('#E8C04A', spec=0.8)))
    return out


def window(lib, M, w=1.2, h=1.3, sky='#9ACCF0', frame_col='#F4F4F0'):
    fr = _mk(lib, f'winframe:{w}:{h}', lambda: geo.merge(geo.box(w, 0.1, 0.08, center=(0, 0, h / 2)),
                                                         geo.box(w, 0.1, 0.08, center=(0, 0, -h / 2)),
                                                         geo.box(0.08, 0.1, h, center=(w / 2, 0, 0)),
                                                         geo.box(0.08, 0.1, h, center=(-w / 2, 0, 0)),
                                                         geo.box(0.05, 0.08, h, center=(0, 0, 0)),
                                                         geo.box(w, 0.08, 0.05, center=(0, 0, 0))))
    pane = _mk(lib, f'winpane:{w}:{h}', lambda: geo.box(w, 0.02, h))
    return [(fr, M, _m(frame_col)), (pane, M @ T(0, 0.03, 0), dict(tint=hexrgb(sky), unlit=True, emit=(0, 0, 0),
                                                                   edges=0.0))]


def wall_clock(lib, M, r=0.22):
    face = _mk(lib, 'clockface', lambda: geo.xform(geo.cylinder(1.0, 0.12, 32, z0=-0.06), Rx(math.pi / 2)))
    hand = _mk(lib, 'clockhand', lambda: geo.box(0.06, 0.02, 0.7, center=(0, 0, 0.35)))
    return [(face, M @ S(r), _m('#FFFFFF', ink=INK_PROP)), (hand, M @ chain(T(0, -0.07, 0), S(r * 0.9), Ry(1.0)),
                                                             _m('#1C1614')),
            (hand, M @ chain(T(0, -0.075, 0), S(r * 0.6), Ry(-0.6)), _m('#1C1614'))]


def box(lib, M, w, d, h, col='#C8A070', r=0.02, **kw):
    k = _mk(lib, f'rbox:{w}:{d}:{h}:{r}', lambda: geo.rbox(w, d, h, r))
    return [(k, M @ T(0, 0, h / 2), _m(col, **kw))]


def sign(lib, M, text, w=1.0, h=0.4, bg='#F6F0DE', ink='#2A2420', fg=None, post=True, size=200):
    board = _mk(lib, f'sign:{w}:{h}', lambda: geo.rbox(w, 0.05, h, 0.03))
    k = lib.text_tex(text, fg or ink, ink, size, stroke=0)
    q = _mk(lib, 'quad', lambda: geo.quad(1, 1))
    out = [(board, M, _m(bg, ink=INK_PROP)), (q, M @ chain(T(0, -0.03, 0), S(w * 0.86, 1, h * 0.7)),
                                              dict(tex=k, tmode=3, tint=(1, 1, 1), edges=0.0))]
    if post:
        p = _mk(lib, 'signpost', lambda: geo.box(0.06, 0.06, 1.0))
        out.append((p, M @ chain(T(0, 0.04, -h / 2 - 0.5)), _m('#6A4A30')))
    return out


def flag(lib, M, col='#2A5AD8', t=0.0):
    pole = _mk(lib, 'flagpole', lambda: geo.cylinder(0.02, 1.6, 8, z0=0))
    cloth = geo.plane(0.5, 0.35, 10, 4)
    p = cloth['pos'].copy()
    x = p[:, 0] + 0.25
    p[:, 2] = 0.0
    cl = dict(cloth)
    cl['pos'] = np.stack([x, 0.06 * np.sin(x * 9 - t * 6) * x, p[:, 1] + 1.4], -1).astype(np.float32)
    cl['nrm'] = np.tile(np.array([0, -1.0, 0], np.float32), (len(p), 1))
    key = f'flagcloth:{id(M) % 9973}'
    lib.dynamic(key, geo.xform(cl, M))
    return [(pole, M, _m('#5A4A3A')), (key, np.eye(4), _m(col))]


def barrel(lib, M, col='#8A5A34'):
    b = _mk(lib, 'barrel', lambda: geo.lathe([(0, 0.9), (0.28, 0.9), (0.33, 0.45), (0.28, 0.0), (0, 0.0)], n=24))
    return [(b, M, _m(col, ink=INK_PROP))]


def rock(lib, M, s=1.0, col='#8A7E74', seed=10):
    rng = np.random.default_rng(seed)
    m = geo.sphere(1.0, 12, 8)
    p = m['pos'] * (1 + rng.uniform(-0.18, 0.18, (len(m['pos']), 1)))
    m = geo.recompute_normals(dict(m, pos=p.astype(np.float32)))
    k = _mk(lib, f'rock:{seed}', lambda: m)
    return [(k, M @ S(0.3 * s, 0.25 * s, 0.18 * s), _m(col, ink=INK_PROP))]


def tumbleweed(lib, M, s=1.0, t=0.0):
    k = _mk(lib, 'tumble', lambda: geo.merge(*[geo.xform(geo.torus(0.3, 0.012, 24, 5), chain(Rz(a), Rx(b)))
                                               for a, b in ((0, 0), (0.6, 1.0), (1.2, 2.0), (1.8, 0.5), (2.4, 1.5),
                                                            (3.0, 2.4))]))
    return [(k, M @ chain(T(0, 0, 0.3 * s), S(s), Rx(t * 4)), _m('#B08A5A'))]


def umbrella(lib, M, cols=('#E8504A', '#2A2A30'), r=1.0):
    pole = _mk(lib, 'umbpole', lambda: geo.cylinder(0.025, 2.1, 8, z0=0))
    out = [(pole, M, _m('#E8C04A'))]
    for i in range(8):
        seg = _mk(lib, f'umbseg:{r}', lambda: geo.extrude([(0, 0), (r * math.sin(math.pi / 8), r * 0.4),
                                                          (-r * math.sin(math.pi / 8), r * 0.4)], 0.01))
        out.append((seg, M @ chain(T(0, 0, 2.1), Rz(i * math.pi / 4), Rx(-1.2)), _m(cols[i % 2])))
    return out


def hammer(lib, M):
    h = _mk(lib, 'hammer_handle', lambda: geo.cylinder(0.015, 0.3, 10, z0=-0.05))
    hd = _mk(lib, 'hammer_head', lambda: geo.rbox(0.14, 0.05, 0.05, 0.01))
    return [(h, M, _m('#A8744A')), (hd, M @ T(0, 0, 0.26), _m('#6A6E76', spec=0.8))]


def sold_out(lib, M, w=0.9):
    return sign(lib, M, 'SOLD OUT', w=w, h=0.32, bg='#E8343A', ink='#FFFFFF', fg='#FFFFFF', post=False, size=150)
