"""stick_kit: the stick-legged people and the lighting of the Sticks & Stories Shorts, drawn with skia-python.

The look copies the story Shorts GJ picked as references: big round peach heads with dot eyes, short brows and a small
mouth; a cap of hair; a narrow block of a torso in a plain colour (a suit with a white V and a tie, a school blazer with
a red bow, a hoodie, a cardigan); tube arms with round hands; and two thin stick legs with small black shoes. Rooms are
flat colour with soft gradients, warm lamp cones, window light and a heavy vignette; background people can be blurred.

  person(c, x, y, s=1.0, L=None, arms=(4, 4), walk=None, sit=False, expr='neutral', look=0.0, t=0.0, seed=0,
         hold=None, back=False, alpha=1.0) -> dict of points (head, hand_l, hand_r, hip)
    (x, y) is between the feet. At s = 1 a person is about 660 px tall, with a 72 px head radius.
    arms: (left, right), each an angle in degrees (0 hangs down, 90 points straight out, 180 straight up) or
          (upper, lower) for a bent arm. walk: a phase in radians (legs and arms swing). sit: knees forward.
    L: skin, hair (short, bob, long, bun, grey, bald, buzz), hair_col, top, pants, shoe, suit (tie colour: a white V
       and a tie), bow (school bow colour), skirt (colour), dress (colour: a dress instead of top and trousers),
       hood, cardigan, apron, glasses, beard, mustache, blush (default on), cane
    expr: neutral, smile, grin, sad, worried, angry, shock, smug, cry, sleep, talk (the mouth moves with t), and
          <expr>_talk (that face's brows and eyes with a moving mouth, e.g. worried_talk, cry_talk)
    Returns the hands, head and hip in the caller's coordinates (so props can be drawn at the hands under any camera).
  student(...) a pupil at a school desk; held_book(c, pts, ...) a book in both hands (arms=BOOK_ARMS);
  bubble(...) speech and thought bubbles; clock(...); door(...); sweat(...); keys(t, ...) camera keyframes
  dog(c, x, y, s, ...), parrot(c, x, y, s, ...), cone(...), blurred(c, radius) (a context manager), room(...)
"""
import contextlib
import math
import os
import sys

import skia

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'kids-songs', 'storytime-kit'))
from storytime_kit import (W, H, P, R, rect, rrect, circ, oval, line, poly, grect, lgrad, rgrad, mix, dk, lt,  # noqa: E402,F401
                           clamp, ease, eout, ramp, text, glow, vignette, wrap)

# ---------------------------------------------------------------- settings
SKIN = dict(peach='#F4D2B2', light='#F6D9BE', tan='#DDA67C', brown='#A9714B', dark='#6E4630')
INK = '#231B17'                      # eyes, brows, mouth
SHOE = '#18171B'
HEAD_R, HEAD_Y = 72, -598            # head radius and centre height at s = 1
TORSO = (-68, -520, 136, 278)         # x, y, w, h of the torso block
SHOULDER, HIP = (-55, -498), -246     # left shoulder; hip height
ARM_W, ARM_LEN, HAND_R = 32, 250, 16
LEG_W, LEG_X = 13, 20                 # thin stick legs, set 20 px either side of centre
BLUSH = '#F09A8E'


def _limb(x0, y0, a, ln):
    r = math.radians(a)
    return x0 + ln * math.sin(r), y0 + ln * math.cos(r)


def _arm(c, side, spec, colr, skin, sleeve=1.0):
    """side -1 left, +1 right. spec: angle or (upper, lower). Returns the hand point (local)."""
    x0, y0 = side * -SHOULDER[0], SHOULDER[1]
    sgn = side
    if isinstance(spec, (tuple, list)):
        a1, a2 = spec
        ex, ey = _limb(0, 0, a1, ARM_LEN * 0.52)
        hx, hy = _limb(ex, ey, a2, ARM_LEN * 0.5)
        pts = [(x0, y0), (x0 + sgn * ex, y0 + ey), (x0 + sgn * hx, y0 + hy)]
    else:
        hx, hy = _limb(0, 0, spec, ARM_LEN)
        pts = [(x0, y0), (x0 + sgn * hx, y0 + hy)]
    q = skia.Path()
    q.moveTo(*pts[0])
    for p in pts[1:]:
        q.lineTo(*p)
    c.drawPath(q, P(colr, sw=ARM_W))
    hx_, hy_ = pts[-1]
    circ(c, hx_, hy_, HAND_R, skin)
    return hx_, hy_


def _hair_back(c, hs, hc):
    r = HEAD_R
    if hs == 'bob':
        rrect(c, -r - 8, HEAD_Y - r * 0.55, 2 * r + 16, r * 1.9, 26, hc)
    elif hs == 'long':
        q = skia.Path()
        q.moveTo(-r - 6, HEAD_Y - 10)
        q.lineTo(-r - 12, HEAD_Y + r * 2.1)
        q.lineTo(r + 12, HEAD_Y + r * 2.1)
        q.lineTo(r + 6, HEAD_Y - 10)
        q.close()
        c.drawPath(q, P(hc))
    elif hs == 'bun':
        circ(c, 0, HEAD_Y - r * 0.98, r * 0.36, hc)


