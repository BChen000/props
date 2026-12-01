"""faces: the ink faces and painted hair of the ball heads, as textures for toon3d.

face_tex(expr, style, mouth=None, blink=False) -> RGBA uint8 (1024 x 1024), drawn with skia. The square is the head
seen from the front: the sphere is the inscribed circle, so a feature drawn at (x, y) sits there on the sphere when
the head faces the camera, and foreshortens naturally as it turns (toon3d projects it along the face axis).
hair_tex(style, colour) -> RGBA uint8 (1024 x 512), an equirectangular map: x = angle round the head (centre = the
face), y = from the crown (top row) to under the chin (bottom row).

The head is an oval (HEAD_SHAPE: 10% wider than tall, measured on GJ's crop of the railroad engineer, Nov 28 2026),
and the face is drawn in head-width units, then stretched to the texture so it lands undistorted on the oval.
The eyes are the references' default: a thick lid line with a dark circle hanging under it, a thick arched brow
above, and a small lens-shaped mouth. Every stroke is the same warm near-black ink as the outline.
"""
import math

import numpy as np
import skia

# ---------------------------------------------------------------- settings
S = 1024                     # face texture size; the head's radius is S/2 px
R = S / 2
INK = '#2E1A14'               # the face ink: a warm dark brown, as sampled on the reference
WHITE = '#FFFFFF'
TONGUE = '#E2606E'
TEAR = '#5BB8F0'
BLUSH = '#F4A0A8'
HEAD_SHAPE = (1.0, 0.98, 0.95)   # the head's half-width, depth and height, in head radii (the reference: ~6% wider)
# The face, in head half-widths from the centre of the head (y down), measured on the cheese-and-pirates reference
# (Dec 1 2026; the hero's head 250 px across):
EYE_X = 0.255                # eye centres
EYE_Y = 0.03                 # the lid lines sit just below the middle of the head
MOUTH_Y = 0.45
BROW_Y = -0.25               # the flat bottom edge of the brows
LW = 0.058                   # main ink stroke
LID_HALF = 0.15              # the lid line: half its length (without the round ends), thickness and arch
LID_W = 0.08
LID_ARCH = 0.008
PUPIL_RX = 0.102             # the pupil hangs from the lid like a U: half its width, and its depth below the lid
PUPIL_DEPTH = 0.2
BROW_HALF = 0.17             # the brows are thick rounded bars, gently arched
BROW_T = 0.10

# expression = (eyes, brows, mouth, options). Brows: (tilt degrees, lift in head radii), None hides them.
# 'line' eyes are the references' default: a thick lid line with a dark half-circle pupil hanging under it.
# options: tilt (the lid line, + for angry: inner ends down, - for sad), open (0 heavy-lidded .. 1 wide open),
# gaze (x, y) where the pupils look (-1..1), pr (pupil size).
EXPR = {
    'neutral': ('line', (0, 0), 'lens', dict(open=1.0)),
    'bored': ('line', (0, -0.02), 'lens', dict(open=0.6, gaze=(0.45, 0))),
    'unimpressed': ('line', (0, -0.04), 'flat', dict(open=0.5, gaze=(0.5, 0))),
    'smug': ('line', (-8, 0.02), 'smirk', dict(open=0.55, tilt=-4, gaze=(0.6, 0))),
    'smile': ('line', (-4, 0.02), 'smile', dict(open=1.0)),
    'grin': ('line', (-4, 0.02), 'grin', dict(open=0.95)),
    'smug_grin': ('line', (-6, 0.02), 'grin', dict(open=0.55, tilt=-4, gaze=(0.6, 0))),
    'wide_grin': ('wide', (-6, 0.05), 'grin', {}),
    'happy': ('arcs', (0, 0.03), 'open_smile', {}),
    'joy': ('arcs', (0, 0.03), 'teeth_grid', {}),
    'laugh': ('arcs', (-6, 0.04), 'laugh', {}),
    'angry': ('line', (22, -0.06), 'frown', dict(open=0.85, tilt=14)),
    'mad': ('line', (28, -0.07), 'teeth_grid', dict(open=0.9, tilt=18)),
    'furious': ('angry_glow', (26, -0.07), 'teeth_grid', {}),
    'determined': ('line', (14, -0.05), 'set', dict(open=0.8, tilt=8)),
    'evil': ('line', (20, -0.04), 'evil_grin', dict(open=0.6, tilt=12, gaze=(0.4, 0))),
    'sad': ('line', (-20, 0.03), 'frown', dict(open=0.9, tilt=-12, gaze=(0, 0.5))),
    'worried': ('line', (-20, 0.05), 'wavy', dict(open=1.0, tilt=-10, pr=0.9)),
    'talk': ('line', (0, 0.01), 'talk', dict(open=1.0)),
    'suspicious': ('line', (12, -0.04), 'flat', dict(open=0.5, tilt=6, gaze=(0.85, 0))),
    'side_eye': ('line', (0, -0.01), 'lens', dict(open=0.75, gaze=(1.0, 0))),
    'shock': ('wide', (-10, 0.1), 'o', {}),
    'wide': ('wide', (0, 0.06), 'flat', {}),
    'nervous': ('wide', (-14, 0.06), 'teeth_grid_small', {}),
    'scared': ('wide', (-18, 0.08), 'wavy', {}),
    'cry': ('closed_down', (-16, 0.02), 'wail', {}),
    'laughcry': ('arcs', (-12, 0.04), 'laugh', {}),
    'cool': ('shades', (0, 0.02), 'smirk', {}),
    'starry': ('stars', (-6, 0.05), 'grin', {}),
    'sleep': ('closed', (0, -0.02), 'small', {}),
    'hypno': ('spirals', None, 'flat', {}),
    'dead': ('x', None, 'flat', {}),
    'dots': ('dots', (0, 0), 'flat', {}),
    'blank': ('dots', None, 'none', {}),
}
MOUTHS_TALK = ('talk', 'o', 'open_smile', 'small')   # lip flap cycle used by people.talk()


