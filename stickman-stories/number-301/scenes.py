"""Number 301: one draw function per scene, plus each scene's camera and caption height (the SCENES table at the end).

Card format: the whole 1080 x 1920 frame shows; the hook card covers y = 140..340 for the first 3.7 s and each scene
puts its one-line captions at cap_y. draw(c, t, x): t is seconds since the scene started; x.T / x.E are its lines'
start and end times (scene-relative). cam is (zoom_from, zoom_to, fx, fy) eased over the scene, or a function
(t, x) -> (zoom, fx, fy, sx, sy) that puts the world point (fx, fy) at (sx, sy) on the screen.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'stick-kit'))
from stick_kit import *  # noqa: E402,F401,F403

TYLER = dict(skin=SKIN['peach'], hair='short', hair_col='#6A4228', top='#DCE0E6', suit='#2A2E3A', pants='#2E3240')
TYLER_HOOD = dict(skin=SKIN['peach'], hair='short', hair_col='#6A4228', top='#3A3F4A', hood=True, pants='#2E3240')
TYLER_KID = dict(skin=SKIN['peach'], hair='short', hair_col='#8A5A30', top='#C8343A', pants='#3A4A6A')
ROSE = dict(skin=SKIN['light'], hair='grey', hair_col='#DAD6D0', glasses=True, top='#8A5A7A', cardigan=True,
            skirt='#5A4A5E', pants='#5A4A5E')
ROSE_YOUNG = dict(ROSE, hair='bun', hair_col='#8A8480', glasses=False)
CALLERS = [dict(skin=SKIN['tan'], hair='buzz', hair_col='#1E1712', top='#4A5A6E'),
           dict(skin=SKIN['peach'], hair='bob', hair_col='#8A5A30', top='#6E4A5E'),
           dict(skin=SKIN['brown'], hair='short', hair_col='#120E0C', top='#5E6A4E'),
           dict(skin=SKIN['light'], hair='long', hair_col='#3A2A20', top='#3A4A6A'),
           dict(skin=SKIN['dark'], hair='bald', top='#6A5A3A', mustache='#1E1712')]
OFFICE_WALL, OFFICE_FLOOR = ('#5A6470', '#3A424C'), ('#3E4248', '#262A30')
NIGHT_WALL, NIGHT_FLOOR = ('#1E2532', '#121822'), ('#1A1E26', '#0E1116')
ROSE_WALL, ROSE_FLOOR = ('#6E5A62', '#4A3A42'), ('#5A4434', '#3A2C22')


# ---------------------------------------------------------------- props
def headset(c, p, s, col='#26262C'):
    hx, hy = p['head']
    r = HEAD_R * s
    q = skia.Path()
    q.addArc(R(hx - r - 6 * s, hy - r - 8 * s, 2 * r + 12 * s, 2 * r + 12 * s), 192, 156)
    c.drawPath(q, P(col, sw=9 * s))
    for sx in (-1, 1):
        rrect(c, hx + sx * (r + 2 * s) - 12 * s, hy - 22 * s, 24 * s, 44 * s, 9 * s, col)
    q = skia.Path()
    q.moveTo(hx - r, hy + 14 * s)
    q.quadTo(hx - r + 4 * s, hy + 46 * s, hx - 26 * s, hy + 46 * s)
    c.drawPath(q, P(col, sw=6 * s))
    circ(c, hx - 24 * s, hy + 46 * s, 8 * s, col)


def handset(c, p, s, side=-1, col='#2A2A30'):
    """A landline receiver held to the ear on `side` (arm spec (100, -128) puts that hand there)."""
    hx, hy = p['head']
    c.save()
    c.translate(hx + side * (HEAD_R + 8) * s, hy + 6 * s)
    c.rotate(-side * 14)
    rrect(c, -15 * s, -50 * s, 30 * s, 112 * s, 14 * s, col)
    rrect(c, -20 * s, -58 * s, 40 * s, 30 * s, 12 * s, col)
    rrect(c, -20 * s, 40 * s, 40 * s, 30 * s, 12 * s, col)
    c.restore()
    k = 'hand_l' if side < 0 else 'hand_r'
    circ(c, p[k][0], p[k][1], HAND_R * s, p['skin'])


def monitor(c, x, y, w, h, screen=None, back=False, glow_col='#6EA8FF', glow_a=0.0):
    """A flat monitor centred on x with its top edge at y; back=True shows its dark back; screen(c, x0, y0, w, h)."""
    if glow_a > 0:
        glow(c, x, y + h / 2, max(w, h) * 1.2, glow_col, glow_a)
    rect(c, x - 14, y + h, 28, 50, '#2A2C32')
    rect(c, x - 60, y + h + 44, 120, 12, '#2A2C32')
    rrect(c, x - w / 2, y, w, h, 10, '#1C1E24' if back else '#2A2C32')
    if not back:
        rect(c, x - w / 2 + 12, y + 12, w - 24, h - 24, '#0E1A2E')
        if screen:
            c.save()
            c.clipRect(R(x - w / 2 + 12, y + 12, w - 24, h - 24))
            screen(c, x - w / 2 + 12, y + 12, w - 24, h - 24)
            c.restore()


def desk_phone(c, x, y, s=1.0, led=0.0, ring=0.0, t=0.0):
    """A desk phone sitting on a surface at y."""
    rrect(c, x - 60 * s, y - 50 * s, 120 * s, 50 * s, 10 * s, '#2A2C32')
    rrect(c, x - 64 * s, y - 70 * s, 128 * s, 26 * s, 12 * s, '#202228')
    circ(c, x + 44 * s, y - 30 * s, 6 * s, '#FF4A3A' if led > 0.5 else '#5A2A2A')
    if ring > 0:
        for k in range(2):
            q = skia.Path()
            r = (22 + 14 * k) * s
            q.addArc(R(x + 64 * s - r, y - 70 * s - r, 2 * r, 2 * r), -60, 60)
            c.drawPath(q, P('#FFFFFF', ring * (0.8 - 0.3 * k) * (0.5 + 0.5 * math.sin(t * 30)), sw=4 * s))


def office_bg(c, night=False, blur=0):
    def draw():
        room(c, NIGHT_WALL if night else OFFICE_WALL, NIGHT_FLOOR if night else OFFICE_FLOOR, floor_y=1060)
        for k in range(4):
            rect(c, 40 + k * 270, 240, 190, 22, '#3A4048' if night else '#F2F6F4')
            if not night:
                glow(c, 135 + k * 270, 250, 200, '#E8F4F0', 0.2)
        rect(c, -100, 1040, W + 200, 20, '#2A2E34')
    if blur:
        with blurred(c, blur):
            draw()
    else:
        draw()


def caller_row(c, y, s, xs, seed=0, t=0.0, night=False, empty=False, led_from=None):
    rng = random.Random(seed)
    for i, x in enumerate(xs):
        if not empty:
            L = CALLERS[(i + seed) % len(CALLERS)]
            p = person(c, x, y, s, L, sit=True, arms=(6, 6), expr='talk' if rng.random() < 0.6 else 'neutral', t=t,
                       seed=i + seed, look=rng.uniform(-0.4, 0.4))
            headset(c, p, s)
        school_desk(c, x, y - 300 * s, s, col='#6E7480', legs='#3A3E44')
        monitor(c, x - 40 * s, y - 300 * s - 150 * s, 150 * s, 110 * s, back=True)
        lit = led_from is not None and t > led_from + 0.05 * i
        desk_phone(c, x + 80 * s, y - 300 * s, 0.6 * s, led=1.0 if lit and (t * 3 + i) % 1 < 0.6 else 0.0,
                   ring=1.0 if lit else 0.0, t=t)


def photo_frame(c, x, y, w, h, t=0.0, rot=0.0, stand=True):
    """The framed photo of Rose and Tyler as a boy, centred on (x, y)."""
    c.save()
    c.translate(x, y)
    c.rotate(rot)
    rect(c, -w / 2 + 6, -h / 2 + 10, w, h, '#000000', 0.35, blur=8)
    rect(c, -w / 2, -h / 2, w, h, '#6B4A2E')
    c.save()
    c.clipRect(R(-w / 2 + 14, -h / 2 + 14, w - 28, h - 28))
    grect(c, -w / 2, -h / 2, w, h, ['#E8D6B4', '#C9A87A'])
    s = h / 900
    person(c, -w * 0.14, h * 0.62, s * 1.0, ROSE_YOUNG, arms=(4, (40, -60)), expr='smile', t=t, blink=False)
    person(c, w * 0.2, h * 0.62, s * 0.7, TYLER_KID, arms=(4, 4), expr='grin', t=t, blink=False)
    rect(c, -w / 2, -h / 2, w, h, '#8A5A2A', 0.12)
    c.restore()
    if stand:
        line(c, 0, h / 2, 0, h / 2 + 40, '#4A3220', 8)
    c.restore()


def envelope(c, x, y, w=230, h=140, rot=0.0, label='From the bank', back=False, a=1.0, col='#F2ECDD'):
    c.save()
    c.translate(x, y)
    c.rotate(rot)
    rect(c, -w / 2 + 5, -h / 2 + 8, w, h, '#000000', 0.28 * a, blur=6)
    rect(c, -w / 2, -h / 2, w, h, col, a)
    if back:
        poly(c, [(-w / 2, -h / 2), (w / 2, -h / 2), (0, h * 0.14)], dk(col, 0.92), a)
        line(c, -w / 2, -h / 2, 0, h * 0.14, dk(col, 0.8), 2, a)
        line(c, w / 2, -h / 2, 0, h * 0.14, dk(col, 0.8), 2, a)
    if label:
        text(c, label, 0, h * (0.36 if back else 0.08), h * 0.17, '#2A3A6A', a, tf='serifi')
    c.restore()


def car_side(c, x, y, s=1.0, col='#4E6E9A', t=0.0, moving=0.0):
    c.save()
    c.translate(x, y)
    c.scale(s, s)
    oval(c, 0, 0, 230, 14, '#000000', 0.25, blur=8)
    c.translate(0, -2 * math.sin(t * 20) * moving)
    poly(c, [(-130, -146), (-80, -236), (100, -236), (166, -146)], col)
    rrect(c, -232, -150, 464, 104, 36, col)
    poly(c, [(-112, -150), (-70, -220), (-6, -220), (-6, -150)], '#BFD8EC')
    poly(c, [(8, -150), (8, -220), (90, -220), (140, -150)], '#BFD8EC')
    circ(c, 62, -186, 24, SKIN['peach'])
    c.save()
    q = skia.Path()
    q.addCircle(62, -186, 25)
    c.clipPath(q, skia.ClipOp.kIntersect, True)
    rect(c, 30, -215, 64, 18, '#6A4228')
    c.restore()
    rect(c, -232, -104, 464, 8, dk(col, 0.8))
    for wx in (-140, 140):
        circ(c, wx, -40, 42, '#1E2026')
        circ(c, wx, -40, 17, '#9AA0A8')
        an = t * 12 * moving
        line(c, wx, -40, wx + 15 * math.cos(an), -40 + 15 * math.sin(an), '#5A5E66', 4)
    rrect(c, 212, -132, 22, 18, 6, '#FFE9A8')
    rect(c, -234, -134, 12, 22, '#C8343A')
    c.restore()


def house_front(c, x, y, s=1.0, night=False, door_open=0.0, porch_light=0.0):
    """Rose's house seen from the street: (x, y) is the middle of its ground line."""
    wall = '#E3CF9E' if not night else '#4A4436'
    c.save()
    c.translate(x, y)
    c.scale(s, s)
    rect(c, -330, -520, 660, 520, wall)
    for k in range(13):
        line(c, -330, -500 + k * 40, 330, -500 + k * 40, dk(wall, 0.92), 3)
    poly(c, [(-380, -510), (0, -760), (380, -510)], '#8A3A34' if not night else '#3A2224')
    for wx in (-220, 150):
        lit = night
        rect(c, wx - 8, -398, 136, 156, '#F4F0E6' if not night else '#2A2620')
        grect(c, wx, -390, 120, 140, ['#FFE2A0', '#F2B860'] if lit else ['#9EC0D8', '#C9DDEA'])
        line(c, wx + 60, -390, wx + 60, -250, '#F4F0E6' if not night else '#2A2620', 6)
        line(c, wx, -320, wx + 120, -320, '#F4F0E6' if not night else '#2A2620', 6)
    rect(c, -60, -300, 120, 300, '#2A1E18')
    grect(c, -56, -296, 112, 296, ['#FFE2A8', '#E8B070'])
    pw = 112 * (1 - 0.85 * clamp(door_open))
    rect(c, 56 - pw, -296, pw, 296, '#7A3A2E')
    if pw > 40:
        circ(c, 56 - pw + 14, -150, 7, '#D9B45A')
    if porch_light > 0:
        circ(c, 90, -330, 12, '#FFE9B8', porch_light)
        glow(c, 90, -330, 160, '#FFD9A0', 0.4 * porch_light)
    rect(c, -120, -20, 240, 20, '#9A8E80')
    rect(c, -150, 0, 300, 18, '#8A7E70')
    c.restore()


