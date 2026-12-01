"""make_art: the channel's profile picture (800x800) and banner (2560x1440), drawn with skia-python in the channel's
look (../stick-kit): stick-legged people with big round heads under warm lamp light in a dark room.

  python make_art.py                          -> out/avatar.png, out/avatar_yellow.png, out/banner.png, out/banner_check.png
  python make_art.py --name "Stick Tales" --tagline "every story has a twist..."
  python make_art.py --preview                -> also preview.png here: the banner over the two profile pictures
The banner keeps the name, the tagline and two small figures inside YouTube's 1546x423 safe area (every device shows
it); the two lamp-lit scenes at the sides sit in the 2560x423 desktop strip. banner_check.png outlines both areas.
"""
import argparse
import math
import os
import sys

import numpy as np
import skia
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'stick-kit'))
import stick_kit as sk  # noqa: E402
from storytime_kit import TF, P, R  # noqa: E402

# ---------------------------------------------------------------- settings
NAME = 'Sticks & Stories'
TAGLINE = 'every story has a twist...'
YELLOW, CREAM, INK = '#F4C542', '#F7F1E6', '#1E1915'
ROOM = ('#2A201B', '#120E0C')          # wall gradient, top to bottom
LAMP = '#FFD9A0'
AVATAR, BANNER = 800, (2560, 1440)
SAFE = (507, 508, 1546, 423)           # x, y, w, h: shown on every device
DESK = (0, 508, 2560, 423)             # the desktop strip
MASCOT = dict(top='#E0A93A', hood=True, hair='short', hair_col='#1E1915', pants='#2E323B', shoe='#EDEDED')
READER = dict(top='#3E6FA8', hood=True, hair='short', hair_col='#2A1E16', skin=sk.SKIN['tan'], pants='#2E323B',
              shoe='#E8E8E8')
OLD_MAN = dict(top='#7A6A58', cardigan=True, hair='grey', hair_col='#DAD8D2', pants='#4A4642', skin=sk.SKIN['light'],
               glasses=True, cane=True)
GIRL = dict(top='#25294A', bow='#C8343A', skirt='#4A4A78', hair='bob', hair_col='#1E1612', pants='#F4F2EE')
OUT = os.environ.get('ART_OUT', os.path.join(HERE, 'out'))


def surface(w, h):
    arr = np.zeros((h, w, 4), np.uint8)
    return arr, skia.Surface(arr)


def font(size):
    return skia.Font(TF['bold'], size)


def open_book(c, x, y, w, h, tilt=0.0, glow=0.0):
    """An open book held up to the reader: two pages meeting at a spine at (x, y)."""
    c.save()
    c.rotate(tilt, x, y)
    if glow:
        c.drawCircle(x, y, w * 0.9, P(LAMP, 0.35 * glow, blur=w * 0.4))
    for side in (-1, 1):
        q = skia.Path()
        q.moveTo(x, y + h * 0.1)
        q.quadTo(x + side * w * 0.25, y - h * 0.1, x + side * w * 0.5, y)
        q.lineTo(x + side * w * 0.5, y + h)
        q.quadTo(x + side * w * 0.25, y + h * 0.84, x, y + h * 1.08)
        q.close()
        c.drawPath(q, P('#5A3A26', sw=10))
        c.drawPath(q, P(CREAM))
        for k in range(4):
            yy = y + h * (0.28 + 0.17 * k)
            a, b = x + side * w * 0.1, x + side * w * 0.4
            c.drawLine(min(a, b), yy, max(a, b), yy, P('#C9BEA6', sw=max(2, w * 0.012)))
    c.drawLine(x, y + h * 0.1, x, y + h * 1.08, P('#5A3A26', sw=max(3, w * 0.02)))
    c.restore()


