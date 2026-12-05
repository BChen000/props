"""mythcast: the characters of the Fedora Fables myth Shorts (Dec 2026), built on ../ballhead-toon's people.

Importing it teaches the kit new parts, all drawn in the ball-head style (no outlines in this look):
  hats (meshes on the head):  topknot, douli (straw cone hat), jackal (tall ears), jackal_crown, lion (mane and round
                              ears), round_ears (tiger, monkey), elephant (big ears, trunk, tusks, forehead jewel),
                              dog (floppy ears), antlers, norse (iron helmet with a nose guard), giant_crown,
                              fur_hat, turban, sun_rays (flames round a sun's face)
  face styles (face=dict(...)): muzzle (colour), nose (colour), whiskers (True), cheek_stripes (True), wrinkles (True)
  hair:                         'tiger' (black stripes over the head)
  outfits:                      'fur' (an animal's coat with a pale belly; extra: belly, stripes, spots)

  LOOKS                       every character's look (people.Person dicts)
  person(name)                a cached people.Person for a look
  tail(lib, anchors, yaw, kind, col, t, tip=None, scale=1.0)   a tail behind someone posed with that yaw
  sun_head(lib, pos, r, face_yaw, t, expr, ...)                one of the ten sun brothers: a glowing ball head
  crow(lib, M, t, flap=1.0)   a three-legged golden crow
  cat(lib, M, t, lift=0, arch=0, look=0)                       the giant king's grey cat (a quadruped)
  bow/arrow/quiver/hammer/horn/cane                           the props they hold
"""
import math
import os
import sys

import numpy as np
import skia

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'ballhead-toon'))
import faces  # noqa: E402
import geo  # noqa: E402
import outfits  # noqa: E402
import people  # noqa: E402
from geo import T, S, Rx, Ry, Rz, chain, hexrgb  # noqa: E402

GOLD = '#F2B83A'


def _m(col, **kw):
    d = dict(tint=hexrgb(col), edges=1.0)
    d.update(kw)
    return d


# =========================================================================== hats (head radius 1, -Y is the face)
def _ear(side, at, h, w, tilt, squash=0.42, lean=0.0, r2=0.03):
    m = geo.cylinder(w, h, 20, caps=True, r2=r2)
    return geo.xform(m, chain(T(side * at[0], at[1], at[2]), Ry(side * tilt), Rx(lean), S(1.0, squash, 1.0)))


def _round_ear(side, at, r, squash=0.45):
    return geo.xform(geo.sphere(r, 20, 14), chain(T(side * at[0], at[1], at[2]), S(1.0, squash, 1.0)))


def _hat_topknot(col, trim):
    out = [(geo.xform(geo.sphere(0.3, 24, 16), T(0, 0.1, 1.02)), col, dict(spec=0.25, shin=30))]
    out.append((geo.xform(geo.torus(0.22, 0.06, 24, 10), T(0, 0.1, 0.84)), trim or '#D23A2E', {}))
    for sx in (-1, 1):       # two ribbon tails down the back
        out.append((geo.tube([(sx * 0.1, 0.3, 0.86), (sx * 0.18, 0.55, 0.55), (sx * 0.2, 0.62, 0.2)], 0.045, n=8),
                    trim or '#D23A2E', {}))
    out.append((geo.xform(geo.cylinder(0.025, 0.9, 10), chain(T(-0.45, 0.1, 1.06), Ry(math.pi / 2))), GOLD,
                dict(spec=0.9, shin=40)))
    return out


def _hat_douli(col, trim):
    cone = geo.lathe([(0, 1.62), (0.35, 1.45), (1.55, 0.72), (1.57, 0.66), (0, 0.7)], n=48)
    out = [(cone, col, dict(tex=('straw', dict(base=col)), spec=0.05))]
    out.append((geo.xform(geo.cylinder(0.08, 0.1, 12), T(0, 0, 1.58)), trim or '#8A5A34', {}))
    return out


def _hat_jackal(col, trim):
    out = []
    for sx in (-1, 1):
        out.append((_ear(sx, (0.5, 0.08, 0.7), 0.82, 0.3, 0.32), col, {}))
        out.append((_ear(sx, (0.5, 0.02, 0.76), 0.6, 0.19, 0.32, squash=0.3), trim or '#6A3E26', {}))
    return out


def _crown_parts(scale=0.62, z=0.86, col=GOLD):
    out = [(geo.xform(geo.cylinder(0.7, 0.32, 40, z0=0.0, r2=0.74), chain(T(0, 0, z), S(scale))), col,
            dict(spec=1.0, shin=30))]
    for k in range(5):
        a = k / 5 * 2 * math.pi
        sx, sy = math.sin(a), -math.cos(a)
        out.append((geo.xform(geo.cylinder(0.13, 0.34, 12, r2=0.0), chain(T(0, 0, z), S(scale), T(0.72 * sx, 0.72 * sy,
                                                                                                    0.3))), col,
                    dict(spec=1.0, shin=30)))
        out.append((geo.xform(geo.sphere(0.075, 10, 8), chain(T(0, 0, z), S(scale), T(0.77 * sx, 0.77 * sy, 0.16))),
                    ['#D83A4A', '#3A6ED8', '#3AB86A'][k % 3], dict(spec=1.0)))
    return out


def _hat_jackal_crown(col, trim):
    return _hat_jackal(col, trim) + _crown_parts(0.6, 0.9)


def _hat_lion(col, trim):
    parts = []
    for ring, (n, rad, ln, y) in enumerate(((16, 0.78, 0.62, 0.32), (13, 0.9, 0.5, 0.48))):
        for k in range(n):
            a = (k + 0.5 * ring) / n * 2 * math.pi
            d = np.array([math.sin(a), 0.0, math.cos(a)])
            c = d * (rad + ln * 0.5) + np.array([0, y, 0.04])
            F = geo.frame_to(d, c)
            parts.append(geo.xform(geo.ellipsoid(0.3, 0.16, ln * 0.62, 16, 10), F))
    out = [(geo.merge(*parts), col, dict(spec=0.05))]
    for sx in (-1, 1):
        out.append((_round_ear(sx, (0.58, -0.08, 0.8), 0.2), trim or '#E8A93A', {}))
    return out


