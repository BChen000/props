"""ballhead_kit: the 3D-looking ball-head people, props, sets, word captions and renderer of the ball-head Shorts,
drawn with skia-python at 1080x1920 and 30 fps (no Blender, no GPU).

The look copies the two reference Shorts GJ sent (Nov 2026): big white sphere heads with a toon outline and simple
ink faces; a bean-shaped body in one plain outfit; thin black stick arms and legs with ball hands and feet; hats
(bowler, flat cap, top hat, crown, labelled hard hat, baseball cap, beanie); an angry head that turns purple and
steams; sunlit 2.5D sets with soft shading, depth-of-field blur and glow; one-or-two-word captions that pop in as
they're spoken, and no title card.

  ball(c, x, y, s=1.0, L=None, arms=(8, 8), expr='neutral', look=(0, 0), t=0.0, walk=None, sit=False, hold=None,
       tilt=0.0, alpha=1.0, seed=0) -> points (head, top, hand_l, hand_r, hip, s) in the caller's coordinates
    (x, y) is between the feet; at s = 1 a person is about 600 px to the top of the head, the head 208 px across.
    arms: (screen-left, screen-right), each an angle in degrees (0 hangs down, 90 points straight out, 180 up,
          negative crosses in front) or (upper, lower) for a bent arm. walk: a phase in radians. sit: on a seat.
    look: (x, y) in -1..1 turns the face on the sphere. L (the look): head (colour), outfit (plain, vest, suit,
          hoodie, zip, apron, hivis, bandana), top (outfit colour), trim (tie, bandana or vest colour), hat (bowler,
          flatcap, tophat, crown, hardhat, cap, beanie), hat_col, label (text on a hard hat or cap), stripes (cap
          stripe colour), hair (colour of the hair showing under a hat), glasses (round, rect), mustache (walrus,
          handlebar), blush.
    expr: neutral, smile, grin, happy, smug, angry, mad (purple head + steam), shock, wide, sad, worried, cry,
          talk, cool, starry, sleep, determined; '<expr>_talk' keeps that face and moves the mouth.
  Props: lemon, coin, cup, box3d, crate, stand, neon, sign, jar, piggy, cart, shelf, throne, tree, house, chart.
  Sets: sky, clouds, street. dof(c, r) blurs what is drawn inside it (depth of field); backdrop(c, key, fn) draws
  a static layer once and reuses it (cache every blurred background: blurring live costs ~170 ms a frame).
  Captions: chunk_captions(tl, narration_wav) splits each spoken line into 1-3 word captions timed to the audio.
  render(tl, scenes, outdir) writes one H.264 file per scene, like ../../kids-songs/storytime-kit, but with word
  captions (no hook card), a small punch-in at each cut and a short end fade.
"""
import contextlib
import math
import os
import random
import re
import subprocess
import sys

import numpy as np
import skia

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'kids-songs', 'storytime-kit'))
from storytime_kit import (W, H, FPS, X264, P, R, rect, rrect, circ, oval, line, poly, path, grect, lgrad, rgrad,  # noqa: E402,F401
                           mix, dk, lt, clamp, ease, eout, ramp, text, tw, glow, wrap, col, scene_spans, Ctx,
                           concat_and_mux)

# ---------------------------------------------------------------- settings
INK = '#17171C'                       # outlines, limbs, hands, feet, face
WHITE = '#F7F7F4'                     # head
PURPLE = '#7B4FC0'                    # an angry ('mad') head
GOLD = ('#FFE680', '#F2C230', '#B8821A')
OUTLINE = 4.5
HEAD_R, HEAD_Y = 104, -478            # head radius and centre height at s = 1
TORSO_TOP, TORSO_BOT, TORSO_WT, TORSO_WB = -392, -146, 92, 132
SHOULDER = (42, -364)
ARM_W, ARM_UP, ARM_LO, HAND_R = 9, 96, 88, 15
HIP_Y, LEG_X, LEG_W, FOOT = -150, 22, 9, (25, 12)
SIT_DROP = 70                         # how far a seated body sinks
CAP_Y, CAP_SIZE, CAP_STROKE = 1500, 92, 15     # word captions: centre height, size, black outline
CAP_HOLD = 0.35                       # a caption stays up this long after its words when nothing follows
PUNCH, PUNCH_T = 0.035, 0.18          # zoom punch-in at each cut
END_FADE, VIGNETTE = 0.6, 0.32

EXPR = {   # eyes, brows, mouth
    'neutral': ('dot', 'flat', 'line'), 'smile': ('dot', 'flat', 'smile'), 'grin': ('dot', 'up', 'grin'),
    'happy': ('happy', 'up', 'open'), 'smug': ('half', 'smug', 'smirk'), 'angry': ('dot', 'angry', 'frown'),
    'mad': ('dot', 'angry', 'shout'), 'shock': ('wide', 'up', 'o'), 'wide': ('wide', 'flat', 'line'),
    'sad': ('dot', 'worried', 'frown'), 'worried': ('dot', 'worried', 'wavy'), 'cry': ('dot', 'worried', 'frown'),
    'talk': ('dot', 'flat', 'talk'), 'cool': ('shades', 'flat', 'smirk'), 'starry': ('star', 'up', 'grin'),
    'sleep': ('closed', 'flat', 'line'), 'determined': ('dot', 'angry', 'line'),
}


# ---------------------------------------------------------------- small helpers
def _limb(x0, y0, a, ln):
    r = math.radians(a)
    return x0 + ln * math.sin(r), y0 + ln * math.cos(r)


def ball_shade(c, x, y, r, base, a=1.0, light=(-0.38, -0.42), outline=OUTLINE, rim=None):
    """A shaded sphere: lit from the upper left, darker to the lower right, an optional rim light, a toon outline."""
    hi, lo = lt(base, 0.55), dk(base, 0.74)
    c.drawCircle(x, y, r, P('#ffffff', a, shader=rgrad(x + light[0] * r, y + light[1] * r, r * 1.6,
                                                       [hi, base, dk(base, 0.9), lo], [0, 0.35, 0.62, 1])))
    if rim:
        q = skia.Path()
        q.addArc(R(x - r * 0.93, y - r * 0.93, r * 1.86, r * 1.86), -60, 120)
        c.drawPath(q, P(rim, 0.55 * a, sw=r * 0.1, blur=r * 0.04))
    if outline:
        circ(c, x, y, r, INK, a, sw=outline)


def _torso_path():
    t, b, wt, wb = TORSO_TOP, TORSO_BOT, TORSO_WT / 2, TORSO_WB / 2
    q = skia.Path()
    q.moveTo(-wt, t + 28)
    q.cubicTo(-wt, t - 6, wt, t - 6, wt, t + 28)
    q.cubicTo(wt + 10, t + 110, wb + 8, b - 50, wb - 4, b - 14)
    q.cubicTo(wb * 0.55, b + 10, -wb * 0.55, b + 10, -wb + 4, b - 14)
    q.cubicTo(-wb - 8, b - 50, -wt - 10, t + 110, -wt, t + 28)
    q.close()
    return q


TORSO = _torso_path()


def _cyl(colr, x0, x1):
    """Cylinder shading across x0..x1 for a body or a hat."""
    return lgrad(x0, 0, x1, 0, [dk(colr, 0.68), colr, lt(colr, 0.2), colr, dk(colr, 0.6)], [0, 0.28, 0.42, 0.66, 1])