def mailbox(c, x, y, s=1.0, lid=0.0, night=False):
    """A mailbox on a post; (x, y) is the foot of the post; lid 0 shut .. 1 open."""
    rect(c, x - 11 * s, y - 330 * s, 22 * s, 330 * s, '#6B4A2E' if not night else '#3A2A1E')
    col = '#3E5A7A' if not night else '#2A3A4E'
    rrect(c, x - 120 * s, y - 460 * s, 240 * s, 130 * s, 50 * s, col)
    rect(c, x - 120 * s, y - 400 * s, 240 * s, 70 * s, col)
    rect(c, x + 120 * s - 14 * s, y - 470 * s, 10 * s, 60 * s, '#C8343A')
    rect(c, x + 120 * s - 14 * s, y - 470 * s, 40 * s, 22 * s, '#C8343A')
    if lid > 0:
        rect(c, x - 112 * s, y - 452 * s, 50 * s * lid, 114 * s, '#0E1218')
    rect(c, x - 120 * s, y - 460 * s, 14 * s, 130 * s, dk(col, 0.8))


def cash(c, x, y, w=150, h=70, rot=0.0):
    c.save()
    c.translate(x, y)
    c.rotate(rot)
    for k in range(3):
        rect(c, -w / 2 + k * 4, -h / 2 - k * 8, w, h, '#7FB37A' if k % 2 == 0 else '#6EA36A')
    rect(c, -w / 2 + 8, -h / 2 - 16 + 6, w - 16, h - 12, '#5E935A', sw=3)
    text(c, '$', 8, 14 - 16, h * 0.55, '#3E6E3A', tf='serifb')
    c.restore()