def _hair_front(c, hs, hc):
    r = HEAD_R
    if hs in ('bald', None):
        return
    c.save()
    q = skia.Path()
    q.addCircle(0, HEAD_Y, r + 5)
    c.clipPath(q, skia.ClipOp.kIntersect, True)
    if hs == 'grey':
        c.drawRect(R(-r - 4, HEAD_Y - r - 4, 2 * r + 8, r * 0.62), P(hc))
    elif hs == 'buzz':
        c.drawRect(R(-r - 4, HEAD_Y - r - 4, 2 * r + 8, r * 0.58), P(hc, 0.85))
    else:
        edge = HEAD_Y - r * (0.28 if hs in ('bob', 'long') else 0.38)
        h = skia.Path()
        h.moveTo(-r - 6, HEAD_Y + (0.05 if hs in ('bob', 'long') else -0.2) * r)
        h.lineTo(-r * 0.78, edge)
        h.quadTo(0, edge - r * (0.06 if hs in ('bob', 'long') else 0.14), r * 0.78, edge)
        h.lineTo(r + 6, HEAD_Y + (0.05 if hs in ('bob', 'long') else -0.2) * r)
        h.lineTo(r + 6, HEAD_Y - r - 8)
        h.lineTo(-r - 6, HEAD_Y - r - 8)
        h.close()
        c.drawPath(h, P(hc))
    c.restore()
    if hs == 'grey':
        for k in range(7):
            a = math.radians(205 + 130 * k / 6)
            circ(c, math.cos(a) * r * 0.95, HEAD_Y + math.sin(a) * r * 0.95, r * 0.22, hc)


def _face(c, expr, look, t, seed, blink):
    talking = expr == 'talk' or expr.endswith('_talk')     # 'worried_talk': worried brows, moving mouth
    if expr.endswith('_talk'):
        expr = expr[:-5]
    gx = look * 10
    ey = HEAD_Y + 4
    closed = expr == 'sleep' or (blink and ((t * 0.27 + seed * 0.37) % 1.0) < 0.035)
    for sx in (-1, 1):
        ex = sx * 25 + gx
        if closed:
            line(c, ex - 8, ey + 1, ex + 8, ey + 1, INK, 4.5)
        elif expr == 'shock':
            circ(c, ex, ey, 9, '#FFFFFF')
            circ(c, ex, ey, 9, INK, sw=3)
            circ(c, ex, ey, 4, INK)
        else:
            circ(c, ex, ey, 7.2, INK)
            circ(c, ex - 2.2, ey - 2.4, 2.2, '#FFFFFF', 0.9)
        by = ey - 22
        yi, yo = dict(angry=(by + 7, by - 4), worried=(by - 5, by + 3), sad=(by - 4, by + 4), shock=(by - 8, by - 8),
                      cry=(by - 5, by + 4), smug=(by + 2, by - 2)).get(expr, (by, by - 1))
        line(c, ex - sx * 12, yi, ex + sx * 13, yo, INK, 4.5)     # inner end first
    mx, my = gx * 0.8, HEAD_Y + 38
    q = skia.Path()
    if talking:
        oval(c, mx, my + 3, 9, 2.5 + 6.5 * abs(math.sin(t * 13 + seed)), INK)
    elif expr == 'smile':
        q.moveTo(mx - 13, my - 2)
        q.quadTo(mx, my + 9, mx + 13, my - 2)
        c.drawPath(q, P(INK, sw=4))
    elif expr == 'grin':
        q.moveTo(mx - 17, my - 5)
        q.quadTo(mx, my + 18, mx + 17, my - 5)
        q.close()
        c.drawPath(q, P('#FFFFFF'))
        c.drawPath(q, P(INK, sw=3.5))
    elif expr in ('sad', 'worried', 'cry'):
        q.moveTo(mx - 11, my + 5)
        q.quadTo(mx, my - 4, mx + 11, my + 5)
        c.drawPath(q, P(INK, sw=4))
    elif expr == 'shock':
        oval(c, mx, my + 3, 8, 10, INK)
    elif expr == 'smug':
        q.moveTo(mx - 12, my + 1)
        q.quadTo(mx + 2, my + 6, mx + 13, my - 5)
        c.drawPath(q, P(INK, sw=4))
    else:
        line(c, mx - 10, my + 1, mx + 10, my + 1, INK, 4)
    if expr == 'cry':
        for sx in (-1, 1):
            yy = ey + 12 + ((t * 70 + sx * 13) % 40)
            oval(c, sx * 25 + gx, yy, 4, 6, '#8CC8F0', 0.85)