def _hat_round_ears(col, trim):
    out = []
    for sx in (-1, 1):
        out.append((_round_ear(sx, (0.62, 0.05, 0.74), 0.27), col, {}))
        out.append((geo.xform(geo.sphere(0.16, 16, 12), chain(T(sx * 0.63, -0.04, 0.74), S(1.0, 0.25, 1.0))),
                    trim or '#F4E8D8', {}))
    return out


def _hat_elephant(col, trim):
    out = []
    for sx in (-1, 1):
        ear = geo.xform(geo.ellipsoid(0.78, 0.11, 0.92, 28, 18), chain(T(sx * 1.12, 0.22, -0.02), Rz(-sx * 0.38)))
        out.append((ear, col, {}))
        inner = geo.xform(geo.ellipsoid(0.6, 0.05, 0.72, 24, 14), chain(T(sx * 1.1, 0.12, -0.04), Rz(-sx * 0.38)))
        out.append((inner, '#D8A0A0', {}))
    pts = [(0, -0.9, -0.12), (0, -1.12, -0.5), (0, -1.14, -0.95), (0, -1.2, -1.28), (0, -1.38, -1.38)]
    rad = [0.25, 0.22, 0.18, 0.14, 0.12]
    out.append((geo.tube(geo.bezier(np.array(pts[0]), np.array(pts[1]), np.array(pts[2]), 8).tolist() +
                         [pts[3], pts[4]], np.r_[np.linspace(0.25, 0.18, 8), [0.14, 0.12]], n=16, caps=True), col, {}))
    for sx in (-1, 1):
        t_ = geo.xform(geo.cylinder(0.07, 0.42, 12, r2=0.0), chain(T(sx * 0.32, -0.82, -0.38), Rx(-2.3), Ry(sx * 0.2)))
        out.append((t_, '#F6F0E2', dict(spec=0.4)))
    jewel = geo.xform(geo.ellipsoid(0.17, 0.05, 0.22, 20, 12), T(0, -0.94, 0.52))
    out.append((jewel, trim or '#C8342A', {}))
    out.append((geo.xform(geo.torus(0.17, 0.03, 24, 8), chain(T(0, -0.96, 0.52), Rx(math.pi / 2), S(1.0, 1.3, 1.0))),
                GOLD, dict(spec=1.0)))
    return out


def _hat_dog(col, trim):
    out = []
    for sx in (-1, 1):
        out.append((geo.xform(geo.ellipsoid(0.3, 0.12, 0.62, 18, 12), chain(T(sx * 0.92, -0.12, 0.22), Ry(sx * 0.3))),
                    col, {}))
    return out


def _hat_antlers(col, trim):
    out = []
    for sx in (-1, 1):
        base = np.array([sx * 0.42, 0.05, 0.86])
        main = [base, base + [sx * 0.25, 0.05, 0.45], base + [sx * 0.45, 0.12, 0.85]]
        out.append((geo.tube(main, 0.05, n=8), col, {}))
        for f in (0.45, 0.75):
            p = base + [sx * 0.45 * f, 0.08 * f, 0.85 * f]
            out.append((geo.tube([p, p + [-sx * 0.05, -0.02, 0.3]], 0.04, n=8), col, {}))
        out.append((_ear(sx, (0.62, 0.08, 0.6), 0.4, 0.16, 1.2, squash=0.4), trim or '#C88A4E', {}))
    return out


def _hat_norse(col, trim):
    dome = geo.lathe([(0, 1.3), (0.42, 1.27), (0.74, 1.1), (0.92, 0.84), (0.99, 0.6), (0.99, 0.52), (0, 0.52)], n=48)
    out = [(dome, col, dict(spec=0.8, shin=40))]
    out.append((geo.xform(geo.torus(0.99, 0.07, 48, 10), T(0, 0, 0.56)), trim or '#C8963A', dict(spec=0.8, shin=40)))
    out.append((geo.xform(geo.rbox(0.09, 1.4, 0.07, 0.03), chain(T(0, 0.0, 1.25), Rx(0.0))), trim or '#C8963A',
                dict(spec=0.8)))
    return out


def _hat_giant_crown(col, trim):
    out = [(geo.cylinder(0.8, 0.3, 40, z0=0.76, r2=0.82), col, dict(spec=0.5, shin=20))]
    for k in range(7):
        a = k / 7 * 2 * math.pi
        sx, sy = math.sin(a), -math.cos(a)
        out.append((geo.xform(geo.cylinder(0.14, 0.42, 10, r2=0.04), T(0.8 * sx, 0.8 * sy, 1.04)), col,
                    dict(spec=0.5)))
        if k % 2 == 0:
            out.append((geo.xform(geo.sphere(0.09, 12, 8), T(0.85 * sx, 0.85 * sy, 0.9)), trim or '#7FD8F0',
                        dict(spec=1.0, emit=(0.25, 0.5, 0.6))))
    return out


def _hat_fur(col, trim):
    return [(geo.lathe([(0, 1.36), (0.6, 1.36), (0.9, 1.24), (1.04, 0.98), (1.04, 0.66), (0.98, 0.56), (0, 0.56)],
                       n=40), col, dict(spec=0.0))]


def _hat_turban(col, trim):
    out = [(geo.xform(geo.torus(0.88, 0.2, 40, 12), T(0, 0, 0.62)), col, {}),
           (geo.xform(geo.torus(0.74, 0.2, 40, 12), T(0, 0.05, 0.86)), col, {}),
           (geo.lathe([(0, 1.22), (0.5, 1.16), (0.72, 0.9), (0, 0.9)], n=36), col, {})]
    out.append((geo.xform(geo.sphere(0.12, 14, 10), T(0, -0.98, 0.72)), trim or GOLD, dict(spec=1.0)))
    return out