def leaderboard(c, x, y, w, h, grow=1.0):
    rect(c, x + 8, y + 12, w, h, '#000000', 0.3, blur=10)
    rect(c, x, y, w, h, '#F4F4F0')
    rect(c, x, y, w, 90, '#C8343A')
    text(c, 'TOP CALLERS', x + w / 2, y + 62, 48, '#FFFFFF')
    rows = (('TYLER', 41, '#E8B030'), ('JAKE', 23, '#9AA4B0'), ('DEV', 19, '#9AA4B0'), ('MO', 12, '#9AA4B0'))
    for k, (n, v, col) in enumerate(rows):
        yy = y + 150 + k * 90
        text(c, f'{k + 1}. {n}', x + 40, yy + 16, 40, '#2A2C32', tf='bold', align='left')
        bw = (w - 400) * v / 41 * clamp(grow * 1.2 - k * 0.1)
        rrect(c, x + 300, yy - 18, max(bw, 1), 44, 10, col)
        if k == 0 and grow > 0.8:
            star = [(x + 320 + bw + 26 * math.cos(math.pi / 2 + 2 * math.pi * i / 10) * (1 if i % 2 == 0 else 0.45),
                     yy + 4 - 26 * math.sin(math.pi / 2 + 2 * math.pi * i / 10) * (1 if i % 2 == 0 else 0.45))
                    for i in range(10)]
            poly(c, star, '#E8B030')


def rose_room(c, night=True, blur=0):
    def draw():
        room(c, ROSE_WALL if night else ('#C9B89A', '#A8957A'), ROSE_FLOOR, floor_y=1500)
        for k in range(14):
            line(c, k * 80, 200, k * 80, 1490, dk(ROSE_WALL[0], 0.94) if night else '#BBA98A', 4)
        window(c, 700, 420, 280, 400, sky=('#141C30', '#24304E') if night else ('#F6E4C4', '#E8C08C'),
               frame='#3A2A24', rays=0.0 if night else 0.6)
        for sx in (-1, 1):
            rect(c, 840 + sx * 175 - 30, 400, 60, 460, '#7A3A44')
        rect(c, 120, 560, 150, 180, '#6B4A2E')
        rect(c, 132, 572, 126, 156, '#C9B48A')
    if blur:
        with blurred(c, blur):
            draw()
    else:
        draw()


def floor_lamp(c, x, y, on=1.0):
    line(c, x, y, x, y - 700, '#2A2420', 8)
    rect(c, x - 50, y - 10, 100, 12, '#2A2420')
    poly(c, [(x - 70, y - 700), (x - 40, y - 800), (x + 40, y - 800), (x + 70, y - 700)], '#E8D2A0')
    if on > 0:
        glow(c, x, y - 740, 320, '#FFD9A0', 0.35 * on)
        cone(c, x, y - 700, 140, 620, 690, '#FFD9A0', 0.16 * on)


def side_table(c, x, y, col='#5A3E2A'):
    """A round side table, its top at y."""
    oval(c, x, y, 110, 22, lt(col, 0.1))
    rect(c, x - 10, y, 20, 220, dk(col, 0.8))
    oval(c, x, y + 220, 60, 12, dk(col, 0.7))


def rose_chair(c, t, x, expr, talking=False, phone=True, look=0.0, arm_r=6):
    """Rose in her armchair at night with the receiver at her ear."""
    armchair(c, 520, 1720, '#7A4A3A', 380)
    spec = (100, -128) if phone else 6
    p = person(c, 520, 1720, 1.05, ROSE, sit=True, arms=(spec, arm_r), expr=expr + ('_talk' if talking else ''),
               look=look, t=t, seed=4)
    armchair_front(c, 520, 1720, '#7A4A3A', 380)
    if phone:
        handset(c, p, 1.05, -1)
        q = skia.Path()
        q.moveTo(p['hand_l'][0] - 10, p['hand_l'][1] + 70)
        q.cubicTo(p['hand_l'][0] - 60, p['hand_l'][1] + 260, 920, 1500, 900, 1380)
        c.drawPath(q, P('#2A2A30', sw=4))
    return p


# ---------------------------------------------------------------- scenes
def door1(c, t, x):
    room(c, ('#8E9488', '#6A7066'), ('#4A4C48', '#2E302C'), floor_y=1560)
    fl = 0.5 if int(t * 9) % 7 == 3 else 1.0
    rect(c, 300, 230, 480, 20, '#F4F8F0', fl)
    glow(c, 540, 240, 420, '#E8F4E8', 0.28 * fl)
    rect(c, 546, 746, 288, 822, '#3A3E3A')
    rect(c, 560, 760, 260, 800, '#7A8288')
    grect(c, 600, 820, 180, 260, ['#D9E2E6', '#AAB6BC'])
    rect(c, 600, 820, 180, 260, '#5A6268', sw=6)
    rrect(c, 615, 1120, 150, 46, 6, '#B8964A')
    rrect(c, 621, 1126, 138, 34, 4, '#D9BC72')
    circ(c, 790, 1220, 12, '#C9C9C0')
    k = ease(clamp((t - 0.1) / 1.9))
    p = person(c, 100 + 220 * k, 1700, 1.0, TYLER, walk=t * 8 if k < 1 else None, arms=(6, 6), expr='neutral',
               look=0.6, t=t)
    hx, hy = p['hand_r']
    rrect(c, hx - 18, hy - 52, 40, 56, 6, '#F2F0EA')
    rect(c, hx - 18, hy - 36, 40, 16, '#8A5A3A')


def door1_cam(t, x):
    return keys(t, [(0, 1.0, 540, 960, 540, 960), (x.T[1] - 0.1, 1.0, 540, 960, 540, 960),
                    (x.T[1] + 0.6, 2.4, 690, 1143, 540, 1060), (x.dur, 2.5, 690, 1143, 540, 1060)])


def floor_(c, t, x):
    office_bg(c)
    with blurred(c, 4):
        caller_row(c, 1110, 0.5, [80 + k * 184 for k in range(6)], seed=1, t=t, led_from=x.T[1])
    with blurred(c, 1.5):
        caller_row(c, 1380, 0.7, [120 + k * 210 for k in range(5)], seed=3, t=t, led_from=x.T[1] + 0.1)
    caller_row(c, 1720, 0.95, [130 + k * 272 for k in range(4)], seed=5, t=t, led_from=x.T[1] + 0.2)


