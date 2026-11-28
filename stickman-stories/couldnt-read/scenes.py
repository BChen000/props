"""Couldn't Read: one draw function per scene, plus each scene's camera (the SCENES table at the end).

Title-bar format: only y = 250..1670 of the picture shows and the captions sit around y = 1458, so faces stay above
y = 1330. draw(c, t, x): t is seconds since the scene started; x.T / x.E are its lines' start and end times
(scene-relative). cam is (zoom_from, zoom_to, fx, fy) eased over the scene, or a function (t, x) -> (zoom, fx, fy, sx, sy)
that puts the world point (fx, fy) at (sx, sy) on the screen (stick_kit.keys builds one from keyframes). Offsets inside
a line (x.T[0] + 1.95 and so on) come from the phrase timings of shared/narration-check `check.py phrases`.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'stick-kit'))
from stick_kit import *  # noqa: E402,F401,F403
from storytime_kit import paper, tw  # noqa: E402

KID = 0.9            # children are drawn at 0.9 of an adult's size in the same shot

DANNY = dict(skin=SKIN['tan'], hair='short', hair_col='#1E1712', top='#3E6FA8', hood=True, pants='#2E323B',
             shoe='#E8E8E8')
DANNY_MAN = dict(skin=SKIN['tan'], hair='short', hair_col='#1E1712', top='#2E3440', suit='#B8862E', pants='#262A33')
DAD = dict(skin=SKIN['tan'], hair='short', hair_col='#1E1712', top='#5E6A5A', mustache='#2A1E16', pants='#3A3A40')
RIVERA = dict(skin=SKIN['brown'], hair='bun', hair_col='#1E1612', glasses=True, top='#7A3B5E', cardigan=True,
              skirt='#3E3A48', pants='#3E3A48')
RIVERA_OLD = dict(RIVERA, hair_col='#D8D4CE', top='#6E5A7A', skirt='#4A4458', cane=True)
TEACHER = dict(skin=SKIN['light'], hair='short', hair_col='#3A2A20', top='#2A3242', suit='#7A1E2A', glasses=True)
KIDS = [dict(skin=SKIN['peach'], hair='bob', hair_col='#3A2A20', top='#B8473A', skirt='#2E3448'),
        dict(skin=SKIN['brown'], hair='short', hair_col='#120E0C', top='#4E7A5A'),
        dict(skin=SKIN['light'], hair='bun', hair_col='#8A5A30', top='#D9A441', skirt='#4A3A5A'),
        dict(skin=SKIN['tan'], hair='buzz', hair_col='#1E1712', top='#5A5F8A'),
        dict(skin=SKIN['peach'], hair='long', hair_col='#C9A15A', top='#7A3B5E')]
CLASS_WALL, CLASS_FLOOR = ('#8E8299', '#6B6178'), ('#8C6B57', '#5C4337')
LIB_WALL, LIB_FLOOR = ('#6E5646', '#4A382E'), ('#7A5A42', '#4E3828')
NAVY = '#1E2A3E'


# ---------------------------------------------------------------- sets and props
def classroom(c, light=1.0):
    """The back wall of the classroom, seen from the front of the room: window, notice board, clock."""
    room(c, CLASS_WALL, CLASS_FLOOR, floor_y=1150)
    window(c, -20, 350, 230, 700, sky=('#F2C9A0', '#E8946A'), frame='#E8E2D8', rays=0.9 * light)
    rect(c, 330, 430, 520, 320, '#7A5A3A')
    rect(c, 342, 442, 496, 296, '#C49A6A')
    for k, (px, py, rot, col) in enumerate(((420, 540, -5, '#F3EFE6'), (560, 520, 4, '#F6E7A8'), (700, 550, -3, '#F3EFE6'),
                                            (480, 660, 3, '#CFE3F0'), (640, 670, -4, '#F3EFE6'), (770, 660, 6, '#F4D2D8'))):
        paper(c, px, py, 100, 120 if k < 3 else 96, rot, col, lines=4)
        circ(c, px, py - 52 if k < 3 else py - 40, 6, '#C8343A')
    clock(c, 960, 330, 46, 10, 10)


def library_bg(c, right='window'):
    room(c, LIB_WALL, LIB_FLOOR, floor_y=1320)
    for i, bx in enumerate((-60, 290)):
        bookshelf(c, bx, 380, 330, 940, rows=5, seed=i + 2)
    if right == 'window':
        window(c, 700, 420, 300, 420, sky=('#F6E4C4', '#E8C08C'), rays=0.7)
    elif right == 'shelf':
        bookshelf(c, 640, 380, 330, 940, rows=5, seed=9)


def bench(c, x, y, s=1.0, w=380, col='#7A5236'):
    """A low wooden bench whose seat is at the height of a sitter of size s with feet at y."""
    top = y - 136 * s
    rect(c, x - w / 2, top, w, 20 * s, lt(col, 0.1))
    rect(c, x - w / 2 + 10, top + 20 * s, w - 20, 26 * s, dk(col, 0.82))
    for sx in (-1, 1):
        rect(c, x + sx * (w / 2 - 34) - 8 * s, top + 46 * s, 16 * s, y - top - 46 * s, dk(col, 0.6))


def report_card(c, x, y, s=1.0, rot=0.0, grades=(('Reading', 'F'), ('English', 'D'), ('Math', 'D')), notes=(),
                note_a=1.0, strike=0.0, a=1.0):
    """The report card, 300 x 200 at s = 1, centred on (x, y). notes: red teacher comments; strike 0..1 crosses them out."""
    c.save()
    c.translate(x, y)
    c.rotate(rot)
    c.scale(s, s)
    rect(c, -144, -90, 300, 200, '#000000', 0.28 * a, blur=8)
    rect(c, -150, -100, 300, 200, '#F6F2E6', a)
    rect(c, -150, -100, 300, 38, '#3C5A7A', a)
    text(c, 'REPORT CARD', 0, -73, 21, '#FFFFFF', a)
    for k, (subj, g) in enumerate(grades):
        yy = -40 + k * 36
        text(c, subj, -128, yy + 18, 21, '#3A3A40', a, tf='reg', align='left')
        text(c, g, 92, yy + 22, 32, '#C8343A' if g in ('D', 'F') else ('#C9962A' if g == 'C' else '#2E8A4E'), a,
             tf='serifb')
        line(c, -132, yy + 28, 132, yy + 28, '#DDD6C4', 2, a)
    for k, nt in enumerate(notes):
        na = a * clamp(note_a * len(notes) - k)
        if na > 0:
            text(c, nt, -128 + k * 120, 92, 26, '#C8343A', na, tf='serifi', align='left')
    if strike > 0 and notes:
        line(c, -132, 84, -132 + 250 * strike, 82, '#2E8A4E', 5, a)
    c.restore()


def newspaper(c, x, y, w=440, h=250, flip=0.0):
    rect(c, x - w / 2 + 6, y - h / 2 + 8, w, h, '#000000', 0.25, blur=8)
    rect(c, x - w / 2, y - h / 2, w, h, '#E9E4D6')
    rect(c, x - w / 2 + 16, y - h / 2 + 14, w - 32, 36, '#3A3A40')
    text(c, 'DAILY NEWS', x, y - h / 2 + 42, 26, '#E9E4D6', tf='serifb')
    for side in (-1, 1):
        x0 = x - w / 2 + 20 if side < 0 else x + 16
        if side < 0:
            rect(c, x0, y - h / 2 + 64, w / 2 - 36, 64, '#9AA0A8')
        for k in range(6 if side > 0 else 4):
            yy = y - h / 2 + (70 if side > 0 else 142) + k * 16
            line(c, x0, yy, x0 + w / 2 - 40 - (30 if k % 3 == 2 else 0), yy, '#8E897E', 4)
    line(c, x, y - h / 2, x, y + h / 2, '#C9C3B4', 3)
    if 0 < flip < 1:
        pw = (w / 2) * math.cos(math.pi * flip)
        rect(c, min(x, x + pw), y - h / 2 - 2, abs(pw), h + 4, mix('#F2EEE2', '#B9B3A4', 1 - abs(pw) / (w / 2)))


def waves(c, x, y, t, a=1.0, col='#FFFFFF', n=3):
    """Sound arcs ')))' drifting to the right from (x, y)."""
    for k in range(n):
        ph = (t * 1.6 + k / n) % 1.0
        r = 30 + 150 * ph
        q = skia.Path()
        q.addArc(R(x - r, y - r, 2 * r, 2 * r), -32, 64)
        c.drawPath(q, P(col, a * (1 - ph) * 0.9, sw=7))


def open_spread(c, x0, y0, w, h, col=NAVY):
    """An open book seen from above: two cream pages on a cover, spine at x0 + w/2."""
    rect(c, x0 + 14, y0 + 18, w, h, '#000000', 0.4, blur=18)
    rect(c, x0 - 14, y0 - 12, w + 28, h + 24, col)
    for px in (x0, x0 + w / 2 + 4):
        rect(c, px, y0, w / 2 - 4, h, '#F6F0E2')
    grect(c, x0 + w / 2 - 50, y0, 46, h, [('#000000', 0.0), ('#000000', 0.16)], horiz=True)
    grect(c, x0 + w / 2 + 4, y0, 46, h, [('#000000', 0.16), ('#000000', 0.0)], horiz=True)


def cover_art(c, w, h, tsize=56, asize=38, name='DANNY REYES', glow_a=0.0):
    """The novel's cover, w x h centred on the origin: rows of little desks, one pupil alone at the back."""
    rect(c, -w / 2, -h / 2, w, h, NAVY)
    rect(c, -w / 2 + 14, -h / 2 + 14, w - 28, h - 28, '#C9A15A', sw=3)
    text(c, 'THE BACK ROW', 0, -h / 2 + h * 0.17, tsize, '#F4E6C8', tf='serifb')
    for r in range(3):
        for k in range(4):
            dx, dy = -w * 0.3 + k * w * 0.2, -h * 0.02 + r * h * 0.12
            rect(c, dx - w * 0.06, dy, w * 0.12, h * 0.04, '#8A6244')
            if not (r == 0 and k == 3):
                circ(c, dx, dy - h * 0.025, w * 0.022, '#6E7A92')
    gx, gy = -w * 0.3 + 3 * w * 0.2, -h * 0.02 - h * 0.12
    glow(c, gx, gy, w * 0.14, '#F2C230', 0.5)
    rect(c, gx - w * 0.06, gy, w * 0.12, h * 0.04, '#8A6244')
    circ(c, gx, gy - h * 0.025, w * 0.024, '#F4D2B2')
    if glow_a > 0:
        glow(c, 0, h / 2 - h * 0.12, w * 0.6, '#F2C230', 0.35 * glow_a)
    text(c, name, 0, h / 2 - h * 0.09, asize, '#F2C230', tf='serifb')


