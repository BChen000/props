"""Castle Bees: the scenes, one per narration line, cut like the cheese-and-pirates reference (a new camera set-up every
0.5-1.5 s on the caption beats, the camera always moving, low and high angles, close-ups with a blurred background).

Each scene is dict(set=..., draw=fn); fn(lib, t, x, st) returns a shot dict for ../ballhead-toon/episode3d.py.
x.C are the scene's caption start times (scene seconds); x.W gives each word of the line its caption's start: shots
cut on those.
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'ballhead-toon'))
import castle3d as C  # noqa: E402
import episode3d as E  # noqa: E402
import fx3d as F  # noqa: E402
import people  # noqa: E402
import stage  # noqa: E402
from geo import T, S, Rx, Ry, Rz, chain  # noqa: E402

Z = C.WALL_Z
WY0, WY1 = C.WALK
PY = C.WALK[0] - C.PARAPET_T / 2          # the parapet's centre line (hives sit in the gaps on top of it)
PZ = Z + C.PARAPET_H                      # the parapet top
CRATE = (-1.6, 0.75)
RACK = (4.6, 1.2)
CRENELS = C.crenel_xs(-14.0, 14.0)
GATE_CRENEL = min(CRENELS, key=abs)

# ---------------------------------------------------------------- the cast
LOOKS = {
    'hero': dict(hat='cap', hat_col='#F2B233', hair='short', hair_col='#1E1A1C', outfit='open_vest', top='#C8322A',
                 sash='#F2C230', spikes=True, label='B', label_size=(0.78, 0.78), label_at=(0, -1.04, 0.76, -0.42),
                 label_ink='#2A1A12', bottom='#2F5FB8', build='regular', seed=1),
    'captain': dict(hat='knight', hat_col='#B9C0C9', hat_trim='#D8402F', hair='none', outfit='captain', top='#24345E',
                    build='big', face=dict(mustache='walrus', mustache_col='#C9C4BC'), seed=3),
    'g1': dict(hat='kettle', hat_col='#9AA3AE', hair='short', hair_col='#C8642A', outfit='tabard', top='#2F5FB8',
               bottom='#6A4A2E', build='regular', seed=5),
    'g2': dict(hat='helmet', hat_col='#9AA3AE', hat_trim='#6A6F78', hair='short', hair_col='#3A2A20', outfit='tabard',
               top='#2F5FB8', bottom='#4A4A52', build='slim', face=dict(beard=True, beard_col='#3A2A20'), seed=7),
    'hungry': dict(hat='beanie', hat_col='#5A7A3A', hat_trim='#E8D8A0', hair='short', hair_col='#8A5A34',
                   outfit='tabard', top='#2F5FB8', bottom='#6A4A2E', build='round', seed=9),
    'g4': dict(hat='kettle', hat_col='#8E96A2', hair='short', hair_col='#2A2020', outfit='tabard', top='#2F5FB8',
               bottom='#3E3E46', build='tall', face=dict(mustache='chevron'), seed=21),
    'lookout': dict(hat='helmet', hat_col='#9AA3AE', hat_trim='#6A6F78', hair='short', hair_col='#D8B060',
                    outfit='tabard', top='#2F5FB8', bottom='#6A4A2E', build='slim', seed=23),
    'k1': dict(hat='knight', hat_col='#8E96A2', hat_trim='#7A3FB8', hair='none', outfit='plate', top='#6A3A9E',
               build='coat', face=dict(mustache='handlebar'), seed=11),
    'k2': dict(hat='knight', hat_col='#8E96A2', hat_trim='#7A3FB8', hair='none', outfit='plate', top='#6A3A9E',
               build='coat', face=dict(mustache='walrus', mustache_col='#3A2418'), seed=13),
    'k3': dict(hat='knight', hat_col='#8E96A2', hat_trim='#7A3FB8', hair='none', outfit='plate', top='#6A3A9E',
               build='coat', face=dict(mustache='stubble'), seed=15),
    'k4': dict(hat='knight', hat_col='#8E96A2', hat_trim='#7A3FB8', hair='none', outfit='plate', top='#6A3A9E',
               build='coat', face=dict(mustache='chevron', mustache_col='#7A4A24'), seed=19),
    'general': dict(hat='general', hat_col='#7A828E', hat_trim='#7A3FB8', hair='none', outfit='plate', top='#4A2A7E',
                    build='big', face=dict(mustache='walrus', mustache_col='#2E1A14'), seed=17),
}
PP = {k: people.Person(v) for k, v in LOOKS.items()}
KNIGHTS = ['k1', 'k2', 'k3', 'k4']
GUARDS = ['g1', 'g2', 'g4', 'lookout', 'hungry']


def pose(lib, who, at, yaw=0.0, z=Z, **kw):
    return PP[who].pose(lib, at=at, yaw=yaw, z=z, **kw)


def face_to(a, b):
    """The yaw that turns someone at a to face b (people face -Y at yaw 0)."""
    return math.atan2(b[0] - a[0], -(b[1] - a[1]))


# ---------------------------------------------------------------- cameras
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


def orbit_shot(t, dur, target, dist, yaw0, yaw1, pitch0, pitch1=None, fov0=40.0, fov1=None, d1=None, roll=0.0):
    u = E.ease(min(max(t / max(dur, 1e-3), 0.0), 1.0))
    p1 = pitch0 if pitch1 is None else pitch1
    return around(target, dist + ((d1 if d1 is not None else dist) - dist) * u, yaw0 + (yaw1 - yaw0) * u,
                  pitch0 + (p1 - pitch0) * u, fov0 + ((fov1 if fov1 is not None else fov0) - fov0) * u, roll)


def beats(x, *words):
    """Shot start times: 0, then for each word (0-based, counted in the scene's line) the start of the caption that
    shows it, so cuts stay on their words whatever voice, speed or caption chunking spoke the line."""
    return [0.0] + [x.W[w] - 0.06 for w in words if w < len(x.W)]


def shot_dur(bt, k, x):
    return (bt[k + 1] if k + 1 < len(bt) else x.dur) - bt[k]


# ---------------------------------------------------------------- props on the wall
def hives_on_wall(lib, xs=None, skip=(), tip=None, t=0.0, big_at=None):
    """A hive in each crenel gap; tip: dict(x -> tip amount 0..1) tilts them over the outer edge."""
    items = []
    for cx in (xs if xs is not None else CRENELS):
        if any(abs(cx - s) < 0.1 for s in skip):
            continue
        a = (tip or {}).get(round(cx, 2), 0.0)
        M = chain(T(cx, PY, PZ), T(0, -0.25, 0), Rx(-a * 1.3), T(0, 0.25, 0), Rz(0.2 * math.sin(cx * 3)))
        items += C.skep(lib, M, s=0.72, dusty=0.4)
    return items


def wall_props(lib, rack=True, crate=True, blanket=False, lid=0.0, rack_present=None):
    items = []
    if rack:
        items += C.sword_rack(lib, T(*RACK, Z), present=rack_present)
    if crate:
        items += C.crate(lib, T(*CRATE, Z), lid=lid)
        if blanket:
            items += C.blanket(lib, T(*CRATE, Z))
    return items


def torches(lib, cam_, t, night=True):
    spr, lamps = [], []
    for k, x in enumerate(C.TORCH_X):
        p = (x, WY1 + 0.2, Z + C.INNER_H + 0.9)
        spr += F.flame(lib, cam_, p, t, size=0.32, seed=k)
        if night:
            lamps.append(dict(pos=(p[0], p[1] - 0.3, p[2] + 0.3), col=(2.4, 1.3, 0.55), range=7.5))
    lamps.sort(key=lambda l: np.linalg.norm(np.subtract(l['pos'], cam_['target'])))
    return spr, lamps[:4]


def army(lib, t, y_front, n_rows=5, n_cols=5, spacing=(1.4, 1.6), speed=1.3, run=False, ladders=False, x0=0.0,
         banners=True, seed=0, expr='angry', look_up=0.0, mouth=None):
    """The enemy knights in ranks, marching (or charging) along +Y towards the castle; front rank at y_front."""
    items = []
    rng = np.random.default_rng(seed)
    for r in range(n_rows):
        for c in range(n_cols):
            who = KNIGHTS[(r * 3 + c) % 4]
            x = x0 + (c - (n_cols - 1) / 2) * spacing[0] + rng.uniform(-0.15, 0.15)
            y = y_front - r * spacing[1] + speed * t + rng.uniform(-0.2, 0.2)
            ph = t * (11.0 if run else 6.5) + rng.uniform(0, 6.28)
            it, an = PP[who].pose(lib, at=(x, y), yaw=math.pi, z=0.0, expr=expr, walk=ph, mouth=mouth,
                                  legs='run' if run else 'walk', arms=('swing', 'point_up') if run and c % 2 else
                                  ('swing', 'swing'), look=(0, look_up))
            items += it
            if banners and r == 0 and c in (0, n_cols - 1):
                items += C.banner(lib, chain(T(x + 0.35, y, 3.0)), col=C.ENEMY, w=0.8, h=1.6, crest='#F4F0E6')
                items.append((lib.mesh('bpole', lambda: people.geo.cylinder(0.03, 3.2, 8)), T(x + 0.35, y + 0.02, 0),
                              dict(tint=people.hexrgb('#5A3A22'), edges=1.0, ink=0.004)))
            if ladders and c in (1, 3) and r == 0:
                items += C.ladder(lib, chain(T(x, y + 0.5, 1.0), Rx(-1.35)), h=6.5)
    return items


# ---------------------------------------------------------------- scenes
# On the wall walk the battlements are at -Y, so people mostly face +Y (yaw pi) and the camera stands on the
# walkway or out over the courtyard (+Y), with the merlons, the sky and the field behind them.
def inner(target, dist, yaw, pitch, fov=40.0, roll=0.0):
    """A camera on the courtyard side of target (+Y): yaw 0 looks straight at -Y, + swings it to the left (-X)."""
    return around(target, dist, math.pi + yaw, pitch, fov, roll)


def imove(t, dur, target, d0, d1, y0, y1, p0, p1=None, fov0=40.0, fov1=None, r0=0.0, r1=None, t1=None):
    u = E.ease(min(max(t / max(dur, 1e-3), 0.0), 1.0))
    tg = target if t1 is None else E.lerp(target, t1, u)
    return inner(tg, d0 + (d1 - d0) * u, y0 + (y1 - y0) * u, p0 + ((p0 if p1 is None else p1) - p0) * u,
                 fov0 + ((fov0 if fov1 is None else fov1) - fov0) * u, r0 + ((r0 if r1 is None else r1) - r0) * u)


def s_march(lib, t, x, st):
    bt = beats(x, 1, 5)
    k, since = E.shot(bt, t)
    d = shot_dur(bt, k, x)
    if k == 0:      # the hero on the wall, smug, from low down against the sky
        hp = (0.3, -0.95)
        it, an = pose(lib, 'hero', hp, yaw=math.pi - 0.35, expr='smug', arms=('hip', 'down'), look=(0.25, 0.1))
        c_ = imove(since, d, (hp[0], hp[1], Z + 1.3), 1.75, 1.5, -0.45, -0.38, -0.3, -0.28, 36)
        return dict(cam=c_, items=it + hives_on_wall(lib, [1.0]), cut=since, post=dict(dof=0.9))
    if k == 1:      # the army marching at us across the field, banners up
        items = army(lib, since + 2.0, -40.0)
        c_ = move(since, d, cam((1.5, -27.0, 0.7), (0, -45, 2.2), 38), cam((0.8, -28.5, 0.9), (0, -45, 2.0), 36))
        return dict(cam=c_, items=items, cut=since, post=dict(dof=0.25))
    items = army(lib, since + 3.0, -36.0)       # over the battlements, down at the army
    c_ = move(since, d, cam((1.2, 0.4, Z + 2.2), (0, -34, 1.0), 44), cam((0.9, -0.6, Z + 2.0), (0, -34, 1.0), 40))
    return dict(cam=c_, items=items, cut=since, post=dict(dof=0.15))


def s_swords(lib, t, x, st):
    bt = beats(x, 3)
    k, since = E.shot(bt, t)
    d = shot_dur(bt, k, x)
    if k == 0:      # guards rush the rack and grab swords
        items = wall_props(lib, crate=False, rack_present=[since < 0.35 + 0.12 * j for j in range(5)])
        for j, (who, px) in enumerate((('g1', 3.95), ('g2', 4.6), ('g4', 5.25))):
            run = min(1.0, since / 0.45)
            p = (px + 0.35 * (j - 1) * 0 - 2.2 * (1 - run), 0.25)
            it, an = pose(lib, who, p, yaw=math.pi + 0.3 * (j - 1), expr='angry',
                          arms=('reach', 'swing') if since > 0.35 else ('swing', 'swing'), walk=since * 12,
                          legs='run' if run < 1 else 'stand')
            items += it
            if since > 0.4 + 0.1 * j:
                items += C.sword(lib, chain(T(*an['hand_l']), Ry(-0.3), T(0, 0, -0.08)))
        c_ = move(since, d, cam((4.9, 3.0, Z + 1.7), (4.6, 0.3, Z + 1.0), 58), cam((4.7, 2.7, Z + 1.6),
                                                                                   (4.6, 0.3, Z + 1.0), 56))
        return dict(cam=c_, items=items, cut=since, post=dict(dof=0.4))
    items = []      # swords tossed up and spinning against the sky, hands reaching up
    rng = np.random.default_rng(4)
    for j in range(6):
        p0 = np.array([rng.uniform(-1.4, 1.4), rng.uniform(-0.3, 0.4), Z + 1.3])
        v = np.array([rng.uniform(-0.6, 0.6), rng.uniform(-0.3, 0.3), rng.uniform(4.0, 5.2)])
        p = p0 + v * since + np.array([0, 0, -9.8 / 2]) * since * since
        items += C.sword(lib, chain(T(*p), Ry(since * rng.uniform(6, 10) + j), Rx(0.4 * j)), s=1.3)
    for j, who in enumerate(('g1', 'g2', 'g4')):
        it, an = pose(lib, who, (-1.2 + j * 1.2, -0.2), yaw=math.pi, expr='angry', arms=('up', 'up'), look=(0, 0.6))
        items += it
    c_ = move(since, d, cam((0.0, 1.5, Z + 0.55), (0, -0.4, Z + 2.6), 50, -0.08), cam((-0.2, 1.4, Z + 0.5),
                                                                                       (0, -0.4, Z + 2.9), 50, -0.12))
    return dict(cam=c_, items=items, cut=since, post=dict(dof=0.2))


def s_stairs(lib, t, x, st):
    bt = beats(x, 3)
    k, since = E.shot(bt, t)
    d = shot_dur(bt, k, x)
    y = C.WALK[1] + 0.35 + 0.65
    xp = -12.0 + 2.6 * (t / x.dur)
    step = int(max(0, min(23, (xp + 13.87) / 0.42)))
    zz = (step + 1) * Z / 24
    it, an = pose(lib, 'hero', (xp, y), yaw=math.pi / 2 + 0.45, z=zz, expr='happy' if k else 'smug',
                  arms=('hold', 'hold'), walk=t * 9, legs='walk')
    items = list(it)
    hp = (np.asarray(an['hand_l']) + np.asarray(an['hand_r'])) / 2
    for j in range(2):
        items += C.skep(lib, chain(T(hp[0], hp[1], hp[2] - 0.42 + j * 0.33), Rz(0.3 + j)), s=0.64)
    p, h = F.swarm(8, t, (hp[0], hp[1], hp[2] + 0.9), 0.5, seed=3)
    items += F.bees(lib, 'st', p, h, t, s=1.0)
    if k == 0:      # from the courtyard, the stairs climbing the wall
        c_ = move(since, d, cam((xp - 0.6, y + 4.2, zz + 0.6), (xp, y, zz + 0.9), 42), cam((xp + 0.2, y + 3.9, zz + 0.6),
                                                                                       (xp + 0.2, y, zz + 0.9), 42))
        return dict(cam=c_, items=items, cut=since, post=dict(dof=0.5))
    c_ = move(since, d, around((xp, y, zz + 1.25), 2.0, 2.25, -0.05, 38), around((xp, y, zz + 1.3), 1.8, 2.4, -0.04, 36))
    return dict(cam=c_, items=items, cut=since, post=dict(dof=0.9))


def s_captain(lib, t, x, st):
    bt = beats(x, 5, 9)
    k, since = E.shot(bt, t)
    d = shot_dur(bt, k, x)
    hp_, cp_ = (-0.38, -0.35), (0.42, -0.5)
    talking = k == 1 or (k == 0 and t > x.W[2])
    it, an = pose(lib, 'hero', hp_, yaw=face_to(hp_, cp_) + 0.75, expr='smile' if k < 2 else 'happy',
                  arms=('hold', 'hold') if k < 2 else ('shrug', 'hold'), t=t)
    items = list(it)
    hp = (np.asarray(an['hand_l']) + np.asarray(an['hand_r'])) / 2
    if k < 2:
        items += C.skep(lib, chain(T(hp[0], hp[1], hp[2] - 0.1), Rz(0.3)), s=0.72)
    else:
        items += C.pancakes(lib, chain(T(*an['hand_r']), T(0, 0, 0.02)), s=1.3)
    ic, cn = pose(lib, 'captain', cp_, yaw=face_to(cp_, hp_) - 0.75, expr='angry', talk=talking, t=t,
                  arms=('point', 'hip') if k == 1 else ('hip', 'hip'))
    items += ic + wall_props(lib)
    if k == 0:
        c_ = imove(since, d, (0.05, -0.4, Z + 1.0), 3.0, 2.6, 0.1, 0.05, 0.05, 0.05, 40)
        return dict(cam=c_, items=items, cut=since, post=dict(dof=0.45))
    if k == 1:
        c_ = imove(since, d, (cp_[0], cp_[1], Z + 1.35), 1.45, 1.3, 0.35, 0.28, 0.02, 0.0, 34)
        return dict(cam=c_, items=items, cut=since, post=dict(dof=1.0))
    c_ = imove(since, d, (hp_[0], hp_[1], Z + 1.25), 1.5, 1.35, -0.35, -0.28, -0.05, -0.05, 36)
    return dict(cam=c_, items=items, cut=since, post=dict(dof=1.0))


def s_weirder(lib, t, x, st):
    hp = (0.0, -0.8)
    it, an = pose(lib, 'hero', hp, yaw=math.pi - 0.15, expr='smug_grin', look=(0.1, -0.1), arms=('hip', 'chin'))
    c_ = imove(t, x.dur, (hp[0], hp[1], Z + 1.3), 1.6, 1.12, 0.22, 0.16, 0.08, 0.06, 34, 34, -0.12, -0.16)
    return dict(cam=c_, items=it + hives_on_wall(lib, [-0.65, 1.0]), cut=t, post=dict(dof=1.0))


def s_cellar(lib, t, x, st):
    cx, cy = C.CELLAR
    bt = beats(x, 4)
    k, since = E.shot(bt, t)
    d = shot_dur(bt, k, x)
    lamps = [dict(pos=st[1]['lamp'], col=(2.8, 1.8, 0.85), range=8.5)]
    if k == 0:
        px = cx - 1.9 + 1.4 * min(1.0, t / 1.0)
        it, an = pose(lib, 'hero', (px, cy + 0.9), yaw=math.pi / 2 - 0.7, z=0.0, expr='smug', walk=t * 9,
                      legs='walk' if t < 1.0 else 'stand', arms=('swing', 'swing'))
        c_ = move(since, d, cam((cx + 2.4, cy - 2.6, 1.9), (cx - 0.6, cy + 1.2, 1.2), 46),
                  cam((cx + 2.0, cy - 2.3, 1.8), (cx - 0.6, cy + 1.2, 1.2), 44))
        spr = F.dust(lib, c_, t, (cx, cy + 0.5, 1.6))
        return dict(cam=c_, items=it, cut=since, sprites=spr, lamps=lamps, light='cellar', post=dict(dof=0.4))
    it, an = pose(lib, 'hero', (cx - 0.4, cy + 1.6), yaw=0.25, z=0.0, expr='smug', arms=('hold', 'hold'),
                  look=(0.15, 0.15))
    hp = (np.asarray(an['hand_l']) + np.asarray(an['hand_r'])) / 2
    items = it + C.skep(lib, chain(T(hp[0], hp[1] - 0.08, hp[2] - 0.22), Rz(0.5)), s=0.6, dusty=1.0)
    c_ = move(since, d, around((cx - 0.4, cy + 1.6, 1.4), 1.8, 0.45, 0.0, 36), around((cx - 0.4, cy + 1.6, 1.42), 1.6,
                                                                                    0.35, 0.0, 36))
    spr = F.dust(lib, c_, t, (cx - 0.4, cy + 1.2, 1.5), area=(3, 2, 2))
    return dict(cam=c_, items=items, cut=since, sprites=spr, lamps=lamps, light='cellar', post=dict(dof=0.8))


def s_cobwebs(lib, t, x, st):
    cx, cy = C.CELLAR
    bt = beats(x, 3)
    k, since = E.shot(bt, t)
    d = shot_dur(bt, k, x)
    lamps = [dict(pos=st[1]['lamp'], col=(2.8, 1.8, 0.85), range=8.5)]
    hpos = (cx - 0.4, cy + 1.6)
    it, an = pose(lib, 'hero', hpos, yaw=0.25, z=0.0, expr='smug' if k == 0 else 'shock', arms=('hold', 'hold'),
                  look=(0, 0.1))
    hp = (np.asarray(an['hand_l']) + np.asarray(an['hand_r'])) / 2
    hv = chain(T(hp[0], hp[1] - 0.08, hp[2] - 0.22), Rz(0.5))
    items = it + C.skep(lib, hv, s=0.6, dusty=1.0) + cobweb(lib, hv @ S(0.7))
    if k == 0:
        c_ = move(since, d, around(tuple(hp[:2]) + (hp[2] + 0.15,), 0.9, -0.5, 0.15, 34),
                  around(tuple(hp[:2]) + (hp[2] + 0.15,), 0.8, -0.3, 0.1, 34))
        spr = F.dust(lib, c_, t, (hp[0], hp[1], hp[2] + 0.2), n=60, area=(1.2, 1.2, 0.8), size=0.012)
        return dict(cam=c_, items=items, cut=since, sprites=spr, lamps=lamps, light='cellar', post=dict(dof=1.2))
    items += F.puffs(lib, an['head'], since + 0.1, n=9, size=0.24, col='#B8AC9C', life=1.4, rise=0.2, spread=0.9)
    c_ = move(since, d, around((hpos[0], hpos[1], 1.45), 1.5, 0.15, 0.02, 36), around((hpos[0], hpos[1], 1.45), 1.3,
                                                                                    0.1, 0.0, 36))
    return dict(cam=c_, items=items, cut=since, lamps=lamps, light='cellar', post=dict(dof=0.9))


def cobweb(lib, M):
    key = 'cobweb_tex'
    if not lib.r.texture(key):
        lib.r.texture(key, _web_tex(), repeat=False)
    m = lib.mesh('cobweb', lambda: people.geo.quad(0.5, 0.5, center=(0, 0, 0)))
    return [(m, M @ chain(T(0.12, -0.2, 0.32), Rz(0.6), Rx(0.5)), dict(tex=key, tmode=3, tint=(1, 1, 1), edges=0.0,
                                                                      cast=False, unlit=True)),
            (m, M @ chain(T(-0.15, -0.16, 0.2), Rz(-0.7), Rx(0.3), S(0.8)), dict(tex=key, tmode=3, tint=(1, 1, 1),
                                                                                  edges=0.0, cast=False, unlit=True))]


def _web_tex(S_=256):
    import skia
    arr = np.zeros((S_, S_, 4), np.uint8)
    s = skia.Surface(arr)
    c = s.getCanvas()
    p = skia.Paint(AntiAlias=True, Color=skia.Color(240, 240, 235, 255), Style=skia.Paint.kStroke_Style, StrokeWidth=3)
    cx, cy = 20, 20
    for a in np.linspace(0, math.pi / 2, 7):
        c.drawLine(cx, cy, cx + S_ * 1.2 * math.cos(a), cy + S_ * 1.2 * math.sin(a), p)
    for r in range(30, S_ + 60, 34):
        pth = skia.Path()
        pts = [(cx + r * math.cos(a), cy + r * math.sin(a)) for a in np.linspace(0, math.pi / 2, 7)]
        pth.moveTo(*pts[0])
        for q0, q1 in zip(pts[:-1], pts[1:]):
            mx, my = (q0[0] + q1[0]) / 2, (q0[1] + q1[1]) / 2
            pth.quadTo(mx - (mx - cx) * 0.08, my - (my - cy) * 0.08, *q1)
        c.drawPath(pth, p)
    return arr


def s_lineup(lib, t, x, st):
    bt = beats(x, 4)
    k, since = E.shot(bt, t)
    d = shot_dur(bt, k, x)
    if k == 0:      # he sets a hive in a gap of the battlements
        cx_ = 1.0
        lift = max(0.0, 1 - since / 0.6)
        it, an = pose(lib, 'hero', (cx_ + 0.05, -0.75), yaw=0.5, expr='smug', arms=('hold', 'hold'), lean=0.15)
        items = it + hives_on_wall(lib, [c for c in CRENELS if c < cx_ - 0.1])
        items += C.skep(lib, chain(T(cx_, PY + 0.3 * lift, PZ + 0.3 * lift)), s=0.72)
        c_ = move(since, d, cam((cx_ + 1.9, -0.2, Z + 1.35), (cx_ - 0.1, -1.25, Z + 1.0), 42),
                  cam((cx_ + 1.7, -0.3, Z + 1.3), (cx_ - 0.1, -1.25, Z + 1.0), 42))
        return dict(cam=c_, items=items, cut=since, post=dict(dof=0.5))
    items = hives_on_wall(lib)      # the whole wall: a hive in every gap, as far as you can see
    it, an = pose(lib, 'hero', (-3.1, -1.25), yaw=-0.6, expr='smug', arms=('hip', 'point'))
    items += it
    c_ = move(since, d, cam((-7.0, -7.4, Z + 2.9), (3.0, -1.9, Z + 0.9), 44), cam((-6.2, -7.0, Z + 2.7),
                                                                                 (3.0, -1.9, Z + 0.9), 44))
    return dict(cam=c_, items=items, cut=since, post=dict(dof=0.3))


def s_crate(lib, t, x, st):
    bt = beats(x, 4, 10)
    k, since = E.shot(bt, t)
    d = shot_dur(bt, k, x)
    cx_, cy_ = CRATE
    hy = cy_ + 0.04                  # the hive goes in a little behind the middle; s=0.95 clears the walls and the lid
    rest = Z + C.CRATE_WALL + 0.04 * 0.95
    if k == 0:      # leaning over the back of the open crate he lowers the biggest hive in, lets go at the rim, it drops
        u = min(1.0, since / max(min(d, 1.0) * 0.8, 0.35))
        if u < 0.6:                                                      # lowered by hand, half in already
            bot = Z + 0.45 - (0.45 - 0.28) * E.ease(u / 0.6)
        else:                                                            # let go: it drops to the floor
            bot = Z + 0.28 - (Z + 0.28 - rest) * ((u - 0.6) / 0.4) ** 2
        hand_z = max(bot + 0.42, Z + 0.70)                               # the hands stop at the rim
        tgts = [('world', (cx_ + sx * 0.1, hy + 0.13, hand_z)) for sx in (-1, 1)]
        it, an = pose(lib, 'hero', (cx_, cy_ + 0.62), yaw=0.0, expr='smug', arms=tuple(tgts), lean=-0.2)   # leans in:
        # a positive lean tips people back, and swings what hangs below the hips (his sash ends) into the crate
        items = it + C.crate(lib, T(cx_, cy_, Z), lid=1.6, lock=False, hollow=True)
        items += C.skep(lib, T(cx_, hy, bot), s=0.95, dusty=0.6)
        c_ = move(since, d, cam((cx_ + 0.25, cy_ - 2.3, Z + 1.75), (cx_, cy_ + 0.25, Z + 0.78), 40),
                  cam((cx_ + 0.2, cy_ - 2.05, Z + 1.7), (cx_, cy_ + 0.25, Z + 0.76), 40))
        return dict(cam=c_, items=items, cut=since, post=dict(dof=0.4))
    if k == 1:      # the lid slams over it, the padlock clicks shut
        lid = max(0.0, 1.6 * (1 - since / 0.25))
        items = C.crate(lib, T(cx_, cy_, Z), lid=lid, lock=False, hollow=True)
        items += C.skep(lib, T(cx_, hy, rest), s=0.95, dusty=0.6)
        if lid < 0.2:
            items += C.padlock(lib, chain(T(cx_, cy_ - 0.45, Z + 0.58)), open_=max(0.0, 1 - since / 0.5))
        sh = 0.02 * math.exp(-max(0, since - 0.25) * 12) * math.sin(since * 60) if since > 0.25 else 0.0
        c_ = move(since, d, cam((cx_ + 0.25, cy_ - 1.15, Z + 0.75 + sh), (cx_, cy_ - 0.4, Z + 0.55), 34),
                  cam((cx_ + 0.15, cy_ - 1.0, Z + 0.72 + sh), (cx_, cy_ - 0.4, Z + 0.55), 32))
        spr = F.star(lib, c_, (cx_, cy_ - 0.5, Z + 0.62), 0.35, t=since - 0.45)
        return dict(cam=c_, items=items, cut=since, sprites=spr, post=dict(dof=0.9))
    hp = (cx_ + 0.75, cy_ + 0.3)     # wagging a finger: nobody touches it
    it, an = pose(lib, 'hero', hp, yaw=math.pi + 0.3, expr='evil', arms=('point', 'hip'), look=(0, -0.15))
    items = it + C.crate(lib, T(cx_, cy_, Z))
    c_ = imove(since, d, (hp[0], hp[1], Z + 1.2), 1.7, 1.5, -0.25, -0.2, -0.25, -0.28, 38)
    return dict(cam=c_, items=items, cut=since, post=dict(dof=0.9))


def s_slap(lib, t, x, st):
    bt = beats(x, 3, 9, 13, 15, 17)
    k, since = E.shot(bt, t)
    d = shot_dur(bt, k, x)
    cx_, cy_ = CRATE
    hpos, gpos = (cx_ - 0.42, cy_ + 0.7), (cx_ + 0.42, cy_ + 0.7)       # both behind the crate, facing the camera
    if k <= 2:
        reach = k in (1, 2)
        slapping = k == 2
        tgt = (cx_ + 0.12, cy_ + 0.2, Z + 0.92)
        ih, ah = pose(lib, 'hero', hpos, yaw=math.pi + 0.35, expr='angry' if k else 'side_eye',
                      arms=(('world', (tgt[0] - 0.02, tgt[1], tgt[2] + 0.12 - 0.12 * min(1, since / 0.08))) if slapping
                            else 'cross', 'down' if slapping else 'cross'), t=t, gaze=(1.0, 0) if k == 0 else None)
        ig, ag = pose(lib, 'hungry', gpos, yaw=math.pi - 0.35 + (0.25 if reach else 0.0),
                      expr='shock' if slapping and since > 0.06 else ('happy' if k == 0 else 'smug_grin'),
                      arms=(('world', tgt) if reach else 'down', 'down'), face_style=dict(drool=True) if k == 0 else None,
                      t=t)
        items = ih + ig + C.crate(lib, T(cx_, cy_, Z))
        spr = []
        if k == 0:
            c_ = imove(since, d, (cx_, cy_ + 0.5, Z + 1.05), 2.7, 2.4, 0.08, 0.0, 0.1, 0.08, 50)
        elif k == 1:
            c_ = move(since, d, cam((cx_ - 1.5, cy_ + 0.05, Z + 1.35), (cx_ + 0.15, cy_ + 0.25, Z + 0.95), 40),
                      cam((cx_ - 1.35, cy_ + 0.05, Z + 1.3), (cx_ + 0.15, cy_ + 0.25, Z + 0.95), 40))
        else:
            sh = 0.05 * math.exp(-since * 8) * math.sin(since * 70)
            c_ = inner((cx_ + sh, cy_ + 0.5, Z + 1.05 + sh), 2.1, 0.0, 0.05, 52, -0.1)
            spr = F.burst(lib, c_, (cx_, cy_ + 0.5, Z + 0.9), dist=1.6, size=6.0, t=since)
            spr += F.star(lib, c_, (tgt[0], tgt[1] + 0.1, tgt[2] + 0.05), 0.9, t=since)
        return dict(cam=c_, items=items, cut=since, sprites=spr, post=dict(dof=0.6 if k else 0.4))
    if k == 3:      # the guard clutching his stinging hand
        ig, ag = pose(lib, 'hungry', gpos, yaw=math.pi - 0.2, expr='cry', arms=('front', 'front'), t=t, fx=('sweat',))
        c_ = imove(since, d, (gpos[0], gpos[1], Z + 1.2), 1.5, 1.3, -0.2, -0.15, 0.0, 0.0, 36)
        items = ig + C.crate(lib, T(cx_, cy_, Z))
        spr = F.star(lib, c_, ag['hand_r'], 0.3, t=0.15 + 0.1 * math.sin(since * 20))
        return dict(cam=c_, items=items, cut=since, sprites=spr, post=dict(dof=0.9))
    if k == 4:      # along the wall, the lookout spins round
        lp = (-10.5, -0.6)
        il, al = pose(lib, 'lookout', lp, yaw=0.3 + (math.pi - 0.5) * min(1.0, since / 0.2), expr='shock',
                      arms=('up', 'up'))
        c_ = imove(since, d, (lp[0], lp[1], Z + 1.3), 1.6, 1.45, -0.25, -0.2, 0.02, 0.02, 38)
        return dict(cam=c_, items=il, cut=since, post=dict(dof=0.6))
    items = birds(lib, since, (-C.TOWER_X, 0, C.TOWER_H + 4.0))     # the whole castle hears it: birds burst off
    c_ = move(since, d, cam((-C.TOWER_X + 7, -24, 4.0), (-C.TOWER_X, 0, 13.0), 40),
              cam((-C.TOWER_X + 6.5, -22.5, 4.0), (-C.TOWER_X, 0, 13.5), 40))
    return dict(cam=c_, items=items, cut=since, post=dict(dof=0.0))


def birds(lib, t, at, n=12, seed=6):
    rng = np.random.default_rng(seed)
    items = []
    body = lib.mesh('bird', lambda: people.geo.merge(
        people.geo.ellipsoid(0.18, 0.1, 0.1, 12, 8),
        people.geo.xform(people.geo.ellipsoid(0.06, 0.32, 0.02, 10, 6), T(0, 0.0, 0.04))))
    for j in range(n):
        v = np.array([rng.uniform(-3, 3), rng.uniform(-4, 1), rng.uniform(2.5, 5)])
        p = np.asarray(at, float) + v * t + rng.normal(0, 0.6, 3)
        flap = 0.5 * math.sin(t * 24 + j)
        items.append((body, chain(T(*p), Rz(math.atan2(v[1], v[0])), Rx(flap), S(1.4)),
                      dict(tint=people.hexrgb('#F4F4F0'), ink=0.01, edges=1.0, cast=False)))
    return items


def night_env():
    return dict(stage.LIGHT['castle_night'])


def s_blizzard(lib, t, x, st):
    bt = beats(x, 4)
    k, since = E.shot(bt, t)
    d = shot_dur(bt, k, x)
    if k == 0:      # the castle in a snowstorm, torches burning on the wall
        c_ = move(since, d, cam((6.0, -30.0, 2.2), (0, 0, 7.0), 46), cam((5.0, -28.0, 2.4), (0, 0, 7.2), 45))
        spr, lamps = torches(lib, c_, t)
        spr += F.snow(lib, c_, t, (c_['eye'][0], c_['eye'][1] + 8, c_['eye'][2] + 2), n=1400, area=(20, 16, 12),
                      size=0.09, wind=(3.0, 0.5))
        return dict(cam=c_, items=[], cut=since, sprites=spr, lamps=lamps, env=night_env(), post=dict(dof=0.1))
    items = []      # guards shivering on the wall
    for j, (who, px) in enumerate((('g1', -0.45), ('g2', 0.3), ('g4', 1.05))):
        it, an = pose(lib, who, (px, -0.5 + 0.15 * (j % 2)), yaw=math.pi + 0.2 - 0.2 * j, expr='scared', arms=('cross', 'cross'), t=t,
                      head_tilt=0.06 * math.sin(t * 40 + j), fx=('sweat',) if j == 1 else ())
        items += it
    c_ = imove(since, d, (0.3, -0.45, Z + 1.15), 2.9, 2.6, 0.12, 0.06, 0.08, 0.06, 50)
    spr, lamps = torches(lib, c_, t)
    spr += F.snow(lib, c_, t, (0.4, 0.5, Z + 2.5), n=900, area=(10, 8, 6), wind=(2.5, 0.4))
    return dict(cam=c_, items=items, cut=since, sprites=spr, lamps=lamps, env=night_env(), post=dict(dof=0.5))


def s_heater(lib, t, x, st):
    bt = beats(x, 7, 14)
    k, since = E.shot(bt, t)
    d = shot_dur(bt, k, x)
    cx_, cy_ = CRATE
    if k == 0:      # throwing the blanket over the crate
        u = min(1.0, since / 0.7)
        hp = (cx_ - 0.2, cy_ - 0.95)
        it, an = pose(lib, 'hero', hp, yaw=math.pi - 0.1, expr='determined', arms=('hold_high', 'hold_high'),
                      lean=0.2 * u)
        items = it + C.crate(lib, T(cx_, cy_, Z))
        if u >= 1.0:
            items += C.blanket(lib, T(cx_, cy_, Z))
        else:
            items += C.blanket(lib, chain(T(cx_, cy_ - 0.6 * (1 - u), Z + 0.6 * (1 - u)), Rx(0.8 * (1 - u)),
                                          S(1.0, 1.0, max(0.2, u))))
        c_ = imove(since, d, (cx_, cy_ - 0.3, Z + 0.9), 2.6, 2.3, -0.4, -0.3, 0.25, 0.25, 40)
        spr, lamps = torches(lib, c_, t)
        spr += F.snow(lib, c_, t, (cx_, cy_ + 0.5, Z + 2.5), n=700, area=(8, 7, 5))
        return dict(cam=c_, items=items, cut=since, sprites=spr, lamps=lamps, env=night_env(), post=dict(dof=0.4))
    lie = lying_hero(lib, t, eyes='determined') if k == 1 else hugging_hero(lib, t, 'sleep')
    items = lie + C.crate(lib, T(cx_, cy_, Z)) + C.blanket(lib, T(cx_, cy_, Z))
    if k == 1:      # straight down on him, spread over the crate in the snow
        c_ = move(since, d, cam((cx_ + 0.05, cy_ - 0.05, Z + 4.6), (cx_, cy_, Z + 0.8), 40, 0.4),
                  cam((cx_ + 0.04, cy_ - 0.04, Z + 4.0), (cx_, cy_, Z + 0.8), 40, 0.55))
        spr, lamps = torches(lib, c_, t)
        spr += F.snow(lib, c_, t, (cx_, cy_, Z + 2.0), n=700, area=(6, 6, 5))
        return dict(cam=c_, items=items, cut=since, sprites=spr, lamps=lamps, env=night_env(), post=dict(dof=0.2))
    for j, (who, px) in enumerate((('g1', cx_ + 1.6), ('g2', cx_ + 2.5))):    # the guards stare
        it, an = pose(lib, who, (px, cy_ - 0.2), yaw=face_to((px, cy_ - 0.2), CRATE), expr='wide', arms=('cross', 'cross'))
        items += it
    c_ = imove(since, d, (cx_, cy_ + 0.2, Z + 1.05), 1.9, 1.6, 0.25, 0.18, 0.06, 0.05, 40)
    spr, lamps = torches(lib, c_, t)
    spr += F.snow(lib, c_, t, (cx_ - 0.5, cy_ + 0.6, Z + 2.0), n=600, area=(5, 5, 4))
    return dict(cam=c_, items=items, cut=since, sprites=spr, lamps=lamps, env=night_env(), post=dict(dof=0.9))


def hugging_hero(lib, t, eyes='determined', mouth=None):
    """The hero sprawled over the blanket-covered crate from behind it, chin on top, arms round it, facing +Y."""
    cx_, cy_ = CRATE
    hp = (cx_, cy_ - 0.62)
    it, an = pose(lib, 'hero', hp, yaw=math.pi, expr=eyes, mouth=mouth, lean=0.6,
                  arms=(('world', (cx_ - 0.62, cy_ + 0.25, Z + 0.98)), ('world', (cx_ + 0.62, cy_ + 0.25, Z + 0.98))),
                  look=(0, -0.3), z=Z - 0.2)
    return it


def lying_hero(lib, t, eyes='determined'):
    """The hero lying face down across the blanket-covered crate (head towards +Y), arms and legs hugging it."""
    cx_, cy_ = CRATE
    it, an = PP['hero'].pose(lib, at=(0, 0), yaw=math.pi, z=0.0, expr=eyes, arms=('up', 'up'), legs='stand',
                             look=(0, 0.6))
    M = chain(T(cx_, cy_ - 0.55, Z + 0.98), Rx(-math.pi / 2 + 0.1), T(0, 0, -0.5))
    return [(m, M @ np.asarray(Mi), mat) for m, Mi, mat in it]


def s_cold(lib, t, x, st):
    bt = beats(x, 5)
    k, since = E.shot(bt, t)
    d = shot_dur(bt, k, x)
    cx_, cy_ = CRATE
    if k == 0:      # sprawled over the crate, chin on the blanket, glaring at us
        it2 = hugging_hero(lib, t, 'angry', 'teeth_grid')
        an2 = dict(head=(cx_, cy_ - 0.3, Z + 1.2))
        items = it2 + C.crate(lib, T(cx_, cy_, Z)) + C.blanket(lib, T(cx_, cy_, Z))
        head = an2['head']
        c_ = imove(since, d, (head[0], head[1], head[2]), 1.5, 1.25, 0.12, 0.08, 0.04, 0.03, 36, 36, 0.1, 0.12)
        spr, lamps = torches(lib, c_, t)
        lamps = lamps + [dict(pos=(cx_ - 1.0, cy_ + 1.6, Z + 1.8), col=(2.4, 1.3, 0.55), range=5.0)]
        spr += F.snow(lib, c_, t, (cx_, cy_ + 1.0, Z + 1.6), n=500, area=(3, 3, 3), size=0.02)
        return dict(cam=c_, items=items, cut=since, sprites=spr, lamps=lamps, env=night_env(), post=dict(dof=1.1))
    a, b = (cx_ + 1.75, cy_ - 0.1), (cx_ + 2.45, cy_ - 0.1)
    ia, _ = pose(lib, 'g1', a, yaw=face_to(a, b) + 0.7, expr='scared', arms=('cross', 'cross'))
    ib, _ = pose(lib, 'g2', b, yaw=face_to(b, a) - 0.7, expr='scared', arms=('chin', 'down'))
    c_ = imove(since, d, ((a[0] + b[0]) / 2, a[1], Z + 1.25), 2.3, 2.1, 0.0, -0.05, 0.05, 0.05, 40)
    spr, lamps = torches(lib, c_, t)
    lamps = lamps + [dict(pos=(a[0], a[1] + 1.5, Z + 1.8), col=(2.0, 1.1, 0.5), range=5.0)]
    spr += F.snow(lib, c_, t, (a[0], a[1] + 1, Z + 2), n=500, area=(5, 4, 4))
    return dict(cam=c_, items=ia + ib, cut=since, sprites=spr, lamps=lamps, env=night_env(), post=dict(dof=0.8))


def s_charge(lib, t, x, st):
    bt = beats(x, 5, 9)
    k, since = E.shot(bt, t)
    d = shot_dur(bt, k, x)
    if k == 0:      # dawn: the enemy trumpeter blows the horn
        tp = (2.0, -30.0)
        it, an = pose(lib, 'k3', tp, z=0.0, yaw=math.pi + 0.3, expr='angry', mouth='o', arms=('face', 'down'),
                      look=(0, 0.25))
        items = it + C.horn(lib, chain(T(*an['mouth']), Rz(math.pi + 0.3 - 1.2), Rx(-0.2)), s=1.2)
        items += army(lib, 0.0, -34.0, n_rows=3, n_cols=5, speed=0.0, expr='evil')
        c_ = move(since, d, around((tp[0], tp[1], 1.35), 1.6, math.pi + 0.9, -0.1, 36),
                  around((tp[0], tp[1], 1.38), 1.4, math.pi + 0.8, -0.1, 36))
        return dict(cam=c_, items=items, cut=since, light='castle_dawn', post=dict(dof=0.8))
    if k == 1:      # the charge, ladders up
        items = army(lib, since * 2.2, -30.0, run=True, ladders=True, speed=4.5, expr='angry', mouth='teeth_grid')
        c_ = move(since, d, cam((-3.0, -6.0, 0.5), (0, -30, 1.6), 46), cam((-2.6, -7.0, 0.6), (0, -30, 1.6), 44))
        return dict(cam=c_, items=items, cut=since, light='castle_dawn', post=dict(dof=0.2))
    items = army(lib, since, -14.0, n_rows=3, run=True, speed=4.5, expr='angry', mouth='wail', banners=False)
    c_ = move(since, d, cam((0.6, -4.0, 1.0), (0, -14, 1.4), 44), cam((0.6, -5.5, 1.1), (0, -14, 1.4), 40))
    return dict(cam=c_, items=items, cut=since, light='castle_dawn', post=dict(dof=0.4))


def s_scream(lib, t, x, st):
    bt = beats(x, 4)
    k, since = E.shot(bt, t)
    d = shot_dur(bt, k, x)
    hpos = (0.1, 0.95)
    if k == 0:      # over his shoulder: the captain and the guards yelling at him
        items = []
        it, an = pose(lib, 'hero', hpos, yaw=0.0, expr='sleep', arms=('cross', 'cross'))
        items += it
        for j, (who, p) in enumerate((('captain', (-0.15, -0.35)), ('g1', (0.65, -0.15)), ('g2', (-0.75, -0.2)))):
            it, an = pose(lib, who, p, yaw=face_to(p, hpos), expr='angry', mouth='wail' if j == 0 else 'teeth_grid',
                          arms=('point', 'fist') if j != 2 else ('fist', 'fist'), talk=j > 0, t=t + j * 0.13)
            items += it
        c_ = imove(since, d, (0.0, -0.25, Z + 1.3), 2.8, 2.5, -0.5, -0.58, 0.06, 0.04, 48, 48, -0.06, -0.08)
        return dict(cam=c_, items=items, cut=since, post=dict(dof=0.5))
    it, an = pose(lib, 'hero', hpos, yaw=math.pi + 0.15, expr='sleep', arms=('cross', 'cross'))
    c_ = imove(since, d, (hpos[0], hpos[1], Z + 1.3), 1.5, 1.3, -0.2, -0.15, -0.05, -0.05, 36)
    return dict(cam=c_, items=it, cut=since, post=dict(dof=1.0))


def s_closer(lib, t, x, st):
    bt = beats(x, 4, 6, 8, 12)
    k, since = E.shot(bt, t)
    d = shot_dur(bt, k, x)
    if k == 0:      # calm, watching them come over the battlements
        hp = (-0.3, -1.05)
        it, an = pose(lib, 'hero', hp, yaw=math.pi - 0.2, expr='smug', arms=('hip', 'hip'), look=(-0.4, 0.1))
        c_ = imove(since, d, (hp[0], hp[1], Z + 1.3), 1.4, 1.25, -0.5, -0.4, 0.05, 0.05, 36)
        return dict(cam=c_, items=it + hives_on_wall(lib, [-0.65, 1.0]), cut=since, post=dict(dof=1.0))
    if k == 1:      # from the battlements: the army closes in
        items = army(lib, since, -9.0, run=True, speed=3.5, ladders=True, expr='angry', mouth='teeth_grid') + hives_on_wall(lib)
        c_ = move(since, d, cam((0.8, -0.8, Z + 2.2), (0, -14, 0.5), 46), cam((0.6, -1.0, Z + 2.1), (0, -12, 0.5), 46))
        return dict(cam=c_, items=items, cut=since, post=dict(dof=0.2))
    if k == 2:      # closer: right under the wall
        items = army(lib, 0.0, -3.4, n_rows=3, run=False, speed=0.0, ladders=False, expr='angry', mouth='teeth_grid', look_up=0.6,
                     banners=False) + hives_on_wall(lib)
        c_ = move(since, d, cam((1.2, -1.2, Z + 2.2), (0, -5, 0.5), 44), cam((1.0, -1.4, Z + 2.1), (0, -5, 0.5), 42))
        return dict(cam=c_, items=items, cut=since, post=dict(dof=0.25))
    if k == 3:      # a ladder slams against the wall
        sl = min(1.0, since / 0.2)
        items = C.ladder(lib, chain(T(1.0, C.WALK[0] - C.PARAPET_T - 1.2 * (1 - sl), 0), Rx(-0.2 - 0.5 * (1 - sl))),
                         h=7.2)
        items += army(lib, 0.0, -3.6, n_rows=2, run=False, speed=0.0, expr='angry', mouth='teeth_grid', look_up=0.6, banners=False)
        items += hives_on_wall(lib)
        shk = 0.03 * math.exp(-max(0, since - 0.2) * 10) * math.sin(since * 60) if since > 0.2 else 0
        c_ = cam((1.9, -2.6, Z + 2.4 + shk), (1.0, -3.6, 3.0), 50, 0.15)
        return dict(cam=c_, items=items, cut=since, post=dict(dof=0.3))
    items = []      # so close he can see their mustaches
    for j, who in enumerate(('k1', 'k2', 'k4')):
        it, an = pose(lib, who, (3.2 + 0.5 * (j - 1), -3.25 - 0.15 * abs(j - 1)), z=0.0, yaw=math.pi + 0.1 * (j - 1),
                      expr='angry', mouth='teeth_grid' if j == 1 else 'wail', look=(0, 0.75), arms=('fist', 'point_up'))
        items += it
    c_ = move(since, d, cam((3.2, -2.4, 2.5), (3.2, -3.2, 1.3), 52), cam((3.2, -2.4, 2.35), (3.2, -3.2, 1.3), 46))
    return dict(cam=c_, items=items, cut=since, post=dict(dof=0.9))


def s_acts(lib, t, x, st):
    bt = beats(x, 4)
    k, since = E.shot(bt, t)
    d = shot_dur(bt, k, x)
    cx_, cy_ = CRATE
    hp = (cx_ - 0.85, cy_ - 0.1)
    if k == 0:
        it, an = pose(lib, 'hero', hp, yaw=math.pi - 0.3, expr='evil', arms=('hip', 'hip'), look=(0.2, -0.05))
        c_ = imove(since, d, (hp[0], hp[1], Z + 1.3), 1.1, 0.95, -0.35, -0.3, -0.12, -0.12, 34, 34, 0.08, 0.1)
        return dict(cam=c_, items=it + C.crate(lib, T(cx_, cy_, Z)) + C.blanket(lib, T(cx_, cy_, Z)), cut=since,
                    post=dict(dof=1.1))
    u = min(1.0, since / 0.35)      # rip: the blanket flies off, the lid pops, a puff
    it, an = pose(lib, 'hero', hp, yaw=face_to(hp, CRATE) + 0.3, expr='determined',
                  arms=('hold_high', 'up') if u < 1 else ('up', 'up'))
    items = it + C.crate(lib, T(cx_, cy_, Z), lid=min(1.9, since * 6), lock=False)
    items += C.blanket(lib, chain(T(cx_ - 1.6 * u, cy_ + 0.4 * u, Z + 1.2 * math.sin(u * math.pi) + 0.1 * u),
                                  Ry(-1.2 * u), S(1.0, 1.0, 1 - 0.5 * u)))
    items += F.puffs(lib, (cx_, cy_, Z + 0.9), since, n=6, size=0.2, life=0.8)
    c_ = imove(since, d, (cx_ - 0.3, cy_, Z + 0.8), 2.6, 2.4, 0.5, 0.4, 0.25, 0.28, 42)
    return dict(cam=c_, items=items, cut=since, post=dict(dof=0.3))


BIG = 2.0       # the biggest hive's scale


def s_lift(lib, t, x, st):
    bt = beats(x, 9, 13)
    k, since = E.shot(bt, t)
    d = shot_dur(bt, k, x)
    cx_, cy_ = CRATE
    trio = ('g1', 'g2', 'g4')
    if k == 0:      # three guards straining to lift it out of the crate
        up = min(1.0, since / 1.4) * 0.5
        items = C.crate(lib, T(cx_, cy_, Z), lid=1.9, lock=False)
        items += C.skep(lib, T(cx_, cy_, Z + 0.15 + up), s=BIG * 0.62, dusty=0.7)
        for j, (who, a) in enumerate(zip(trio, (-1.6, 0.0, 1.6))):
            p = (cx_ + 0.8 * math.sin(a), cy_ - 0.8 * math.cos(a))
            it, an = pose(lib, who, p, yaw=face_to(p, CRATE), expr='angry', mouth='teeth_grid',
                          arms=('reach', 'reach'), lean=0.3, legs='wide', t=t, fx=('sweat',) if j == 1 else ())
            items += it
        c_ = imove(since, d, (cx_, cy_ + 0.1, Z + 1.0), 2.5, 2.2, 0.45, 0.55, 0.22, 0.24, 48)
        return dict(cam=c_, items=items, cut=since, post=dict(dof=0.35))
    gx = GATE_CRENEL
    if k == 1:      # carried to the battlements, seen from along the wall
        u = min(1.0, since / max(d, 0.5))
        hx, hy = cx_ + (gx - cx_) * u, cy_ + (PY + 0.1 - cy_) * u
        hz = Z + 0.75 + (PZ - Z - 0.55) * u
        items = C.skep(lib, T(hx, hy, hz), s=BIG * 0.62, dusty=0.7) + hives_on_wall(lib, skip=[gx])
        for j, (who, dx) in enumerate(zip(trio, (-0.62, 0.0, 0.62))):
            p = (hx + dx, max(min(hy + 0.75 - 0.25 * abs(dx), 1.2), WY0 + 0.4))
            it, an = pose(lib, who, p, yaw=0.0 if j != 1 else 0.3, expr='angry', mouth='teeth_grid',
                          arms=('hold_high', 'hold_high'), walk=t * 8, t=t)
            items += it
        c_ = move(since, d, cam((gx + 4.6, 0.9, Z + 1.6), (hx, hy + 0.4, Z + 1.0), 42),
                  cam((gx + 4.2, 0.8, Z + 1.55), (hx, hy + 0.4, Z + 1.0), 42))
        return dict(cam=c_, items=items, cut=since, post=dict(dof=0.35))
    items = C.skep(lib, T(gx, PY, PZ + 0.02), s=BIG * 0.62, dusty=0.7) + hives_on_wall(lib, skip=[gx])
    items += army(lib, 0.0, -3.4, n_rows=3, speed=0.0, expr='angry', look_up=0.6, banners=False)
    items += C.ladder(lib, chain(T(1.0, C.WALK[0] - C.PARAPET_T, 0), Rx(-0.2)), h=7.2)
    c_ = move(since, d, cam((gx + 0.5, PY + 0.3, PZ + 2.4), (gx, -4.2, 0.4), 46), cam((gx + 0.4, PY + 0.2, PZ + 2.25),
                                                                                   (gx, -4.2, 0.4), 44))
    return dict(cam=c_, items=items, cut=since, post=dict(dof=0.25))


def s_signal(lib, t, x, st):
    bt = beats(x, 4)
    k, since = E.shot(bt, t)
    d = shot_dur(bt, k, x)
    if k == 0:
        hp = (-2.4, -0.4)
        u = min(1.0, since / 0.3)
        it, an = pose(lib, 'hero', hp, yaw=math.pi - 0.4, expr='determined', arms=('point_up' if u >= 1 else 'up', 'hip'))
        c_ = imove(since, d, (hp[0], hp[1], Z + 1.3), 1.6, 1.4, -0.5, -0.4, -0.25, -0.27, 38)
        return dict(cam=c_, items=it + hives_on_wall(lib), cut=since, post=dict(dof=0.9))
    tip = {round(cx, 2): max(0.0, min(1.0, (since - 0.25 - 0.05 * abs(cx)) / 0.35)) for cx in CRENELS}
    items = hives_on_wall(lib, tip=tip)
    for j, cx in enumerate([c for c in CRENELS if -7 < c < 7]):
        it, an = pose(lib, GUARDS[j % 4], (cx, WY0 + 0.45), yaw=0.0, expr='angry', mouth='teeth_grid', arms=('front', 'front'), lean=0.2)
        items += it
    c_ = move(since, d, cam((-7.8, 0.9, Z + 2.2), (4.0, -1.9, Z + 0.6), 42), cam((-7.0, 0.7, Z + 2.1),
                                                                               (4.0, -1.9, Z + 0.6), 42))
    return dict(cam=c_, items=items, cut=since, post=dict(dof=0.25))


def s_now(lib, t, x, st):
    hp = (-2.4, -0.4)
    it, an = pose(lib, 'hero', hp, yaw=math.pi - 0.2, expr='angry', mouth='laugh', arms=('fist', 'point_up'), look=(0, 0.1))
    c_ = imove(t, x.dur, (hp[0], hp[1], Z + 1.32), 1.25, 0.95, -0.15, -0.1, -0.1, -0.1, 34, 34, -0.06, -0.1)
    spr = F.burst(lib, c_, (hp[0], hp[1], Z + 1.2), dist=0.9, size=4.6, t=t)
    return dict(cam=c_, items=it, cut=t, sprites=spr, post=dict(dof=0.0))


def s_drop(lib, t, x, st):
    bt = beats(x, 3, 7)
    k, since = E.shot(bt, t)
    d = shot_dur(bt, k, x)
    falling = []      # hives fall from the battlements
    for j, cx in enumerate([c for c in CRENELS if -9 < c < 9]):
        tt = max(0.0, t - 0.04 * j)
        z = PZ - 0.5 * 9.8 * tt * tt
        y = PY - 0.6 - 1.2 * tt
        if z > 0.35:
            falling += C.skep(lib, chain(T(cx, y, z), Rx(-tt * 3), Rz(j)), s=0.72 if abs(cx - GATE_CRENEL) > 0.1 else
                              BIG * 0.62, dusty=0.4)
    knights = army(lib, 0.0, -3.4, n_rows=3, speed=0.0, expr='shock' if t > 0.6 else 'angry', look_up=0.7,
                   banners=False)
    if k == 0:      # from right above the battlements, the hives tumbling down at them
        c_ = move(since, d, cam((1.0, -1.95, PZ + 2.0), (0.6, -3.6, 0.6), 54), cam((1.0, -2.05, PZ + 1.8),
                                                                                  (0.6, -3.6, 0.6), 52))
        return dict(cam=c_, items=falling + knights, cut=since, post=dict(dof=0.2))
    p, h = F.swarm(140, t, (0, -4.6, 1.8), 2.6, seed=7, speed=1.6, spread=0.6 + 0.6 * min(1, since))
    bz = F.bees(lib, 'drop', p, h, t, s=1.6)
    if k == 1:      # one bursts on a helmet
        items = knights + F.puffs(lib, (0.0, -3.4, 1.95), since, n=8, size=0.35, col='#E8C890', life=0.9)
        items += C.skep(lib, chain(T(0.0, -3.4, 1.8), Rx(0.6), Ry(0.3)), s=0.72)
        c_ = move(since, d, cam((1.2, -6.2, 2.4), (0.0, -3.4, 1.7), 40), cam((1.1, -6.0, 2.3), (0.0, -3.4, 1.7), 38))
        return dict(cam=c_, items=items, cut=since, post=dict(dof=0.4))
    c_ = move(since, d, cam((3.5, -2.3, PZ + 2.2), (0.0, -4.6, 1.0), 50), cam((3.2, -2.4, PZ + 2.0), (0.0, -4.6, 1.2),
                                                                             48))
    dots = F.particles(lib, 'swarmdots', c_, p + np.random.default_rng(1).normal(0, 0.8, p.shape), 0.05,
                       col=(0.15, 0.12, 0.05), tex='flake')
    return dict(cam=c_, items=knights + bz, cut=since, sprites=dots, post=dict(dof=0.15))


def s_why(lib, t, x, st):
    bt = beats(x, 5, 13)
    k, since = E.shot(bt, t)
    d = shot_dur(bt, k, x)
    if k == 0:      # an old hive cracked open, bees streaming out
        hv = (0.0, -3.2, 0.0)
        items = C.skep(lib, chain(T(*hv), Rx(1.3), Rz(0.4)), s=0.9, dusty=0.6)
        p, h = F.swarm(60, t, (0.0, -3.6, 0.6), 0.9, seed=8, speed=1.4, spread=0.4 + 0.8 * min(1, t / 1.5))
        items += F.bees(lib, 'why0', p, h, t, s=1.2)
        c_ = move(since, d, cam((1.4, -5.2, 0.9), (0.0, -3.4, 0.5), 40), cam((1.1, -4.9, 0.85), (0.0, -3.4, 0.5), 38))
        return dict(cam=c_, items=items, cut=since, light='castle_day', post=dict(dof=0.7))
    if k == 1:      # (last night: he kept them warm)
        cx_, cy_ = CRATE
        items = lying_hero(lib, t, eyes='sleep') + C.crate(lib, T(cx_, cy_, Z)) + C.blanket(lib, T(cx_, cy_, Z))
        c_ = move(since, d, cam((cx_ + 0.05, cy_ - 0.05, Z + 4.4), (cx_, cy_, Z + 0.8), 40, 0.3),
                  cam((cx_ + 0.04, cy_ - 0.04, Z + 3.9), (cx_, cy_, Z + 0.8), 40, 0.45))
        spr, lamps = torches(lib, c_, t)
        spr += F.snow(lib, c_, t, (cx_, cy_ - 0.5, Z + 2.0), n=600, area=(6, 6, 4))
        return dict(cam=c_, items=items, cut=since, sprites=spr, lamps=lamps, env=night_env(), post=dict(dof=0.5))
    p, h = F.swarm(70, t, (0.0, 0.0, 1.0), 0.7, seed=9, speed=1.8, drift=(0, -1.2, 0))     # furious, straight at us
    items = F.bees(lib, 'why2', p, h, t, s=1.3)
    c_ = cam((0.0, -2.4 - 1.2 * t, 1.1), (0.0, 0.0 - 1.2 * t, 1.0), 40)
    return dict(cam=c_, items=items, cut=since, post=dict(dof=0.6), light='castle_day')


def s_armor(lib, t, x, st):
    bt = beats(x, 3)
    k, since = E.shot(bt, t)
    d = shot_dur(bt, k, x)
    kp = (0.0, -4.0)
    if k == 0:      # swinging a sword at bees, missing every one
        sw = math.sin(since * 9)
        it, an = pose(lib, 'k2', kp, z=0.0, yaw=0.3, expr='angry', mouth='wail', arms=('up' if sw > 0 else 'point', 'fist'))
        items = it + C.sword(lib, chain(T(*an['hand_l']), Rx(1.2 * sw), Ry(0.6)), s=1.2)
        p, h = F.swarm(30, t, (kp[0], kp[1], 1.6), 0.8, seed=10, speed=1.8)
        items += F.bees(lib, 'arm0', p, h, t, s=1.3)
        c_ = move(since, d, around((kp[0], kp[1], 1.3), 2.4, 0.6, 0.0, 40), around((kp[0], kp[1], 1.3), 2.1, 0.5, 0.0, 40))
        return dict(cam=c_, items=items, cut=since, post=dict(dof=0.6))
    it, an = pose(lib, 'k1', kp, z=0.0, yaw=0.0, expr='scared', arms=('face', 'face'),
                  face_style=dict(mustache='handlebar', stung=min(1.0, since / 1.0)), t=t)
    head = np.asarray(an['head'])
    p, h = F.swarm(26, t, head + np.array([0, 0, 0.2]), 0.45, seed=11, speed=2.2)
    items = it + F.bees(lib, 'arm1', p, h, t, s=1.2)
    c_ = move(since, d, around(tuple(head), 1.3, 0.2, 0.0, 36), around(tuple(head), 1.1, 0.1, 0.0, 36))
    return dict(cam=c_, items=items, cut=since, post=dict(dof=1.0))


def s_end(lib, t, x, st):
    bt = beats(x, 6, 10, 12)
    k, since = E.shot(bt, t)
    d = shot_dur(bt, k, x)
    if k == 0:      # chaos: knights running for it, swarms everywhere
        items = []
        rng = np.random.default_rng(12)
        for j in range(14):
            who = KNIGHTS[j % 4]
            p = (rng.uniform(-6, 6), -4.0 - rng.uniform(0, 8) - 3.5 * since)
            it, an = pose(lib, who, p, z=0.0, yaw=rng.uniform(-0.6, 0.6), expr='scared', legs='run', walk=since * 12 + j,
                          arms=('up', 'up') if j % 2 else ('face', 'face'))
            items += it
        p, h = F.swarm(120, t, (0, -9.0 - 3.5 * since, 1.6), 5.0, seed=13, speed=1.4)
        items += F.bees(lib, 'end0', p[:60], h[:60], t, s=2.2)
        c_ = move(since, d, cam((2.0, -1.2, Z + 3.0), (0, -10, 0.5), 48), cam((1.6, -1.6, Z + 2.8), (0, -11, 0.5), 46))
        dots = F.particles(lib, 'enddots', c_, p[60:], 0.06, col=(0.15, 0.12, 0.05))
        return dict(cam=c_, items=items + hives_on_wall(lib, skip=CRENELS), cut=since, sprites=dots,
                    post=dict(dof=0.15))
    if k in (1, 2):     # stung, shocked faces
        items = []
        for j, who in enumerate(('k3', 'k2', 'k4')):
            st_ = dict(LOOKS[who]['face'], stung=1.0)
            it, an = pose(lib, who, (0.55 * (j - 1), -4.2), z=0.0, yaw=0.15 * (j - 1),
                          expr='shock' if (j + k) % 2 else 'cry', face_style=st_, arms=('face', 'up'), t=t)
            items += it
        p, h = F.swarm(30, t, (0, -4.2, 1.6), 1.2, seed=14 + k, speed=2.0)
        items += F.bees(lib, f'end{k}', p, h, t, s=1.3)
        c_ = move(since, d, cam((0.3 * (k - 1.5), -6.3, 1.5), (0, -4.2, 1.35), 46),
                  cam((0.3 * (k - 1.5), -6.0, 1.5), (0, -4.2, 1.35), 44))
        return dict(cam=c_, items=items, cut=since, post=dict(dof=0.8))
    hp = (0.2, -0.75)       # the end: the hero in the enemy general's plumed helmet, smug, bees buzzing round him
    it, an = pose(lib, 'hero', hp, yaw=math.pi - 0.25, expr='smug', arms=('hip', 'hold'), look=(0.1, 0.0))
    items = it + trophy(lib, an) + C.dipper(lib, chain(T(*an['hand_r']), Rx(0.3)), s=1.4)
    p, h = F.swarm(10, t, (hp[0], hp[1], Z + 1.9), 0.6, seed=15, speed=0.8)
    items += F.bees(lib, 'end3', p, h, t, s=1.1) + hives_on_wall(lib, [-0.65, 1.0])
    c_ = imove(since, d, (hp[0], hp[1], Z + 1.4), 2.1, 1.8, -0.4, -0.32, -0.05, -0.05, 40)
    return dict(cam=c_, items=items, cut=since, post=dict(dof=0.8))


def trophy(lib, an):
    """The enemy general's plumed helmet, perched on top of the hero's cap."""
    out = []
    HM = an['HM']
    for k, (mk, col, ex) in enumerate(lib.hat('general', '#7A828E', '#7A3FB8')):
        mm = dict(tint=people.hexrgb(col), ink=people.INK_W * 0.85, edges=1.0)
        mm.update(ex)
        out.append((mk, HM @ chain(T(0, 0.08, 0.78), Rx(-0.18), Ry(0.22), S(0.98)), mm))
    return out


def _castle(lib):
    return C.castle(lib)


def _castle_night(lib):
    return C.castle(lib, night=True)


def _cellar(lib):
    return C.cellar(lib)


DAY = dict(set=_castle)
SCENES = {
    'march': dict(DAY, draw=s_march),
    'swords': dict(DAY, draw=s_swords),
    'stairs': dict(DAY, draw=s_stairs),
    'captain': dict(DAY, draw=s_captain),
    'weirder': dict(DAY, draw=s_weirder),
    'cellar': dict(set=_cellar, draw=s_cellar),
    'cobwebs': dict(set=_cellar, draw=s_cobwebs),
    'lineup': dict(DAY, draw=s_lineup),
    'crate': dict(DAY, draw=s_crate),
    'slap': dict(DAY, draw=s_slap),
    'blizzard': dict(set=_castle_night, draw=s_blizzard),
    'heater': dict(set=_castle_night, draw=s_heater),
    'cold': dict(set=_castle_night, draw=s_cold),
    'charge': dict(DAY, draw=s_charge),
    'scream': dict(DAY, draw=s_scream),
    'closer': dict(DAY, draw=s_closer),
    'acts': dict(DAY, draw=s_acts),
    'lift': dict(DAY, draw=s_lift),
    'signal': dict(DAY, draw=s_signal),
    'now': dict(DAY, draw=s_now),
    'drop': dict(DAY, draw=s_drop),
    'why': dict(DAY, draw=s_why),
    'armor': dict(DAY, draw=s_armor),
    'end': dict(DAY, draw=s_end),
}
# shots that need a different set than their scene's: the 'why' flashback is at night, drawn over the day set