def _outfit(c, L, colr):
    o = L.get('outfit', 'plain')
    trim = L.get('trim', '#C8343A')
    t = TORSO_TOP
    if o == 'vest':
        poly(c, [(-24, t + 2), (24, t + 2), (0, t + 74)], '#F4F2EC')
        for k in range(3):
            circ(c, 0, t + 96 + k * 42, 5.5, dk(colr, 0.55))
        line(c, -26, t + 4, -2, t + 80, dk(colr, 0.7), 4)
        line(c, 26, t + 4, 2, t + 80, dk(colr, 0.7), 4)
        if L.get('chain'):
            q = skia.Path()
            q.moveTo(-4, t + 130)
            q.quadTo(-30, t + 170, -50, t + 140)
            c.drawPath(q, P(GOLD[1], sw=3.5))
    elif o == 'suit':
        poly(c, [(-22, t + 2), (22, t + 2), (0, t + 80)], '#F4F2EC')
        poly(c, [(0, t + 12), (8, t + 26), (5, t + 100), (0, t + 112), (-5, t + 100), (-8, t + 26)], trim)
        poly(c, [(-24, t + 2), (-2, t + 84), (-34, t + 64)], dk(colr, 0.75))
        poly(c, [(24, t + 2), (2, t + 84), (34, t + 64)], dk(colr, 0.75))
    elif o == 'hoodie':
        oval(c, 0, t + 6, 44, 15, dk(colr, 0.78))
        line(c, 0, t + 20, 0, TORSO_BOT - 10, lt(colr, 0.25), 3)
        line(c, -12, t + 16, -13, t + 70, '#EDEAE2', 3)
        line(c, 12, t + 16, 13, t + 70, '#EDEAE2', 3)
        rrect(c, -40, t + 150, 80, 50, 12, dk(colr, 0.86))
    elif o == 'zip':
        poly(c, [(-26, t + 2), (26, t + 2), (16, t + 30), (-16, t + 30)], dk(colr, 0.7))
        line(c, 0, t + 24, 0, TORSO_BOT - 10, '#8A8E96', 3)
        circ(c, 0, t + 40, 4, '#C9CCD2')
    elif o == 'apron':
        rrect(c, -46, t + 60, 92, 200, 14, L.get('apron', '#F2EFE6'))
        line(c, -30, t + 60, -22, t, L.get('apron', '#F2EFE6'), 6)
        line(c, 30, t + 60, 22, t, L.get('apron', '#F2EFE6'), 6)
    elif o == 'hivis':
        for yy in (t + 110, t + 160):
            rect(c, -80, yy, 160, 14, '#E8EEF0')
    if o in ('plain', 'bandana', 'vest') and L.get('bandana'):
        poly(c, [(-30, t + 2), (30, t + 2), (0, t + 44)], L['bandana'])
    if o == 'plain' and L.get('collar', True):
        poly(c, [(-24, t + 2), (0, t + 24), (24, t + 2)], dk(colr, 0.78))


def _arm(c, side, spec, s_ink=ARM_W):
    x0, y0 = side * SHOULDER[0], SHOULDER[1]
    if isinstance(spec, (tuple, list)):
        a1, a2 = spec
        ex, ey = _limb(0, 0, a1, ARM_UP)
        hx, hy = _limb(ex, ey, a2, ARM_LO)
        pts = [(x0, y0), (x0 + side * ex, y0 + ey), (x0 + side * hx, y0 + hy)]
    else:
        hx, hy = _limb(0, 0, spec, ARM_UP + ARM_LO)
        pts = [(x0, y0), (x0 + side * hx, y0 + hy)]
    q = skia.Path()
    q.moveTo(*pts[0])
    for p_ in pts[1:]:
        q.lineTo(*p_)
    c.drawPath(q, P(INK, sw=s_ink))
    hx_, hy_ = pts[-1]
    ball_shade(c, hx_, hy_, HAND_R, '#2A2A32', outline=0)
    return hx_, hy_


# ---------------------------------------------------------------- face, hair, hats
def _fp(u, v, yaw, pitch):
    a, b = u + yaw, v + pitch
    return HEAD_R * math.sin(a), HEAD_Y + HEAD_R * math.sin(b), math.cos(a), math.cos(b)


def _feature(c, u, v, yaw, pitch, fn):
    x, y, sx, sy = _fp(u, v, yaw, pitch)
    if sx < 0.12 or sy < 0.12:
        return
    c.save()
    c.translate(x, y)
    c.scale(max(sx, 0.2), max(sy, 0.2))
    fn(c)
    c.restore()


def _star(c, r, colr):
    pts = [(r * (1 if k % 2 == 0 else 0.45) * math.cos(-math.pi / 2 + math.pi * k / 5),
            r * (1 if k % 2 == 0 else 0.45) * math.sin(-math.pi / 2 + math.pi * k / 5)) for k in range(10)]
    poly(c, pts, colr)
    c.drawPath(path(pts), P(INK, sw=2.5))


def _face(c, L, expr, look, t, seed):
    talking = expr.endswith('_talk')
    base = expr[:-5] if talking else expr
    eyes, brows, mouth = EXPR.get(base, EXPR['neutral'])
    if talking or base == 'talk':
        mouth = 'talk'
    yaw, pitch = look[0] * 0.55, look[1] * 0.35
    blink = eyes in ('dot', 'half') and ((t * 0.29 + seed * 0.37) % 1.0) < 0.03
    if L.get('blush'):
        for sx in (-1, 1):
            _feature(c, sx * 0.55, 0.16, yaw, pitch, lambda cc: oval(cc, 0, 0, 16, 9, '#F29A9A', 0.4))
    for sx in (-1, 1):
        u, v = sx * 0.33, -0.02
        if blink or eyes == 'closed':
            _feature(c, u, v, yaw, pitch, lambda cc: line(cc, -11, 2, 11, 2, INK, 5))
        elif eyes == 'dot':
            def f(cc):
                oval(cc, look[0] * 3, 0, 10, 14, INK)
                circ(cc, look[0] * 3 - 3, -5, 3, '#FFFFFF', 0.9)
            _feature(c, u, v, yaw, pitch, f)
        elif eyes == 'half':
            def f(cc):
                q = skia.Path()
                q.addArc(R(-10, -14, 20, 28), 0, 180)
                q.close()
                cc.drawPath(q, P(INK))
                line(cc, -12, 0, 12, -1, INK, 4)
            _feature(c, u, v, yaw, pitch, f)
        elif eyes == 'wide':
            def f(cc):
                circ(cc, 0, 0, 25, '#FFFFFF')
                circ(cc, 0, 0, 25, INK, sw=5)
                circ(cc, look[0] * 7, look[1] * 5, 9, INK)
            _feature(c, u, v, yaw, pitch, f)
        elif eyes == 'happy':
            def f(cc):
                q = skia.Path()
                q.moveTo(-12, 4)
                q.quadTo(0, -14, 12, 4)
                cc.drawPath(q, P(INK, sw=5.5))
            _feature(c, u, v, yaw, pitch, f)
        elif eyes == 'star':
            _feature(c, u, v, yaw, pitch, lambda cc: _star(cc, 20, GOLD[1]))
    if eyes == 'shades':
        x, y, sx, _ = _fp(0, -0.02, yaw, pitch)
        rrect(c, x - 70 * sx, y - 16, 140 * sx, 34, 14, INK)
        line(c, x - 50 * sx, y - 8, x - 28 * sx, y - 8, '#6A6E78', 4)
    gl = L.get('glasses')
    if gl and eyes != 'shades':
        for sx in (-1, 1):
            if gl == 'round':
                _feature(c, sx * 0.33, -0.02, yaw, pitch, lambda cc: circ(cc, 0, 0, 25, INK, sw=4.5))
            else:
                _feature(c, sx * 0.33, -0.02, yaw, pitch, lambda cc: rrect(cc, -27, -18, 54, 34, 6, INK, sw=4.5))
        x0, y0, _, _ = _fp(-0.08, -0.04, yaw, pitch)
        x1, y1, _, _ = _fp(0.08, -0.04, yaw, pitch)
        line(c, x0, y0, x1, y1, INK, 4)
    ang = {'flat': (0, 0), 'up': (-6, -6), 'angry': (22, -22), 'worried': (-18, 18), 'smug': (0, -16)}[brows]
    rise = -0.42 if brows == 'up' else (-0.34 if brows in ('angry',) else -0.37)
    for k, sx in enumerate((-1, 1)):
        a = ang[k] if brows != 'smug' else (0 if sx < 0 else -14)
        dv = -0.06 if (brows == 'smug' and sx > 0) else 0.0

        def f(cc, a=a):
            cc.save()
            cc.rotate(a)
            line(cc, -21, 0, 21, 0, INK, 10)
            cc.restore()
        _feature(c, sx * 0.33, rise + dv, yaw, pitch, f)
    mus = L.get('mustache')
    if mus:
        mcol = L.get('mustache_col', '#3A2A20')

        def fm(cc):
            if mus == 'handlebar':
                q = skia.Path()
                q.moveTo(0, -4)
                q.cubicTo(-20, -14, -34, 8, -46, -10)
                q.cubicTo(-40, 10, -16, 12, 0, 4)
                q.cubicTo(16, 12, 40, 10, 46, -10)
                q.cubicTo(34, 8, 20, -14, 0, -4)
                cc.drawPath(q, P(mcol))
            else:
                q = skia.Path()
                q.moveTo(-40, 8)
                q.cubicTo(-38, -16, 38, -16, 40, 8)
                q.cubicTo(20, 0, -20, 0, -40, 8)
                cc.drawPath(q, P(mcol))
        _feature(c, 0, 0.22, yaw, pitch, fm)

    def fmouth(cc):
        if mouth == 'line':
            line(cc, -15, 0, 15, 0, INK, 6)
        elif mouth == 'smile':
            q = skia.Path()
            q.moveTo(-20, -4)
            q.quadTo(0, 14, 20, -4)
            cc.drawPath(q, P(INK, sw=6))
        elif mouth == 'frown':
            q = skia.Path()
            q.moveTo(-18, 8)
            q.quadTo(0, -8, 18, 8)
            cc.drawPath(q, P(INK, sw=6))
        elif mouth == 'smirk':
            q = skia.Path()
            q.moveTo(-18, 2)
            q.quadTo(4, 8, 20, -8)
            cc.drawPath(q, P(INK, sw=6))
        elif mouth == 'wavy':
            q = skia.Path()
            q.moveTo(-20, 2)
            for k in range(4):
                q.quadTo(-15 + k * 10, -6 if k % 2 == 0 else 8, -10 + k * 10, 2)
            cc.drawPath(q, P(INK, sw=5))
        elif mouth in ('grin', 'open'):
            q = skia.Path()
            q.moveTo(-34, -8)
            q.lineTo(34, -8)
            q.quadTo(30, 30, 0, 32)
            q.quadTo(-30, 30, -34, -8)
            q.close()
            cc.drawPath(q, P('#FFFFFF' if mouth == 'grin' else '#3A1A22'))
            if mouth == 'grin':
                line(cc, -30, 6, 30, 6, INK, 3)
                for k in (-15, 0, 15):
                    line(cc, k, -8, k, 24, INK, 2.5)
            else:
                oval(cc, 0, 22, 16, 9, '#E8707A')
            cc.drawPath(q, P(INK, sw=5))
        elif mouth == 'shout':
            oval(cc, 0, 6, 22, 26, '#3A1A22')
            oval(cc, 0, 20, 13, 9, '#E8707A')
            oval(cc, 0, 6, 22, 26, INK, sw=5)
        elif mouth == 'o':
            oval(cc, 0, 4, 10, 13, '#3A1A22')
            oval(cc, 0, 4, 10, 13, INK, sw=4)
        elif mouth == 'talk':
            h = 3 + 11 * abs(math.sin(t * 13 + seed))
            oval(cc, 0, 4, 15, h, '#3A1A22')
            oval(cc, 0, 4, 15, h, INK, sw=4)
    _feature(c, 0, 0.36 if not mus else 0.42, yaw, pitch, fmouth)
    if base == 'cry':
        for sx in (-1, 1):
            x, y, _, _ = _fp(sx * 0.33, 0.1, yaw, pitch)
            yy = y + (t * 90 + sx * 17) % 50
            oval(c, x, yy, 6, 9, '#8CC8F0', 0.9)


