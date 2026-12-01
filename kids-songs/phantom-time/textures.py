"""Textures for Phantom Time, drawn with Pillow: the evidence-board papers (the 1991 claim, the timeline with its gap, the
2026 calendar and its 1729 page, the empty centuries, the calendar that didn't add up, Tang vs. the gap, sticky notes), the
throne-hall plaque, the scriptorium's open book, the tree rings, the CRT star chart and the phone feed."""
import paths  # noqa: F401  (../conspiracy-kit on sys.path)
import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from kit_tex import (F, paper, sticky, header_card, clipping, typed_doc, framed, gradient, scanlines, phone_feed, sepia, circle_mark,
                     cross_mark, YELLOW, PINK, GREEN, BLUE)

HERE = os.path.dirname(os.path.abspath(__file__))
INK = (50, 36, 24)


def claim_clip():
    im = clipping('The Evening Circuit', '297 years that never happened?', 8, 560, 700, 21, date='1991')
    return im


def timeline():
    w, h = 900, 300
    im = paper(w, h, (240, 238, 230), 4, 0.3)
    d = ImageDraw.Draw(im)
    x0, x1 = 60, 840
    X = lambda yr: x0 + (yr - 500) / 600 * (x1 - x0)
    d.line([(x0, 150), (x1, 150)], fill=(30, 30, 30), width=6)
    for yr in (500, 600, 700, 800, 900, 1000, 1100):
        d.line([(X(yr), 135), (X(yr), 165)], fill=(30, 30, 30), width=4)
        d.text((X(yr), 200), str(yr), font=F('type', 30), fill=(30, 30, 30), anchor='mm')
    d.rectangle([X(614), 120, X(911), 180], outline=(190, 20, 20), width=6)
    cross_mark(d, (X(614), 110, X(911), 190))
    d.text(((X(614) + X(911)) / 2, 70), '614 - 911: FAKE?', font=F('marker', 40), fill=(190, 20, 20), anchor='mm')
    return im


def year_card(year, col):
    im = paper(480, 640, (246, 244, 236), 5 if year == '2026' else 9, 0.3 if year == '2026' else 0.9)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 480, 120], fill=(170, 30, 30) if year == '2026' else (110, 80, 50))
    for k in range(6):
        d.ellipse([40 + 76 * k, 20, 70 + 76 * k, 50], fill=(240, 238, 230))
    d.text((240, 360), year, font=F('anton', 200) if year == '2026' else F('serifb', 150), fill=col, anchor='mm')
    return im


def ruins_card():
    w, h = 520, 360
    im = gradient(w, h, (170, 180, 186), (200, 196, 170))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 230, w, h], fill=(120, 130, 90))
    for k, x in enumerate((120, 330)):
        d.rectangle([x, 200, x + 30, 240], fill=(150, 145, 130))
    im = sepia(im, 0.5)
    fr = framed(im, '614-911: FEW BUILDINGS?', ('type', 26))
    return fr


def calendar_card():
    im = paper(520, 520, (240, 238, 230), 6, 0.4)
    d = ImageDraw.Draw(im)
    d.text((260, 60), 'OCTOBER 1582', font=F('type', 34), fill=(30, 30, 30), anchor='mm')
    for r in range(5):
        for c in range(7):
            n = r * 7 + c + 1
            if n > 31:
                continue
            x, y = 40 + c * 64, 120 + r * 70
            d.text((x + 20, y + 20), str(n), font=F('type', 28), fill=(30, 30, 30), anchor='mm')
            if 5 <= n <= 14:
                d.line([(x, y + 4), (x + 40, y + 36)], fill=(190, 20, 20), width=4)
    d.text((260, 490), '10 DAYS SKIPPED, NOT 13', font=F('marker', 28), fill=(190, 20, 20), anchor='mm')
    return im


def tang_card():
    w, h = 560, 440
    im = paper(w, h, (240, 238, 230), 8, 0.4)
    d = ImageDraw.Draw(im)
    X = lambda yr: 40 + (yr - 550) / 450 * (w - 80)
    d.text((w / 2, 50), 'THE "MISSING" YEARS vs. TANG CHINA', font=F('type', 24), fill=(30, 30, 30), anchor='mm')
    d.rectangle([X(614), 120, X(911), 190], fill=(190, 20, 20))
    d.text((X(614) + 10, 155), '614-911  "GAP"', font=F('anton', 30), fill=(250, 245, 235), anchor='lm')
    d.rectangle([X(618), 240, X(907), 310], fill=(40, 90, 60))
    d.text((X(618) + 10, 275), '618-907  TANG', font=F('anton', 30), fill=(250, 245, 235), anchor='lm')
    for yr in (600, 700, 800, 900):
        d.text((X(yr), 370), str(yr), font=F('type', 24), fill=(30, 30, 30), anchor='mm')
        d.line([(X(yr), 340), (X(yr), 352)], fill=(30, 30, 30), width=3)
    return im