def _hat_sun_rays(col, trim):
    parts = []
    n = 14
    for k in range(n):
        a = (k + 0.5) / n * 2 * math.pi
        d = np.array([math.sin(a), 0.0, math.cos(a)])
        F = geo.frame_to(d, d * 0.9 + np.array([0, 0.15, 0]))
        ln = 0.62 if k % 2 == 0 else 0.45
        parts.append(geo.xform(geo.cylinder(0.24, ln, 12, r2=0.0), F @ S(1.0, 0.5, 1.0)))
    return [(geo.merge(*parts), col, dict(emit=(1.5, 0.55, 0.05), spec=0.0))]


def _hat_monkey_ears(col, trim):
    return [(_round_ear(sx, (1.0, 0.0, 0.05), 0.27, squash=0.4), col, {}) for sx in (-1, 1)]


NEW_HATS = dict(monkey_ears=_hat_monkey_ears, topknot=_hat_topknot, douli=_hat_douli, jackal=_hat_jackal, jackal_crown=_hat_jackal_crown,
                lion=_hat_lion, round_ears=_hat_round_ears, elephant=_hat_elephant, dog=_hat_dog,
                antlers=_hat_antlers, norse=_hat_norse, giant_crown=_hat_giant_crown, fur_hat=_hat_fur,
                turban=_hat_turban, sun_rays=_hat_sun_rays)
_orig_hat = people.hat_mesh


def hat_mesh(kind, col='#2A2A30', trim=None):
    if kind in NEW_HATS:
        return NEW_HATS[kind](col, trim)
    return _orig_hat(kind, col, trim)


people.hat_mesh = hat_mesh


# =========================================================================== faces
EXT_FACE = ('muzzle', 'nose', 'whiskers', 'cheek_stripes', 'wrinkles', 'nose_pink')
_orig_face = faces.face_tex


def _canvas(arr):
    s = skia.Surface(arr)
    c = s.getCanvas()
    c.clear(skia.Color(0, 0, 0, 0))
    c.translate(faces.R, faces.R)
    c.scale(1.0 / faces.HEAD_SHAPE[0], 1.0 / faces.HEAD_SHAPE[2])
    c.translate(-faces.R, -faces.R)
    return s, c


def face_tex(expr='neutral', style=None, mouth=None, blink=False, look=(0.0, 0.0)):
    st = dict(style or {})
    ext = {k: st.pop(k) for k in list(st) if k in EXT_FACE}
    base = _orig_face(expr, st, mouth, blink, look)
    if not ext:
        return base
    R = faces.R
    my = faces.MOUTH_Y
    under = np.zeros_like(base)
    s1, c = _canvas(under)
    if ext.get('muzzle'):
        p = faces._p(fill=ext['muzzle'])
        for sx in (-1, 1):
            faces._oval(c, sx * 0.13, my - 0.04, 0.19, 0.16, p)
        faces._oval(c, 0.0, my + 0.07, 0.15, 0.11, p)
    if ext.get('cheek_stripes'):
        ink = faces._p(None, stroke='#2A1A14', w=0.05 * R)
        for sx in (-1, 1):
            for k, yy in enumerate((0.08, 0.22)):
                c.drawLine(faces.X(sx * 0.62), faces.Y(yy), faces.X(sx * (0.86 - 0.05 * k)), faces.Y(yy - 0.04), ink)
    del s1
    a = base[..., 3:4].astype(np.float32) / 255.0
    ua = under[..., 3:4].astype(np.float32) / 255.0
    oa = a + ua * (1 - a)
    rgb = (base[..., :3] * a + under[..., :3] * ua * (1 - a)) / np.maximum(oa, 1e-6)
    out = np.concatenate([rgb, oa * 255.0], -1).clip(0, 255).astype(np.uint8)
    s2, c = _canvas(out[..., :].copy())
    arr2 = out
    s2 = skia.Surface(arr2)
    c = s2.getCanvas()
    c.translate(R, R)
    c.scale(1.0 / faces.HEAD_SHAPE[0], 1.0 / faces.HEAD_SHAPE[2])
    c.translate(-R, -R)
    if ext.get('nose'):
        pth = faces._path([(-0.09, my - 0.17), (0.09, my - 0.17), (0.0, my - 0.07)], True)
        c.drawPath(pth, faces._p(fill=ext['nose']))
        c.drawPath(pth, faces._p(None, stroke=ext['nose'], w=0.05 * R))
    if ext.get('whiskers'):
        wp = faces._p(None, stroke=faces.INK, w=0.014 * R)
        for sx in (-1, 1):
            for dy in (-0.05, 0.0, 0.05):
                c.drawLine(faces.X(sx * 0.27), faces.Y(my - 0.06 + dy), faces.X(sx * 0.62),
                           faces.Y(my - 0.12 + dy * 2.0), wp)
    if ext.get('wrinkles'):
        wp = faces._p(None, stroke='#B89A86', w=0.02 * R)
        for sx in (-1, 1):
            for k in range(2):
                c.drawArc(skia.Rect.MakeLTRB(faces.X(sx * 0.45 - 0.08), faces.Y(0.0 + k * 0.08),
                                             faces.X(sx * 0.45 + 0.08), faces.Y(0.12 + k * 0.08)),
                          200 if sx < 0 else -20, 140, False, wp)
    return arr2


faces.face_tex = face_tex


# =========================================================================== hair (equirect paint over the head)
_orig_hair = faces.hair_tex


def hair_tex(style='short', colr='#6B4A2E', seed=0, shine=None):
    if style != 'tiger':
        return _orig_hair(style, colr, seed=seed, shine=shine)
    az, pol = faces._angles()
    img = np.zeros(az.shape + (4,), np.float32)
    base = np.array(faces._rgb(colr)[:3], np.float32)
    m = np.zeros(az.shape, np.float32)
    px = math.pi / faces.HH * 1.5
    stripes = [(a, 0.2, 1.7, 0.2) for a in (1.0, 1.5, 2.05, 2.6)]
    stripes = [(s * a, p0, p1, w) for (a, p0, p1, w) in stripes for s in (-1, 1)] + [(math.pi, 0.15, 1.6, 0.2)]
    stripes += [(-0.3, 0.3, 0.78, 0.11), (0.0, 0.22, 0.72, 0.13), (0.3, 0.3, 0.78, 0.11)]
    for a0, p0, p1, w in stripes:
        u = np.clip((pol - p0) / (p1 - p0), 0, 1)
        inside = (pol >= p0) & (pol <= p1)
        ac = a0 + 0.12 * np.sin(u * 3.0)
        width = w * (1 - u) ** 0.7 + 0.01
        d = np.abs(np.angle(np.exp(1j * (az - ac)))) - width
        m = np.maximum(m, inside * np.clip(0.5 - d / px, 0, 1))
    img[..., :3] = base
    img[..., 3] = m * 255
    return img.clip(0, 255).astype(np.uint8)


