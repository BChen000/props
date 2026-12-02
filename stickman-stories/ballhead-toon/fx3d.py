"""fx3d: the cartoon effects of the reference (GJ's cheese-and-pirates Short, Dec 1 2026) for the toon ball-head look:
3D smoke puffs with ink outlines, white impact stars, a yellow radial burst behind a hit, sparks, flames, falling snow,
floating dust, and swarms of 3D bees. Each function returns toon3d items and/or sprites for stage.shoot.

  puffs(lib, center, t, n=6, size=0.25, seed=0, col='#FFFFFF')          -> items: a cloud of puffs that swells and pops
  star(lib, cam, pos, size, t=1.0, spin=0.0)                              -> sprites: a white impact star
  burst(lib, cam, at, dist=6.0, size=30.0, t=0.0, col='#FFD23A')          -> sprites: a radial burst wall behind `at`
  particles(lib, key, cam, pts, size, col, mode='alpha', tex=None)        -> sprites: camera-facing quads (one mesh)
  snow(lib, cam, t, center, n=500, area=(14, 14, 9), tint=(1, 1, 1))      -> sprites: drifting flakes
  dust(lib, cam, t, center, n=120, area=(6, 4, 3))                        -> sprites: glowing motes (add)
  flame(lib, cam, pos, t, size=0.35, seed=0)                              -> sprites: a flickering cartoon flame + glow
  bees(lib, key, pos, heading, t, s=1.0)                                   -> items: 3D bees (one mesh, inked)
  swarm(n, t, center, radius, seed=0, speed=1.0, spread=1.0)             -> (positions, headings) for bees()
"""
import math

import numpy as np
import skia

import geo
import people
from geo import T, S, Rz, chain, hexrgb

BEE_LEN = 0.075               # a cartoon bee, ~7.5 cm long (s=1)
YELLOW = '#F6C21C'
INK = '#1C1410'


def cam_axes(cam):
    from toon3d import look_at
    V = look_at(cam['eye'], cam['target'], cam.get('up', (0, 0, 1)), cam.get('roll', 0.0))
    return V[0, :3], V[1, :3], -V[2, :3]


# ---------------------------------------------------------------- puffs
def puffs(lib, center, t, n=6, size=0.25, seed=0, col='#FFFFFF', life=0.9, rise=0.4, spread=1.0, ink=0.006):
    """A cloud of cartoon smoke puffs (3D, white, inked) that swell out from center over `life` seconds and pop away.
    t: seconds since the puff started (nothing before 0 or after life)."""
    if t < 0 or t > life:
        return []
    rng = np.random.default_rng(seed)
    items = []
    for k in range(n):
        d = rng.normal(0, 1, 3)
        d[2] = abs(d[2]) * 0.6
        d /= max(np.linalg.norm(d), 1e-6)
        delay = rng.uniform(0, 0.25) * life
        u = (t - delay) / (life - delay)
        if u <= 0 or u >= 1:
            continue
        grow = 1 - (1 - min(1.0, u * 3.0)) ** 3
        shrink = 1.0 if u < 0.7 else max(0.0, 1 - (u - 0.7) / 0.3)
        r = size * rng.uniform(0.6, 1.1) * grow * shrink
        if r < 0.004:
            continue
        p = np.asarray(center, float) + d * size * spread * (0.6 + 1.6 * u) + np.array([0, 0, rise * u])
        m = lib.mesh(f'puff:{k % 4}', lambda k=k: people.puff_mesh(k % 4 + 1))
        items.append((m, chain(T(*p), Rz(rng.uniform(0, 6) + u), S(r)), dict(tint=hexrgb(col), ink=ink, edges=1.0,
                                                                         cast=False, spec=0.0, rim=0.15)))
    return items


# ---------------------------------------------------------------- 2D sprites
_TEX = {}


