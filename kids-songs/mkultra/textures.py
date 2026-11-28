"""Textures for MKUltra, drawn with Pillow: the evidence-board papers (the redacted MKULTRA sheet, 1953, the safe house, the
universities list, the Army scientist sheet, sticky notes), the file-box label, the lab clock, the bottle label, the CRT
image of the 1977 Senate hearing and the phone feed."""
import paths  # noqa: F401  (../conspiracy-kit on sys.path)
import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from kit_tex import (F, paper, sticky, header_card, typed_doc, framed, gradient, scanlines, phone_feed, sepia, circle_mark, stamp_on,
                     YELLOW, PINK, GREEN, BLUE)

HERE = os.path.dirname(os.path.abspath(__file__))


def mk_doc():
    w, h = 560, 700
    im = paper(w, h, (240, 238, 230), 3, 0.4)
    d = ImageDraw.Draw(im)
    d.text((w / 2, 50), 'PROJECT', font=F('type', 30), fill=(30, 30, 30), anchor='mm')
    d.text((w / 2, 128), 'MKULTRA', font=F('type', 92), fill=(25, 25, 25), anchor='mm')
    g = np.random.default_rng(3)
    y = 215
    for ln in ['Purpose: to test the effects of', None, 'drugs on unwitting subjects.', None, None, 'Funds:', None, 'Approved.']:
        if ln is None:
            d.rectangle([40, y - 2, 40 + int(g.integers(180, w - 120)), y + 20], fill=(15, 15, 15)); y += 34
            continue
        d.text((40, y), ln, font=F('type', 24), fill=(25, 25, 25)); y += 38
    stamp_on(im, 'TOP SECRET', (int(w * 0.12), int(h * 0.74)), (190, 30, 30))
    return im


def date_card():
    im = paper(440, 300, (246, 244, 236), 5, 0.3)
    d = ImageDraw.Draw(im)
    d.text((220, 150), '1953', font=F('anton', 150), fill=(190, 20, 20), anchor='mm')
    return im


def safe_photo():
    w, h = 520, 380
    im = gradient(w, h, (90, 96, 110), (60, 62, 70))
    d = ImageDraw.Draw(im)
    d.rectangle([110, 40, 410, 380], fill=(130, 110, 95))
    d.rectangle([110, 40, 410, 60], fill=(100, 84, 72))
    for r in range(4):
        for c in range(4):
            x, y = 135 + c * 70, 80 + r * 72
            d.rectangle([x, y, x + 40, y + 50], fill=(50, 50, 56) if (r, c) != (1, 2) else (210, 170, 110))
    d.rectangle([230, 320, 290, 380], fill=(60, 40, 30))
    im = sepia(im, 0.6)
    d = ImageDraw.Draw(im)
    circle_mark(d, (255, 140, 360, 230), seed=3)
    return framed(im, 'SAFE HOUSE', ('type', 28))


def unis_card():
    im = paper(520, 640, (240, 238, 230), 6, 0.4)
    d = ImageDraw.Draw(im)
    d.text((260, 90), '30+', font=F('anton', 120), fill=(190, 20, 20), anchor='mm')
    d.text((260, 180), 'UNIVERSITIES & INSTITUTIONS', font=F('type', 26), fill=(30, 30, 30), anchor='mm')
    g = np.random.default_rng(2)
    y = 230
    for k in range(11):
        d.text((50, y), f'{k + 1:2d}.', font=F('type', 24), fill=(40, 40, 40))
        d.rectangle([100, y + 2, 100 + int(g.integers(160, 360)), y + 24], fill=(15, 15, 15))
        y += 36
    return im


def olson_doc():
    return typed_doc('MEMORANDUM  -  NOV 1953', ['Subject: Army scientist.', 'Given the drug in a drink', 'without his knowledge.', None,
                                                 'Died days later.', None, None], 560, 640, 17, stamp='REDACTED')


def file_label():
    im = paper(512, 256, (214, 196, 150), 8, 0.5)
    d = ImageDraw.Draw(im)
    d.text((256, 90), 'MKULTRA', font=F('type', 70), fill=(40, 30, 20), anchor='mm')
    d.text((256, 170), 'SUBPROJECTS 1-149', font=F('type', 30), fill=(40, 30, 20), anchor='mm')
    stamp_on(im, 'DESTROY', (300, 150), (180, 30, 30), 40, 8)
    return im


