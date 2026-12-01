"""Textures for The Moon Rang Like a Bell, drawn with Pillow: the evidence-board papers (the 1969 seismogram, a 1970
magazine clipping under an invented masthead, a lander photo, a cutaway sketch, the core diagram), the CRT seismograph
(a wide strip that scrolls) and the phone feed."""
import paths  # noqa: F401  (../conspiracy-kit on sys.path)
import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from kit_tex import (F, paper, wrap_text, circle_mark, sticky, header_card, clipping, typed_doc, framed, gradient, scanlines,
                     phone_feed, sepia, YELLOW, PINK, GREEN, BLUE)

HERE = os.path.dirname(os.path.abspath(__file__))


def ringing(n, sr_w, seed=1):
    """A seismogram that builds for a few minutes and rings for most of an hour."""
    g = np.random.default_rng(seed)
    t = np.linspace(0, 60, n)
    env = np.where(t < 7, (t / 7) ** 1.5, np.exp(-(t - 7) / 16.0))
    sig = env * (np.sin(t * 9.0) * 0.6 + np.sin(t * 23.7 + 1) * 0.3 + g.normal(0, 0.35, n))
    return t, sig


def seis_strip(w=3840, h=480):
    """The CRT seismograph: a long green trace on a dark grid, minute marks along the bottom; the CRT scrolls it."""
    im = Image.new('RGB', (w, h), (4, 12, 8))
    d = ImageDraw.Draw(im)
    for x in range(0, w, 64):
        d.line([(x, 40), (x, h - 70)], fill=(14, 40, 22), width=1)
    for y in range(40, h - 60, 50):
        d.line([(0, y), (w, y)], fill=(14, 40, 22), width=1)
    t, sig = ringing(4000, w)
    xs = 120 + (w - 200) * t / 60.0
    ys = (h - 70 + 40) / 2 - sig * 150
    d.line(list(zip(xs, ys)), fill=(120, 255, 150), width=4)
    for m in range(0, 61, 5):
        x = 120 + (w - 200) * m / 60.0
        d.line([(x, h - 70), (x, h - 55)], fill=(70, 200, 110), width=3)
        d.text((x, h - 30), f'{m} min', font=F('mono', 26), fill=(80, 210, 120), anchor='mm')
    d.text((24, 10), 'APOLLO 12 SEISMOMETER   NOV 20 1969', font=F('monob', 26), fill=(110, 240, 150))
    return scanlines(im, 0.75)


def seis_print():
    im = paper(600, 360, (246, 244, 236), 3, 0.3)
    d = ImageDraw.Draw(im)
    t, sig = ringing(1200, 600, 2)
    xs = 30 + 540 * t / 60.0
    ys = 180 - sig * 70
    d.line(list(zip(xs, ys)), fill=(30, 30, 40), width=2)
    d.text((300, 30), 'LM IMPACT  -  NOV 20, 1969', font=F('type', 26), fill=(30, 30, 30), anchor='mm')
    circle_mark(d, (300, 120, 590, 250), seed=4, w=6)
    d.text((440, 310), '~55 MIN!', font=F('marker', 40), fill=(190, 20, 20), anchor='mm')
    return im


def moon_sketch(w=420, h=420, cut=True, label=None):
    im = paper(w, h, (240, 236, 222), 5, 0.4)
    d = ImageDraw.Draw(im)
    cx, cy, R = w / 2, h / 2 - 10, 150
    d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=(185, 185, 180), outline=(60, 60, 60), width=4)
    g = np.random.default_rng(5)
    for k in range(14):
        a, rr = g.uniform(0, 6.3), g.uniform(0, R * 0.8); r = g.uniform(8, 26)
        x, y = cx + rr * math.cos(a), cy + rr * math.sin(a)
        d.ellipse([x - r, y - r, x + r, y + r], outline=(110, 110, 105), width=3)
    if cut:
        d.pieslice([cx - R, cy - R, cx + R, cy + R], -90, 0, fill=(30, 30, 36))
        d.pieslice([cx - R * 0.8, cy - R * 0.8, cx + R * 0.8, cy + R * 0.8], -90, 0, fill=(10, 60, 80))
        for k in range(5):
            r = R * (0.25 + 0.12 * k)
            d.arc([cx - r, cy - r, cx + r, cy + r], -90, 0, fill=(80, 220, 255), width=2)
    d.text((w / 2, h - 28), label or 'HOLLOW??', font=F('marker', 36), fill=(190, 20, 20), anchor='mm')
    return im