faces.hair_tex = hair_tex


# =========================================================================== outfits
_orig_outfit = outfits.outfit_tex


def outfit_tex(kind='tee', top='#3C7AD8', bottom='#3A3A44', trim='#C8343A', extra=None):
    if kind != 'fur':
        return _orig_outfit(kind, top, bottom, trim, extra)
    ex = dict(extra or {})
    N, CX, P = outfits.N, outfits.CX, outfits.P
    arr = np.zeros((N, N, 4), np.uint8)
    s = skia.Surface(arr)
    c = s.getCanvas()
    c.clear(skia.Color(*faces._rgb(top)))
    if ex.get('belly'):
        c.drawOval(skia.Rect.MakeLTRB(CX - 210, 110, CX + 210, N + 160), P(ex['belly']))
    if ex.get('stripes'):
        for k in range(7):
            y = 120 + k * 120
            for sx in (-1, 1):
                for x0 in (CX + sx * 300, CX + sx * 420, CX + sx * 520):
                    pth = outfits.path([(x0, y), (x0 + sx * 40, y + 30, x0 + sx * 110, y + 20)], close=False)
                    c.drawPath(pth, P(ex['stripes'], stroke=30))
    if ex.get('spots'):
        rng = np.random.default_rng(7)
        for _ in range(26):
            x = rng.uniform(0, N)
            if abs(x - CX) < 230:
                continue
            c.drawCircle(x, rng.uniform(80, N - 80), rng.uniform(16, 26), P(ex['spots']))
    for x in (CX - 470, CX + 470):
        c.drawLine(x, 0, x, N, P(outfits.dk(top, 0.8), stroke=4))
    return arr[..., :3].copy()


outfits.outfit_tex = outfit_tex