def starburst(c, x, y, r, col='#F2C230', a=1.0, n=16):
    pts = []
    for k in range(2 * n):
        an = math.pi * k / n
        rr = r if k % 2 == 0 else r * 0.84
        pts.append((x + rr * math.cos(an), y + rr * math.sin(an)))
    poly(c, pts, '#000000', 0.3 * a, blur=8)
    poly(c, pts, col, a)


def backpack(c, x, y, s, col='#8A3A34'):
    """Drawn before the person: the bag peeks out at both sides of the torso."""
    rrect(c, x - 88 * s, y - 520 * s, 176 * s, 236 * s, 30 * s, col)


def straps(c, x, y, s, col='#5A2622'):
    for sx in (-1, 1):
        line(c, x + sx * 40 * s, y - 516 * s, x + sx * 46 * s, y - 400 * s, col, 10 * s)


def duck_art(c):
    circ(c, 0, 16, 26, '#FFFFFF', 0.9)
    oval(c, 0, 22, 22, 15, '#F2A62A')
    circ(c, 13, 2, 11, '#F2A62A')
    poly(c, [(22, 0), (32, 4), (22, 7)], '#D2582A')
    circ(c, 15, -1, 2.5, '#2A2420')
    text(c, 'ABC', 0, -30, 22, '#C8343A', tf='bold')


def comic_art(c):
    starburst(c, 0, 0, 44, '#E8503A', n=10)
    text(c, 'POW!', 0, 8, 24, '#FFFFFF', tf='bold')


