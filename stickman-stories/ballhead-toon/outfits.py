"""outfits: the clothes painted on the bean-shaped bodies, as textures for toon3d (skia, 1024 x 1024).

The texture wraps the body: x runs round it with the front centre at x = 512 (the back seam at the edges), y runs
down the body from the top (under the chin) to the bottom. About x 300..724 shows from the front. Every outfit has
the reference Shorts' details drawn in ink: seams, pockets, buttons, collars, ties, belts, badges.

  outfit_tex(kind, top, bottom, trim, extra) -> RGB uint8
  kinds: tee, vest, waistcoat, suit, shirt_tie, uniform, prisoner, robe, hivis, overalls, hoodie, apron, dress,
         armor, chef, labcoat, sweater, tank, kimono
"""
import math

import numpy as np
import skia

from faces import INK, _rgb

N = 1024
CX = N / 2


def P(col, a=255, stroke=None, cap=True):
    r, g, b, _ = _rgb(col)
    p = skia.Paint(AntiAlias=True, Color=skia.Color(r, g, b, int(a)))
    if stroke:
        p.setStyle(skia.Paint.kStroke_Style)
        p.setStrokeWidth(stroke)
        p.setStrokeCap(skia.Paint.kRound_Cap if cap else skia.Paint.kButt_Cap)
        p.setStrokeJoin(skia.Paint.kRound_Join)
    return p


def dk(col, k=0.7):
    r, g, b, _ = _rgb(col)
    return '#%02X%02X%02X' % (int(r * k), int(g * k), int(b * k))


def lt(col, k=0.35):
    r, g, b, _ = _rgb(col)
    return '#%02X%02X%02X' % tuple(int(v + (255 - v) * k) for v in (r, g, b))


def path(pts, close=True):
    p = skia.Path()
    p.moveTo(*pts[0])
    for q in pts[1:]:
        if len(q) == 4:
            p.quadTo(*q)
        else:
            p.lineTo(*q)
    if close:
        p.close()
    return p


LINE = 7


def _ink(c, pth, w=LINE):
    c.drawPath(pth, P(INK, stroke=w))


def _button(c, x, y, r=13, col='#F2F2EE'):
    c.drawCircle(x, y, r, P(col))
    c.drawCircle(x, y, r, P(INK, stroke=4))
    c.drawCircle(x - 3, y, 2.2, P(INK))
    c.drawCircle(x + 3, y, 2.2, P(INK))


def _pocket(c, x, y, w=90, h=80, col=None, flap=True):
    r = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x - w / 2, y, w, h), 8, 8)
    if col:
        c.drawRRect(r, P(col))
    c.drawRRect(r, P(INK, stroke=5))
    if flap:
        c.drawLine(x - w / 2, y + 18, x + w / 2, y + 18, P(INK, stroke=4))


def _stitch(c, pts, col='#FFFFFF', a=160):
    p = P(col, a, stroke=3)
    p.setPathEffect(skia.DashPathEffect.Make([14, 10], 0))
    c.drawPath(path(pts, close=False), p)


