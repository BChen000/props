"""Textures for Dyatlov Pass, drawn with Pillow: the evidence-board papers (a route map to 'Dead Mountain', a photo of the
cut tent, the 'car crash' clipping under an invented masthead, the radiation card, the 1959 case file, the 2021 slab model),
the CRT snow simulation and the phone feed."""
import paths  # noqa: F401  (../conspiracy-kit on sys.path)
import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from kit_tex import (F, paper, wrap_text, circle_mark, sticky, header_card, clipping, typed_doc, framed, gradient, scanlines,
                     phone_feed, sepia, stamp_on, YELLOW, PINK, GREEN, BLUE)

HERE = os.path.dirname(os.path.abspath(__file__))


def route_map():
    im = paper(560, 460, (236, 232, 214), 2, 0.5)
    d = ImageDraw.Draw(im)
    for k in range(7):
        d.ellipse([300 - 40 * k, 210 - 28 * k, 330 + 46 * k, 240 + 30 * k], outline=(150, 120, 90), width=2)
    for k in range(5):
        d.ellipse([90 - 18 * k, 330 - 14 * k, 130 + 22 * k, 360 + 16 * k], outline=(150, 120, 90), width=2)
    pts = [(40, 420), (120, 380), (170, 330), (230, 300), (290, 250), (312, 226)]
    for a, b in zip(pts[:-1], pts[1:]):
        for k in range(6):
            u0, u1 = k / 6, (k + 0.5) / 6
            d.line([(a[0] + (b[0] - a[0]) * u0, a[1] + (b[1] - a[1]) * u0), (a[0] + (b[0] - a[0]) * u1, a[1] + (b[1] - a[1]) * u1)],
                   fill=(40, 60, 140), width=4)
    d.line([(300, 214), (326, 240)], fill=(200, 20, 20), width=8); d.line([(326, 214), (300, 240)], fill=(200, 20, 20), width=8)
    circle_mark(d, (262, 190, 366, 262), seed=3, w=6)
    d.text((330, 300), 'DEAD MOUNTAIN', font=F('marker', 34), fill=(190, 20, 20), anchor='mm')
    d.text((40, 30), 'N. URALS  1959', font=F('type', 28), fill=(50, 50, 50))
    return im


def tent_photo():
    w, h = 520, 380
    im = gradient(w, h, (150, 150, 150), (215, 215, 215))
    d = ImageDraw.Draw(im)
    d.polygon([(0, 210), (w, 120), (w, h), (0, h)], fill=(225, 225, 225))
    d.polygon([(150, 250), (380, 215), (395, 262), (165, 300)], fill=(70, 70, 66))
    d.polygon([(150, 250), (270, 190), (380, 215)], fill=(95, 95, 90))
    d.polygon([(220, 262), (300, 248), (296, 280), (226, 290)], fill=(15, 15, 15))
    for k in range(30):
        x = 160 + k * 7; d.line([(x, 300 + (k % 3)), (x + 5, 330)], fill=(190, 190, 190), width=2)
    im = sepia(im.filter(ImageFilter.GaussianBlur(1.0)), 0.6)
    return framed(im, 'FEB 26, 1959', ('type', 26))


def injury_clip():
    return clipping('The Evening Circuit', "Hikers' injuries 'like a car crash'", 10, 560, 700, 4, circle=(60, 170, 500, 250),
                    date='1959')


def rad_card():
    im = paper(420, 420, (244, 238, 200), 6, 0.4)
    d = ImageDraw.Draw(im)
    cx, cy, R = 210, 175, 110
    d.ellipse([cx - R - 10, cy - R - 10, cx + R + 10, cy + R + 10], fill=(250, 210, 40))
    for k in range(3):
        a0 = -90 + 120 * k - 30
        d.pieslice([cx - R, cy - R, cx + R, cy + R], a0, a0 + 60, fill=(20, 20, 20))
    d.ellipse([cx - 30, cy - 30, cx + 30, cy + 30], fill=(250, 210, 40))
    d.ellipse([cx - 20, cy - 20, cx + 20, cy + 20], fill=(20, 20, 20))
    d.text((210, 340), 'CLOTHES: RADIOACTIVE', font=F('type', 28), fill=(30, 30, 30), anchor='mm')
    d.text((210, 385), 'why??', font=F('marker', 32), fill=(190, 20, 20), anchor='mm')
    return im


