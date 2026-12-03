"""The Pearl Vase: one scene per narration line, cut like GJ's dragon-jar reference (a new set-up every 1-2 s on the
caption beats, slow push-ins and drifts, close-ups of the things, crowds of drawn people in a lit 3D world).

Each scene is dict(set=..., draw=fn); fn(lib, t, x, st) returns a shot dict for ../ballhead-toon/episode3d.py.
x.W gives each word of the scene's line(s) its caption's start: beats(x, *words) cuts on word positions.
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import look  # noqa: E402,F401  (cut-outs, soft set, sans captions: before episode3d/stage are used)
sys.path.insert(0, os.path.join(HERE, '..', 'ballhead-toon'))
import castle3d as C  # noqa: E402
import episode3d as E  # noqa: E402
import fx3d as F  # noqa: E402
import people  # noqa: E402
import props as PV  # noqa: E402
import stage  # noqa: E402
from geo import T, S, Ry, Rz, chain  # noqa: E402

HX, HY = PV.HALL
TX, TY = PV.THRONE
VX, VY = PV.VASE_AT

# ---------------------------------------------------------------- lights
stage.LIGHT['hall'] = dict(sun_dir=(-0.55, -0.25, 0.78), sun_col=(1.25, 1.02, 0.78), amb_top=(0.52, 0.42, 0.36),
                           amb_bot=(0.30, 0.20, 0.15), sky=None, fog_col=(0.30, 0.20, 0.14), fog_d=0.02,
                           fog_start=10, fog_max=0.35, ramp=(-0.45, 0.85), rim=0.25, rim_col=(1.0, 0.8, 0.55),
                           shadow=dict(radius=9.0, soft=2.4), head_lit_mul=1.15, head_shade_mul=1.1)
stage.LIGHT['moon'] = dict(sun_dir=(0.35, 0.55, 0.75), sun_col=(0.55, 0.62, 1.05), amb_top=(0.24, 0.28, 0.55),
                           amb_bot=(0.10, 0.10, 0.22), sky='toon:night', fog_col=(0.12, 0.14, 0.32), fog_d=0.012,
                           fog_start=12, fog_max=0.7, ramp=(-0.45, 0.85), rim=0.35, rim_col=(0.6, 0.7, 1.0),
                           shadow=dict(radius=9.0, soft=2.5), head_lit_mul=1.5, head_shade_mul=1.3)
stage.LIGHT['vase_in'] = dict(sun_dir=(0.2, -0.3, 0.93), sun_col=(1.3, 0.95, 0.6), amb_top=(0.40, 0.30, 0.24),
                              amb_bot=(0.20, 0.13, 0.10), sky=None, fog_col=(0.1, 0.06, 0.04), fog_d=0.0,
                              fog_start=20, fog_max=0.0, ramp=(-0.45, 0.85), rim=0.3, rim_col=(1.0, 0.75, 0.45),
                              shadow=dict(radius=3.0, soft=1.5))
stage.LIGHT['underground'] = dict(sun_dir=(-0.4, -0.6, 0.7), sun_col=(1.4, 1.2, 1.0), amb_top=(0.42, 0.44, 0.6),
                                  amb_bot=(0.3, 0.2, 0.16), sky='toon:dawn', fog_col=(0.6, 0.5, 0.6), fog_d=0.004,
                                  fog_start=30, fog_max=0.4, ramp=(-0.45, 0.85), shadow=dict(radius=12.0, soft=2.4))

# ---------------------------------------------------------------- the cast (2D drawings in the 3D world)
LOOKS = {
    'inventor': dict(hat='beret', hat_col='#2A2E3A', hair='short', hair_col='#2A1E1A', outfit='robe', top='#2F5FB8',
                     extra=dict(collar='#F4F0E6', belt='#F2C230', hem='#24488E'), build='coat', seed=31),
    'king': dict(hat='crown', hat_col='#F2B83A', hair='short', hair_col='#D8D2C8', outfit='robe', top='#5A2A8A',
                 extra=dict(collar='#F4F0E6', sash='#E8423A', belt='#F2B83A', hem='#F2B83A'), build='big',
                 face=dict(mustache='walrus', mustache_col='#D8D2C8'), seed=33),
    'g1': dict(hat='kettle', hat_col='#9AA3AE', hair='short', hair_col='#C8642A', outfit='tabard', top='#B8222A',
               bottom='#6A4A2E', build='regular', seed=5),
    'g2': dict(hat='helmet', hat_col='#9AA3AE', hat_trim='#6A6F78', hair='short', hair_col='#3A2A20', outfit='tabard',
               top='#B8222A', bottom='#4A4A52', build='slim', face=dict(beard=True, beard_col='#3A2A20'), seed=7),
    'g3': dict(hat='kettle', hat_col='#8E96A2', hair='short', hair_col='#2A2020', outfit='tabard', top='#B8222A',
               bottom='#3E3E46', build='tall', face=dict(mustache='chevron'), seed=21),
    'c1': dict(hat='beret', hat_col='#2E7A4A', hair='short', hair_col='#8A5A34', outfit='robe', top='#3E8A5A',
               extra=dict(collar='#F4F0E6', belt='#2A2A30'), build='round', seed=41),
    'c2': dict(hat='bowler', hat_col='#3A2A22', hair='short', hair_col='#1E1A1C', outfit='robe', top='#C8642A',
               extra=dict(collar='#F4F0E6', belt='#5A3A22'), build='regular', face=dict(mustache='handlebar'), seed=43),
    'c3': dict(hat='headband', hat_col='#E8423A', hair='short', hair_col='#E0B050', outfit='robe', top='#8A3A6A',
               extra=dict(collar='#F4F0E6', belt='#F2C230'), build='slim', seed=45),
    'c4': dict(hat=None, hair='short', hair_col='#5A3A22', outfit='robe', top='#2A6E8A',
               extra=dict(collar='#F4F0E6', belt='#E8B83A'), build='big', face=dict(beard=True, beard_col='#5A3A22'),
               seed=47),
}
PP = {k: people.Person(v) for k, v in LOOKS.items()}
GUARDS = ['g1', 'g2', 'g3']
COURT = ['c1', 'c2', 'c3', 'c4']


def pose(lib, who, at, yaw=0.0, z=0.0, **kw):
    return PP[who].pose(lib, at=at, yaw=yaw, z=z, **kw)


def face_to(a, b):
    """The yaw that turns someone at a to face b (people face -Y at yaw 0)."""
    return math.atan2(b[0] - a[0], -(b[1] - a[1]))


# ---------------------------------------------------------------- cameras and beats
def cam(eye, target, fov=40.0, roll=0.0):
    return dict(eye=tuple(map(float, eye)), target=tuple(map(float, target)), fov=float(fov), roll=float(roll))


def move(t, dur, a, b, e=E.ease):
    u = e(min(max(t / max(dur, 1e-3), 0.0), 1.0))
    return dict(eye=E.lerp(a['eye'], b['eye'], u), target=E.lerp(a['target'], b['target'], u),
                fov=a['fov'] + (b['fov'] - a['fov']) * u, roll=a.get('roll', 0) + (b.get('roll', 0) - a.get('roll', 0)) * u)


def around(target, dist, yaw, pitch, fov=40.0, roll=0.0):
    """A camera dist metres from target: yaw 0 is in front (-Y), + to the right; pitch + looks down."""
    tx, ty, tz = target
    ex = tx + dist * math.cos(pitch) * math.sin(yaw)
    ey = ty - dist * math.cos(pitch) * math.cos(yaw)
    ez = tz + dist * math.sin(pitch)
    return cam((ex, ey, ez), target, fov, roll)


def drift(t, dur, target, d0, d1, y0, y1, p0, p1=None, fov=40.0, t1=None):
    """A slow move round a target: distance d0->d1, yaw y0->y1, pitch p0->p1 (the reference's push-ins and drifts)."""
    u = E.ease(min(max(t / max(dur, 1e-3), 0.0), 1.0))
    tg = target if t1 is None else E.lerp(target, t1, u)
    return around(tg, d0 + (d1 - d0) * u, y0 + (y1 - y0) * u, p0 + ((p0 if p1 is None else p1) - p0) * u, fov)


def beats(x, *words):
    """Shot start times: 0, then for each word (0-based, counted over the scene's lines) the start of the caption that
    shows it, so cuts stay on their words whatever the voice or speed."""
    return [0.0] + [x.W[w] - 0.06 for w in words if w < len(x.W)]


def shot_dur(bt, k, x):
    return (bt[k + 1] if k + 1 < len(bt) else x.dur) - bt[k]


# ---------------------------------------------------------------- sets
def _hall(lib):
    items, st = PV.hall(lib)
    items = list(items) + PV.vase(lib, T(VX, VY, 0))[:0]
    return items, st


def _castle_items(lib):
    items = C.castle(lib, night=False, field=True)
    return list(items[0] if isinstance(items, tuple) else items)


def _castle_day(lib):
    return _castle_items(lib), dict(light='castle_day')


def _castle_night(lib):
    return _castle_items(lib), dict(light='moon')


def _hill_dusk(lib):
    return _castle_items(lib) + PV.hill(lib), dict(light='castle_dawn')


def _hill_night(lib):
    return _castle_items(lib) + PV.hill(lib), dict(light='moon')


def _ruins(lib):
    items = [it for it in C.field_scene(lib)] + PV.rubble(lib, y=0.0) + PV.hill(lib)
    return items, dict(light='castle_dawn')


def _inside(lib):
    return [], dict(light='vase_in')


def _earth(lib):
    items, base = PV.earth_block(lib)
    return items, dict(light='underground')


HALL_SET = dict(set=_hall)


def _castle_open(lib):
    items = C.castle(lib, night=False, field=True, gate_open=1.0)
    return list(items[0] if isinstance(items, tuple) else items), dict(light='castle_day')


# ---------------------------------------------------------------- shared pieces
INV = (VX + 0.85, VY - 1.62)                  # where the inventor stands by fish 0
MOUTH0 = PV.mouth_pos(0, T(VX, VY, 0))
CLAM0 = PV.clam_pos(0, T(VX, VY, 0))


def vase_items(lib, t, drops=None, shake=0.0, empty=()):
    return PV.vase(lib, T(VX, VY, 0), t=t, drops=drops, shake=shake, empty=empty)


def hall_lights(lib, c_, t):
    spr, lamps = [], []
    for k, (x, y) in enumerate(PV.BRAZIERS):
        spr += F.flame(lib, c_, (x, y, 1.42), t, size=0.42, seed=k)
        lamps.append(dict(pos=(x, y, 1.9), col=(2.6, 1.4, 0.6), range=8.0))
    lamps.sort(key=lambda l: np.linalg.norm(np.subtract(l['pos'], c_['target'])))
    return spr, lamps[:4]


def shot(lib, t, since, c_, items, light=None, sprites=(), lamps=(), dof=0.4, fire=None, env_mod=None):
    """A shot dict. fire: 'hall' adds the braziers' flames and light."""
    spr, lm = list(sprites), list(lamps)
    if fire == 'hall':
        s2, l2 = hall_lights(lib, c_, t)
        spr += s2
        lm += l2
    d = dict(cam=c_, items=items, cut=since, sprites=spr, lamps=lm[:4], post=dict(dof=dof))
    if light:
        d['light'] = light
    if env_mod:
        d['env_mod'] = env_mod
    return d


def king_throne(lib, t, expr='bored', arms=('hip', 'hip'), **kw):
    return pose(lib, 'king', (TX, TY - 0.12), yaw=0.0, z=0.5, sit=0.55, expr=expr, arms=arms, t=t, **kw)


def throne_guards(lib, t, expr='neutral', arms=('down', 'down'), **kw):
    items = []
    for who, gx, yw in (('g1', -1.75, 0.2), ('g2', 1.75, -0.2)):
        it, _ = pose(lib, who, (TX + gx, TY - 1.35), yaw=yw, z=0.5, expr=expr, arms=arms, t=t, **kw)
        items += it
    return items


def courtiers(lib, t, expr='laugh', bob=0.0, close=False, **kw):
    """The court standing along both sides of the carpet, turned towards the middle of the hall (close: bunched in
    the middle of the carpet, facing the camera, for the narrow frame)."""
    items = []
    spots = (('c1', HX - 2.0, HY + 3.4, -0.9), ('c2', HX + 2.0, HY + 3.0, 0.9), ('c3', HX - 2.1, HY + 1.0, -1.1),
             ('c4', HX + 2.1, HY + 0.6, 1.1))
    if close:
        spots = (('c1', HX - 0.95, HY + 2.2, 0.3), ('c2', HX + 0.9, HY + 1.9, -0.3), ('c3', HX - 0.3, HY + 3.4, 0.1),
                 ('c4', HX + 0.5, HY + 4.1, -0.1))
    for k, (who, x, y, yw) in enumerate(spots):
        lean = bob * 0.12 * math.sin(t * 9 + k)
        it, _ = pose(lib, who, (x, y), yaw=yw, expr=expr, t=t + k, lean=lean, **kw)
        items += it
    return items


def _moon_tex(lib):
    key = 'pv_moon_tex'
    if not lib.r.texture(key):
        import skia
        n = 256
        arr = np.zeros((n, n, 4), np.uint8)
        c = skia.Surface(arr).getCanvas()
        glow = skia.Paint(AntiAlias=True, Color=skia.Color(255, 244, 214, 90),
                          MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 18))
        c.drawCircle(n / 2, n / 2, n * 0.34, glow)
        c.drawCircle(n / 2, n / 2, n * 0.27, skia.Paint(AntiAlias=True, Color=skia.Color(255, 248, 226, 255)))
        for (x, y, r) in ((0.44, 0.42, 0.05), (0.58, 0.55, 0.035), (0.5, 0.62, 0.025)):
            c.drawCircle(n * x, n * y, n * r, skia.Paint(AntiAlias=True, Color=skia.Color(232, 222, 196, 255)))
        lib.r.texture(key, arr, repeat=False)
    return key