# =========================================================================== the cast
LOOKS = {
    # ---- The Ten Suns (China)
    'archer': dict(hat='topknot', hat_col='#1E1A1C', hat_trim='#D23A2E', hair='short', hair_col='#1E1A1C',
                   outfit='robe', top='#B8402E', extra=dict(collar='#F4F0E6', sash='#3A2A22', hem='#6E2A1E'),
                   bottom='#3A2E28', build='tall', face=dict(brow_thick=1.15), seed=11),
    'emperor': dict(hat='emperor', hair='short', hair_col='#ECE8E0', outfit='robe', top='#E8B530',
                    extra=dict(collar='#C8342A', sash='#C8342A', hem='#C8342A'), build='big',
                    face=dict(mustache='walrus', mustache_col='#ECE8E0'), seed=13),
    'farmer1': dict(hat='douli', hat_col='#D8A447', hair='short', hair_col='#2A2020', outfit='robe', top='#4A78B0',
                    extra=dict(collar='#E8E2D4', sash='#3A2A22'), bottom='#3A3A44', build='regular', seed=15),
    'farmer2': dict(hat='douli', hat_col='#CDA055', hair='bob', hair_col='#1E1A1C', outfit='robe', top='#B84A5A',
                    extra=dict(collar='#F4F0E6', sash='#5A3A22'), build='short', seed=17),
    'farmer3': dict(hat=None, hair='short', hair_col='#2A2020', bun=True, outfit='robe', top='#5A8A4A',
                    extra=dict(collar='#F4F0E6', sash='#4A3A2A'), build='kid', seed=19),
    'minister': dict(hat='beret', hat_col='#1E1E28', hair='short', hair_col='#2A2020', outfit='robe', top='#3A5AA0',
                     extra=dict(collar='#F4F0E6', sash='#E8B83A', hem='#24488E'), build='coat',
                     face=dict(mustache='chevron'), seed=21),
    # ---- The Blue Jackal (India)
    'jackal': dict(skin='#C8965A', hat='jackal', hat_col='#C8965A', hat_trim='#7A4A2E', hair=None, outfit='fur',
                   top='#C8965A', extra=dict(belly='#EEDCBC'), build='slim', pants=False,
                   face=dict(nose='#2A1A14', muzzle='#EEDCBC', whiskers=True), seed=51),
    'jackal_blue': dict(skin='#3A78E8', hat='jackal', hat_col='#3A78E8', hat_trim='#1E3E9A', hair=None, outfit='fur',
                        top='#3A78E8', extra=dict(belly='#9CC2FF'), build='slim', pants=False,
                        face=dict(nose='#14204A', muzzle='#A8CAFF', whiskers=True), seed=51),
    'jackal_king': dict(skin='#3A78E8', hat='jackal_crown', hat_col='#3A78E8', hat_trim='#1E3E9A', hair=None,
                        outfit='fur', top='#3A78E8', extra=dict(belly='#9CC2FF'), build='slim', pants=False,
                        face=dict(nose='#14204A', muzzle='#A8CAFF', whiskers=True), seed=51),
    'pack1': dict(skin='#B8844C', hat='jackal', hat_col='#B8844C', hat_trim='#6A3E26', hair=None, outfit='fur',
                  top='#B8844C', extra=dict(belly='#E8D2B0'), build='slim', pants=False,
                  face=dict(nose='#2A1A14', muzzle='#E8D2B0', whiskers=True), seed=81),
    'pack2': dict(skin='#A87A4A', hat='jackal', hat_col='#A87A4A', hat_trim='#5A3420', hair=None, outfit='fur',
                  top='#A87A4A', extra=dict(belly='#E2CCA8'), build='regular', pants=False,
                  face=dict(nose='#2A1A14', muzzle='#E2CCA8', whiskers=True), seed=83),
    'lion': dict(skin='#E8A93A', hat='lion', hat_col='#B8561E', hat_trim='#E8A93A', hair=None, outfit='fur',
                 top='#E8A93A', extra=dict(belly='#F4D9A0'), build='big', pants=False,
                 face=dict(nose='#5A2E1E', muzzle='#F6E3BC', whiskers=True), seed=53),
    'tiger': dict(skin='#F08A2A', hat='round_ears', hat_col='#F08A2A', hat_trim='#FBEBD2', hair='tiger',
                  hair_col='#2A1A14', outfit='fur', top='#F08A2A', extra=dict(belly='#FBEBD2', stripes='#2A1A14'),
                  build='regular', pants=False,
                  face=dict(nose='#D8606A', muzzle='#FBEBD2', whiskers=True, cheek_stripes=True), seed=55),
    'elephant': dict(skin='#9AA2AC', hat='elephant', hat_col='#9AA2AC', hat_trim='#C8342A', hair=None, outfit='fur',
                     top='#9AA2AC', extra=dict(belly='#B4BCC4'), build='round', pants=False, face=dict(), seed=57),
    'dog1': dict(skin='#B07A48', hat='dog', hat_col='#6A4428', hair=None, outfit='fur', top='#B07A48',
                 extra=dict(belly='#E8D2B0'), build='regular', pants=False,
                 face=dict(nose='#2A1A14', muzzle='#E8D2B0'), seed=61),
    'dog2': dict(skin='#E8E0D0', hat='dog', hat_col='#4A3A30', hair=None, outfit='fur', top='#E8E0D0',
                 extra=dict(belly='#FFFFFF', spots='#4A3A30'), build='short', pants=False,
                 face=dict(nose='#2A1A14', muzzle='#FFFFFF'), seed=62),
    'monkey': dict(skin='#8A5A34', hat='monkey_ears', hat_col='#E8B898', hat_trim='#8A5A34', hair=None, outfit='fur',
                   top='#8A5A34', extra=dict(belly='#D8B890'), build='short', pants=False,
                   face=dict(muzzle='#E8C8A0', nose='#5A3A22'), seed=63),
    'deer': dict(skin='#C88A4E', hat='antlers', hat_col='#8A6A4A', hat_trim='#C88A4E', hair=None, outfit='fur',
                 top='#C88A4E', extra=dict(belly='#F0DCC0', spots='#F4E8D4'), build='slim', pants=False,
                 face=dict(nose='#2A1A14', muzzle='#F0DCC0'), seed=65),
    # ---- The Giant King (Norse)
    'thor': dict(hat='norse', hat_col='#8E949C', hat_trim='#C8963A', hair='short', hair_col='#C8502A',
                 outfit='robe', top='#3E6A4A', extra=dict(collar='#8A6440', sash='#5A3A22'), build='big',
                 face=dict(beard=True, beard_col='#C8502A', mustache='walrus', mustache_col='#C8502A', brow_thick=1.2),
                 seed=71),
    'giant_king': dict(skin='#A8CCE0', hat='giant_crown', hat_col='#4E525C', hat_trim='#7FD8F0', hair='long',
                       hair_col='#F2F4F8', outfit='robe', top='#2A3E6A',
                       extra=dict(collar='#E8E4DC', sash='#5A3A22', hem='#E8E4DC'), build='big',
                       face=dict(beard=True, beard_col='#F2F4F8', mustache='walrus', mustache_col='#F2F4F8'), seed=73),
    'giant1': dict(skin='#9EC0D8', hat='fur_hat', hat_col='#7A5A3E', hair='short', hair_col='#3A4A5A', outfit='robe',
                   top='#5A3A2A', extra=dict(collar='#7A5A3E', sash='#2A2A30'), build='round',
                   face=dict(beard=True, beard_col='#3A4A5A'), seed=75),
    'giant2': dict(skin='#B4D0E0', hat='helmet', hat_col='#8A9098', hair='short', hair_col='#D8DCE4', outfit='robe',
                   top='#4A5A3A', extra=dict(collar='#7A5A3E', sash='#5A3A22'), build='big',
                   face=dict(mustache='handlebar', mustache_col='#D8DCE4'), seed=77),
    'giant3': dict(skin='#94B8D2', hat=None, hair='curly', hair_col='#2A2E3A', outfit='robe', top='#6A2E3A',
                   extra=dict(collar='#C8B89A', sash='#2A2A30'), build='regular',
                   face=dict(beard=True, beard_col='#2A2E3A'), seed=79),
    'nanny': dict(hair='bob', hair_col='#C8C8D0', bun=True, hat=None, outfit='robe', top='#7A5A7A',
                  extra=dict(collar='#E8E2D4', hem='#5A3A5A'), build='short',
                  face=dict(blush=True, wrinkles=True), seed=85),
}
_PEOPLE = {}


def person(name):
    if name not in _PEOPLE:
        _PEOPLE[name] = people.Person(LOOKS[name])
    return _PEOPLE[name]