def _p(_unused=None, fill=None, stroke=None, w=None, cap=skia.Paint.kRound_Cap):
    p = skia.Paint(AntiAlias=True)
    if fill is not None:
        p.setStyle(skia.Paint.kFill_Style)
        p.setColor(skia.Color(*_rgb(fill)))
    else:
        p.setStyle(skia.Paint.kStroke_Style)
        p.setColor(skia.Color(*_rgb(stroke)))
        p.setStrokeWidth(w)
        p.setStrokeCap(cap)
        p.setStrokeJoin(skia.Paint.kRound_Join)
    return p


def _rgb(h):
    if isinstance(h, str):
        h = h.lstrip('#')
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (255,)
    v = tuple(int(x) for x in h)
    return v if len(v) == 4 else v + (255,)


def X(u):
    return R + u * R


def Y(v):
    return R + v * R


def _oval(c, cx, cy, rx, ry, paint):
    c.drawOval(skia.Rect.MakeLTRB(X(cx) - rx * R, Y(cy) - ry * R, X(cx) + rx * R, Y(cy) + ry * R), paint)


def _path(pts, close=False):
    p = skia.Path()
    p.moveTo(X(pts[0][0]), Y(pts[0][1]))
    for q in pts[1:]:
        if len(q) == 4:
            p.quadTo(X(q[0]), Y(q[1]), X(q[2]), Y(q[3]))
        else:
            p.lineTo(X(q[0]), Y(q[1]))
    if close:
        p.close()
    return p


# ---------------------------------------------------------------- eyes
def _line_eye(c, cx, cy, s, tilt=0.0, open_=1.0, gaze=(0.0, 0.0), pr=1.0, size=1.0):
    """The references' eye: a thick, slightly arched lid line with a dark U-shaped pupil hanging under it.
    tilt (degrees) > 0 drops the inner end (angry), < 0 lifts it (sad); open_ 0..1 is how far the pupil hangs, from
    a sliver to the full U of the references; gaze (x, y in -1..1) slides the pupil along the lid and stretches it."""
    hl = LID_HALF * size
    w = LID_W * size
    rx = PUPIL_RX * size * pr
    dep = PUPIL_DEPTH * size * pr * (0.35 + 0.65 * max(0.0, min(1.0, open_))) * (1.0 + 0.25 * gaze[1])
    px = max(-1.0, min(1.0, gaze[0])) * (hl - rx * 1.1)
    c.save()
    c.translate(X(cx), Y(cy))
    c.rotate(-s * tilt)
    c.scale(R, R)                      # local units: head half-widths, the lid line along y = 0
    lid = skia.Path()
    lid.moveTo(-hl, 0.0)
    lid.quadTo(0.0, -2 * LID_ARCH * size, hl, 0.0)
    c.save()
    below = skia.Path()
    below.addRect(skia.Rect.MakeLTRB(-1.0, 0.0, 1.0, 1.0))
    c.clipPath(below, doAntiAlias=True)
    top = w * 0.5 - 0.004
    c.drawOval(skia.Rect.MakeLTRB(px - rx, top - dep, px + rx, top + dep), _p(None, fill=INK))
    c.restore()
    c.drawPath(lid, _p(None, stroke=INK, w=w))
    c.restore()


