"""Pillow helpers for the evidence-board papers and screens of the 3D conspiracy episodes (from ../area-51/textures.py):
aged paper, sticky notes, red marker circles, newspaper clippings under invented mastheads, typed documents, stamps,
framed photos, and a CRT scanline finish."""
import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from kitpaths import FONTS

DEJAVU = '/usr/share/fonts/truetype/dejavu'
_DV = [os.environ.get('DEJAVU_DIR', ''), os.path.join(os.path.dirname(FONTS), '..', 'storytime-kit', 'fonts'), DEJAVU]


def _dv(name):
    for d in _DV:
        p = os.path.join(d, name)
        if d and os.path.exists(p):
            return p
    return os.path.join(DEJAVU, name)


def F(name, size):
    p = {'type': os.path.join(FONTS, 'SpecialElite-Regular.ttf'), 'marker': os.path.join(FONTS, 'PermanentMarker-Regular.ttf'),
         'anton': os.path.join(FONTS, 'Anton-Regular.ttf'), 'sans': _dv('DejaVuSans.ttf'), 'sansb': _dv('DejaVuSans-Bold.ttf'),
         'mono': _dv('DejaVuSansMono.ttf'), 'monob': _dv('DejaVuSansMono-Bold.ttf'), 'serifb': _dv('DejaVuSerif-Bold.ttf'),
         'serif': _dv('DejaVuSerif.ttf'), 'serifi': _dv('DejaVuSerif-Italic.ttf')}[name]
    return ImageFont.truetype(p, size)


def paper(w, h, tone=(236, 230, 214), seed=0, age=0.5):
    r = np.random.default_rng(seed)
    a = np.ones((h, w, 3)) * np.array(tone, float)
    n = r.normal(0, 4, (h // 8 + 1, w // 8 + 1))
    n = np.array(Image.fromarray(n.astype(np.float32)).resize((w, h), Image.BILINEAR))
    a += n[..., None]
    y, x = np.mgrid[0:h, 0:w]
    edge = np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y)) / (0.12 * min(w, h))
    a *= (0.86 + 0.14 * np.clip(edge, 0, 1))[..., None] * (1 - 0.06 * age)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def wrap_text(d, text, font, maxw):
    words, lines, cur = text.split(), [], ''
    for wd in words:
        t = (cur + ' ' + wd).strip()
        if not cur or d.textlength(t, font=font) <= maxw:
            cur = t
        else:
            lines.append(cur); cur = wd
    if cur:
        lines.append(cur)
    return lines


def circle_mark(d, box, col=(200, 20, 20), w=7, seed=0):
    r = np.random.default_rng(seed)
    x0, y0, x1, y1 = box
    cx, cy, rx, ry = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2
    pts = []
    for k in range(70):
        t = 2 * math.pi * k / 60 + 0.3
        jit = 1 + 0.04 * math.sin(3 * t + seed) + r.normal(0, 0.01)
        pts.append((cx + rx * jit * math.cos(t), cy + ry * jit * math.sin(t)))
    d.line(pts, fill=col, width=w, joint='curve')


def cross_mark(d, box, col=(200, 20, 20), w=8):
    x0, y0, x1, y1 = box
    d.line([(x0, y0), (x1, y1)], fill=col, width=w); d.line([(x0, y1), (x1, y0)], fill=col, width=w)


def sticky(text, col=(250, 224, 80), seed=0, size=52):
    im = Image.new('RGB', (300, 300), col)
    a = np.asarray(im).astype(float)
    y = np.mgrid[0:300, 0:300][0]
    a *= (1 - 0.10 * (y / 300))[..., None]
    im = Image.fromarray(a.astype(np.uint8))
    d = ImageDraw.Draw(im)
    f = F('marker', size)
    lines = wrap_text(d, text, f, 250)
    h = len(lines) * size * 1.1
    for i, ln in enumerate(lines):
        d.text((150, 150 - h / 2 + i * size * 1.1 + size * 0.55), ln, font=f, fill=(25, 25, 60), anchor='mm')
    return im


YELLOW, PINK, GREEN, BLUE = (250, 224, 80), (255, 150, 170), (150, 230, 160), (140, 200, 255)


def header_card(text, size=150, w=900):
    im = paper(w, 300, (238, 234, 222), 1)
    d = ImageDraw.Draw(im)
    f = F('marker', size)
    while d.textlength(text, font=f) > w - 90 and size > 40:
        size -= 6; f = F('marker', size)
    d.text((w / 2, 140), text, font=f, fill=(25, 25, 30), anchor='mm')
    d.line([(w * 0.17, 245), (w * 0.83, 238)], fill=(190, 20, 20), width=9)
    return im