# =========================================================================== tails
def tail(lib, anchors, yaw, kind='bushy', col='#C8965A', t=0.0, tip=None, scale=1.0, wag=1.0, key='tail'):
    """A tail behind someone posed at this yaw (people face -Y at yaw 0): bushy (jackal), tuft (lion), striped
    (tiger), thin (elephant), curl (monkey), short (dog)."""
    back = np.array([-math.sin(yaw), math.cos(yaw), 0.0])
    side = np.array([math.cos(yaw), math.sin(yaw), 0.0])
    hip = np.asarray(anchors['hip'], float) + back * 0.12 * scale + np.array([0, 0, 0.02])
    sw = 0.12 * math.sin(t * 6.0) * wag
    if kind == 'bushy':
        pts = [hip, hip + back * 0.22 * scale + side * sw * 0.5 * scale + [0, 0, -0.05 * scale],
               hip + back * 0.42 * scale + side * sw * scale + [0, 0, -0.18 * scale]]
        rad = np.array([0.04, 0.075, 0.09, 0.07, 0.03]) * scale
        crv = geo.bezier(np.array(pts[0]), np.array(pts[1]), np.array(pts[2]), 5)
        items = [(lib.dynamic(f'{key}:{lib.limb_key()}', geo.tube(crv, rad, n=14, caps=True)), np.eye(4), _m(col))]
        if tip:
            items.append((lib.mesh('mc_tailtip', lambda: geo.sphere(1.0, 14, 10)),
                          chain(T(*crv[-1]), S(0.045 * scale)), _m(tip)))
        return items
    if kind in ('tuft', 'thin', 'striped', 'curl', 'short'):
        ln = dict(tuft=0.55, thin=0.35, striped=0.6, curl=0.5, short=0.22)[kind] * scale
        up = 0.28 if kind in ('tuft', 'curl', 'short') else 0.05
        n = 9
        crv = np.array([hip + back * ln * (k / (n - 1)) + side * sw * scale * (k / (n - 1)) ** 2 +
                        np.array([0, 0, (up * math.sin(k / (n - 1) * math.pi * 0.8) - 0.1 * (k / (n - 1))) * scale])
                        for k in range(n)])
        r = (0.022 if kind != 'striped' else 0.03) * scale
        items = [(lib.dynamic(f'{key}:{lib.limb_key()}', geo.tube(crv, r, n=10, caps=True)), np.eye(4), _m(col))]
        if kind == 'striped' and tip:
            for k in range(2, n - 1, 2):
                items.append((lib.mesh('mc_tail_band', lambda: geo.torus(1.0, 0.45, 16, 8)),
                              geo.frame_to(crv[k + 1] - crv[k - 1], crv[k]) @ S(r * 1.05), _m(tip)))
        if kind == 'tuft' and tip:
            items.append((lib.mesh('mc_tuft', lambda: geo.sphere(1.0, 14, 10)), chain(T(*crv[-1]), S(0.06 * scale)),
                          _m(tip)))
        return items
    return []


# =========================================================================== the ten suns
SUN_COL = '#FFD640'


def sun_head(lib, pos, r=1.0, face_yaw=0.0, t=0.0, expr='smug_grin', face_style=None, mouth=None, glow=1.0,
             seed=0, rays=True, look=(0.0, 0.0), spin=True, col=None):
    """One of the ten sun brothers: a glowing ball head with an ink face and a ring of flames. pos: centre; r: radius;
    face_yaw: which way the face looks (0 = -Y). Returns items (the additive glow is in sun_glow)."""
    fst = dict(face_style or {})
    blink = (t + seed * 1.37) % 3.9 < 0.12 and expr not in ('laugh', 'laughcry', 'happy', 'joy', 'sleep')
    fkey = lib.face(expr, fst, mouth, blink, None)
    hkey = lib.hair('none', '#000000', None)
    lib.mesh('head', people.head_mesh)
    HM = chain(T(*pos), Rz(face_yaw + look[0] * 0.6), Rx(-look[1] * 0.4), S(r), S(*faces.HEAD_SHAPE))
    items = [('head', HM, dict(head=dict(face=fkey, hair=hkey, skin=hexrgb(col or SUN_COL)), ink=0.0, edges=0.0,
                               spec=0.0, emit=(0.95 * glow, 0.55 * glow, 0.08 * glow), ramp=(-0.55, 0.75), sh_amt=0.0,
                               cast=False))]
    if rays:
        parts = lib.hat('sun_rays', '#FF9A2A', None)
        rot = Ry((t * 0.5 + seed) % (2 * math.pi)) if spin else np.eye(4)
        for mk, col, ex in parts:
            mm = dict(tint=hexrgb(col), edges=0.0, cast=False)
            mm.update(ex)
            mm['emit'] = tuple(v * glow for v in ex.get('emit', (1.5, 0.55, 0.05)))
            items.append((mk, chain(T(*pos), Rz(face_yaw), S(r)) @ rot, mm))
    return items


def scorch_sky(lib, key='mk_scorch_sky', top='#B8322A', mid='#E0602E', horizon='#FFB45A', below='#9A6A4A'):
    """A blazing equirectangular sky (orange overhead to pale yellow at the horizon), registered as a texture key to
    use as env['sky']."""
    if not lib.r.texture(key):
        w, h = 1024, 512
        el = (0.5 - (np.arange(h) + 0.5) / h)            # +0.5 straight up, 0 at the horizon
        cols = np.zeros((h, 3), np.float32)
        stops = [(0.5, top), (0.22, mid), (0.0, horizon), (-0.03, below), (-0.5, below)]
        for i in range(len(stops) - 1):
            a, ca = stops[i]
            b, cb = stops[i + 1]
            m = (el <= a) & (el >= b)
            u = ((a - el[m]) / (a - b))[:, None]
            cols[m] = np.array(hexrgb(ca)[:3], np.float32) * (1 - u) + np.array(hexrgb(cb)[:3], np.float32) * u
        arr = np.repeat(cols[:, None, :], w, axis=1)
        if arr.max() <= 1.0:
            arr = arr * 255
        lib.r.texture(key, np.dstack([arr, np.full((h, w), 255, np.float32)]).clip(0, 255).astype(np.uint8))
    return key


def sun_glow(lib, cam, pos, r=1.0, a=0.55, col=(1.0, 0.72, 0.25)):
    """The additive halo round a sun (a camera-facing sprite)."""
    import fx3d
    import stage
    m = lib.mesh('quad', lambda: geo.quad(1, 1))
    return (m, stage.billboard(cam, pos, r * 4.2), dict(mode='add', tex=fx3d._sprite_tex(lib, 'glow'), col=col, a=a))