def _eyes(c, kind, look=(0.0, 0.0), sep=EYE_X, ey=EYE_Y, size=1.0, opts=None):
    ink = _p(None, fill=INK)
    lw = LW * R
    lx, ly = look
    o = dict(opts or {})
    for s in (-1, 1):
        cx, cy = s * sep, ey
        if kind == 'line':
            g = o.get('gaze', (0.0, 0.0))
            gaze = (max(-1.0, min(1.0, g[0] + lx)), max(-1.0, min(1.0, g[1] + ly)))
            _line_eye(c, cx, cy, s, o.get('tilt', 0.0), o.get('open', 0.5), gaze, o.get('pr', 1.0), size)
            continue
        if kind == 'dots':
            _oval(c, cx + lx * 0.03, cy + 0.04 + ly * 0.03, 0.1 * size, 0.13 * size, ink)
        elif kind in ('lids', 'lids_low', 'lids_angry'):
            # half-lidded: a filled half oval under a flat lid line (the signature "bored" look)
            drop = {'lids': 0.0, 'lids_low': 0.03, 'lids_angry': 0.0}[kind]
            rx, ry = 0.092 * size, 0.1 * size
            top = cy - 0.015 + drop
            pth = skia.Path()
            pth.addArc(skia.Rect.MakeLTRB(X(cx - rx), Y(top - ry), X(cx + rx), Y(top + ry)), 0, 180)
            pth.close()
            c.drawPath(pth, ink)
            ang = 0
            if kind == 'lids_angry':
                ang = -s * 14
            lid = skia.Path()
            hw = rx * 1.18
            dy = math.tan(math.radians(ang)) * hw
            lid.moveTo(X(cx - hw), Y(top - dy * s * 0))
            lid.moveTo(X(cx - hw), Y(top + (dy if s < 0 else -dy) * 0.0))
            p0 = (cx - hw, top + (-dy))
            p1 = (cx + hw, top + dy)
            if kind == 'lids_angry':
                p0, p1 = (cx - hw, top - 0.02 * (-s)), (cx + hw, top + 0.02 * (-s))
                p0 = (cx - hw, top + (0.03 if s < 0 else -0.01))
                p1 = (cx + hw, top + (-0.01 if s < 0 else 0.03))
            else:
                p0, p1 = (cx - hw, top), (cx + hw, top)
            c.drawLine(X(p0[0]), Y(p0[1]), X(p1[0]), Y(p1[1]), _p(None, stroke=INK, w=lw * 0.95))
        elif kind == 'angry_glow':
            _oval(c, cx, cy, 0.09, 0.075, _p(fill='#FF2A1A'))
            _oval(c, cx, cy, 0.04, 0.035, _p(fill='#FFE9A0'))
            c.drawLine(X(cx - 0.11), Y(cy - 0.08 if s < 0 else cy - 0.03), X(cx + 0.11),
                       Y(cy - 0.03 if s < 0 else cy - 0.08), _p(None, stroke=INK, w=lw))
        elif kind == 'arcs':
            pth = _path([(cx - 0.15, cy + 0.06), (cx, cy - 0.1, cx + 0.15, cy + 0.06)])
            c.drawPath(pth, _p(None, stroke=INK, w=LID_W * R * 1.05))
        elif kind == 'closed':
            c.drawLine(X(cx - LID_HALF), Y(cy + 0.02), X(cx + LID_HALF), Y(cy + 0.02),
                       _p(None, stroke=INK, w=LID_W * R))
        elif kind == 'closed_down':
            pth = _path([(cx - 0.13, cy), (cx, cy + 0.1, cx + 0.13, cy)])
            c.drawPath(pth, _p(None, stroke=INK, w=lw * 1.05))
        elif kind == 'wide':            # big round eyes with a dot (the references' surprised and excited look)
            rr = 0.2 * size
            cy = cy + 0.02
            _oval(c, cx, cy, rr, rr, _p(fill=WHITE))
            _oval(c, cx, cy, rr, rr, _p(None, stroke=INK, w=lw * 1.05))
            _oval(c, cx + lx * 0.07, cy + ly * 0.07, 0.075 * size, 0.075 * size, ink)
        elif kind == 'shades':
            pass
        elif kind == 'stars':
            _star(c, cx, cy + 0.02, 0.15, '#FFD23A')
        elif kind == 'spirals':
            rr = 0.13
            _oval(c, cx, cy, rr, rr, _p(fill=WHITE))
            sp = skia.Path()
            for k in range(160):
                a = k / 160 * 6 * math.pi
                q = rr * 0.92 * k / 160
                x_, y_ = X(cx + q * math.cos(a * s)), Y(cy + q * math.sin(a * s))
                sp.moveTo(x_, y_) if k == 0 else sp.lineTo(x_, y_)
            c.drawPath(sp, _p(None, stroke='#E03A2A', w=lw * 0.55))
            _oval(c, cx, cy, rr, rr, _p(None, stroke=INK, w=lw * 0.8))
        elif kind == 'x':
            for d in (-1, 1):
                c.drawLine(X(cx - 0.07), Y(cy - 0.07 * d), X(cx + 0.07), Y(cy + 0.07 * d), _p(None, stroke=INK, w=lw))
    if kind == 'shades':
        _shades(c, ey)