def person(c, x, y, s=1.0, L=None, arms=(4, 4), walk=None, sit=False, expr='neutral', look=0.0, t=0.0, seed=0,
           hold=None, back=False, alpha=1.0, blink=True):
    L = L or {}
    skin = L.get('skin', SKIN['peach'])
    hc = L.get('hair_col', '#1E1915')
    top = L.get('top', '#2E3A56')
    pants = L.get('pants', '#2A2A32')
    shoe = L.get('shoe', SHOE)
    hs = L.get('hair', 'short')
    if alpha < 1:
        c.saveLayerAlpha(None, int(255 * clamp(alpha)))
    c.save()
    c.translate(x, y)
    c.scale(s, s)
    al, ar = arms
    la = ra = 0.0
    bob = 0.0
    if walk is not None:
        sw = math.sin(walk)
        bob = -abs(math.cos(walk)) * 6
        la, ra = 16 * sw, -16 * sw
        al = (al + 12 * sw) if not isinstance(al, (tuple, list)) else (al[0] + 18 * sw, al[1] + 18 * sw)
        ar = (ar - 12 * sw) if not isinstance(ar, (tuple, list)) else (ar[0] - 18 * sw, ar[1] - 18 * sw)
    oval(c, 0, 2, 70, 12, '#000000', 0.18, blur=8)
    c.translate(0, bob)
    pts = {}
    # legs
    if sit:
        for sx in (-1, 1):
            line(c, sx * LEG_X, HIP + 110, sx * LEG_X + sx * 4, -10, pants, LEG_W)
            oval(c, sx * LEG_X + sx * 9, -6, 20, 9, shoe)
        c.translate(0, 110)
    elif L.get('dress'):
        for sx, ang in ((-1, la), (1, ra)):
            ex, ey = _limb(sx * LEG_X, -150, ang, 142)
            line(c, sx * LEG_X, -150, ex, ey, L.get('legs', skin), LEG_W)
            oval(c, ex + sx * 5, ey, 19, 8, shoe)
    else:
        for sx, ang in ((-1, la), (1, ra)):
            ex, ey = _limb(sx * LEG_X, HIP, ang, -HIP - 8)
            line(c, sx * LEG_X, HIP, ex, ey, pants, LEG_W)
            oval(c, ex + sx * 5, ey, 19, 8, shoe)
    if not back:
        _hair_back(c, hs, hc)
    # torso
    tx, ty, tw_, th = TORSO
    if L.get('dress'):
        dc = L['dress']
        rrect(c, tx, ty, tw_, 150, 22, dc)
        poly(c, [(tx + 6, ty + 130), (tx + tw_ - 6, ty + 130), (tx + tw_ + 34, -150), (tx - 34, -150)], dc)
    else:
        rrect(c, tx, ty, tw_, th, 22, top)
        if L.get('skirt'):
            poly(c, [(tx + 4, HIP - 30), (tx + tw_ - 4, HIP - 30), (tx + tw_ + 22, HIP + 76), (tx - 22, HIP + 76)],
                 L['skirt'])
            for k in range(1, 6):
                xx = tx - 22 + (tw_ + 44) * k / 6
                line(c, tx + 4 + (tw_ - 8) * k / 6, HIP - 26, xx, HIP + 72, dk(L['skirt'], 0.78), 2.5)
    if not back:
        if L.get('suit'):
            poly(c, [(-24, ty), (24, ty), (0, ty + 74)], '#F2F2F0')
            poly(c, [(0, ty + 8), (9, ty + 22), (6, ty + 104), (0, ty + 116), (-6, ty + 104), (-9, ty + 22)], L['suit'])
        if L.get('bow'):
            poly(c, [(-26, ty), (26, ty), (0, ty + 46)], '#F2F2F0')
            poly(c, [(0, ty + 16), (-22, ty + 6), (-22, ty + 30)], L['bow'])
            poly(c, [(0, ty + 16), (22, ty + 6), (22, ty + 30)], L['bow'])
            circ(c, 0, ty + 17, 6, dk(L['bow'], 0.8))
        if L.get('cardigan'):
            line(c, -14, ty + 6, -10, ty + th - 6, dk(top, 0.72), 4)
            line(c, 14, ty + 6, 10, ty + th - 6, dk(top, 0.72), 4)
            for k in range(3):
                circ(c, 18, ty + 70 + 50 * k, 4, dk(top, 0.6))
        if L.get('hood'):
            oval(c, 0, ty + 4, 50, 16, dk(top, 0.82))
            line(c, -12, ty + 12, -14, ty + 70, '#E4DED2', 3)
            line(c, 12, ty + 12, 14, ty + 70, '#E4DED2', 3)
        if L.get('apron'):
            rrect(c, -52, ty + 40, 104, 220, 10, L['apron'])
        if L.get('patch'):
            rrect(c, 20, ty + 110, 30, 26, 4, L['patch'])
        if L.get('badge'):
            rrect(c, 22, ty + 40, 40, 22, 3, L['badge'])
    sleeve = L.get('sleeve', top if not L.get('dress') else L['dress'])
    hl = _arm(c, -1, al, sleeve, skin)
    hr = _arm(c, 1, ar, sleeve, skin)
    rect(c, -13, ty - 26, 26, 30, dk(skin, 0.93))
    circ(c, 0, HEAD_Y, HEAD_R, skin, shader=rgrad(-20, HEAD_Y - 24, HEAD_R * 1.5, [lt(skin, 0.25), skin, dk(skin, 0.93)]))
    if back:
        c.save()
        q = skia.Path()
        q.addCircle(0, HEAD_Y, HEAD_R + 2)
        c.clipPath(q, skia.ClipOp.kIntersect, True)
        if hs not in ('bald',):
            c.drawRect(R(-HEAD_R - 4, HEAD_Y - HEAD_R - 4, 2 * HEAD_R + 8, HEAD_R * (2.1 if hs in ('bob', 'long') else 1.4)), P(hc))
        c.restore()
        if hs == 'bun':
            circ(c, 0, HEAD_Y - HEAD_R * 0.98, HEAD_R * 0.36, hc)
    else:
        if L.get('beard'):
            q = skia.Path()
            q.addArc(R(-HEAD_R, HEAD_Y - HEAD_R, 2 * HEAD_R, 2 * HEAD_R), 10, 160)
            q.close()
            c.drawPath(q, P(L.get('beard_col', hc), L.get('beard_a', 0.9)))
        if L.get('blush', True):
            for sx in (-1, 1):
                oval(c, sx * 42 + look * 8, HEAD_Y + 26, 12, 7, BLUSH, 0.28)
        _face(c, expr, look, t, seed, blink)
        _hair_front(c, hs, hc)
        if L.get('mustache'):
            q = skia.Path()
            q.moveTo(-20 + look * 8, HEAD_Y + 30)
            q.quadTo(look * 8, HEAD_Y + 18, 20 + look * 8, HEAD_Y + 30)
            q.quadTo(look * 8, HEAD_Y + 36, -20 + look * 8, HEAD_Y + 30)
            c.drawPath(q, P(L['mustache']))
        if L.get('glasses'):
            gx = look * 10
            for sx in (-1, 1):
                circ(c, sx * 25 + gx, HEAD_Y + 4, 15, '#2A2420', sw=3.5)
            line(c, -10 + gx, HEAD_Y + 2, 10 + gx, HEAD_Y + 2, '#2A2420', 3)
    if L.get('cane'):
        line(c, hr[0] + 4, hr[1], hr[0] + 30, 0 - (110 if sit else 0), '#6B4A2E', 9)
        q = skia.Path()
        q.addArc(R(hr[0] - 16, hr[1] - 22, 26, 30), 180, 180)
        c.drawPath(q, P('#6B4A2E', sw=9))
    if hold:
        c.save()
        c.translate(*hr)
        hold(c)
        c.restore()
    off = bob + (110 if sit else 0)      # points in the caller's coordinates (not the device's: a camera may be on)
    for k, p in (('hand_l', hl), ('hand_r', hr), ('head', (0, HEAD_Y)), ('hip', (0, HIP))):
        pts[k] = (x + s * p[0], y + s * (p[1] + off))
    pts['s'] = s
    pts['skin'] = skin
    c.restore()
    if alpha < 1:
        c.restore()
    return pts


