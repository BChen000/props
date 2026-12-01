"""Pico: one draw function per scene, plus each scene's camera and caption height (the SCENES table at the end).

Card format: the whole 1080 x 1920 frame shows; the hook card covers y = 140..390 for the first 3.7 s and each scene
puts its one-line captions at cap_y. draw(c, t, x): t is seconds since the scene started; x.T / x.E are its lines'
start and end times (scene-relative). The digits are timed to the narration (shared/narration-check `check.py
phrases`: "555" at +0.0, "218" at +1.49, "4470" at +2.57 s into the line).
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'stick-kit'))
from stick_kit import *  # noqa: E402,F401,F403
from storytime_kit import phone, tw  # noqa: E402

MAYA = dict(skin=SKIN['brown'], hair='long', hair_col='#1E1612', top='#4E9A6E', pants='#3A4A6A')
HAROLD = dict(skin=SKIN['light'], hair='grey', hair_col='#E4E2DE', mustache='#D8D4CE', glasses=True, top='#7A5A44',
              cardigan=True, pants='#4A4A52')
HAROLD_YOUNG = dict(HAROLD, hair='short', hair_col='#8A847E', mustache='#6A645E', glasses=False, top='#5A6A7A',
                    cardigan=False)
WIFE = dict(skin=SKIN['light'], hair='bun', hair_col='#C9C2BA', top='#7A9AAA', cardigan=True, skirt='#4A5A6A',
            pants='#4A5A6A')
STAFF = [dict(skin=SKIN['tan'], hair='short', hair_col='#2A1E16', top='#3E7A9A', apron='#D8D0C0'),
         dict(skin=SKIN['peach'], hair='bob', hair_col='#C9A15A', top='#3E7A9A', apron='#D8D0C0')]
NUMBER = '555-218-4470'
DIGIT_AT = [0.0, 0.37, 0.74, 1.49, 1.76, 2.03, 2.57, 2.92, 3.27, 3.62]   # each digit's offset into the spoken line
SHELTER_WALL, SHELTER_FLOOR = ('#9AB4A6', '#78958A'), ('#C9BFAE', '#A89C88')


# ---------------------------------------------------------------- props
def talking(t, x, idx):
    return any(x.T[i] - 0.05 < t < x.E[i] for i in idx)


def beak(t, on):
    return abs(math.sin(t * 13)) if on else 0.0


def cage(c, x, y, w, h, animal=None, col='#8A9098'):
    rect(c, x, y, w, h, '#4A5048', 0.35)
    if animal == 'dog':
        oval(c, x + w * 0.5, y + h * 0.72, w * 0.3, h * 0.16, '#C9A26A')
        circ(c, x + w * 0.68, y + h * 0.5, h * 0.16, '#C9A26A')
        oval(c, x + w * 0.6, y + h * 0.46, h * 0.06, h * 0.12, '#A87E4A')
    elif animal == 'cat':
        oval(c, x + w * 0.45, y + h * 0.72, w * 0.26, h * 0.15, '#6E6A70')
        circ(c, x + w * 0.62, y + h * 0.52, h * 0.13, '#6E6A70')
        poly(c, [(x + w * 0.54, y + h * 0.44), (x + w * 0.57, y + h * 0.33), (x + w * 0.6, y + h * 0.42)], '#6E6A70')
        poly(c, [(x + w * 0.64, y + h * 0.42), (x + w * 0.68, y + h * 0.33), (x + w * 0.7, y + h * 0.44)], '#6E6A70')
    for k in range(int(w / 26) + 1):
        line(c, x + k * w / int(w / 26), y, x + k * w / int(w / 26), y + h, col, 4)
    rect(c, x, y, w, h, col, sw=8)


def shelter_bg(c, blur=0, cages=True):
    def draw():
        room(c, SHELTER_WALL, SHELTER_FLOOR, floor_y=1280)
        for k in range(12):
            line(c, -300, 1300 + k * 70, W + 300, 1300 + k * 70, '#B8AE9A', 3)
        if cages:
            kinds = ['dog', 'cat', None, 'dog', 'cat', 'dog', None, 'cat']
            for i, a in enumerate(kinds):
                cage(c, 40 + (i % 4) * 255, 520 + (i // 4) * 330, 230, 300, a)
        rect(c, -300, 250, W + 600, 30, '#F4F6F0', 0.9)
    if blur:
        with blurred(c, blur):
            draw()
    else:
        draw()


def perch_stand(c, x, y, s=1.0, bar_y=None):
    """A wooden T-perch standing on the floor at (x, y); returns the bar's height (where the parrot's feet go)."""
    by = bar_y if bar_y is not None else y - 600 * s
    rect(c, x - 9 * s, by, 18 * s, y - by, '#7A5236')
    rrect(c, x - 140 * s, by - 10 * s, 280 * s, 20 * s, 10 * s, '#8A6244')
    oval(c, x, y, 110 * s, 18 * s, '#5A3E26')
    rrect(c, x + 90 * s, by - 36 * s, 50 * s, 30 * s, 8 * s, '#C9C2B0')
    return by - 8 * s


def say(c, x, y, txt, size=70, a=1.0, tail=None, col='#FFFFFF', ink='#2A2420', tf='bold', pad=46, glow_a=0.0):
    """A speech bubble with real text centred on (x, y); tail = (tx, ty) for its pointer."""
    if a <= 0:
        return
    w = tw(txt, size, tf) + 2 * pad
    h = size * 1.5
    if glow_a > 0:
        glow(c, x, y, w * 0.8, '#FFE2A8', glow_a)
    rrect(c, x - w / 2 + 6, y - h / 2 + 10, w, h, h * 0.42, '#000000', 0.25 * a, blur=10)
    if tail:
        tx, ty = tail
        bx = clamp(tx, x - w / 2 + 50, x + w / 2 - 50)
        poly(c, [(bx - 22, y + h / 2 - 4), (bx + 22, y + h / 2 - 4), (tx, ty)], col, a)
    rrect(c, x - w / 2, y - h / 2, w, h, h * 0.42, col, a)
    text(c, txt, x, y + size * 0.36, size, ink, a, tf=tf)


def flying_parrot(c, x, y, s=1.0, t=0.0, flip=False):
    c.save()
    c.translate(x, y)
    c.scale(-s if flip else s, s)
    flap = math.sin(t * 16)
    poly(c, [(30, 0), (80, 20), (70, 34)], '#D8343A')
    oval(c, 0, 0, 60, 26, '#A3A8B0')
    circ(c, -56, -10, 24, '#B4B9C0')
    poly(c, [(-78, -14), (-96, -4), (-78, 2)], '#2A2A30')
    circ(c, -62, -16, 4, '#1E1915')
    poly(c, [(-20, -6), (30, -6), (6 - 10 * flap, -86 * flap)], '#8B9098')
    c.restore()


def sepia(c, a=1.0):
    rect(c, -300, -300, W + 600, H + 600, '#8A6A3A', 0.28 * a)
    rect(c, -300, -300, W + 600, H + 600, '#F4E2C0', 0.12 * a)


def lightning(c, t, t0, x0=700, a=1.0):
    u = t - t0
    if 0 <= u < 0.6:
        f = (1 - u / 0.6) * (1.0 if u < 0.08 or 0.16 < u < 0.24 else 0.4)
        rect(c, -300, -300, W + 600, H + 600, '#FFFFFF', 0.5 * f * a)
        poly(c, [(x0, 260), (x0 - 60, 520), (x0 + 10, 520), (x0 - 70, 820), (x0 + 60, 470), (x0 - 10, 470), (x0 + 40, 260)],
             '#FFFBE0', f * a)


def wall_phone(c, x, y, ringing=0.0, t=0.0, off=False):
    rrect(c, x - 60, y - 140, 120, 250, 18, '#E8E2D2')
    if not off:
        rrect(c, x - 30, y - 150 + 4 * math.sin(t * 60) * ringing, 60, 230, 22, '#C9C2B0')
    for k in range(9):
        circ(c, x - 22 + (k % 3) * 22, y - 40 + (k // 3) * 26, 7, '#8A8478')
    if ringing > 0:
        for k in range(2):
            q = skia.Path()
            r = 90 + 30 * k
            q.addArc(R(x - r, y - 60 - r, 2 * r, 2 * r), -70, 50)
            c.drawPath(q, P('#FFFFFF', ringing * (0.8 - 0.3 * k) * (0.5 + 0.5 * math.sin(t * 30)), sw=6))


def handset(c, p, s, side=-1, col='#C9C2B0'):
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


def cell_phone(c, p, s, side=-1):
    hx, hy = p['head']
    c.save()
    c.translate(hx + side * (HEAD_R + 6) * s, hy + 4 * s)
    c.rotate(-side * 10)
    rrect(c, -16 * s, -60 * s, 32 * s, 120 * s, 8 * s, '#1E1E24')
    c.restore()
    k = 'hand_l' if side < 0 else 'hand_r'
    circ(c, p[k][0], p[k][1], HAND_R * s, p['skin'])


def armchair_pair(c, x, y, s, col='#6E4A3A'):
    armchair(c, x, y, col, 360 * s)


def kitchen_bg(c, night=True):
    room(c, ('#3E4250', '#262A34') if night else ('#E8DCC0', '#C9B894'),
         ('#4A3E36', '#2A221E') if night else ('#A8906E', '#86705A'), floor_y=1460)
    for k in range(9):
        rect(c, 40 + k * 120, 1240, 110, 110, '#4E5260' if night else '#F4ECDA', 0.6)
    rect(c, -300, 1350, W + 600, 30, '#2A2420' if night else '#8A6A4A')
    window(c, 640, 420, 300, 360, sky=('#141C30', '#24304E') if night else ('#F6E4C4', '#E8C08C'),
           frame='#2A2420' if night else '#8A6A4A', rays=0.0 if night else 0.7)


# ---------------------------------------------------------------- scenes
def outside(c, t, x):
    grect(c, -300, -300, W + 600, 1300, ['#F2B88A', '#F6DDB0', '#CFE3EE'])
    circ(c, 200, 760, 90, '#FFF1C8')
    glow(c, 200, 760, 360, '#FFE2A8', 0.5)
    for k, (tx_, ty_) in enumerate(((60, 1290), (1020, 1300))):
        circ(c, tx_, ty_ - 260, 150, '#6E9A5A')
        circ(c, tx_ + 60, ty_ - 330, 110, '#7EAA6A')
        rect(c, tx_ - 16, ty_ - 160, 32, 160, '#5A3E2A')
    rect(c, 140, 900, 800, 400, '#B8604A')
    for r in range(10):
        for k in range(16):
            rect(c, 140 + k * 50 + (25 if r % 2 else 0), 900 + r * 40, 46, 36, '#C8705A' if (r + k) % 3 else '#A85840')
    rect(c, 120, 880, 840, 30, '#7A3A2E')
    rect(c, 170, 940, 740, 120, '#F6F0E2')
    text(c, 'OAK STREET', 540, 990, 52, '#2E5A4E')
    text(c, 'ANIMAL SHELTER', 540, 1044, 40, '#2E5A4E')
    for k, (px, py) in enumerate(((230, 1000), (850, 1000))):
        circ(c, px, py + 10, 22, '#C8604A')
        for j in range(3):
            circ(c, px - 22 + j * 22, py - 22, 9, '#C8604A')
    rect(c, 460, 1110, 160, 190, '#3E5A4E')
    rect(c, 476, 1126, 128, 80, '#CFE3EE', 0.8)
    for wx in (200, 700):
        rect(c, wx, 1110, 180, 130, '#F6F0E2')
        grect(c, wx + 10, 1120, 160, 110, ['#CFE3EE', '#9EC0D8'])
    rect(c, -300, 1300, W + 600, 700, '#8A9A6A')
    rect(c, -300, 1300, W + 600, 70, '#C9C2B0')
    for k in range(3):
        oval(c, 300 + k * 260 + 80 * math.sin(t * 0.4 + k), 600 + k * 50, 90, 26, '#FFFFFF', 0.7)


def perch(c, t, x):
    shelter_bg(c, blur=4)
    by = perch_stand(c, 640, 1760, 1.6, bar_y=1300)
    on = talking(t, x, (1,))
    parrot(c, 640, by, 2.4, t=t, talk=beak(t, on))
    if on:                                              # "repeated the same thing."
        for k in range(2):
            u = t - x.T[1] - 0.6 * k
            if 0 < u < 1.2:
                say(c, 360, 800 - 70 * k, NUMBER, 56, a=clamp(u / 0.1) * (1 - ramp(u, 0.9, 0.3)), tail=(500, 930))


def digits(c, t, x):
    shelter_bg(c, blur=8)
    by = perch_stand(c, 760, 2000, 2.0, bar_y=1560)
    on = talking(t, x, (0, 1, 2))
    parrot(c, 700, by, 3.4, t=t, talk=beak(t, on))
    if t < x.T[2] - 0.1:                                # "Ten numbers." "Over and over."
        pulse = 1 + 0.06 * math.sin(t * 9) * (t > x.T[1])
        a = ramp(t, x.T[0], 0.2)
        rrect(c, 120 + 6, 700 + 10, 840, 150, 64, '#000000', 0.25 * a, blur=10)
        rrect(c, 120, 700, 840, 150, 64, '#FFFFFF', a)
        poly(c, [(560, 840), (610, 840), (630, 1010)], '#FFFFFF', a)
        for k in range(10):
            circ(c, 196 + k * 76 + (26 if k > 2 else 0) + (26 if k > 5 else 0) - 26, 775, 22 * pulse, '#C9C2B0', a)
        return
    u = t - x.T[2]
    rrect(c, 70 + 6, 680 + 10, 940, 190, 70, '#000000', 0.25, blur=10)
    rrect(c, 70, 680, 940, 190, 70, '#FFFFFF')
    poly(c, [(560, 860), (610, 860), (630, 1010)], '#FFFFFF')
    xs, cx = [], 130
    for ch in NUMBER:
        xs.append(cx)
        cx += tw(ch, 104, 'bold') + (2 if ch != '-' else 6)
    off = 540 - (cx - 130) / 2 - 130
    di = 0
    for ch, xx in zip(NUMBER, xs):
        if ch == '-':
            if u > DIGIT_AT[di - 1] + 0.1:
                text(c, ch, xx + off, 812, 104, '#9A948A', align='left')
            continue
        at = DIGIT_AT[di]
        di += 1
        if u >= at:
            pop = eout(clamp((u - at) / 0.12))
            c.save()
            c.translate(xx + off + 30, 775)
            c.scale(0.7 + 0.3 * pop, 0.7 + 0.3 * pop)
            text(c, ch, -30, 37, 104, '#2A2420', clamp((u - at) / 0.06), align='left')
            c.restore()


def unknown(c, t, x):
    grect(c, -300, -300, W + 600, H + 600, ['#6A5446', '#3E3028'])
    c.save()
    c.rotate(-3, 540, 1250)
    rrect(c, 170, 760, 760, 1020, 24, '#000000', 0.35, blur=16)
    rrect(c, 150, 740, 760, 1020, 24, '#8A6244')
    rect(c, 190, 800, 680, 920, '#F6F4EE')
    rrect(c, 430, 716, 200, 70, 14, '#B8B8B0')
    text(c, 'INTAKE FORM', 530, 880, 50, '#2E5A4E')
    rows = (('Species:', 'Gray parrot'), ('Name:', 'Pico (staff)'), ('Found:', 'School yard'), ('Weather:', 'Storm'),
            ('Owner:', ''))
    for k, (a_, b_) in enumerate(rows):
        yy = 990 + k * 120
        text(c, a_, 230, yy, 38, '#5A5A62', tf='reg', align='left')
        text(c, b_, 440, yy, 42, '#2A3A6A', tf='serifi', align='left')
        line(c, 430, yy + 16, 840, yy + 16, '#C9C3B4', 3)
    st = t - x.T[0] - 0.7                               # "Nobody knew where he came from."
    if st > 0:
        u = eout(clamp(st / 0.15))
        c.save()
        c.translate(640, 1460)
        c.rotate(-8)
        c.scale(1.6 - 0.6 * u, 1.6 - 0.6 * u)
        rrect(c, -170, -56, 340, 100, 12, '#C8343A', clamp(st / 0.08), sw=8)
        text(c, 'UNKNOWN', 0, 22, 66, '#C8343A', clamp(st / 0.08))
        c.restore()
    c.restore()


def schoolyard(c, t, x):
    grect(c, -300, -300, W + 600, 1400, ['#1E2230', '#3A4256'])
    rect(c, 80, 820, 620, 420, '#2A2E3A')
    poly(c, [(60, 830), (390, 650), (720, 830)], '#22252F')
    for k in range(4):
        rect(c, 130 + k * 140, 900, 80, 90, '#3E4456')
        rect(c, 130 + k * 140, 1060, 80, 90, '#3E4456')
    rect(c, -300, 1240, W + 600, 800, '#2E3A2E')
    for k in range(-2, 16):
        line(c, k * 80, 1130, k * 80, 1400, '#6A707A', 5)
    for k in range(6):
        line(c, -300, 1130 + k * 54, W + 300, 1130 + k * 54, '#6A707A', 3, 0.6)
    line(c, -300, 1130, W + 300, 1130, '#8A9098', 10)
    shake = 4 * math.sin(t * 50) * ramp(t, x.T[2], 0.2)  # "soaked and shaking."
    land = ease(clamp((t - x.T[0]) / 1.2))              # "He'd flown into a schoolyard"
    if land < 1:
        flying_parrot(c, 1200 - 420 * land, 700 + 420 * land, 1.6 * (0.7 + 0.3 * land), t)
    else:
        parrot(c, 780 + shake, 1126, 1.7, t=t, look=-0.4)
        for k in range(5):
            oval(c, 760 + k * 12, 1126 - 60 - ((t * 120 + k * 37) % 120), 4, 7, '#BFD3EA', 0.8)
    rain(c, t, a=0.55, n=140)
    lightning(c, t, x.T[1], 880)                        # "during a thunderstorm,"


def staff(c, t, x):
    shelter_bg(c, blur=5)
    by = perch_stand(c, 820, 1720, 1.4)
    parrot(c, 820, by, 1.9, t=t, talk=beak(t, True), look=-0.3)
    say(c, 760, 900, NUMBER, 52, tail=(800, by - 300))
    shrug = ramp(t, x.T[1] - 0.2, 0.3)                  # "Parrots copy everything."
    person(c, 220, 1780, 1.0, STAFF[0], arms=((20 + 10 * shrug, 4 + 110 * shrug), (20 + 10 * shrug, 4 + 110 * shrug)),
           expr='smile' if shrug > 0.5 else 'neutral', look=0.5, t=t)
    person(c, 470, 1800, 1.0, STAFF[1], arms=((15, -150), 4), expr='smug', look=0.7, t=t, seed=3)


def copies(c, t, x):
    shelter_bg(c, blur=8)
    by = perch_stand(c, 280, 2000, 2.0, bar_y=1560)
    on = talking(t, x, (0, 1, 2))
    parrot(c, 330, by, 3.2, t=t, talk=beak(t, on), flip=True)
    k = 0 if t < x.T[1] - 0.05 else (1 if t < x.T[2] - 0.05 else 2)
    t0 = x.T[k]
    u = eout(clamp((t - t0 + 0.05) / 0.2))
    cx, cy = 690, 1020
    circ(c, 520, 1200, 18, '#FFFFFF')
    circ(c, 560, 1150, 26, '#FFFFFF')
    c.save()
    c.translate(cx, cy)
    c.scale(u, u)
    circ(c, 6, 10, 250, '#000000', 0.25, blur=12)
    circ(c, 0, 0, 250, '#FFFFFF')
    if k == 0:                                          # "Microwaves."
        rrect(c, -150, -100, 300, 190, 16, '#C9CED6')
        rect(c, -130, -80, 180, 150, '#2A2E36')
        rect(c, -120, -70, 160, 130, '#F2C86A', 0.35 + 0.25 * math.sin(t * 20))
        for j in range(3):
            circ(c, 100, -60 + j * 50, 14, '#5A5E66')
        text(c, 'BEEP', 0, -140, 46, '#C8343A')
    elif k == 1:                                        # "Car alarms."
        car_icon(c, 0, 60, 0.7)
        if int(t * 8) % 2 == 0:
            for sx in (-1, 1):
                for j in range(3):
                    line(c, sx * (120 + j * 26), -90 + j * 20, sx * (150 + j * 26), -110 + j * 20, '#F2C230', 8)
    else:                                               # "Ringtones."
        phone(c, 0, 0, 140, 250, rot=12 * math.sin(t * 30))
        for j, (nx, ny) in enumerate(((-150, -100), (140, -140), (160, 40))):
            text(c, '♪', nx, ny + 10 * math.sin(t * 6 + j), 70, '#3C6E9E')
    c.restore()


def car_icon(c, x, y, s=1.0, col='#C8343A'):
    c.save()
    c.translate(x, y)
    c.scale(s, s)
    poly(c, [(-130, -146), (-80, -236), (100, -236), (166, -146)], col)
    rrect(c, -232, -150, 464, 104, 36, col)
    poly(c, [(-112, -150), (-70, -220), (-6, -220), (-6, -150)], '#BFD8EC')
    poly(c, [(8, -150), (8, -220), (90, -220), (140, -150)], '#BFD8EC')
    for wx in (-140, 140):
        circ(c, wx, -40, 42, '#1E2026')
        circ(c, wx, -40, 17, '#9AA0A8')
    c.restore()


def volunteer(c, t, x):
    shelter_bg(c, blur=3)
    by = perch_stand(c, 860, 1740, 1.3)
    parrot(c, 860, by, 1.8, t=t, look=0.3)
    wave = ramp(t, x.T[1], 0.25)                        # "a girl named Maya,"
    k = ease(clamp((t - 0.1) / 1.5))
    p = person(c, -100 + 520 * k, 1800, 1.05, MAYA, walk=t * 8 if k < 1 else None,
               arms=(4, 150 + 12 * math.sin(t * 10) * wave) if wave > 0 else (4, 4), expr='smile', look=0.6, t=t)
    hx, hy = p['head']
    rrect(c, hx + 18, hy + 200, 84, 40, 6, '#F6F4EE')
    text(c, 'MAYA', hx + 60, hy + 230, 26, '#2E5A4E')
    rrect(c, hx - 60, hy + 330, 120, 90, 12, '#C9A26A', 1.0 if k < 1 else 1 - wave)


def notebook(c, t, x):
    grect(c, -300, -300, W + 600, H + 600, ['#4E7A6A', '#2E4A40'])
    c.save()
    c.rotate(-2, 540, 1300)
    rect(c, 140, 770, 840, 1080, '#000000', 0.35, blur=16)
    rect(c, 120, 750, 840, 1080, '#FBF8EE')
    for k in range(15):
        line(c, 120, 860 + k * 64, 960, 860 + k * 64, '#C9D3E6', 3)
    line(c, 220, 750, 220, 1830, '#E8A0A0', 3)
    for k in range(12):
        circ(c, 120, 800 + k * 88, 14, '#5A5E66', sw=5)
    days = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
    n = 2 if t < x.T[3] else 2 + int(12 * clamp((t - x.T[3]) / 1.0))   # "Every single day."
    first = clamp((t - x.T[0]) / 1.4)
    for k in range(min(n, 14)):
        yy = 850 + k * 64
        a = clamp(first * 2 - k) if k < 2 else 1.0
        if a <= 0:
            continue
        text(c, days[k], 240, yy, 38, '#2A3A6A', a, tf='serifi', align='left')
        text(c, NUMBER, 400, yy, 42, '#2A3A6A', a, tf='serifi', align='left')
    hl = ramp(t, x.T[1], 0.4)                           # "Same ten digits."
    if hl > 0:
        for k in range(min(n, 14)):
            rect(c, 392, 850 + k * 64 - 38, 330 * hl, 48, '#F6D95A', 0.35)
    same = ramp(t, x.T[2], 0.4)                         # "Same order."
    if same > 0:
        for k in range(min(n, 14) - 1):
            line(c, 760, 850 + k * 64 - 10, 760, 850 + (k + 1) * 64 - 30, '#C8343A', 5, same)
        text(c, '= same', 790, 900, 40, '#C8343A', same, tf='serifi', align='left')
    c.restore()


def dial(c, t, x):
    room(c, ('#2E3448', '#1C2030'), ('#2A2428', '#1A1618'), floor_y=1500)
    with blurred(c, 8):
        window(c, 620, 420, 300, 380, sky=('#141C30', '#24304E'), frame='#1A1620')
        circ(c, 860, 500, 40, '#E8EEF6', 0.9)
        cone(c, 200, 600, 100, 600, 700, '#FFD9A0', 0.25)
    ring = max(ramp(t, x.T[1], 0.05) * (1 - ramp(t, x.T[1] + 0.6, 0.3)),
               ramp(t, x.T[2], 0.05) * (1 - ramp(t, x.T[2] + 0.6, 0.3)))   # "It rang." "And rang."

    def screen(c2, x0, y0, w, h):
        grect(c2, x0, y0, w, h, ['#22304E', '#0E1422'])
        circ(c2, x0 + w / 2, y0 + 230, 80, '#3A4A6A')
        circ(c2, x0 + w / 2, y0 + 210, 30, '#8A9AB8')
        oval(c2, x0 + w / 2, y0 + 275, 50, 30, '#8A9AB8')
        for k in range(3):
            r = 90 + 40 * k + 40 * ((t * 1.5) % 1.0)
            circ(c2, x0 + w / 2, y0 + 230, r, '#7FB3FF', 0.5 * ring * (1 - k / 3), sw=4)
        text(c2, 'Calling...', x0 + w / 2, y0 + 400, 40, '#C9D6EE', tf='reg')
        text(c2, NUMBER, x0 + w / 2, y0 + 470, 46, '#FFFFFF')
        circ(c2, x0 + w / 2, y0 + h - 110, 54, '#D8343A')
        line(c2, x0 + w / 2 - 22, y0 + h - 110, x0 + w / 2 + 22, y0 + h - 110, '#FFFFFF', 10)
    phone(c, 540 + 4 * math.sin(t * 40) * ring, 1300, 440, 860, rot=-4, screen=screen)


def harold(c, t, x):
    kitchen_bg(c)
    hanging_lamp(c, 420, 640, cord_top=200)
    cone(c, 420, 642, 120, 900, 820, '#FFD9A0', 0.2)
    picked = t > x.T[0] + 0.9                           # "Then an old man answered."
    wall_phone(c, 860, 1040, ringing=0.0 if picked else 1.0, t=t, off=picked)
    k = ease(clamp((t - 0.1) / 0.8))
    p = person(c, 300 + 330 * k, 1760, 1.05, HAROLD, walk=t * 6 if k < 1 else None,
               arms=(4, (100, -128)) if picked else (4, 4),
               expr='neutral_talk' if talking(t, x, (1,)) else 'neutral', look=0.6, t=t, seed=2)
    if picked:
        handset(c, p, 1.05, 1)
        q = skia.Path()
        q.moveTo(p['hand_r'][0] + 10, p['hand_r'][1] + 60)
        q.cubicTo(p['hand_r'][0] + 60, p['hand_r'][1] + 200, 900, 1300, 860, 1150)
        c.drawPath(q, P('#C9C2B0', sw=5))


def call(c, t, x):
    c.save()
    c.clipRect(R(0, 0, 536, H))
    room(c, ('#2E3448', '#1C2030'), ('#2A2428', '#1A1618'), floor_y=1700)
    cone(c, 160, 500, 100, 700, 900, '#FFD9A0', 0.18)
    worried = t > x.T[1]
    p = person(c, 290, 2020, 1.3, MAYA, arms=((100, -128), 4), expr=('worried' if worried else 'neutral') +
               ('_talk' if talking(t, x, (0,)) else ''), look=0.5, t=t)
    cell_phone(c, p, 1.3, -1)
    c.restore()
    c.save()
    c.clipRect(R(544, 0, 536, H))
    kitchen_bg(c)
    cone(c, 800, 400, 100, 800, 900, '#FFD9A0', 0.2)
    cry = t > x.T[2]                                    # "Then she heard him crying."
    p = person(c, 800, 2020, 1.3, HAROLD, arms=(4, (100, -128)), expr='cry' if cry else ('shock' if t > x.T[1] - 0.1
               else 'neutral'), look=-0.5, t=t, seed=2, blink=not (x.T[1] < t < x.T[2]))
    handset(c, p, 1.3, 1)
    c.restore()
    rect(c, 536, 0, 8, H, '#F4F0E6')


def memory(c, t, x):
    kitchen_bg(c, night=False)
    rect(c, 140, 560, 220, 300, '#6B4A2E')
    rect(c, 156, 576, 188, 268, '#F4ECDA')
    p = person(c, 760, 1680, 1.0, HAROLD_YOUNG, sit=True, arms=(4, (20, -150)), expr='smile', look=-0.6, t=t, seed=1)
    hx, hy = p['hand_r']
    rrect(c, hx - 30, hy - 50, 60, 70, 8, '#F4F0E6')
    circ(c, hx, hy, HAND_R, HAROLD_YOUNG['skin'])
    teach = talking(t, x, (1, 2, 3))
    p = person(c, 330, 1680, 1.0, WIFE, sit=True, arms=(4, (60, 150)), expr='smile_talk' if teach else 'smile',
               look=0.5 if t < x.T[3] else 0.9, t=t, seed=3)
    hx, hy = p['hand_r']
    parrot(c, hx + 4, hy + 6, 1.0, t=t, flip=True, talk=beak(t, teach and int(t * 2) % 2 == 1))
    desk(c, 540, 1360, 900, 140, top='#A8845E')
    c.save()
    c.translate(470, 1330)
    c.rotate(-6)
    rect(c, -110, -40, 220, 70, '#FBF8EE')
    text(c, NUMBER, 0, 8, 30, '#2A3A6A', tf='serifi')
    c.restore()
    sepia(c)


def window_(c, t, x):
    room(c, ('#5A5A66', '#3A3A46'), ('#4A4040', '#2A2424'), floor_y=1500)
    armchair(c, 300, 1720, '#5E6A7A', 380)
    armchair_front(c, 300, 1720, '#5E6A7A', 380)
    poly(c, [(170, 1380), (430, 1380), (400, 1560), (200, 1560)], '#9AA6B8')
    out = t > x.T[1] - 0.1
    wx, wy, ww, wh = 600, 420, 380, 560
    rect(c, wx - 12, wy - 12, ww + 24, wh + 24, '#2A2622')
    grect(c, wx, wy, ww, wh, ['#141824', '#2A3246'])
    if out:
        rain(c, t, a=0.45, n=50, x0=wx, x1=wx + ww, y0=wy, y1=wy + wh)
        sw_ = 0.5 + 0.5 * math.sin(t * 5)
        poly(c, [(wx, wy), (wx + 120 + 40 * sw_, wy), (wx + 90 + 60 * sw_, wy + wh), (wx, wy + wh)], '#8A6A7A', 0.95)
        poly(c, [(wx + ww, wy), (wx + ww - 120 - 40 * sw_, wy), (wx + ww - 60 - 60 * sw_, wy + wh), (wx + ww, wy + wh)],
             '#8A6A7A', 0.95)
    else:
        rect(c, wx, wy, ww, wh, '#B8C2D0', 0.25)
        line(c, wx + ww / 2, wy, wx + ww / 2, wy + wh, '#2A2622', 10)
    by = perch_stand(c, 760, 1500, 0.9)
    fly = ease(clamp((t - x.T[1] - 0.2) / 1.6))         # "Pico flew out an open window"
    if fly <= 0:
        parrot(c, 760, by, 1.2, t=t, look=0.6)
    elif fly < 1:
        flying_parrot(c, 760 + 40 * fly, by - 60 - 620 * fly, 1.2 * (1 - 0.6 * fly), t, flip=True)
    lightning(c, t, x.T[2], 820)                        # "into a storm."
    rect(c, -300, -300, W + 600, H + 600, '#1A2030', 0.25)


def search(c, t, x):
    kitchen_bg(c)
    hanging_lamp(c, 540, 600, cord_top=200)
    cone(c, 540, 602, 120, 900, 860, '#FFD9A0', 0.2)
    rect(c, 120, 400, 420, 330, '#E8E2D0')
    for k, (sx, sy, sw_, sh) in enumerate(((150, 440, 120, 140), (280, 470, 110, 220), (400, 430, 110, 180))):
        rect(c, sx, sy, sw_, sh, ['#C9D8B0', '#E8D0A0', '#D0C0E0'][k])
        rect(c, sx, sy, sw_, sh, '#8A846E', sw=3)
    rng = random.Random(4)
    pins = int(14 * clamp((t - x.T[1] + 0.2) / 1.2))    # "in three states."
    for k in range(pins):
        circ(c, 170 + rng.random() * 330, 450 + rng.random() * 230, 10, '#C8343A')
    yr = 1 + int(2.99 * clamp((t - x.T[2]) / 0.9))      # "For three years."
    calendar(c, 840, 460, 0.8, 'YEAR', str(yr), a=ramp(t, x.T[2] - 0.2, 0.2))
    p = person(c, 420, 1760, 1.05, HAROLD, sit=True, arms=(4, (100, -128)), expr='worried_talk' if int(t * 1.5) % 2
               else 'worried', look=0.3, t=t, seed=2)
    handset(c, p, 1.05, 1)
    desk(c, 540, 1760 - 300, 1000, 160, top='#6E5038')
    for k in range(3):
        c.save()
        c.translate(700 + k * 30, 1440 - k * 8)
        c.rotate(-8 + k * 7)
        rect(c, -110, -70, 220, 150, '#FBF8EE')
        for j in range(5):
            line(c, -90, -44 + j * 26, 80, -44 + j * 26, '#9A958C', 4)
            if k < 2 or j < int(5 * clamp((t - x.T[0]) / 2.5)):
                line(c, -96, -46 + j * 26, 88, -42 + j * 26, '#C8343A', 4)
        c.restore()


def drive(c, t, x):
    grect(c, -300, -300, W + 600, 1300, ['#F4A87A', '#F8D8A8', '#DCE8EE'])
    circ(c, 820, 1060, 120, '#FFE7B0')
    glow(c, 820, 1060, 420, '#FFD9A0', 0.5)
    for k in range(5):
        hx_ = (k * 300 - t * 60) % 1500 - 200
        poly(c, [(hx_ - 220, 1220), (hx_, 1040 - (k % 2) * 60), (hx_ + 240, 1220)], '#9A8A9A', 0.6)
    rect(c, -300, 1200, W + 600, 300, '#A8B080')
    rect(c, -300, 1420, W + 600, 220, '#4A4C52')
    for k in range(8):
        lx = (k * 200 - t * 900) % 1600 - 260
        rect(c, lx, 1520, 110, 12, '#E8E2D0')
    rect(c, -300, 1640, W + 600, 400, '#8A9A6A')
    for k in range(5):
        tx_ = (k * 330 - t * 500) % 1650 - 300
        circ(c, tx_, 1240, 70, '#5E7A4E')
        rect(c, tx_ - 10, 1240, 20, 80, '#4A3420')
    c.save()
    c.translate(520, 1600)
    c.scale(1.0, 1.0)
    poly(c, [(-130, -146), (-80, -236), (100, -236), (166, -146)], '#5E7A5E')
    rrect(c, -232, -150 - 2 * math.sin(t * 20), 464, 104, 36, '#5E7A5E')
    poly(c, [(-112, -150), (-70, -220), (-6, -220), (-6, -150)], '#BFD8EC')
    poly(c, [(8, -150), (8, -220), (90, -220), (140, -150)], '#BFD8EC')
    circ(c, 62, -186, 24, SKIN['light'])
    for k in range(6):
        circ(c, 46 + k * 7, -210 + (k % 2) * 4, 9, '#E4E2DE')
    for wx in (-140, 140):
        circ(c, wx, -40, 42, '#1E2026')
        circ(c, wx, -40, 17, '#9AA0A8')
        an = t * 14
        line(c, wx, -40, wx + 15 * math.cos(an), -40 + 15 * math.sin(an), '#5A5E66', 4)
    rrect(c, 212, -132, 22, 18, 6, '#FFE9A8')
    c.restore()


def arrive(c, t, x):
    shelter_bg(c)
    door(c, 70, 640, 240, 650, opened=ramp(t, x.T[0] - 0.1, 0.4), inside=('#F8E8C8', '#E8C89A'))
    by = perch_stand(c, 820, 1700, 1.4)
    silent = t > x.T[1]                                 # "Pico went silent."
    new = t > x.T[2] + 0.4                              # "Then he said something new."
    parrot(c, 820, by, 1.9, t=t, talk=0.6 if new else (0.0 if silent else beak(t, True)), look=-0.6 if silent else 0.0)
    if not silent:
        say(c, 760, 900, NUMBER, 52, tail=(800, by - 300))
    elif new:
        say(c, 800, 960, '...', 60, tail=(800, by - 300))
    person(c, 560, 1500, 0.8, MAYA, arms=(4, 4), expr='smile', look=-0.6 if silent else 0.4, t=t, seed=4)
    k = ease(clamp((t - x.T[0]) / 1.3))
    person(c, 120 + 240 * k, 1760, 1.05, HAROLD, walk=t * 6 if 0 < k < 1 else None,
           expr='shock' if silent else 'worried', look=0.7, t=t, seed=2)


def voice(c, t, x):
    shelter_bg(c, blur=10)
    ghost = ramp(t, x.T[1], 0.8)                        # "In his wife's voice."
    if ghost > 0:
        glow(c, 900, 1100, 500, '#FFE2A8', 0.3 * ghost)
        person(c, 910, 1650, 1.1, WIFE, arms=(4, 4), expr='smile', look=-0.4, t=t, alpha=0.42 * ghost, blink=False)
    by = perch_stand(c, 800, 2100, 2.0, bar_y=1620)
    parrot(c, 800, by, 3.0, t=t, talk=beak(t, talking(t, x, (0,))), look=-0.5)
    a = ramp(t, x.T[0] - 0.05, 0.15)
    say(c, 500, 860, 'Hello, Harold.', 80, a=a, tail=(700, 1180), tf='serifi', glow_a=0.35 * ghost)
    person(c, 240, 2180, 1.6, HAROLD, arms=(4, 4), expr='cry', look=0.8, t=t, seed=2)


def home(c, t, x):
    room(c, ('#C98A5A', '#8A5A3A'), ('#6A4A34', '#4A3424'), floor_y=1520)
    window(c, 560, 420, 420, 560, sky=('#F6B87A', '#F8DCA8'), frame='#4A3020', rays=1.0)
    circ(c, 860, 820, 70, '#FFE7B0', 0.9)
    rect(c, 140, 520, 240, 180, '#4A3020')
    rect(c, 156, 536, 208, 148, '#FBF8EE')
    text(c, NUMBER, 260, 622, 30, '#2A3A6A', tf='serifi')
    armchair(c, 330, 1740, '#7A4A3A', 380)
    person(c, 330, 1740, 1.05, HAROLD, sit=True, arms=(4, 4), expr='smile', look=0.7, t=t, seed=2)
    armchair_front(c, 330, 1740, '#7A4A3A', 380)
    by = perch_stand(c, 760, 1700, 1.2)
    parrot(c, 760, by, 1.6, t=t, look=0.6)
    oval(c, 600, 1420, 80, 16, '#5A3E2A')
    rect(c, 592, 1420, 16, 300, '#4A3020')
    c.save()
    c.translate(600, 1340)
    rect(c, -60, -80, 120, 160, '#3A2A1E')
    c.save()
    c.clipRect(R(-50, -70, 100, 140))
    grect(c, -50, -70, 100, 140, ['#E8D6B4', '#C9A87A'])
    person(c, 0, 230, 0.42, WIFE, arms=(4, 4), expr='smile', t=t, blink=False)
    c.restore()
    c.restore()


SCENES = {
    'outside': dict(draw=outside, cam=(1.0, 1.05, 540, 1100), cap_y=820),
    'perch': dict(draw=perch, cam=(1.0, 1.06, 600, 1300), cap_y=560),
    'digits': dict(draw=digits, cam=(1.0, 1.04, 540, 1100), cap_y=520),
    'unknown': dict(draw=unknown, cam=(1.0, 1.06, 540, 1250), cap_y=600),
    'schoolyard': dict(draw=schoolyard, cam=(1.0, 1.06, 760, 1150), cap_y=760),
    'staff': dict(draw=staff, cam=(1.0, 1.05, 540, 1300), cap_y=700),
    'copies': dict(draw=copies, cam=(1.0, 1.03, 540, 1100), cap_y=640),
    'volunteer': dict(draw=volunteer, cam=(1.0, 1.05, 540, 1300), cap_y=760),
    'notebook': dict(draw=notebook, cam=(1.0, 1.06, 540, 1200), cap_y=600),
    'dial': dict(draw=dial, cam=(1.0, 1.04, 540, 1300), cap_y=640),
    'harold': dict(draw=harold, cam=(1.0, 1.06, 640, 1150), cap_y=760),
    'call': dict(draw=call, cam=(1.0, 1.0, 540, 960), cap_y=700),
    'memory': dict(draw=memory, cam=(1.18, 1.26, 540, 1330), cap_y=700),
    'window': dict(draw=window_, cam=(1.0, 1.05, 600, 1150), cap_y=700),
    'search': dict(draw=search, cam=(1.0, 1.05, 540, 1200), cap_y=1020),
    'drive': dict(draw=drive, cam=(1.0, 1.03, 540, 1300), cap_y=700),
    'arrive': dict(draw=arrive, cam=(1.0, 1.06, 600, 1300), cap_y=760),
    'voice': dict(draw=voice, cam=(1.0, 1.06, 640, 1150), cap_y=640),
    'home': dict(draw=home, cam=lambda t, x: (1.12 - 0.12 * ease(clamp(t / x.dur)), 540, 1200), cap_y=1080),
}