# ---------------------------------------------------------------- scenes
def class_(c, t, x):
    classroom(c)
    with blurred(c, 5):
        student(c, 150, 1330, 0.78 * KID, KIDS[1], t=t, seed=1, look=0.2)
        student(c, 930, 1330, 0.78 * KID, KIDS[4], t=t, seed=2, look=-0.3)
    s = 1.12 * KID
    worried = t > x.T[0] + 1.95                         # "...without being able to read."
    p = person(c, 540, 1600, s, DANNY, sit=True, arms=BOOK_ARMS, expr='worried' if worried else 'neutral', t=t, seed=3)
    school_desk(c, 540, 1600 - 270 * s, s)
    held_book(c, p, s, '#3C6E9E', title=('READING', '8'))
    sweat(c, 540 + 92 * s, p['head'][1] - 34 * s, s, ramp(t, x.T[0] + 2.3, 0.3))


def page_(c, t, x):
    grect(c, -300, -300, W + 600, H + 600, ['#5A3E2C', '#2E2018'])
    c.save()
    c.rotate(-3, 540, 860)
    open_spread(c, 70, 410, 940, 880, '#3C6E9E')
    rng = random.Random(7)
    abc = 'abcdefghijklmnopqrstuvwxyz'
    for px in (104, 584):
        for row in range(11):
            yy, xx, n = 500 + row * 72, px, 0
            while xx < px + 384:
                if n > 1 and rng.random() < 0.18:
                    xx, n = xx + 22, 0
                    continue
                ch, ph = rng.choice(abc), rng.random() * 6.28
                rot = rng.uniform(-35, 35) + 16 * math.sin(t * 5 + ph)
                flip = rng.random() < 0.3
                c.save()
                c.translate(xx + 12, yy + 7 * math.sin(t * 4 + ph * 1.3))
                c.rotate(rot)
                if flip:
                    c.scale(-1, 1)
                text(c, ch, 0, 14, 42, '#2A2420', tf='serif')
                c.restore()
                xx, n = xx + 27, n + 1
    c.restore()


def fake(c, t, x):
    classroom(c)
    tb = x.T[0] + 1.9                                   # "...and faked the rest."
    s = KID
    b = t >= tb
    pg = person(c, 280, 1640, s, KIDS[2], arms=BOOK_ARMS, expr='neutral' if b else 'talk', look=0.6 if b else 0.0,
                t=t, seed=5)
    held_book(c, pg, s, '#6B8F4E')
    if not b:
        bubble(c, 80, 760, 400, 170, 255, pg['head'][1] - 72, a=ramp(t, x.T[0], 0.2), fill=clamp((t - x.T[0]) / 1.6))
        waves(c, 380, pg['head'][1] - 10, t, 0.9)
        pd = person(c, 800, 1660, s, DANNY, sit=True, arms=(6, 6), expr='neutral', look=-0.9, t=t, seed=6)
        school_desk(c, 800, 1660 - 300 * s, s)
        bubble(c, 640, 860, 330, 160, pd['head'][0] - 20, pd['head'][1] - 80, a=ramp(t, x.T[0] + 0.3, 0.25), think=True,
               lines=2, fill=clamp((t - x.T[0] - 0.4) / 1.4))
    else:
        u = ramp(t, tb, 0.15)
        pd = person(c, 800, 1660, s, DANNY, arms=BOOK_ARMS, expr='sleep', t=t, seed=6)
        school_desk(c, 800, 1660 - 300 * s, s)
        held_book(c, pd, s, '#3C6E9E', title=('READING', '8'))
        bubble(c, 560, 790, 450, 170, 770, pd['head'][1] - 72, a=u, fill=clamp((t - tb) / 1.0))
        sweat(c, 800 + 92 * s, pd['head'][1] - 34 * s, s, ramp(t, tb + 0.6, 0.3))


def laugh(c, t, x):
    classroom(c)
    tg = x.T[0] + 1.72                                  # "He made the class laugh instead."
    lau = ramp(t, x.T[0] + 2.35, 0.3)
    point = ramp(t, x.T[0] + 0.15, 0.3) * (1 - ramp(t, tg + 0.3, 0.3))
    s = KID
    for i, (kx, L) in enumerate(((130, KIDS[0]), (730, KIDS[3]))):
        bob = -abs(math.sin(t * 15 + i * 1.7)) * 14 * lau
        person(c, kx, 1600 + bob, s, L, sit=True, expr='grin' if lau > 0.3 else 'neutral', look=0.6 if i == 0 else -0.6,
               arms=((40, 150), (40, 150)) if lau > 0.3 else (6, 6), t=t, seed=i)
        school_desk(c, kx, 1600 - 300 * s, s)
    up = t >= tg
    if not up:
        person(c, 430, 1600, s, DANNY, sit=True, expr='worried' if point > 0.3 else 'neutral', look=0.7, t=t, seed=3)
    else:
        hop = -abs(math.sin((t - tg) * 9)) * 16
        p = person(c, 430, 1600 + hop, s, DANNY, arms=(150 + 10 * math.sin(t * 9), 150 - 10 * math.sin(t * 9)),
                   expr='grin', t=t, seed=3)
        hx, hy = p['head']
        c.save()
        c.translate(hx, hy - 72 * s - 12 * s)
        c.rotate(9 * math.sin(t * 6))
        rect(c, -66 * s, -14 * s, 132 * s, 28 * s, '#3C6E9E')
        rect(c, -60 * s, -14 * s, 120 * s, 6 * s, '#F1EAD8')
        c.restore()
    school_desk(c, 430, 1600 - 300 * s, s)
    person(c, 950, 2000, 1.3, TEACHER, back=True, arms=(4 + 112 * point, 4), t=t, seed=8)