def moon_for(lib, c_, right=0.1, up=0.22, size=16.0):
    """The moon placed in this camera's sky: right/up are fractions of the half view (vertical half-angle)."""
    e, tg = np.asarray(c_['eye'], float), np.asarray(c_['target'], float)
    d = (tg - e) / np.linalg.norm(tg - e)
    r = np.cross(d, [0, 0, 1.0])
    r /= np.linalg.norm(r)
    u = np.cross(r, d)
    k = math.tan(math.radians(c_['fov']) / 2) * 200.0
    return _moon_sprite(lib, c_, tuple(e + d * 200.0 + r * right * k + u * up * k), size)


def _moon_sprite(lib, c_, pos, size):
    """A big pale moon in the night sky (a sprite, so the night fog doesn't swallow it)."""
    m = lib.mesh('quad', lambda: people.geo.quad(1, 1))
    return (m, stage.billboard(c_, pos, size), dict(mode='alpha', tex=_moon_tex(lib)))


# ---------------------------------------------------------------- 0-4: the hall, the warning, the laugh, the vase
def s_hook(lib, t, x, st):
    bt = beats(x, 7)
    k, since = E.shot(bt, t)
    d = shot_dur(bt, k, x)
    pm = PV.PEARL_R
    if k == 0:      # he lifts a pearl up to the fish's mouth
        u = E.ease(min(1.0, t / max(d, 0.5)))
        p = MOUTH0 + np.array([0.32, -0.30, -0.22]) * (1 - u)
        it, an = pose(lib, 'inventor', INV, yaw=-0.35, expr='determined', arms=('down', ('world', tuple(p))), t=t)
        items = it + vase_items(lib, t, empty=(0,))
        items.append((lib.mesh('pv_pearl', lambda: people.geo.sphere(pm, 24, 16)), T(*p), PV._m(PV.PEARL, spec=1.0,
                                                                                               shin=60)))
        c_ = drift(since, d, (INV[0] - 0.15, INV[1] + 0.2, 1.2), 2.9, 2.5, -0.5, -0.42, 0.02, 0.0, 40)
        return shot(lib, t, since, c_, items, fire='hall', dof=0.5)
    u = E.ease(min(1.0, since / 0.45))           # the pearl slides into the mouth and the fish holds it
    p = MOUTH0 + np.array([0.12, -0.16, -0.08]) * (1 - u)
    items = vase_items(lib, t, empty=(0,))
    items.append((lib.mesh('pv_pearl', lambda: people.geo.sphere(pm, 24, 16)), T(*p), PV._m(PV.PEARL, spec=1.0,
                                                                                           shin=60)))
    c_ = drift(since, d, tuple(MOUTH0 + [0, 0, -0.02]), 1.05, 0.85, 0.55, 0.45, 0.05, 0.02, 36)
    spr = F.star(lib, c_, tuple(MOUTH0 + [0.02, -0.05, 0.05]), 0.18, t=since - 0.42)
    return shot(lib, t, since, c_, items, fire='hall', sprites=spr, dof=1.0)


