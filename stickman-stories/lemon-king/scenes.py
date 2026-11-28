"""The Lemon King: one draw function per scene, plus each scene's camera (the SCENES table at the end).

Ball-head format: the whole 1080 x 1920 frame shows, the word captions sit at y = 1500, and there's no title card.
draw(c, t, x): t is seconds since the scene started; x.T / x.E are its lines' start and end (scene-relative). Beat
offsets inside a line (x.T[0] + 0.85 and so on) are the caption starts that build.py prints in timeline.json.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'ballhead-kit'))
from ballhead_kit import *  # noqa: E402,F401,F403

YOU = dict(top='#F2C230', hat='cap', hat_col='#4E9A4E', label='YOU', blush=True)
KEVIN = dict(top='#3C6EE0', hat='cap', hat_col='#E84A3A', label='KEVIN', blush=True)
KIDS = [dict(top='#E8873A', hat='beanie', hat_col='#7A4FB8', blush=True),
        dict(top='#4E9A4E', hair='#5A3A24', blush=True),
        dict(top='#C8343A', hat='cap', hat_col='#2E5A9A', blush=True),
        dict(top='#7A4FB8', hat='flatcap', hat_col='#C9A15A', blush=True),
        dict(top='#2E9A8A', hat='beanie', hat_col='#E84A3A', blush=True)]
CLERK = dict(top='#4E7A9A', outfit='apron', hat='cap', hat_col='#4E9A4E', label='MART', mustache='walrus')
KEVIN_STAND = dict(awning=('#3C6EE0', '#FFFFFF'), wood='#E8E8F0', sign_col='#FFFFFF', ink='#3C6EE0')


def maple_bg(c, t, blur=7, side=0, far=None, sky_cols=('#4E9AE0', '#D6ECF8'), sun=(860, 360)):
    """Maple Street: sky, houses and trees behind (blurred), lawn, sidewalk and road. far='kevin' adds Kevin's
    stand with a crowd across the street."""
    backdrop(c, ('sky',) + tuple(sky_cols) + tuple(sun), lambda cc: sky(cc, sky_cols[0], sky_cols[1], 1200, sun=sun))
    clouds(c, t)

    def far_layer(cc):
        with dof(cc, blur):
            for k, (hx, wall, roof) in enumerate(((150, '#E8D8B0', '#8A4A3A'), (560, '#D8E4EE', '#4A5A7A'),
                                                  (960, '#F0D0C0', '#7A3A3A'))):
                house(cc, hx + side, 1180, 380, 300, wall, roof)
            for tx in (-40, 360, 760, 1160):
                tree(cc, tx + side, 1210, 0.7)
            if far == 'kevin':
                stand(cc, 820, 1250, 0.4, sign='LEMONADE', price='', **KEVIN_STAND)
                for k in range(6):
                    ball(cc, 700 - k * 70, 1262, 0.36, KIDS[k % 5], look=(0.7, 0), t=0.3, seed=k)
        street(cc)
    backdrop(c, ('street', blur, side, far), far_layer)


def held_cup(c, p, s, side='r'):
    hx, hy = p['hand_' + side]
    cup(c, hx, hy + 20 * s, 0.62 * s)


# ---------------------------------------------------------------- scenes
def you(c, t, x):
    maple_bg(c, t, blur=14)
    wave = ramp(t, x.T[0] + 0.45, 0.25)                 # "years old,"
    p = ball(c, 540, 1960, 2.1, YOU, arms=(10, (40, 160 - 10 * math.sin(t * 8) * wave)), expr='grin',
             look=(0.12, 0.05), t=t)
    held_cup(c, p, 2.1)


def stand_(c, t, x):
    maple_bg(c, t)
    sign(c, 120, 1300, 230, 70, 'MAPLE ST', bg='#3E8A4E', ink='#FFFFFF')
    ball(c, 540, 1560, 0.95, YOU, arms=(10, 10), expr='grin', look=(0.1, 0), t=t)
    stand(c, 540, 1560)
    for k in range(3):
        cup(c, 400 + k * 60, 1322, 0.6)
    jar(c, 690, 1322, 0.6, fill=0.25)


def line_(c, t, x):
    maple_bg(c, t)
    ball(c, 760, 1560, 0.95, YOU, arms=(10, 10), expr='happy', look=(-0.3, 0), t=t)
    stand(c, 760, 1560)
    drop = clamp((t - x.T[0] - 0.15) / 0.3)             # a coin drops into the jar on "a cup."
    jar(c, 640, 1322, 0.6, fill=0.35 if drop >= 1 else 0.3)
    if 0 < drop < 1:
        coin(c, 640, 1060 + 180 * drop * drop, 22, edge=math.cos(drop * 9))
    cup(c, 860, 1322, 0.6)
    for k in range(5):                                  # "A line every day."
        kx = 470 - k * 165
        bob = -abs(math.sin(t * 6 + k)) * 6
        p = ball(c, kx, 1660 + bob, 0.82, KIDS[k], arms=(8, (30, -150)), expr='smile', look=(0.6, 0), t=t, seed=k)
        coin(c, p['hand_r'][0], p['hand_r'][1] - 8, 14)


def line_cam(t, x):
    return keys(t, [(0, 2.3, 640, 1230, 540, 1000), (x.T[0] + 1.1, 2.3, 640, 1230, 540, 1000),
                    (x.T[0] + 1.55, 1.18, 500, 1260, 540, 1250), (x.dur, 1.22, 500, 1260, 540, 1250)])


def kevin(c, t, x):
    maple_bg(c, t, side=260, sky_cols=('#3E8AD8', '#CFE6F6'))
    u = eout(ramp(t, x.T[0] + 0.55, 0.4))               # "opens a stand"
    dy = 520 * (1 - u)
    ball(c, 540, 1560 + dy, 1.0, KEVIN, arms=((15, -80), (15, -80)), expr='cool', look=(-0.15, 0), t=t)
    stand(c, 540, 1560 + dy, 1.06, sign='LEMONADE', price='', **KEVIN_STAND)
    if u > 0.9:
        for k in range(3):
            line(c, 260 + k * 280, 860 - 20 * math.sin(t * 5 + k), 300 + k * 280, 800 - 20 * math.sin(t * 5 + k),
                 '#FFFFFF', 6, 0.8)


def neon_(c, t, x):
    maple_bg(c, t, side=260, sky_cols=('#3E8AD8', '#CFE6F6'))
    on = t > x.T[0] + 1.0                               # "A neon sign." (pop at +1.2)
    fl = 1.0 if t > x.T[0] + 1.35 else (1.0 if int(t * 20) % 3 else 0.15)
    line(c, 300, 750, 300, 820, INK, 6)
    line(c, 780, 750, 780, 820, INK, 6)
    rrect(c, 250, 580, 580, 170, 30, '#1A1A24')
    rrect(c, 250, 580, 580, 170, 30, INK, sw=5)
    if on:
        neon(c, 'LEMONADE', 540, 697, 96, '#FF4FA0', flicker=fl)
        glow(c, 540, 665, 420, '#FF4FA0', 0.25 * fl)
    else:
        text(c, 'LEMONADE', 540, 697, 96, '#3A3A48')
    ball(c, 540, 1560, 1.0, KEVIN, arms=(10, (40, 160)), expr='cool', look=(-0.15, 0), t=t)
    stand(c, 540, 1560, 1.06, sign='LEMONADE', price='', **KEVIN_STAND)
    big = eout(ramp(t, x.T[0] + 0.05, 0.25))            # "Bigger cups."
    cup(c, 760, 1312, 0.55)
    if big > 0:
        cup(c, 380, 1312, 1.7 * big)
    pr = t - x.T[0] - 1.69                              # "Twenty-five cents."
    if pr > 0:
        k = eout(clamp(pr / 0.15))
        c.save()
        c.translate(830, 1180)
        c.rotate(-12)
        c.scale(1.6 - 0.6 * k, 1.6 - 0.6 * k)
        ball_shade(c, 0, 0, 92, '#FFFFFF', a=clamp(pr / 0.06))
        text(c, '25¢', 0, 26, 76, '#C8343A', clamp(pr / 0.06))
        c.restore()


def tumbleweed(c, x, y, r, t):
    c.save()
    c.translate(x, y)
    c.rotate(t * 400)
    rng = random.Random(4)
    for k in range(14):
        a0 = rng.random() * 360
        q = skia.Path()
        q.addArc(R(-r * rng.uniform(0.5, 1), -r * rng.uniform(0.5, 1), r * 1.6, r * 1.6), a0, 200)
        c.drawPath(q, P('#9A7A4A', sw=4))
    c.restore()


def empty(c, t, x):
    maple_bg(c, t, far='kevin')
    ball(c, 540, 1560, 0.95, YOU, arms=(10, 10), expr='sad', look=(0.35, 0), t=t)
    stand(c, 540, 1560)
    jar(c, 690, 1322, 0.6, fill=0.0)
    for k in range(3):
        cup(c, 400 + k * 60, 1322, 0.6, full=1.0)
    u = (t - 0.1) / 1.0                                 # "Your line is gone."
    tumbleweed(c, -100 + 1300 * u, 1590 - abs(math.sin(u * 9)) * 40, 46, t)


def think(c, t, x):
    maple_bg(c, t, blur=14, far='kevin')
    ball(c, 460, 1960, 2.0, YOU, arms=((15, -95), (15, -95)), expr='determined', look=(0.25, 0), t=t)
    k = eout(ramp(t, x.T[0] + 0.85, 0.2))               # "your price."
    c.save()
    c.translate(880, 1080)
    c.rotate(10)
    c.scale(0.6 + 0.4 * k, 0.6 + 0.4 * k)
    ball_shade(c, 0, 0, 130, '#FFFFFF', a=k)
    text(c, '50¢', 0, 36, 110, '#2E8A4E', k)
    c.restore()


def room_bg(c, wall=('#F4C9A8', '#E8B090'), floor=('#B88A5E', '#8A6440')):
    grect(c, -500, -500, W + 1000, 1700, list(wall))
    grect(c, -500, 1200, W + 1000, 1300, list(floor))
    rect(c, 620, 420, 340, 400, '#FFFFFF')
    grect(c, 640, 440, 300, 360, ['#8ACBEF', '#CFE8F6'])
    line(c, 790, 440, 790, 800, '#FFFFFF', 12)
    line(c, 640, 620, 940, 620, '#FFFFFF', 12)
    rect(c, 620, 420, 340, 400, INK, sw=4)


def piggy_(c, t, x):
    room_bg(c)
    box3d(c, 120, 1500, 840, 60, 160, '#B07A46')
    rect(c, 160, 1500, 30, 300, '#8A5A30')
    rect(c, 900, 1500, 30, 300, '#8A5A30')
    hit = x.T[0] + 0.5                                  # "your savings," (the crack is the gavel at +0.5)
    brk = ease(clamp((t - hit) / 0.35))
    piggy(c, 520, 1450, 1.5, broken=brk)
    if t < hit:
        sw = ease(clamp((t - hit + 0.45) / 0.45))
        c.save()
        c.translate(820, 700)
        c.rotate(-60 + 70 * sw)
        rect(c, -12, 0, 24, 380, '#8A5A30')
        rect(c, -12, 0, 24, 380, INK, sw=4)
        rrect(c, -70, 380, 140, 70, 12, '#8A9098')
        rrect(c, -70, 380, 140, 70, 12, INK, sw=4)
        c.restore()
    if brk > 0:
        rng = random.Random(9)
        u = t - hit
        for k in range(26):
            vx, vy = rng.uniform(-700, 700), rng.uniform(-1300, -500)
            cx_, cy_ = 520 + vx * u, 1300 + vy * u + 1600 * u * u
            if cy_ < 1500:
                coin(c, cx_, cy_, 22, edge=math.cos(u * 12 + k))
            else:
                coin(c, 520 + vx * min(u, 0.9) * 0.6, 1480 - (k % 3) * 6, 22, edge=0.3)


def store_bg(c, empty_bin=False, lemons=1.0):
    grect(c, -500, -500, W + 1000, 1700, ['#D8EEE2', '#B8D8C8'])
    for k in range(5):
        rect(c, 40 + k * 220, 280, 160, 18, '#FFFFFF')
        glow(c, 120 + k * 220, 290, 130, '#FFFFFF', 0.3)
    grect(c, -500, 1250, W + 1000, 1300, ['#E8E4DC', '#C9C2B6'])
    for k in range(-6, 14):
        line(c, 540 + k * 40, 1250, 540 + k * 160, 2400, '#B8B0A2', 3)
    def shelves(cc):
        with dof(cc, 6):
            shelf(cc, -260, 1260, 520, 700, rows=4, seed=3)
            shelf(cc, 860, 1260, 520, 700, rows=4, seed=5)
    backdrop(c, ('shelves',), shelves)
    sign(c, 540, 560, 360, 90, 'PRODUCE', bg='#4E9A4E', ink='#FFFFFF', post=False)
    box3d(c, 330, 1380, 420, 160, 120, '#8A5A30')
    if not empty_bin and lemons > 0:
        rng = random.Random(6)
        n = int(26 * lemons)
        for k in range(n):
            row = k // 7
            lemon(c, 380 + (k % 7) * 52 + (row % 2) * 24 + rng.uniform(-6, 6), 1205 - row * 30, 0.55,
                  rng.uniform(-25, 25))
    sign(c, 540, 1100 if not empty_bin else 1130, 300, 70, 'LEMONS', bg='#F6F0DE', ink='#2E5A2E', post=False)


def store(c, t, x):
    take = clamp((t - x.T[0] - 0.35) / 1.7)             # "every lemon in the grocery store."
    store_bg(c, lemons=1 - take)
    k = ease(clamp(t / 1.0))
    yx = -120 + 330 * k
    ball(c, yx, 1700, 0.95, YOU, arms=((60, 20), (60, 20)), walk=t * 9 if k < 1 else None, expr='grin',
             look=(0.5, 0), t=t)
    pile = take

    def load(cc):
        rng = random.Random(2)
        for j in range(int(30 * pile)):
            lemon(cc, -120 + rng.random() * 250, -270 - (j // 8) * 34 - rng.random() * 10, 0.5, rng.uniform(-30, 30))
    cart(c, yx + 330, 1700, 1.0, load=load)
    if 0 < take < 1:
        rng = random.Random(11)
        for j in range(5):
            u = (take * 6 + j / 5) % 1.0
            sx_, sy_ = 540 + rng.uniform(-100, 100), 1200
            ex_, ey_ = yx + 330, 1420
            lemon(c, sx_ + (ex_ - sx_) * u, sy_ + (ey_ - sy_) * u - 300 * math.sin(math.pi * u), 0.5, u * 400)
    ball(c, 920, 1640, 0.85, CLERK, arms=(10, 10), expr='shock' if take > 0.3 else 'neutral', look=(-0.6, 0), t=t,
         seed=4)


def out(c, t, x):
    maple_bg(c, t, side=260, sky_cols=('#F2A872', '#F8DCB4'), sun=(220, 900))
    shock = t > x.T[0] + 1.55                           # "Kevin runs out."
    ball(c, 540, 1560, 1.0, KEVIN, arms=(10, 10), expr='shock' if shock else 'neutral', look=(0, 0.6), t=t)
    stand(c, 540, 1560, 1.06, sign='LEMONADE', price='', **KEVIN_STAND)
    crate(c, 420, 1330, 220, 110, 70)
    if shock:
        sweat(c, 650, 900, 1.4, ramp(t, x.T[0] + 1.6, 0.2))
    for k in range(2):                                  # customers waiting at the side
        ball(c, 120 - k * 170, 1720, 0.8, KIDS[k], arms=(8, 8), expr='neutral', look=(0.6, 0), t=t, seed=k)


def soldout(c, t, x):
    store_bg(c, empty_bin=True)
    s0 = t - x.T[0] - 0.85                              # "...to the store."
    if s0 > 0:
        k = eout(clamp(s0 / 0.15))
        c.save()
        c.translate(430, 1250)
        c.rotate(-12)
        c.scale(1.5 - 0.5 * k, 1.5 - 0.5 * k)
        rrect(c, -230, -60, 460, 120, 16, '#C8343A')
        rrect(c, -230, -60, 460, 120, 16, INK, sw=5)
        text(c, 'SOLD OUT', 0, 30, 84, '#FFFFFF')
        c.restore()
    mad = t > x.T[0] + 1.36                             # "Empty."
    ball(c, 800, 1900, 1.3, KEVIN, arms=(10, 10) if not mad else (60, 60),
         expr='mad' if mad else ('shock' if s0 > 0 else 'neutral'), look=(-0.35, 0), t=t)


def buy(c, t, x):
    maple_bg(c, t)
    ball(c, 650, 1560, 0.95, YOU, arms=(10, (40, -160)) if t > x.T[0] + 1.6 else (10, 10), expr='smug',
         look=(-0.4, 0), t=t)
    stand(c, 650, 1560, sign='LEMONS', price='$2', awning=('#4E9A4E', '#FFFFFF'))
    for k in range(3):
        crate(c, 470 + k * 120, 1330 - (k == 1) * 0, 110, 70, 40, lemons=4)
    give = ease(ramp(t, x.T[0] + 0.6, 0.4))             # "buys his lemons"
    p = ball(c, 250, 1720, 0.95, KEVIN, arms=(10, (90 - 10 * give, 20)), expr='angry', look=(0.6, 0), t=t, seed=2)
    hx, hy = p['hand_r']
    for k in range(3):
        coin(c, hx + 10, hy - 14 - k * 10, 18, edge=0.6)


def price(c, t, x):
    maple_bg(c, t, blur=16)
    box3d(c, 60, 1520, 960, 120, 180, '#C98A4E')
    for k in range(int(9 * clamp((t - x.T[0]) / 0.5))):
        coin(c, 200 + (k % 3) * 18, 1420 - k * 22, 52, edge=0.25)
    lemon(c, 580, 1270, 4.2, -8, leaf=True)
    sw = math.sin(t * 4) * 6
    c.save()
    c.translate(700, 830)
    c.rotate(sw - 8)
    line(c, -150, -150, 0, 0, '#8A6A4A', 5)
    rrect(c, -14, -14, 290, 160, 22, '#FFFFFF')
    rrect(c, -14, -14, 290, 160, 22, INK, sw=6)
    circ(c, 14, 14, 13, INK, sw=4)
    text(c, '$2', 130, 108, 122, '#2E8A4E')
    c.restore()


def summer(c, t, x):
    maple_bg(c, t, sky_cols=('#2E7AD8', '#BFE2F8'), sun=(880, 330))

    def stands(cc):
        with dof(cc, 4):
            for k, aw in enumerate((('#E84A3A', '#FFFFFF'), ('#7A4FB8', '#FFFFFF'), ('#3C6EE0', '#FFFFFF'),
                                    ('#E8873A', '#FFFFFF'))):
                stand(cc, 140 + k * 270, 1290, 0.32, awning=aw, sign='', price='')
    backdrop(c, ('far stands',), stands)
    for k in range(6):
        crate(c, 560 + (k % 3) * 150, 1560 - (k // 3) * 110, 140, 100, 50, lemons=4 if k >= 3 else 0)
    ball(c, 900, 1700, 0.9, YOU, arms=(10, (30, 150)), expr='grin', look=(-0.4, 0), t=t)
    n = 1 + int(4 * clamp((t - x.T[0] - 1.2) / 1.8))    # "every stand on Maple Street"
    for k in range(n):
        p = ball(c, 430 - k * 120, 1760, 0.75, KIDS[k], arms=((30, -150), (30, -150)), expr='smile',
                 look=(0.5, 0), t=t, seed=k)
        crate(c, p['hand_l'][0] - 50, p['hand_l'][1] + 40, 110, 60, 30, lemons=2)
    rect(c, 262, 1150, 16, 380, '#6B4A2E')
    chart(c, 90, 1180, 360, 280, u=clamp((t - x.T[0] - 0.3) / 3.0))


def kid(c, t, x):
    maple_bg(c, t, sky_cols=('#E88A5A', '#F8CC9A'), sun=(200, 1000))
    ball(c, 540, 1560, 0.95, YOU, arms=(10, (60, 150)), expr='smug', look=(0.3, 0), t=t)
    down = ease(ramp(t, x.T[0] + 0.97, 0.5))            # "kid anymore."
    c.save()
    c.translate(540, 1560)
    rect(c, -198, -680, 16, 680, '#8A5A30')
    rect(c, 182, -680, 16, 680, '#8A5A30')
    box3d(c, -210, 0, 420, 240, 70, '#C98A4E')
    c.restore()
    c.save()
    c.translate(540 + 120 * down, 1344 + 300 * down)
    c.rotate(25 * down)
    rrect(c, -170, -56, 340, 110, 12, '#F6F0DE')
    rrect(c, -170, -56, 340, 110, 12, INK, sw=3.5)
    text(c, 'LEMONADE', 0, 18, 56, '#2E5A2E')
    c.restore()


def king(c, t, x):
    grect(c, -500, -500, W + 1000, H + 1000, ['#1A1430', '#2E1E40'])
    neon(c, 'LEMON KING', 540, 520, 120, '#FFD83A')
    glow(c, 540, 480, 520, '#FFD83A', 0.22)
    for k in range(5):
        crate(c, 100 + k * 180, 1830, 160, 120, 60, lemons=3)
    throne(c, 540, 1700, 1.1, '#B8283A')
    crown_at = x.T[0] + 0.45                            # "Lemon King." (ding at +0.55)
    u = ease(clamp((t - crown_at + 0.35) / 0.35))
    p = ball(c, 540, 1690, 1.15, dict(YOU, hat=None), sit=True, arms=(30, (40, 150)),
             expr='happy' if t > crown_at else 'grin', look=(0, 0), t=t)
    hx, hy = p['head']
    crown(c, hx, hy - 610 * (1 - u), 1.15, t)
    if t > crown_at:
        glow(c, hx, hy - 160, 260, '#FFE680', 0.35 * (1 - ramp(t, crown_at + 0.2, 0.6)) + 0.1)
    rng = random.Random(3)
    for k in range(18):
        cx_ = rng.random() * W
        cy_ = (rng.random() * 2200 + t * (500 + rng.random() * 300)) % 2200 - 200
        coin(c, cx_, cy_, 26, edge=math.cos(t * 6 + k))
    lemon(c, p['hand_r'][0], p['hand_r'][1] - 30, 0.8, -20, leaf=True)


SCENES = {
    'you': dict(draw=you, cam=(1.0, 1.06, 540, 1000)),
    'stand': dict(draw=stand_, cam=(1.28, 1.36, 540, 1240)),
    'line': dict(draw=line_, cam=line_cam),
    'kevin': dict(draw=kevin, cam=(1.26, 1.32, 540, 1240)),
    'neon': dict(draw=neon_, cam=(1.2, 1.26, 540, 1080)),
    'empty': dict(draw=empty, cam=(1.22, 1.3, 540, 1250)),
    'think': dict(draw=think, cam=(1.0, 1.05, 540, 1000)),
    'piggy': dict(draw=piggy_, cam=(1.55, 1.62, 560, 1300)),
    'store': dict(draw=store, cam=(1.12, 1.17, 500, 1380)),
    'out': dict(draw=out, cam=(1.26, 1.34, 520, 1250)),
    'soldout': dict(draw=soldout, cam=(1.0, 1.06, 540, 1200)),
    'buy': dict(draw=buy, cam=(1.2, 1.26, 470, 1320)),
    'price': dict(draw=price, cam=(1.0, 1.08, 600, 1300)),
    'summer': dict(draw=summer, cam=(1.08, 1.12, 540, 1330)),
    'kid': dict(draw=kid, cam=(1.25, 1.32, 540, 1240)),
    'king': dict(draw=king, cam=(1.0, 1.06, 540, 1200)),
}