def _star(c, cx, cy, r, colr):
    p = skia.Path()
    for k in range(10):
        a = -math.pi / 2 + k * math.pi / 5
        q = r if k % 2 == 0 else r * 0.45
        x_, y_ = X(cx + q * math.cos(a)), Y(cy + q * math.sin(a))
        p.moveTo(x_, y_) if k == 0 else p.lineTo(x_, y_)
    p.close()
    c.drawPath(p, _p(fill=colr))
    c.drawPath(p, _p(None, stroke=INK, w=LW * R * 0.6))


def _shades(c, ey, style='bar', lens='#141418'):
    """Black sunglasses: one rounded bar across both eyes, with a thin white glint (the 'cool' face)."""
    rr = skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(X(-0.53), Y(ey - 0.09), X(0.53), Y(ey + 0.15)), 0.1 * R, 0.1 * R)
    c.drawRRect(rr, _p(fill=lens))
    c.drawLine(X(-0.4), Y(ey - 0.025), X(-0.18), Y(ey - 0.025), _p(None, stroke='#FFFFFF', w=0.024 * R))


def aviators(c, ey=EYE_Y, colr=('#F2A33A', '#2E5CC8')):
    """Mirrored aviator sunglasses with a sunset gradient and a white glint (the prison guard)."""
    for s in (-1, 1):
        cx = s * EYE_X
        pth = skia.Path()
        pth.moveTo(X(cx - 0.2), Y(ey - 0.1))
        pth.lineTo(X(cx + 0.2), Y(ey - 0.1))
        pth.quadTo(X(cx + 0.22), Y(ey + 0.16), X(cx + 0.02 * s), Y(ey + 0.16))
        pth.quadTo(X(cx - 0.21), Y(ey + 0.15), X(cx - 0.2), Y(ey - 0.1))
        pth.close()
        g = skia.GradientShader.MakeLinear([skia.Point(0, Y(ey - 0.1)), skia.Point(0, Y(ey + 0.16))],
                                           [skia.Color(*_rgb(colr[1])), skia.Color(*_rgb('#7AA8F0')),
                                            skia.Color(*_rgb('#F6D07A')), skia.Color(*_rgb(colr[0]))],
                                           [0, 0.42, 0.55, 1])
        c.drawPath(pth, skia.Paint(AntiAlias=True, Shader=g))
        c.drawPath(pth, _p(None, stroke='#C99A2E', w=0.035 * R))
        c.drawLine(X(cx - 0.13), Y(ey + 0.08), X(cx + 0.06), Y(ey - 0.06), _p(None, stroke='#FFFFFF', w=0.03 * R))
    c.drawLine(X(-0.06), Y(ey - 0.08), X(0.06), Y(ey - 0.08), _p(None, stroke='#C99A2E', w=0.035 * R))


def round_glasses(c, ey=EYE_Y, colr=INK):
    for s in (-1, 1):
        _oval(c, s * EYE_X, ey + 0.05, 0.2, 0.2, _p(None, stroke=colr, w=0.032 * R))
    c.drawLine(X(-0.07), Y(ey + 0.02), X(0.07), Y(ey + 0.02), _p(None, stroke=colr, w=0.032 * R))


# ---------------------------------------------------------------- brows
def _brow_path(hl, t):
    """One brow with its inner end at +x: a thick, gently arched bar with round ends, a little heavier at the outer end
    (the reference). Units: head half-widths, y down, the underside's ends on y = 0."""
    n = 40
    us = [-1 + 2 * k / n for k in range(n + 1)]
    arch = 0.045
    mid = [(u * hl, -arch * (1 - u * u) + t * 0.5) for u in us]
    pth = skia.Path()
    top, bot = [], []
    for k, (x, y) in enumerate(mid):
        u = us[k]
        th = t * (1.0 - 0.18 * (u + 1) / 2) * 0.5
        dx = 2 * arch * u / max(hl, 1e-6)
        nx, ny = -dx, 1.0
        ln = math.hypot(nx, ny)
        nx, ny = nx / ln, ny / ln
        top.append((x - nx * th, y - ny * th))
        bot.append((x + nx * th, y + ny * th))
    pth.moveTo(*bot[0])
    for q in bot[1:]:
        pth.lineTo(*q)
    # round inner end
    (xa, ya), (xb, yb) = bot[-1], top[-1]
    r_ = math.hypot(xa - xb, ya - yb) / 2
    pth.arcTo(skia.Rect.MakeLTRB((xa + xb) / 2 - r_, (ya + yb) / 2 - r_, (xa + xb) / 2 + r_, (ya + yb) / 2 + r_),
              90, -180, False)
    for q in reversed(top):
        pth.lineTo(*q)
    (xa, ya), (xb, yb) = top[0], bot[0]
    r_ = math.hypot(xa - xb, ya - yb) / 2
    pth.arcTo(skia.Rect.MakeLTRB((xa + xb) / 2 - r_, (ya + yb) / 2 - r_, (xa + xb) / 2 + r_, (ya + yb) / 2 + r_),
              270, -180, False)
    pth.close()
    return pth


