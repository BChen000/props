"""Textures for The Philadelphia Experiment, drawn with Pillow: the evidence-board papers (the ship, the Allende letter, the
1955 UFO book, the deck log, the date, a map, sticky notes), the hull number 173, the CRT magnetometer trace and the phone feed."""
import paths  # noqa: F401  (../conspiracy-kit on sys.path)
import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from kit_tex import (F, paper, sticky, header_card, typed_doc, framed, gradient, scanlines, phone_feed, sepia, circle_mark,
                     YELLOW, PINK, GREEN, BLUE)

HERE = os.path.dirname(os.path.abspath(__file__))


def de_silhouette(d, x0, y0, L, col):
    """A destroyer escort side-on, bow to the left, waterline at y0."""
    hh = L * 0.07
    d.polygon([(x0, y0 - hh * 1.3), (x0 + L, y0 - hh), (x0 + L * 0.98, y0), (x0 + L * 0.06, y0)], fill=col)
    d.rectangle([x0 + L * 0.30, y0 - hh * 2.2, x0 + L * 0.52, y0 - hh * 1.1], fill=col)
    d.rectangle([x0 + L * 0.34, y0 - hh * 3.0, x0 + L * 0.46, y0 - hh * 2.2], fill=col)
    d.polygon([(x0 + L * 0.55, y0 - hh * 1.1), (x0 + L * 0.62, y0 - hh * 1.1), (x0 + L * 0.61, y0 - hh * 2.4), (x0 + L * 0.56, y0 - hh * 2.4)], fill=col)
    d.line([(x0 + L * 0.42, y0 - hh * 3.0), (x0 + L * 0.42, y0 - hh * 5.2)], fill=col, width=3)
    d.line([(x0 + L * 0.36, y0 - hh * 4.6), (x0 + L * 0.48, y0 - hh * 4.6)], fill=col, width=2)
    for gx in (0.14, 0.86):
        d.rectangle([x0 + L * gx - 8, y0 - hh * 1.6, x0 + L * gx + 8, y0 - hh * 1.1], fill=col)


def ship_photo():
    w, h = 560, 340
    im = gradient(w, h, (196, 200, 204), (160, 166, 170))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 250, w, h], fill=(120, 126, 130))
    de_silhouette(d, 50, 258, 460, (40, 42, 46))
    return framed(sepia(im, 0.7), 'USS ELDRIDGE  (DE-173)', ('type', 26))