def outfit_tex(kind='tee', top='#3C7AD8', bottom='#3A3A44', trim='#C8343A', extra=None):
    ex = dict(extra or {})
    arr = np.zeros((N, N, 4), np.uint8)
    s = skia.Surface(arr)
    c = s.getCanvas()
    c.clear(skia.Color(*_rgb(top)))
    pants_y = ex.get('pants_y', 680)                   # where the trousers start (the lower body)
    if bottom and kind not in ('robe', 'dress', 'prisoner', 'kimono'):
        c.drawRect(skia.Rect.MakeLTRB(0, pants_y, N, N), P(bottom))
        c.drawLine(0, pants_y, N, pants_y, P(INK, stroke=LINE))
        c.drawLine(CX, pants_y + 40, CX, N, P(dk(bottom, 0.6), stroke=5))   # fly / leg seam
    if kind == 'tee':
        c.drawPath(path([(CX - 95, 0), (CX, 95, CX + 95, 0)], False), P(INK, stroke=LINE))
        if ex.get('logo'):
            c.drawCircle(CX, 360, 70, P(ex['logo']))
            c.drawCircle(CX, 360, 70, P(INK, stroke=5))
    elif kind == 'tank':
        c.drawRect(skia.Rect.MakeLTRB(CX - 420, 0, CX - 260, 220), P(ex.get('skin', '#F2E6D8')))
        c.drawRect(skia.Rect.MakeLTRB(CX + 260, 0, CX + 420, 220), P(ex.get('skin', '#F2E6D8')))
    elif kind == 'vest':
        # the railroad engineer: teal vest, dark suspenders, a red bandana, stitched seams, a breast pocket
        shirt = ex.get('shirt', '#5A3E2E')
        c.drawRect(skia.Rect.MakeLTRB(0, 0, N, N), P(top))
        for sx in (-1, 1):
            x = CX + sx * 120
            c.drawRect(skia.Rect.MakeLTRB(x - 20, 0, x + 20, pants_y), P('#3A2E2A'))
            c.drawRect(skia.Rect.MakeLTRB(x - 20, 0, x + 20, pants_y), P(INK, stroke=4))
            _stitch(c, [(x - 8, 20), (x - 8, pants_y - 10)], '#E8D8B0', 200)
            c.drawRect(skia.Rect.MakeXYWH(x - 26, 520, 52, 36), P('#E2B02A'))
            c.drawRect(skia.Rect.MakeXYWH(x - 26, 520, 52, 36), P(INK, stroke=4))
            c.drawRect(skia.Rect.MakeXYWH(x - 26, pants_y - 60, 52, 36), P('#E2B02A'))
            c.drawRect(skia.Rect.MakeXYWH(x - 26, pants_y - 60, 52, 36), P(INK, stroke=4))
        _pocket(c, CX - 200, 300, 95, 85, lt(top, 0.12))
        for k in range(3):
            _button(c, CX, 330 + k * 120, 14)
        _stitch(c, [(CX - 300, 40), (CX - 300, pants_y - 20)])
        _stitch(c, [(CX + 300, 40), (CX + 300, pants_y - 20)])
        if trim:
            band = path([(CX - 150, 0), (CX, 170), (CX + 150, 0)])
            c.drawPath(band, P(trim))
            for k in range(14):
                c.drawCircle(CX - 120 + (k % 7) * 40, 30 + (k // 7) * 45, 7, P('#FFFFFF'))
            _ink(c, band, 6)
    elif kind == 'waistcoat':
        # the bowler-hat boss: a gold brocade waistcoat, white shirt V, black bow tie, a gold watch chain
        c.drawPath(path([(CX - 110, 0), (CX, 260), (CX + 110, 0)]), P('#F4F2EC'))
        _ink(c, path([(CX - 110, 0), (CX, 260), (CX + 110, 0)], False), 6)
        rng = np.random.default_rng(3)
        for _ in range(420):
            x, y = rng.uniform(0, N), rng.uniform(0, pants_y)
            if abs(x - CX) < 115 - y * 0.45:
                continue
            c.drawCircle(x, y, 4, P(dk(top, 0.82)))
        c.drawPath(path([(CX - 55, 40), (CX, 70), (CX + 55, 40), (CX + 55, 110), (CX, 80), (CX - 55, 110)]),
                   P(ex.get('tie', '#1A1A1E')))
        for k in range(4):
            _button(c, CX + 14, 300 + k * 110, 13, '#E8C04A')
        c.drawPath(path([(CX + 20, 520), (CX + 120, 600, CX + 230, 500)], False), P('#E8C04A', stroke=9))
        c.drawPath(path([(CX + 20, 520), (CX + 120, 600, CX + 230, 500)], False), P(INK, stroke=2))
        _pocket(c, CX + 220, 470, 90, 30, None, False)
        _pocket(c, CX - 220, 470, 90, 30, None, False)
        c.drawLine(CX + 14, 260, CX + 14, pants_y, P(INK, stroke=5))
    elif kind in ('suit', 'labcoat', 'chef'):
        shirt = {'suit': '#F4F4F0', 'labcoat': '#B8D8F0', 'chef': '#FFFFFF'}[kind]
        if kind != 'chef':
            c.drawPath(path([(CX - 120, 0), (CX, 330), (CX + 120, 0)]), P(shirt))
            tie = ex.get('tie', trim)
            if tie and kind == 'suit':
                c.drawPath(path([(CX - 22, 20), (CX + 22, 20), (CX + 34, 300), (CX, 345), (CX - 34, 300)]), P(tie))
                _ink(c, path([(CX - 22, 20), (CX + 22, 20), (CX + 34, 300), (CX, 345), (CX - 34, 300)]), 5)
                for k in range(5):
                    c.drawLine(CX - 30, 80 + k * 50, CX + 30, 60 + k * 50, P(dk(tie, 0.75), stroke=8))
            for sx in (-1, 1):
                lap = path([(CX + sx * 120, 0), (CX + sx * 20, 340), (CX + sx * 70, 330), (CX + sx * 170, 60)])
                c.drawPath(lap, P(dk(top, 0.82)))
                _ink(c, lap, 6)
            for k in range(2):
                _button(c, CX + 30, 420 + k * 120, 14, dk(top, 0.6))
            c.drawLine(CX + 15, 340, CX + 15, pants_y, P(INK, stroke=5))
            _pocket(c, CX - 230, 470, 110, 30, None, False)
            _pocket(c, CX + 230, 470, 110, 30, None, False)
            if ex.get('badge'):
                c.drawRect(skia.Rect.MakeXYWH(CX + 160, 230, 80, 100), P('#FFFFFF'))
                c.drawRect(skia.Rect.MakeXYWH(CX + 160, 230, 80, 100), P(INK, stroke=4))
                c.drawRect(skia.Rect.MakeXYWH(CX + 172, 250, 56, 30), P(ex['badge']))
        else:
            for k in range(3):
                for sx in (-1, 1):
                    _button(c, CX + sx * 70, 240 + k * 140, 15, '#F0F0F0')
            c.drawPath(path([(CX - 160, 0), (CX + 40, 120), (CX + 160, 0)], False), P(INK, stroke=5))
            c.drawLine(CX + 120, 140, CX + 120, pants_y, P('#D0D0D0', stroke=5))
    elif kind == 'shirt_tie':
        tie = ex.get('tie', trim or '#1E2A44')
        c.drawPath(path([(CX - 120, 0), (CX - 40, 80), (CX, 30), (CX + 40, 80), (CX + 120, 0)]), P(lt(top, 0.4)))
        _ink(c, path([(CX - 120, 0), (CX - 40, 80), (CX, 30), (CX + 40, 80), (CX + 120, 0)], False), 6)
        c.drawPath(path([(CX - 20, 40), (CX + 20, 40), (CX + 32, 420), (CX, 470), (CX - 32, 420)]), P(tie))
        _ink(c, path([(CX - 20, 40), (CX + 20, 40), (CX + 32, 420), (CX, 470), (CX - 32, 420)]), 5)
        if ex.get('tie_stripes'):
            for k in range(7):
                c.drawLine(CX - 28, 90 + k * 50, CX + 28, 70 + k * 50, P(ex['tie_stripes'], stroke=9))
        c.drawRect(skia.Rect.MakeXYWH(CX + 150, 210, 76, 96), P('#FFFFFF'))
        c.drawRect(skia.Rect.MakeXYWH(CX + 150, 210, 76, 96), P(INK, stroke=4))
        c.drawRect(skia.Rect.MakeXYWH(CX + 162, 226, 52, 20), P('#3A6EC8'))
        c.drawLine(CX + 188, 140, CX + 188, 210, P(ex.get('lanyard', '#2A4E9A'), stroke=6))
        _pocket(c, CX - 190, 230, 90, 80, None, False)
    elif kind == 'uniform':
        # the prison guard / sheriff: collar, two flap pockets, buttons, belt and buckle, a star or shield badge
        c.drawPath(path([(CX - 150, 0), (CX - 40, 110), (CX, 40), (CX + 40, 110), (CX + 150, 0)]), P(lt(top, 0.15)))
        _ink(c, path([(CX - 150, 0), (CX - 40, 110), (CX, 40), (CX + 40, 110), (CX + 150, 0)], False), 6)
        c.drawLine(CX, 60, CX, pants_y - 60, P(INK, stroke=5))
        for k in range(4):
            _button(c, CX, 170 + k * 135, 14, lt(top, 0.5))
        for sx in (-1, 1):
            _pocket(c, CX + sx * 190, 200, 120, 110, lt(top, 0.08))
            c.drawCircle(CX + sx * 190, 232, 9, P(INK))
        belt_y = pants_y - 70
        c.drawRect(skia.Rect.MakeLTRB(0, belt_y, N, belt_y + 64), P(ex.get('belt', '#1E1E22')))
        c.drawRect(skia.Rect.MakeXYWH(CX - 46, belt_y + 4, 92, 56), P('#D8D8D8'))
        c.drawRect(skia.Rect.MakeXYWH(CX - 46, belt_y + 4, 92, 56), P(INK, stroke=5))
        badge = ex.get('badge', 'star')
        bx, by = CX + 190, 150
        if badge == 'star':
            pts = []
            for k in range(10):
                a = -math.pi / 2 + k * math.pi / 5
                q = 58 if k % 2 == 0 else 26
                pts.append((bx + q * math.cos(a), by + q * math.sin(a)))
            c.drawPath(path(pts), P('#E8B83A'))
            _ink(c, path(pts), 4)
        elif badge == 'shield':
            sh = path([(bx - 40, by - 45), (bx + 40, by - 45), (bx + 40, by + 5), (bx, by + 50), (bx - 40, by + 5)])
            c.drawPath(sh, P('#E8B83A'))
            _ink(c, sh, 4)
        if ex.get('patch'):
            c.drawCircle(CX - 330, 140, 45, P(ex['patch']))
            c.drawCircle(CX - 330, 140, 45, P(INK, stroke=4))
    elif kind == 'prisoner':
        c.drawPath(path([(CX - 140, 0), (CX - 30, 120), (CX, 50), (CX + 30, 120), (CX + 140, 0)]), P(lt(top, 0.12)))
        _ink(c, path([(CX - 140, 0), (CX - 30, 120), (CX, 50), (CX + 30, 120), (CX + 140, 0)], False), 6)
        c.drawLine(CX, 80, CX, N, P(INK, stroke=5))
        for k in range(6):
            _button(c, CX + 22, 190 + k * 120, 12, '#F4F0E8')
        _pocket(c, CX - 180, 220, 100, 90, None, True)
        if ex.get('number'):
            f = skia.Font(skia.Typeface('DejaVu Sans', skia.FontStyle.Bold()), 44)
            c.drawString(ex['number'], CX + 120, 280, f, P(INK))
    elif kind in ('robe', 'kimono'):
        # crossed collar robe with a sash (the inventor, the emperor's court)
        c.drawPath(path([(CX - 160, 0), (CX + 60, 330), (CX + 130, 300), (CX - 60, 0)]), P(ex.get('collar', '#F4F0E6')))
        _ink(c, path([(CX - 160, 0), (CX + 60, 330), (CX + 130, 300), (CX - 60, 0)]), 5)
        c.drawPath(path([(CX + 160, 0), (CX - 10, 260), (CX + 50, 280), (CX + 220, 20)]), P(ex.get('collar', '#F4F0E6')))
        _ink(c, path([(CX + 160, 0), (CX - 10, 260), (CX + 50, 280), (CX + 220, 20)]), 5)
        sash = ex.get('sash', trim or '#E8B23A')
        c.drawRect(skia.Rect.MakeLTRB(0, 470, N, 540), P(sash))
        c.drawLine(0, 470, N, 470, P(INK, stroke=5))
        c.drawLine(0, 540, N, 540, P(INK, stroke=5))
        c.drawLine(CX + 90, 300, CX + 40, N, P(INK, stroke=6))
        if ex.get('emblem'):
            c.drawPath(path([(CX - 90, 380), (CX - 40, 460), (CX + 10, 380)], False), P(ex['emblem'], stroke=22))
    elif kind == 'hivis':
        base = ex.get('shirt', '#3A3E48')
        c.drawRect(skia.Rect.MakeLTRB(0, 0, N, N), P(base))
        vest = path([(CX - 330, 0), (CX - 90, 0), (CX - 40, 260), (CX - 40, pants_y), (CX - 330, pants_y)])
        vest2 = path([(CX + 330, 0), (CX + 90, 0), (CX + 40, 260), (CX + 40, pants_y), (CX + 330, pants_y)])
        for v in (vest, vest2):
            c.drawPath(v, P(top))
            _ink(c, v, 6)
        for y in (430, 600):
            for sx in (-1, 1):
                c.drawRect(skia.Rect.MakeLTRB(CX + sx * 40 if sx > 0 else CX - 330, y, CX + 330 if sx > 0 else CX - 40,
                                              y + 50), P('#E8E8E8'))
        if bottom:
            c.drawRect(skia.Rect.MakeLTRB(0, pants_y, N, N), P(bottom))
            c.drawLine(0, pants_y, N, pants_y, P(INK, stroke=LINE))
    elif kind == 'overalls':
        shirt = ex.get('shirt', '#E8E2D0')
        c.drawRect(skia.Rect.MakeLTRB(0, 0, N, 330), P(shirt))
        bib = path([(CX - 170, 260), (CX + 170, 260), (CX + 190, N), (CX - 190, N)])
        c.drawRect(skia.Rect.MakeLTRB(0, 560, N, N), P(top))
        c.drawPath(bib, P(top))
        _ink(c, bib, 6)
        c.drawLine(0, 560, N, 560, P(INK, stroke=6))
        for sx in (-1, 1):
            c.drawLine(CX + sx * 150, 0, CX + sx * 150, 280, P(top, stroke=40))
            _button(c, CX + sx * 150, 280, 16, '#E8C04A')
        _pocket(c, CX, 360, 150, 110, dk(top, 0.9))
    elif kind == 'hoodie':
        c.drawPath(path([(CX - 160, 0), (CX, 110, CX + 160, 0)], False), P(INK, stroke=6))
        for sx in (-1, 1):
            c.drawLine(CX + sx * 40, 60, CX + sx * 46, 280, P('#F4F4F4', stroke=8))
        pk = path([(CX - 200, 520), (CX + 200, 520), (CX + 250, 700), (CX - 250, 700)])
        c.drawPath(pk, P(dk(top, 0.9)))
        _ink(c, pk, 6)
    elif kind == 'apron':
        ap = path([(CX - 180, 120), (CX + 180, 120), (CX + 220, N), (CX - 220, N)])
        c.drawPath(ap, P(trim or '#2E7A4E'))
        _ink(c, ap, 6)
        c.drawLine(CX - 180, 120, CX - 330, 0, P(trim or '#2E7A4E', stroke=24))
        c.drawLine(CX + 180, 120, CX + 330, 0, P(trim or '#2E7A4E', stroke=24))
        _pocket(c, CX, 520, 200, 110, dk(trim or '#2E7A4E', 0.9))
        if ex.get('label'):
            f = skia.Font(skia.Typeface('DejaVu Sans', skia.FontStyle.Bold()), 58)
            w = f.measureText(ex['label'])
            c.drawString(ex['label'], CX - w / 2, 300, f, P('#FFFFFF'))
    elif kind == 'dress':
        c.drawPath(path([(CX - 110, 0), (CX, 90, CX + 110, 0)], False), P(INK, stroke=6))
        c.drawRect(skia.Rect.MakeLTRB(0, 470, N, 520), P(trim or '#F4F0E6'))
        rng = np.random.default_rng(4)
        for _ in range(260):
            c.drawCircle(rng.uniform(0, N), rng.uniform(0, N), 9, P(ex.get('dots', '#FFFFFF'), 200))
    elif kind == 'armor':
        # studded lamellar armour (the fort soldiers): dark plates, gold studs, a belt
        rng = np.random.default_rng(5)
        for y in range(40, pants_y, 60):
            for x in range(0, N, 54):
                c.drawCircle(x + (y // 60 % 2) * 27, y, 10, P(ex.get('studs', '#E8C04A')))
                c.drawCircle(x + (y // 60 % 2) * 27, y, 10, P(INK, stroke=3))
        c.drawRect(skia.Rect.MakeLTRB(0, 600, N, 660), P('#6A4A2A'))
        c.drawRect(skia.Rect.MakeLTRB(0, 600, N, 660), P(INK, stroke=4))
        c.drawRect(skia.Rect.MakeXYWH(CX - 40, 598, 80, 64), P('#E8C04A'))
        c.drawRect(skia.Rect.MakeXYWH(CX - 40, 598, 80, 64), P(INK, stroke=4))
    elif kind == 'open_vest':
        # the reference hero: a vest open down the front over a bare chest (drawn pecs and abs), gold buttons
        skin = ex.get('chest', '#F4E9D8')
        v = path([(CX - 150, 40), (CX - 34, 560), (CX + 34, 560), (CX + 150, 40)])
        c.drawPath(v, P(skin))
        p = P(INK, stroke=5)
        c.drawPath(path([(CX - 105, 260), (CX - 40, 300, CX, 262)], False), p)
        c.drawPath(path([(CX + 105, 260), (CX + 40, 300, CX, 262)], False), p)
        c.drawLine(CX, 300, CX, 530, P(INK, stroke=4))
        for k, yy in enumerate((345, 410, 470)):
            w_ = 44 - k * 8
            c.drawLine(CX - 12 - w_, yy, CX - 12, yy + 4, P(INK, stroke=4))
            c.drawLine(CX + 12, yy + 4, CX + 12 + w_, yy, P(INK, stroke=4))
        _ink(c, path([(CX - 150, 40), (CX - 34, 560), (CX + 34, 560), (CX + 150, 40)], False), 7)
        for k in range(3):
            for sx in (-1, 1):
                x = CX + sx * (150 - (k * 120 + 140) * 116 / 520 + 34)
                c.drawCircle(x, 140 + k * 120, 15, P(ex.get('buttons', '#F2C230')))
                c.drawCircle(x, 140 + k * 120, 15, P(INK, stroke=4))
        _stitch(c, [(CX - 330, 60), (CX - 330, 700)], lt(top, 0.4), 150)
        _stitch(c, [(CX + 330, 60), (CX + 330, 700)], lt(top, 0.4), 150)
    elif kind == 'tabard':
        # a castle guard: grey mail shirt, a long coloured tabard front and back with a crest, a brown belt
        mail = ex.get('mail', '#A9AEB6')
        c.clear(skia.Color(*_rgb(mail)))
        for yy in range(10, N, 26):
            for xx in range(0, N + 30, 30):
                x = xx + (yy // 26 % 2) * 15
                c.drawArc(skia.Rect.MakeXYWH(x - 13, yy - 8, 26, 22), 20, 140, False, P(dk(mail, 0.72), stroke=3))
        for x0 in (CX, 0, N):
            pr = skia.Rect.MakeLTRB(x0 - 175, 120, x0 + 175, N)
            c.drawRect(pr, P(top))
            c.drawLine(x0 - 175, 120, x0 - 175, N, P(INK, stroke=6))
            c.drawLine(x0 + 175, 120, x0 + 175, N, P(INK, stroke=6))
            c.drawRect(skia.Rect.MakeLTRB(x0 - 175, 120, x0 + 175, 150), P(trim or '#F2C230'))
        crest = ex.get('crest', '#F2C230')
        sh = path([(CX - 85, 250), (CX + 85, 250), (CX + 85, 340), (CX, 430, CX - 85, 340)])
        c.drawPath(sh, P(crest))
        _ink(c, sh, 6)
        if ex.get('stripe', True):
            c.drawRect(skia.Rect.MakeLTRB(CX - 14, 262, CX + 14, 400), P(top))
        c.drawRect(skia.Rect.MakeLTRB(0, 600, N, 650), P(ex.get('belt', '#6A4428')))
        c.drawRect(skia.Rect.MakeLTRB(0, 600, N, 650), P(INK, stroke=5))
        c.drawRect(skia.Rect.MakeXYWH(CX - 34, 594, 68, 62), P('#E8C04A'))
        c.drawRect(skia.Rect.MakeXYWH(CX - 34, 594, 68, 62), P(INK, stroke=5))
    elif kind == 'plate':
        # an enemy knight: steel plate (horizontal bands, rivets) under a coloured tabard with a white emblem
        steel = ex.get('steel', '#B9C0C9')
        c.clear(skia.Color(*_rgb(steel)))
        for yy in range(70, N, 95):
            c.drawRect(skia.Rect.MakeLTRB(0, yy, N, yy + 18), P(dk(steel, 0.8)))
            c.drawLine(0, yy, N, yy, P(INK, stroke=4))
            for xx in range(20, N, 64):
                c.drawCircle(xx, yy + 40, 6, P(dk(steel, 0.6)))
        x0 = CX
        pr = path([(x0 - 150, 150), (x0 + 150, 150), (x0 + 150, N), (x0 - 150, N)])
        c.drawPath(pr, P(top))
        _ink(c, pr, 6)
        c.drawRect(skia.Rect.MakeLTRB(x0 - 150, 150, x0 + 150, 176), P(trim or '#E8C04A'))
        em = ex.get('emblem', '#F4F0E6')
        c.drawCircle(x0, 330, 62, P(em))
        c.drawCircle(x0, 330, 62, P(INK, stroke=5))
        c.drawPath(path([(x0 - 30, 345), (x0, 290), (x0 + 30, 345)]), P(top))
        c.drawRect(skia.Rect.MakeLTRB(0, 600, N, 646), P(ex.get('belt', '#3A2A22')))
        c.drawRect(skia.Rect.MakeLTRB(0, 600, N, 646), P(INK, stroke=5))
    elif kind == 'captain':
        # the captain of the guard: a navy coat with gold trim down the front, gold buttons and a belt
        c.drawPath(path([(CX - 60, 40), (CX, 200), (CX + 60, 40)]), P('#F4F0E6'))
        _ink(c, path([(CX - 60, 40), (CX, 200), (CX + 60, 40)], False), 6)
        gold = ex.get('gold', '#E8B83A')
        c.drawRect(skia.Rect.MakeLTRB(CX - 22, 190, CX + 22, N), P(gold))
        c.drawRect(skia.Rect.MakeLTRB(CX - 22, 190, CX + 22, N), P(INK, stroke=4))
        for k in range(4):
            for sx in (-1, 1):
                c.drawCircle(CX + sx * 70, 250 + k * 95, 13, P(gold))
                c.drawCircle(CX + sx * 70, 250 + k * 95, 13, P(INK, stroke=4))
        c.drawRect(skia.Rect.MakeLTRB(0, 640, N, 690), P('#2A1E1A'))
        c.drawRect(skia.Rect.MakeXYWH(CX - 32, 634, 64, 62), P(gold))
        c.drawRect(skia.Rect.MakeXYWH(CX - 32, 634, 64, 62), P(INK, stroke=4))
    elif kind == 'robe':
        # the dragon-jar reference's robes: a plain robe, a crossed collar (an X over the chest), a belt and a hem band.
        # extra: collar (colour or None), belt (colour or None), hem (colour or None), sash (a royal sash, colour)
        col = ex.get('collar', '#F4F0E6')
        if col:
            for sx in (-1, 1):
                pth = path([(CX - sx * 150, 0), (CX - sx * 95, 0), (CX + sx * 70, 330), (CX + sx * 15, 330)])
                c.drawPath(pth, P(col))
                _ink(c, pth, 6)
        if ex.get('sash'):
            pth = path([(CX - 300, 40), (CX - 200, 40), (CX + 300, 600), (CX + 200, 600)])
            c.drawPath(pth, P(ex['sash']))
            _ink(c, pth, 6)
        if ex.get('belt'):
            c.drawRect(skia.Rect.MakeLTRB(0, 470, N, 530), P(ex['belt']))
            c.drawLine(0, 470, N, 470, P(INK, stroke=5))
            c.drawLine(0, 530, N, 530, P(INK, stroke=5))
        if ex.get('hem'):
            c.drawRect(skia.Rect.MakeLTRB(0, N - 70, N, N), P(ex['hem']))
            c.drawLine(0, N - 70, N, N - 70, P(INK, stroke=5))
    elif kind == 'sweater':
        for y in range(120, pants_y, 90):
            c.drawLine(0, y, N, y, P(dk(top, 0.85), stroke=14))
        c.drawPath(path([(CX - 100, 0), (CX, 80, CX + 100, 0)], False), P(INK, stroke=6))
    # all-round shading lines for the side seams
    for x in (CX - 470, CX + 470):
        c.drawLine(x, 0, x, pants_y, P(dk(top, 0.75), stroke=4))
    return arr[..., :3].copy()