# ---------------------------------------------------------------- animals
def dog(c, x, y, s=1.0, col='#D9A55A', t=0.0, flip=False, sit=False, wag=True, collar=None):
    """A flat golden dog standing (or sitting) with its feet at (x, y), facing right (flip faces left)."""
    c.save()
    c.translate(x, y)
    c.scale(-s if flip else s, s)
    oval(c, 0, 2, 120, 12, '#000000', 0.18, blur=8)
    d2 = dk(col, 0.8)
    w = math.sin(t * 9) * 12 if wag else 0
    q = skia.Path()
    q.moveTo(-110, -150)
    q.quadTo(-170, -200 + w, -160, -250 + w)
    c.drawPath(q, P(col, sw=18))
    if sit:
        oval(c, -30, -110, 90, 80, col)
        for lx in (-80, 10):
            rrect(c, lx, -60, 50, 60, 20, d2)
        rrect(c, 40, -150, 30, 150, 14, col)
        rrect(c, 70, -150, 30, 150, 14, d2)
        hy = -250
    else:
        for lx in (-95, -60, 55, 85):
            rrect(c, lx, -110, 24, 110, 10, d2 if lx in (-95, 55) else col)
        oval(c, 0, -150, 125, 58, col)
        hy = -205
    circ(c, 100, hy, 56, col)
    oval(c, 150, hy + 18, 40, 26, lt(col, 0.35))
    circ(c, 186, hy + 8, 10, '#1E1915')
    circ(c, 112, hy - 12, 7, '#1E1915')
    circ(c, 110, hy - 14, 2.2, '#FFFFFF')
    q = skia.Path()
    q.moveTo(70, hy - 40)
    q.quadTo(40, hy - 10, 56, hy + 40)
    q.quadTo(84, hy + 10, 92, hy - 34)
    q.close()
    c.drawPath(q, P(d2))
    if collar:
        line(c, 62, hy + 40, 96, hy + 52, collar, 12)
    c.restore()


def parrot(c, x, y, s=1.0, t=0.0, flip=False, talk=0.0, look=0.0):
    """A gray parrot perched with its feet at (x, y), facing left (flip faces right). talk 0..1 opens the beak."""
    c.save()
    c.translate(x, y)
    c.scale(-s if flip else s, s)
    bob = math.sin(t * 2.2) * 2
    c.translate(0, bob)
    tail = skia.Path()
    tail.moveTo(6, -40)
    tail.lineTo(44, 40)
    tail.lineTo(20, 46)
    tail.close()
    c.drawPath(tail, P('#D8343A'))
    oval(c, 0, -80, 40, 62, '#A3A8B0')
    oval(c, 14, -70, 26, 48, '#8B9098')
    for k in range(3):
        line(c, 4, -96 + 18 * k, 30, -86 + 18 * k, '#7C8189', 2.5, 0.6)
    circ(c, -12, -142, 34, '#B4B9C0')
    oval(c, -30, -140, 16, 14, '#E8EAEC')
    circ(c, -30 - look * 3, -146, 6.5, '#1E1915')
    circ(c, -32 - look * 3, -148, 2, '#FFFFFF')
    op = clamp(talk) * 10
    q = skia.Path()
    q.moveTo(-44, -150)
    q.quadTo(-72, -146, -58, -120 + op * 0.2)
    q.lineTo(-46, -132)
    q.close()
    c.drawPath(q, P('#2A2A30'))
    if op > 0:
        q2 = skia.Path()
        q2.moveTo(-46, -128)
        q2.quadTo(-60, -118 + op, -50, -112 + op)
        q2.lineTo(-42, -124)
        q2.close()
        c.drawPath(q2, P('#2A2A30'))
    for k in (-1, 1):
        line(c, k * 8, -22, k * 10, 0, '#55565E', 5)
    c.restore()