def bubble(c, x, y, w, h, fill=CREAM, dots=INK, tail=-1):
    q = skia.Path()
    q.addRRect(skia.RRect.MakeRectXY(R(x - w / 2, y - h / 2, w, h), h / 2, h / 2))
    t = skia.Path()
    t.moveTo(x + tail * w * 0.12, y + h * 0.3)
    t.lineTo(x + tail * w * 0.42, y + h * 0.8)
    t.lineTo(x + tail * w * 0.32, y + h * 0.2)
    t.close()
    c.drawPath(q, P(fill))
    c.drawPath(t, P(fill))
    for k in (-1, 0, 1):
        c.drawCircle(x + k * w * 0.22, y, h * 0.11, P(dots))


def stack(c, x, ground, books, scale=1.0):
    y = ground
    for w, h, cl in books:
        w, h = w * scale, h * scale
        y -= h
        c.drawRRect(skia.RRect.MakeRectXY(R(x - w / 2, y, w, h - 3 * scale), 5 * scale, 5 * scale), P(cl))
        c.drawRect(R(x - w / 2 + 10 * scale, y + h * 0.3, w - 20 * scale, 5 * scale), P('#FFFFFF', 0.22))
    return y


def lamp_scene(c, x, top, ground, w1=560):
    sk.hanging_lamp(c, x, top + 60, cord_top=top - 400)
    sk.cone(c, x, top + 64, 110, w1, ground - top - 64, LAMP, 0.22)


def avatar(path, dark_bg=True):
    S = AVATAR
    arr, surf = surface(S, S)
    c = surf.getCanvas()
    c.drawRect(R(0, 0, S, S), P('#ffffff', shader=sk.lgrad(0, 0, 0, S, [ROOM[0], ROOM[1]])) if dark_bg else P(YELLOW))
    if dark_bg:
        sk.hanging_lamp(c, S * 0.5, 70, cord_top=-20)
        sk.cone(c, S * 0.5, 74, 120, 760, 760, LAMP, 0.2)
    else:
        c.drawCircle(S / 2, S * 0.42, S * 0.36, P('#FFE08A', 0.7, blur=90))
    s = 2.05
    if dark_bg:
        c.drawCircle(S * 0.5, S * 0.86, S * 0.34, P(LAMP, 0.28, blur=S * 0.1))     # the pages light him from below
    pts = sk.person(c, S * 0.5, S * 0.47 - sk.HEAD_Y * s, s, MASCOT, arms=((22, 128), (22, 128)), expr='smile',
                    blink=False)
    (lx, ly), (rx, ry) = pts['hand_l'], pts['hand_r']
    open_book(c, (lx + rx) / 2, min(ly, ry) - 70, abs(rx - lx) + 150, 120)
    bubble(c, S * 0.79, S * 0.2, S * 0.21, S * 0.115, CREAM if dark_bg else '#FFFFFF')
    Image.fromarray(arr[:, :, :3].copy()).save(path)