def s_warn(lib, t, x, st):
    bt = beats(x, 4, 8)
    k, since = E.shot(bt, t)
    d = shot_dur(bt, k, x)
    if k == 0:      # the king, bored on his throne
        it, _ = king_throne(lib, t, expr='bored', arms=('hip', 'chin'))
        items = it + throne_guards(lib, t)
        c_ = drift(since, d, (TX, TY - 0.3, 1.55), 3.6, 3.0, 0.12, 0.06, -0.02, 0.0, 38)
        return shot(lib, t, since, c_, items, fire='hall', dof=0.6)
    inv = INV
    if k == 1:      # he points at the vase and warns the king (the throne is behind the camera)
        it, _ = pose(lib, 'inventor', inv, yaw=math.pi - 0.5, expr='determined', arms=('point', 'down'), talk=True, t=t)
        items = it + vase_items(lib, t)
        c_ = drift(since, d, (inv[0] - 0.1, inv[1] + 0.1, 1.15), 2.8, 2.4, math.pi - 0.45, math.pi - 0.38, 0.02, 0.0,
                   40)
        return shot(lib, t, since, c_, items, fire='hall', dof=0.7)
    it, _ = pose(lib, 'inventor', inv, yaw=math.pi - 0.25, expr='shock', arms=('up', 'up'), talk=True, t=t)
    items = it + vase_items(lib, t)
    c_ = drift(since, d, (inv[0], inv[1], 1.28), 1.3, 1.1, math.pi - 0.35, math.pi - 0.3, 0.0, 0.0, 34)
    return shot(lib, t, since, c_, items, fire='hall', dof=1.0)


def s_laugh(lib, t, x, st):
    bt = beats(x, 3)
    k, since = E.shot(bt, t)
    d = shot_dur(bt, k, x)
    if k == 0:      # the whole court laughing
        it, _ = king_throne(lib, t, expr='laugh', arms=('hip', 'hip'), lean=0.1 * math.sin(t * 10))
        items = it + throne_guards(lib, t, expr='laugh') + courtiers(lib, t, expr='laugh', bob=1.0, close=True)
        c_ = drift(since, d, (HX, HY + 3.6, 1.3), 6.4, 5.8, 0.05, 0.0, 0.05, 0.04, 48)
        return shot(lib, t, since, c_, items, fire='hall', dof=0.3)
    it, _ = king_throne(lib, t, expr='laughcry', arms=('hip', 'hip'), lean=0.12 * math.sin(t * 12))
    items = it + throne_guards(lib, t, expr='laugh')
    c_ = drift(since, d, (TX, TY - 0.15, 1.82), 1.6, 1.35, 0.05, 0.0, 0.0, 0.0, 36)
    return shot(lib, t, since, c_, items, fire='hall', dof=1.0)


def s_vase(lib, t, x, st):
    bt = beats(x, 8)
    k, since = E.shot(bt, t)
    d = shot_dur(bt, k, x)
    items = vase_items(lib, t)
    if k == 0:      # round the shoulder: the eight fish
        c_ = drift(since, d, (VX, VY, 1.6), 3.9, 3.5, -0.7, 0.3, 0.3, 0.24, 42)
        return shot(lib, t, since, c_, items, fire='hall', dof=0.5)
    it, _ = pose(lib, 'inventor', (VX + 1.25, VY - 1.25), yaw=-0.5, expr='smug', arms=('hip', 'hip'), t=t)
    c_ = drift(since, d, (VX + 0.45, VY, 1.45), 5.2, 4.6, 0.35, 0.28, -0.1, -0.06, 44)
    return shot(lib, t, since, c_, items + it, fire='hall', dof=0.3)


