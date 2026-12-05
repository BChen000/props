"""The Ten Suns: one scene per narration line, cut like The Pearl Vase (a new set-up every 1-2 s on the caption beats,
slow push-ins and drifts) in its no-outline look.

Places (metres, Z up): the valley at the origin (village, fields, river, far mountains; green, then scorched), the
summit at SUM (a rocky peak over a sea of clouds, where the archer shoots), the Fusang tree at FU (the giant tree at
the edge of the world where the suns rest, on an island in the sea), and the emperor's hall (../pearl-vase's hall).
Each scene is dict(set=..., draw=fn); fn(lib, t, x, st) returns a shot dict for ../ballhead-toon/episode3d.py.
"""
import importlib.util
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


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


PV = _load('pv_props', os.path.join(HERE, '..', 'pearl-vase', 'props.py'))
_m = MC._m

# ---------------------------------------------------------------- places
SUM = np.array([1000.0, 0.0, 0.0])            # the archer's summit (he faces +Y)
FU = np.array([2000.0, 0.0, 0.0])             # the Fusang tree's island
HX, HY = PV.HALL
TX, TY = PV.THRONE
SUN_R_SKY, SUN_R_SUM = 7.0, 5.0
# where the ten suns hang over the valley / in front of the summit: (x, depth, z) offsets from a centre
OFF = [(-64, 6, 10), (-48, -4, 24), (-32, 8, 4), (-16, -2, 20), (0, 4, 6), (16, -6, 22), (32, 2, 2), (48, -2, 18),
       (64, 6, 8), (8, 10, 34)]
SKY_C = np.array([0.0, 170.0, 70.0])
SUM_C = SUM + np.array([0.0, 120.0, 34.0])
ORDER = [3, 6, 1, 8, 0, 5, 9, 2, 7]           # the order he shoots them in; sun 4 (the middle one) is left
LAST = 4
EXPR_IDLE = ['smug_grin', 'laugh', 'wide_grin', 'smug', 'laugh', 'grin', 'smug_grin', 'laugh', 'wide_grin', 'grin']

# ---------------------------------------------------------------- lights
stage.LIGHT['ts_day'] = dict(sun_dir=(-0.35, 0.45, 0.82), sun_col=(1.8, 1.62, 1.32), amb_top=(0.36, 0.44, 0.64),
                             amb_bot=(0.28, 0.24, 0.18), sky='toon:day', fog_col=(0.62, 0.76, 0.95), fog_d=0.004,
                             fog_start=40, fog_max=0.55, ramp=(-0.45, 0.85), shadow=dict(radius=12.0, soft=2.2))
stage.LIGHT['ts_dawn'] = dict(sun_dir=(0.2, 0.7, 0.45), sun_col=(2.2, 1.6, 1.1), amb_top=(0.46, 0.42, 0.66),
                              amb_bot=(0.36, 0.26, 0.24), sky='toon:dawn', fog_col=(0.9, 0.7, 0.7), fog_d=0.004,
                              fog_start=40, fog_max=0.6, ramp=(-0.45, 0.85), shadow=dict(radius=16.0, soft=2.4))
stage.LIGHT['ts_scorch'] = dict(sun_dir=(0.0, 0.62, 0.78), sun_col=(2.4, 1.6, 0.85), amb_top=(0.62, 0.42, 0.3),
                                amb_bot=(0.42, 0.24, 0.14), sky='toon:dawn', fog_col=(0.95, 0.55, 0.32), fog_d=0.002,
                                fog_start=60, fog_max=0.18, ramp=(-0.45, 0.85), shadow=dict(radius=12.0, soft=2.0),
                                head_lit_mul=1.1)
stage.LIGHT['ts_dusk'] = dict(sun_dir=(0.1, 0.8, 0.3), sun_col=(2.2, 1.3, 0.8), amb_top=(0.4, 0.34, 0.6),
                              amb_bot=(0.3, 0.2, 0.2), sky='sky:dusk', fog_col=(0.85, 0.55, 0.55), fog_d=0.001,
                              fog_start=80, fog_max=0.12, ramp=(-0.45, 0.85), shadow=dict(radius=12.0, soft=2.4))
stage.LIGHT['ts_hall'] = dict(sun_dir=(-0.55, -0.25, 0.78), sun_col=(1.25, 1.02, 0.78), amb_top=(0.52, 0.42, 0.36),
                              amb_bot=(0.30, 0.20, 0.15), sky=None, fog_col=(0.30, 0.20, 0.14), fog_d=0.02,
                              fog_start=10, fog_max=0.35, ramp=(-0.45, 0.85), rim=0.25, rim_col=(1.0, 0.8, 0.55),
                              shadow=dict(radius=9.0, soft=2.4), head_lit_mul=1.15, head_shade_mul=1.1)


# ---------------------------------------------------------------- sets
def _plane(lib, key, w, d, center, **mat):
    return (lib.mesh(key, lambda: geo.plane(w, d, 1, 1, center=center)), np.eye(4), mat)


def _cone_mtn(r, h, seed=0, n=40):
    rng = np.random.default_rng(seed)
    prof = [(0.0, h)]
    for k in range(1, 9):
        u = k / 8
        prof.append((r * u * (1 + rng.uniform(-0.08, 0.08)), h * (1 - u ** 1.25) + rng.uniform(-0.03, 0.03) * h))
    prof.append((0.0, 0.0))
    return geo.lathe(prof, n=n)


def crops(lib, x0, y0, nx, ny, dry=False):
    key = f'ts_crops:{x0}:{y0}:{nx}:{ny}:{dry}'

    def build():
        rng = np.random.default_rng(int(abs(x0 * 7 + y0)))
        parts = []
        for i in range(nx):
            for j in range(ny):
                x, y = x0 + i * 0.55 + rng.uniform(-0.08, 0.08), y0 + j * 0.9
                h = rng.uniform(0.55, 0.8) * (0.7 if dry else 1.0)
                lean = rng.uniform(0.25, 0.7) if dry else rng.uniform(-0.08, 0.08)
                c = geo.xform(geo.cylinder(0.09, h, 7, r2=0.01), chain(T(x, y, 0), Rx(lean), Rz(rng.uniform(0, 6))))
                parts.append(c)
        return geo.merge(*parts)
    return [(lib.mesh(key, build), np.eye(4), _m('#9A7A44' if dry else '#7CC24A', ramp=(-0.3, 0.6)))]