def script(c, t, x):
    grect(c, -300, -300, W + 600, H + 600, ['#4A3A2E', '#2A2018'])
    c.save()
    c.rotate(-4, 540, 1250)
    rect(c, 160, 830, 780, 960, '#000000', 0.4, blur=18)
    rect(c, 140, 810, 780, 960, '#F6F4EE')
    rect(c, 140, 810, 780, 130, '#2A2C32')
    text(c, 'CALL SCRIPT', 530, 900, 64, '#F6F4EE')
    rows = ['1. "Grandma, it\'s me."', '2. "I\'m in trouble."', '3. "Please don\'t tell Mom."', '4. Car crash. Jail.',
            '5. Bail money. TODAY.', '6. Never use a real name.']
    for k, r in enumerate(rows):
        text(c, r, 200, 1030 + k * 100, 40, '#2A2C32', tf='mono', align='left')
    circ(c, 780, 1620, 90, '#8A5A3A', 0.28, sw=14)
    c.restore()


def pitch_desk(c, t, x, expr, s=1.35, tx=470, ty=2010, lead_hi=-1):
    office_bg(c, blur=7)
    with blurred(c, 7):
        caller_row(c, 1600, 0.8, [120, 360, 840], seed=2, t=t)
    p = person(c, tx, ty, s, TYLER, arms=(4, (20, -150)), expr=expr, t=t, seed=1)
    headset(c, p, s)
    hx, hy = p['hand_r']
    c.save()
    c.translate(hx + 70, hy - 20)
    c.rotate(8)
    rect(c, -86, -110, 172, 220, '#F6F4EE')
    rect(c, -86, -110, 172, 32, '#2A2C32')
    for k in range(5):
        line(c, -66, -50 + k * 30, 60 - (30 if k % 2 else 0), -50 + k * 30, '#9A9890', 5)
    c.restore()
    circ(c, hx, hy, HAND_R * s, TYLER['skin'])

    def leads(c2, x0, y0, w, h):
        text(c2, 'LEADS', x0 + 20, y0 + 44, 30, '#7FB3FF', align='left')
        names = [('Margaret H.', 81), ('Walter P.', 77), ('Dolores K.', 84), ('Frank R.', 79), ('Edith M.', 88)]
        for k, (n, a) in enumerate(names):
            yy = y0 + 90 + k * 44
            if k == lead_hi:
                rect(c2, x0 + 10, yy - 32, w - 20, 42, '#2E5A9A')
            text(c2, n, x0 + 20, yy, 26, '#DDE6F4', tf='reg', align='left')
            text(c2, str(a), x0 + w - 20, yy, 26, '#DDE6F4', tf='reg', align='right')
    monitor(c, 880, 1150, 330, 330, screen=leads, glow_a=0.12)
    desk(c, 540, 1740, 1300, 200, top='#5E646E', legs=False)
    return p


def pitch(c, t, x):
    speaking = any(x.T[i] - 0.05 < t < x.E[i] for i in range(3))
    pitch_desk(c, t, x, 'worried_talk' if speaking else 'smug', lead_hi=2)


def story(c, t, x):
    speaking = any(x.T[i] - 0.05 < t < x.E[i] for i in range(4))
    pitch_desk(c, t, x, 'worried_talk' if speaking else 'smug', ty=2160, lead_hi=2)
    rect(c, -300, -300, W + 600, 1400, '#000000', 0.25 * ramp(t, x.T[1] - 0.2, 0.3))
    for k in range(3):
        u = eout(ramp(t, x.T[k + 1] - 0.05, 0.25))         # "A car crash." "A night in jail." "Bail money, sent today."
        if u <= 0:
            continue
        cx, cy = 200 + k * 340, 1060
        c.save()
        c.translate(cx, cy)
        c.rotate((k - 1) * 4)
        c.scale(u, u)
        rrect(c, -138, -138, 290, 290, 22, '#000000', 0.35, blur=12)
        rrect(c, -145, -145, 290, 290, 22, '#F6F2E6')
        if k == 0:
            car_side(c, -10, 60, 0.42, '#7A8C99')
            starburst(c, 80, -10, 50, '#F2C230')
            line(c, 120, -110, 120, 60, '#6A6E76', 14)
        elif k == 1:
            rect(c, -110, -110, 220, 220, '#4A4E58')
            person(c, 0, 110, 0.3, TYLER, arms=(4, 4), expr='sad', t=t, blink=False)
            for b in range(5):
                rect(c, -100 + b * 50, -110, 12, 220, '#2A2C32')
            rect(c, -110, -110, 220, 14, '#2A2C32')
        else:
            cash(c, -20, 30, 160, 76, -6)
            cash(c, 20, -30, 160, 76, 8)
            text(c, 'TODAY', 0, 108, 36, '#C8343A')
        c.restore()


def starburst(c, x, y, r, col='#F2C230', a=1.0, n=12):
    pts = []
    for k in range(2 * n):
        an = math.pi * k / n
        rr = r if k % 2 == 0 else r * 0.6
        pts.append((x + rr * math.cos(an), y + rr * math.sin(an)))
    poly(c, pts, col, a)


def top(c, t, x):
    office_bg(c)
    leaderboard(c, 120, 330, 840, 520, grow=ramp(t, x.T[0], 0.8))
    p = person(c, 540, 1860, 1.0, TYLER, arms=((15, -80), (15, -80)), expr='smug', look=0.2, t=t)
    headset(c, p, 1.0)


def tally(c, t, x):
    office_bg(c)
    n = int(130 * clamp((t - x.T[0]) / 1.5))            # "Three hundred grandparents"
    rng = random.Random(3)
    cols = ['#F6E27A', '#F4B8C8', '#BFE0F4', '#C9EAA8']
    for i in range(n):
        gx, gy = i % 13, i // 13
        px, py = 70 + gx * 72 + rng.uniform(-6, 6), 330 + gy * 70 + rng.uniform(-6, 6)
        c.save()
        c.translate(px, py)
        c.rotate(rng.uniform(-8, 8))
        rect(c, -30, -28, 60, 56, cols[i % 4])
        line(c, -18, -6, 16, -6, '#8A8478', 3)
        line(c, -18, 8, 8, 8, '#8A8478', 3)
        c.restore()
    cnt = int(300 * clamp((t - x.T[0]) / 1.5))
    if cnt:
        circ(c, 900, 1140, 110, '#C8343A')
        text(c, str(cnt), 900, 1166, 76, '#FFFFFF')
    months = ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC']
    m = int(24 * clamp((t - x.T[1]) / 0.9))             # "in two years."
    calendar(c, 180, 1050, 0.8, months[m % 12], str(1 + m % 28), a=ramp(t, x.T[1] - 0.2, 0.2))
    bored = t > x.T[2] - 0.1                            # "He never felt a thing."
    p = person(c, 540, 1820, 1.1, TYLER, sit=True, arms=((160, -100), (160, -100)) if bored else (6, 6),
               expr='neutral', look=0.0, t=t)
    headset(c, p, 1.1)
    desk(c, 540, 1820 - 330, 1100, 200, top='#5E646E', legs=False)
    if bored:
        poly(c, [(720, 1490), (760, 1380), (850, 1380), (880, 1490)], '#E8503A')
        text(c, 'CHIPS', 800, 1450, 26, '#FFFFFF')