def _sprite_tex(lib, name):
    key = f'fxtex:{name}'
    if lib.r.texture(key):
        return key
    S_ = 256
    arr = np.zeros((S_, S_, 4), np.uint8)
    s = skia.Surface(arr)
    c = s.getCanvas()
    cx = cy = S_ / 2
    ink = skia.Paint(AntiAlias=True, Color=skia.Color(28, 20, 16, 255), Style=skia.Paint.kStroke_Style, StrokeWidth=10,
                     StrokeJoin=skia.Paint.kRound_Join)
    if name == 'star':                 # the reference's impact star: white, eight jagged points, an ink outline
        p = skia.Path()
        for k in range(16):
            a = k / 16 * 2 * math.pi - math.pi / 2
            r = (S_ * 0.46 if k % 2 == 0 else S_ * 0.2) * (1.0 if k % 4 else 1.0)
            if k % 4 == 2:
                r *= 0.78
            x, y = cx + r * math.cos(a), cy + r * math.sin(a)
            p.moveTo(x, y) if k == 0 else p.lineTo(x, y)
        p.close()
        c.drawPath(p, skia.Paint(AntiAlias=True, Color=skia.Color(255, 255, 255, 255)))
        c.drawPath(p, ink)
        c.drawCircle(cx, cy, S_ * 0.09, skia.Paint(AntiAlias=True, Color=skia.Color(255, 236, 140, 255)))
    elif name == 'flame':              # a stylized flame: orange outside, yellow, a white-hot core
        for col, sc in (((240, 90, 30, 255), 1.0), ((255, 170, 40, 255), 0.72), ((255, 236, 150, 255), 0.45)):
            p = skia.Path()
            p.moveTo(cx, S_ * (0.04 + (1 - sc) * 0.5))
            p.cubicTo(cx + S_ * 0.12 * sc, S_ * 0.35, cx + S_ * 0.42 * sc, S_ * 0.55, cx + S_ * 0.3 * sc, S_ * 0.8)
            p.cubicTo(cx + S_ * 0.2 * sc, S_ * 0.97, cx - S_ * 0.2 * sc, S_ * 0.97, cx - S_ * 0.3 * sc, S_ * 0.8)
            p.cubicTo(cx - S_ * 0.42 * sc, S_ * 0.55, cx - S_ * 0.1 * sc, S_ * 0.4, cx, S_ * (0.04 + (1 - sc) * 0.5))
            c.drawPath(p, skia.Paint(AntiAlias=True, Color=skia.Color(*col)))
    elif name == 'burst':              # a radial burst: alternating rays of two yellows, white in the middle
        for k in range(36):
            a0, a1 = k / 36 * 2 * math.pi, (k + 1) / 36 * 2 * math.pi
            p = skia.Path()
            p.moveTo(cx, cy)
            p.lineTo(cx + S_ * math.cos(a0), cy + S_ * math.sin(a0))
            p.lineTo(cx + S_ * math.cos(a1), cy + S_ * math.sin(a1))
            p.close()
            col = (255, 214, 58, 255) if k % 2 else (255, 236, 120, 255)
            c.drawPath(p, skia.Paint(AntiAlias=True, Color=skia.Color(*col)))
        g = skia.GradientShader.MakeRadial(skia.Point(cx, cy), S_ * 0.2,
                                           [skia.Color(255, 255, 245, 255), skia.Color(255, 250, 200, 0)])
        c.drawCircle(cx, cy, S_ * 0.2, skia.Paint(AntiAlias=True, Shader=g))
    elif name == 'spark':              # a bright streak
        g = skia.GradientShader.MakeLinear([skia.Point(cx, 0), skia.Point(cx, S_)],
                                           [skia.Color(255, 250, 220, 0), skia.Color(255, 250, 220, 255),
                                            skia.Color(255, 200, 80, 0)])
        c.drawRoundRect(skia.Rect.MakeLTRB(cx - 10, 4, cx + 10, S_ - 4), 10, 10, skia.Paint(AntiAlias=True, Shader=g))
    elif name == 'flake':
        g = skia.GradientShader.MakeRadial(skia.Point(cx, cy), S_ * 0.5,
                                           [skia.Color(255, 255, 255, 255), skia.Color(255, 255, 255, 230),
                                            skia.Color(255, 255, 255, 0)], [0.0, 0.45, 1.0])
        c.drawCircle(cx, cy, S_ * 0.5, skia.Paint(AntiAlias=True, Shader=g))
    lib.r.texture(key, arr, repeat=False)
    return key