def s_clams(lib, t, x, st):
    bt = beats(x, 7)
    k, since = E.shot(bt, t)
    d = shot_dur(bt, k, x)
    items = vase_items(lib, t)
    if k == 0:      # a fish holding its pearl
        c_ = drift(since, d, tuple(MOUTH0 + [0, 0, -0.05]), 1.25, 1.1, 1.15, 1.0, 0.08, 0.05, 36)
        return shot(lib, t, since, c_, items, fire='hall', dof=1.0)
    a = cam(tuple(CLAM0 + [1.25, -1.05, 1.25]), tuple(MOUTH0 + [0, -0.05, -0.25]), 40)   # tilt down to the clam
    b = cam(tuple(CLAM0 + [1.05, -0.95, 0.65]), tuple(CLAM0 + [0, -0.05, 0.2]), 40)
    return shot(lib, t, since, move(since, d, a, b), items, fire='hall', dof=0.9)


# ---------------------------------------------------------------- 5-6: the king won't run
def s_walls(lib, t, x, st):
    bt = beats(x, 5)
    k, since = E.shot(bt, t)
    d = shot_dur(bt, k, x)
    if k == 0:      # the king on his wall, proud
        it, _ = pose(lib, 'king', (2.0, 0.2), yaw=math.pi, z=C.WALL_Z, expr='smug', arms=('hip', 'hip'), t=t)
        items = list(it)
        for k2, gx in enumerate((-2.2, 5.6)):
            g, _ = pose(lib, GUARDS[k2], (gx, -0.6), yaw=math.pi + 0.3, z=C.WALL_Z, expr='neutral', t=t)
            items += g
        c_ = drift(since, d, (2.0, 0.2, C.WALL_Z + 1.25), 2.8, 2.4, math.pi + 0.35, math.pi + 0.25, -0.05, -0.02, 40)
        return shot(lib, t, since, c_, items, dof=0.6)
    items = []
    for k2, gx in enumerate((-6.0, -2.2, 2.0, 5.6, 9.0)):
        g, _ = pose(lib, GUARDS[k2 % 3] if k2 != 2 else 'king', (gx, -0.9), yaw=0.0, z=C.WALL_Z, expr='smug', t=t)
        items += g
    c_ = move(since, d, cam((-7.0, -20.0, 1.0), (0.0, 0.0, 6.5), 44), cam((-5.5, -17.5, 1.1), (0.0, 0.0, 6.8), 44))
    return shot(lib, t, since, c_, items, dof=0.0)


def s_nope(lib, t, x, st):
    bt = beats(x, 6)
    k, since = E.shot(bt, t)
    d = shot_dur(bt, k, x)
    if k == 0:
        it, _ = king_throne(lib, t, expr='smug', arms=('cross', 'cross'))
        c_ = drift(since, d, (TX, TY - 0.15, 1.8), 1.9, 1.6, -0.12, -0.08, 0.0, 0.0, 36)
        return shot(lib, t, since, c_, it + throne_guards(lib, t), fire='hall', dof=1.0)
    c_ = drift(since, d, (VX, VY, 1.3), 4.4, 4.1, -0.3, -0.25, 0.02, 0.02, 42)
    return shot(lib, t, since, c_, vase_items(lib, t), fire='hall', dof=0.3)


# ---------------------------------------------------------------- 7-12: the false alarm, the laughing, out he goes
def s_false(lib, t, x, st):
    bt = beats(x, 3)
    k, since = E.shot(bt, t)
    d = shot_dur(bt, k, x)
    drop_t = bt[1] + 0.2 if len(bt) > 1 else 0.5
    items = vase_items(lib, t, drops={0: drop_t})
    if k == 0:      # a month later: the hall, the court going about its day
        it, _ = king_throne(lib, t, expr='bored', arms=('hip', 'chin'))
        items += it + throne_guards(lib, t) + courtiers(lib, t, expr='neutral')
        c_ = drift(since, d, (HX - 1.2, HY + 3.5, 1.4), 9.0, 8.4, -0.35, -0.3, 0.12, 0.1, 44)
        return shot(lib, t, since, c_, items, fire='hall', dof=0.2)
    c_ = drift(since, d, tuple((MOUTH0 + CLAM0) / 2 + [0, 0, 0.1]), 2.0, 1.9, 0.9, 0.85, 0.05, 0.05, 40)
    return shot(lib, t, since, c_, items, fire='hall', dof=0.8)


def s_nothing(lib, t, x, st):
    items = vase_items(lib, t + 10, drops={0: 0.0})
    it, _ = king_throne(lib, t, expr='side_eye', arms=('hip', 'hip'))
    items += it + throne_guards(lib, t, expr='side_eye') + courtiers(lib, t, expr='side_eye')
    c_ = drift(t, x.dur, (HX - 0.6, HY + 4.0, 1.4), 8.6, 8.4, -0.2, -0.18, 0.1, 0.1, 44)
    return shot(lib, t, t, c_, items, fire='hall', dof=0.2)


SOUP_AT = (TX + 0.0, TY - 1.05)


def tray(lib):
    tb = lib.mesh('pv_tray_tab', lambda: people.geo.rbox(0.9, 0.55, 0.06, r=0.02, center=(0, 0, 0.7)))
    lg = lib.mesh('pv_tray_leg', lambda: people.geo.cylinder(0.04, 0.68, 10))
    return [(tb, T(SOUP_AT[0], SOUP_AT[1], 0.5), PV._m('#8A5A34')),
            (lg, T(SOUP_AT[0], SOUP_AT[1], 0.5), PV._m('#6A4428'))] + PV.soup(lib, T(SOUP_AT[0], SOUP_AT[1] - 0.04,
                                                                                    1.23))


def s_soup(lib, t, x, st):
    bt = beats(x, 6)
    k, since = E.shot(bt, t)
    d = shot_dur(bt, k, x)
    items = tray(lib)
    if k == 0:      # dead still soup
        c_ = drift(since, d, (SOUP_AT[0], SOUP_AT[1] - 0.04, 1.3), 0.75, 0.62, 0.3, 0.25, 0.75, 0.8, 38)
        return shot(lib, t, since, c_, items, fire='hall', dof=1.2)
    it, _ = king_throne(lib, t, expr='unimpressed', arms=('hip', 'hip'), look=(0, -0.2))
    c_ = drift(since, d, (TX, TY - 0.6, 1.55), 2.3, 2.0, 0.25, 0.2, 0.05, 0.05, 38)
    return shot(lib, t, since, c_, items + it, fire='hall', dof=0.8)


BANQUET_Y = HY - 2.6


def banquet_people(lib, t, expr='laughcry', bob=1.0):
    items = []
    spots = (('c1', HX - 1.2, BANQUET_Y + 0.85, math.pi), ('c3', HX + 0.4, BANQUET_Y + 0.85, math.pi),
             ('c2', HX - 0.4, BANQUET_Y - 0.85, 0.0), ('c4', HX + 1.3, BANQUET_Y - 0.85, 0.0))
    for k, (who, px, py, yw) in enumerate(spots):
        it, _ = pose(lib, who, (px, py), yaw=yw, expr=expr, t=t + k, lean=bob * 0.15 * math.sin(t * 10 + k * 1.7),
                     arms=('hip', 'hip') if k % 2 else ('up', 'up'))
        items += it
    return items