def backrow(c, t, x):
    classroom(c)
    s = KID
    mv = ease(ramp(t, x.T[0] + 0.1, 1.3))               # the desk slides to the back corner
    ask = ramp(t, x.T[0] + 1.55, 0.3)                   # "...and stopped asking": everyone else's hand goes up
    for i, (kx, L) in enumerate(((230, KIDS[4]), (480, KIDS[2]))):
        arm = 4 + 166 * ask
        student(c, kx, 1300, 0.74 * s, L, arms=(4, arm) if i == 0 else (arm, 4), expr='smile', t=t, seed=i)
    ds = s * (0.95 - 0.21 * mv)
    student(c, 980 - 40 * mv, 1600 - 300 * mv, ds, DANNY, arms=((10, -168), (10, -168)) if ask > 0.5 else (6, 6),
            expr='sad' if ask > 0.5 else 'worried', look=-1.0 if ask > 0.5 else 0.0, t=t, seed=7)
    for i, (kx, L) in enumerate(((150, KIDS[0]), (420, KIDS[1]), (690, KIDS[3]))):
        arm = 4 + 166 * ramp(t, x.T[0] + 1.55 + 0.12 * i, 0.3)
        student(c, kx, 1600, 0.95 * s, L, arms=(4, arm) if i % 2 == 0 else (arm, 4), expr='smile', look=0.2, t=t,
                seed=i + 3)
    rect(c, 760, 300, 600, 1400, '#000000', 0.3 * ask, blur=70)


def kitchen(c, t, x):
    room(c, ('#6A5A4C', '#43372E'), ('#4E3E32', '#2E241C'), floor_y=1300)
    window(c, 40, 420, 230, 330, sky=('#3A4A6E', '#22304E'), frame='#2A221E')
    rect(c, 760, 470, 170, 130, '#6B4A2E')
    rect(c, 772, 482, 146, 106, '#C9B48A')
    hanging_lamp(c, 470, 640, cord_top=200)
    cone(c, 470, 642, 128, 980, 680, '#FFD9A0', 0.22)
    pd = person(c, 420, 1560, 1.0, DAD, sit=True, arms=((60, 150), (60, 150)), t=t)
    desk(c, 470, 1260, 820, 150, top='#7A5A3E')
    talking = ramp(t, x.T[1], 0.1) - ramp(t, x.T[1] + 1.38, 0.1)
    shake = 2.5 * math.sin(t * 31) * talking
    newspaper(c, 420, 1142 + shake, flip=ramp(t, x.T[1] + 1.71, 0.5))
    for k in ('hand_l', 'hand_r'):
        circ(c, pd[k][0], pd[k][1] + shake, HAND_R, DAD['skin'])
    s = KID
    hold = 1.0 - ramp(t, x.T[1] + 0.6, 0.9)              # he lowers the card while his dad talks
    p = person(c, 870, 1640, s, DANNY, arms=(6 + 94 * hold, 4), expr='sad' if t > x.T[0] + 2.3 else 'worried',
               look=-0.7, t=t, seed=2)
    hx, hy = p['hand_l']
    c.save()
    c.translate(hx, hy)
    c.rotate(-80 * (1 - hold))
    report_card(c, -88, 0, 0.62, rot=-4, notes=('Lazy.', 'No effort.'), note_a=ramp(t, x.T[0] + 1.1, 0.7))
    c.restore()
    circ(c, hx, hy, HAND_R * s, DANNY['skin'])


def kitchen_cam(t, x):
    return keys(t, [(0, 2.4, 520, 1150, 540, 900), (x.T[0] + 2.2, 2.45, 520, 1150, 540, 900),
                    (x.T[0] + 3.2, 1.0, 540, 1000, 540, 1000), (x.dur, 1.05, 540, 1000, 540, 1000)])


def library(c, t, x):
    library_bg(c)
    s = KID
    bench(c, 300, 1600, s)
    p = person(c, 300, 1600, s, DANNY, sit=True, arms=BOOK_ARMS, expr='worried', look=0.2, t=t)
    held_book(c, p, s, '#B8473A', title=('THE LOST', 'CITY'), upside=True)
    k = ease(clamp((t - x.T[0] - 0.6) / 2.6))
    person(c, 1260 - 430 * k, 1640, 1.0, RIVERA, walk=t * 8.5 if 0 < k < 1 else None, expr='neutral', look=-0.9, t=t,
           seed=4)


def library_cam(t, x):
    return keys(t, [(0, 1.0, 540, 960, 540, 960), (x.T[1] - 0.25, 1.0, 540, 960, 540, 960),
                    (x.T[1] + 0.35, 1.9, 300, 1240, 540, 880), (x.dur, 2.0, 300, 1240, 540, 880)])


def door_(c, t, x):
    library_bg(c, right='none')
    shut = ease(ramp(t, x.T[0] + 2.0, 0.7))             # "She closed the door." (the click is at +2.7)
    door(c, 770, 560, 230, 740, opened=1 - shut)
    poly(c, [(770, 1310), (1000, 1310), (1160, 1700), (560, 1700)], '#FFE0A8', 0.22 * (1 - shut), blur=24)
    s = KID
    bench(c, 230, 1620, 0.92 * s)
    person(c, 230, 1620, 0.92 * s, DANNY, sit=True, arms=(6, 6), expr='worried', look=0.8, t=t)
    reach = ramp(t, x.T[0] + 1.75, 0.25) * (1 - ramp(t, x.T[0] + 2.85, 0.3))
    person(c, 560, 1640, 1.05, RIVERA, arms=(4, 4 + 86 * reach), expr='neutral',
           look=-0.7 if t < x.T[0] + 1.7 else 0.7, t=t, seed=4)


def ask(c, t, x):
    with blurred(c, 7):
        library_bg(c)
    bench(c, 560, 1620, 1.2, w=980)
    person(c, 380, 1620 - 136 * (1.2 - 1.12 * KID), 1.12 * KID, DANNY, sit=True, arms=(6, 6),
           expr='worried' if t < x.T[0] + 1.3 else 'neutral', look=0.7, t=t)
    person(c, 740, 1620, 1.2, RIVERA, sit=True, arms=(4, 6), expr='smile' if t > x.T[0] + 0.15 else 'neutral',
           look=-0.7, t=t, seed=4)