def star(lib, cam, pos, size, t=1.0, spin=0.0):
    """The impact star: pops up over 0.06 s, holds, shrinks after 0.25 s, gone at 0.35 s."""
    if t < 0 or t > 0.35:
        return []
    from stage import billboard
    k = min(1.0, t / 0.06) * (1.0 if t < 0.25 else max(0.0, 1 - (t - 0.25) / 0.1))
    m = lib.mesh('quad', lambda: geo.quad(1, 1))
    return [(m, billboard(cam, pos, size * (0.6 + 0.4 * k) * k, spin=spin + t * 2), dict(mode='alpha',
                                                                                      tex=_sprite_tex(lib, 'star')))]


def burst(lib, cam, at, dist=6.0, size=30.0, t=0.0, col=None):
    """The reference's slap frame: a huge yellow radial burst standing behind `at` (dist metres further from the
    camera), turning slowly; everything nearer than it stays in front."""
    from stage import billboard
    eye = np.asarray(cam['eye'], float)
    d = np.asarray(at, float) - eye
    d /= np.linalg.norm(d)
    pos = np.asarray(at, float) + d * dist
    m = lib.mesh('quad', lambda: geo.quad(1, 1))
    tint = (1, 1, 1) if col is None else tuple(hexrgb(col))
    return [(m, billboard(cam, pos, size, spin=t * 0.6), dict(mode='alpha', tex=_sprite_tex(lib, 'burst'), col=tint))]


def particles(lib, key, cam, pts, size, col=(1, 1, 1), mode='alpha', tex='flake', a=1.0, stretch=None):
    """Many camera-facing quads in one mesh (one draw). pts (N, 3); size scalar or (N,); col (3,) or (N, 3);
    stretch (N, 3) world vectors to streak each quad along (sparks, rain)."""
    pts = np.asarray(pts, float).reshape(-1, 3)
    if len(pts) == 0:
        return []
    r_, u_, f_ = cam_axes(cam)
    sz = np.broadcast_to(np.asarray(size, float), (len(pts),))[:, None]
    n = len(pts)
    if stretch is None:
        a_ = r_[None] * sz * 0.5
        b_ = u_[None] * sz * 0.5
        c0 = pts - a_ - b_
        c1 = pts + a_ - b_
        c2 = pts + a_ + b_
        c3 = pts - a_ + b_
    else:
        st = np.asarray(stretch, float).reshape(-1, 3)
        side = np.cross(st, f_[None])
        side /= np.maximum(np.linalg.norm(side, axis=1, keepdims=True), 1e-9)
        side *= sz * 0.5
        c0, c1, c2, c3 = pts - side - st * 0.5, pts + side - st * 0.5, pts + side + st * 0.5, pts - side + st * 0.5
    P = np.stack([c0, c1, c2, c3], 1).reshape(-1, 3)
    U = np.tile(np.array([[0, 0], [1, 0], [1, 1], [0, 1]], float), (n, 1))
    N = np.tile(-f_[None], (4 * n, 1))
    base = (np.arange(n) * 4)[:, None]
    I = np.concatenate([base + np.array([0, 1, 2]), base + np.array([0, 2, 3])], 0)
    C = np.broadcast_to(np.asarray(col, float).reshape(-1, 3), (n, 3))
    C = np.repeat(C, 4, axis=0)
    m = geo.mesh(P, N, U, I, col=C)
    mk = lib.dynamic(f'parts:{key}', m)
    d = dict(mode=mode, a=a, col=(1, 1, 1))
    if tex:
        d['tex'] = _sprite_tex(lib, tex)
    else:
        d['soft'] = 1.0
    return [(mk, np.eye(4), d)]