def s_harder(lib, t, x, st):
    bt = beats(x, 3)
    k, since = E.shot(bt, t)
    d = shot_dur(bt, k, x)
    items = PV.banquet(lib, T(HX, BANQUET_Y, 0)) + banquet_people(lib, t)
    if k == 0:
        c_ = drift(since, d, (HX, BANQUET_Y, 1.2), 4.4, 3.9, 0.55, 0.45, 0.22, 0.18, 44)
        return shot(lib, t, since, c_, items, fire='hall', dof=0.4)
    c_ = drift(since, d, (HX - 0.4, BANQUET_Y - 0.85, 1.25), 1.6, 1.35, 0.15, 0.1, 0.05, 0.03, 36)
    return shot(lib, t, since, c_, items, fire='hall', dof=1.0)


def s_fishbowl(lib, t, x, st):
    bt = beats(x, 6)
    k, since = E.shot(bt, t)
    d = shot_dur(bt, k, x)
    if k == 0:      # the king points at the vase, laughing
        it, _ = king_throne(lib, t, expr='smug_grin', arms=('point', 'hip'))
        c_ = drift(since, d, (TX - 0.2, TY - 0.2, 1.65), 2.5, 2.2, -0.45, -0.38, 0.03, 0.02, 38)
        return shot(lib, t, since, c_, it + throne_guards(lib, t, expr='smug_grin'), fire='hall', dof=0.9)
    fp = PV.mouth_pos(1, T(VX, VY, 0))         # a silly close-up of a fish's face
    c_ = drift(since, d, tuple(fp + [0, 0, 0.12]), 0.85, 0.7, -0.15, -0.1, 0.05, 0.05, 34)
    return shot(lib, t, since, c_, vase_items(lib, t), fire='hall', dof=1.2)


def s_kicked(lib, t, x, st):
    bt = beats(x, 8)
    k, since = E.shot(bt, t)
    d = shot_dur(bt, k, x)
    gy = -2.6
    if k == 0:      # thrown out of the gate
        u = min(1.0, t / max(d, 0.4))
        it, _ = pose(lib, 'inventor', (0.2, gy - 1.0 - 1.6 * u), yaw=0.15, expr='sad', arms=('front', 'front'),
                     legs='walk', walk=t * 8, lean=0.25, t=t)
        items = list(it)
        for who, gx in (('g1', -0.9), ('g2', 1.0)):
            g, _ = pose(lib, who, (gx, gy - 0.3), yaw=0.0, expr='smug_grin', arms=('front', 'hip'), t=t)
            items += g
        c_ = drift(since, d, (0.2, gy - 1.8, 1.5), 6.0, 5.4, -0.25, -0.2, 0.03, 0.02, 42)
        return shot(lib, t, since, c_, items, dof=0.3)
    u = E.ease(min(1.0, since / max(d, 0.4)))
    cy = gy - 0.4 - 3.0 * u
    items = PV.cart(lib, chain(T(0.0, cy, 0), Rz(-math.pi / 2)), roll=-u * 6)
    items += PV.vase(lib, chain(T(0.0, cy, 0.62), S(0.5)), t=t)
    g, _ = pose(lib, 'g3', (0.0, cy + 1.6), yaw=0.0, expr='laugh', arms=('front', 'front'), legs='walk', walk=t * 8,
                lean=0.2, t=t)
    items += g
    it, _ = pose(lib, 'inventor', (1.9, gy - 4.4), yaw=-0.3, expr='sad', arms=('down', 'down'), t=t)
    items += it
    c_ = drift(since, d, (0.6, gy - 2.6, 1.3), 8.0, 7.4, -0.35, -0.3, 0.05, 0.05, 44)
    return shot(lib, t, since, c_, items, dof=0.2)


# ---------------------------------------------------------------- 13-14: up the hill, alone
HXL, HYL = PV.HILL


def path_point(u):
    """The way up the hill: from the road (u=0) to the top (u=1)."""
    x0, y0 = HXL - 13.0, HYL + 7.0
    x1, y1 = HXL - 1.5, HYL + 0.8
    x, y = x0 + (x1 - x0) * u, y0 + (y1 - y0) * u
    return x, y, PV.hill_z(x, y)


def climber(lib, t, u, expr='determined'):
    """The inventor pulling the cart (with the vase, half size) up the hill at progress u."""
    x, y, z = path_point(u)
    x2, y2, z2 = path_point(max(0.0, u - 0.05))
    hd = math.atan2(y - y2, x - x2)
    cx, cy = x - 2.3 * math.cos(hd), y - 2.3 * math.sin(hd)
    cz = PV.hill_z(cx, cy)
    pitch = math.atan2(z - cz, 2.3)
    items = PV.cart(lib, chain(T(cx, cy, cz), Rz(hd), Ry(-pitch)), roll=-t * 3)
    items += PV.vase(lib, chain(T(cx, cy, cz), Rz(hd), Ry(-pitch), T(0, 0, 0.62), S(0.5)), t=t)
    it, _ = pose(lib, 'inventor', (x, y), z=z, yaw=hd - math.pi / 2, expr=expr, arms=('behind', 'behind'),
                 legs='walk', walk=t * 6, lean=0.3, t=t)
    return items + it


def s_hill(lib, t, x, st):
    bt = beats(x, 8)
    k, since = E.shot(bt, t)
    d = shot_dur(bt, k, x)
    u = 0.25 + 0.5 * t / max(x.dur, 1.0)
    items = climber(lib, t, u)
    px, py, pz = path_point(u)
    if k == 0:      # against the low sun
        c_ = drift(since, d, (px - 1.0, py, pz + 1.0), 7.5, 7.0, -0.45, -0.38, -0.03, -0.02, 40)
        return shot(lib, t, since, c_, items, dof=0.3)
    c_ = drift(since, d, (px + 2.0, py + 4.0, pz + 0.5), 13.0, 12.0, -0.55, -0.5, 0.22, 0.2, 46)
    return shot(lib, t, since, c_, items, dof=0.0)


TOP = (HXL, HYL, PV.HILL_H)
CAMP_VASE = (HXL + 0.6, HYL + 0.9)
FIRE = (HXL - 0.6, HYL - 1.0)


def camp(lib, t, c_, drops=None, inventor=None, night=False):
    vz = PV.hill_z(*CAMP_VASE) - 0.05
    items = PV.vase(lib, chain(T(CAMP_VASE[0], CAMP_VASE[1], vz), Rz(0.3)), t=t, drops=drops)
    spr = F.flame(lib, c_, (FIRE[0], FIRE[1], PV.HILL_H + 0.1), t, size=0.45, seed=3)
    lamps = [dict(pos=(FIRE[0], FIRE[1], PV.HILL_H + 0.6), col=(2.8, 1.5, 0.55), range=7.0)]
    if inventor:
        ax, ay = inventor['at']
        az = PV.hill_z(ax, ay) - 0.02
        items.append((lib.mesh('pv_stump', lambda: people.geo.cylinder(0.2, 0.4, 16)), T(ax, ay + 0.05, az - 0.02),
                      PV._m('#6A4A30')))
        it, _ = pose(lib, 'inventor', (ax, ay), z=az, **inventor['kw'])
        items += it
    return items, spr, lamps


