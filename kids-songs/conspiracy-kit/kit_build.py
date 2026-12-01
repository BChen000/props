"""Mesh building shared by the 3D conspiracy episodes: the evidence-board room (from ../area-51/build_sets.py), the
light-beam cone and glow quad, smooth gradient skies, star domes and a few helpers. An episode's build_sets.py calls
room(L, tex_dir) and fx(), then adds its own sets."""
import math
import os
import numpy as np
from PIL import Image
import kitpaths  # noqa: F401
import meshkit
from meshkit import M, join, rotx, roty, rotz, box, plane, loft, ring, cyl, uvsphere, add


def tex_wh(tex_dir, name):
    with Image.open(os.path.join(tex_dir, name + '.png')) as im:
        return im.size


def room(L, tex_dir):
    """The conspiracy room: plank floor, walls, ceiling, the cork board with L.ITEMS pinned on it, the hanging lamp and
    the desk with a CRT, keyboard, mug, papers and a phone. Identical to the Area 51 room for the same layout."""
    r = np.random.default_rng(1)
    for i, x in enumerate(np.arange(-3.0, 3.0, 0.16)):
        c = np.array([0.050, 0.030, 0.018]) * (0.75 + 0.5 * r.random())
        add('floor', box(0.155, 6.4, 0.03, (x + 0.08, -1.8, -0.015)), c)
    add('wall', plane(6.4, 3.6, (0, L.WALL_Y, 1.8), 4, 3), (0.030, 0.036, 0.034))
    add('wall', box(6.4, 0.03, 0.12, (0, L.WALL_Y - 0.015, 0.06)), (0.02, 0.02, 0.02))
    for sx in (-1, 1):
        w = plane(5.0, 3.6, (0, 0, 1.8), 2, 2).rotated(rotz(sx * math.pi / 2)).moved((sx * 2.6, -1.1, 0))
        add('wall', w, (0.026, 0.030, 0.030))
    add('ceiling', box(6.4, 6.4, 0.05, (0, -1.6, 3.45)), (0.02, 0.02, 0.02))
    B = L.BOARD
    fw = 0.06
    frame = join(box(B['w'] + 2 * fw, 0.05, fw, (B['cx'], B['y'], B['cz'] + B['h'] / 2 + fw / 2)),
                 box(B['w'] + 2 * fw, 0.05, fw, (B['cx'], B['y'], B['cz'] - B['h'] / 2 - fw / 2)),
                 box(fw, 0.05, B['h'], (B['cx'] - B['w'] / 2 - fw / 2, B['y'], B['cz'])),
                 box(fw, 0.05, B['h'], (B['cx'] + B['w'] / 2 + fw / 2, B['y'], B['cz'])))
    add('board_frame', frame, (0.09, 0.05, 0.025))
    add('cork', plane(B['w'], B['h'], (B['cx'], L.CORK_Y, B['cz'])), (0.30, 0.17, 0.08))
    for k, (name, (x, z, rot, h)) in enumerate(L.ITEMS.items()):
        wh = tex_wh(tex_dir, name)
        w, h = L.item_size(name, wh)
        p = plane(w, h, (0, 0, 0), 2, 2)
        rr = np.random.default_rng(k + 10)
        corner = (np.abs(p.v[:, 0]) > w * 0.4) & (np.abs(p.v[:, 2]) > h * 0.4)
        p.v[corner, 1] -= rr.uniform(0.002, 0.012, corner.sum())
        p = p.rotated(roty(-math.radians(rot))).moved((x, L.CORK_Y - 0.003 - 0.0012 * (k % 5), z))
        add('item_' + name, p, (1, 1, 1))
        if name.startswith('p_'):
            pp = L.pin_pos(name, wh)
            col = np.array(L.PIN_COL.get(name, (0.75, 0.05, 0.05)))
            add('pins', uvsphere(8, 5, 0.011).scaled((1, 0.8, 1)).moved(pp), col)
            add('pins', cyl(0.0035, 0.0035, 0.018, 5, 0).rotated(rotx(-math.pi / 2)).moved(pp + [0, 0.002, 0]), col * 0.6)
        else:
            pp = np.array([x, L.CORK_Y - 0.016, z + h / 2 - 0.02])
            add('pins', uvsphere(8, 5, 0.009).moved(pp), (0.8, 0.8, 0.8))
    lx, ly, lz = L.LAMP
    add('lamp', cyl(0.004, 0.004, 3.45 - (lz + 0.12), 5, lz + 0.12).moved((lx, ly, 0)), (0.01, 0.01, 0.01))
    shade = loft([ring(14, 0.17, 0.17, lz - 0.035), ring(14, 0.10, 0.10, lz + 0.03), ring(14, 0.035, 0.035, lz + 0.11)],
                 False, True).moved((lx, ly, 0))
    add('shade', shade, (0.03, 0.06, 0.045))
    add('bulb', uvsphere(10, 7, 0.034).moved(L.LAMP), (1, 1, 1))
    R, o = L.desk_frame()

    def put(name, m, col):
        add(name, m.rotated(R).moved(o), col)

    t = L.DESK['top']
    desk = join(box(1.3, 0.65, 0.04, (0, 0, t - 0.02)), *[box(0.05, 0.05, t - 0.04, (sx * 0.6, sy * 0.28, (t - 0.04) / 2))
                                                         for sx in (-1, 1) for sy in (-1, 1)],
                box(0.45, 0.6, 0.12, (0.38, 0, t - 0.10)))
    put('desk', desk, (0.07, 0.04, 0.022))
    crt = join(box(0.40, 0.36, 0.34, (0, 0.04, t + 0.03 + 0.17)), box(0.30, 0.20, 0.26, (0, 0.24, t + 0.03 + 0.17)),
               box(0.22, 0.2, 0.03, (0, 0.06, t + 0.015)))
    put('crt', crt, (0.32, 0.30, 0.26))
    put('crt_screen', plane(0.31, 0.24, (0, -0.142, t + 0.03 + 0.18)), (1, 1, 1))
    put('keyboard', box(0.42, 0.15, 0.025, (0.02, -0.21, t + 0.0125)), (0.28, 0.27, 0.24))
    put('mug', cyl(0.04, 0.04, 0.1, 10, t), (0.45, 0.08, 0.06))
    for k in range(3):
        pp = plane(0.21, 0.29, (0, 0, 0)).rotated(rotx(-math.pi / 2)).rotated(rotz(0.3 * k - 0.2)).moved((-0.30 + 0.05 * k, 0.10 - 0.03 * k, t + 0.002 + 0.001 * k))
        put('desk_papers', pp, (0.7, 0.68, 0.62))
    px, py = L.PHONE_LOCAL
    put('phone_body', box(0.078, 0.160, 0.009, (px, py, t + 0.0045)), (0.02, 0.02, 0.025))
    scr = plane(0.070, 0.150, (0, 0, 0)).rotated(rotx(-math.pi / 2))
    put('phone_screen', scr.moved((px, py, t + 0.0095)), (1, 1, 1))