# ---------------------------------------------------------------- light and space
def cone(c, x, y, w0, w1, h, cl='#FFD9A0', a=0.25):
    """A lamp's light cone from a w0-wide top at (x, y) down to w1 wide, h tall, with a pool on the floor."""
    q = skia.Path()
    q.moveTo(x - w0 / 2, y)
    q.lineTo(x + w0 / 2, y)
    q.lineTo(x + w1 / 2, y + h)
    q.lineTo(x - w1 / 2, y + h)
    q.close()
    c.drawPath(q, P(cl, a, shader=lgrad(x, y, x, y + h, [(cl, 1.0), (cl, 0.25)]), blur=18))
    oval(c, x, y + h, w1 * 0.5, w1 * 0.09, cl, a * 0.9, blur=20)


def hanging_lamp(c, x, y, on=1.0, shade='#3A3430', cord_top=0):
    line(c, x, cord_top, x, y - 30, '#1E1A18', 4)
    q = skia.Path()
    q.moveTo(x - 64, y)
    q.lineTo(x - 22, y - 34)
    q.lineTo(x + 22, y - 34)
    q.lineTo(x + 64, y)
    q.close()
    c.drawPath(q, P(shade))
    oval(c, x, y, 64, 9, '#FFE9B8', on)
    if on > 0:
        glow(c, x, y + 10, 120, '#FFD9A0', 0.35 * on)


@contextlib.contextmanager
def blurred(c, radius=10.0):
    """Everything drawn inside the with-block is blurred (background people, far props)."""
    p = skia.Paint()
    p.setImageFilter(skia.ImageFilters.Blur(radius, radius))
    c.saveLayer(None, p)
    try:
        yield
    finally:
        c.restore()


def room(c, wall=('#5A4A42', '#3A302C'), floor=('#4A3A30', '#2E241E'), floor_y=1380, base='#2A201C'):
    """A plain room: a wall with a soft top-to-bottom gradient, a skirting line and a darker floor."""
    grect(c, -600, -300, W + 1200, floor_y + 300, list(wall))
    grect(c, -600, floor_y, W + 1200, H + 600 - floor_y, list(floor))
    rect(c, -600, floor_y - 10, W + 1200, 12, base)


def window(c, x, y, w, h, sky=('#F6E2C2', '#E9B98A'), frame='#2E2622', a=1.0, rays=0.0):
    """A window with light coming in; rays > 0 adds a soft beam falling to the right and down."""
    rect(c, x - 10, y - 10, w + 20, h + 20, frame, a)
    grect(c, x, y, w, h, list(sky), a=a)
    line(c, x + w / 2, y, x + w / 2, y + h, frame, 8, a)
    line(c, x, y + h * 0.45, x + w, y + h * 0.45, frame, 8, a)
    if rays > 0:
        q = skia.Path()
        q.moveTo(x, y)
        q.lineTo(x + w, y)
        q.lineTo(x + w + 520, y + h + 900)
        q.lineTo(x + 260, y + h + 900)
        q.close()
        c.drawPath(q, P(sky[0], 0.14 * rays, blur=30))


# ---------------------------------------------------------------- set pieces
def desk(c, x, y, w, h=170, top='#8A6244', front=None, legs=True):
    """A desk seen from the front: its top edge at y, centred on x."""
    front = front or dk(top, 0.82)
    rect(c, x - w / 2, y, w, 22, lt(top, 0.12))
    rect(c, x - w / 2 + 10, y + 22, w - 20, h - 22, front)
    if legs:
        for sx in (-1, 1):
            rect(c, x + sx * (w / 2 - 26) - 8, y + h, 16, 90, dk(top, 0.6))


def chalkboard(c, x, y, w, h, lines=(), col='#2F4A3A', size=40, a=1.0):
    rect(c, x - 14, y - 14, w + 28, h + 28, '#7A5A3A', a)
    grect(c, x, y, w, h, [lt(col, 0.06), col], a=a)
    for i, s in enumerate(lines):
        text(c, s, x + 40, y + 70 + i * size * 1.35, size, '#E8EEE8', 0.85 * a, tf='serifi', align='left')


def bookshelf(c, x, y, w, h, rows=4, seed=1, wood='#5A3E2A'):
    import random
    rng = random.Random(seed)
    rect(c, x, y, w, h, dk(wood, 0.8))
    rh = h / rows
    cols = ['#B8473A', '#3C6E9E', '#D9A441', '#4E7A5A', '#7A3B5E', '#C98F5A', '#5A5F8A', '#A8643A']
    for r in range(rows):
        yy = y + r * rh
        xx = x + 14
        while xx < x + w - 30:
            bw = 18 + rng.random() * 20
            bh = rh * (0.62 + rng.random() * 0.28)
            rect(c, xx, yy + rh - 14 - bh, bw, bh, rng.choice(cols))
            rect(c, xx + 3, yy + rh - 14 - bh + 12, bw - 6, 4, '#FFFFFF', 0.25)
            xx += bw + 3
        rect(c, x, yy + rh - 14, w, 14, wood)
    rect(c, x - 8, y - 12, w + 16, 14, wood)