# =========================================================================== creatures and props
def crow(lib, M, t=0.0, flap=1.0, eye='#FFFFFF'):
    """A three-legged golden crow (the sun's spirit), facing -Y, about 0.9 m long at scale 1."""
    M = np.asarray(M)
    g = _m(GOLD, spec=1.0, shin=40)
    items = [(lib.mesh('mc_crow_body', lambda: geo.ellipsoid(0.22, 0.34, 0.2, 28, 18)), M @ T(0, 0, 0.42), g),
             (lib.mesh('mc_crow_head', lambda: geo.sphere(0.16, 24, 16)), M @ T(0, -0.34, 0.6), g),
             (lib.mesh('mc_crow_beak', lambda: geo.xform(geo.cylinder(0.07, 0.2, 12, r2=0.0), Rx(math.pi / 2 + 0.25))),
              M @ T(0, -0.47, 0.57), _m('#E8782A', spec=0.6)),
             (lib.mesh('mc_crow_tail', lambda: geo.ellipsoid(0.13, 0.25, 0.04, 16, 10)), M @ chain(T(0, 0.38, 0.5),
                                                                                                   Rx(-0.4)), g)]
    for sx in (-1, 1):
        items.append((lib.mesh('mc_crow_eye', lambda: geo.sphere(0.055, 14, 10)), M @ T(sx * 0.09, -0.45, 0.66),
                      _m(eye, spec=0.5)))
        items.append((lib.mesh('mc_crow_pupil', lambda: geo.sphere(0.03, 12, 8)), M @ T(sx * 0.1, -0.5, 0.66),
                      _m('#1A1414')))
        a = (0.35 + 0.55 * math.sin(t * 18.0)) * flap
        items.append((lib.mesh('mc_crow_wing', lambda: geo.ellipsoid(0.32, 0.18, 0.03, 20, 10)),
                      M @ chain(T(sx * 0.2, 0.0, 0.52), Ry(sx * a), T(sx * 0.28, 0, 0)), g))
    for k, x in enumerate((-0.07, 0.0, 0.07)):       # three legs
        items.append((lib.mesh('mc_crow_leg', lambda: geo.cylinder(0.018, 0.26, 8)), M @ T(x, -0.02 + 0.04 * (k == 1),
                                                                                          0.0),
                      _m('#C8782A')))
    return items


def frame(fwd, up, origin):
    """A matrix whose local +Y points along fwd and +Z along up (made perpendicular), placed at origin."""
    y = np.asarray(fwd, float)
    y = y / np.linalg.norm(y)
    z = np.asarray(up, float) - y * np.dot(up, y)
    z = z / np.linalg.norm(z)
    x = np.cross(y, z)
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, y, z, origin
    return M


def bow(lib, M, draw=0.0):
    """A bow held upright at M: the grip at the origin, the arrow flying along +Y, the string pulled back toward -Y
    as draw goes 0..1. Returns (items, the string's middle in world space: where the arrow is nocked)."""
    M = np.asarray(M)
    pts = []
    for k in range(13):
        u = k / 12 * 2 - 1
        z = u * 0.62 * (1 - 0.06 * draw)
        y = -(0.16 + 0.06 * draw) * u * u + 0.03 * abs(u) ** 4        # the grip at the origin, the tips swept back
        pts.append((0.0, y, z))
    items = [(lib.dynamic(f'mc_bow:{lib.limb_key()}', geo.tube(pts, 0.022, n=8, caps=True)), M, _m('#6A3A22', spec=0.3)),
             (lib.mesh('mc_bow_grip', lambda: geo.cylinder(0.03, 0.14, 10, z0=-0.07)), M, _m('#C8342A'))]
    top, bot = np.array(pts[-1]), np.array(pts[0])
    mid = np.array([0.0, top[1] - 0.5 * draw, 0.0])
    items.append((lib.dynamic(f'mc_string:{lib.limb_key()}', geo.tube([top, mid, bot], 0.005, n=5, caps=False)), M,
                  _m('#F4F0E6')))
    return items, (M @ np.r_[mid, 1.0])[:3]


def arrow(lib, M, glow=0.0):
    """An arrow along +Y from its nock at the origin, 0.9 m long."""
    M = np.asarray(M)
    items = [(lib.mesh('mc_arrow_shaft', lambda: geo.xform(geo.cylinder(0.011, 0.84, 8), Rx(-math.pi / 2))), M,
              _m('#C89A5A')),
             (lib.mesh('mc_arrow_tip', lambda: geo.xform(geo.cylinder(0.03, 0.1, 10, r2=0.0), chain(T(0, 0.84, 0),
                                                                                                Rx(-math.pi / 2)))),
              M, _m('#B8BCC4', spec=1.0, emit=(1.6 * glow, 1.1 * glow, 0.4 * glow)))]
    for k in range(3):
        a = k / 3 * 2 * math.pi
        items.append((lib.mesh('mc_arrow_fletch', lambda: geo.box(0.004, 0.14, 0.045, center=(0, 0.09, 0.028))),
                      M @ Ry(a), _m('#E8E4DA')))
    return items


def quiver(lib, M, n=3):
    """A red quiver worn on the back (M at its bottom), with n arrows' fletching sticking out."""
    M = np.asarray(M)
    items = [(lib.mesh('mc_quiver', lambda: geo.cylinder(0.065, 0.5, 16)), M, _m('#8A2A22')),
             (lib.mesh('mc_quiver_band', lambda: geo.cylinder(0.068, 0.04, 16, z0=0.42)), M, _m(GOLD, spec=0.8))]
    for k in range(n):
        x = (k - (n - 1) / 2) * 0.035
        items.append((lib.mesh('mc_qarrow', lambda: geo.cylinder(0.008, 0.2, 6, z0=0.45)), M @ T(x, 0, 0),
                      _m('#C89A5A')))
        items.append((lib.mesh('mc_qfletch', lambda: geo.box(0.04, 0.005, 0.09, center=(0, 0, 0.62))),
                      M @ T(x, 0, 0), _m('#F4F0E6')))
    return items


def hammer(lib, M):
    """Thor's hammer: a short wrapped handle and a squat iron head with flared faces (grip at M, head up +Z)."""
    M = np.asarray(M)
    head = geo.merge(geo.xform(geo.cylinder(0.11, 0.34, 20, z0=-0.17), Ry(math.pi / 2)),
                     *[geo.xform(geo.cylinder(0.14, 0.05, 20, z0=0.0), chain(T(sx * 0.17, 0, 0), Ry(sx * math.pi / 2)))
                       for sx in (-1, 1)])
    return [(lib.mesh('mc_ham_handle', lambda: geo.cylinder(0.025, 0.36, 10, z0=-0.08)), M, _m('#5A3A22')),
            (lib.mesh('mc_ham_head', lambda: head), M @ T(0, 0, 0.36), _m('#8E949C', spec=0.9, shin=40)),
            (lib.mesh('mc_ham_pommel', lambda: geo.sphere(0.035, 10, 8)), M @ T(0, 0, -0.09), _m('#C8963A'))]