def night_(c, t, x):
    office_bg(c, night=True)
    rect(c, 70, 330, 940, 560, '#0A0E18')
    rng = random.Random(8)
    for k in range(14):
        bx, bw, bh = 70 + k * 68, 60, 160 + rng.random() * 300
        rect(c, bx, 890 - bh, bw, bh, '#161C2A')
        for wy in range(int(bh / 40)):
            for wx in range(3):
                if rng.random() < 0.35:
                    rect(c, bx + 8 + wx * 18, 890 - bh + 14 + wy * 40, 10, 14, '#F2C860', 0.8)
    for k in range(4):
        line(c, 70 + k * 313, 330, 70 + k * 313, 890, '#1E2532', 10)
    caller_row(c, 1560, 0.8, [150, 380, 840], seed=6, t=t, empty=True, night=True)
    p = person(c, 600, 1820, 1.0, TYLER, sit=True, arms=(6, (20, -110)), expr='neutral', look=0.3, t=t)
    headset(c, p, 1.0)
    desk(c, 600, 1820 - 300, 520, 200, top='#2A2E36', legs=False)
    monitor(c, 470, 1300, 200, 150, screen=lambda c2, x0, y0, w, h: grect(c2, x0, y0, w, h, ['#3A6EC8', '#1E3A7A']),
            glow_a=0.35)
    desk_phone(c, 720, 1520, 0.9)
    glow(c, 540, 1340, 420, '#6EA8FF', 0.18)


def rose(c, t, x):
    rose_room(c)
    floor_lamp(c, 180, 1500)
    side_table(c, 870, 1300)
    photo_frame(c, 830, 1210, 110, 140, t, rot=-4)
    rrect(c, 880, 1254, 80, 44, 10, '#2A2A30')
    picked = t > x.T[0] + 0.15                          # "an old voice answered."
    expr = 'worried' if t > x.T[1] - 0.1 else 'neutral'
    talking = any(x.T[i] - 0.05 < t < x.E[i] for i in (2, 3)) or (picked and t < x.T[0] + 0.9)
    rose_chair(c, t, x, 'shock' if x.T[2] < t < x.T[2] + 0.5 else expr, talking=talking, phone=picked, look=0.2)
    if not picked:
        rrect(c, 868, 1250, 30, 50, 12, '#2A2A30')


def dim_board(c):
    leaderboard(c, 120, 330, 840, 520)
    rect(c, 100, 310, 880, 560, '#0E1218', 0.55)


def froze(c, t, x):
    office_bg(c, night=True)
    dim_board(c)
    glow(c, 640, 1300, 520, '#6EA8FF', 0.2)
    p = person(c, 380, 2000, 1.35, TYLER, arms=(4, 4), expr='shock', look=0.4, t=t, blink=False)
    headset(c, p, 1.35)
    desk(c, 540, 1660, 1300, 260, top='#2A2E36', legs=False)
    photo_frame(c, 830, 1520, 240, 290, t, rot=-3)
    monitor(c, 1000, 1180, 300, 260, screen=lambda c2, x0, y0, w, h: grect(c2, x0, y0, w, h, ['#3A6EC8', '#1E3A7A']),
            glow_a=0.2)


def froze_cam(t, x):
    return keys(t, [(0, 1.0, 540, 1150, 540, 1150), (x.T[0] + 1.0, 1.15, 380, 1200, 500, 1180),
                    (x.T[1] - 0.15, 1.17, 380, 1200, 500, 1180), (x.T[1] + 0.55, 2.1, 830, 1510, 540, 1200),
                    (x.dur, 2.2, 830, 1510, 540, 1200)])


def send(c, t, x):
    rose_room(c)
    floor_lamp(c, 180, 1500)
    side_table(c, 870, 1300)
    rrect(c, 880, 1254, 80, 44, 10, '#2A2A30')
    reach = ramp(t, x.T[1] - 0.1, 0.4)                  # "I'll send it right now."
    talking = any(x.T[i] - 0.05 < t < x.E[i] for i in range(2))
    p = rose_chair(c, t, x, 'smile', talking=talking, arm_r=(6 + 40 * reach, -40 * reach))
    if reach > 0.5:
        hx, hy = p['hand_r']
        rrect(c, hx - 40, hy - 50, 120, 90, 14, '#6E3A2E')
        q = skia.Path()
        q.addArc(R(hx - 10, hy - 90, 60, 70), 180, 180)
        c.drawPath(q, P('#4A2620', sw=8))
        circ(c, hx, hy, HAND_R * 1.05, ROSE['skin'])
    else:
        rrect(c, 820, 1210, 120, 90, 14, '#6E3A2E')


def hangup(c, t, x):
    if t >= x.T[1] - 0.1:
        grect(c, -300, -300, W + 600, H + 600, ['#10141C', '#06080C'])

        def done(c2, x0, y0, w, h):
            grect(c2, x0, y0, w, h, ['#16263E', '#0C1424'])
            text(c2, 'TRANSFER RECEIVED', x0 + w / 2, y0 + 150, 52, '#9FD08A')
            circ(c2, x0 + w / 2, y0 + 330, 90, '#3E9A4E')
            line(c2, x0 + w / 2 - 44, y0 + 330, x0 + w / 2 - 10, y0 + 366, '#FFFFFF', 18)
            line(c2, x0 + w / 2 - 10, y0 + 366, x0 + w / 2 + 50, y0 + 290, '#FFFFFF', 18)
            text(c2, '$40,000.00', x0 + w / 2, y0 + 560, 96, '#FFFFFF')
        monitor(c, 540, 760, 900, 700, screen=done, glow_col='#9FD08A', glow_a=0.12)
        rect(c, -300, -300, W + 600, H + 600, '#000000', 1 - ramp(t, x.T[1] - 0.1, 0.15))
        return
    office_bg(c, night=True)
    dim_board(c)
    glow(c, 640, 1300, 520, '#6EA8FF', 0.2)
    off = ease(clamp((t - x.T[0] + 0.05) / 0.3))        # "He hung up." (click at +0.05)
    p = person(c, 380, 2000, 1.35, TYLER, arms=(4, 4 + 60 * (1 - off)) if off < 1 else (4, 4),
               expr='shock' if off < 1 else 'sad', look=0.4, t=t, blink=False)
    if off <= 0:
        headset(c, p, 1.35)
    desk(c, 540, 1660, 1300, 260, top='#2A2E36', legs=False)
    if off > 0:
        hx, hy = p['head']
        fx, fy = hx + (700 - hx) * off, hy + (1640 - hy) * off
        c.save()
        c.translate(fx, fy)
        c.rotate(60 * off)
        q = skia.Path()
        q.addArc(R(-90, -90, 180, 180), 192, 156)
        c.drawPath(q, P('#26262C', sw=12))
        for sx in (-1, 1):
            rrect(c, sx * 96 - 16, -30, 32, 60, 12, '#26262C')
        c.restore()
    photo_frame(c, 830, 1520, 240, 290, t, rot=-3)