def fx():
    """'beam': a light cone, apex at the origin opening down -Z to radius 1 (uv.y 0 at the apex); 'quad': a 1 m glow quad."""
    n = 28
    v, f, uv = [], [], []
    for k in range(n + 1):
        a = 2 * math.pi * k / n
        v += [(0, 0, 0), (math.cos(a), math.sin(a), -1.0)]
    for k in range(n):
        a, b = 2 * k, 2 * (k + 1)
        f.append((a, a + 1, b + 1, b)); uv.append([(0, 0), (0, 1), (1, 1), (1, 0)])
    add('beam', M(np.array(v), f, uv), (1, 1, 1))
    add('quad', plane(1, 1, (0, 0, 0)), (1, 1, 1))


def add_smooth_sky(name, cols, o, r, below=0.3):
    """Inverted sphere with a per-vertex colour gradient by height (draw with mode 5). cols: ((h 0..1, rgb), ...)."""
    s_ = uvsphere(64, 32, r)
    s_ = M(s_.v, [ff[::-1] for ff in s_.f])
    tri, _ = s_.tris()
    P = s_.v[tri]
    z = np.clip(P[..., 2] / r, 0, 1)
    hs = np.array([c[0] for c in cols]); cs = np.array([c[1] for c in cols])
    col = np.stack([np.interp(z, hs, cs[:, k]) for k in range(3)], -1)
    col[P[..., 2] < 0] = cs[0] * below
    _put_raw(name, P + np.asarray(o, float), col)