def fin_label():
    im = paper(512, 256, (214, 196, 150), 9, 0.5)
    d = ImageDraw.Draw(im)
    d.text((256, 80), 'MKULTRA', font=F('type', 70), fill=(40, 30, 20), anchor='mm')
    d.text((256, 160), 'FINANCIAL RECORDS', font=F('type', 34), fill=(40, 30, 20), anchor='mm')
    d.text((256, 210), 'MISFILED', font=F('marker', 30), fill=(160, 30, 30), anchor='mm')
    return im


def bottle_label():
    im = paper(256, 256, (236, 232, 218), 3, 0.3)
    d = ImageDraw.Draw(im)
    d.rectangle([6, 6, 249, 249], outline=(150, 30, 30), width=6)
    d.text((128, 90), 'LSD-25', font=F('anton', 54), fill=(30, 30, 30), anchor='mm')
    d.text((128, 170), 'EXPERIMENTAL', font=F('type', 24), fill=(150, 30, 30), anchor='mm')
    return im


def clock_face(n=256):
    im = Image.new('RGB', (n, n), (235, 232, 220))
    d = ImageDraw.Draw(im)
    c = n / 2
    d.ellipse([6, 6, n - 6, n - 6], outline=(30, 30, 30), width=8)
    for k in range(12):
        a = 2 * math.pi * k / 12
        d.line([(c + (c - 18) * math.sin(a), c - (c - 18) * math.cos(a)), (c + (c - 34) * math.sin(a), c - (c - 34) * math.cos(a))],
               fill=(30, 30, 30), width=5)
    d.line([(c, c), (c + 50 * math.sin(2.0), c - 50 * math.cos(2.0))], fill=(20, 20, 20), width=8)
    d.line([(c, c), (c + 85 * math.sin(5.2), c - 85 * math.cos(5.2))], fill=(20, 20, 20), width=5)
    return im


def hearing(w=640, h=480):
    a = np.zeros((h, w, 3)); a[:] = (120, 120, 118)
    im = Image.fromarray(a.astype(np.uint8))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w, 150], fill=(150, 148, 140))
    for x in range(0, w, 80):
        d.rectangle([x + 10, 20, x + 60, 140], fill=(170, 168, 160))
    d.rectangle([0, 260, w, 330], fill=(70, 60, 50))
    for k in range(7):
        x = 50 + k * 85
        d.ellipse([x + 10, 165, x + 50, 205], fill=(40, 40, 40))
        d.rectangle([x, 200, x + 60, 262], fill=(30, 30, 34))
        d.line([(x + 30, 262), (x + 40, 236)], fill=(20, 20, 20), width=3)
        d.rectangle([x + 10, 270, x + 50, 285], fill=(200, 200, 190))
    g = np.random.default_rng(5)
    arr = np.asarray(im).astype(float) + g.normal(0, 10, (h, w, 1))
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))
    d = ImageDraw.Draw(im)
    d.rectangle([0, h - 70, w, h], fill=(20, 20, 24))
    d.text((24, h - 52), 'SENATE HEARING  -  1977', font=F('monob', 32), fill=(235, 235, 230))
    return scanlines(im, 0.8)


BOARD_ITEMS = {
    'p_header': lambda: header_card('MKULTRA'), 'p_mk': mk_doc, 'p_date': date_card, 'p_safe': safe_photo, 'p_unis': unis_card,
    'p_olson': olson_doc, 'p_q': lambda: sticky('?', PINK, 12, 220), 'n_lsd': lambda: sticky('LSD', YELLOW, 1, 70),
    'n_coffee': lambda: sticky("DON'T DRINK THE COFFEE", PINK, 2, 36), 'n_20k': lambda: sticky('20,000 DOCS FOUND', GREEN, 3, 44),
    'n_1973': lambda: sticky('ALL ENDED IN 1973?', BLUE, 4, 42),
}


def build_all(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    for k, fn in BOARD_ITEMS.items():
        fn().save(os.path.join(out_dir, k + '.png'))
    hearing().save(os.path.join(out_dir, 'crt.png'))
    file_label().save(os.path.join(out_dir, 'filelabel.png'))
    fin_label().save(os.path.join(out_dir, 'finlabel.png'))
    bottle_label().save(os.path.join(out_dir, 'bottlelabel.png'))
    clock_face().save(os.path.join(out_dir, 'clockface.png'))
    phone_feed(title='Mysteries', posts=['mkultra is REAL and documented', 'they dosed people in bars??', 'the files were burned in 73',
                                         'but 20,000 pages survived', 'why does my coffee taste weird', 'the senate hearings are online'
                                         ]).save(os.path.join(out_dir, 'post.png'))


if __name__ == '__main__':
    build_all(os.path.join(HERE, 'build', 'tex'))
    print('ok')