def plaque():
    im = paper(512, 256, (200, 180, 120), 2, 0.6)
    d = ImageDraw.Draw(im)
    d.rectangle([8, 8, 503, 247], outline=(90, 60, 20), width=10)
    d.text((256, 128), 'ANNO DOMINI M', font=F('serifb', 44), fill=(90, 50, 15), anchor='mm')
    return im


def book_page():
    w, h = 512, 360
    im = paper(w, h, (230, 214, 170), 12, 0.7)
    d = ImageDraw.Draw(im)
    d.line([(w / 2, 0), (w / 2, h)], fill=(150, 120, 80), width=3)
    g = np.random.default_rng(4)
    for side in (0, 1):
        x0 = 24 + side * (w / 2)
        for r in range(11):
            y = 30 + r * 28
            x = x0
            while x < x0 + w / 2 - 48:
                ln = int(g.integers(20, 60))
                d.line([(x, y), (x + ln, y)], fill=INK, width=4)
                x += ln + 10
    d.rectangle([w / 2 + 20, 140, w - 20, 200], fill=(230, 214, 170))
    d.text((w * 0.75, 170), '614 + 297', font=F('serifb', 34), fill=(160, 30, 20), anchor='mm')
    d.ellipse([20, 14, 70, 64], fill=(160, 30, 20))
    return im


def tree_rings(n=512):
    im = Image.new('RGB', (n, n), (170, 130, 80))
    d = ImageDraw.Draw(im)
    c = n / 2
    g = np.random.default_rng(3)
    r = c - 6
    k = 0
    while r > 4:
        col = (150, 108, 62) if k % 2 == 0 else (190, 150, 98)
        d.ellipse([c - r + g.normal(0, 1), c - r * 0.97 + g.normal(0, 1), c + r, c + r * 0.98], fill=col)
        r -= g.uniform(2.2, 5.0)
        k += 1
    d.ellipse([c - r - 4, c - r - 4, c + r + 4, c + r + 4], fill=(110, 80, 50))
    for k, (yr, rr) in enumerate((('900', 0.85), ('800', 0.66), ('700', 0.47), ('600', 0.28))):
        a = math.radians(-35 + 72 * k)
        x, y = c + (c - 6) * rr * math.cos(a), c + (c - 6) * rr * math.sin(a)
        d.ellipse([x - 8, y - 8, x + 8, y + 8], fill=(200, 30, 30))
        d.text((x + 12, y - 30), yr, font=F('marker', 30), fill=(250, 245, 235))
    return im


def star_chart(w=640, h=480):
    a = np.zeros((h, w, 3)); a[:] = (6, 8, 16)
    im = Image.fromarray(a.astype(np.uint8))
    d = ImageDraw.Draw(im)
    g = np.random.default_rng(2)
    for k in range(160):
        x, y = g.uniform(0, w), g.uniform(0, h)
        d.point((x, y), fill=(200, 210, 230))
    pts = [(120 + 90 * k, 330 - 70 * k + 10 * k * k) for k in range(5)]
    d.line(pts, fill=(120, 200, 255), width=2)
    for (x, y), yr in zip(pts[1:4], ('684', '760', '837')):
        d.ellipse([x - 6, y - 6, x + 6, y + 6], fill=(255, 240, 180))
        d.text((x + 10, y - 30), yr, font=F('monob', 24), fill=(255, 240, 180))
    d.text((24, 20), "HALLEY'S COMET", font=F('monob', 28), fill=(120, 200, 255))
    return scanlines(im, 0.75)


BOARD_ITEMS = {
    'p_header': lambda: header_card('PHANTOM TIME'), 'p_claim': claim_clip, 'p_timeline': timeline,
    'p_year': lambda: year_card('2026', (30, 30, 30)), 'p_ruins': ruins_card, 'p_calendar': calendar_card, 'p_tang': tang_card,
    'p_q': lambda: sticky('?', PINK, 12, 220), 'n_proof': lambda: sticky('HIS PROOF:', YELLOW, 1, 56),
    'n_charl': lambda: sticky('CHARLEMAGNE = FAKE?', GREEN, 2, 40), 'n_1729': lambda: sticky("IT'S 1729?", BLUE, 3, 54),
}


def build_all(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    for k, fn in BOARD_ITEMS.items():
        fn().save(os.path.join(out_dir, k + '.png'))
    year_card('1729', (90, 40, 20)).save(os.path.join(out_dir, 'year1729.png'))
    plaque().save(os.path.join(out_dir, 'plaque.png'))
    book_page().save(os.path.join(out_dir, 'book.png'))
    tree_rings().save(os.path.join(out_dir, 'rings.png'))
    star_chart().save(os.path.join(out_dir, 'crt.png'))
    phone_feed(title='Mysteries', posts=['phantom time theory broke my brain', 'so its actually 1729??', 'halleys comet says no lol',
                                         'the tang dynasty existed tho', 'charlemagne is fake confirmed', 'tree rings dont lie'
                                         ]).save(os.path.join(out_dir, 'post.png'))


if __name__ == '__main__':
    build_all(os.path.join(HERE, 'build', 'tex'))
    print('ok')