def report_doc():
    im = typed_doc('CASE FILE   1959', ['Group of nine. Tent found cut open from the inside.', None,
                                        'No signs of struggle. No other people.', None, None,
                                        'Cause of death:', 'a compelling natural force.', None],
                   560, 720, 5, stamp='CASE CLOSED', mark=(30, 480, 470, 560))
    return im


def study_print():
    im = paper(520, 400, (246, 246, 244), 9, 0.2)
    d = ImageDraw.Draw(im)
    d.text((260, 40), '2021: SLAB AVALANCHE', font=F('anton', 40), fill=(25, 25, 25), anchor='mm')
    d.line([(30, 360), (490, 120)], fill=(60, 60, 60), width=5)
    d.polygon([(250, 255), (300, 228), (290, 270)], fill=(120, 100, 60))
    d.polygon([(330, 205), (430, 153), (445, 180), (345, 232)], fill=(160, 190, 230), outline=(40, 60, 120))
    d.line([(330, 190), (290, 212)], fill=(200, 20, 20), width=5)
    d.polygon([(285, 216), (300, 202), (304, 218)], fill=(200, 20, 20))
    d.text((150, 330), 'tent', font=F('marker', 30), fill=(30, 40, 90))
    d.text((390, 120), 'slab', font=F('marker', 30), fill=(30, 40, 90))
    return im


def sim_screen(w=640, h=480):
    a = np.zeros((h, w, 3)); a[:] = (6, 10, 26)
    im = Image.fromarray(a.astype(np.uint8))
    d = ImageDraw.Draw(im)
    d.line([(20, 440), (620, 130)], fill=(90, 120, 200), width=4)
    g = np.random.default_rng(4)
    for k in range(1400):
        u = g.random(); x = 380 + 200 * u + g.normal(0, 18); y = 440 - (x - 20) * (310 / 600) - g.uniform(4, 60) * (1 - abs(u - 0.5))
        d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(200, 225, 255))
    for k in range(700):
        u = g.random(); x = 250 + 130 * u + g.normal(0, 10); y = 440 - (x - 20) * (310 / 600) - g.uniform(2, 30)
        d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(160, 200, 255))
    d.polygon([(205, 345), (245, 320), (255, 350)], fill=(240, 170, 60))
    d.text((24, 24), 'SNOW SIMULATION', font=F('monob', 30), fill=(140, 190, 255))
    d.text((24, 62), 'slab release: t + 7h', font=F('mono', 24), fill=(110, 160, 230))
    return scanlines(im, 0.75)


BOARD_ITEMS = {
    'p_header': lambda: header_card('DYATLOV PASS'), 'p_injury': injury_clip, 'p_report': report_doc, 'p_rad': rad_card,
    'p_map': route_map, 'p_tent': tent_photo, 'p_study': study_print, 'p_q': lambda: sticky('?', PINK, 12, 220),
    'p_temp': lambda: sticky('-25°C', BLUE, 7, 80),
    'n_yeti': lambda: sticky('YETI?', YELLOW, 1, 62), 'n_alien': lambda: sticky('ALIENS?', GREEN, 2, 58),
    'n_test': lambda: sticky('WEAPONS TEST?', PINK, 3, 48), 'n_nine': lambda: sticky('9 HIKERS', YELLOW, 4, 56),
    'n_inside': lambda: sticky('CUT FROM INSIDE', BLUE, 5, 42),
}


def build_all(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    for k, fn in BOARD_ITEMS.items():
        fn().save(os.path.join(out_dir, k + '.png'))
    sim_screen().save(os.path.join(out_dir, 'crt.png'))
    phone_feed(title='Unsolved', posts=['dyatlov pass still gives me chills', 'why would 9 hikers cut their own tent??',
                                        'yeti. has to be.', 'it was a weapons test, change my mind', 'avalanche theory makes sense now',
                                        'they used Frozen to solve it?!', 'the footprints were calm though',
                                        'dead mountain. they named it that for a reason']).save(os.path.join(out_dir, 'post.png'))


if __name__ == '__main__':
    build_all(os.path.join(HERE, 'build', 'tex'))
    print('ok')