def lockers(c, x, y, w, h, n=6, col='#5E7C96'):
    lw = w / n
    for i in range(n):
        lx = x + i * lw
        rect(c, lx + 3, y, lw - 6, h, col if i % 2 == 0 else dk(col, 0.92))
        for k in range(4):
            line(c, lx + 18, y + 30 + k * 12, lx + lw - 18, y + 30 + k * 12, dk(col, 0.7), 3)
        rect(c, lx + lw - 24, y + h * 0.5, 8, 40, dk(col, 0.6))


def armchair(c, x, y, col='#7A4A3A', w=330):
    """An armchair facing out, its seat front at y (draw the sitter between back and front calls)."""
    rrect(c, x - w / 2 + 30, y - 420, w - 60, 330, 40, dk(col, 0.9))


def armchair_front(c, x, y, col='#7A4A3A', w=330):
    rrect(c, x - w / 2 + 40, y - 130, w - 80, 120, 18, col)
    for sx in (-1, 1):
        rrect(c, x + sx * (w / 2 - 30) - 40, y - 250, 80, 250, 30, lt(col, 0.08))
    for sx in (-1, 1):
        rect(c, x + sx * (w / 2 - 50) - 8, y, 16, 40, dk(col, 0.6))


def rain(c, t, a=0.5, n=110, col='#BFD3EA', speed=1800, seed=3, x0=-200, x1=None, y0=-200, y1=None):
    import random
    rng = random.Random(seed)
    x1 = W + 200 if x1 is None else x1
    y1 = H + 200 if y1 is None else y1
    for i in range(n):
        x = x0 + rng.random() * (x1 - x0)
        ph = (rng.random() + t * speed / (y1 - y0)) % 1.0
        y = y0 + ph * (y1 - y0)
        line(c, x, y, x - 10, y + 46, col, 3, a)


def calendar(c, x, y, s, top, big, col='#C8343A', a=1.0):
    """A tear-off calendar page: a coloured header with top text, a big number or word below."""
    rrect(c, x - 110 * s, y, 220 * s, 250 * s, 14 * s, '#F4F0E6', a)
    rrect(c, x - 110 * s, y, 220 * s, 70 * s, 14 * s, col, a)
    rect(c, x - 110 * s, y + 50 * s, 220 * s, 20 * s, col, a)
    text(c, top, x, y + 50 * s, 38 * s, '#FFFFFF', a)
    text(c, big, x, y + 190 * s, 110 * s if len(str(big)) < 4 else 70 * s, '#2A2420', a)


def note(c, x, y, w, h, lines, size=46, rot=0.0, a=1.0, reveal=1.0, paper_col='#F6F0DE', ink='#2A3A6A'):
    """A handwritten note; reveal 0..1 shows the lines word by word."""
    c.save()
    c.rotate(rot, x + w / 2, y + h / 2)
    rect(c, x + 8, y + 14, w, h, '#000000', 0.25 * a, blur=10)
    rect(c, x, y, w, h, paper_col, a)
    for k in range(int(h / 56)):
        line(c, x + 30, y + 90 + k * 56, x + w - 30, y + 90 + k * 56, '#C9D3E6', 2, a)
    words = [(i, wd) for i, ln in enumerate(lines) for wd in ln.split()]
    shown = int(round(len(words) * clamp(reveal)))
    cur, k = {}, 0
    for i, wd in words[:shown]:
        cur.setdefault(i, []).append(wd)
    for i, ws in cur.items():
        text(c, ' '.join(ws), x + 44, y + 80 + i * size * 1.25, size, ink, a, tf='serifi', align='left')
    c.restore()


# ---------------------------------------------------------------- props held and drawn around people
BOOK_ARMS = ((20, -150), (20, -150))    # both hands together in front of the chest, for held_book()


def held_book(c, pts, s=1.0, col='#B8473A', kind='open', title=(), upside=False, art=None, w=240, h=150, a=1.0,
              tcol='#F4E6C8', hands=False):
    """A book in both hands of a person drawn with arms=BOOK_ARMS (pts is what person() returned).
    kind 'open': the outside of the open covers as a shallow V, front cover on the viewer's left; 'closed': the front
    cover. title: lines on the front cover; art(c): extra drawing centred on the front cover; upside=True turns the
    book over (the title then reads upside down). hands=True draws the hands again on top of it."""
    hx = (pts['hand_l'][0] + pts['hand_r'][0]) / 2
    hy = (pts['hand_l'][1] + pts['hand_r'][1]) / 2 + 40 * s
    c.save()
    c.translate(hx, hy)
    c.scale(s, s)
    if upside:
        c.rotate(180)
    if a < 1:
        c.saveLayerAlpha(None, int(255 * clamp(a)))
    if kind == 'open':
        for side in (-1, 1):
            poly(c, [(0, -h / 2), (side * w / 2, -h / 2 - 8), (side * w / 2, -h / 2 - 1), (0, -h / 2 + 7)], '#F1EAD8')
            poly(c, [(0, -h / 2 + 8), (side * w / 2, -h / 2), (side * w / 2, h / 2), (0, h / 2 + 8)],
                 col if side < 0 else dk(col, 0.88))
        line(c, 0, -h / 2 + 8, 0, h / 2 + 8, dk(col, 0.62), 6)
        cx, cw = -w / 4, w / 2
    else:
        w2, h2 = w * 0.62, h * 1.28
        rrect(c, -w2 / 2 + 5, -h2 / 2 + 7, w2, h2, 6, '#000000', 0.3, blur=6)
        rrect(c, -w2 / 2, -h2 / 2, w2, h2, 6, col)
        rect(c, -w2 / 2, -h2 / 2, 12, h2, dk(col, 0.75))
        cx, cw = 6, w2 - 12
    if art:
        c.save()
        c.translate(cx, 0)
        art(c)
        c.restore()
    size = min(24, cw / 6.5)
    for i, ln in enumerate(title):
        text(c, ln, cx, -8 + (i - (len(title) - 1) / 2) * size * 1.2, size, tcol, tf='serifb')
    if a < 1:
        c.restore()
    c.restore()
    if hands:
        for k in ('hand_l', 'hand_r'):
            circ(c, pts[k][0], pts[k][1], HAND_R * s, pts.get('skin', SKIN['peach']))