def balance(c, t, x):
    grect(c, -300, -300, W + 600, H + 600, ['#5A4636', '#2E241C'])
    c.save()
    c.rotate(-2, 540, 1220)
    rect(c, 100, 770, 900, 960, '#000000', 0.4, blur=18)
    rect(c, 80, 750, 900, 960, '#2E4A6E')
    for px in (96, 538):
        rect(c, px, 766, 426, 928, '#F4F1E6')
    grect(c, 480, 766, 42, 928, [('#000000', 0.0), ('#000000', 0.12)], horiz=True)
    text(c, 'SAVINGS', 309, 850, 44, '#2E4A6E', tf='serifb')
    text(c, 'ROSE M. ALLEN', 309, 910, 28, '#5A5A62', tf='reg')
    text(c, 'Tyler\'s college', 309, 1120, 44, '#B8473A', tf='serifi')
    q = skia.Path()
    q.moveTo(230, 1150)
    q.quadTo(310, 1180, 390, 1146)
    c.drawPath(q, P('#B8473A', sw=4))
    text(c, 'IN', 600, 830, 26, '#5A5A62')
    text(c, 'OUT', 740, 830, 26, '#5A5A62')
    text(c, 'BALANCE', 890, 830, 26, '#5A5A62')
    line(c, 556, 850, 960, 850, '#C9C3B4', 3)
    bal = 38800
    for k in range(9):
        yy = 900 + k * 56
        bal += 150
        text(c, '150.00', 600, yy, 26, '#2A2C32', tf='mono')
        text(c, f'{bal:,}.00', 890, yy, 26, '#2A2C32', tf='mono')
    out = ramp(t, x.T[0] + 0.5, 0.3)                    # "...forty thousand dollars"
    if out > 0:
        yy = 900 + 9 * 56
        text(c, '40,000.00', 740, yy, 26, '#2A2C32', out, tf='mono')
    gone = t - x.T[1]                                   # "was gone."
    if gone > 0:
        u = eout(clamp(gone / 0.15))
        c.save()
        c.translate(890, 900 + 9 * 56 + 60)
        c.rotate(-8)
        c.scale(1.6 - 0.6 * u, 1.6 - 0.6 * u)
        rrect(c, -110, -50, 220, 80, 10, '#C8343A', clamp(gone / 0.08), sw=6)
        text(c, '0.00', 0, 12, 52, '#C8343A', clamp(gone / 0.08), tf='mono')
        c.restore()
    c.restore()


def savings(c, t, x):
    room(c, ('#C9B89A', '#A8957A'), ('#7A6450', '#5A4838'), floor_y=1520)
    window(c, 640, 420, 340, 420, sky=('#F8EAD0', '#F0CC98'), frame='#5A4636', rays=0.8)
    rect(c, 120, 520, 360, 40, '#6B4A2E')
    for k in range(3):
        circ(c, 180 + k * 110, 500, 36, ['#C8343A', '#E8D2A0', '#4E7A9A'][k])
    p = person(c, 480, 1720, 1.1, ROSE, sit=True, arms=BOOK_ARMS, expr='sad', look=0.0, t=t)

    def label(c2):
        rect(c2, -40, 0, 80, 60, '#F6F2E6')
        text(c2, "Tyler's", 0, 24, 18, '#B8473A', tf='serifi')
        text(c2, 'college', 0, 48, 18, '#B8473A', tf='serifi')
    desk(c, 540, 1720 - 300 * 1.1, 1000, 200, top='#8A6244')
    held_book(c, p, 1.1, '#2E4A6E', kind='closed', title=('SAVINGS',), art=label, tcol='#F2C230')
    rrect(c, 780, 1300, 80, 76, 12, '#F4F0E6')
    oval(c, 820, 1300, 40, 10, '#8A5A3A')


def drive(c, t, x):
    grect(c, -300, -300, W + 600, 1500, ['#F4C890', '#F8E6C4'])
    circ(c, 860, 520, 70, '#FFF2C8', 0.9)
    for k, (tx_, ty_) in enumerate(((80, 1140), (1010, 1160))):
        circ(c, tx_, ty_ - 200, 130, '#6E8A4E')
        rect(c, tx_ - 14, ty_ - 120, 28, 140, '#5A3E2A')
    house_front(c, 700, 1280, 0.9)
    rect(c, -300, 1280, W + 600, 140, '#7A9A5A')
    rect(c, -300, 1420, W + 600, 300, '#4A4C52')
    for k in range(6):
        rect(c, k * 220 - 40, 1560, 120, 12, '#E8E2D0')
    rect(c, -300, 1720, W + 600, 400, '#7A9A5A')
    mailbox(c, 950, 1420, 0.7)
    arrive = ease(clamp((t - 0.2) / (x.T[1] + 1.0)))    # "...he drove to her house."
    car_side(c, -300 + 760 * arrive, 1640, 1.0, '#4E6E9A', t=t, moving=1.0 if arrive < 1 else 0.0)


def hug(c, t, x):
    grect(c, -300, -300, W + 600, H + 600, ['#E3CF9E', '#C9B07E'])
    for k in range(20):
        line(c, -300, 260 + k * 70, W + 300, 260 + k * 70, '#C9B585', 4)
    rect(c, 300, 620, 480, 1060, '#2A1E18')
    grect(c, 320, 640, 440, 1040, ['#FFE2A8', '#E8B070'])
    rect(c, 320, 640, 70, 1040, '#7A3A2E')
    circ(c, 860, 760, 16, '#FFE9B8')
    glow(c, 860, 760, 200, '#FFD9A0', 0.35)
    rect(c, -300, 1680, W + 600, 300, '#8A7A68')
    cry = t > x.T[1] - 0.1                              # "and cried."
    talking = any(x.T[i] - 0.05 < t < x.E[i] for i in (2, 3))
    person(c, 470, 1700, 0.92, ROSE, arms=(4, 4), expr=('cry' if cry else 'smile') + ('_talk' if talking else ''),
                look=0.5, t=t, seed=4)
    person(c, 615, 1700, 1.05, TYLER, back=True, arms=(10, 10), t=t, seed=2)   # he stands stiff: he can't hug back
    q = skia.Path()                                     # her arm round his back
    q.moveTo(530, 1268)
    q.quadTo(575, 1300, 640, 1296)
    c.drawPath(q, P(ROSE['top'], sw=ARM_W * 0.92))
    circ(c, 644, 1294, HAND_R * 0.92, ROSE['skin'])


def quit_(c, t, x):
    if t < x.T[1] - 0.1:                                # "He couldn't tell her."
        grect(c, -300, -300, W + 600, H + 600, ['#E3CF9E', '#C9B07E'])
        grect(c, 300, 300, 600, 1500, ['#FFE2A8', '#E8B070'])
        p = person(c, 600, 2050, 1.5, TYLER, arms=(4, 4), expr='sad', look=-0.2, t=t, seed=2)
        person(c, 330, 2250, 1.4, ROSE, back=True, arms=(4, 4), t=t)
        return
    office_bg(c)
    leaderboard(c, 120, 330, 840, 520)
    u = t - x.T[1]                                      # "So he quit,"
    p = person(c, 420, 1800, 1.0, TYLER, arms=(4, 70), expr='sad', look=0.6, t=t)
    rect(c, 640, 1500, 200, 300, '#5A5E66')
    rect(c, 630, 1490, 220, 26, '#4A4E56')
    fall = ease(clamp((u - 0.15) / 0.35))
    hx, hy = p['hand_r']
    fx, fy = hx + (740 - hx) * fall, hy + (1520 - hy) * fall
    if fall < 1:
        q = skia.Path()
        q.addArc(R(fx - 60, fy - 60, 120, 120), 192, 156)
        c.drawPath(q, P('#26262C', sw=10))
    rect(c, -300, -300, W + 600, H + 600, '#000000', 1 - ramp(t, x.T[1] - 0.1, 0.15))