def clipping(masthead, headline, body_lines=10, w=560, h=720, seed=3, circle=None, date=None, photo=None):
    """A newspaper clipping under an invented masthead: headline, optional photo (PIL image), grey body lines."""
    im = paper(w, h, (232, 226, 206), seed, 0.7)
    d = ImageDraw.Draw(im)
    d.text((w / 2, 46), masthead, font=F('serifb', 34), fill=(30, 30, 30), anchor='mm')
    d.line([(30, 76), (w - 30, 76)], fill=(40, 40, 40), width=3)
    if date:
        d.text((w / 2, 94), date, font=F('serif', 18), fill=(60, 60, 60), anchor='mm')
    y = 120
    hf = F('anton', 52)
    for ln in wrap_text(d, headline.upper(), hf, w - 60):
        d.text((w / 2, y + 28), ln, font=hf, fill=(20, 20, 20), anchor='mm'); y += 60
    hy = None
    if photo is not None:
        pw = w - 80; ph = int(photo.height * pw / photo.width)
        im.paste(photo.resize((pw, ph)).convert('RGB'), (40, y + 10)); y += ph + 26
    r = np.random.default_rng(seed + 7)
    for k in range(body_lines):
        x = 34
        while x < w - 40:
            wd = int(r.integers(30, 110)); wd = min(wd, w - 36 - x)
            d.rectangle([x, y, x + wd, y + 7], fill=(110, 108, 100)); x += wd + 10
        y += 24
        if y > h - 30:
            break
    if circle:
        circle_mark(d, circle, seed=seed)
    return im


def typed_doc(title, lines, w=560, h=720, seed=5, stamp=None, stamp_col=(190, 30, 30), mark=None):
    """A typed document: a title, typed lines (str, or None for a redaction bar), an optional rubber stamp."""
    im = paper(w, h, (240, 238, 230), seed, 0.4)
    d = ImageDraw.Draw(im)
    y = 50
    for ln in wrap_text(d, title, F('type', 30), w - 80):
        d.text((w / 2, y), ln, font=F('type', 30), fill=(30, 30, 30), anchor='mm'); y += 38
    y += 18
    f = F('type', 24)
    r = np.random.default_rng(seed)
    for ln in lines:
        if ln is None:
            wd = int(r.integers(180, w - 120))
            d.rectangle([40, y - 2, 40 + wd, y + 20], fill=(15, 15, 15)); y += 34
            continue
        for sub in wrap_text(d, ln, f, w - 80):
            d.text((40, y), sub, font=f, fill=(25, 25, 25)); y += 32
        y += 6
    if mark:
        circle_mark(d, mark, seed=seed + 2, w=6)
    if stamp:
        stamp_on(im, stamp, (int(w * 0.12), int(h * 0.70)), stamp_col)
    return im


def stamp_on(im, text, xy, col=(190, 30, 30), size=50, rot=-12):
    f = F('anton', size)
    tw = int(ImageDraw.Draw(im).textlength(text, font=f)) + 40
    st = Image.new('RGBA', (tw, size + 50), (0, 0, 0, 0))
    sd = ImageDraw.Draw(st)
    sd.rectangle([4, 4, tw - 5, size + 45], outline=col + (230,), width=8)
    sd.text((tw / 2, (size + 50) / 2), text, font=f, fill=col + (230,), anchor='mm')
    st = st.rotate(rot, expand=True, resample=Image.BICUBIC)
    im.paste(st, xy, st)
    return im


def framed(photo, caption=None, cap_font=('type', 26), cap_col=(60, 60, 60), border=20):
    w, h = photo.size
    frame = Image.new('RGB', (w + 2 * border, h + border + 50), (240, 238, 232))
    frame.paste(photo.convert('RGB'), (border, border))
    if caption:
        ImageDraw.Draw(frame).text(((w + 2 * border) / 2, h + border + 25), caption, font=F(*cap_font), fill=cap_col, anchor='mm')
    return frame


def gradient(w, h, top, bot):
    y = np.linspace(0, 1, h)[:, None, None]
    a = np.array(top, float)[None, None] * (1 - y) + np.array(bot, float)[None, None] * y
    return Image.fromarray(np.repeat(a, w, 1).astype(np.uint8))


def sepia(im, amt=1.0):
    a = np.asarray(im.convert('RGB')).astype(float)
    g = a.mean(2, keepdims=True)
    s = g * np.array([1.07, 0.95, 0.78])
    return Image.fromarray(np.clip(a * (1 - amt) + s * amt, 0, 255).astype(np.uint8))


def scanlines(im, k=0.8):
    a = np.asarray(im).astype(float)
    a[::3] *= k
    return Image.fromarray(a.astype(np.uint8))


def phone_feed(w=720, title='Feed', posts=(), seed=12, H=2400):
    """A generic dark social feed (no real app's look) for the desk phone: a title bar and text posts."""
    im = Image.new('RGB', (w, H), (24, 25, 30))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w, 90], fill=(32, 34, 42))
    d.text((w / 2, 45), title, font=F('sansb', 34), fill=(235, 235, 240), anchor='mm')
    y = 120
    r = np.random.default_rng(seed)
    for k, p in enumerate(posts):
        col = tuple(int(v) for v in r.integers(70, 200, 3))
        d.ellipse([36, y, 96, y + 60], fill=col)
        f = F('sans', 30)
        lines = wrap_text(d, p, f, w - 170)
        hh = 30 + 40 * len(lines)
        d.rounded_rectangle([112, y - 4, w - 36, y + hh], 22, fill=(44, 46, 56))
        for i, ln in enumerate(lines):
            d.text((132, y + 10 + 40 * i), ln, font=f, fill=(225, 225, 230))
        y += hh + 40
        if y > H - 100:
            break
    return im


def blank(w=64, h=64, col=(10, 10, 14)):
    return Image.new('RGB', (w, h), col)