def _brows(c, br, ey=EYE_Y, sep=EYE_X, thick=1.0):
    """br = (tilt degrees, lift): tilt > 0 drops the inner ends (angry), < 0 lifts them (sad); lift raises them."""
    if br is None:
        return
    tilt, lift = br
    for s in (-1, 1):
        cx, cy = s * sep, BROW_Y - lift + (ey - EYE_Y)
        c.save()
        c.translate(X(cx), Y(cy))
        c.rotate(-s * tilt)
        c.scale(-s * R, R)                 # mirror so the inner end points to the middle of the face
        c.translate(0.028, 0.0)            # brows sit a little towards the middle of the face
        c.drawPath(_brow_path(BROW_HALF, BROW_T * thick), _p(None, fill=INK))
        c.restore()


# ---------------------------------------------------------------- mouths
def _mouth(c, kind, my=MOUTH_Y, wide=1.0):
    ink = _p(None, fill=INK)
    lw = LW * R
    if kind == 'none':
        return
    if kind == 'lens':
        pth = skia.Path()
        pth.moveTo(X(-0.114 * wide), Y(my))
        pth.quadTo(X(0), Y(my - 0.08), X(0.114 * wide), Y(my))
        pth.quadTo(X(0), Y(my + 0.086), X(-0.114 * wide), Y(my))
        pth.close()
        c.drawPath(pth, ink)
    elif kind == 'flat':
        c.drawLine(X(-0.09 * wide), Y(my), X(0.09 * wide), Y(my), _p(None, stroke=INK, w=lw))
    elif kind == 'small':
        c.drawLine(X(-0.05), Y(my), X(0.05), Y(my), _p(None, stroke=INK, w=lw))
    elif kind == 'set':
        c.drawLine(X(-0.08), Y(my + 0.01), X(0.08), Y(my - 0.01), _p(None, stroke=INK, w=lw))
    elif kind == 'smile':
        c.drawPath(_path([(-0.17 * wide, my - 0.04), (0, my + 0.09, 0.17 * wide, my - 0.04)]), _p(None, stroke=INK, w=lw))
    elif kind == 'smirk':
        c.drawPath(_path([(-0.12, my + 0.03), (0.04, my + 0.06, 0.15, my - 0.05)]), _p(None, stroke=INK, w=lw))
    elif kind == 'frown':
        c.drawPath(_path([(-0.1, my + 0.05), (0, my - 0.05, 0.1, my + 0.05)]), _p(None, stroke=INK, w=lw))
    elif kind == 'wavy':
        pth = skia.Path()
        for k in range(41):
            u = -0.14 + 0.28 * k / 40
            v = my + 0.022 * math.sin(k / 40 * 4 * math.pi)
            pth.moveTo(X(u), Y(v)) if k == 0 else pth.lineTo(X(u), Y(v))
        c.drawPath(pth, _p(None, stroke=INK, w=lw * 0.8))
    elif kind in ('o', 'talk'):
        rx, ry = (0.055, 0.07) if kind == 'o' else (0.075, 0.06)
        _oval(c, 0, my + 0.01, rx * wide, ry, ink)
        if kind == 'talk':
            _oval(c, 0, my + 0.04, 0.04 * wide, 0.022, _p(fill=TONGUE))
    elif kind in ('grin', 'open_smile', 'laugh', 'evil_grin'):
        hw = {'grin': 0.2, 'open_smile': 0.17, 'laugh': 0.22, 'evil_grin': 0.2}[kind] * wide
        depth = {'grin': 0.15, 'open_smile': 0.14, 'laugh': 0.2, 'evil_grin': 0.13}[kind]
        top = my - 0.04
        pth = skia.Path()
        pth.moveTo(X(-hw), Y(top))
        if kind == 'evil_grin':
            pth.quadTo(X(0), Y(top + 0.05), X(hw), Y(top - 0.05))
            pth.quadTo(X(hw * 0.4), Y(top + depth + 0.05), X(-hw), Y(top))
        else:
            pth.quadTo(X(0), Y(top + 0.03), X(hw), Y(top))
            pth.quadTo(X(0), Y(top + depth * 2), X(-hw), Y(top))
        pth.close()
        c.drawPath(pth, ink)
        c.save()
        c.clipPath(pth, doAntiAlias=True)
        if kind in ('grin', 'evil_grin', 'laugh'):
            # the top row of teeth: a white band with ink gaps
            c.drawRect(skia.Rect.MakeLTRB(X(-hw), Y(top - 0.05), X(hw), Y(top + 0.045)), _p(fill=WHITE))
            for k in range(1, 6):
                u = -hw + 2 * hw * k / 6
                c.drawLine(X(u), Y(top), X(u), Y(top + 0.045), _p(None, stroke=INK, w=lw * 0.28))
        if kind in ('open_smile', 'laugh'):
            _oval(c, 0, top + depth * 0.95, hw * 0.6, depth * 0.45, _p(fill=TONGUE))
        c.restore()
        c.drawPath(pth, _p(None, stroke=INK, w=lw * 0.55))
    elif kind in ('teeth_grid', 'teeth_grid_small'):
        hw, hh = (0.16, 0.075) if kind == 'teeth_grid' else (0.11, 0.055)
        rr = skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(X(-hw), Y(my - hh), X(hw), Y(my + hh)), 0.05 * R, 0.05 * R)
        c.drawRRect(rr, _p(fill=WHITE))
        c.save()
        c.clipRRect(rr, doAntiAlias=True)
        n = 5 if kind == 'teeth_grid' else 4
        for k in range(1, n):
            u = -hw + 2 * hw * k / n
            c.drawLine(X(u), Y(my - hh), X(u), Y(my + hh), _p(None, stroke=INK, w=lw * 0.42))
        c.drawLine(X(-hw), Y(my), X(hw), Y(my), _p(None, stroke=INK, w=lw * 0.42))
        c.restore()
        c.drawRRect(rr, _p(None, stroke=INK, w=lw * 0.8))
    elif kind == 'wail':
        pth = _path([(-0.12, my + 0.08), (0, my - 0.1, 0.12, my + 0.08)], close=True)
        c.drawPath(pth, ink)
        _oval(c, 0, my + 0.05, 0.06, 0.03, _p(fill=TONGUE))


