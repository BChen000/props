"""The wax coat's print: a salted-butter wrapper in blue ink (SALTED, 4OZ., BUTTER, NET WT. (113 G)), drawn into one texture atlas.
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
INK = (34, 122, 214, 255)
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


FONT_BOLD = os.environ.get('LABEL_FONT', '/usr/share/fonts/truetype/liberation/LiberationSansNarrow-Bold.ttf')
FONT_REG = os.environ.get('LABEL_FONT_REG', '/usr/share/fonts/truetype/liberation/LiberationSansNarrow-Regular.ttf')


def font(path, size):
    from PIL import ImageFont
    try:
        return ImageFont.truetype(path, int(size))
    except OSError:
        return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf', int(size))


def wrapper(d, x0, y0, x1, y1):
    """Centered stack like GJ's butter-sheets reference: SALTED over a bold BUTTER, then 4 oz. and NET WT. (113 G)."""
    w, h = x1 - x0, y1 - y0
    cx = (x0 + x1) / 2
    y = y0 + h * 0.08
    heavy = os.environ.get('LABEL_FONT_HEAVY', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf')
    for txt, f, gap in (("SALTED", font(heavy, h * 0.10), 0.015), ("BUTTER", font(heavy, h * 0.40), 0.05),
                        ("4 oz.", font(heavy, h * 0.17), 0.02), ("NET WT. (113 G)", font(heavy, h * 0.07), 0.0)):
        d.text((cx, y), txt, font=f, fill=INK, anchor='mt')
        bb = d.textbbox((cx, y), txt, font=f, anchor='mt')
        y = bb[3] + h * gap


def draw():
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for name in ('top', 'front', 'back'):
        wrapper(d, *box(name))
    img = img.filter(ImageFilter.GaussianBlur(0.8))
    return img


if __name__ == '__main__':
    os.makedirs(C.BUILD, exist_ok=True)
    im = draw()
    im.save(os.path.join(C.BUILD, 'label.png'))
    bg = Image.new('RGBA', im.size, (250, 240, 200, 255))
    bg.alpha_composite(im)
    bg.convert('RGB').resize((1024, 1024)).save(os.path.join(C.BUILD, 'label_preview.png'))