def letters(c, t, x):
    room(c, LIB_WALL, LIB_FLOOR, floor_y=1320)
    bookshelf(c, -80, 380, 300, 940, rows=5, seed=5)
    days = 3 + int(9 * clamp((t - x.T[0]) / 2.6))       # "Every day after school..."
    calendar(c, 330, 380, 0.7, 'APRIL', str(days))
    spin = clamp((t - x.T[0]) / 2.6)
    clock(c, 900, 360, 50, 3 + 0.5 * math.sin(spin * 40), 30 + 600 * spin)
    rect(c, 540, 520, 440, 230, '#F4EEDC')
    rect(c, 540, 520, 440, 230, '#C8343A', sw=6)
    for k, (ch, col) in enumerate((('Aa', '#C8343A'), ('Bb', '#3C6E9E'), ('Cc', '#4E8A4E'))):
        text(c, ch, 610 + k * 150, 640, 60, col, tf='serifb')
    circ(c, 610, 700, 18, '#C8343A')
    circ(c, 760, 700, 18, '#3C6E9E')
    oval(c, 910, 702, 22, 15, '#E8A23A')
    s = KID
    person(c, 320, 1580, s, DANNY, sit=True, arms=(6, 6), look=0.6, t=t,
           expr='sad' if t > x.T[1] + 0.94 else ('neutral' if t < x.T[1] else 'worried'))
    pr = person(c, 760, 1580, 1.0, RIVERA, sit=True, arms=((50, 150), 4), expr='smile', look=-0.6, t=t, seed=4)
    desk(c, 540, 1270, 900, 150, top='#8A6244')
    hx, hy = pr['hand_l']
    rrect(c, hx - 46, hy - 70, 92, 112, 8, '#F6F2E6')
    text(c, 'A', hx, hy + 18, 64, '#C8343A', tf='serifb')
    circ(c, hx, hy, HAND_R, RIVERA['skin'])
    for k, (ch, col) in enumerate((('A', '#C8343A'), ('B', '#3C6E9E'), ('C', '#D9A441'))):
        u = eout(ramp(t, x.T[1] - 0.12 + 0.26 * k, 0.25))  # "A. B. C."
        if u <= 0:
            continue
        c.save()
        c.translate(300 + k * 240, 860)
        c.rotate((k - 1) * 6)
        c.scale(u, u)
        rrect(c, -86, -104, 180, 224, 16, '#000000', 0.3, blur=10)
        rrect(c, -95, -118, 190, 230, 16, '#F6F2E6')
        text(c, ch, 0, 52, 160, col, tf='serifb')
        c.restore()


def reading_page(c, t, t0, t1, words=('The', 'dog', 'ran', 'up', 'the', 'hill.')):
    """A close-up of one sentence; a finger moves under it a word at a time from t0 and reaches the end at t1."""
    grect(c, -300, -300, W + 600, H + 600, ['#F7F1E3', '#E9DFC8'])
    for k in range(12):
        line(c, 60, 420 + k * 100, 1020, 420 + k * 100, '#E2D8C2', 2)
    size, rows = 108, (words[:3], words[3:])
    u = clamp((t - t0) / max(t1 - t0, 0.1)) * len(words)
    spots, i = [], 0
    for r, ws in enumerate(rows):
        y = 840 + r * 170
        total = sum(tw(w_ + ' ', size, 'serif') for w_ in ws)
        xx = 540 - total / 2
        for w_ in ws:
            ww = tw(w_, size, 'serif')
            if i < u:
                rrect(c, xx - 10, y - size * 0.8, ww + 20, size * 1.02, 12, '#F6D95A', 0.55 * clamp(u - i))
            spots.append((xx + ww / 2, y))
            text(c, w_, xx, y, size, '#2A2420', tf='serif', align='left')
            xx += tw(w_ + ' ', size, 'serif')
            i += 1
    if t >= t1:
        for r in range(2):
            line(c, 170, 870 + r * 170, 910, 870 + r * 170, '#2E8A4E', 8, ramp(t, t1, 0.3))
    k = min(int(u), len(words) - 1)
    fx, fy = spots[k]
    if k + 1 < len(spots) and int(u) < len(words):
        nx, ny = spots[k + 1] if spots[k + 1][1] == fy else (fx, fy)
        f = u - int(u)
        fx += (nx - fx) * ease(clamp((f - 0.6) / 0.4))
    fy += 50
    line(c, fx + 40, fy + 40, fx + 260, fy + 700, SKIN['tan'], 70)
    circ(c, fx, fy, 34, SKIN['tan'])
    line(c, fx + 4, fy + 4, fx + 40, fy + 40, SKIN['tan'], 68)
    oval(c, fx - 4, fy - 12, 16, 12, lt(SKIN['tan'], 0.35))


def comics(c, t, x):
    if t >= x.T[1] - 0.1:
        reading_page(c, t, x.T[1] + 0.1, x.T[1] + 2.15)  # "He read slower than a first grader. But he read."
        rect(c, -300, -300, W + 600, H + 600, '#000000', 1 - ramp(t, x.T[1] - 0.1, 0.2))
        return
    room(c, LIB_WALL, LIB_FLOOR, floor_y=1320)
    bookshelf(c, 620, 380, 420, 940, rows=5, seed=11)
    hanging_lamp(c, 420, 470, cord_top=200)
    cone(c, 420, 472, 120, 900, 860, '#FFD9A0', 0.2)
    later = t >= x.T[0] + 1.3                           # "Then short stories."
    s = 1.12 * KID
    p = person(c, 420, 1640, s, DANNY, sit=True, arms=BOOK_ARMS, expr='smile', look=0.0, t=t)
    desk(c, 540, 1340, 1000, 150, top='#8A6244')
    for k in range(4):
        rect(c, 840, 1316 - 26 * k, 180, 24, ['#E8503A', '#3C9EE0', '#F2C230', '#6BBF59'][k])
    for k in range(int(3 * ramp(t, x.T[0] + 1.3, 0.6))):
        rect(c, 120, 1316 - 26 * k, 160, 24, ['#5A4A3A', '#3A4A5E', '#6E3A3A'][k])
    if later:
        held_book(c, p, s, '#4E7A5A', title=('SHORT', 'STORIES'))
    else:
        held_book(c, p, s, '#F2C230', art=comic_art)