def _hair(c, L, look):
    hc = L.get('hair')
    if not hc:
        return
    c.save()
    q = skia.Path()
    q.addCircle(0, HEAD_Y, HEAD_R - 1)
    c.clipPath(q, skia.ClipOp.kIntersect, True)
    side = -1 if look[0] >= 0 else 1                 # the back of the head
    oval(c, side * HEAD_R * 0.85, HEAD_Y - HEAD_R * 0.35, HEAD_R * 0.55, HEAD_R * 0.75, hc)
    oval(c, 0, HEAD_Y - HEAD_R * 0.9, HEAD_R * 0.9, HEAD_R * 0.32, hc)
    c.restore()


def _hat(c, L, look, t):
    hat = L.get('hat')
    if not hat:
        return
    r = HEAD_R
    hc = L.get('hat_col', {'bowler': '#3E3E46', 'flatcap': '#5A6478', 'tophat': '#22222A', 'hardhat': '#F2C230',
                           'cap': '#C8343A', 'beanie': '#3C6E9E'}.get(hat, '#3E3E46'))
    sh = look[0] * r * 0.18
    by = HEAD_Y - r * 0.56
    if hat == 'crown':
        g0, g1, g2 = GOLD
        top = by - r * 0.5
        for k in range(5):
            xx = -r * 0.62 + k * r * 0.31 + sh
            poly(c, [(xx - r * 0.13, by - r * 0.05), (xx, top), (xx + r * 0.13, by - r * 0.05)], g1)
            c.drawPath(path([(xx - r * 0.13, by - r * 0.05), (xx, top), (xx + r * 0.13, by - r * 0.05)]),
                       P(g2, sw=3))
            ball_shade(c, xx, top, r * 0.07, g1, outline=2.5)
        q = skia.Path()
        q.moveTo(-r * 0.74 + sh, by - r * 0.08)
        q.lineTo(r * 0.74 + sh, by - r * 0.08)
        q.lineTo(r * 0.7 + sh, by + r * 0.2)
        q.quadTo(sh, by + r * 0.3, -r * 0.7 + sh, by + r * 0.2)
        q.close()
        c.drawPath(q, P('#ffffff', shader=lgrad(0, by - r * 0.08, 0, by + r * 0.28, [g0, g1, g2])))
        c.drawPath(q, P(g2, sw=3.5))
        for k, jc in enumerate(('#C8343A', '#3C6EE0', '#C8343A')):
            ball_shade(c, -r * 0.36 + k * r * 0.36 + sh, by + r * 0.1, r * 0.07, jc, outline=2)
        return
    if hat == 'tophat':
        top = by - r * 0.95
        rect(c, -r * 0.5 + sh, top, r, by - top, '#000000')
        c.drawRect(R(-r * 0.5 + sh, top, r, by - top), P('#ffffff', shader=_cyl(hc, -r * 0.5 + sh, r * 0.5 + sh)))
        rect(c, -r * 0.5 + sh, by - r * 0.26, r, r * 0.16, L.get('band', GOLD[1]))
        oval(c, sh, top, r * 0.5, r * 0.1, lt(hc, 0.12))
        rect(c, -r * 0.5 + sh, top, r, by - top, INK, sw=OUTLINE)
        oval(c, sh, by, r * 0.9, r * 0.13, hc)
        oval(c, sh, by, r * 0.9, r * 0.13, INK, sw=OUTLINE)
        return
    if hat == 'flatcap':
        q = skia.Path()
        q.moveTo(-r * 0.96, by + r * 0.12)
        q.cubicTo(-r * 0.98, by - r * 0.55, r * 0.98, by - r * 0.55, r * 0.98, by + r * 0.1)
        q.close()
        c.drawPath(q, P('#ffffff', shader=_cyl(hc, -r, r)))
        if L.get('stripes'):
            c.save()
            c.clipPath(q, skia.ClipOp.kIntersect, True)
            for k in range(-6, 7):
                line(c, k * r * 0.16 + sh, by - r * 0.6, k * r * 0.19 + sh, by + r * 0.2, L['stripes'], r * 0.06)
            c.restore()
        c.drawPath(q, P(INK, sw=OUTLINE))
        q = skia.Path()
        q.moveTo(-r * 0.6 + sh, by + r * 0.08)
        q.quadTo(sh, by + r * 0.34, r * 0.6 + sh, by + r * 0.08)
        q.close()
        c.drawPath(q, P(dk(hc, 0.75)))
        c.drawPath(q, P(INK, sw=OUTLINE))
        circ(c, sh, by - r * 0.36, r * 0.06, dk(hc, 0.7))
        return
    if hat == 'beanie':
        q = skia.Path()
        q.moveTo(-r * 0.92, by + r * 0.1)
        q.cubicTo(-r * 0.92, by - r * 0.8, r * 0.92, by - r * 0.8, r * 0.92, by + r * 0.1)
        q.close()
        c.drawPath(q, P('#ffffff', shader=_cyl(hc, -r, r)))
        c.drawPath(q, P(INK, sw=OUTLINE))
        rrect(c, -r * 0.95, by - r * 0.05, r * 1.9, r * 0.26, r * 0.1, dk(hc, 0.82))
        rrect(c, -r * 0.95, by - r * 0.05, r * 1.9, r * 0.26, r * 0.1, INK, sw=OUTLINE)
        ball_shade(c, 0, by - r * 0.62, r * 0.14, lt(hc, 0.2), outline=3)
        return
    # dome hats: bowler, hard hat, cap
    dome_h = {'bowler': 0.66, 'hardhat': 0.62, 'cap': 0.55}[hat]
    q = skia.Path()
    q.moveTo(-r * 0.8, by + r * 0.06)
    q.cubicTo(-r * 0.82, by - r * dome_h * 1.3, r * 0.82, by - r * dome_h * 1.3, r * 0.8, by + r * 0.06)
    q.close()
    if hat == 'bowler':
        oval(c, sh, by + r * 0.04, r * 1.0, r * 0.17, dk(hc, 0.8))
        oval(c, sh, by + r * 0.04, r * 1.0, r * 0.17, INK, sw=OUTLINE)
    if hat == 'hardhat':
        oval(c, sh, by + r * 0.06, r * 1.04, r * 0.15, dk(hc, 0.86))
        oval(c, sh, by + r * 0.06, r * 1.04, r * 0.15, INK, sw=OUTLINE)
    c.drawPath(q, P('#ffffff', shader=rgrad(-r * 0.3, by - r * 0.5, r * 1.3, [lt(hc, 0.3), hc, dk(hc, 0.7)])))
    c.drawPath(q, P(INK, sw=OUTLINE))
    if hat == 'bowler':
        rect(c, -r * 0.78, by - r * 0.16, r * 1.56, r * 0.14, dk(hc, 0.7))
        circ(c, -r * 0.32, by - r * 0.6, r * 0.09, '#FFFFFF', 0.25)
    if hat == 'hardhat':
        line(c, sh, by - r * 0.78, sh, by - r * 0.1, dk(hc, 0.8), 6)
        circ(c, -r * 0.36, by - r * 0.62, r * 0.1, '#FFFFFF', 0.35)
    if hat == 'cap':
        q2 = skia.Path()
        q2.moveTo(-r * 0.62 + sh * 2, by + r * 0.02)
        q2.quadTo(sh * 2, by + r * 0.36, r * 0.62 + sh * 2, by + r * 0.02)
        q2.close()
        c.drawPath(q2, P(dk(hc, 0.78)))
        c.drawPath(q2, P(INK, sw=OUTLINE))
        circ(c, sh, by - r * 0.72, r * 0.06, dk(hc, 0.7))
    lab = L.get('label')
    if lab and hat in ('hardhat', 'cap'):
        lw_ = r * 1.18
        ly = by - r * (0.36 if hat == 'hardhat' else 0.3)
        rrect(c, -lw_ / 2 + sh, ly - r * 0.15, lw_, r * 0.3, r * 0.06, L.get('label_bg', '#F6F4EE'))
        size = min(r * 0.25, lw_ * 0.9 / max(1, len(lab)) * 1.6)
        text(c, lab, sh, ly + size * 0.36, size, L.get('label_col', INK), tf='bold')