def letter():
    w, h = 480, 640
    im = paper(w, h, (240, 234, 210), 21, 0.6)
    d = ImageDraw.Draw(im)
    for y in range(80, h - 40, 34):
        d.line([(30, y), (w - 30, y)], fill=(170, 190, 215), width=1)
    g = np.random.default_rng(5)
    legible = {2: 'the ship VANISHED', 5: 'the men froze', 8: 'I SAW IT'}
    for k, y in enumerate(range(80, h - 150, 34)):
        if k in legible:
            d.text((44, y - 30), legible[k], font=F('marker', 26), fill=(30, 40, 90))
            continue
        x = 44
        while x < w - 60:
            ln = int(g.integers(30, 90))
            pts = [(x + i * 3, y - 10 + 6 * math.sin(i * 1.3 + g.uniform(0, 6)) + g.uniform(-2, 2)) for i in range(ln // 3)]
            d.line(pts, fill=(30, 40, 90), width=2)
            x += ln + 14
    d.text((w - 40, h - 108), 'Carlos Allende', font=F('marker', 40), fill=(20, 30, 80), anchor='rm')
    d.line([(w - 320, h - 80), (w - 40, h - 86)], fill=(20, 30, 80), width=3)
    d.text((40, 40), '1955', font=F('marker', 30), fill=(30, 40, 90))
    return im


def ufo_book():
    w, h = 400, 600
    im = gradient(w, h, (12, 14, 30), (30, 24, 50))
    d = ImageDraw.Draw(im)
    g = np.random.default_rng(8)
    for k in range(90):
        d.point((g.uniform(0, w), g.uniform(0, 360)), fill=(220, 220, 240))
    cx, cy = 200, 300
    d.ellipse([cx - 120, cy - 22, cx + 120, cy + 22], fill=(170, 175, 190))
    d.ellipse([cx - 50, cy - 52, cx + 50, cy + 6], fill=(140, 200, 210))
    d.polygon([(cx - 60, cy + 20), (cx + 60, cy + 20), (cx + 120, h - 60), (cx - 120, h - 60)], fill=(70, 90, 60))
    d.text((w / 2, 90), 'U.F.O.', font=F('anton', 96), fill=(240, 220, 90), anchor='mm')
    d.text((w / 2, 170), 'THE CASE FILES', font=F('serifb', 30), fill=(230, 230, 235), anchor='mm')
    d.text((w / 2, h - 30), '1955', font=F('anton', 34), fill=(240, 220, 90), anchor='mm')
    out = Image.new('RGB', (w + 16, h + 16), (230, 228, 220))
    out.paste(im, (8, 8))
    return out


def deck_log():
    im = typed_doc('USS ELDRIDGE (DE-173)  DECK LOG, 1943', ['AUG 27: COMMISSIONED, NEW YORK', 'SEP-DEC: NEW YORK, BLOCK ISLAND SOUND',
                                                          'DEC 31: SAILS FOR NORFOLK'], 560, 560, 13)
    d = ImageDraw.Draw(im)
    d.text((280, 440), 'PHILADELPHIA: NEVER', font=F('type', 36), fill=(170, 20, 20), anchor='mm')
    circle_mark(d, (30, 395, 530, 485), seed=4)
    return im


def date_card():
    im = paper(440, 300, (246, 244, 236), 5, 0.3)
    d = ImageDraw.Draw(im)
    d.text((220, 95), 'OCT 28', font=F('anton', 96), fill=(30, 30, 30), anchor='mm')
    d.text((220, 205), '1943', font=F('anton', 80), fill=(190, 20, 20), anchor='mm')
    return im


def route_map():
    im = paper(480, 400, (226, 232, 236), 3, 0.4)
    d = ImageDraw.Draw(im)
    d.polygon([(0, 0), (260, 0), (250, 60), (300, 120), (280, 190), (330, 260), (300, 330), (330, 400), (0, 400)], fill=(214, 200, 168),
              outline=(90, 75, 55))
    pts = {'PHILADELPHIA': (250, 70), 'NORFOLK': (300, 330)}
    for nm, (x, y) in pts.items():
        d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=(200, 20, 20))
        d.text((x - 14, y), nm, font=F('marker', 24), fill=(30, 40, 90), anchor='rm')
    for k in range(10):
        a, b = k / 10, (k + 0.55) / 10
        p = lambda u: (250 + 50 * u + 90 * math.sin(math.pi * u), 70 + 260 * u)
        d.line([p(a), p(b)], fill=(200, 20, 20), width=5)
    d.text((420, 200), '200+', font=F('anton', 44), fill=(190, 20, 20), anchor='mm')
    d.text((420, 245), 'MILES', font=F('anton', 30), fill=(40, 40, 40), anchor='mm')
    return im


def hull_number(n=512):
    im = Image.new('RGBA', (n, n // 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.text((n / 2, n / 4), '173', font=F('anton', 220), fill=(236, 236, 232, 255), anchor='mm')
    return im


def magnetometer(w=640, h=480):
    a = np.zeros((h, w, 3)); a[:] = (4, 12, 6)
    im = Image.fromarray(a.astype(np.uint8))
    d = ImageDraw.Draw(im)
    for x in range(0, w, 64):
        d.line([(x, 60), (x, h - 40)], fill=(16, 50, 26), width=1)
    for y in range(60, h - 30, 60):
        d.line([(0, y), (w, y)], fill=(16, 50, 26), width=1)
    pts = []
    for x in range(0, w, 4):
        u = (x - 320) / 70.0
        pts.append((x, 260 - 150 * math.exp(-u * u) * math.cos(1.6 * u) + 6 * math.sin(x * 0.3)))
    d.line(pts, fill=(130, 255, 160), width=3)
    d.text((24, 20), 'MAGNETIC SIGNATURE', font=F('monob', 28), fill=(110, 240, 150))
    d.text((24, h - 34), 'DEGAUSSING: OFF', font=F('monob', 24), fill=(240, 120, 90))
    return scanlines(im, 0.75)


BOARD_ITEMS = {
    'p_header': lambda: header_card('PHILADELPHIA EXPERIMENT', 110), 'p_ship': ship_photo, 'p_letter': letter, 'p_ufo': ufo_book,
    'p_log': deck_log, 'p_date': date_card, 'p_map': route_map, 'p_q': lambda: sticky('?', PINK, 12, 220),
    'n_sick': lambda: sticky('CREW SICK?', YELLOW, 1, 52), 'n_mad': lambda: sticky('WENT MAD?', GREEN, 2, 52),
    'n_steel': lambda: sticky('STUCK IN THE STEEL?', PINK, 3, 40), 'n_mines': lambda: sticky('MINES!', BLUE, 4, 60),
}


def build_all(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    for k, fn in BOARD_ITEMS.items():
        fn().save(os.path.join(out_dir, k + '.png'))
    magnetometer().save(os.path.join(out_dir, 'crt.png'))
    hull_number().save(os.path.join(out_dir, 'hull173.png'))
    phone_feed(title='Mysteries', posts=['the philadelphia experiment is so creepy', 'men STUCK in the ship??',
                                         'it was just degaussing lol', 'the navy would say that', 'carlos allende was a troll',
                                         'green fog is wild']).save(os.path.join(out_dir, 'post.png'))


if __name__ == '__main__':
    build_all(os.path.join(HERE, 'build', 'tex'))
    print('ok')