def hallway(c, t, x):
    room(c, ('#BDB5A4', '#9A917F'), ('#8E8A80', '#5E5A52'), floor_y=1260)
    lockers(c, -20, 520, 1120, 740, n=7)
    for k in range(5):
        rect(c, 60 + k * 240, 300, 150, 16, '#FFFDF0', 0.95)
        glow(c, 135 + k * 240, 310, 120, '#FFFDF0', 0.25)
    b = t >= x.T[1]                                    # "Danny reads baby books!"
    told = ramp(t, x.T[0] + 1.35, 0.3)                 # "...and told the whole school."
    with blurred(c, 6):
        for i, (kx, L) in enumerate(((420, KIDS[4]), (540, KIDS[1]))):
            person(c, kx, 1420, 0.7 * KID, L, look=-0.8 * told, expr='smug' if told > 0.5 else 'neutral', t=t, seed=i)
    s = KID
    p = person(c, 180, 1640, s, DANNY, arms=BOOK_ARMS, expr='sad' if b else 'neutral', look=0.8 if b else -0.4, t=t)
    held_book(c, p, s, '#F2C230', kind='closed', art=duck_art)
    lau = ramp(t, x.T[1] + 0.1, 0.2)
    for i, (kx, L) in enumerate(((840, KIDS[3]), (1010, KIDS[2]))):
        bob = -abs(math.sin(t * 15 + i)) * 12 * lau
        person(c, kx, 1640 + bob, s, L, expr='grin' if b else ('shock' if told > 0.5 and i == 0 else 'neutral'),
               look=-0.8, arms=((40, 150), (40, 150)) if b else (4, 4), t=t, seed=i + 2)
    bob = -abs(math.sin(t * 13)) * 10 * lau
    person(c, 640, 1640 + bob, s, KIDS[0], arms=(103, 4) if b else (4, (30, -165)),
           expr='grin' if b else 'talk', look=-0.9 if b else 0.8, t=t, seed=5)


def night(c, t, x):
    room(c, ('#4E4660', '#2E2A3C'), ('#3E3438', '#221C20'), floor_y=1320)
    window(c, 700, 420, 270, 380, sky=('#6E5A8E', '#E9A27C'), frame='#2A2230')
    door(c, 70, 560, 240, 760, opened=1.0, inside=('#2A2E3A', '#1A1C24'))
    desk(c, 900, 1150, 300, 180, top='#5A4434')
    hanging_lamp(c, 900, 560, cord_top=200)
    cone(c, 900, 562, 110, 700, 600, '#FFD9A0', 0.22)
    stop = x.T[0] + 1.1                                # "She wouldn't let him."
    k = ease(clamp(t / stop))
    dx = 860 - 150 * k
    s = KID
    backpack(c, dx, 1640, s)
    p = person(c, dx, 1640, s, DANNY, walk=t * 8 if t < stop else None, expr='sad' if t < stop else 'worried',
               look=-0.9, t=t, seed=2)
    straps(c, dx, 1640, s)
    pr = person(c, 190, 1640, 1.0, RIVERA, arms=(4, 84), expr='smile', look=0.8, t=t, seed=4)
    hx, hy = pr['hand_r']
    rrect(c, hx - 10, hy - 82, 96, 130, 6, '#3C6E9E')
    rect(c, hx + 4, hy - 60, 66, 6, '#F4E6C8')
    circ(c, hx, hy, HAND_R, RIVERA['skin'])


def stack_(c, t, x):
    if t >= x.T[1] - 0.12:
        u = t - x.T[1]
        grect(c, -300, -300, W + 600, H + 600, ['#3A2E26', '#1E1814'])
        glow(c, 540, 900, 700, '#FFD9A0', 0.2)
        g1 = 'B' if u > 0.8 else ('C' if u > 0.5 else ('D' if u > 0.2 else 'F'))   # "His grades started to climb."
        g2 = 'B' if u > 0.9 else ('C' if u > 0.35 else 'D')
        g3 = 'C' if u > 0.6 else 'D'
        report_card(c, 520, 900, 2.6, rot=-3, grades=(('Reading', g1), ('English', g2), ('Math', g3)),
                    notes=('Lazy.', 'No effort.'), strike=ramp(u, 0.9, 0.5))
        a = ramp(u, 0.4, 0.3)
        line(c, 930, 1170, 930, 700 - 140 * ease(clamp((u - 0.4) / 0.8)), '#2E8A4E', 26, a)
        poly(c, [(880, 720 - 140 * ease(clamp((u - 0.4) / 0.8))), (980, 720 - 140 * ease(clamp((u - 0.4) / 0.8))),
                 (930, 640 - 140 * ease(clamp((u - 0.4) / 0.8)))], '#2E8A4E', a)
        rect(c, -300, -300, W + 600, H + 600, '#000000', 1 - ramp(t, x.T[1] - 0.12, 0.2))
        return
    room(c, ('#7A6A56', '#56483A'), ('#5A4434', '#3A2C22'), floor_y=1300)
    summer = ramp(t, x.T[0] + 2.7, 0.5)                # "By summer, his tenth."
    window(c, 600, 380, 380, 460, sky=(mix('#F4D6E2', '#7EC4EE', summer), mix('#CFE6F4', '#BFE6F6', summer)))
    if summer < 1:
        line(c, 600, 470, 820, 520, '#5A3A2A', 10, 1 - summer)
        for k in range(16):
            circ(c, 620 + (k * 61) % 330, 420 + (k * 43) % 380, 11, '#F4A6C0', 0.9 * (1 - summer))
    if summer > 0:
        circ(c, 900, 470, 46, '#FFE69A', summer)
        glow(c, 900, 470, 140, '#FFE69A', 0.5 * summer)
        for k in range(8):
            oval(c, 630 + k * 40, 820 - (k % 3) * 18, 34, 20, '#4E9A4E', summer)
    s = KID
    done = t > x.T[0] + 1.6                           # "...his first real book."
    p = person(c, 360, 1640, s, DANNY, sit=True, arms=BOOK_ARMS, expr='smile' if done else 'neutral', t=t)
    desk(c, 540, 1340, 960, 150, top='#8A6244')
    held_book(c, p, s, '#3C6E9E')
    n = (1 if done else 0) + int(9 * clamp((t - x.T[0] - 2.75) / 1.25))
    rng = random.Random(4)
    for k in range(n):
        w = 210 + rng.random() * 60
        drop = 1 - eout(clamp((t - (x.T[0] + 1.6 if k == 0 else x.T[0] + 2.75 + 1.25 * k / 9)) / 0.15))
        rect(c, 800 - w / 2 + rng.random() * 18, 1340 - (k + 1) * 44 - 140 * drop, w, 42,
             ['#B8473A', '#3C6E9E', '#D9A441', '#4E7A5A', '#7A3B5E', '#5A5F8A'][k % 6])