def chinese_house(lib, M, w=5.0, d=4.0, h=2.6, wall='#F2EEE4', roof='#3A3E4A', post='#A8322A'):
    M = np.asarray(M)
    out = [(lib.mesh(f'ts_hwall:{w}:{d}:{h}', lambda: geo.box(w, d, h, center=(0, 0, h / 2))), M,
            dict(tex=lib.tex('plaster', base=wall), wsc=0.5, tint=(1, 1, 1), edges=1.0))]
    for sx in (-1, 1):
        for sy in (-1, 1):
            out.append((lib.mesh('ts_hpost', lambda: geo.cylinder(0.16, h, 12)), M @ T(sx * (w / 2 + 0.05),
                                                                                     sy * (d / 2 + 0.05), 0),
                        _m(post)))

    def roof_mesh():
        n = 9
        rw, rd, rh = w / 2 + 0.9, d / 2 + 0.9, 1.5
        P = np.zeros((n, 2, 3))
        for i in range(n):
            u = i / (n - 1) * 2 - 1
            y = u * rd
            z = rh * (1 - abs(u)) + 0.35 * abs(u) ** 6          # the eaves curl up at the ends
            for j, x in enumerate((-rw, rw)):
                P[i, j] = (x, y, z)
        N = np.zeros_like(P)
        N[..., 2] = 1
        U = P[..., :2]
        m = geo.grid_surface(P, N, U)
        return geo.recompute_normals(m)
    out.append((lib.mesh(f'ts_roof:{w}:{d}', roof_mesh), M @ T(0, 0, h), _m(roof, spec=0.15, ramp=(-0.4, 0.7))))
    out.append((lib.mesh(f'ts_ridge:{w}', lambda: geo.xform(geo.cylinder(0.14, w + 1.9, 12), chain(T(-(w + 1.9) / 2, 0,
                                                                                                  0), Ry(math.pi / 2)))),
                M @ T(0, 0, h + 1.5), _m(roof)))
    out.append((lib.mesh('ts_hdoor', lambda: geo.box(1.0, 0.08, 1.7, center=(0, 0, 0.85))), M @ T(0, -d / 2 - 0.03, 0),
                _m('#8A3A2A')))
    for sx in (-1, 1):
        out.append((lib.mesh('ts_hwin', lambda: geo.box(0.8, 0.06, 0.7, center=(0, 0, 0))), M @ T(sx * 1.5, -d / 2 - 0.03,
                                                                                               1.5),
                    _m('#5A3A2A')))
    return out


def _valley(lib, scorch=False):
    items = []
    if scorch:
        items.append(_plane(lib, 'ts_ground_dry', 700, 700, (0, 150, 0), tex=lib.tex('grass', base='#B8985A',
                                                                                     light='#D8B870', dark='#8A6A3A',
                                                                                     dry=0.9),
                            wsc=0.22, tint=(1, 1, 1), edges=0.0))
    else:
        items.append(_plane(lib, 'ts_ground', 700, 700, (0, 150, 0), tex=lib.tex('grass', base='#4C8A2E',
                                                                                 light='#7DB848', dark='#2E6420'),
                            wsc=0.22, tint=(1, 1, 1), edges=0.0))
    river = lib.mesh('ts_river', lambda: geo.plane(700, 6.0, 1, 1, center=(0, -12.0, 0.03)))
    items.append((river, np.eye(4), _m('#5A8AB4' if scorch else '#3A86D8', spec=0.9, shin=60, edges=0.0)))
    for x0, y0 in ((-24.0, -6.0), (9.0, -6.0)):
        items += crops(lib, x0, y0, 26, 7, dry=scorch)
    for k, (x, y, rz) in enumerate(((-7.0, 10.0, 0.1), (0.5, 13.0, 0.0), (8.0, 10.5, -0.1), (-14.0, 16.0, 0.2),
                                    (15.0, 17.0, -0.2))):
        items += chinese_house(lib, chain(T(x, y, 0), Rz(rz)), w=5.0 if k % 2 else 4.4, d=4.0)
    rng = np.random.default_rng(5)
    for k in range(16):
        x, y = rng.uniform(-60, 60), rng.uniform(-30, 60)
        if abs(x) < 20 and -14 < y < 22:
            continue
        leaf = '#9A8A3E' if scorch else ['#4E9A3A', '#3E8A34', '#5AA640'][k % 3]
        items += P3.tree(lib, chain(T(x, y, 0), Rz(rng.uniform(0, 6))), s=rng.uniform(1.4, 2.0), leaf=leaf, seed=k)
    for k, (x, y, r, h, col) in enumerate(((-120, 230, 70, 60, '#5A8A5A'), (-30, 260, 90, 95, '#4E7E58'),
                                           (80, 240, 70, 70, '#5A8A5A'), (170, 250, 80, 55, '#62906A'),
                                           (-210, 250, 80, 50, '#62906A'), (40, 330, 120, 120, '#7A9AB8'))):
        c = col if not scorch else ['#A07A52', '#946E4A', '#A07A52', '#A8845A', '#A8845A', '#B89A88'][k]
        items.append((lib.mesh(f'ts_mtn{k}', lambda r=r, h=h, k=k: _cone_mtn(r, h, k)), T(x, y, 0),
                      _m(c, edges=0.0, cast=False, recv=False, ramp=(-0.5, 0.9))))
    for k, (x, y, s) in enumerate(((-3.0, -2.5, 3.0), (-6.5, -1.5, 2.2), (4.5, -2.0, 2.6))):
        items += P3.rock(lib, chain(T(x, y, 0.15), Rz(k)), s=s, col='#8A7E74' if not scorch else '#A08068', seed=k)
    items.append((lib.mesh('ts_terrace', lambda: geo.box(6.0, 3.0, 0.8, center=(0, 0, 0.4))), T(0.5, 8.8, 0),
                  dict(tex=lib.tex('stones', base='#B8A486', mortar='#6E604E'), wsc=0.5, tint=(1, 1, 1), edges=1.0)))
    return items


def _valley_day(lib):
    return _valley(lib, False), dict(light='ts_day')


def _valley_hot(lib):
    stage.LIGHT['ts_scorch']['sky'] = MC.scorch_sky(lib)
    return _valley(lib, True), dict(light='ts_scorch')


def _summit(lib):
    sx, sy, sz = SUM
    stage.LIGHT['ts_scorch']['sky'] = MC.scorch_sky(lib)
    items = []
    prof = [(0.0, 0.0), (3.6, 0.0), (4.4, -0.6), (6.5, -3.5), (10.0, -9.0), (18.0, -20.0), (40.0, -45.0),
            (80.0, -80.0), (0.0, -80.0)]
    peak = lib.mesh('ts_peak', lambda: geo.lathe(prof, n=48))
    items.append((peak, T(sx, sy, sz), dict(tex=lib.tex('stones', base='#9A8E80', mortar='#6A5E52', rows=8, cols=4),
                                            wsc=0.4, tint=(1, 1, 1), edges=1.0)))
    top = lib.mesh('ts_peaktop', lambda: geo.disc(3.7, 40, 0.01))
    items.append((top, T(sx, sy, sz), dict(tex=lib.tex('flagstones', base='#A69684', mortar='#5C5045'), wsc=0.6,
                                           tint=(1, 1, 1), edges=0.0)))
    for k, (dx, dy, s) in enumerate(((-2.6, 1.6, 2.2), (2.8, -1.2, 2.6), (2.2, 2.4, 1.8), (-2.9, -1.8, 1.6))):
        items += P3.rock(lib, chain(T(sx + dx, sy + dy, sz + 0.1), Rz(k * 1.3)), s=s, col='#8A7E74', seed=k + 3)
    items.append(_plane(lib, 'ts_cloudsea', 900, 900, (sx, sy + 200, sz - 24), **_m('#F4EEF2', edges=0.0, recv=False,
                                                                                     ramp=(-1.0, 0.2))))
    rng = np.random.default_rng(8)
    blob = lib.mesh('ts_cloudblob', lambda: geo.sphere(1.0, 20, 14))
    for k in range(40):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(25, 260)
        x, y = sx + r * math.cos(a), sy + r * math.sin(a)
        s = rng.uniform(5, 14)
        items.append((blob, chain(T(x, y, sz - 24 + s * 0.2), S(s * 1.6, s * 1.6, s * 0.7)),
                      _m('#FFFFFF', edges=0.0, cast=False, recv=False, ramp=(-0.6, 0.6))))
    for k, (dx, dy, r, h) in enumerate(((-90, 160, 40, 70), (110, 210, 50, 85), (-170, 90, 35, 55), (180, 60, 30, 50),
                                         (20, 300, 60, 90))):
        items.append((lib.mesh(f'ts_far{k}', lambda r=r, h=h, k=k: _cone_mtn(r, h, k + 10)), T(sx + dx, sy + dy, sz - 60),
                      _m('#8E9AB2', edges=0.0, cast=False, recv=False, ramp=(-0.5, 0.9))))
    return items, dict(light='ts_scorch')