def school_desk(c, x, top, s=1.0, col='#B08458', legs='#55505A'):
    """A school desk seen from the front, its top edge at y = top; 300*s tall down to the floor."""
    w = 270 * s
    rect(c, x - w / 2, top, w, 18 * s, lt(col, 0.15))
    rect(c, x - w / 2 + 8 * s, top + 18 * s, w - 16 * s, 112 * s, dk(col, 0.84))
    for sx in (-1, 1):
        rect(c, x + sx * (w / 2 - 26 * s) - 6 * s, top + 130 * s, 12 * s, 170 * s, legs)


def student(c, x, y, s, L, desk_col='#B08458', back=False, desk=True, **kw):
    """A seated pupil with feet at (x, y) behind a school desk (seen from the back, the desk is in front of them)."""
    if desk and back:
        school_desk(c, x, y - 300 * s, s, desk_col)
    pts = person(c, x, y, s, L, sit=True, back=back, **kw)
    if desk and not back:
        school_desk(c, x, y - 300 * s, s, desk_col)
    return pts


def bubble(c, x, y, w, h, tx, ty, a=1.0, lines=3, fill=1.0, think=False, col='#FFFFFF', ink='#A39C90'):
    """A speech bubble, box (x, y, w, h), its tail ending at (tx, ty); think=True makes a cloud with three little
    circles instead. fill 0..1 draws that much of its grey 'words' (no real text: the caption says it)."""
    if a <= 0:
        return
    if think:
        for k in range(3):
            u = (k + 1) / 4
            circ(c, tx + (x + w / 2 - tx) * u * 0.8, ty + (y + h / 2 - ty) * u * 0.8, 8 + 6 * k, col, a)
        n = max(7, int((w + h) / 45))
        for k in range(n):
            an = 2 * math.pi * k / n
            circ(c, x + w / 2 + math.cos(an) * w * 0.4, y + h / 2 + math.sin(an) * h * 0.34, h * 0.3, col, a)
        oval(c, x + w / 2, y + h / 2, w * 0.44, h * 0.4, col, a)
    else:
        bx = clamp(tx, x + 60, x + w - 60)
        by = y + h - 2 if ty > y + h / 2 else y + 2
        rrect(c, x + 6, y + 10, w, h, min(h * 0.4, 44), '#000000', 0.22 * a, blur=10)
        poly(c, [(bx - 24, by), (bx + 24, by), (tx, ty)], col, a)
        rrect(c, x, y, w, h, min(h * 0.4, 44), col, a)
    for k in range(lines):
        ly = y + h * (k + 1) / (lines + 1)
        lw = (w - 100) * (1.0 if k < lines - 1 else 0.55)
        u = clamp(fill * lines - k)
        if u > 0:
            line(c, x + 50, ly, x + 50 + lw * u, ly, ink, 11, a)


def clock(c, x, y, r, hh=3.0, mm=0.0, face='#F2F0EA', rim='#3E3632'):
    """A wall clock showing hh:mm (fractional hours and minutes are fine, so it can spin)."""
    circ(c, x, y, r + 7, rim)
    circ(c, x, y, r, face)
    for k in range(12):
        an = math.radians(k * 30)
        line(c, x + math.sin(an) * r * 0.78, y - math.cos(an) * r * 0.78, x + math.sin(an) * r * 0.9,
             y - math.cos(an) * r * 0.9, '#6A625E', 3)
    am, ah = math.radians(mm * 6), math.radians((hh % 12) * 30 + mm * 0.5)
    line(c, x, y, x + math.sin(ah) * r * 0.5, y - math.cos(ah) * r * 0.5, '#2A2420', 6)
    line(c, x, y, x + math.sin(am) * r * 0.74, y - math.cos(am) * r * 0.74, '#2A2420', 4)
    circ(c, x, y, 5, '#2A2420')


def door(c, x, y, w, h, opened=0.0, col='#7A5236', frame='#3A2A20', inside=('#F4D9A8', '#C99A62'), knob='#D9B45A'):
    """A door in a wall, (x, y) its top-left, hinged on the right; opened 0 (shut) .. 1 (swung open toward us)."""
    rect(c, x - 14, y - 14, w + 28, h + 14, frame)
    grect(c, x, y, w, h, list(inside))
    o = clamp(opened)
    pw = w * (1 - 0.86 * o)
    x0 = x + w - pw
    rect(c, x0, y, pw, h, mix(col, '#FFFFFF', 0.12 * o))
    if pw > 30:
        rect(c, x0 + pw * 0.14, y + h * 0.08, pw * 0.72, h * 0.34, dk(col, 0.86))
        rect(c, x0 + pw * 0.14, y + h * 0.5, pw * 0.72, h * 0.42, dk(col, 0.86))
    circ(c, x0 + max(14, pw * 0.12), y + h * 0.53, 11, knob)