def notebook_page(c, t, t0):
    grect(c, -300, -300, W + 600, H + 600, ['#F8F4EA', '#ECE4D2'])
    rect(c, 140, -300, 4, H + 600, '#E8A0A0')
    for k in range(16):
        line(c, -300, 380 + k * 72, W + 300, 380 + k * 72, '#C9D3E6', 3)
    u = t - t0
    text(c, 'Chapter 1', 200, 470, 76, '#2A3A6A', ramp(u, 0.0, 0.3), tf='serifi', align='left')
    text(c, 'The Back Row', 200, 580, 60, '#2A3A6A', ramp(u, 0.35, 0.3), tf='serifi', align='left')
    line(c, 200, 600, 200 + 420 * ease(clamp((u - 0.6) / 0.4)), 600, '#2A3A6A', 5)
    d = ease(clamp((u - 0.7) / 0.9))

    def pupil(bx, by):
        rect(c, bx - 60, by, 120, 46, '#2A3A6A', sw=5)
        circ(c, bx, by - 36, 26, '#2A3A6A', sw=5)
    for r in range(2):
        for k in range(3):
            if d * 6 > r * 3 + k:
                pupil(330 + k * 190, 960 + r * 170)
    if u > 1.6:
        pupil(820, 760)
        circ(c, 820, 755, 92, '#C8343A', ramp(u, 1.75, 0.3), sw=6)


def writing(c, t, x):
    if t >= x.T[1] - 0.12:
        notebook_page(c, t, x.T[1])                    # "About a kid who hid in the back row."
        rect(c, -300, -300, W + 600, H + 600, '#000000', 1 - ramp(t, x.T[1] - 0.12, 0.2))
        return
    room(c, ('#2E2A3A', '#1C1A24'), ('#2A2222', '#1A1616'), floor_y=1320)
    window(c, 90, 420, 240, 320, sky=('#141C30', '#22304E'), frame='#1A1620')
    for k in range(9):
        circ(c, 110 + (k * 47) % 200, 440 + (k * 31) % 130, 3, '#FFFFFF', 0.7)
    circ(c, 280, 470, 22, '#E8EEF6', 0.9)
    s = 1.05 * KID
    wr = 6 * math.sin(t * 9)
    person(c, 520, 1640, s, DANNY, sit=True, arms=(6, (20, -100 + wr)), expr='neutral', look=0.0, t=t)
    top = 1640 - 280 * s
    desk(c, 560, top, 900, 150, top='#6E5038')
    rect(c, 420, top - 8, 260, 10, '#F6F2E6')
    line(c, 760, top - 300, 820, top, '#2A2420', 10)
    poly(c, [(700, top - 300), (830, top - 300), (810, top - 340), (720, top - 340)], '#C8A040')
    cone(c, 765, top - 300, 110, 640, 300, '#FFD9A0', 0.35)
    for bx, by in ((300, top - 14), (880, top - 14), (980, 1560), (160, 1600)):
        circ(c, bx, by, 26, '#E8E2D2')
        line(c, bx - 12, by - 6, bx + 10, by + 4, '#B8B2A2', 3)


def bookstore(c, t, x):
    room(c, ('#4E3A34', '#2E221E'), ('#4A3830', '#2A201C'), floor_y=1320)
    bookshelf(c, -120, 360, 300, 960, rows=5, seed=21, wood='#4A3222')
    bookshelf(c, 900, 360, 300, 960, rows=5, seed=22, wood='#4A3222')
    cone(c, 540, 260, 200, 860, 1000, '#FFD9A0', 0.16)
    name = ramp(t, x.T[0] + 3.0, 0.4)                  # "...with his name on the cover."
    c.save()
    c.translate(520, 720)
    rect(c, -244, -324, 500, 660, '#000000', 0.35, blur=16)
    cover_art(c, 480, 640, glow_a=name)
    c.restore()
    line(c, 380, 1040, 330, 1320, '#3A2A20', 12)
    line(c, 660, 1040, 710, 1320, '#3A2A20', 12)
    sold = t - x.T[1] - 0.05                           # "It sold over a million copies."
    if sold > 0:
        u = eout(clamp(sold / 0.18))
        c.save()
        c.translate(730, 700)
        c.rotate(14)
        c.scale(1.8 - 0.8 * u, 1.8 - 0.8 * u)
        starburst(c, 0, 0, 120, '#F2C230', clamp(sold / 0.08))
        text(c, '1,000,000', 0, -4, 36, '#2A2420', clamp(sold / 0.08))
        text(c, 'COPIES SOLD', 0, 34, 24, '#2A2420', clamp(sold / 0.08))
        c.restore()
    desk(c, 470, 1200, 560, 150, top='#6E4A30')
    for r, n in enumerate((4, 3)):
        for k in range(n):
            bx = 470 + (k - (n - 1) / 2) * 120
            by = 1200 - (r + 1) * 70
            rect(c, bx - 54, by, 108, 66, NAVY)
            rect(c, bx - 44, by + 14, 88, 6, '#F2C230', 0.9)
    p = person(c, 880, 1640, 1.0, DANNY_MAN, arms=BOOK_ARMS, expr='smile', look=-0.5, t=t)
    held_book(c, p, 1.0, NAVY, kind='closed', title=('THE BACK', 'ROW'), tcol='#F2C230')


def bookstore_cam(t, x):
    return keys(t, [(0, 1.0, 540, 960, 540, 960), (x.T[0] + 2.4, 1.04, 540, 960, 540, 960),
                    (x.T[0] + 3.4, 1.25, 520, 960, 540, 960), (x.T[1], 1.27, 520, 960, 540, 960),
                    (x.T[1] + 0.5, 1.2, 600, 860, 560, 900), (x.dur, 1.24, 600, 860, 560, 900)])