def _mustache(c, kind, my=MOUTH_Y, colr=INK):
    if not kind:
        return
    fill = _p(fill=colr)
    y0 = my - 0.075
    if kind == 'walrus':
        pth = skia.Path()
        pth.moveTo(X(0), Y(y0 - 0.05))
        pth.quadTo(X(0.18), Y(y0 - 0.07), X(0.24), Y(y0 + 0.09))
        pth.quadTo(X(0.12), Y(y0 + 0.05), X(0.0), Y(y0 + 0.06))
        pth.quadTo(X(-0.12), Y(y0 + 0.05), X(-0.24), Y(y0 + 0.09))
        pth.quadTo(X(-0.18), Y(y0 - 0.07), X(0), Y(y0 - 0.05))
        pth.close()
        c.drawPath(pth, fill)
        c.drawPath(pth, _p(None, stroke=INK, w=LW * R * 0.45))
        for k in range(-3, 4):
            c.drawLine(X(k * 0.05), Y(y0 + 0.0), X(k * 0.055), Y(y0 + 0.05), _p(None, stroke='#00000040', w=4))
    elif kind == 'chevron':
        pth = _path([(-0.15, y0 + 0.06), (0, y0 - 0.06, 0.15, y0 + 0.06), (0, y0 + 0.02, -0.15, y0 + 0.06)], True)
        c.drawPath(pth, fill)
    elif kind == 'handlebar':
        for s in (-1, 1):
            pth = _path([(0, y0), (s * 0.16, y0 - 0.02, s * 0.2, y0 - 0.08), (s * 0.18, y0 + 0.06, 0, y0 + 0.04)], True)
            c.drawPath(pth, fill)
    elif kind == 'stubble':          # the reference's tough guys: a scatter of dots round the chin
        rng = np.random.default_rng(7)
        for _ in range(34):
            a = rng.uniform(0.15, math.pi - 0.15)
            rr = rng.uniform(0.18, 0.42)
            x, y = math.cos(a) * rr * 1.25, my - 0.02 + math.sin(a) * rr * 0.75
            c.drawCircle(X(x), Y(y), 0.011 * R, fill)
    elif kind == 'goatee':
        pth = _path([(-0.11, my + 0.1), (0, my + 0.07, 0.11, my + 0.1), (0.06, my + 0.32, 0, my + 0.34),
                     (-0.06, my + 0.32, -0.11, my + 0.1)], True)
        c.drawPath(pth, fill)
        c.drawPath(_path([(-0.2, y0 + 0.05), (0, y0 - 0.03, 0.2, y0 + 0.05), (0, y0 + 0.04, -0.2, y0 + 0.05)], True), fill)
    elif kind == 'pencil':
        c.drawLine(X(-0.1), Y(y0 + 0.03), X(0.1), Y(y0 + 0.03), _p(None, stroke=colr, w=LW * R * 0.5))