def crown(c, hx, hy, s=1.0, t=0.0):
    """Just the crown, for a head centred at (hx, hy) on a person of size s (to drop one onto a head)."""
    c.save()
    c.translate(hx, hy)
    c.scale(s, s)
    c.translate(0, -HEAD_Y)
    _hat(c, dict(hat='crown'), (0.0, 0.0), t)
    c.restore()


def steam(c, hx, hy, r, t, a=1.0):
    """White puffs rising from both sides of an angry head."""
    for side in (-1, 1):
        for k in range(3):
            ph = (t * 1.6 + k / 3 + (0.5 if side > 0 else 0)) % 1.0
            px = hx + side * (r * 0.95 + r * 0.4 * ph)
            py = hy - r * 0.4 - r * 1.0 * ph
            rr = r * (0.16 + 0.16 * ph)
            for dx, dy, f in ((0, 0, 1), (-0.7, 0.3, 0.75), (0.7, 0.3, 0.75)):
                circ(c, px + dx * rr, py + dy * rr, rr * f, '#FFFFFF', a * (1 - ph) * 0.95)


def sweat(c, x, y, s=1.0, a=1.0):
    if a <= 0:
        return
    q = skia.Path()
    q.moveTo(x, y - 24 * s)
    q.quadTo(x + 18 * s, y + 2 * s, x, y + 12 * s)
    q.quadTo(x - 18 * s, y + 2 * s, x, y - 24 * s)
    c.drawPath(q, P('#9FD4F4', a))
    c.drawPath(q, P(INK, a, sw=3 * s))


# ---------------------------------------------------------------- the person
def ball(c, x, y, s=1.0, L=None, arms=(8, 8), expr='neutral', look=(0.0, 0.0), t=0.0, walk=None, sit=False,
         hold=None, tilt=0.0, alpha=1.0, seed=0, rim=None, shadow=True):
    L = L or {}
    colr = L.get('top', '#3C6E9E')
    mad = expr.startswith('mad')
    if isinstance(look, (int, float)):
        look = (float(look), 0.0)
    if alpha < 1:
        c.saveLayerAlpha(None, int(255 * clamp(alpha)))
    c.save()
    c.translate(x, y)
    c.scale(s, s)
    if shadow:
        oval(c, 0, 0, 92, 16, '#000000', 0.25, blur=10)
    c.rotate(tilt)
    al, ar = arms
    la = ra = 0.0
    bob = 0.0
    if walk is not None:
        sw = math.sin(walk)
        bob = -abs(math.cos(walk)) * 8
        la, ra = 20 * sw, -20 * sw
        al = (al + 14 * sw) if not isinstance(al, (tuple, list)) else (al[0] + 18 * sw, al[1] + 18 * sw)
        ar = (ar - 14 * sw) if not isinstance(ar, (tuple, list)) else (ar[0] - 18 * sw, ar[1] - 18 * sw)
    c.translate(0, bob)
    if sit:
        for sx in (-1, 1):
            line(c, sx * LEG_X, HIP_Y + SIT_DROP, sx * (LEG_X + 6), -12, INK, LEG_W)
            oval(c, sx * (LEG_X + 12), -8, FOOT[0], FOOT[1], INK)
        c.translate(0, SIT_DROP)
    else:
        for sx, ang in ((-1, la), (1, ra)):
            ex, ey = _limb(sx * LEG_X, HIP_Y, ang, -HIP_Y - 10)
            line(c, sx * LEG_X, HIP_Y, ex, ey, INK, LEG_W)
            oval(c, ex + sx * 8, ey + 2, FOOT[0], FOOT[1], INK)
            oval(c, ex + sx * 8 - 6, ey - 3, 8, 3, '#4A4A52')
    # body
    c.drawPath(TORSO, P('#ffffff', shader=_cyl(colr, -TORSO_WB / 2, TORSO_WB / 2)))
    c.save()
    c.clipPath(TORSO, skia.ClipOp.kIntersect, True)
    _outfit(c, L, colr)
    c.drawRect(R(-80, TORSO_BOT - 90, 160, 110), P('#ffffff', shader=lgrad(0, TORSO_BOT - 90, 0, TORSO_BOT,
                                                                          [('#000000', 0.0), ('#000000', 0.2)])))
    c.restore()
    c.drawPath(TORSO, P(INK, sw=OUTLINE))
    hl = _arm(c, -1, al)
    hr = _arm(c, 1, ar)
    # head
    oval(c, 0, HEAD_Y + HEAD_R * 0.9, HEAD_R * 0.6, HEAD_R * 0.16, '#000000', 0.25, blur=8)
    ball_shade(c, 0, HEAD_Y, HEAD_R, PURPLE if mad else L.get('head', WHITE), rim=rim)
    _hair(c, L, look)
    _face(c, L, expr, look, t, seed)
    _hat(c, L, look, t)
    if mad:
        steam(c, 0, HEAD_Y, HEAD_R, t)
    if hold:
        c.save()
        c.translate(*hr)
        hold(c)
        c.restore()
    c.restore()
    if alpha < 1:
        c.restore()
    off = bob + (SIT_DROP if sit else 0)
    ct, st = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))

    def to_caller(px, py):
        py += off
        rx, ry = px * ct - py * st, px * st + py * ct
        return x + s * rx, y + s * ry
    return {'head': to_caller(0, HEAD_Y), 'top': to_caller(0, HEAD_Y - HEAD_R), 'hand_l': to_caller(*hl),
            'hand_r': to_caller(*hr), 'hip': to_caller(0, HIP_Y), 's': s}


