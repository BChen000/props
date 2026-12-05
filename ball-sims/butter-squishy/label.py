"""The wax coat's print: a word-free butter-wrapper design in blue ink, drawn into one texture atlas.
Top face: a double border, a cow-head emblem and a row of little hearts. Front and back faces: tablespoon
tick marks along the top edge (the classic butter-stick cue, no numbers) and a wavy meadow line.
Ends: a small daisy. UVs come from the rest surface (see scene.coat_uv).
Run:  python3 label.py  -> build/label.png"""
import os, sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import settings as C

W, H = 2048, 2048
INK = (38, 86, 196, 255)
# atlas regions (pixel boxes): top, front, back, left end, right end; each maps one face's (u, v) in metres
PX = 2048 / 0.20
REG = {
    'top': (10, 10),
    'front': (10, 500),
    'back': (10, 970),
    'left': (10, 1440),
    'right': (500, 1440),
}


def face_size(name):
    if name == 'top':
        return C.BL, C.BW
    if name in ('front', 'back'):
        return C.BL, C.BH
    return C.BW, C.BH


def box(name):
    x0, y0 = REG[name]
    w, h = face_size(name)
    return x0, y0, x0 + w * PX, y0 + h * PX


def cow(d, cx, cy, s, w):
    """A simple line-art cow head centred at (cx, cy), size s."""
    hw = s * 0.42
    d.rounded_rectangle([cx - hw, cy - s * 0.42, cx + hw, cy + s * 0.30], radius=s * 0.22, outline=INK, width=w)
    d.ellipse([cx - s * 0.50, cy + s * 0.02, cx + s * 0.50, cy + s * 0.56], outline=INK, width=w)
    for sx in (-1, 1):
        d.ellipse([cx + sx * s * 0.22 - s * 0.06, cy + s * 0.22, cx + sx * s * 0.22 + s * 0.06, cy + s * 0.34], fill=INK)
        d.ellipse([cx + sx * s * 0.20 - s * 0.055, cy - s * 0.16, cx + sx * s * 0.20 + s * 0.055, cy - s * 0.05], fill=INK)
        ex = cx + sx * s * 0.62
        d.polygon([(cx + sx * s * 0.40, cy - s * 0.30), (ex, cy - s * 0.42), (ex - sx * s * 0.02, cy - s * 0.24),
                   (cx + sx * s * 0.40, cy - s * 0.18)], outline=INK, width=w)
        hx = cx + sx * s * 0.25
        d.line([(hx, cy - s * 0.40), (hx + sx * s * 0.10, cy - s * 0.62), (hx + sx * s * 0.20, cy - s * 0.66)], fill=INK, width=w)
    d.arc([cx - s * 0.18, cy + s * 0.36, cx + s * 0.18, cy + s * 0.50], 20, 160, fill=INK, width=w)


def heart(d, cx, cy, s):
    d.ellipse([cx - s, cy - s * 0.6, cx, cy + s * 0.3], fill=INK)
    d.ellipse([cx, cy - s * 0.6, cx + s, cy + s * 0.3], fill=INK)
    d.polygon([(cx - s * 0.97, cy - 0.05 * s), (cx + s * 0.97, cy - 0.05 * s), (cx, cy + s * 1.05)], fill=INK)


def daisy(d, cx, cy, s, w):
    for k in range(8):
        a = k * math.pi / 4
        px, py = cx + math.cos(a) * s * 0.55, cy + math.sin(a) * s * 0.55
        d.ellipse([px - s * 0.28, py - s * 0.28, px + s * 0.28, py + s * 0.28], outline=INK, width=w)
    d.ellipse([cx - s * 0.25, cy - s * 0.25, cx + s * 0.25, cy + s * 0.25], fill=INK)


def draw():
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    mm = PX / 1000.0
    # top: double border + emblem + hearts
    x0, y0, x1, y1 = box('top')
    m1, m2 = 7.5 * mm, 9.8 * mm
    d.rounded_rectangle([x0 + m1, y0 + m1, x1 - m1, y1 - m1], radius=5 * mm, outline=INK, width=int(0.9 * mm))
    d.rounded_rectangle([x0 + m2, y0 + m2, x1 - m2, y1 - m2], radius=4 * mm, outline=INK, width=int(0.45 * mm))
    cy = (y0 + y1) / 2
    cow(d, (x0 + x1) / 2, cy, 17 * mm, int(1.0 * mm))
    for k in range(3):
        for sx in (-1, 1):
            heart(d, (x0 + x1) / 2 + sx * (22 + 13 * k) * mm, cy, 1.9 * mm)
    for sx in (-1, 1):
        cx = (x0 + x1) / 2 + sx * 62 * mm
        daisy(d, cx, cy, 6.5 * mm, int(0.6 * mm))
    # front and back: tablespoon ticks along the top edge + a wavy meadow line
    for name in ('front', 'back'):
        x0, y0, x1, y1 = box(name)
        n = 8
        usable = (x1 - x0) - 2 * 16 * mm
        top = y1 - 8.0 * mm
        for k in range(n + 1):
            x = x0 + 16 * mm + usable * k / n
            L = (8.5 if k % 2 == 0 else 5.0) * mm
            d.line([(x, top), (x, top - L)], fill=INK, width=int(0.7 * mm))
        d.line([(x0 + 16 * mm, top), (x1 - 16 * mm, top)], fill=INK, width=int(0.55 * mm))
        pts = []
        for k in range(400):
            u = k / 399
            x = x0 + 12 * mm + u * ((x1 - x0) - 24 * mm)
            y = y0 + 10 * mm + 1.6 * mm * math.sin(u * 2 * math.pi * 7)
            pts.append((x, y))
        d.line(pts, fill=INK, width=int(0.8 * mm))
        for k in range(5):
            u = (k + 0.5) / 5
            heart(d, x0 + 12 * mm + u * ((x1 - x0) - 24 * mm), y0 + 18 * mm, 1.6 * mm)
    for name in ('left', 'right'):
        x0, y0, x1, y1 = box(name)
        daisy(d, (x0 + x1) / 2, (y0 + y1) / 2, 8 * mm, int(0.7 * mm))
    img = img.filter(ImageFilter.GaussianBlur(1.1))
    return img


if __name__ == '__main__':
    os.makedirs(C.BUILD, exist_ok=True)
    im = draw()
    im.save(os.path.join(C.BUILD, 'label.png'))
    bg = Image.new('RGBA', im.size, (250, 240, 200, 255))
    bg.alpha_composite(im)
    bg.convert('RGB').resize((1024, 1024)).save(os.path.join(C.BUILD, 'label_preview.png'))