def _beard(c, colr):
    """A full beard on the lower face, under the mouth (the fort commander)."""
    pth = skia.Path()
    pth.moveTo(X(-0.64), Y(0.2))
    pth.quadTo(X(-0.62), Y(0.88), X(0), Y(0.95))
    pth.quadTo(X(0.62), Y(0.88), X(0.64), Y(0.2))
    pth.quadTo(X(0.3), Y(0.6), X(0), Y(0.55))
    pth.quadTo(X(-0.3), Y(0.6), X(-0.64), Y(0.2))
    pth.close()
    c.drawPath(pth, _p(fill=colr))
    c.drawPath(pth, _p(None, stroke=INK, w=LW * R * 0.5))


def face_tex(expr='neutral', style=None, mouth=None, blink=False, look=(0.0, 0.0)):
    """The face decal for one expression. style: dict(mustache, mustache_col, beard, glasses, aviators, blush,
    brow_thick, eye_size, tears, sweat). mouth overrides the expression's mouth (lip flap); blink closes the eyes;
    look (x, y in -1..1) slides the pupils of 'line' eyes (added to the expression's own gaze)."""
    st = dict(style or {})
    spec = EXPR.get(expr, EXPR['neutral'])
    eyes, brows, mo = spec[:3]
    opts = dict(spec[3]) if len(spec) > 3 else {}
    if mouth:
        mo = mouth
    if blink and eyes not in ('shades', 'stars', 'spirals', 'x', 'closed', 'arcs', 'closed_down'):
        eyes = 'closed'
    arr = np.zeros((S, S, 4), np.uint8)
    surf = skia.Surface(arr)
    c = surf.getCanvas()
    c.clear(skia.Color(0, 0, 0, 0))
    c.translate(R, R)
    c.scale(1.0 / HEAD_SHAPE[0], 1.0 / HEAD_SHAPE[2])
    c.translate(-R, -R)
    if st.get('beard'):
        _beard(c, st.get('beard_col', '#6A4428'))
    if st.get('blush'):
        for s in (-1, 1):
            _oval(c, s * 0.47, 0.14, 0.1, 0.055, _p(fill=BLUSH))
    if not st.get('aviators'):
        _eyes(c, eyes, look=look, size=st.get('eye_size', 1.0), opts=opts)
    if eyes not in ('shades',):
        _brows(c, brows, thick=st.get('brow_thick', 1.0))
    if st.get('glasses') == 'round':
        round_glasses(c)
    if st.get('aviators'):
        aviators(c)
    if eyes == 'shades' or st.get('shades'):
        _shades(c, EYE_Y)
    _mustache(c, st.get('mustache'), colr=st.get('mustache_col', INK))
    _mouth(c, mo, wide=st.get('mouth_wide', 1.0))
    if st.get('stung'):              # bee stings: red bumps with a light highlight, more as stung goes to 1
        rng = np.random.default_rng(31)
        k = float(st['stung'])
        for i, (x, y, r) in enumerate(((-0.42, 0.25, 0.1), (0.5, -0.05, 0.08), (0.12, -0.42, 0.075),
                                       (-0.2, 0.62, 0.07), (0.55, 0.45, 0.09), (-0.6, -0.2, 0.065))):
            if i / 6 < k:
                c.drawCircle(X(x), Y(y), r * R, _p(fill='#E2584E'))
                c.drawCircle(X(x), Y(y), r * R, _p(None, stroke='#9A2E2A', w=0.018 * R))
                c.drawCircle(X(x - r * 0.3), Y(y - r * 0.3), r * 0.28 * R, _p(fill='#F4A49A'))
    if st.get('drool'):
        pth = _path([(0.16, MOUTH_Y + 0.02), (0.2, MOUTH_Y + 0.12, 0.17, MOUTH_Y + 0.2), (0.13, MOUTH_Y + 0.12,
                                                                                         0.16, MOUTH_Y + 0.02)], True)
        c.drawPath(pth, _p(fill='#9AD8F4'))
        c.drawPath(pth, _p(None, stroke=INK, w=0.015 * R))
    if st.get('tears') or expr in ('cry', 'laughcry'):
        for s in (-1, 1):
            pth = skia.Path()
            x0 = s * (EYE_X + 0.02)
            pth.moveTo(X(x0 - 0.03), Y(EYE_Y + 0.06))
            pth.quadTo(X(x0 - 0.05 * s), Y(EYE_Y + 0.35), X(x0 + 0.02 * s), Y(EYE_Y + 0.55))
            pth.lineTo(X(x0 + 0.07 * s), Y(EYE_Y + 0.5))
            pth.quadTo(X(x0 + 0.04 * s), Y(EYE_Y + 0.3), X(x0 + 0.04), Y(EYE_Y + 0.06))
            pth.close()
            c.drawPath(pth, _p(fill=TEAR))
    if expr == 'mad' or st.get('vein'):
        for k in range(2):
            c.drawLine(X(0.42), Y(-0.55 + k * 0.08), X(0.52), Y(-0.6 + k * 0.08), _p(None, stroke='#C81E2A', w=10))
    return arr


