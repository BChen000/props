"""Textures for Tunguska, drawn with Pillow: the evidence-board papers (a Siberia map, a sepia photo of the flattened trees,
the 1908 'glowing sky' and 2013 Chelyabinsk clippings under an invented masthead, the date, the tree count), the CRT and the
phone feed."""
import paths  # noqa: F401  (../conspiracy-kit on sys.path)
import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from kit_tex import (F, paper, wrap_text, circle_mark, sticky, header_card, clipping, typed_doc, framed, gradient, scanlines,
                     phone_feed, sepia, YELLOW, PINK, GREEN, BLUE)

HERE = os.path.dirname(os.path.abspath(__file__))


def siberia_map():
    im = paper(560, 440, (236, 232, 214), 2, 0.5)
    d = ImageDraw.Draw(im)
    d.polygon([(20, 120), (120, 60), (300, 40), (520, 70), (540, 300), (420, 400), (200, 410), (40, 330)], fill=(214, 200, 168), outline=(90, 75, 55))
    pts = [(80, 380), (150, 330), (210, 300), (260, 250), (300, 230), (360, 220), (430, 180), (500, 160)]
    d.line(pts, fill=(60, 90, 170), width=6)
    x, y = 310, 190
    d.line([(x - 16, y - 16), (x + 16, y + 16)], fill=(200, 20, 20), width=8); d.line([(x - 16, y + 16), (x + 16, y - 16)], fill=(200, 20, 20), width=8)
    circle_mark(d, (x - 60, y - 45, x + 60, y + 45), seed=2, w=6)
    d.text((280, 300), 'Podkamennaya Tunguska', font=F('type', 24), fill=(50, 60, 120), anchor='mm')
    d.text((30, 20), 'SIBERIA', font=F('anton', 40), fill=(40, 40, 40))
    return im


def trees_photo():
    w, h = 520, 380
    im = gradient(w, h, (175, 175, 170), (120, 118, 110))
    d = ImageDraw.Draw(im)
    g = np.random.default_rng(3)
    for k in range(140):
        x = g.uniform(-40, w); y = g.uniform(120, h)
        ln = g.uniform(40, 120)
        d.line([(x, y), (x + ln, y - ln * 0.18)], fill=(60, 55, 50), width=int(g.uniform(3, 7)))
    for k in range(6):
        x = g.uniform(30, w - 30)
        d.line([(x, 160), (x + 3, 40)], fill=(50, 46, 40), width=6)
    im = sepia(im.filter(ImageFilter.GaussianBlur(0.8)), 0.8)
    return framed(im, '1927 EXPEDITION', ('type', 26))


def glow_clip():
    return clipping('The Evening Circuit', 'Strange glow lights up night sky', 9, 560, 660, 3, circle=(40, 160, 520, 240), date='July 1908')


def chel_clip():
    return clipping('The Evening Circuit', 'Meteor blast: about 1,500 hurt by flying glass', 8, 560, 700, 6, circle=(60, 230, 480, 300),
                    date='February 2013')


def date_card():
    im = paper(440, 300, (246, 244, 236), 4, 0.3)
    d = ImageDraw.Draw(im)
    d.text((220, 95), 'JUNE 30', font=F('anton', 90), fill=(30, 30, 30), anchor='mm')
    d.text((220, 205), '1908', font=F('anton', 80), fill=(190, 20, 20), anchor='mm')
    return im


def scale_card():
    im = paper(460, 300, (246, 246, 240), 7, 0.3)
    d = ImageDraw.Draw(im)
    d.text((230, 110), '80,000,000', font=F('anton', 78), fill=(25, 25, 25), anchor='mm')
    d.text((230, 200), 'TREES', font=F('anton', 64), fill=(190, 20, 20), anchor='mm')
    return im


def watch_screen(w=640, h=480):
    a = np.zeros((h, w, 3)); a[:] = (6, 10, 8)
    im = Image.fromarray(a.astype(np.uint8))
    d = ImageDraw.Draw(im)
    cx, cy = 320, 270
    for r in (60, 120, 180):
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(40, 140, 70), width=2)
    d.line([(cx - 190, cy), (cx + 190, cy)], fill=(40, 140, 70), width=2); d.line([(cx, cy - 190), (cx, cy + 190)], fill=(40, 140, 70), width=2)
    d.ellipse([cx + 70, cy - 90, cx + 84, cy - 76], fill=(255, 80, 60))
    d.text((24, 20), 'NEAR-EARTH OBJECTS', font=F('monob', 30), fill=(110, 240, 150))
    d.text((24, 60), 'tracking...', font=F('mono', 24), fill=(90, 200, 120))
    return scanlines(im, 0.75)


BOARD_ITEMS = {
    'p_header': lambda: header_card('TUNGUSKA 1908'), 'p_map': siberia_map, 'p_photo': trees_photo, 'p_glow': glow_clip,
    'p_date': date_card, 'p_chel': chel_clip, 'p_scale': scale_card, 'p_q': lambda: sticky('?', PINK, 12, 220),
    'p_nocrater': lambda: sticky('NO CRATER', BLUE, 7, 62),
    'n_alien': lambda: sticky('ALIEN SHIP?', YELLOW, 1, 52), 'n_hole': lambda: sticky('BLACK HOLE?', GREEN, 2, 52),
    'n_anti': lambda: sticky('ANTIMATTER?', PINK, 3, 50), 'n_tesla': lambda: sticky('TESLA??', YELLOW, 4, 60),
    'n_80m': lambda: sticky('800 SQ MI', BLUE, 5, 56),
}


def build_all(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    for k, fn in BOARD_ITEMS.items():
        fn().save(os.path.join(out_dir, k + '.png'))
    watch_screen().save(os.path.join(out_dir, 'crt.png'))
    phone_feed(title='Space', posts=['80 MILLION trees knocked down??', 'and no crater. explain that', 'it was an airburst, miles up',
                                     'chelyabinsk was scary enough', 'once a century... it has been 118 years',
                                     'asteroid watch is not reassuring']).save(os.path.join(out_dir, 'post.png'))


if __name__ == '__main__':
    build_all(os.path.join(HERE, 'build', 'tex'))
    print('ok')