# ---------------------------------------------------------------- props
def lemon(c, x, y, s=1.0, rot=0.0, leaf=False, a=1.0):
    c.save()
    c.translate(x, y)
    c.rotate(rot)
    c.scale(s, s)
    q = skia.Path()
    q.moveTo(-46, 0)
    q.cubicTo(-40, -34, 40, -34, 46, 0)
    q.cubicTo(40, 34, -40, 34, -46, 0)
    q.close()
    c.drawPath(q, P('#ffffff', a, shader=rgrad(-14, -12, 60, ['#FFF49A', '#F6D232', '#D9A818'])))
    circ(c, -50, 0, 6, '#E8C020', a)
    circ(c, 50, 0, 6, '#E8C020', a)
    oval(c, -14, -12, 14, 6, '#FFFFFF', 0.55 * a)
    c.drawPath(q, P(INK, a, sw=3.5))
    if leaf:
        q2 = skia.Path()
        q2.moveTo(44, -6)
        q2.quadTo(70, -36, 92, -20)
        q2.quadTo(70, 0, 44, -6)
        c.drawPath(q2, P('#5AA84A', a))
        c.drawPath(q2, P(INK, a, sw=3))
    c.restore()


def coin(c, x, y, r=30, a=1.0, edge=1.0):
    """A gold coin facing the camera; edge 0..1 squashes it as it spins."""
    rx = r * max(0.08, abs(edge))
    oval(c, x + 3, y + 5, rx, r, GOLD[2], a)
    c.drawOval(R(x - rx, y - r, 2 * rx, 2 * r), P('#ffffff', a, shader=rgrad(x - rx * 0.3, y - r * 0.35, r * 1.4,
                                                                                [GOLD[0], GOLD[1], GOLD[2]])))
    oval(c, x, y, rx * 0.72, r * 0.72, GOLD[2], a, sw=3)
    if abs(edge) > 0.5:
        text(c, '$', x, y + r * 0.36, r * 1.0 * abs(edge), GOLD[2], a, tf='bold')
    oval(c, x, y, rx, r, INK, a, sw=3)


def cup(c, x, y, s=1.0, full=1.0):
    c.save()
    c.translate(x, y)
    c.scale(s, s)
    q = path([(-34, -110), (34, -110), (26, 0), (-26, 0)])
    c.drawPath(q, P('#ffffff', shader=_cyl('#F4F2EC', -34, 34)))
    if full > 0:
        oval(c, 0, -104, 32, 8, '#F6D95A')
    line(c, 8, -104, 30, -160, '#E8503A', 7)
    rect(c, -30, -70, 60, 26, '#F2C230')
    c.drawPath(q, P(INK, sw=3.5))
    c.restore()


def box3d(c, x, y, w, h, d, colr, a=1.0, outline=3.0):
    """A box whose front face has its bottom-left corner at (x, y); depth d goes up and to the right."""
    dx, dy = d * 0.6, -d * 0.5
    top = [(x, y - h), (x + w, y - h), (x + w + dx, y - h + dy), (x + dx, y - h + dy)]
    side = [(x + w, y), (x + w, y - h), (x + w + dx, y - h + dy), (x + w + dx, y + dy)]
    poly(c, top, lt(colr, 0.22), a)
    poly(c, side, dk(colr, 0.72), a)
    c.drawRect(R(x, y - h, w, h), P('#ffffff', a, shader=lgrad(x, y - h, x, y, [colr, dk(colr, 0.9)])))
    if outline:
        for pts in (top, side):
            c.drawPath(path(pts), P(INK, a, sw=outline))
        rect(c, x, y - h, w, h, INK, a, sw=outline)


def crate(c, x, y, w=150, h=100, d=60, lemons=0, t=0.0):
    if lemons:
        rng = random.Random(int(x * 7 + y))
        for k in range(lemons):
            lemon(c, x + 20 + rng.random() * (w - 20) + d * 0.3, y - h - 6 - rng.random() * 18, 0.42,
                  rng.uniform(-30, 30))
    box3d(c, x, y, w, h, d, '#B07A46')
    for k in range(1, 3):
        line(c, x, y - h * k / 3, x + w, y - h * k / 3, '#7A4E26', 4)


def stand(c, x, y, s=1.0, awning=('#F2C230', '#FFFFFF'), sign='LEMONADE', price='50¢', wood='#C98A4E',
          sign_col='#F6F0DE', ink='#2E5A2E'):
    """A lemonade stand with its counter's front-bottom centre at (x, y); its counter top is 240*s up, and a
    person of the same size standing at (x, y) behind it shows from the chest up under the awning."""
    c.save()
    c.translate(x, y)
    c.scale(s, s)
    for sx in (-1, 1):
        rect(c, sx * 190 - 8, -680, 16, 680, dk(wood, 0.75))
        rect(c, sx * 190 - 8, -680, 16, 680, INK, sw=3)
    n = 8
    for k in range(n):
        x0 = -230 + k * 460 / n
        poly(c, [(x0, -700), (x0 + 460 / n, -700), (x0 + 460 / n, -630), (x0, -630)], awning[k % 2])
        q = skia.Path()
        q.addArc(R(x0, -656, 460 / n, 52), 0, 180)
        c.drawPath(q, P(awning[k % 2]))
    rect(c, -230, -720, 460, 30, dk(awning[0], 0.85))
    rect(c, -230, -720, 460, 100, INK, sw=3)
    box3d(c, -210, 0, 420, 240, 70, wood)
    for k in range(1, 4):
        line(c, -210, -60 * k, 210, -60 * k, dk(wood, 0.8), 3)
    if sign:
        rrect(c, -170, -216, 340, 110, 12, sign_col)
        rrect(c, -170, -216, 340, 110, 12, INK, sw=3.5)
        size = min(64, 320 / max(1, len(sign)) * 1.6)
        text(c, sign, 0, -150, size, ink, tf='bold')
    if price:
        ball_shade(c, 160, -232, 46, '#FFFFFF', outline=3.5)
        text(c, price, 160, -218, 36, '#C8343A', tf='bold')
    c.restore()


def neon(c, txt, x, y, size, colr='#FF4FA0', a=1.0, flicker=1.0, tf='bold'):
    """Glowing tube lettering centred on (x, y)."""
    a = a * flicker
    text(c, txt, x, y, size, colr, 0.9 * a, tf=tf, blur=size * 0.35)
    text(c, txt, x, y, size, colr, a, tf=tf, blur=size * 0.08)
    text(c, txt, x, y, size, lt(colr, 0.7), a, tf=tf)


def sign(c, x, y, w, h, txt, size=None, bg='#F6F0DE', ink='#2A2420', rot=0.0, post=True):
    c.save()
    c.translate(x, y)
    c.rotate(rot)
    if post:
        rect(c, -7, 0, 14, h * 2.4, '#6B4A2E')
        rect(c, -7, 0, 14, h * 2.4, INK, sw=3)
    rrect(c, -w / 2, -h, w, h, 10, bg)
    rrect(c, -w / 2, -h, w, h, 10, INK, sw=3.5)
    size = size or min(h * 0.6, w / max(1, len(txt)) * 1.7)
    text(c, txt, 0, -h / 2 + size * 0.36, size, ink, tf='bold')
    c.restore()