def snow(lib, cam, t, center, n=900, area=(14.0, 14.0, 9.0), tint=(0.85, 0.9, 1.0), size=0.028, wind=(1.2, 0.4),
         seed=3, key='snow'):
    rng = np.random.default_rng(seed)
    base = rng.uniform(-0.5, 0.5, (n, 3)) * np.asarray(area)
    speed = rng.uniform(0.8, 1.6, n)
    ph = rng.uniform(0, 6.28, n)
    p = base.copy()
    p[:, 2] = (base[:, 2] - speed * t) % area[2] - area[2] / 2
    p[:, 0] += wind[0] * t * speed % area[0] + 0.15 * np.sin(t * 2 + ph)
    p[:, 1] += wind[1] * t
    p[:, 0] = (p[:, 0] + area[0] / 2) % area[0] - area[0] / 2
    p[:, 1] = (p[:, 1] + area[1] / 2) % area[1] - area[1] / 2
    p += np.asarray(center, float)
    return particles(lib, key, cam, p, size * rng.uniform(0.6, 1.4, n), col=tint, tex='flake')


def dust(lib, cam, t, center, n=120, area=(6.0, 4.0, 3.0), seed=4, size=0.025, col=(1.0, 0.85, 0.55), key='dust'):
    rng = np.random.default_rng(seed)
    base = rng.uniform(-0.5, 0.5, (n, 3)) * np.asarray(area)
    ph = rng.uniform(0, 6.28, (n, 3))
    p = base + 0.12 * np.sin(t * 0.7 + ph) + np.asarray(center, float)
    return particles(lib, key, cam, p, size * rng.uniform(0.5, 1.5, n), col=col, mode='add', tex='flake', a=0.8)


def flame(lib, cam, pos, t, size=0.35, seed=0, glow=True, tint=(1, 1, 1)):
    from stage import billboard
    rng = np.random.default_rng(seed)
    ph = rng.uniform(0, 6.28)
    fl = 1.0 + 0.12 * math.sin(t * 17 + ph) + 0.08 * math.sin(t * 29 + ph * 2)
    m = lib.mesh('quad', lambda: geo.quad(1, 1))
    p = np.asarray(pos, float) + np.array([0, 0, size * 0.42 * fl])
    out = [(m, billboard(cam, p, size * fl, aspect=0.75, spin=0.08 * math.sin(t * 9 + ph)),
            dict(mode='alpha', tex=_sprite_tex(lib, 'flame'), col=tuple(tint)))]
    if glow:
        out.append((m, billboard(cam, p, size * 3.2), dict(mode='add', col=(1.0, 0.55, 0.2), a=0.35, soft=1.0)))
    return out


def sparks(lib, cam, t, origin, n=40, seed=5, speed=3.0, life=0.5, size=0.03, key='sparks'):
    if t < 0 or t > life:
        return []
    rng = np.random.default_rng(seed)
    v = rng.normal(0, 1, (n, 3))
    v[:, 2] = np.abs(v[:, 2]) + 0.3
    v /= np.linalg.norm(v, axis=1, keepdims=True)
    v *= speed * rng.uniform(0.5, 1.2, (n, 1))
    p = np.asarray(origin, float) + v * t + np.array([0, 0, -4.0]) * t * t * 0.5
    return particles(lib, key, cam, p, size, col=(1.0, 0.85, 0.4), mode='add', tex='spark', stretch=v * 0.06)


# ---------------------------------------------------------------- bees
_BEE = {}


