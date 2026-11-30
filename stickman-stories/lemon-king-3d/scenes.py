"""The Lemon King in the 3D ball-head look: one draw function per scene (the SCENES table at the end).

draw(lib, t, x, st) returns a shot dict for ../ballhead-3d/episode3d.py: items (people and props), cam, post, and
cut (time since the last cut inside the scene). t is seconds since the scene started; x.T / x.E are its lines' starts
and ends; x.C are its caption starts, used as cut points so a new camera set-up lands every 1-1.5 s, like the
reference Shorts. Maple Street runs along X; our stand is on the near sidewalk (y = 0), Kevin's is across the road
(y = 9.9). People face -Y unless turned with yaw.
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'ballhead-3d'))
import geo  # noqa: E402
import props3d as P  # noqa: E402
import sets3d  # noqa: E402
from episode3d import dolly, shake, shot, ease, eout  # noqa: E402
from geo import T, Rx, Rz, chain  # noqa: E402
from people import Person  # noqa: E402
from stage import attach  # noqa: E402

Z = 0.12                                         # the sidewalk top
YOU = Person(outfit='tee', top='#F2C230', bottom='#3A4A8A', hat='cap', hat_col='#4E9A4E', label='YOU', hair='short',
             hair_col='#6B4A2E', build='kid', face=dict(blush=True), seed=3)
KEVIN = Person(outfit='tee', top='#3C6EE0', bottom='#2A2A34', hat='cap', hat_col='#E84A3A', label='KEVIN',
               hair='short', hair_col='#2A1E18', build='kid', face=dict(blush=True), seed=5)
KIDS = [Person(outfit='tee', top='#E8873A', bottom='#3A3A44', hat='beanie', hat_col='#7A4FB8', build='kid',
               face=dict(blush=True), seed=11),
        Person(outfit='overalls', top='#3A6AB8', hair='bowl', hair_col='#5A3A24', build='kid', face=dict(blush=True),
               seed=12),
        Person(outfit='tee', top='#C8343A', bottom='#2A2A34', hat='cap', hat_col='#2E5A9A', build='kid',
               face=dict(blush=True), seed=13),
        Person(outfit='hoodie', top='#7A4FB8', hair='curly', hair_col='#2A1E18', build='kid', face=dict(blush=True),
               seed=14),
        Person(outfit='tee', top='#2E9A8A', bottom='#4A3A2A', hat='beanie', hat_col='#E84A3A', build='kid',
               face=dict(blush=True), seed=15),
        Person(outfit='sweater', top='#E86AA0', hair='bob', hair_col='#8A5A34', build='kid', face=dict(blush=True),
               seed=16)]
YOU_CROWNED = Person(dict(YOU.L, label=None))  # once the crown is on, it covers the cap's YOU
YOU_AT = (0.0, 0.72)
KEV_AT = (0.0, 10.4)
STAND = T(0, 0.2, Z)
KSTAND = chain(T(0, 9.9, Z))


def yaw_to(p, q):
    return math.atan2(q[0] - p[0], -(q[1] - p[1]))


def push(t, dur, target, d0, d1, az0, az1=None, el0=0.1, el1=None, fov=40.0, target1=None):
    """A camera on a sphere round target (az 0 = in front, + to the right; el up), easing from distance d0 to d1."""
    u = ease(t / max(dur, 1e-3))
    az = az0 + ((az0 if az1 is None else az1) - az0) * u
    el = el0 + ((el0 if el1 is None else el1) - el0) * u
    d = d0 + (d1 - d0) * u
    tg = target if target1 is None else tuple(a + (b - a) * u for a, b in zip(target, target1))
    tx, ty, tz = tg
    return dict(eye=(tx + d * math.cos(el) * math.sin(az), ty - d * math.cos(el) * math.cos(az), tz + d * math.sin(el)),
                target=tuple(tg), fov=fov)


HEAD = (0.0, 0.72, 1.0)                          # YOU's head behind the stand


def street(lib):
    return sets3d.maple_street(lib)


def grocery_full(lib):
    return sets3d.grocery(lib, empty_lemons=True)


def bedroom(lib):
    return sets3d.bedroom(lib)


def our_stand(lib, cups=3, jar_fill=0.3, price='50¢', crates=0):
    out = P.stand(lib, STAND, price=price)
    for k in range(cups):
        out += P.cup(lib, T(-0.38 + k * 0.14, 0.12, Z + 0.52 + 0.05))
    out += P.jar(lib, T(0.36, 0.2, Z + 0.57), fill=jar_fill)
    for k in range(crates):
        out += P.crate(lib, T(-1.1 + (k % 2) * 0.55, 0.6, Z + (k // 2) * 0.3), lemons=14 if k >= crates - 2 else 0,
                       seed=50 + k)
    return out


def kevin_stand(lib, neon=0.0, cups=3, empty=False):
    out = P.stand(lib, KSTAND, awning=('#3C6EE0', '#FFFFFF'), sign='LEMONADE', price='25¢' if neon > 0 else '',
                  wood='#E4E4EC', sign_col='#FFFFFF', ink='#2A4EB8', w=1.7, post_col='#3C6EE0')
    for k in range(cups):
        out += P.cup(lib, T((-0.72, -0.5, 0.55)[k], 9.8, Z + 0.52 + 0.05), s=1.8)
    if neon > 0:
        out += P.neon_sign(lib, chain(T(1.25, 9.45, Z + 1.55), Rz(-0.25)), '25¢', on=neon, w=0.62)
    if empty:
        out += P.crate(lib, T(-0.6, 9.9, Z + 0.52), w=0.45, d=0.35, h=0.22)
    return out


# ---------------------------------------------------------------- scenes
def you(lib, t, x, st):
    items, a = YOU.pose(lib, at=(0.0, -0.4), z=Z, t=t, expr='grin', arms=('hold', 'wave'), look=(0.12, 0.08),
                        scale=1.05)
    items += attach(P.cup(lib, T(*(a['hand_l'] + np.array([0.0, -0.02, -0.08]))), s=1.1), a)
    items += our_stand(lib)
    cam = push(t, 1.4, (0.0, -0.4, 0.92), 2.1, 1.75, 0.28, 0.2, 0.05, 0.04, fov=42)
    return dict(items=items, cam=shake(cam, t), post=dict(dof=5.0))


def stand_(lib, t, x, st):
    k, since = shot([0, x.C[2] if len(x.C) > 2 else 1.2], t)
    items, a = YOU.pose(lib, at=YOU_AT, z=Z, t=t, expr='grin', arms=('down', 'hip'), look=(0.1, 0.05), scale=1.12,
                        talk=False)
    items += our_stand(lib)
    if k == 0:
        cam = push(since, 1.5, (0.0, 0.45, 0.88), 3.6, 3.1, 0.42, 0.3, 0.1, 0.08, fov=42)
    else:
        items += P.street_sign(lib, chain(T(-1.15, -0.35, Z), Rz(-0.5)), 'MAPLE ST', h=1.55)
        cam = push(since, 2.0, (-0.4, 0.2, 1.15), 3.4, 3.0, -0.75, -0.62, -0.12, -0.08, fov=46)
    return dict(items=items, cam=shake(cam, t), post=dict(dof=3.0), cut=since)


def line_(lib, t, x, st):
    k, since = shot([0, x.C[2] if len(x.C) > 2 else 1.4], t)
    items = []
    if k == 0:
        drop = min(max((t - 0.35) / 0.35, 0.0), 1.0)
        items += our_stand(lib, jar_fill=0.3 if drop < 1 else 0.38)
        if 0 < drop < 1:
            items += P.coin(lib, chain(T(0.36, 0.2, Z + 1.3 - 0.52 * drop * drop), Rx(drop * 9)), r=0.035)
        pi, _ = YOU.pose(lib, at=YOU_AT, z=Z, t=t, expr='happy', arms=('down', 'down'), scale=1.12)
        items += pi
        cam = push(since, 1.4, (0.25, 0.3, 0.92), 1.5, 1.3, 0.35, 0.3, 0.18, 0.15, fov=42)
        return dict(items=items, cam=cam, post=dict(dof=5.0), cut=since)
    pi, _ = YOU.pose(lib, at=YOU_AT, z=Z, t=t, expr='happy', arms=('down', 'wave'), look=(0.3, 0), scale=1.12)
    items += pi + our_stand(lib)
    for i, kid in enumerate(KIDS[:6]):
        p = (-0.15 - i * 0.55, -0.7 - i * 0.12)
        ki, _ = kid.pose(lib, at=p, z=Z, t=t + i * 0.37, yaw=yaw_to(p, (0, 0.2)), expr=['smile', 'happy', 'grin',
                                                                                         'smile', 'talk', 'happy'][i],
                         arms=('down', 'down'), look=(0, 0.05))
        items += ki
    cam = dolly(since, 1.5, (1.35, 0.05, 1.35), (1.2, -0.1, 1.3), (-1.6, -1.15, 0.8), fov0=44)
    return dict(items=items, cam=shake(cam, t), post=dict(dof=2.0), cut=since)


def kevin(lib, t, x, st):
    k, since = shot([0, x.C[2] if len(x.C) > 2 else 1.5], t)
    items = our_stand(lib) + kevin_stand(lib)
    if k == 0:
        pi, _ = YOU.pose(lib, at=YOU_AT, z=Z, t=t, yaw=math.pi, expr='neutral', arms=('down', 'down'), scale=1.12)
        ki, _ = KEVIN.pose(lib, at=KEV_AT, z=Z, t=t, expr='smug', arms=('cheer', 'cheer'), scale=1.12)
        items += pi + ki
        cam = dolly(since, 1.6, (-0.32, -0.45, 1.42), (-0.3, -0.2, 1.4), (0.15, 9.9, 1.2), fov0=34)
        return dict(items=items, cam=cam, post=dict(dof=1.5, focus=10.0), cut=since)
    ki, _ = KEVIN.pose(lib, at=KEV_AT, z=Z, t=t, expr='smug', arms=('hip', 'point'), look=(-0.1, 0.05), scale=1.12)
    items += ki
    cam = push(since, 1.6, (0.0, 10.3, 1.12), 3.0, 2.6, 0.35, 0.25, 0.06, 0.05, fov=42)
    return dict(items=items, cam=shake(cam, t), post=dict(dof=3.0), cut=since)


def neon_(lib, t, x, st):
    k, since = shot([0, x.C[1] if len(x.C) > 1 else 0.9, x.C[3] if len(x.C) > 3 else 1.9], t)
    on = 0.0 if k == 0 else min(1.0, since / 0.12) * (0.6 if (k == 1 and 0.15 < since < 0.22) else 1.0)
    items = our_stand(lib, cups=0) + kevin_stand(lib, neon=on)
    ki, _ = KEVIN.pose(lib, at=KEV_AT, z=Z, t=t, expr='grin' if k else 'smug', arms=('hold', 'hip'), scale=1.12)
    items += ki
    if k == 0:
        cam = push(since, 1.0, (0.0, 10.0, 1.05), 2.8, 2.5, -0.35, -0.3, 0.1, 0.09, fov=42)
        return dict(items=items, cam=cam, post=dict(dof=4.0), cut=since)
    if k == 1:
        cam = push(since, 1.1, (1.25, 9.45, 1.6), 1.7, 1.5, 0.2, 0.15, 0.0, 0.0, fov=40)
        return dict(items=items, cam=cam, post=dict(dof=5.0, bloom=0.5, bloom_t=1.2), cut=since)
    for i, kid in enumerate(KIDS[:5]):
        p0 = (0.4 + i * 0.5, 0.8 - i * 0.3)
        p1 = (0.4 + i * 0.35, 8.7 - (i % 2) * 0.4)
        u = min(1.0, (since + i * 0.12) / 1.3)
        p = (p0[0] + (p1[0] - p0[0]) * u, p0[1] + (p1[1] - p0[1]) * u)
        ki2, _ = kid.pose(lib, at=p, z=Z if p[1] < 1.6 or p[1] > 8.2 else 0.0, t=t, yaw=yaw_to(p0, p1),
                          expr='happy', legs='run', walk=(since + i * 0.3) * 11, arms=('swing', 'swing'))
        items += ki2
    cam = dolly(since, 1.2, (3.6, -3.0, 1.9), (3.3, -2.6, 1.9), (0.6, 6.0, 0.75), fov0=44)
    return dict(items=items, cam=shake(cam, t), post=dict(dof=1.5, bloom=0.35, bloom_t=1.2), cut=since)


def empty(lib, t, x, st):
    items = our_stand(lib)
    pi, _ = YOU.pose(lib, at=YOU_AT, z=Z, t=t, expr='sad', arms=('down', 'down'), look=(0, -0.15), scale=1.12)
    items += pi
    tx = 3.0 - t * 2.4
    items += P.tumbleweed(lib, chain(T(tx, -1.1, Z), Rz(0.3)), s=0.8, t=-tx / 0.3)
    cam = push(t, 1.3, (0.3, -0.2, 0.8), 4.6, 4.2, 0.0, 0.05, 0.04, 0.05, fov=44)
    return dict(items=items, cam=cam, post=dict(dof=2.0))


def think(lib, t, x, st):
    items = our_stand(lib, cups=0)
    pi, a = YOU.pose(lib, at=YOU_AT, z=Z, t=t, expr='determined', arms=('down', 'chin'), look=(0.15, 0.1),
                     scale=1.12)
    items += pi
    hz = a['head'][2]
    cam = push(t, 1.6, (0.0, YOU_AT[1], hz - 0.12), 2.0, 1.65, 0.3, 0.22, 0.08, 0.06, fov=40)
    return dict(items=items, cam=shake(cam, t, 0.004), post=dict(dof=6.0))


def piggy_(lib, t, x, st):
    tbl = (-0.2, 1.0, 0.5)
    hit = x.C[1] if len(x.C) > 1 else 0.6
    br = max(0.0, (t - hit) / 0.45)
    swing = min(1.0, max(0.0, (t - hit + 0.18) / 0.18))
    items = P.piggy(lib, T(*tbl), broken=min(br, 1.0))
    arm = ('world', (tbl[0] + 0.05, tbl[1] + 0.15, tbl[2] + 0.55 - 0.4 * swing))
    pi, a = YOU.pose(lib, at=(tbl[0] + 0.1, tbl[1] + 0.55), t=t, expr='determined' if br <= 0 else 'shock',
                     arms=('down', arm), scale=1.12)
    items += pi
    hp = a['hand_r']
    items += attach(P.hammer(lib, chain(T(*hp), Rx(-0.5 - 1.2 * swing), T(0, 0, -0.05))), a)
    cam = push(t, 1.3, (-0.15, 1.15, 0.78), 2.3, 2.0, 0.3, 0.25, 0.16, 0.14, fov=42)
    if br > 0:
        cam = shake(cam, t, 0.02 * max(0.0, 1 - br))
    return dict(items=items, cam=cam, post=dict(dof=4.0), light='warm_room')


def store(lib, t, x, st):
    k, since = shot([0, x.C[2] if len(x.C) > 2 else 1.2], t)
    items = []
    if k == 0:
        u = min(1.0, t / 2.2)
        p = (1.4 - 1.6 * u, 1.2 - 0.3 * u)
        cart_p = (p[0] - 0.62, p[1] - 0.05)
        pi, a = YOU.pose(lib, at=p, t=t, yaw=-math.pi / 2, expr='grin', walk=t * 7.5, legs='walk',
                         arms=('reach', 'reach'), scale=1.12)
        items += pi
        items += P.shopping_cart(lib, chain(T(cart_p[0], cart_p[1], 0), Rz(-math.pi / 2)), load='lemons', s=0.8)
        cam = dolly(since, 1.3, (3.2, -2.6, 1.6), (2.8, -2.2, 1.55), (0.4, 1.4, 0.8), fov0=44)
        return dict(items=items, cam=shake(cam, t), post=dict(dof=2.0), cut=since)
    pi, a = YOU.pose(lib, at=(-0.1, 1.0), t=t, yaw=-math.pi / 2 + 0.6, expr='happy', arms=('reach', 'reach'),
                     scale=1.12)
    items += pi
    items += P.shopping_cart(lib, chain(T(-0.92, 0.62, 0), Rz(-math.pi / 2 + 0.6)), load='lemons', s=0.8)
    cam = dolly(since, 1.2, (-1.6, -1.3, 1.55), (-1.45, -1.05, 1.5), (-0.6, 0.85, 0.85), fov0=42)
    return dict(items=items, cam=cam, post=dict(dof=5.0), cut=since)


def out(lib, t, x, st):
    items = kevin_stand(lib, neon=1.0, empty=True)
    pi, a = KEVIN.pose(lib, at=KEV_AT, z=Z, t=t, expr='shock' if t > (x.C[2] if len(x.C) > 2 else 0.9) else 'neutral',
                       arms=('down', 'down'), look=(0, -0.2), scale=1.12,
                       fx=('sweat',) if t > (x.C[2] if len(x.C) > 2 else 0.9) else ())
    items += pi
    hz = a['head'][2]
    cam = push(t, 2.0, (0.1, 10.2, hz - 0.2), 2.4, 2.0, 0.3, 0.22, 0.22, 0.18, fov=42)
    sky = 'sunny'
    return dict(items=items, cam=shake(cam, t), post=dict(dof=3.0), light=sky)


def soldout(lib, t, x, st):
    k, since = shot([0, x.C[2] if len(x.C) > 2 else 1.3], t)
    items = P.sold_out(lib, chain(T(0.1, 3.45, 1.3), Rz(-0.25)))
    pi, a = KEVIN.pose(lib, at=(0.55, 2.7), t=t, yaw=0.2, expr='shock' if k else 'worried',
                       arms=('shrug', 'shrug') if k else ('down', 'down'), scale=1.12, fx=('sweat',) if k else ())
    items += pi
    if k == 0:
        cam = dolly(since, 1.3, (1.9, -0.6, 1.5), (1.7, -0.3, 1.45), (0.25, 3.3, 1.0), fov0=44)
        return dict(items=items, cam=cam, post=dict(dof=0.8), cut=since)
    hz = a['head'][2]
    cam = push(since, 0.7, (0.55, 2.7, hz - 0.08), 1.7, 1.5, 0.15, 0.12, 0.05, 0.05, fov=40)
    return dict(items=items, cam=shake(cam, t, 0.01), post=dict(dof=6.0), cut=since)


def buy(lib, t, x, st):
    k, since = shot([0, x.C[2] if len(x.C) > 2 else 1.1], t)
    items = our_stand(lib, cups=0, crates=4)
    pi, a = YOU.pose(lib, at=YOU_AT, z=Z, t=t, expr='smug', arms=('down', 'reach'), look=(0, 0), scale=1.12)
    kp = (-0.42, -0.5)
    ki, b = KEVIN.pose(lib, at=kp, z=Z, t=t, yaw=yaw_to(kp, YOU_AT), expr='sad', arms=('reach', 'down'), scale=1.12)
    items += pi + ki
    items += attach(P.lemon(lib, T(*(a['hand_r'] + np.array([0, 0, 0.03]))), s=1.2), a)
    items += attach(P.coins(lib, T(*(b['hand_l'] + np.array([0, 0, 0.0]))), n=3, spread=0.05), b)
    if k == 0:
        cam = push(since, 1.2, (-0.35, 0.05, 0.98), 2.9, 2.6, 0.5, 0.44, 0.12, 0.1, fov=46)
    else:
        cam = push(since, 1.2, (-0.1, 0.4, 0.98), 2.3, 2.0, 0.85, 0.78, 0.1, 0.09, fov=42)
    return dict(items=items, cam=shake(cam, t), post=dict(dof=3.0), cut=since)


def price(lib, t, x, st):
    flip = min(1.0, t / 0.25)
    items = P.stand(lib, STAND, price=None)
    items += P.price_tag(lib, chain(T(0.32, -0.12, Z + 0.68), Rx(-0.15 + (1 - flip) * 1.4)), '$2', w=0.3)
    pi, _ = YOU.pose(lib, at=(-0.15, 0.72), z=Z, t=t, expr='smug', arms=('down', 'point'), look=(0.25, 0.05),
                     scale=1.12)
    items += pi
    cam = push(t, 1.2, (0.12, 0.25, 0.92), 1.9, 1.6, 0.25, 0.2, 0.06, 0.05, fov=42)
    return dict(items=items, cam=shake(cam, t), post=dict(dof=4.0))


def summer(lib, t, x, st):
    k, since = shot([0, x.C[2] if len(x.C) > 2 else 1.6], t)
    items = our_stand(lib, cups=0, crates=6, jar_fill=1.0)
    for sx, sy, aw in ((-6.5, 0.2, ('#E84A3A', '#FFFFFF')), (6.5, 0.2, ('#4EB86A', '#FFFFFF')),
                       (-6.0, 9.9, ('#9A5AC8', '#FFFFFF')), (6.0, 9.9, ('#F28A2A', '#FFFFFF'))):
        items += P.stand(lib, chain(T(sx, sy, Z), Rz(0 if sy < 5 else 0)), awning=aw, sign='LEMONADE', price='')
    for i, kid in enumerate(KIDS):
        p0 = (-0.8 + 0.35 * i, -0.9)
        dest = [(-6.5, -0.6), (6.5, -0.6), (-6.0, 9.2), (6.0, 9.2), (-6.5, -0.6), (6.5, -0.6)][i]
        u = ((t * 0.32 + i * 0.17) % 1.0)
        p = (p0[0] + (dest[0] - p0[0]) * u, p0[1] + (dest[1] - p0[1]) * u)
        ki, b = kid.pose(lib, at=p, z=Z if (p[1] < 1.6 or p[1] > 8.2) else 0.0, t=t, yaw=yaw_to(p0, dest),
                         expr='happy', legs='walk', walk=t * 8 + i, arms=('hold', 'hold'))
        items += ki
        items += attach(P.crate(lib, T(*(0.5 * (b['hand_l'] + b['hand_r']) + np.array([0, 0, -0.12]))), w=0.3,
                                d=0.22, h=0.16, lemons=6, seed=60 + i), b)
    pi, a = YOU.pose(lib, at=YOU_AT, z=Z, t=t, expr='grin', arms=('cheer', 'cheer'), scale=1.12)
    items += pi
    if k == 0:
        cam = dolly(since, 1.8, (7.5, -8.5, 6.0), (6.5, -7.8, 5.2), (0.0, 3.0, 0.4), fov0=46)
        return dict(items=items, cam=cam, post=dict(dof=0.0), cut=since)
    cam = push(since, 2.2, (-0.2, 0.5, 0.95), 3.4, 2.9, 0.4, 0.3, 0.04, 0.06, fov=44)
    return dict(items=items, cam=shake(cam, t), post=dict(dof=2.5), cut=since)


def kid(lib, t, x, st):
    items = our_stand(lib, cups=0, crates=6, jar_fill=1.0)
    pi, a = YOU.pose(lib, at=YOU_AT, z=Z, t=t, expr='cool', arms=('cross', 'cross'), look=(0.1, 0.12), scale=1.12)
    items += pi
    hz = a['head'][2]
    cam = push(t, 2.0, (0.0, YOU_AT[1], hz + 0.02), 2.4, 2.15, -0.5, -0.15, 0.02, 0.05, fov=40)
    return dict(items=items, cam=cam, post=dict(dof=5.0))


def king(lib, t, x, st):
    land = x.C[1] if len(x.C) > 1 else 0.6
    k, since = shot([0, land - 0.3], t)
    items = our_stand(lib, cups=0, crates=6, jar_fill=1.0)
    u = min(1.0, max(0.0, (t - land + 0.3) / 0.3))
    who = YOU_CROWNED if u > 0.9 else YOU
    pi, a = who.pose(lib, at=YOU_AT, z=Z, t=t, expr='starry' if t > land else 'happy', arms=('cheer', 'cheer'),
                     look=(0, 0.15), scale=1.12)
    items += pi
    top = a['top']
    cz = top[2] + 0.03 + (1 - eout(u)) * 1.0           # lands on the cap
    items += attach(P.crown(lib, chain(T(top[0], top[1], cz - 0.2), Rz(t * 0.5 * (1 - u))), s=1.0), a)
    for i, kd in enumerate(KIDS[:4]):
        p = [(-0.62, -0.85), (0.66, -0.8), (-1.15, -0.45), (1.2, -0.4)][i]
        ki, _ = kd.pose(lib, at=p, z=Z, t=t + i * 0.3, yaw=yaw_to(p, YOU_AT) * 0.6, expr='happy',
                        arms=('cheer', 'cheer'), legs='jump' if ((t * 3 + i * 0.5) % 1.0) < 0.5 else 'stand')
        items += ki
    hz = a['head'][2]
    if k == 0:
        cam = push(since, 1.0, (0.0, -0.3, 0.85), 4.3, 4.0, 0.18, 0.14, 0.16, 0.15, fov=50)
    else:
        cam = push(since, 2.0, (0.0, YOU_AT[1], hz + 0.12), 2.1, 1.8, 0.1, 0.04, -0.2, -0.16, fov=44)
    sprites = []
    if t > land:
        q = lib.mesh('quad', lambda: geo.quad(1, 1))
        from stage import billboard
        for i in range(9):
            ang = i / 9 * 6.28 + t * 2
            p = (top[0] + 0.42 * math.cos(ang), top[1] - 0.15, top[2] + 0.12 + 0.3 * math.sin(ang * 1.3))
            sprites.append((q, billboard(cam, p, 0.16 * (0.6 + 0.4 * math.sin(t * 9 + i))),
                            dict(mode='add', col=(1.0, 0.85, 0.35), a=0.9, soft=1.0)))
    return dict(items=items, cam=cam, post=dict(dof=3.0, bloom=0.3), sprites=sprites, cut=since)


SCENES = {
    'you': dict(set=street, draw=you),
    'stand': dict(set=street, draw=stand_),
    'line': dict(set=street, draw=line_),
    'kevin': dict(set=street, draw=kevin),
    'neon': dict(set=street, draw=neon_),
    'empty': dict(set=street, draw=empty),
    'think': dict(set=street, draw=think),
    'piggy': dict(set=bedroom, draw=piggy_),
    'store': dict(set=grocery_full, draw=store),
    'out': dict(set=street, draw=out),
    'soldout': dict(set=grocery_full, draw=soldout),
    'buy': dict(set=street, draw=buy),
    'price': dict(set=street, draw=price),
    'summer': dict(set=street, draw=summer),
    'kid': dict(set=street, draw=kid),
    'king': dict(set=street, draw=king),
}