def s_alone(lib, t, x, st):
    c_ = drift(t, x.dur, (HXL, HYL - 0.2, PV.HILL_H + 0.9), 6.0, 5.2, -0.25, -0.18, 0.06, 0.05, 42)
    items, spr, lamps = camp(lib, t, c_, inventor=dict(at=(FIRE[0] + 0.1, FIRE[1] + 0.75), kw=dict(
        yaw=0.15, sit=0.38, expr='sad', arms=('front', 'front'), t=t)))
    return shot(lib, t, t, c_, items, sprites=spr, lamps=lamps, dof=0.5, light='castle_dawn',
                env_mod=dict(sun_col=(1.6, 1.0, 0.7), amb_top=(0.32, 0.28, 0.5)))


# ---------------------------------------------------------------- 15-20: one night
def drop_close(lib, t, since, d, fish, drop_t, all_drops=None, yaw=0.9, light='moon'):
    """A close-up of one fish and its clam on the hill at night as its pearl drops."""
    vz = PV.hill_z(*CAMP_VASE) - 0.05
    M = chain(T(CAMP_VASE[0], CAMP_VASE[1], vz), Rz(0.3))
    drops = dict(all_drops or {})
    drops[fish] = drop_t
    items = PV.vase(lib, M, t=t, drops=drops)
    mp, cp = PV.mouth_pos(fish, M), PV.clam_pos(fish, M)
    a = math.atan2(mp[1] - CAMP_VASE[1], mp[0] - CAMP_VASE[0])
    c_ = drift(since, d, tuple((mp + cp) / 2 + [0, 0, 0.1]), 2.5, 2.3, a + math.pi / 2 + yaw, a + math.pi / 2 + yaw - 0.06,
               0.08, 0.06, 40)
    return shot(lib, t, since, c_, items, sprites=[moon_for(lib, c_)],
                dof=0.8, light=light)


def s_night(lib, t, x, st):
    bt = beats(x, 3)
    k, since = E.shot(bt, t)
    d = shot_dur(bt, k, x)
    drop_t = (bt[1] if len(bt) > 1 else 0.6) + 0.25
    if k == 0:
        c_ = drift(since, d, (HXL, HYL - 0.3, PV.HILL_H + 1.2), 8.5, 7.6, -0.2, -0.15, 0.1, 0.08, 42)
        items, spr, lamps = camp(lib, t, c_, drops={0: drop_t}, inventor=dict(at=(FIRE[0] + 0.1, FIRE[1] + 0.75), kw=dict(
            yaw=0.15, sit=0.38, expr='sleep', arms=('front', 'front'), t=t)))
        spr = list(spr) + [moon_for(lib, c_)]
        return shot(lib, t, since, c_, items, sprites=spr, lamps=lamps, dof=0.4, light='moon')
    return drop_close(lib, t, since, d, 0, drop_t, yaw=1.2)


def s_another(lib, t, x, st):
    return drop_close(lib, t, t, x.dur, 6, 0.15, all_drops={0: -5.0}, yaw=-1.2)


def s_all(lib, t, x, st):
    bt = beats(x, 3)
    k, since = E.shot(bt, t)
    d = shot_dur(bt, k, x)
    drops = {i: 0.2 + 0.03 * ((i * 5) % 8) for i in range(PV.N_FISH)}
    drops[0], drops[6] = -5.0, -5.0
    vz = PV.hill_z(*CAMP_VASE) - 0.05
    if k == 0:      # all eight at once
        M = chain(T(CAMP_VASE[0], CAMP_VASE[1], vz), Rz(0.3))
        items = PV.vase(lib, M, t=t, drops={i: (v if v > 0 else -5.0) for i, v in drops.items()}, shake=0.6)
        c_ = drift(since, d, (CAMP_VASE[0], CAMP_VASE[1], vz + 1.1), 4.6, 4.2, 0.25, 0.2, -0.04, -0.02, 44)
        spr = [moon_for(lib, c_)]
        return shot(lib, t, since, c_, items, sprites=spr, dof=0.3, light='moon')
    c_ = drift(since, d, (FIRE[0] + 0.1, FIRE[1] + 0.75, PV.HILL_H + 0.95), 1.4, 1.2, 0.2, 0.15, 0.0, 0.0, 36)
    items, spr, lamps = camp(lib, t, c_, drops={i: -5.0 for i in range(8)}, inventor=dict(
        at=(FIRE[0] + 0.1, FIRE[1] + 0.75), kw=dict(yaw=0.15, sit=0.38, expr='shock', arms=('up', 'up'), t=t)))
    return shot(lib, t, since, c_, items, sprites=spr, lamps=lamps, dof=1.0, light='moon')


GATE_Y = -2.6


def gate_night_items(lib, t):
    return PV.portcullis(lib, T(0.0, GATE_Y - 0.15, 0.0))


def gate_torches(lib, c_, t):
    """Two torches either side of the gate: flames and warm light, so the night gate isn't black."""
    spr, lamps = [], []
    for k, gx in enumerate((-2.6, 2.6)):
        p = (gx, GATE_Y - 0.25, 3.3)
        spr += F.flame(lib, c_, p, t, size=0.38, seed=k + 5)
        lamps.append(dict(pos=(gx, GATE_Y - 0.9, 3.4), col=(2.6, 1.4, 0.55), range=7.0))
    return spr, lamps


def s_gates(lib, t, x, st):
    bt = beats(x, 6, 11)
    k, since = E.shot(bt, t)
    d = shot_dur(bt, k, x)
    if k == 0:      # down the hill in the dark, running
        u = min(1.0, since / max(d, 0.5))
        (ax, ay), (bx, by) = PV.RUN_PATH
        px, py = ax + (bx - ax) * u, ay + (by - ay) * u
        it, _ = pose(lib, 'inventor', (px, py), z=PV.hill_z(px, py), yaw=face_to((px, py), (0.0, 0.0)) ,
                     expr='scared', legs='run', walk=t * 11, arms=('up', 'up'), t=t)
        c_ = drift(since, d, (px, py, PV.hill_z(px, py) + 1.0), 7.0, 6.5, 2.2, 2.3, 0.05, 0.05, 40)
        spr = [moon_for(lib, c_)]
        return shot(lib, t, since, c_, it, sprites=spr, dof=0.3, light='moon')
    items = gate_night_items(lib, t)
    ip = (0.4, GATE_Y - 1.0)
    if k == 1:      # at the barred gate, yelling up at the wall
        it, _ = pose(lib, 'inventor', ip, yaw=math.pi + 0.25, expr='scared', arms=('up', 'up'), talk=True, t=t,
                     look=(0, 0.35))
        c_ = drift(since, d, (ip[0] - 0.1, ip[1] + 0.6, 1.7), 4.8, 4.4, -0.7, -0.62, -0.04, -0.02, 46)
        spr, lamps = gate_torches(lib, c_, t)
        return shot(lib, t, since, c_, items + it, sprites=spr + [moon_for(lib, c_, 0.25, 0.5)], lamps=lamps, dof=0.2,
                    light='moon')
    it, _ = pose(lib, 'inventor', ip, yaw=0.15, expr='scared', arms=('up', 'up'), talk=True, t=t)
    c_ = drift(since, d, (ip[0], ip[1], 1.3), 1.45, 1.25, 0.15, 0.12, 0.02, 0.0, 36)
    spr, lamps = gate_torches(lib, c_, t)
    return shot(lib, t, since, c_, items + it, sprites=spr, lamps=lamps, dof=0.8, light='moon')