def jobs(c, t, x):
    c.save()
    c.clipRect(R(0, 0, 536, H))
    grect(c, -300, -300, 900, H + 600, ['#C9C2B0', '#9A917F'])
    rect(c, -300, 1300, 900, 700, '#6A645A')
    rect(c, 40, 1180, 460, 140, '#3A3C42')
    for k in range(3):
        circ(c, 130 + k * 140, 1190, 42, '#7A4A2A')
    p = person(c, 270, 1840, 1.0, dict(TYLER, top='#F2F2EE', suit=None, apron='#E8E4D8'), arms=(4, (40, -20)),
               expr='neutral', t=t)
    rect(c, 270 - 60, p['head'][1] - 130, 120, 60, '#F6F6F2')
    hx, hy = p['hand_r']
    line(c, hx, hy, hx + 80, hy - 60, '#7A7E86', 8)
    c.restore()
    c.save()
    c.clipRect(R(544, 0, 536, H))
    grect(c, 500, -300, 900, H + 600, ['#2A2E3A', '#161A22'])
    for k in range(3):
        rect(c, 600 + k * 160, 900, 120, 420, '#3A3E4A')
    rect(c, 500, 1300, 900, 700, '#22252C')
    p = person(c, 810, 1840, 1.0, dict(TYLER, top='#F28A2A', suit=None), arms=((20, -150), (20, -150)),
               expr='neutral', t=t, seed=3)
    for yy in (p['head'][1] + 170, p['head'][1] + 230):
        line(c, 810 - 66, yy, 810 + 66, yy, '#E8F0F0', 10)
    hx = (p['hand_l'][0] + p['hand_r'][0]) / 2
    hy = p['hand_l'][1]
    rect(c, hx - 110, hy - 40, 220, 150, '#B8864E')
    line(c, hx - 110, hy + 10, hx + 110, hy + 10, '#8A5E30', 6)
    c.restore()
    rect(c, 536, 0, 8, H, '#F4F0E6')


def mailbox_(c, t, x):
    if t >= x.T[3] - 0.1:                               # "From the bank."
        grect(c, -300, -300, W + 600, H + 600, ['#1A2030', '#0C1018'])
        envelope(c, 540, 1180, 760, 460, rot=-4)
        rect(c, -300, -300, W + 600, H + 600, '#000000', 1 - ramp(t, x.T[3] - 0.1, 0.15))
        return
    seas = clamp((t - x.T[0]) / (x.T[1] - x.T[0]))      # "...and every month for three years,"
    grect(c, -300, -300, W + 600, 1400, ['#0C1220', '#1E2840'])
    house_front(c, 380, 1300, 0.85, night=True, porch_light=1.0)
    rect(c, -300, 1300, W + 600, 700, '#1E2A22')
    rect(c, -300, 1300, W + 600, 30, '#2A3A2E')
    rng = random.Random(5)
    phase = int(seas * 4) % 4 if 0 < seas < 1 else -1
    if phase >= 0:
        col = ['#E8873A', '#FFFFFF', '#F4B8C8', '#F2E27A'][phase]
        for k in range(60):
            px = rng.random() * W
            py = (rng.random() * 1700 + t * (160 if phase != 3 else 40)) % 1700 + 200
            circ(c, px, py, 7 if phase != 1 else 5, col, 0.85)
    m = int(35 * seas)
    calendar(c, 900, 360, 0.75, 'MONTH', f'{m + 1}', a=ramp(t, x.T[0], 0.15))
    lid = ramp(t, x.T[1] + 0.3, 0.2) * (1 - ramp(t, x.T[2] + 0.6, 0.12))
    slip = ease(clamp((t - x.T[1] - 0.5) / 1.0))        # "slipped an envelope of cash"
    p = person(c, 560, 1760, 1.0, TYLER_HOOD, arms=(4, (60 + 20 * slip, 70)), expr='neutral', look=0.7, t=t)
    mailbox(c, 840, 1780, 1.0, lid=lid, night=True)
    if slip < 1:
        hx, hy = p['hand_r']
        envelope(c, hx + 40 + 30 * slip, hy - 10, 150, 90, rot=-10, label='', a=1.0)


def photo(c, t, x):
    room(c, ('#E8DCC8', '#C9B89E'), ('#8A7460', '#6A5848'), floor_y=1500)
    window(c, 600, 380, 380, 520, sky=('#F6EEDC', '#E4EEF4'), frame='#8A7460', rays=0.6)
    for k in range(18):
        circ(c, 620 + (k * 71) % 340, 400 + (k * 53) % 480, 16, '#F4B8C8', 0.85)
    rect(c, 160, 1240, 760, 30, '#6B4A2E')
    rect(c, 190, 1270, 700, 250, '#5A3E26')
    c.save()
    c.translate(420, 1030)
    rect(c, -144, -186, 300, 380, '#000000', 0.3, blur=10)
    rect(c, -150, -190, 300, 380, '#3A2A1E')
    c.save()
    c.clipRect(R(-130, -170, 260, 340))
    grect(c, -130, -170, 260, 340, ['#DCE6EE', '#B8C8D6'])
    person(c, 0, 560, 1.1, ROSE, arms=(4, 4), expr='smile', t=t, blink=False)
    c.restore()
    c.restore()
    for k, col in enumerate(('#E85A6A', '#F2C230', '#E87A9A', '#F4F0E6')):
        line(c, 740 + k * 22, 1240, 720 + k * 30, 1080 - (k % 2) * 30, '#4E7A3A', 6)
        oval(c, 720 + k * 30, 1070 - (k % 2) * 30, 22, 30, col)
    rrect(c, 680, 1150, 120, 90, 20, '#C9DCE6', 0.8)
    rect(c, 860, 1160, 40, 80, '#F6F2E6')
    oval(c, 880, 1146 + 2 * math.sin(t * 9), 7, 14, '#FFC060')
    glow(c, 880, 1146, 90, '#FFD9A0', 0.4)