def _summit_day(lib):
    return _summit(lib)[0], dict(light='ts_day')


FU_TREE = FU + np.array([0.0, 6.0, 0.0])
NESTS = [FU_TREE + np.array(p) for p in ((-10, -3, 16), (-7.5, -3, 20.5), (-4, -3, 24), (0, -3, 25.5), (4, -3, 24),
                                         (7.5, -3, 20.5), (10, -3, 16), (-4.5, -3, 18.5), (0.5, -3, 20.5),
                                         (5, -3, 17.5))]


def _fusang(lib):
    fx, fy, fz = FU
    items = [_plane(lib, 'ts_sea', 900, 900, (fx, fy + 200, -0.3), **_m('#2E6EC8', spec=0.8, shin=50, edges=0.0))]
    isl = lib.mesh('ts_island', lambda: geo.sphere(1.0, 40, 20))
    items.append((isl, chain(T(fx, fy + 6, -2.0), S(18, 15, 3.2)), _m('#E8C890')))
    items.append((isl, chain(T(fx, fy + 6, -1.2), S(15, 12.5, 2.8)), dict(tex=lib.tex('grass'), wsc=0.3,
                                                                           tint=(1, 1, 1), edges=0.0)))
    tx, ty, tz = FU_TREE
    trunk = lib.mesh('ts_trunk', lambda: geo.tube([(0, 0, 0), (0.3, 0, 6), (-0.2, 0, 12), (0, 0, 17)],
                                                   np.array([2.6, 2.1, 1.7, 1.3]), n=20, caps=True))
    bark = dict(tex=lib.tex('planks', base='#6A4A30', boards=10, vertical=True), wsc=0.5, tint=(1, 1, 1), edges=1.0)
    items.append((trunk, T(tx, ty, tz), bark))
    blob = lib.mesh('ts_canopy', lambda: P3.leaf_blob_mesh(3))
    ltex = lib.tex('grass', base='#3E8A4A', light='#7AC25A', dark='#2E5E2A', seed=31)
    for k, n in enumerate(NESTS):
        base = np.array([tx, ty, 13.0 + (k % 3)])
        mid = (base + n) / 2 + np.array([0, 0, 1.5])
        items.append((lib.mesh(f'ts_branch{k}', lambda b=base, m_=mid, n=n: geo.tube(
            [tuple(b - FU_TREE), tuple(m_ - FU_TREE), tuple(n - FU_TREE - np.array([0, 0, 1.8]))],
            np.array([0.9, 0.6, 0.35]), n=12, caps=True)), T(tx, ty, tz), bark))
        items.append((blob, chain(T(*(n + np.array([0, 4.2, -0.4]))), S(3.4, 2.4, 2.6)),
                      dict(tex=ltex, uvx=(0, 0, 2.0, 2.0), tint=(1, 1, 1), edges=1.0, ramp=(-0.25, 0.45))))
    items.append((blob, chain(T(tx, ty + 5, 24), S(9, 4, 7)), dict(tex=ltex, uvx=(0, 0, 2.0, 2.0), tint=(1, 1, 1),
                                                                    edges=1.0, ramp=(-0.25, 0.45))))
    return items, dict(light='ts_dawn')


def _hall(lib):
    items, st = PV.hall(lib)
    return items, dict(light='ts_hall')


# ---------------------------------------------------------------- the suns
def sun_pos(k, center, t=0.0, flee=0.0, shake=0.0, scale=1.0):
    ox, oy, oz = OFF[k]
    p = np.asarray(center, float) + np.array([ox, oy, oz]) * scale
    if flee:
        d = np.array([ox, 0.0, oz - 14.0])
        d /= max(np.linalg.norm(d), 1e-6)
        p = p + d * flee * 30.0 * scale
    p = p + np.array([0.0, 0.0, math.sin(t * 1.3 + k) * 0.8 * scale])
    if shake:
        p = p + np.array([math.sin(t * 47 + k), 0, math.sin(t * 53 + 2 * k)]) * shake
    return p


def suns(lib, c_, t, center, r, alive=range(10), expr=None, flee=0.0, shake=0.0, glow=1.0, scale=1.0, talk=False,
         look=None):
    items, spr = [], []
    eye = np.asarray(c_['eye'], float)
    for k in alive:
        p = sun_pos(k, center, t, flee, shake, scale)
        yw = face_to(p, eye)
        e = (expr[k] if isinstance(expr, (list, tuple)) else expr) or EXPR_IDLE[k]
        mo = None
        if talk:
            mo = people.faces.MOUTHS_TALK[int((t + k * 0.13) * 9) % 4] if hasattr(people, 'faces') else None
        items += MC.sun_head(lib, tuple(p), r, yw, t, e, seed=k, glow=glow, mouth=mo)
        spr.append(MC.sun_glow(lib, c_, tuple(p + (p - eye) / np.linalg.norm(p - eye) * r * 1.2), r, a=0.3 * glow))
    return items, spr


def hit_fx(lib, c_, p, r, since):
    """A sun hit by an arrow: a white star, a gold burst behind it, sparks."""
    spr = []
    if 0 <= since < 0.6:
        spr += F.burst(lib, c_, tuple(p), dist=r * 1.2, size=r * 3.6 * min(1.0, since / 0.08 + 0.3) *
                       max(0.0, 1.0 - max(0.0, since - 0.35) / 0.25), t=since)
        spr += F.star(lib, c_, tuple(p), r * 2.2, t=since)
        spr += F.sparks(lib, c_, since, tuple(p), n=60, seed=int(p[0]) % 97, speed=r * 3.5, life=0.6, size=r * 0.12,
                        key=f'hit{int(p[0])}')
    return spr


def falling_crow(lib, p0, since, scale=4.0, g=30.0, spin=True):
    """The crow a shot sun turns into, tumbling down from where the sun was."""
    p = np.asarray(p0, float) + np.array([0, 0, -0.5 * g * since * since])
    return MC.crow(lib, chain(T(*p), Rz(since * 6 if spin else 0), Rx(since * 4 if spin else 0), S(scale)), t=since,
                   flap=1.4)