CREN = sorted(C.crenel_xs(-6.0, 6.0), key=abs)[:2]


def wall_guards(lib, t, expr1='smug_grin', expr2='laugh', talk1=True):
    """Two guards in the crenel gaps above the gate, leaning out and looking down at him."""
    items = []
    g, _ = pose(lib, 'g1', (CREN[0], -1.42), yaw=0.0, z=C.WALL_Z, expr=expr1, arms=('point', 'hip'), talk=talk1, t=t,
                look=(0, -0.35), lean=-0.28)
    items += g
    g, _ = pose(lib, 'g2', (CREN[1], -1.42), yaw=0.0, z=C.WALL_Z, expr=expr2, arms=('hip', 'hip'), t=t,
                look=(0, -0.35), lean=-0.22 + 0.06 * math.sin(t * 10))
    return items + g


def s_guard(lib, t, x, st):
    bt = beats(x, 5)
    k, since = E.shot(bt, t)
    d = shot_dur(bt, k, x)
    items = wall_guards(lib, t) + gate_night_items(lib, t)
    gx = CREN[0] if k == 0 else CREN[1]
    c_ = move(since, d, cam((gx + 0.6, -12.0, 5.2), (gx, -1.6, 7.15), 20), cam((gx + 0.5, -11.4, 5.3), (gx, -1.6, 7.15), 19))
    return shot(lib, t, since, c_, items, sprites=[moon_for(lib, c_, 0.3, 0.6, 12.0)], dof=0.4, light='moon')


def s_laughed(lib, t, x, st):
    bt = beats(x, 5)
    k, since = E.shot(bt, t)
    d = shot_dur(bt, k, x)
    if k == 0:
        items = wall_guards(lib, t, expr1='laugh', expr2='laughcry', talk1=False) + gate_night_items(lib, t)
        mx = (CREN[0] + CREN[1]) / 2
        c_ = move(since, d, cam((mx + 0.5, -14.0, 5.0), (mx, -1.6, 7.0), 26), cam((mx + 0.4, -13.2, 5.1), (mx, -1.6, 7.0), 25))
        return shot(lib, t, since, c_, items, sprites=[moon_for(lib, c_, -0.3, 0.55, 12.0)], dof=0.3, light='moon')
    u = since / max(d, 0.5)
    px, py = HXL - 12.0 + 3.0 * u, HYL + 7.0 - 2.0 * u
    it, _ = pose(lib, 'inventor', (px, py), z=PV.hill_z(px, py), yaw=face_to((px, py), (HXL, HYL)),
                 expr='sad', legs='walk', walk=t * 4, arms=('down', 'down'), t=t)
    c_ = drift(since, d, (px + 1.5, py - 1.0, PV.hill_z(px, py) + 1.2), 9.0, 9.5, 0.5, 0.55, 0.1, 0.12, 40)
    return shot(lib, t, since, c_, it, sprites=[moon_for(lib, c_)], dof=0.3, light='moon')


# ---------------------------------------------------------------- 21: the morning after
def s_rubble(lib, t, x, st):
    bt = beats(x, 5)
    k, since = E.shot(bt, t)
    d = shot_dur(bt, k, x)
    smoke = []
    if k == 0:      # from the hill: the vase, the inventor, and where the castle was
        vz = PV.hill_z(*CAMP_VASE) - 0.05
        items = PV.vase(lib, chain(T(CAMP_VASE[0], CAMP_VASE[1], vz), Rz(0.3)), t=t + 10,
                        drops={i: 0.0 for i in range(8)})
        ip = (HXL - 1.2, HYL + 2.0)
        it, _ = pose(lib, 'inventor', ip, z=PV.hill_z(*ip), yaw=math.pi + 0.5, expr='shock', arms=('down', 'down'), t=t)
        c_ = drift(since, d, (ip[0] - 0.5, ip[1] + 1.0, PV.hill_z(*ip) + 1.0), 4.0, 3.6, -2.75, -2.7, 0.02, 0.02, 44)
        return shot(lib, t, since, c_, items + it, dof=0.3, light='castle_dawn')
    for k2, sx in enumerate((-12.0, -4.0, 3.0, 11.0)):
        smoke += F.puffs(lib, (sx, 0.5, 2.5), 0.6 + since + k2 * 0.4, n=7, size=1.8, life=3.0, seed=k2,
                         col='#8E8680')
    c_ = drift(since, d, (0.0, 0.0, 1.2), 17.0, 15.0, -0.35, -0.3, 0.1, 0.09, 42)
    return shot(lib, t, since, c_, smoke, dof=0.0, light='castle_dawn')


# ---------------------------------------------------------------- 22-24: inside the vase
IN = (600.0, 0.0, 0.0)


def inside_lamps():
    return [dict(pos=(IN[0], IN[1], 1.85), col=(2.6, 1.8, 1.0), range=4.0),
            dict(pos=(IN[0] + 0.6, IN[1] - 0.4, 1.2), col=(1.4, 0.9, 0.5), range=2.5)]


def s_inside(lib, t, x, st):
    bt = beats(x, 4, 12)
    k, since = E.shot(bt, t)
    d = shot_dur(bt, k, x)
    if k == 0:      # in towards the vase's mouth
        vz = PV.hill_z(*CAMP_VASE) - 0.05
        items = PV.vase(lib, chain(T(CAMP_VASE[0], CAMP_VASE[1], vz), Rz(0.3)), t=t + 10,
                        drops={i: 0.0 for i in range(8)})
        c_ = drift(since, d, (CAMP_VASE[0], CAMP_VASE[1], vz + 2.3), 4.5, 1.6, -0.4, -0.3, 0.35, 0.9, 40)
        return shot(lib, t, since, c_, items, dof=0.3, light='castle_dawn')
    items = PV.vase_inside(lib, IN)
    if k == 1:
        c_ = drift(since, d, (IN[0], IN[1], 0.9), 2.2, 1.9, 0.2, 0.5, 1.2, 1.15, 50)
    else:
        c_ = drift(since, d, (IN[0], IN[1], 0.88), 1.05, 0.95, 1.2, 1.7, 0.85, 0.8, 56)
    return shot(lib, t, since, c_, items, lamps=inside_lamps(), dof=0.4, light='vase_in')