def _bee_parts():
    """One bee (pointing +X, centre at the origin), and its two wings, as vertex-coloured meshes."""
    if _BEE:
        return _BEE['body'], _BEE['wing']
    L = BEE_LEN
    body = geo.ellipsoid(L * 0.5, L * 0.36, L * 0.36, 18, 12)
    x = body['pos'][:, 0] / (L * 0.5)
    stripe = (np.sin((x + 0.15) * math.pi * 2.6) > 0.25) & (x > -0.75)
    col = np.where(stripe[:, None], np.array(hexrgb(INK)), np.array(hexrgb(YELLOW)))
    body = dict(body, col=col.astype(np.float32))
    head = geo.paint(geo.xform(geo.sphere(L * 0.23, 12, 8), T(L * 0.52, 0, L * 0.04)), hexrgb(INK))
    sting = geo.paint(geo.xform(geo.cylinder(L * 0.07, L * 0.16, 8, r2=0.0), chain(T(-L * 0.48, 0, 0),
                                                                                    geo.frame_to((-1, 0, 0)))),
                      hexrgb(INK))
    eyes = geo.paint(geo.merge(geo.xform(geo.sphere(L * 0.075, 8, 6), T(L * 0.68, -L * 0.1, L * 0.1)),
                               geo.xform(geo.sphere(L * 0.075, 8, 6), T(L * 0.68, L * 0.1, L * 0.1))), (1, 1, 1))
    _BEE['body'] = geo.merge(body, head, sting, eyes)
    _BEE['wing'] = geo.paint(geo.ellipsoid(L * 0.22, L * 0.42, L * 0.03, 12, 6), (0.92, 0.97, 1.0))
    return _BEE['body'], _BEE['wing']


def bees(lib, key, pos, heading, t, s=1.0, flap=38.0):
    """3D cartoon bees: striped yellow bodies, black heads, white eyes, flapping wings. pos (N, 3), heading (N, 3)
    (direction of flight). One dynamic mesh, inked."""
    pos = np.asarray(pos, float).reshape(-1, 3)
    if len(pos) == 0:
        return []
    hd = np.asarray(heading, float).reshape(-1, 3)
    body, wing = _bee_parts()
    parts = []
    for i, (p, h) in enumerate(zip(pos, hd)):
        hx = h / max(np.linalg.norm(h), 1e-9)
        side = np.cross([0, 0, 1.0], hx)
        if np.linalg.norm(side) < 1e-6:
            side = np.array([0, 1.0, 0])
        side /= np.linalg.norm(side)
        up = np.cross(hx, side)
        R = np.eye(4)
        R[:3, 0], R[:3, 1], R[:3, 2], R[:3, 3] = hx * s, side * s, up * s, p
        parts.append(geo.xform(body, R))
        a = 0.6 * math.sin(t * flap + i * 1.7)
        for sy in (-1, 1):
            W = R @ chain(T(-BEE_LEN * 0.05, sy * BEE_LEN * 0.22, BEE_LEN * 0.3), geo.Rx(sy * (0.5 + a)),
                          T(0, sy * BEE_LEN * 0.36, 0))
            parts.append(geo.xform(wing, W))
    m = geo.merge(*parts)
    mk = lib.dynamic(f'bees:{key}', m)
    return [(mk, np.eye(4), dict(ink=0.0035 * s, edges=0.0, spec=0.4, shin=30, cast=False, ink_px=1.2))]


def swarm(n, t, center, radius, seed=0, speed=1.0, spread=1.0, drift=(0, 0, 0)):
    """Bee positions buzzing round center in loose loops (radius metres), with headings along their motion."""
    rng = np.random.default_rng(seed)
    c = np.asarray(center, float)
    ph = rng.uniform(0, 6.28, (n, 3))
    fr = rng.uniform(0.6, 1.4, (n, 3)) * speed * 2.2
    rr = radius * rng.uniform(0.3, 1.0, (n, 1)) * spread
    def at(tt):
        q = np.sin(tt * fr + ph)
        return c + q * rr * np.array([1.0, 1.0, 0.6]) + np.asarray(drift, float) * tt
    p0, p1 = at(t), at(t + 0.03)
    return p0, p1 - p0