def arrow_flight(lib, a, b, u, glow=1.0):
    """An arrow from a to b at progress u (0..1)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    p = a + (b - a) * u
    d = (b - a) / np.linalg.norm(b - a)
    return MC.arrow(lib, MC.frame(d, np.array([0, 0, 1.0]) if abs(d[2]) < 0.95 else np.array([0, 1.0, 0]), p) @ S(3.0),
                    glow=glow)


# ---------------------------------------------------------------- the archer on the summit
ARCH = (SUM[0], SUM[1])


def aim_axes(aim):
    ang = 0.25 + 0.45 * aim
    return np.array([0.0, math.cos(ang), math.sin(ang)]), np.array([0.0, -math.sin(ang), math.cos(ang)])


def archer(lib, t, draw=0.0, expr='determined', aim=0.55, quiver_n=3, arms=None, yaw=math.pi, legs='wide',
           arrow=True, **kw):
    """The archer on the summit facing the suns (+Y), bow raised toward the sky. draw 0..1 pulls the string."""
    p = MC.person('archer')
    fwd, upv = aim_axes(aim)
    grip = np.array([SUM[0] - 0.16, SUM[1], 1.2]) + fwd * 0.42
    nock = grip + fwd * (-0.16 - 0.5 * draw)
    a = arms or (('world', tuple(nock + np.array([0.04, 0, -0.02]))), ('world', tuple(grip)))
    items, an = p.pose(lib, at=ARCH, yaw=yaw, t=t, expr=expr, arms=a, legs=legs, look=(0, 0.3 * aim), **kw)
    items = list(items)
    if arms is None:
        b_items, nk = MC.bow(lib, MC.frame(fwd, upv, grip), draw)
        items += b_items
        if arrow and draw > 0.05:
            items += MC.arrow(lib, MC.frame(fwd, upv, nk))
    items += MC.quiver(lib, chain(T(SUM[0] + 0.12, SUM[1] + 0.18, 0.7), Rx(0.35), Ry(-0.3)), n=quiver_n)
    return items, an


def sum_sky(lib, c_, t, alive, expr=None, flee=0.0, shake=0.0, talk=False):
    return suns(lib, c_, t, SUM_C, SUN_R_SUM, alive, expr, flee, shake, talk=talk)


def valley_sky(lib, c_, t, alive=range(10), expr=None, glow=1.0):
    return suns(lib, c_, t, SKY_C, SUN_R_SKY, alive, expr, glow=glow)


def alive_after(n_dead):
    dead = set(ORDER[:n_dead])
    return [k for k in range(10) if k not in dead]


def villagers(lib, t, expr='worried', fx=('sweat',), spots=None):
    items = []
    spots = spots or (('farmer1', (-2.4, -4.2), 0.2), ('farmer2', (-0.8, -4.8), -0.1), ('farmer3', (0.8, -4.4), -0.3))
    for who, at, yw in spots:
        it, _ = pose(lib, who, at, yaw=yw, t=t, expr=expr, arms=('face', 'face'), fx=fx)
        items += it
    return items


# ---------------------------------------------------------------- 0-1: the hook
def s_hook(lib, t, x, st):
    k, since, d = which(x, t, 5)
    if k == 0:      # low and close: he draws the bow at the sky
        items, an = archer(lib, t, draw=min(1.0, t / max(d, 0.6)) * 0.9, aim=0.6)
        c_ = move(since, d, cam(SUM + np.array([-2.9, 0.6, 1.0]), SUM + np.array([0.0, 0.2, 1.45]), 42),
                  cam(SUM + np.array([-2.5, 0.55, 1.05]), SUM + np.array([0.0, 0.2, 1.48]), 40))
        its, spr = sum_sky(lib, c_, t, range(10))
        return shot(lib, t, since, c_, items + its, sprites=spr, dof=0.4)
    items, an = archer(lib, t, draw=0.95, aim=0.6)     # over the shoulder along the arrow to one sun
    tg = sun_pos(ORDER[0], SUM_C)
    back = (SUM - tg)[:2] / np.linalg.norm((SUM - tg)[:2])
    e0 = SUM + np.array([back[0] * 1.6 - 0.45, back[1] * 1.6, 1.42])
    head = SUM + np.array([0.0, 0.0, 1.6])
    aim = head + (tg - head) / np.linalg.norm(tg - head) * 22.0
    c_ = move(since, d, cam(e0, aim, 44), cam(e0 + np.array([0.02, 0.12, 0.0]), aim, 40))
    its, spr = sum_sky(lib, c_, t, range(10))
    return shot(lib, t, since, c_, items + its, sprites=spr, dof=0.0)


def s_allten(lib, t, x, st):
    items, an = archer(lib, t, draw=0.95, aim=0.6)
    c_ = move(t, x.dur, cam(SUM + np.array([-0.6, -2.2, 1.9]), SUM + np.array([0, 30.0, 9.0]), 40),
              cam(SUM + np.array([-3.0, -14.0, 4.0]), SUM_C + np.array([0, 0, -6.0]), 56))
    its, spr = sum_sky(lib, c_, t, range(10))
    return shot(lib, t, t, c_, items + its, sprites=spr, dof=0.0)


# ---------------------------------------------------------------- 2-5: the brothers in the tree
def nest_suns(lib, c_, t, awake=(), expr='sleep', rising=None, up=0.0):
    items, spr = [], []
    eye = np.asarray(c_['eye'], float)
    for k, n in enumerate(NESTS):
        p = n.copy()
        e = expr
        if k in awake:
            e = 'smile'
        if rising is not None and (rising == 'all' or k == rising):
            p = p + np.array([0, -2.0 * up, 22.0 * up])
            e = 'smug_grin' if rising == 'all' else 'happy'
        items += MC.sun_head(lib, tuple(p), 1.6, face_to(p, eye), t, e, seed=k, glow=1.0)
        spr.append(MC.sun_glow(lib, c_, tuple(p + (p - eye) / np.linalg.norm(p - eye) * 2.0), 1.6, a=0.45))
    return items, spr


def s_brothers(lib, t, x, st):
    k, since, d = which(x, t, 5)
    if k == 0:      # the giant tree at the edge of the world, the suns asleep in it
        c_ = drift(since, d, tuple(FU_TREE + np.array([0, 0, 17.0])), 62.0, 54.0, -0.25, -0.15, 0.06, 0.08, 44)
    else:
        c_ = drift(since, d, tuple(NESTS[3] + np.array([0, 0, -2.0])), 18.0, 15.5, 0.15, 0.22, 0.08, 0.1, 40)
    its, spr = nest_suns(lib, c_, t)
    return shot(lib, t, since, c_, its, sprites=spr, dof=0.2 if k == 0 else 0.6)


def s_turns(lib, t, x, st):
    k, since, d = which(x, t, 4)
    if k == 0:      # one wakes and rises for his turn
        c_ = drift(since, d, tuple(NESTS[4] + np.array([0, 0, 6.0])), 30.0, 27.0, -0.1, -0.05, 0.0, -0.05, 42)
        its, spr = nest_suns(lib, c_, t, rising=4, up=E.ease(min(1.0, since / max(d, 0.5))))
        return shot(lib, t, since, c_, its, sprites=spr, dof=0.3)
    c_ = drift(since, d, tuple(NESTS[8]), 8.5, 7.5, 0.3, 0.36, 0.05, 0.08, 38)        # the rest sleep on
    its, spr = nest_suns(lib, c_, t)
    return shot(lib, t, since, c_, its, sprites=spr, dof=0.8)


def s_bored(lib, t, x, st):
    k, since, d = which(x, t, 3)
    c_ = drift(since, d, tuple(NESTS[[7, 9][min(k, 1)]]), 8.0, 7.0, -0.2 + 0.4 * k, -0.15 + 0.4 * k, 0.05, 0.05, 38)
    its, spr = nest_suns(lib, c_, t, expr='bored')
    return shot(lib, t, since, c_, its, sprites=spr, dof=0.9)


def s_together(lib, t, x, st):
    c_ = drift(t, x.dur, tuple(FU_TREE + np.array([0, 0, 24.0])), 70.0, 64.0, 0.05, 0.0, -0.02, 0.0, 46)
    its, spr = nest_suns(lib, c_, t, rising='all', up=E.ease(min(1.0, t / max(x.dur * 0.8, 0.5))))
    return shot(lib, t, t, c_, its, sprites=spr, dof=0.0)


# ---------------------------------------------------------------- 6-10: the world burns
def s_boil(lib, t, x, st):
    c_ = drift(t, x.dur, (-6.0, -12.0, 0.6), 9.0, 7.5, -0.5, -0.4, 0.18, 0.12, 42)
    items = []
    for k in range(5):
        items += F.puffs(lib, (-9.0 + 3.6 * k, -12.0, 0.2), (t * 0.9 + k * 0.33) % 1.6, n=6, size=0.9, seed=k,
                         col='#F4F0EA', life=1.6, rise=3.0)
    its, spr = valley_sky(lib, c_, t)
    return shot(lib, t, t, c_, items + its, sprites=spr, dof=0.3)


def s_dust(lib, t, x, st):
    k, since, d = which(x, t, 2)
    if k == 0:
        c_ = drift(since, d, (-14.0, -3.0, 0.4), 5.0, 4.2, 0.4, 0.5, 0.2, 0.15, 40)
        its, spr = valley_sky(lib, c_, t)
        return shot(lib, t, since, c_, its, sprites=spr, dof=0.5)
    c_ = drift(since, d, (-1.0, -4.6, 1.3), 4.4, 3.8, -0.15, -0.1, 0.02, 0.02, 40)
    its, spr = valley_sky(lib, c_, t)
    return shot(lib, t, since, c_, villagers(lib, t) + its, sprites=spr, dof=0.6)


def s_rocks(lib, t, x, st):
    c_ = drift(t, x.dur, (-3.0, -2.5, 0.6), 3.6, 2.8, 0.3, 0.25, 0.2, 0.18, 40)
    items = []
    u = min(1.0, t / max(x.dur * 0.6, 0.3))
    crack = lib.mesh('ts_crack', lambda: geo.tube([(-0.6, -0.95, 0.9), (-0.3, -1.05, 0.55), (0.0, -1.0, 0.75),
                                                    (0.3, -1.05, 0.3), (0.55, -0.98, 0.5)], 0.035, n=6, caps=True))
    items.append((crack, chain(T(-3.0, -2.2, 0.0), S(1.0, 1.0, max(u, 0.01))),
                  _m('#FF8A2A', unlit=True, edges=0.0, emit=(2.5 * u, 1.0 * u, 0.2 * u))))
    items += F.puffs(lib, (-3.0, -3.2, 1.1), (t % 1.2), n=4, size=0.25, seed=3, col='#C8B8A0', life=1.2, rise=0.8)
    its, spr = valley_sky(lib, c_, t)
    return shot(lib, t, t, c_, items + its, sprites=spr, dof=0.6)


EMP_TER = (0.5, 8.8, 0.8)


def s_begged(lib, t, x, st):
    k, since, d = which(x, t, 2)
    it, _ = pose(lib, 'emperor', EMP_TER[:2], yaw=math.pi, z=EMP_TER[2], t=t, expr='worried', arms=('up', 'up'),
                 talk=True, look=(0, 0.45), fx=('sweat',))
    if k == 0:      # from behind and below: the emperor pleading up at the ten suns
        c_ = move(since, d, cam((EMP_TER[0] + 1.2, EMP_TER[1] - 4.2, 1.5), tuple(SKY_C), 46),
                  cam((EMP_TER[0] + 1.0, EMP_TER[1] - 3.6, 1.6), tuple(SKY_C), 44))
        its, spr = valley_sky(lib, c_, t)
        return shot(lib, t, since, c_, it + its + villagers(lib, t), sprites=spr, dof=0.0)
    it, _ = pose(lib, 'emperor', EMP_TER[:2], yaw=0.2, z=EMP_TER[2], t=t, expr='worried', arms=('up', 'up'), talk=True,
                 look=(0, 0.35), fx=('sweat',))
    c_ = drift(since, d, (EMP_TER[0], EMP_TER[1], EMP_TER[2] + 1.35), 2.0, 1.7, 0.15, 0.1, -0.08, -0.06, 38)
    return shot(lib, t, since, c_, it, dof=0.8)


def s_laughed(lib, t, x, st):
    k, since, d = which(x, t, 2)
    tg = SKY_C + np.array([-14.0 + 28 * k, 0.0, 14.0])
    c_ = move(since, d, cam((-6.0 + 12 * k, -24.0, 2.0), tg, 40 if k == 0 else 24),
              cam((-5.0 + 12 * k, -20.0, 2.5), tg, 38 if k == 0 else 22))
    its, spr = valley_sky(lib, c_, t, expr='laugh')
    return shot(lib, t, since, c_, its, sprites=spr, dof=0.0)


# ---------------------------------------------------------------- 11-14: the archer
def s_archer(lib, t, x, st):
    k, since, d = which(x, t, 4)
    emp, _ = pose(lib, 'emperor', (TX, TY - 0.12), yaw=0.0, z=0.5, t=t, sit=0.55, expr='worried', arms=('point', 'hip'),
                  talk=True)
    if k == 0:      # the emperor on his throne sends for him
        c_ = drift(since, d, (TX, TY - 0.3, 1.6), 3.4, 2.9, -0.15, -0.08, -0.02, 0.0, 38)
        return shot(lib, t, since, c_, emp, dof=0.6)
    ap = (HX + 0.2, HY + 4.6)       # the archer walks in and kneels
    arc, _ = pose(lib, 'archer', ap, yaw=math.pi, t=t, expr='determined', legs='kneel', arms=('fist', 'down'))
    arc += MC.quiver(lib, chain(T(ap[0] + 0.12, ap[1] - 0.18, 0.55), Rx(-0.35), Ry(0.3)))
    c_ = drift(since, d, (HX + 0.1, HY + 5.6, 1.2), 7.5, 6.8, 0.35, 0.3, 0.06, 0.05, 42)
    return shot(lib, t, since, c_, emp + arc, dof=0.3)


def s_climb(lib, t, x, st):
    k, since, d = which(x, t, 3)
    if k == 0:      # up the last rocks of the summit
        u = min(1.0, since / max(d, 0.6))
        p = (SUM[0] - 0.6, SUM[1] - 5.0 + 4.2 * u)
        z = max(0.0, -3.0 * (1 - u))
        it, _ = pose(lib, 'archer', p, yaw=math.pi + 0.15, z=z, t=t, expr='determined', legs='walk', walk=t * 7,
                     arms=('swing', 'swing'), lean=-0.15)
        it += MC.quiver(lib, chain(T(p[0] + 0.1, p[1] + 0.18, z + 0.7), Rx(0.35)))
        c_ = drift(since, d, (SUM[0] - 0.6, SUM[1] - 2.0, 0.2), 9.0, 8.0, -0.5, -0.42, -0.05, -0.02, 42)
        its, spr = sum_sky(lib, c_, t, range(10))
        return shot(lib, t, since, c_, it + its, sprites=spr, dof=0.2)
    items, an = archer(lib, t, draw=min(1.0, since / max(d, 0.4)), aim=0.6)
    c_ = drift(since, d, (SUM[0], SUM[1] + 0.3, 1.4), 3.2, 2.7, -0.55, -0.45, 0.02, 0.0, 40)
    its, spr = sum_sky(lib, c_, t, range(10))
    return shot(lib, t, since, c_, items + its, sprites=spr, dof=0.4)


def s_taunt(lib, t, x, st):
    k, since, d = which(x, t, 2, 6)
    tgt = [3, 5, 4][k]
    p = sun_pos(tgt, SUM_C)
    c_ = drift(since, d, tuple(p), 16.0 + 4 * k, 13.0 + 4 * k, 0.15 - 0.15 * k, 0.1 - 0.15 * k, -0.05, -0.05, 40)
    c_ = dict(c_, eye=tuple(np.array(c_['eye'])))
    its, spr = sum_sky(lib, c_, t, range(10), expr=['laugh' if i != tgt else 'smug_grin' for i in range(10)],
                       talk=False)
    return shot(lib, t, since, c_, its, sprites=spr, dof=0.0)


def s_fire(lib, t, x, st):
    rel = 0.25
    if t < rel:
        items, an = archer(lib, t, draw=1.0, aim=0.6, expr='determined')
    else:
        items, an = archer(lib, t, draw=0.0, aim=0.6, expr='determined')
    c_ = move(t, x.dur, cam(SUM + np.array([-2.8, 0.7, 1.05]), SUM + np.array([0.0, 0.22, 1.45]), 40),
              cam(SUM + np.array([-2.5, 0.65, 1.1]), SUM + np.array([0.0, 0.25, 1.5]), 38))
    if t >= rel:
        fwd, upv = aim_axes(0.6)
        a = np.array([SUM[0] - 0.16, SUM[1], 1.2]) + fwd * 0.3
        b = a + fwd * 60.0
        u = min(1.0, (t - rel) / 0.9)
        items += MC.arrow(lib, MC.frame(fwd, upv, a + (b - a) * u ** 1.5))
    its, spr = sum_sky(lib, c_, t, range(10))
    return shot(lib, t, t, c_, items + its, sprites=spr, dof=0.5)


# ---------------------------------------------------------------- 15-22: the shooting
def s_burst(lib, t, x, st):
    k, since, d = which(x, t, 7)
    k0 = ORDER[0]
    p = sun_pos(k0, SUM_C)
    th = 0.12
    if k == 0:      # the arrow hits; the sun bursts
        c_ = drift(since, d, tuple(p), 30.0, 26.0, 0.2, 0.15, -0.05, -0.04, 40)
        alive = range(10) if t < th else alive_after(1)
        ex = ['shock'] * 10
        its, spr = sum_sky(lib, c_, t, alive, expr=ex if t > th else None)
        if t < th:
            its += arrow_flight(lib, SUM + np.array([0, 0.6, 1.6]), p, 0.85 + t / th * 0.15, glow=1.0)
        spr += hit_fx(lib, c_, p, SUN_R_SUM, t - th)
        if t > th:
            its += falling_crow(lib, p, t - th, scale=3.5, g=14.0)
        return shot(lib, t, since, c_, its, sprites=spr, dof=0.0)
    p2 = p + np.array([0, 0, -0.5 * 14.0 * (t - th) ** 2])        # falling past the clouds
    c_ = move(since, d, cam(p2 + np.array([10.0, -22.0, -9.0]), p2, 40), cam(p2 + np.array([9.0, -20.0, -9.0]), p2, 38))
    its = falling_crow(lib, p, t - th, scale=3.5, g=14.0)
    spr = F.sparks(lib, c_, (since % 0.5), tuple(p2 + np.array([0, 0, 3.0])), n=30, seed=3, speed=4.0, life=0.5,
                   size=0.5, key='trail')
    return shot(lib, t, since, c_, its, sprites=spr, dof=0.0, light='ts_scorch')


def s_crow(lib, t, x, st):
    k, since, d = which(x, t, 4)
    cp = (2.0, -8.0)
    if k == 0:      # it hits the scorched ground in a puff of dust
        fall = max(0.0, 0.35 - t)
        M = chain(T(cp[0], cp[1], fall * 30.0), Rz(t * 3), S(1.0))
        items = MC.crow(lib, M, t=t, flap=0.0 if fall <= 0 else 1.5)
        if t > 0.35:
            items += F.puffs(lib, (cp[0], cp[1], 0.2), t - 0.35, n=8, size=0.6, seed=2, col='#C8AA80', life=1.0, rise=0.6)
        c_ = drift(since, d, (cp[0], cp[1], 0.4), 6.5, 5.5, 0.3, 0.25, 0.12, 0.1, 40)
        return shot(lib, t, since, c_, items, dof=0.3)
    M = chain(T(cp[0], cp[1], 0), Rz(0.4 + 0.1 * math.sin(t * 3)))      # a dazed little golden crow, three legs
    items = MC.crow(lib, M, t=t, flap=0.15)
    c_ = drift(since, d, (cp[0], cp[1], 0.45), 2.0, 1.6, 0.55, 0.45, 0.12, 0.08, 38)
    spr = []
    for j in range(3):
        a = t * 4 + j * 2.1
        spr += F.star(lib, c_, (cp[0] + 0.3 * math.cos(a), cp[1] - 0.2 + 0.3 * math.sin(a), 0.95), 0.12, t=0.1)
    return shot(lib, t, since, c_, items, sprites=spr, dof=0.8)


def s_stopped(lib, t, x, st):
    k, since, d = which(x, t, 3)
    ex = ['shock', 'scared', 'nervous', 'shock', 'shock', 'scared', 'nervous', 'shock', 'scared', 'shock']
    tgt = [LAST, 5][k]
    p = sun_pos(tgt, SUM_C)
    c_ = drift(since, d, tuple(p), 34.0 if k == 0 else 20.0, 30.0 if k == 0 else 18.0, 0.1, 0.05, -0.05, -0.05, 40)
    its, spr = sum_sky(lib, c_, t, alive_after(1), expr=ex)
    return shot(lib, t, since, c_, its, sprites=spr, dof=0.0)


def one_hit(lib, t, x, n_before, cam_k, th=0.12):
    """A scene where one more sun is hit at th: a close view of it bursting."""
    kk = ORDER[n_before]
    p = sun_pos(kk, SUM_C)
    c_ = drift(t, x.dur, tuple(p), 28.0, 24.0, -0.3 + 0.3 * cam_k, -0.25 + 0.3 * cam_k, -0.04, -0.03, 40)
    alive = alive_after(n_before) if t < th else alive_after(n_before + 1)
    its, spr = sum_sky(lib, c_, t, alive, expr='scared')
    if t < th:
        its += arrow_flight(lib, SUM + np.array([0, 0.6, 1.6]), p, 0.8 + t / th * 0.2)
    spr += hit_fx(lib, c_, p, SUN_R_SUM, t - th)
    if t > th:
        its += falling_crow(lib, p, t - th, scale=3.5, g=14.0)
    return shot(lib, t, t, c_, its, sprites=spr, dof=0.0)


def s_two(lib, t, x, st):
    return one_hit(lib, t, x, 1, 0)


def s_three(lib, t, x, st):
    return one_hit(lib, t, x, 2, 1)


def s_scatter(lib, t, x, st):
    k, since, d = which(x, t, 5)
    if k == 0:      # they scatter across the sky
        c_ = drift(since, d, tuple(SUM_C), 95.0, 88.0, 0.0, 0.0, -0.06, -0.05, 46)
        c_ = dict(c_, eye=tuple(SUM + np.array([0.0, -6.0, 3.0])))
        its, spr = sum_sky(lib, c_, t, alive_after(3), expr='scared', flee=E.ease(min(1.0, since / 1.2)) * 0.6)
        items, an = archer(lib, t, draw=0.8, aim=0.6)
        return shot(lib, t, since, c_, items + its, sprites=spr, dof=0.0)
    items, an = archer(lib, t, draw=0.6 + 0.4 * abs(math.sin(since * 9)), aim=0.6, expr='angry')     # he keeps firing
    c_ = drift(since, d, (SUM[0], SUM[1] + 0.2, 1.4), 2.4, 2.1, -0.75, -0.65, 0.0, 0.0, 40)
    for j in range(3):
        u = ((since * 2.2) + j / 3) % 1.0
        items += arrow_flight(lib, SUM + np.array([0, 0.6, 1.6]), SUM + np.array([-20 + 20 * j, 60, 30]), u)
    its, spr = sum_sky(lib, c_, t, alive_after(3), expr='scared', flee=0.6)
    return shot(lib, t, since, c_, items + its, sprites=spr, dof=0.3)


def s_count(lib, t, x, st):
    """Four, five, six, seven, eight: one hit per word, wide over the sky."""
    hits = [x.W[i] + 0.05 if i < len(x.W) else 0.3 * i for i in range(5)]
    n_dead = 3 + sum(1 for h in hits if t >= h)
    c_ = move(t, x.dur, cam(SUM + np.array([2.0, 45.0, 14.0]), SUM_C + np.array([0, 0, 4.0]), 52),
              cam(SUM + np.array([2.0, 50.0, 15.0]), SUM_C + np.array([0, 0, 4.0]), 50))
    its, spr = sum_sky(lib, c_, t, alive_after(n_dead), expr='scared', flee=0.6)
    for i, h in enumerate(hits):
        kk = ORDER[3 + i]
        p = sun_pos(kk, SUM_C, flee=0.6)
        if h - 0.25 < t < h:
            its += arrow_flight(lib, SUM + np.array([0, 0.6, 1.6]), p, (t - (h - 0.25)) / 0.25)
        spr += hit_fx(lib, c_, p, SUN_R_SUM, t - h)
        if t > h:
            its += falling_crow(lib, p, t - h, scale=3.5, g=14.0)
    items, an = archer(lib, t, draw=0.5 + 0.5 * abs(math.sin(t * 8)), aim=0.6, expr='angry')
    return shot(lib, t, t, c_, items + its, sprites=spr, dof=0.0)


def s_nine(lib, t, x, st):
    kk = ORDER[8]
    p = sun_pos(kk, SUM_C, flee=0.6)
    th = 0.1
    c_ = drift(t, x.dur, tuple(p), 22.0, 18.0, 0.25, 0.2, -0.05, -0.04, 38)
    its, spr = sum_sky(lib, c_, t, alive_after(8) if t < th else alive_after(9), expr='scared', flee=0.6)
    spr += hit_fx(lib, c_, p, SUN_R_SUM * 1.2, t - th)
    if t > th:
        its += falling_crow(lib, p, t - th, scale=3.5, g=14.0)
    return shot(lib, t, t, c_, its, sprites=spr, dof=0.0)


# ---------------------------------------------------------------- 23-29: the last arrow
def s_last(lib, t, x, st):
    k, since, d = which(x, t, 4)
    p = sun_pos(LAST, SUM_C, flee=0.6)
    if k == 0:
        c_ = drift(since, d, tuple(p), 60.0, 50.0, 0.0, 0.0, -0.1, -0.08, 40)
        its, spr = sum_sky(lib, c_, t, [LAST], expr='scared', flee=0.6, shake=0.5)
        return shot(lib, t, since, c_, its, sprites=spr, dof=0.0)
    c_ = drift(since, d, tuple(p), 15.0, 12.5, 0.1, 0.05, -0.02, -0.02, 38)
    its, spr = sum_sky(lib, c_, t, [LAST], expr='scared', flee=0.6, shake=0.35)
    return shot(lib, t, since, c_, its, sprites=spr, dof=0.0)


def s_reach(lib, t, x, st):
    u = E.ease(min(1.0, t / max(x.dur * 0.7, 0.4)))
    qp = np.array([SUM[0] + 0.12, SUM[1] + 0.18, 0.7])
    hand = qp + np.array([0.0, 0.05, 0.55 + 0.05 * (1 - u)])
    items, an = archer(lib, t, draw=0.0, aim=0.5, expr='determined', quiver_n=1,
                       arms=(('world', tuple(hand)), ('world', (SUM[0] - 0.1, SUM[1] + 0.55, 1.4))))
    c_ = drift(t, x.dur, tuple(qp + np.array([0, 0, 0.45])), 1.6, 1.3, math.pi - 0.6, math.pi - 0.5, 0.25, 0.2, 38)
    return shot(lib, t, t, c_, items, dof=0.8, light='ts_scorch')


def s_gone(lib, t, x, st):
    k, since, d = which(x, t, 3)
    if k == 0:      # an empty quiver
        qp = np.array([SUM[0] + 0.12, SUM[1] + 0.18, 0.7])
        items, an = archer(lib, t, draw=0.0, aim=0.5, expr='shock', quiver_n=0)
        c_ = drift(since, d, tuple(qp + np.array([0, 0, 0.55])), 1.0, 0.85, math.pi - 0.3, math.pi - 0.25, 0.7, 0.75, 38)
        return shot(lib, t, since, c_, items, dof=1.0)
    items, an = archer(lib, t, draw=0.0, aim=0.2, expr='shock', quiver_n=0, yaw=0.2)
    c_ = drift(since, d, tuple(an['head']), 1.6, 1.35, 0.2, 0.15, 0.02, 0.02, 38)
    return shot(lib, t, since, c_, items, dof=1.0)


EMP_SUM = (SUM[0] + 1.3, SUM[1] - 1.4)


def emperor_arrow(lib, t, expr='nervous', talk=False, arms=('hold_high', 'hip')):
    it, an = pose(lib, 'emperor', EMP_SUM, yaw=-0.6, t=t, expr=expr, arms=arms, talk=talk, fx=('sweat',))
    hand = np.array(an['hand_l'])
    it += MC.arrow(lib, chain(T(*(hand + np.array([0, 0, -0.45]))), Rx(math.pi / 2)) @ S(1.0))
    return it, an


def s_stole(lib, t, x, st):
    k, since, d = which(x, t, 3)
    emp, an = emperor_arrow(lib, t, expr='nervous')
    arc, _ = archer(lib, t, draw=0.0, aim=0.2, expr='shock', quiver_n=0, yaw=0.9)
    if k == 0:
        c_ = drift(since, d, (SUM[0] + 0.7, SUM[1] - 0.7, 1.2), 4.2, 3.6, -0.35, -0.3, 0.02, 0.02, 42)
        return shot(lib, t, since, c_, emp + arc, dof=0.3)
    c_ = drift(since, d, tuple(an['head'] + np.array([0, 0, 0.0])), 1.7, 1.45, -0.5, -0.45, 0.02, 0.02, 38)
    return shot(lib, t, since, c_, emp + arc, dof=0.8)


def s_freeze(lib, t, x, st):
    k, since, d = which(x, t, 1, 6)
    emp, an = emperor_arrow(lib, t, expr='worried' if k else 'shock', talk=True,
                            arms=('hold_high', 'up' if k == 0 else 'point'))
    arc, _ = archer(lib, t, draw=0.0, aim=0.2, expr='shock', quiver_n=0, yaw=0.9)
    if k == 1:      # he points at the last sun as he warns
        c_ = drift(since, d, (SUM[0] + 0.6, SUM[1] - 0.6, 1.3), 4.6, 4.0, -0.6, -0.5, 0.0, 0.02, 44)
        its, spr = sum_sky(lib, c_, t, [LAST], expr='nervous', flee=0.6)
        return shot(lib, t, since, c_, emp + arc + its, sprites=spr, dof=0.3)
    c_ = drift(since, d, tuple(an['head']), 2.2 if k == 0 else 1.6, 1.9 if k == 0 else 1.4, -0.35, -0.3, 0.02, 0.02, 38)
    return shot(lib, t, since, c_, emp + arc, dof=0.7)


def s_lowered(lib, t, x, st):
    u = E.ease(min(1.0, t / max(x.dur * 0.8, 0.4)))
    items, an = archer(lib, t, draw=0.0, aim=0.6 * (1 - u) - 0.4 * u, expr='sad' if u < 0.6 else 'smile', quiver_n=0)
    emp, _ = emperor_arrow(lib, t, expr='happy')
    c_ = drift(t, x.dur, (SUM[0] + 0.6, SUM[1] - 0.4, 1.1), 5.0, 4.4, 0.25, 0.2, 0.05, 0.04, 42)
    its, spr = sum_sky(lib, c_, t, [LAST], expr='nervous', flee=0.6)
    return shot(lib, t, t, c_, items + emp + its, sprites=spr, dof=0.3)


# ---------------------------------------------------------------- 29-32: one sun
LAST_SKY = np.array([0.0, 170.0, 62.0])


def one_sun(lib, c_, t, pos, expr='smile', r=SUN_R_SKY, col=None):
    eye = np.asarray(c_['eye'], float)
    p = np.asarray(pos, float)
    dusk = col is not None
    its = MC.sun_head(lib, tuple(p), r, face_to(p, eye), t, expr, seed=LAST, col=col, glow=0.45 if dusk else 1.0)
    spr = [MC.sun_glow(lib, c_, tuple(p + (p - eye) / np.linalg.norm(p - eye) * r * 1.2), r,
                       a=0.18 if dusk else 0.4)]
    return its, spr


def s_rules(lib, t, x, st):
    c_ = drift(t, x.dur, (0.0, 30.0, 18.0), 60.0, 54.0, 0.05, 0.0, 0.05, 0.08, 44)
    its, spr = one_sun(lib, c_, t, LAST_SKY + np.array([0, 0, 2.0 * t]), 'smile')
    return shot(lib, t, t, c_, its + villagers(lib, t, expr='happy', fx=()), sprites=spr, dof=0.0, light='ts_day')


def s_today(lib, t, x, st):
    k, since, d = which(x, t, 5)
    if k == 0:
        c_ = drift(since, d, (-2.0, 4.0, 3.0), 26.0, 22.0, -0.2, -0.1, 0.12, 0.1, 44)
        its, spr = one_sun(lib, c_, t, LAST_SKY, 'smile')
        items = villagers(lib, t, expr='happy', fx=())
        return shot(lib, t, since, c_, items + its, sprites=spr, dof=0.0)
    c_ = drift(since, d, tuple(LAST_SKY), 40.0, 34.0, 0.0, 0.0, -0.1, -0.1, 30)
    its, spr = one_sun(lib, c_, t, LAST_SKY, 'happy')
    return shot(lib, t, since, c_, its, sprites=spr, dof=0.0)


DUSK_SUN = np.array([80.0, 300.0, 118.0])
DUSK_EYE = np.array([60.0, 20.0, 8.0])
PEAK = np.array([80.0, 240.0, 70.0])


def s_hides(lib, t, x, st):
    u = E.ease(min(1.0, t / max(x.dur, 0.5)))
    pos = DUSK_SUN + np.array([0, 0, -40.0 * u])
    c_ = move(t, x.dur, cam(DUSK_EYE, PEAK + np.array([0, 0, -6.0]), 30), cam(DUSK_EYE + np.array([0, 4.0, 0.5]),
                                                                             PEAK + np.array([0, 0, -4.0]), 26))
    its, spr = one_sun(lib, c_, t, pos, 'nervous', r=12.0, col='#FF7A2A')
    return shot(lib, t, t, c_, its, sprites=spr, dof=0.0, light='ts_dusk')


def s_incase(lib, t, x, st):
    peek = 0.0 if t < 0.15 else (min(1.0, (t - 0.15) / 0.25) if t < 0.75 else max(0.0, 1 - (t - 0.75) / 0.2))
    pos = np.array([80.0, 300.0, 76.0 + 18.0 * peek])
    c_ = move(t, x.dur, cam(DUSK_EYE, PEAK + np.array([0, 0, 2.0]), 9), cam(DUSK_EYE, PEAK + np.array([0, 0, 2.5]), 8.5))
    its, spr = one_sun(lib, c_, t, pos, 'scared', r=12.0, col='#FF7A2A')
    return shot(lib, t, t, c_, its, sprites=spr, dof=0.0, light='ts_dusk')


SCENES = {
    'hook': dict(set=_summit, draw=s_hook),
    'allten': dict(set=_summit, draw=s_allten),
    'brothers': dict(set=_fusang, draw=s_brothers),
    'turns': dict(set=_fusang, draw=s_turns),
    'bored': dict(set=_fusang, draw=s_bored),
    'together': dict(set=_fusang, draw=s_together),
    'boil': dict(set=_valley_hot, draw=s_boil),
    'dust': dict(set=_valley_hot, draw=s_dust),
    'rocks': dict(set=_valley_hot, draw=s_rocks),
    'begged': dict(set=_valley_hot, draw=s_begged),
    'laughed': dict(set=_valley_hot, draw=s_laughed),
    'archer': dict(set=_hall, draw=s_archer),
    'climb': dict(set=_summit, draw=s_climb),
    'taunt': dict(set=_summit, draw=s_taunt),
    'fire': dict(set=_summit, draw=s_fire),
    'burst': dict(set=_summit, draw=s_burst),
    'crow': dict(set=_valley_hot, draw=s_crow),
    'stopped': dict(set=_summit, draw=s_stopped),
    'two': dict(set=_summit, draw=s_two),
    'three': dict(set=_summit, draw=s_three),
    'scatter': dict(set=_summit, draw=s_scatter),
    'count': dict(set=_summit, draw=s_count),
    'nine': dict(set=_summit, draw=s_nine),
    'last': dict(set=_summit, draw=s_last),
    'reach': dict(set=_summit, draw=s_reach),
    'gone': dict(set=_summit, draw=s_gone),
    'stole': dict(set=_summit, draw=s_stole),
    'freeze': dict(set=_summit, draw=s_freeze),
    'lowered': dict(set=_summit, draw=s_lowered),
    'rules': dict(set=_valley_day, draw=s_rules),
    'today': dict(set=_valley_day, draw=s_today),
    'hides': dict(set=_valley_day, draw=s_hides),
    'incase': dict(set=_valley_day, draw=s_incase),
}