def s_nudge(lib, t, x, st):
    bt = beats(x, 4)
    k, since = E.shot(bt, t)
    d = shot_dur(bt, k, x)
    a = PV.fish_angle(0)
    if k == 0:      # the tiniest tremble
        w = 0.015 * math.sin(t * 40)
        items = PV.vase_inside(lib, IN, swing=(w, 0.0))
        c_ = drift(since, d, (IN[0], IN[1], 0.9), 1.9, 1.7, 0.6, 0.7, 1.15, 1.1, 50)
        return shot(lib, t, since, c_, items, lamps=inside_lamps(), dof=0.4, light='vase_in')
    u = E.ease(min(1.0, since / 0.45))           # it swings into rod 0 and shoves it out
    reach = 0.16
    bx, by = reach * u * math.cos(a), reach * u * math.sin(a)
    push = max(0.0, (u - 0.75) / 0.25)
    items = PV.vase_inside(lib, IN, swing=(bx, by), pushed=0, push=push)
    c_ = drift(since, d, (IN[0] + 0.3 * math.cos(a), IN[1] + 0.3 * math.sin(a), 0.9), 0.85, 0.75,
               a + math.pi / 2 + 0.6, a + math.pi / 2 + 0.5, 0.8, 0.75, 56)
    spr = F.star(lib, c_, (IN[0] + 0.5 * math.cos(a), IN[1] + 0.5 * math.sin(a), 0.95), 0.25, t=since - 0.4)
    return shot(lib, t, since, c_, items, sprites=spr, lamps=inside_lamps(), dof=0.6, light='vase_in')


def s_mouth(lib, t, x, st):
    bt = beats(x, 8)
    k, since = E.shot(bt, t)
    d = shot_dur(bt, k, x)
    drop_t = (bt[1] if len(bt) > 1 else 1.0) - 0.05
    items = vase_items(lib, t, drops={0: drop_t})
    if k == 0:      # the rod pops the fish's mouth open
        c_ = drift(since, d, tuple(MOUTH0 + [0, 0, -0.03]), 1.0, 0.85, 0.9, 0.8, 0.05, 0.03, 36)
        return shot(lib, t, since, c_, items, fire='hall', dof=1.0)
    c_ = drift(since, d, tuple((MOUTH0 + CLAM0) / 2 + [0, 0, -0.1]), 2.0, 1.85, 0.95, 0.9, 0.04, 0.03, 40)
    return shot(lib, t, since, c_, items, fire='hall', dof=0.8)


# ---------------------------------------------------------------- 25-27: what it meant
def s_far(lib, t, x, st):
    bt = beats(x, 4)
    k, since = E.shot(bt, t)
    d = shot_dur(bt, k, x)
    vz = PV.hill_z(*CAMP_VASE) - 0.05
    M = chain(T(CAMP_VASE[0], CAMP_VASE[1], vz), Rz(0.3))
    if k == 0:      # one pearl down
        items = PV.vase(lib, M, t=t + 10, drops={0: 0.0})
        c_ = drift(since, d, (CAMP_VASE[0], CAMP_VASE[1], vz + 1.0), 4.0, 3.6, 0.5, 0.45, 0.05, 0.05, 42)
        return shot(lib, t, since, c_, items, dof=0.3, light='castle_dawn')
    sp = F.puffs(lib, (-90.0, -215.0, 24.0), 0.3 + since, n=8, size=9.0, life=2.6, seed=4, col='#B8A890')
    e0, e1 = (HXL - 4.0, HYL - 2.0, 6.5), (HXL - 4.6, HYL - 4.0, 6.4)
    c_ = move(since, d, cam(e0, (-90.0, -215.0, 18.0), 16), cam(e1, (-90.0, -215.0, 18.0), 15))
    return shot(lib, t, since, c_, sp, dof=0.0, light='castle_dawn', env_mod=dict(fog_max=0.22, fog_d=0.002))


def s_eight(lib, t, x, st):
    bt = beats(x, 4)
    k, since = E.shot(bt, t)
    d = shot_dur(bt, k, x)
    if k == 0:      # all eight down
        vz = PV.hill_z(*CAMP_VASE) - 0.05
        items = PV.vase(lib, chain(T(CAMP_VASE[0], CAMP_VASE[1], vz), Rz(0.3)), t=t + 10,
                        drops={i: 0.0 for i in range(8)})
        c_ = drift(since, d, (CAMP_VASE[0], CAMP_VASE[1], vz + 1.1), 3.4, 4.4, 0.6, 0.8, 0.25, 0.5, 44)
        return shot(lib, t, since, c_, items, dof=0.3, light='castle_dawn')
    items, base = PV.earth_block(lib, t)
    ex, ey = PV.EARTH
    c_ = drift(since, d, (ex, ey, -3.0), 20.0, 18.5, 0.0, 0.0, 0.05, 0.05, 44)
    return shot(lib, t, since, c_, items, dof=0.0, light='underground')


def s_under(lib, t, x, st):
    ex, ey = PV.EARTH
    items, base = PV.earth_block(lib, t, glow=1.0 + 0.25 * math.sin(t * 9))
    sh = 0.06 * math.sin(t * 37) + 0.04 * math.sin(t * 23)
    c_ = drift(t, x.dur, (ex + sh, ey, -1.6 + sh), 16.0, 9.5, 0.0, 0.0, 0.05, 0.02, 44)
    return shot(lib, t, t, c_, items, dof=0.0, light='underground')


SCENES = {
    'hook': dict(set=_hall, draw=s_hook),
    'warn': dict(set=_hall, draw=s_warn),
    'laugh': dict(set=_hall, draw=s_laugh),
    'vase': dict(set=_hall, draw=s_vase),
    'clams': dict(set=_hall, draw=s_clams),
    'walls': dict(set=_castle_day, draw=s_walls),
    'nope': dict(set=_hall, draw=s_nope),
    'false': dict(set=_hall, draw=s_false),
    'nothing': dict(set=_hall, draw=s_nothing),
    'soup': dict(set=_hall, draw=s_soup),
    'harder': dict(set=_hall, draw=s_harder),
    'fishbowl': dict(set=_hall, draw=s_fishbowl),
    'kicked': dict(set=_castle_open, draw=s_kicked),
    'hill': dict(set=_hill_dusk, draw=s_hill),
    'alone': dict(set=_hill_dusk, draw=s_alone),
    'night': dict(set=_hill_night, draw=s_night),
    'another': dict(set=_hill_night, draw=s_another),
    'all': dict(set=_hill_night, draw=s_all),
    'gates': dict(set=_hill_night, draw=s_gates),
    'guard': dict(set=_castle_night, draw=s_guard),
    'laughed': dict(set=_hill_night, draw=s_laughed),
    'rubble': dict(set=_ruins, draw=s_rubble),
    'inside': dict(set=_ruins, draw=s_inside),
    'nudge': dict(set=_inside, draw=s_nudge),
    'mouth': dict(set=_hall, draw=s_mouth),
    'far': dict(set=_ruins, draw=s_far),
    'eight': dict(set=_ruins, draw=s_eight),
    'under': dict(set=_earth, draw=s_under),
}