def banner(path, name, tagline, check=None):
    BW, BH = BANNER
    arr, surf = surface(BW, BH)
    c = surf.getCanvas()
    c.drawRect(R(0, 0, BW, BH), P('#ffffff', shader=sk.lgrad(0, 0, 0, BH, [ROOM[0], '#1A1411', ROOM[1]])))
    ground = 915
    c.drawRect(R(0, ground, BW, BH - ground), P('#ffffff', shader=sk.lgrad(0, ground, 0, BH, ['#2E2219', '#0E0A08'])))
    c.drawRect(R(0, ground - 4, BW, 6), P('#000000', 0.35))
    # left: a boy reading on a stack of books
    lamp_scene(c, 300, 300, ground)
    stack(c, 300, ground, [(230, 44, '#B8473A'), (205, 40, '#3C6E9E'), (240, 46, '#D9A441')], scale=0.5)
    pts = sk.person(c, 300, ground - 2, 0.44, READER, sit=True, arms=((20, -150), (20, -150)), expr='smile',
                    look=0.2, blink=False)
    (lx, ly), (rx, ry) = pts['hand_l'], pts['hand_r']
    open_book(c, (lx + rx) / 2, min(ly, ry) - 40, 118, 54, tilt=-4)
    # right: an old man and his parrot
    lamp_scene(c, 2250, 300, ground)
    sk.person(c, 2180, ground, 0.47, OLD_MAN, arms=(4, 10), expr='smile', look=0.6, blink=False)
    c.drawRect(R(2340, ground - 240, 12, 240), P('#7A5232'))
    c.drawRect(R(2290, ground - 248, 112, 14), P('#7A5232'))
    c.drawOval(R(2296, ground - 10, 100, 18), P('#7A5232'))
    sk.parrot(c, 2340, ground - 248, 0.8)
    # the name and the tagline, with two small figures beside the name (inside the safe area)
    lamp_scene(c, BW / 2, 180, ground, w1=1500)
    sx, sy, sw, sh = SAFE
    f = font(150)
    parts = name.split('&') if '&' in name else [name]
    widths = [f.measureText(pt) for pt in parts]
    amp = f.measureText('&') if len(parts) > 1 else 0
    total = sum(widths) + amp
    k = min(1.0, (sw - 420) / total)
    c.save()
    c.translate(BW / 2, 716)
    c.scale(k, k)
    xx = -total / 2
    for i, pt in enumerate(parts):
        c.drawString(pt, xx + 5, 9, f, P('#000000', 0.7, blur=7))
        c.drawString(pt, xx, 0, f, P('#FFFFFF'))
        xx += widths[i]
        if i < len(parts) - 1:
            c.drawString('&', xx + 5, 9, f, P('#000000', 0.7, blur=7))
            c.drawString('&', xx, 0, f, P(YELLOW))
            xx += amp
    c.restore()
    ft = font(62)
    tw_ = ft.measureText(tagline)
    c.drawString(tagline, BW / 2 - tw_ / 2 + 3, 829, ft, P('#000000', 0.6, blur=5))
    c.drawString(tagline, BW / 2 - tw_ / 2, 826, ft, P(YELLOW))
    half = total * k / 2
    sk.person(c, BW / 2 - half - 105, ground - 4, 0.36, GIRL, arms=(4, (150, 165)), expr='smile', look=0.5, blink=False)
    sk.dog(c, BW / 2 + half + 130, ground - 4, 0.42, t=0.4, flip=True)
    img = Image.fromarray(arr[:, :, :3].copy())
    img.save(path)
    if check:
        chk = img.copy()
        dr = ImageDraw.Draw(chk)
        dr.rectangle([DESK[0], DESK[1], DESK[0] + DESK[2], DESK[1] + DESK[3]], outline=(80, 200, 255), width=6)
        dr.rectangle([sx, sy, sx + sw, sy + sh], outline=(255, 80, 80), width=6)
        chk.resize((BW // 2, BH // 2)).save(check)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--name', default=NAME)
    ap.add_argument('--tagline', default=TAGLINE)
    ap.add_argument('--preview', action='store_true')
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    avatar(os.path.join(OUT, 'avatar.png'))
    avatar(os.path.join(OUT, 'avatar_yellow.png'), dark_bg=False)
    banner(os.path.join(OUT, 'banner.png'), a.name, a.tagline, check=os.path.join(OUT, 'banner_check.png'))
    print('wrote', OUT)
    if a.preview:
        sheet = Image.new('RGB', (1280, 1160), '#14100E')
        sheet.paste(Image.open(os.path.join(OUT, 'banner.png')).resize((1280, 720), Image.LANCZOS), (0, 0))
        for i, n in enumerate(('avatar.png', 'avatar_yellow.png')):
            av = Image.open(os.path.join(OUT, n)).resize((400, 400), Image.LANCZOS)
            mask = Image.new('L', (400, 400), 0)
            ImageDraw.Draw(mask).ellipse([0, 0, 399, 399], fill=255)
            sheet.paste(av, (200 + i * 480, 740), mask)
        sheet.save(os.path.join(HERE, 'preview.png'), optimize=True)
        print('wrote', os.path.join(HERE, 'preview.png'))


if __name__ == '__main__':
    main()