def jar(c, x, y, s=1.0, fill=0.5, t=0.0):
    c.save()
    c.translate(x, y)
    c.scale(s, s)
    q = skia.Path()
    q.addRRect(skia.RRect.MakeRectXY(R(-70, -190, 140, 190), 30, 30))
    c.save()
    c.clipPath(q, skia.ClipOp.kIntersect, True)
    rng = random.Random(3)
    for k in range(int(40 * fill)):
        coin(c, -50 + rng.random() * 100, -16 - (k // 6) * 24 - rng.random() * 8, 18, edge=0.4 + rng.random() * 0.6)
    c.restore()
    c.drawPath(q, P('#CFE6F0', 0.25))
    rect(c, -48, -190, 22, 150, '#FFFFFF', 0.35)
    c.drawPath(q, P(INK, sw=4))
    rrect(c, -78, -214, 156, 34, 8, '#8A8E96')
    rrect(c, -78, -214, 156, 34, 8, INK, sw=3.5)
    c.restore()


def piggy(c, x, y, s=1.0, broken=0.0):
    c.save()
    c.translate(x, y)
    c.scale(s, s)
    pink = '#F4A6B8'
    for lx in (-60, -20, 30, 66):
        rrect(c, lx - 14, -40, 28, 44, 8, dk(pink, 0.85))
    if broken < 0.5:
        ball_shade(c, 0, -110, 100, pink, outline=OUTLINE)
        oval(c, 96, -110, 26, 32, lt(pink, 0.1))
        oval(c, 96, -110, 26, 32, INK, sw=3.5)
        for k in (-8, 8):
            circ(c, 98, -110 + k, 4, INK)
        poly(c, [(30, -196), (60, -232), (66, -186)], pink)
        circ(c, 50, -140, 7, INK)
        rect(c, -26, -212, 52, 8, INK)
    else:
        for k, (dx, dy, rr) in enumerate(((-60, -60, -20), (40, -70, 25), (-10, -150, 8))):
            c.save()
            c.translate(dx * broken, dy * broken)
            c.rotate(rr * broken)
            poly(c, [(-60 + 40 * k, -40), (-20 + 40 * k, -190), (20 + 40 * k, -60)], pink)
            c.drawPath(path([(-60 + 40 * k, -40), (-20 + 40 * k, -190), (20 + 40 * k, -60)]), P(INK, sw=3.5))
            c.restore()
    c.restore()


def cart(c, x, y, s=1.0, load=None):
    """A shopping cart rolling to the right; load(c) draws its contents above the basket."""
    c.save()
    c.translate(x, y)
    c.scale(s, s)
    if load:
        load(c)
    q = path([(-160, -260), (150, -260), (120, -90), (-130, -90)])
    c.drawPath(q, P('#9AA4B0', 0.35))
    for k in range(7):
        xx = -150 + k * 48
        line(c, xx, -258, xx * 0.86 + 6, -92, '#7A8490', 4)
    for k in range(3):
        yy = -240 + k * 55
        line(c, -158 + k * 9, yy, 146 - k * 9, yy, '#7A8490', 4)
    c.drawPath(q, P(INK, sw=4))
    line(c, -160, -260, -200, -300, INK, 6)
    line(c, -200, -300, -230, -300, INK, 8)
    line(c, -130, -90, -120, -40, INK, 5)
    line(c, 120, -90, 110, -40, INK, 5)
    line(c, -130, -40, 120, -40, INK, 5)
    for wx in (-110, 100):
        circ(c, wx, -18, 18, '#2A2A32')
        circ(c, wx, -18, 7, '#9AA4B0')
    c.restore()


def shelf(c, x, y, w, h, rows=4, seed=1, empty_row=None, items=None):
    """A store shelf unit with its bottom-left at (x, y): coloured boxes and tins on each row."""
    rng = random.Random(seed)
    box3d(c, x, y, w, h, 40, '#E8E2D6', outline=3)
    rh = h / rows
    cols = items or ['#C8343A', '#3C6EE0', '#F2C230', '#4E9A4E', '#E8873A', '#7A4FB8']
    for r in range(rows):
        yy = y - r * rh
        rect(c, x, yy - 14, w, 14, '#B8B2A6')
        if r == empty_row:
            continue
        xx = x + 10
        while xx < x + w - 40:
            bw = 30 + rng.random() * 30
            bh = rh * (0.45 + rng.random() * 0.35)
            colr = rng.choice(cols)
            rect(c, xx, yy - 14 - bh, bw, bh, colr)
            rect(c, xx + 4, yy - 14 - bh + 8, bw - 8, bh * 0.25, '#FFFFFF', 0.5)
            rect(c, xx, yy - 14 - bh, bw, bh, INK, sw=2)
            xx += bw + 6


def throne(c, x, y, s=1.0, colr='#B8283A'):
    """A gold-trimmed throne seen from the front; its seat at y - 260*s (sit a person with feet at y)."""
    c.save()
    c.translate(x, y)
    c.scale(s, s)
    rrect(c, -170, -720, 340, 520, 60, GOLD[2])
    rrect(c, -150, -700, 300, 480, 50, colr)
    c.drawRRect(skia.RRect.MakeRectXY(R(-150, -700, 300, 480), 50, 50),
                P('#ffffff', shader=_cyl(colr, -150, 150)))
    rrect(c, -170, -720, 340, 520, 60, INK, sw=4)
    for sx in (-1, 1):
        rrect(c, sx * 190 - 40, -330, 80, 330, 30, GOLD[1])
        rrect(c, sx * 190 - 40, -330, 80, 330, 30, INK, sw=4)
        ball_shade(c, sx * 190, -340, 36, GOLD[1], outline=3)
    rrect(c, -160, -230, 320, 70, 20, dk(colr, 0.8))
    rrect(c, -160, -230, 320, 70, 20, INK, sw=4)
    rect(c, -150, -160, 300, 160, GOLD[2])
    rect(c, -150, -160, 300, 160, INK, sw=4)
    c.restore()


def tree(c, x, y, s=1.0, colr='#5E9A4A'):
    c.save()
    c.translate(x, y)
    c.scale(s, s)
    rect(c, -16, -220, 32, 220, '#6B4A2E')
    rect(c, -16, -220, 32, 220, INK, sw=3)
    for dx, dy, r in ((-70, -300, 110), (70, -310, 110), (0, -400, 130)):
        ball_shade(c, dx, dy, r, colr, outline=3.5)
    c.restore()


def house(c, x, y, w=420, h=320, wall='#E8D8B0', roof='#8A4A3A', door='#5A7A9A', s=1.0):
    """A suburban house front with its ground-centre at (x, y)."""
    c.save()
    c.translate(x, y)
    c.scale(s, s)
    box3d(c, -w / 2, 0, w, h, 60, wall, outline=3)
    poly(c, [(w / 2 + 30, -h), (w / 2 + 66, -h - 30), (36, -h - h * 0.55 - 30), (0, -h - h * 0.55)], dk(roof, 0.75))
    c.drawPath(path([(-w / 2 - 30, -h), (w / 2 + 30, -h), (0, -h - h * 0.55)]), P(roof))
    c.drawPath(path([(-w / 2 - 30, -h), (w / 2 + 30, -h), (0, -h - h * 0.55)]), P(INK, sw=3))
    rect(c, -40, -150, 80, 150, door)
    rect(c, -40, -150, 80, 150, INK, sw=3)
    for wx in (-w / 2 + 40, w / 2 - 130):
        rect(c, wx, -h + 60, 90, 80, '#BFE0F0')
        rect(c, wx, -h + 60, 90, 80, INK, sw=3)
        line(c, wx + 45, -h + 60, wx + 45, -h + 140, INK, 3)
    c.restore()


def chart(c, x, y, w, h, u=1.0, colr='#5AE07A', bg='#0E2A3A'):
    """A rising line chart with its bottom-left at (x, y); u 0..1 draws it."""
    rrect(c, x, y - h, w, h, 18, bg)
    for k in range(1, 5):
        line(c, x, y - h * k / 5, x + w, y - h * k / 5, lt(bg, 0.15), 3)
        line(c, x + w * k / 5, y - h, x + w * k / 5, y, lt(bg, 0.15), 3)
    pts = [(0.0, 0.1), (0.15, 0.18), (0.3, 0.14), (0.45, 0.32), (0.6, 0.3), (0.75, 0.55), (0.88, 0.62), (1.0, 0.9)]
    n = max(2, int(len(pts) * u + 0.999))
    vis = pts[:n]
    q = skia.Path()
    for i, (px, py) in enumerate(vis):
        (q.moveTo if i == 0 else q.lineTo)(x + 20 + (w - 40) * px, y - 20 - (h - 40) * py)
    c.drawPath(q, P(colr, sw=14, blur=10))
    c.drawPath(q, P(lt(colr, 0.5), sw=8))
    rrect(c, x, y - h, w, h, 18, INK, sw=4)


# ---------------------------------------------------------------- sets
def sky(c, top='#5AA8E8', bottom='#CDE8F6', horizon=1200, sun=None):
    grect(c, -500, -500, W + 1000, horizon + 500, [top, bottom])
    if sun:
        glow(c, sun[0], sun[1], 360, '#FFF6D8', 0.8)
        circ(c, sun[0], sun[1], 70, '#FFFBEA')


def clouds(c, t=0.0, y0=330, n=4, seed=2, a=0.9, speed=12):
    rng = random.Random(seed)
    for k in range(n):
        cx = (rng.random() * (W + 600) + t * speed * (0.6 + rng.random())) % (W + 600) - 300
        cy = y0 + rng.random() * 260
        w = 160 + rng.random() * 140
        for dx, dy, r in ((-0.35, 0.1, 0.32), (0.0, -0.08, 0.42), (0.35, 0.08, 0.3), (0.6, 0.18, 0.2)):
            circ(c, cx + dx * w, cy + dy * w, r * w, '#FFFFFF', a, blur=6)


def street(c, horizon=1150, grass='#7EBE5A', walk='#D8D2C6', road='#5A5E66'):
    """A sunny suburban street: lawn, sidewalk and road in perspective toward the horizon."""
    grect(c, -500, horizon, W + 1000, H + 500 - horizon, [grass, dk(grass, 0.82)])
    poly(c, [(-500, 1520), (W + 500, 1520), (W + 500, 1640), (-500, 1640)], walk)
    for k in range(-4, 12):
        line(c, k * 140, 1520, k * 140 - 30, 1640, dk(walk, 0.85), 3)
    poly(c, [(-500, 1640), (W + 500, 1640), (W + 500, H + 500), (-500, H + 500)], road)
    for k in range(-3, 8):
        rect(c, k * 260, 1790, 140, 16, '#F2EEDC')


@contextlib.contextmanager
def dof(c, radius=10.0):
    """Depth of field: everything drawn inside the with-block is blurred."""
    p = skia.Paint()
    p.setImageFilter(skia.ImageFilters.Blur(radius, radius))
    c.saveLayer(None, p)
    try:
        yield
    finally:
        c.restore()


_CACHE = {}


def backdrop(c, key, fn, x0=-500, y0=-500, w=W + 1000, h=H + 1000):
    """Draws fn(c) once, in world coordinates over (x0, y0, w, h), into an image kept under key, then reuses it
    every frame: use it for anything static and slow, like a depth-of-field blurred background (about 170 ms a
    frame drawn live, under 10 ms cached). The cache lives for the process; keys must change when the drawing does."""
    img = _CACHE.get(key)
    if img is None:
        surf = skia.Surface(int(w), int(h))
        cc = surf.getCanvas()
        cc.translate(-x0, -y0)
        fn(cc)
        img = surf.makeImageSnapshot()
        _CACHE[key] = img
    c.drawImageRect(img, R(x0, y0, w, h), skia.SamplingOptions(skia.FilterMode.kLinear))


def keys(t, ks):
    """Camera keyframes: ks = [(time, zoom, fx, fy, sx, sy), ...] eased between; the world point (fx, fy) lands on
    the screen at (sx, sy)."""
    if t <= ks[0][0]:
        return tuple(ks[0][1:])
    for k0, k1 in zip(ks, ks[1:]):
        if t < k1[0]:
            u = ease((t - k0[0]) / max(k1[0] - k0[0], 1e-6))
            return tuple(p_ + (q_ - p_) * u for p_, q_ in zip(k0[1:], k1[1:]))
    return tuple(ks[-1][1:])


# ---------------------------------------------------------------- word captions
def _syl(w):
    w = w.lower()
    if re.search(r'\d', w):
        n = sum(2 for _ in re.finditer(r'\d+', w)) + w.count('$') + w.count('¢') + w.count('%')
        return max(2, n)
    g = re.findall(r'[aeiouy]+', w.strip(".,!?;:'\"-"))
    n = len(g)
    if w.endswith('e') and n > 1 and not w.endswith(('le', 'ee', 'ye')):
        n -= 1
    return max(1, n)


def _voiced(y, sr, t0, t1, min_gap=0.075):
    """The voiced runs of y between t0 and t1 (s), split at quiet gaps of at least min_gap."""
    seg = y[int(t0 * sr):int(t1 * sr)]
    hop = int(0.01 * sr)
    if len(seg) < hop * 3:
        return [(t0, t1)]
    rms = np.sqrt(np.convolve(seg ** 2, np.ones(hop) / hop, 'same')[::hop])
    on = rms > max(rms.max() * 0.06, 1e-4)
    runs, start, quiet = [], None, 0
    for i, v in enumerate(on):
        if v:
            if start is None:
                start = i
            quiet = 0
        elif start is not None:
            quiet += 1
            if quiet * 0.01 >= min_gap:
                runs.append((start, i - quiet + 1))
                start, quiet = None, 0
    if start is not None:
        runs.append((start, len(on) - quiet))
    return [(t0 + a * 0.01, t0 + b * 0.01) for a, b in runs if b > a] or [(t0, t1)]


def chunk_captions(tl, narration_wav, max_words=2, max_chars=13):
    """Adds tl['captions']: each line's caption split into chunks of 1-2 words (3 if they're tiny). Each phrase
    break (after , . ! ? ; :) goes to the silent gap nearest where the syllable count puts it, and each phrase's
    time is shared among its words by syllables."""
    import soundfile as sf
    y, sr = sf.read(narration_wav)
    if y.ndim > 1:
        y = y.mean(axis=1)
    caps = []
    for ln in tl['lines']:
        words = ln['text'].split()
        phrases, cur = [], []
        for w in words:
            cur.append(w)
            if re.search(r'[,.!?;:]["\']?$', w) or w.endswith('...'):
                phrases.append(cur)
                cur = []
        if cur:
            phrases.append(cur)
        runs = _voiced(y, sr, ln['start'], ln['end'])
        a0, b0 = runs[0][0], runs[-1][1]                # the line's sound, without its edges
        gaps = [(runs[i][1], runs[i + 1][0]) for i in range(len(runs) - 1)]
        wts = [[_syl(w) + 0.35 for w in ph] for ph in phrases]
        tot = sum(sum(w_) for w_ in wts)
        bounds, acc, used = [], 0.0, set()
        for k in range(len(phrases) - 1):             # each phrase break goes to the pause nearest where the
            acc += sum(wts[k])                        # syllables say it should be (or there, with no pause)
            want = a0 + (b0 - a0) * acc / tot
            lo = bounds[-1][1] if bounds else a0
            cands = [(abs((g0 + g1) / 2 - want), i) for i, (g0, g1) in enumerate(gaps)
                     if i not in used and g0 > lo and abs((g0 + g1) / 2 - want) < 0.4]
            if cands:
                i = min(cands)[1]
                used.add(i)
                bounds.append(gaps[i])
            else:
                bounds.append((max(want, lo), max(want, lo)))
        edges = [a0] + [v for g in bounds for v in g] + [b0]
        timed = []
        for k, ph in enumerate(phrases):
            a, b = edges[2 * k], edges[2 * k + 1]
            tw_, acc = sum(wts[k]), 0.0
            for w, wt in zip(ph, wts[k]):
                timed.append((w, a + (b - a) * acc / tw_, a + (b - a) * (acc + wt) / tw_))
                acc += wt
        i = 0
        while i < len(timed):
            j = i + 1
            while (j < len(timed) and j - i < max_words + (1 if all(len(timed[k][0]) <= 3 for k in range(i, j + 1))
                                                          else 0)
                   and len(' '.join(w for w, _, _ in timed[i:j + 1])) <= max_chars
                   and not re.search(r'[,.!?;:]["\']?$', timed[j - 1][0])):
                j += 1
            caps.append({'text': ' '.join(w for w, _, _ in timed[i:j]), 'start': round(timed[i][1], 3),
                         'end': round(timed[j - 1][2], 3)})
            i = j
    for k, cp in enumerate(caps):
        nxt = caps[k + 1]['start'] if k + 1 < len(caps) else cp['end'] + CAP_HOLD
        cp['until'] = round(min(nxt, cp['end'] + CAP_HOLD), 3)
    tl['captions'] = caps
    return caps


def word_caption(c, s, y, age, size=CAP_SIZE):
    if age < 0:
        return
    pop = eout(age / 0.09)
    sc = 0.78 + 0.22 * pop
    a = clamp(age / 0.04)
    while tw(s, size) > W - 80:
        size *= 0.92
    c.save()
    c.translate(W / 2, y)
    c.scale(sc, sc)
    text(c, s, 4, 10 + size * 0.36, size, '#000000', a * 0.45, blur=7)
    text(c, s, 0, size * 0.36, size, '#FFFFFF', a, sw=CAP_STROKE)
    c.restore()


# ---------------------------------------------------------------- rendering
def vignette(c, s=VIGNETTE):
    c.drawRect(R(0, 0, W, H), P('#ffffff', shader=rgrad(W / 2, H * 0.47, 1200, [('#000000', 0), ('#000000', 0),
                                                                                  ('#000000', s)], [0, 0.55, 1])))


def draw_frame(c, scenes, sp, tl, t, captions=True):
    lt_ = t - sp['start']
    ctx = Ctx(sp)
    sc = scenes[sp['scene']]
    c.clear(col('#000000'))
    c.save()
    cam = sc.get('cam', (1.0, 1.05, 540, 960))
    if callable(cam):
        cv = cam(lt_, ctx)
        z, fx, fy = cv[:3]
        sx, sy = (cv[3], cv[4]) if len(cv) > 3 else (fx, fy)
    else:
        z0, z1, fx, fy = cam
        z = z0 + (z1 - z0) * ease(lt_ / max(ctx.dur, 0.1))
        sx, sy = fx, fy
    if sp['start'] > 0:
        z *= 1 + PUNCH * (1 - eout(clamp(lt_ / PUNCH_T)))
    c.translate(sx, sy)
    c.scale(z, z)
    c.translate(-fx, -fy)
    sc['draw'](c, lt_, ctx)
    c.restore()
    vignette(c, sc.get('vig', VIGNETTE))
    if captions:
        for cp in tl.get('captions', []):
            if cp['start'] - 0.03 <= t < cp['until']:
                cy = sc.get('cap_y', CAP_Y)
                if callable(cy):
                    cy = cy(lt_, ctx)
                word_caption(c, cp['text'], cy, t - cp['start'] + 0.03)
                break
    tail = tl['duration'] - t
    if tail < END_FADE:
        rect(c, 0, 0, W, H, '#000000', 1 - clamp(tail / END_FADE))


def render(tl, scenes, outdir, only=None, frames_at=None, captions=True, log=print):
    """Like storytime_kit.render: frames_at=[t, ...] returns RGB arrays; otherwise writes outdir/sNN.mp4 per scene
    and list.txt (only=[k, ...] re-renders those scenes when the others exist)."""
    spans = scene_spans(tl)
    arr = np.zeros((H, W, 4), np.uint8)
    surf = skia.Surface(arr)
    c = surf.getCanvas()
    if frames_at is not None:
        outs = []
        for t in frames_at:
            sp = [s_ for s_ in spans if s_['start'] <= t < s_['end']][0]
            draw_frame(c, scenes, sp, tl, t, captions)
            outs.append(arr[:, :, :3].copy())
        return outs
    os.makedirs(outdir, exist_ok=True)
    files = []
    for k, sp in enumerate(spans):
        f0, f1 = int(round(sp['start'] * FPS)), int(round(sp['end'] * FPS))
        fn = f'{outdir}/s{k:02d}.mp4'
        files.append(fn)
        if only is not None and k not in only and os.path.exists(fn):
            continue
        tmp = f'{outdir}/s{k:02d}.tmp.mp4'
        cmd = ['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{W}x{H}', '-r', str(FPS),
               '-i', '-'] + X264 + [tmp]
        pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        for f in range(f0, f1):
            draw_frame(c, scenes, sp, tl, f / FPS, captions)
            pr.stdin.write(arr.tobytes())
        pr.stdin.close()
        if pr.wait() == 0:
            os.replace(tmp, fn)
        log(f'scene {k:2d} {sp["scene"]:10s} {f1 - f0} frames')
    with open(f'{outdir}/list.txt', 'w') as fh:
        for fn in files:
            fh.write(f"file '{os.path.basename(fn)}'\n")
    return files


# ---------------------------------------------------------------- preview
def _preview(out):
    """The parts sheet: the 16 faces, six looks (one per hat), and the props, on a sunny street."""
    from PIL import Image
    arr = np.zeros((H, W, 4), np.uint8)
    surf = skia.Surface(arr)
    c = surf.getCanvas()
    sky(c, '#4E9AE0', '#D6ECF8', 1150, sun=(900, 300))
    clouds(c, 0.0, y0=200)
    street(c)
    faces = ['neutral', 'smile', 'grin', 'happy', 'smug', 'angry', 'mad', 'shock', 'wide', 'sad', 'worried', 'cry',
             'talk', 'cool', 'starry', 'sleep']
    for i, ex in enumerate(faces):
        x, y = 135 + (i % 4) * 270, 150 + (i // 4) * 235
        c.save()
        c.clipRRect(skia.RRect.MakeRectXY(R(x - 115, y - 105, 230, 205), 24, 24))
        rect(c, x - 115, y - 105, 230, 205, '#9ACFEF')
        ball(c, x, y - HEAD_Y * 0.82 + 8, 0.82, dict(top='#3C6E9E'), expr=ex, t=0.35, shadow=False)
        c.restore()
        text(c, ex, x, y + 124, 26, INK)
    looks = [(dict(top='#E2B82A', outfit='vest', hat='bowler', hair='#5A3A24', mustache='walrus', chain=True), 'smug'),
             (dict(top='#2E9A8A', hat='flatcap', hat_col='#3C5A8A', stripes='#E8EEF4', bandana='#C8343A'), 'neutral'),
             (dict(top='#6E3A8A', outfit='suit', trim='#2A2A30', hat='tophat'), 'sleep'),
             (dict(top='#26262C', outfit='zip', hat='crown', glasses='rect'), 'grin'),
             (dict(top='#3C6EE0', hat='hardhat', hat_col='#F2F2EE', label='KEVIN'), 'shock'),
             (dict(top='#F28A2A', outfit='hivis', hat='cap', hat_col='#4E9A4E', label='YOU'), 'happy')]
    for i, (L, ex) in enumerate(looks):
        ball(c, 110 + i * 172, 1560, 0.5, L, expr=ex, look=(0.2 * (i - 2.5) / 2.5, 0), t=0.3, seed=i,
             arms=(10, (40, 160)) if i == 3 else (10, 10))
    lemon(c, 160, 1800, 1.2, 20, leaf=True)
    coin(c, 330, 1790, 40)
    cup(c, 470, 1860, 0.8)
    crate(c, 560, 1880, 150, 90, 50, lemons=4)
    neon(c, 'NEON', 930, 1820, 90, '#FF4FA0')
    vignette(c)
    Image.fromarray(arr[:, :, :3].copy()).resize((720, 1280), Image.LANCZOS).save(out, optimize=True)
    print('wrote', out)


if __name__ == '__main__':
    _preview(os.path.join(HERE, 'preview.png'))