# ---------------------------------------------------------------- hair (equirectangular)
HW, HH = 1024, 512


def _angles():
    x = (np.arange(HW) + 0.5) / HW
    y = (np.arange(HH) + 0.5) / HH
    az = (x - 0.5) * 2 * math.pi            # 0 at the face, +-pi at the back
    pol = y * math.pi                       # 0 at the crown
    return np.meshgrid(az, pol)


def _aa(d, px):
    return np.clip(0.5 - d / px, 0, 1)


def hair_tex(style='short', colr='#6B4A2E', seed=0, shine=None):
    """Hair painted on the sphere. Styles from the references: short (a cap of hair on the back and sides with a
    jagged edge, the railroad engineer), part (a side-parted helmet with a white shine, the office workers),
    sides (grey at the back and sides, bald on top: the old boss), bowl (a fringe across the forehead), buzz,
    curly (a scalloped edge), long (down the back to the neck), bob, none."""
    az, pol = _angles()
    rng = np.random.default_rng(seed)
    if style in (None, 'none', 'bald'):
        return np.zeros((HH, HW, 4), np.uint8)
    a = np.abs(az)                                   # 0 front .. pi back
    side = az                                        # signed, + towards the person's left (screen right)
    deg = math.pi / 180
    jag = np.zeros_like(az)
    if style in ('short', 'curly', 'sides', 'long', 'bob'):
        k = 26 if style != 'curly' else 18
        ph = rng.uniform(0, 6.28)
        saw = np.abs(((az * k / (2 * math.pi) + ph) % 1.0) - 0.5) * 2         # triangle wave 0..1
        jag = (saw - 0.5) * (2.5 if style != 'curly' else 3.5) * deg
        if style == 'curly':
            jag = -np.abs(np.sin(az * k / 2 + ph)) * 5 * deg
    # boundary polar angle (hair is where pol < edge), varying round the head
    t = (1 - np.cos(a)) / 2                          # 0 at the face, 1 at the back
    if style == 'short':
        edge = (40 + 72 * np.clip((a - 0.7) / 0.95, 0, 1) ** 0.6) * deg + jag
        edge = edge + 14 * deg * np.exp(-((a - 1.25) / 0.2) ** 2)          # sideburns in front of the ears
    elif style == 'part':
        edge = (52 + 62 * t ** 0.8) * deg
        edge = edge + 10 * deg * np.exp(-((side + 0.25) / 0.45) ** 2) - 6 * deg * np.exp(-((side - 0.5) / 0.35) ** 2)
    elif style == 'bowl':
        edge = (58 + 50 * t) * deg + jag * 0.5
    elif style == 'buzz':
        edge = (40 + 70 * t) * deg
    elif style == 'curly':
        edge = (44 + 68 * t ** 0.8) * deg + jag
    elif style == 'long':
        edge = (46 + 100 * t ** 0.6) * deg + jag * 0.6
    elif style == 'bob':
        edge = (50 + 60 * t ** 0.5) * deg + jag * 0.4
    elif style == 'sides':
        edge = (92 + 30 * t) * deg + jag
    else:
        edge = (40 + 70 * t) * deg
    px = math.pi / HH * 1.2
    d_out = pol - edge                                # >0 outside the hair
    mask = _aa(d_out, px)
    if style == 'sides':
        top = (30 + 16 * t) * deg - jag * 0.5          # bald crown above this, and nothing over the face
        front = (0.95 - a) * 0.9                       # >0 near the face
        d_out = np.maximum(np.maximum(d_out, top - pol), front)
        mask = _aa(d_out, px)
    ink_w = 4.0 * deg
    base = np.array(_rgb(colr)[:3], np.float32)
    img = np.zeros((HH, HW, 4), np.float32)
    strands = 0.95 + 0.05 * np.sin(az * 46 + np.sin(pol * 7) * 2.5 + rng.uniform(0, 6))   # soft combed strands
    img[..., :3] = base * strands[..., None]
    if shine is None:
        shine = style == 'part'
    if shine:
        sh = np.exp(-((pol - 30 * deg - 0.18 * np.cos(az)) / (5 * deg)) ** 2) * (a < 2.4)
        img[..., :3] = img[..., :3] * (1 - 0.75 * sh[..., None]) + 255 * 0.75 * sh[..., None]
    inkc = np.array(_rgb(INK)[:3], np.float32)
    bw = np.clip(_aa(np.abs(d_out) - ink_w * 0.5, px), 0, 1)
    img[..., :3] = img[..., :3] * (1 - bw[..., None]) + inkc * bw[..., None]
    alpha = np.maximum(mask, bw * (d_out < ink_w))
    img[..., 3] = alpha * 255
    return np.clip(img, 0, 255).astype(np.uint8)