def horn(lib, M, length=1.0, fill=0.9):
    """A long curved drinking horn: mouth at M, curling down along +Y, gold rim; fill 0..1 of mead in the mouth."""
    M = np.asarray(M)
    n = 14
    pts, rad = [], []
    for k in range(n):
        u = k / (n - 1)
        pts.append((0.0, u * 0.55 * length, -0.35 * length * u * u))
        rad.append(0.1 * (1 - u) ** 0.8 + 0.012)
    items = [(lib.mesh(f'mc_horn:{length}', lambda: geo.tube(pts, np.array(rad), n=16, caps=True)), M,
              _m('#E8D8B0', spec=0.4)),
             (lib.mesh('mc_horn_rim', lambda: geo.xform(geo.torus(0.1, 0.018, 24, 8), Rx(math.pi / 2 - 0.1))), M,
              _m(GOLD, spec=1.0))]
    if fill > 0:
        items.append((lib.mesh('mc_horn_mead', lambda: geo.xform(geo.disc(0.092, 20), chain(T(0, 0.01, 0),
                                                                                       Rx(math.pi / 2 - 0.1)))),
                      M, _m('#C8862A', spec=0.8, edges=0.0)))
    return items


def cane(lib, M):
    M = np.asarray(M)
    return [(lib.dynamic(f'mc_cane:{lib.limb_key()}', geo.tube([(0, 0, 0), (0, 0, 0.85), (0.05, 0, 0.95),
                                                                 (0.12, 0, 0.92)], 0.015, n=8)), M, _m('#6A4428'))]


def cat(lib, M, t=0.0, lift=0.0, arch=0.0, look=0.0, col='#8E8E98', belly='#E8E4DC', s=1.0, paw_lift=0.0):
    """The giant king's grey cat, standing on all fours, facing -Y, about 1.1 m to the shoulder at s=1.
    arch 0..1 humps its back up (Thor pulling it); paw_lift 0..1 raises its front right paw off the floor."""
    M = np.asarray(M) @ S(s)
    body_z = 0.95 + 0.55 * arch
    items = []
    grey = _m(col, spec=0.05)
    bm = geo.ellipsoid(0.42, 0.85, 0.38, 32, 20)
    items.append((lib.mesh('mc_cat_body', lambda: bm), M @ chain(T(0, 0.15, body_z), Rx(0.0), S(1.0, 1.0,
                                                                                               1.0 + 0.35 * arch)),
                  grey))
    items.append((lib.mesh('mc_cat_chest', lambda: geo.ellipsoid(0.3, 0.3, 0.32, 20, 14)),
                  M @ T(0, -0.52, body_z - 0.05), _m(belly)))
    head = chain(T(0, -0.78, body_z + 0.42 - 0.2 * arch), Rz(look))
    items.append((lib.mesh('mc_cat_head', lambda: geo.sphere(0.36, 28, 18)), M @ head @ S(1.08, 0.95, 0.92), grey))
    for sx in (-1, 1):
        items.append((lib.mesh('mc_cat_ear', lambda: geo.xform(geo.cylinder(0.14, 0.26, 12, r2=0.0), S(1, 0.5, 1))),
                      M @ head @ chain(T(sx * 0.2, 0.02, 0.24), Ry(sx * 0.35)), grey))
        items.append((lib.mesh('mc_cat_eye', lambda: geo.sphere(0.1, 18, 12)), M @ head @ T(sx * 0.13, -0.3, 0.07),
                      _m('#F4F0D8', spec=0.6)))
        items.append((lib.mesh('mc_cat_pupil', lambda: geo.ellipsoid(0.035, 0.03, 0.07, 12, 8)),
                      M @ head @ T(sx * 0.13, -0.39, 0.07), _m('#141414')))
        for k in range(2):
            items.append((lib.mesh('mc_cat_whisk', lambda: geo.xform(geo.cylinder(0.006, 0.32, 6), Ry(math.pi / 2))),
                          M @ head @ chain(T(sx * 0.08, -0.33, -0.08 - 0.04 * k), Rz(sx * (0.15 + 0.1 * k)),
                                           S(sx, 1, 1)), _m('#F4F4F4')))
    items.append((lib.mesh('mc_cat_nose', lambda: geo.sphere(0.04, 12, 8)), M @ head @ T(0, -0.35, -0.04),
                  _m('#E07A8A')))
    for (lx, ly, front) in ((-0.22, -0.55, True), (0.22, -0.55, True), (-0.22, 0.65, False), (0.22, 0.65, False)):
        up = paw_lift if (front and lx > 0) else 0.0
        top = np.array([lx, ly, body_z - 0.2])
        foot = np.array([lx, ly - 0.05 * up, 0.06 + 0.4 * up])
        items.append((lib.dynamic(f'mc_cat_leg:{lib.limb_key()}', geo.tube([top, (top + foot) / 2 + [0, -0.03, 0], foot],
                                                                            0.09, n=12, caps=True)), M, grey))
        items.append((lib.mesh('mc_cat_paw', lambda: geo.ellipsoid(0.11, 0.13, 0.07, 14, 10)), M @ T(*foot),
                      _m(belly)))
    tpts = [np.array([0, 0.95, body_z + 0.1]), np.array([0.2 * math.sin(t * 2), 1.4, body_z + 0.5]),
            np.array([0.35 * math.sin(t * 2 + 1), 1.35, body_z + 1.1])]
    items.append((lib.dynamic(f'mc_cat_tail:{lib.limb_key()}', geo.tube(geo.bezier(*tpts, 10), 0.07, n=12, caps=True)),
                  M, grey))
    return items