def sweat(c, x, y, s=1.0, a=1.0):
    """A cartoon sweat drop with its tip at the top."""
    if a <= 0:
        return
    q = skia.Path()
    q.moveTo(x, y - 20 * s)
    q.quadTo(x + 15 * s, y + 2 * s, x, y + 10 * s)
    q.quadTo(x - 15 * s, y + 2 * s, x, y - 20 * s)
    c.drawPath(q, P('#9FD4F4', a))
    circ(c, x - 4 * s, y + 1 * s, 3.5 * s, '#FFFFFF', 0.8 * a)


def keys(t, ks):
    """Camera keyframes for a scene's cam function: ks = [(time, zoom, fx, fy, sx, sy), ...], eased between them;
    the world point (fx, fy) lands on the screen at (sx, sy)."""
    if t <= ks[0][0]:
        return tuple(ks[0][1:])
    for k0, k1 in zip(ks, ks[1:]):
        if t < k1[0]:
            u = ease((t - k0[0]) / max(k1[0] - k0[0], 1e-6))
            return tuple(p + (q - p) * u for p, q in zip(k0[1:], k1[1:]))
    return tuple(ks[-1][1:])


# ---------------------------------------------------------------- preview
def _preview(path):
    """The parts sheet: the eleven expressions, seven looks (one per hair style), the animals, the props and lights."""
    import numpy as np
    from PIL import Image
    arr = np.zeros((H, W, 4), np.uint8)
    surf = skia.Surface(arr)
    c = surf.getCanvas()
    room(c, ('#5A4A42', '#2E2420'), ('#3E3028', '#241C18'), floor_y=1560)
    hanging_lamp(c, 540, 120, cord_top=-10)
    cone(c, 540, 124, 140, 1100, 1430, '#FFD9A0', 0.14)
    face = dict(skin=SKIN['peach'], hair='short', hair_col='#3A2A20', top='#4E6E5A')
    exprs = ['neutral', 'smile', 'grin', 'talk', 'smug', 'worried', 'sad', 'cry', 'angry', 'shock', 'sleep', 'worried_talk']
    for i, ex in enumerate(exprs):
        cx, cy = 100 + (i % 6) * 176, 250 + (i // 6) * 236
        c.save()
        c.clipRRect(skia.RRect.MakeRectXY(R(cx - 80, cy - 96, 160, 180), 20, 20))
        rect(c, cx - 80, cy - 96, 160, 180, '#3A302C')
        person(c, cx, cy - HEAD_Y * 1.25 + 4, 1.25, face, expr=ex, arms=(6, 6), blink=False, t=0.37)
        c.restore()
        text(c, ex.replace('_', ' '), cx, cy + 116, 22, '#D9CEC4', tf='reg')
    looks = [dict(skin=SKIN['tan'], hair='short', hair_col='#1E1712', top='#3E6FA8', hood=True, shoe='#E8E8E8'),
             dict(skin=SKIN['peach'], hair='bob', hair_col='#1E1612', top='#25294A', bow='#C8343A', skirt='#4A4A78',
                  pants='#F4F2EE'),
             dict(skin=SKIN['peach'], hair='short', hair_col='#6A4228', top='#DCE0E6', suit='#2A2E3A'),
             dict(skin=SKIN['brown'], hair='bun', hair_col='#1E1612', glasses=True, top='#7A3B5E', cardigan=True,
                  skirt='#3E3A48', pants='#3E3A48'),
             dict(skin=SKIN['light'], hair='grey', hair_col='#E4E2DE', mustache='#D8D4CE', glasses=True, top='#7A5A44',
                  cardigan=True, cane=True),
             dict(skin=SKIN['dark'], hair='bald', top='#6A5A3A', apron='#D8D0C0', beard=True, beard_col='#1E1712'),
             dict(skin=SKIN['light'], hair='long', hair_col='#C9A15A', dress='#6E2E3E')]
    for i, L in enumerate(looks):
        person(c, 90 + i * 150, 1260, 0.62, L, arms=(6, 6) if i != 4 else (4, 10), expr='smile' if i % 2 else 'neutral',
               look=0.3 * (i - 3) / 3, blink=False, t=0.5, seed=i)
    p = person(c, 160, 1840, 0.62, looks[0], sit=True, arms=BOOK_ARMS, expr='smile', blink=False)
    school_desk(c, 160, 1840 - 270 * 0.62, 0.62)
    held_book(c, p, 0.62, '#3C6E9E', title=('BOOK',))
    dog(c, 430, 1840, 0.6, t=0.3)
    parrot(c, 660, 1830, 1.3, t=0.2)
    bubble(c, 700, 1440, 300, 130, 700, 1650, fill=1.0, lines=2)
    clock(c, 930, 1700, 60, 10, 10)
    sweat(c, 216, 1500, 1.0)
    vignette(c, 0.35)
    Image.fromarray(arr[:, :, :3].copy()).resize((720, 1280), Image.LANCZOS).save(path, optimize=True)
    print('wrote', path)


if __name__ == '__main__':
    _preview(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'preview.png'))