def clip_1970():
    return clipping('Science Tomorrow', 'Is the Moon a spaceship?', 9, 560, 760, 6, circle=(40, 150, 520, 230),
                    date='July 1970', photo=moon_sketch(400, 320, True, ' ').crop((60, 10, 360, 300)))


def lm_photo():
    w, h = 520, 380
    im = Image.new('RGB', (w, h), (6, 6, 8))
    d = ImageDraw.Draw(im)
    d.polygon([(0, 260), (w, 230), (w, h), (0, h)], fill=(120, 118, 112))
    d.polygon([(200, 160), (320, 160), (340, 230), (180, 230)], fill=(200, 160, 60))
    for x0, x1 in ((180, 130), (340, 390)):
        d.line([(x0, 225), (x1, 285)], fill=(170, 170, 170), width=5)
        d.ellipse([x1 - 18, 280, x1 + 18, 292], fill=(170, 170, 170))
    d.ellipse([400, 40, 450, 90], fill=(70, 110, 200))
    return framed(sepia(im, 0.2), 'APOLLO 12', ('type', 26))


def core_diagram():
    im = paper(520, 460, (244, 242, 232), 7, 0.3)
    d = ImageDraw.Draw(im)
    cx, cy = 260, 220
    for r, c, lab in ((180, (170, 170, 165), 'CRUST'), (160, (150, 95, 60), 'MANTLE'), (60, (230, 140, 40), 'OUTER CORE'),
                      (36, (250, 210, 80), 'INNER CORE')):
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=c, outline=(60, 50, 40), width=2)
    d.text((260, 430), 'SOLID IRON CORE (2011)', font=F('anton', 34), fill=(30, 30, 30), anchor='mm')
    circle_mark(d, (200, 160, 320, 280), seed=8, w=5)
    return im


def date_card():
    im = paper(420, 280, (246, 244, 236), 4, 0.3)
    d = ImageDraw.Draw(im)
    d.text((210, 90), 'NOV 20', font=F('anton', 90), fill=(30, 30, 30), anchor='mm')
    d.text((210, 190), '1969', font=F('anton', 80), fill=(190, 20, 20), anchor='mm')
    return im


BOARD_ITEMS = {
    'p_header': lambda: header_card('THE HOLLOW MOON'), 'p_seis': seis_print, 'p_clip': clip_1970, 'p_lm': lm_photo,
    'p_moon': lambda: moon_sketch(), 'p_core': core_diagram, 'p_date': date_card, 'p_q': lambda: sticky('?', PINK, 12, 220),
    'p_ring': lambda: sticky('DONG.', BLUE, 7, 80),
    'n_bell': lambda: sticky('RANG LIKE A BELL', YELLOW, 1, 44), 'n_hollow': lambda: sticky('HOLLOW??', GREEN, 2, 56),
    'n_who': lambda: sticky('WHO BUILT IT?', PINK, 3, 48), 'n_min': lambda: sticky('55 MINUTES', YELLOW, 4, 52),
    'n_ship': lambda: sticky('SPACESHIP?', BLUE, 5, 50),
}


def build_all(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    for k, fn in BOARD_ITEMS.items():
        fn().save(os.path.join(out_dir, k + '.png'))
    seis_strip().save(os.path.join(out_dir, 'crt.png'))
    phone_feed(title='Space facts', posts=['the moon RANG for almost an hour??', 'hollow moon theory goes crazy',
                                           'nasa crashed a lander into it on purpose', 'so what is inside the moon',
                                           'it has an iron core, relax', 'spaceship moon is my favorite theory',
                                           'imagine hearing a bell from space']).save(os.path.join(out_dir, 'post.png'))


if __name__ == '__main__':
    build_all(os.path.join(HERE, 'build', 'tex'))
    print('ok')