def drawer(c, t, x):
    if t >= x.T[2] - 0.1:                               # "Unopened."
        grect(c, -300, -300, W + 600, H + 600, ['#3A2A1E', '#1E140E'])
        for k in range(7):
            envelope(c, 540 + (k - 3) * 36, 900 + k * 95, 760, 440, rot=(k - 3) * 2.5, back=True,
                     label='From the bank' if k == 6 else '')
        rect(c, -300, -300, W + 600, H + 600, '#000000', 1 - ramp(t, x.T[2] - 0.1, 0.15))
        return
    if t >= x.T[1] - 0.1:                               # "Tyler found every envelope."
        grect(c, -300, -300, W + 600, H + 600, ['#4A3424', '#2A1C12'])
        rect(c, 60, 620, 960, 1100, '#2A1C12')
        rng = random.Random(2)
        for k in range(28):
            envelope(c, 160 + (k % 4) * 255 + rng.uniform(-14, 14), 760 + (k // 4) * 140 + rng.uniform(-10, 10),
                     240, 150, rot=rng.uniform(-6, 6), label='From the bank')
        rect(c, 40, 600, 1000, 30, '#5A3E26')
        rect(c, -300, -300, W + 600, H + 600, '#000000', 1 - ramp(t, x.T[1] - 0.1, 0.15))
        return
    room(c, ('#7A6A7A', '#54465A'), ('#5A4434', '#3A2C22'), floor_y=1500)
    rect(c, -100, 1100, 520, 420, '#E8E2EE')
    rect(c, -100, 1080, 520, 40, '#C9C2D6')
    rect(c, -100, 700, 60, 820, '#5A3E2A')
    oval(c, 700, 1000, 80, 20, '#E8D2A0')
    line(c, 700, 1000, 700, 1180, '#3A2A1E', 8)
    poly(c, [(630, 1000), (660, 900), (740, 900), (770, 1000)], '#E8D2A0')
    glow(c, 700, 960, 220, '#FFD9A0', 0.3)
    rect(c, 560, 1180, 300, 330, '#6B4A2E')
    rect(c, 550, 1170, 320, 20, '#7A5636')
    op = ease(clamp((t - x.T[0] - 0.4) / 0.6))          # "In her nightstand,"
    rect(c, 580, 1210 + 50 * op, 260, 120, '#5A3E26')
    circ(c, 710, 1270 + 50 * op, 10, '#D9B45A')
    if op > 0:
        rect(c, 584, 1210, 252, 50 * op, '#2A1C12')
        for k in range(5):
            rect(c, 596 + k * 46, 1214, 40, 40 * op, '#F2ECDD')
    person(c, 300, 1660, 1.05, TYLER_HOOD, sit=True, arms=(4, (50 + 20 * op, 20)), expr='sad', look=0.6, t=t)


def note_(c, t, x):
    grect(c, -300, -300, W + 600, H + 600, ['#3A2A1E', '#1E140E'])
    glow(c, 540, 1100, 700, '#FFD9A0', 0.18)
    for k in range(5):
        envelope(c, 200 + k * 170, 1700 + (k % 2) * 40, 300, 180, rot=(k - 2) * 7, back=True, label='')
    slide = eout(clamp((t - x.T[0]) / 0.6))             # "And a note."
    lines = [("I knew it was you,", x.T[1]), ("sweetheart.", x.T[1] + 0.9), ("I paid anyway.", x.T[2])]
    c.save()
    c.translate(0, 300 * (1 - slide))
    c.rotate(-3, 540, 1100)
    rect(c, 170, 780, 760, 640, '#000000', 0.4, blur=16)
    rect(c, 150, 760, 760, 640, '#F8F2E2')
    for k in range(8):
        line(c, 190, 900 + k * 64, 870, 900 + k * 64, '#E2D6BE', 2)
    for k, (ln, t0) in enumerate(lines):
        words = ln.split()
        n = int(len(words) * clamp((t - t0) / (0.9 if k < 2 else 0.8) + 1 / len(words)))
        if t >= t0 and n:
            text(c, ' '.join(words[:n]), 210, 950 + k * 128 + (40 if k == 2 else 0), 58, '#2A3A6A', tf='serifi',
                 align='left')
    if t > x.T[2] + 1.0:
        text(c, '- Grandma', 860, 1330, 46, '#2A3A6A', ramp(t, x.T[2] + 1.0, 0.4), tf='serifi', align='right')
    c.restore()


SCENES = {
    'door1': dict(draw=door1, cam=door1_cam, cap_y=760),
    'floor': dict(draw=floor_, cam=(1.0, 1.06, 540, 1150), cap_y=690),
    'script': dict(draw=script, cam=(1.0, 1.06, 540, 1250), cap_y=640),
    'pitch': dict(draw=pitch, cam=(1.0, 1.05, 540, 1300), cap_y=760),
    'story': dict(draw=story, cam=(1.0, 1.04, 540, 1300), cap_y=700),
    'top': dict(draw=top, cam=(1.0, 1.05, 540, 1100), cap_y=990),
    'tally': dict(draw=tally, cam=(1.0, 1.05, 540, 1200), cap_y=700),
    'night': dict(draw=night_, cam=(1.0, 1.06, 600, 1300), cap_y=1010),
    'rose': dict(draw=rose, cam=(1.0, 1.15, 520, 1150), cap_y=760),
    'froze': dict(draw=froze, cam=froze_cam, cap_y=760),
    'send': dict(draw=send, cam=(1.12, 1.2, 520, 1150), cap_y=760),
    'hangup': dict(draw=hangup, cam=lambda t, x: (1.0, 540, 1100) if t >= x.T[1] - 0.1 else
                   (1.06 + 0.04 * t, 500, 1300), cap_y=lambda t, x: 600 if t >= x.T[1] - 0.1 else 760),
    'balance': dict(draw=balance, cam=(1.0, 1.08, 760, 1300), cap_y=620),
    'savings': dict(draw=savings, cam=lambda t, x: keys(t, [(0, 1.0, 540, 1150, 540, 1150),
                                                           (x.T[2] - 0.2, 1.08, 540, 1150, 540, 1150),
                                                           (x.T[2] + 0.6, 1.7, 480, 1270, 540, 1180),
                                                           (x.dur, 1.75, 480, 1270, 540, 1180)]), cap_y=760),
    'drive': dict(draw=drive, cam=(1.0, 1.04, 540, 1300), cap_y=700),
    'hug': dict(draw=hug, cam=(1.22, 1.32, 560, 1250), cap_y=760),
    'quit': dict(draw=quit_, cam=lambda t, x: (1.0, 540, 1100) if t >= x.T[1] - 0.1 else (1.0 + 0.04 * t, 600, 1150),
                 cap_y=lambda t, x: 990 if t >= x.T[1] - 0.12 else 760),
    'jobs': dict(draw=jobs, cam=(1.0, 1.0, 540, 960), cap_y=700),
    'mailbox': dict(draw=mailbox_, cam=lambda t, x: (1.0, 540, 1100) if t >= x.T[3] - 0.1 else
                    (1.0 + 0.06 * t / max(x.T[3], 0.1), 700, 1350), cap_y=lambda t, x: 640 if t >= x.T[3] - 0.1 else 760),
    'photo': dict(draw=photo, cam=(1.0, 1.08, 420, 1050), cap_y=700),
    'drawer': dict(draw=drawer, cam=lambda t, x: (1.0, 540, 1100) if t >= x.T[1] - 0.1 else
                   (1.0 + 0.08 * t / max(x.T[1], 0.1), 640, 1250), cap_y=lambda t, x: 560 if t >= x.T[1] - 0.1 else 760),
    'note': dict(draw=note_, cam=(1.0, 1.05, 540, 1100), cap_y=600),
}