def reading(c, t, x):
    if t < x.T[1] - 0.1:
        library_bg(c)
        person(c, 640, 1500, 1.0, DANNY_MAN, arms=((24, -150), (24, -150)), expr='talk', look=0.0, t=t)
        poly(c, [(570, 1190), (710, 1190), (690, 1500), (590, 1500)], '#5E3E28')
        poly(c, [(500, 1150), (780, 1150), (760, 1210), (520, 1210)], '#8A6244')
        poly(c, [(530, 1150), (640, 1138), (750, 1150), (740, 1158), (640, 1148), (540, 1158)], '#F6F0E2')
        person(c, 230, 1760, 0.95, RIVERA_OLD, sit=True, back=True, arms=(4, 4), t=t)
        for i, kx in enumerate((420, 620, 820, 1010, 60)):
            person(c, kx, 1880 + (i % 2) * 30, 0.85 * KID, KIDS[i % 5], sit=True, back=True, arms=(6, 6), t=t)
        return
    with blurred(c, 8):
        library_bg(c)
    u = t - x.T[1]
    person(c, 460, 1700, 1.2, RIVERA_OLD, sit=True, arms=(4, 12), expr='smile', look=0.3, t=t, seed=2)
    for i, (kx, L) in enumerate(((140, KIDS[1]), (800, KIDS[0]), (1000, KIDS[4]))):
        person(c, kx, 1780, 0.95 * KID, L, sit=True, expr='smile', look=-0.3 if i else 0.4, t=t, seed=i)
    tear = ramp(u, 1.3, 0.3)                           # "...sat an old woman with a cane."
    if tear > 0:
        oval(c, 460 + 34 * 1.2, 1700 - 488 * 1.2 + 22 + ((u - 1.3) * 30) % 46, 5, 7, '#8CC8F0', 0.85 * tear)
    rect(c, -300, -300, W + 600, H + 600, '#000000', 1 - ramp(t, x.T[1] - 0.1, 0.2))


def reading_cam(t, x):
    if t < x.T[1] - 0.1:
        return keys(t, [(0, 1.0, 540, 1000, 540, 960), (x.T[1], 1.06, 600, 1000, 600, 960)])
    return keys(t, [(x.T[1] - 0.1, 1.0, 460, 1150, 460, 1000), (x.dur, 1.16, 460, 1150, 470, 980)])


def dedication(c, t, x):
    grect(c, -300, -300, W + 600, H + 600, ['#3A2A20', '#1A120E'])
    glow(c, 540, 860, 760, '#FFD9A0', 0.22)
    open_spread(c, 110, 340, 860, 980)
    u = ease(clamp((t - x.T[0] - 0.1) / 1.1))          # the cover swings open
    rect(c, 124, 354, 412, 952, '#E9DFC8')
    pw = 430 * math.cos(math.pi * u)
    if u < 0.5:
        c.save()
        c.translate(540 + pw / 2, 830)
        c.scale(pw / 430, 1)
        cover_art(c, 430, 980, tsize=50, asize=36)
        c.restore()
    else:
        rect(c, 540 + pw, 340, -pw, 980, NAVY)
        rect(c, 540 + pw + 20, 360, -pw - 40, 940, '#2A3A52')
    words = ['For', 'Mrs.', 'Rivera,', 'who', 'asked.']
    at = [0.0, 0.3, 0.75, 1.25, 1.5]                    # "For Mrs. / Rivera, who asked."
    shown = [w_ for w_, a_ in zip(words, at) if t >= x.T[1] + a_]
    if shown:
        text(c, ' '.join(shown[:3]), 757, 790, 40, '#2A2420', tf='serifi')
    if len(shown) > 3:
        text(c, ' '.join(shown[3:]), 757, 850, 40, '#2A2420', tf='serifi')
    if u >= 1:
        line(c, 700, 960, 820, 960, '#B8A888', 3)


SCENES = {
    'class': dict(draw=class_, cam=(1.0, 1.08, 540, 1150)),
    'page': dict(draw=page_, cam=(1.0, 1.06, 540, 860)),
    'fake': dict(draw=fake, cam=(1.0, 1.04, 540, 1000)),
    'laugh': dict(draw=laugh, cam=(1.0, 1.05, 500, 1100)),
    'backrow': dict(draw=backrow, cam=lambda t, x: keys(t, [(0, 1.0, 540, 960, 540, 960), (x.T[0] + 1.3, 1.0, 540, 960,
                                                                                                    540, 960),
                                                              (x.dur, 1.3, 940, 980, 720, 900)])),
    'kitchen': dict(draw=kitchen, cam=kitchen_cam),
    'library': dict(draw=library, cam=library_cam),
    'door': dict(draw=door_, cam=(1.0, 1.04, 540, 1000)),
    'ask': dict(draw=ask, cam=(1.06, 1.14, 560, 1100)),
    'letters': dict(draw=letters, cam=(1.0, 1.04, 540, 1000)),
    'comics': dict(draw=comics, cam=lambda t, x: (1.0, 540, 960) if t >= x.T[1] - 0.1 else
                   (1.0 + 0.05 * t / max(x.T[1], 0.1), 480, 1100)),
    'hallway': dict(draw=hallway, cam=(1.0, 1.05, 540, 1050)),
    'night': dict(draw=night, cam=(1.0, 1.05, 450, 1050)),
    'stack': dict(draw=stack_, cam=lambda t, x: (1.0, 540, 960) if t >= x.T[1] - 0.12 else
                  (1.0 + 0.05 * t / max(x.T[1], 0.1), 540, 1050)),
    'writing': dict(draw=writing, cam=lambda t, x: (1.0 + 0.04 * clamp((t - x.T[1]) / 2), 540, 900)
                    if t >= x.T[1] - 0.12 else (1.0 + 0.06 * t / max(x.T[1], 0.1), 560, 1150)),
    'bookstore': dict(draw=bookstore, cam=bookstore_cam),
    'reading': dict(draw=reading, cam=reading_cam),
    'dedication': dict(draw=dedication, cam=lambda t, x: keys(t, [(0, 1.0, 540, 830, 540, 860),
                                                                    (x.T[1], 1.22, 700, 830, 540, 860),
                                                                    (x.dur, 1.3, 740, 830, 540, 860)])),
}