def add_glow_sky(name, cols, o, r, glow_dir, glow_col, glow_pow=6.0, below=0.3):
    """Like add_smooth_sky, plus a glow around a direction (a low sun, a fireball's afterglow, a city's light)."""
    s_ = uvsphere(72, 36, r)
    s_ = M(s_.v, [ff[::-1] for ff in s_.f])
    tri, _ = s_.tris()
    P = s_.v[tri]
    z = np.clip(P[..., 2] / r, 0, 1)
    hs = np.array([c[0] for c in cols]); cs = np.array([c[1] for c in cols])
    col = np.stack([np.interp(z, hs, cs[:, k]) for k in range(3)], -1)
    g = np.asarray(glow_dir, float); g /= np.linalg.norm(g)
    cosang = np.clip((P / r) @ g, 0, 1)
    col += np.asarray(glow_col, float) * (cosang ** glow_pow)[..., None]
    col[P[..., 2] < 0] = cs[0] * below
    _put_raw(name, P + np.asarray(o, float), col)


def _put_raw(name, P, col):
    """Adds triangles P (n, 3, 3) as a part; col is per vertex (n, 3, 3) or per triangle (n, 3)."""
    col = np.asarray(col, float)
    if col.ndim == 2 and len(col) == len(P):
        col = np.repeat(col[:, None], 3, 1)
    n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    meshkit.PARTS[name] = dict(pos=P.reshape(-1, 3).astype(np.float32), nrm=np.repeat(n[:, None], 3, 1).reshape(-1, 3).astype(np.float32),
                               uv=np.zeros((len(P) * 3, 2), np.float32), col=np.asarray(col, np.float32).reshape(-1, 3))


def add_stars(name, o, r, n=1400, seed=5, zmin=0.02, size=(0.0010, 0.0032), bright=(0.25, 1.6)):
    """Stars on a sphere of radius r: tiny triangles with vertex colour for mode 5 (unlit). Sizes are a fraction of r."""
    g = np.random.default_rng(seed)
    d = g.normal(size=(n * 3, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True)
    d = d[d[:, 2] > zmin][:n]
    n = len(d)
    s = g.uniform(*size, n) * r
    b = g.uniform(0, 1, n) ** 3 * (bright[1] - bright[0]) + bright[0]
    tint = np.stack([np.ones(n), g.uniform(0.85, 1.0, n), g.uniform(0.75, 1.05, n)], 1)
    up = np.array([0, 0, 1.0])
    x = np.cross(d, up); x /= np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1e-6); y = np.cross(d, x)
    c = d * r
    P = np.stack([c + x * s[:, None], c - 0.5 * x * s[:, None] + 0.87 * y * s[:, None], c - 0.5 * x * s[:, None] - 0.87 * y * s[:, None]], 1)
    col = np.repeat((tint * b[:, None])[:, None], 3, 1)
    _put_raw(name, P + np.asarray(o, float), col)


def gable_roof(w, d, h, z0, over=0.25, thick=0.12):
    """A pitched roof: two slabs along X, ridge at height h above z0, overhanging by `over`."""
    ang = math.atan2(h, w / 2)
    ln = (w / 2 + over) / math.cos(ang)
    slabs = []
    for sx in (-1, 1):
        s = box(ln, d + 2 * over, thick).rotated(roty(sx * ang))
        s = s.moved((sx * (ln / 2) * math.cos(ang), 0, z0 + h + thick / 2 - (ln / 2) * math.sin(ang)))
        slabs.append(s)
    gab = M(np.array([(-w / 2, -d / 2, z0), (w / 2, -d / 2, z0), (0, -d / 2, z0 + h),
                      (-w / 2, d / 2, z0), (w / 2, d / 2, z0), (0, d / 2, z0 + h)]), [(0, 1, 2), (5, 4, 3)])
    return join(*slabs), gab
