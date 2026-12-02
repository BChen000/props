"""Textures for The Dancing Plague, drawn with Pillow: the evidence-board papers (a Strasbourg engraving, the physician, the
famine card, Saint Vitus, July 1518, sticky notes), the CRT chronicle page and the phone feed."""
import paths  # noqa: F401  (../conspiracy-kit on sys.path)
import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from kit_tex import (F, paper, sticky, header_card, typed_doc, framed, gradient, scanlines, phone_feed, sepia, circle_mark,
                     YELLOW, PINK, GREEN, BLUE)

HERE = os.path.dirname(os.path.abspath(__file__))
INK = (50, 36, 24)


def engraving(w, h, seed):
    im = paper(w, h, (226, 210, 176), seed, 0.8)
    return im, ImageDraw.Draw(im)


def city_card():
    w, h = 560, 360
    im, d = engraving(w, h, 2)
    base = 300
    g = np.random.default_rng(3)
    x = 10
    while x < w - 10:
        bw = int(g.integers(30, 60)); bh = int(g.integers(50, 110))
        d.rectangle([x, base - bh, x + bw, base], outline=INK, width=3)
        d.polygon([(x, base - bh), (x + bw / 2, base - bh - 30), (x + bw, base - bh)], outline=INK)
        for k in range(3):
            d.line([(x + 6, base - bh + 20 + 22 * k), (x + bw - 6, base - bh + 20 + 22 * k)], fill=INK, width=1)
        x += bw + 4
    cx = 380
    d.rectangle([cx - 24, base - 190, cx + 24, base], fill=(226, 210, 176), outline=INK, width=3)
    d.polygon([(cx - 24, base - 190), (cx, base - 300), (cx + 24, base - 190)], fill=(226, 210, 176), outline=INK)
    for k in range(8):
        d.line([(cx - 20, base - 180 + 20 * k), (cx + 20, base - 180 + 20 * k)], fill=INK, width=1)
    d.line([(0, base), (w, base)], fill=INK, width=3)
    d.text((w / 2, 335), 'STRASBOURG', font=F('serifb', 30), fill=INK, anchor='mm')
    return im


def doctor_card():
    w, h = 440, 560
    im, d = engraving(w, h, 5)
    cx = 220
    d.polygon([(cx - 90, 470), (cx - 40, 210), (cx + 40, 210), (cx + 90, 470)], outline=INK, fill=(200, 180, 140))
    d.ellipse([cx - 40, 120, cx + 40, 210], outline=INK, width=3, fill=(226, 210, 176))
    d.polygon([(cx - 60, 135), (cx + 60, 135), (cx + 35, 75), (cx - 35, 75)], outline=INK, fill=(120, 60, 50))
    d.line([(cx + 40, 250), (cx + 120, 210)], fill=INK, width=8)
    d.ellipse([cx + 110, 150, cx + 160, 215], outline=INK, width=3, fill=(230, 200, 120))
    for k in range(10):
        d.line([(cx - 80 + 16 * k, 470), (cx - 60 + 12 * k, 230)], fill=INK, width=1)
    d.text((w / 2, 520), '"HOT BLOOD"', font=F('serifb', 40), fill=(150, 30, 20), anchor='mm')
    return im


def famine_card():
    im = paper(520, 560, (240, 236, 222), 8, 0.4)
    d = ImageDraw.Draw(im)
    d.text((260, 70), 'STRASBOURG, 1518', font=F('type', 32), fill=(30, 30, 30), anchor='mm')
    for k, (word, col) in enumerate((('FAMINE', (30, 30, 30)), ('DISEASE', (30, 30, 30)), ('FEAR', (180, 20, 20)))):
        d.text((260, 190 + 120 * k), word, font=F('anton', 92), fill=col, anchor='mm')
    return im


def vitus_card():
    w, h = 440, 560
    im, d = engraving(w, h, 9)
    cx, cy = 220, 260
    d.ellipse([cx - 28, cy - 150, cx + 28, cy - 94], outline=INK, width=4)
    d.ellipse([cx - 44, cy - 172, cx + 44, cy - 160], outline=(180, 140, 40), width=4)
    d.line([(cx, cy - 94), (cx, cy + 40)], fill=INK, width=8)
    d.line([(cx, cy - 70), (cx - 80, cy - 130)], fill=INK, width=7)
    d.line([(cx, cy - 70), (cx + 70, cy - 20)], fill=INK, width=7)
    d.line([(cx, cy + 40), (cx - 60, cy + 150)], fill=INK, width=8)
    d.line([(cx, cy + 40), (cx + 50, cy + 90)], fill=INK, width=8)
    d.line([(cx + 50, cy + 90), (cx + 100, cy + 70)], fill=INK, width=8)
    d.text((w / 2, 470), 'THE CURSE OF', font=F('serifb', 30), fill=INK, anchor='mm')
    d.text((w / 2, 515), 'SAINT VITUS', font=F('serifb', 40), fill=(150, 30, 20), anchor='mm')
    return im


def date_card():
    im = paper(440, 300, (246, 244, 236), 5, 0.3)
    d = ImageDraw.Draw(im)
    d.text((220, 95), 'JULY', font=F('anton', 96), fill=(30, 30, 30), anchor='mm')
    d.text((220, 205), '1518', font=F('anton', 80), fill=(190, 20, 20), anchor='mm')
    return im


def chronicle(w=640, h=480):
    im, d = engraving(w, h, 13)
    d.text((w / 2, 50), 'ANNO 1518', font=F('serifb', 44), fill=INK, anchor='mm')
    g = np.random.default_rng(7)
    for r in range(9):
        y = 110 + 36 * r
        x = 40
        while x < w - 60:
            ln = int(g.integers(30, 90))
            d.line([(x, y), (x + ln, y)], fill=INK, width=5)
            x += ln + 12
    return scanlines(im, 0.85)


BOARD_ITEMS = {
    'p_header': lambda: header_card('THE DANCING PLAGUE', 120), 'p_city': city_card, 'p_doctor': doctor_card, 'p_famine': famine_card,
    'p_vitus': vitus_card, 'p_date': date_card, 'p_q': lambda: sticky('?', PINK, 12, 220),
    'n_cure': lambda: sticky('THEIR CURE?', YELLOW, 1, 52), 'n_curse': lambda: sticky('A CURSE?', GREEN, 2, 58),
    'n_bread': lambda: sticky('MOLDY BREAD?', BLUE, 3, 50), 'n_400': lambda: sticky('400 DANCERS', PINK, 4, 50),
    'n_died': lambda: sticky('SOME DIED?', YELLOW, 5, 54),
}


def build_all(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    for k, fn in BOARD_ITEMS.items():
        fn().save(os.path.join(out_dir, k + '.png'))
    chronicle().save(os.path.join(out_dir, 'crt.png'))
    phone_feed(title='Mysteries', posts=['the dancing plague is TERRIFYING', '400 people dancing for weeks??',
                                         'the cure was more dancing lmao', 'mass hysteria is real', 'my foot is tapping rn',
                                         'it was ergot from moldy bread']).save(os.path.join(out_dir, 'post.png'))


if __name__ == '__main__':
    build_all(os.path.join(HERE, 'build', 'tex'))
    print('ok')
