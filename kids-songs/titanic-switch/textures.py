"""Textures for The Titanic Switch, drawn with Pillow: the evidence-board papers (the two sisters, 'Olympic to blame',
the 1998 book, the insurance sheet, the date, sticky notes), the yard-number boards for the shipyard, the '401' stamped on
the propeller, the CRT sonar of the wreck and the phone feed."""
import paths  # noqa: F401  (../conspiracy-kit on sys.path)
import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from kit_tex import (F, paper, sticky, header_card, clipping, typed_doc, framed, gradient, scanlines, phone_feed, sepia,
                     circle_mark, YELLOW, PINK, GREEN, BLUE)

HERE = os.path.dirname(os.path.abspath(__file__))


def liner_silhouette(d, x0, y0, L, col):
    """A four-funnel liner seen side-on, bow to the left, waterline at y0."""
    hh = L * 0.085
    d.polygon([(x0, y0 - hh), (x0 + L, y0 - hh * 1.05), (x0 + L * 0.97, y0), (x0 + L * 0.03, y0)], fill=col)
    d.rectangle([x0 + L * 0.16, y0 - hh * 1.55, x0 + L * 0.86, y0 - hh], fill=col)
    for k in range(4):
        fx = x0 + L * (0.32 + 0.12 * k)
        d.polygon([(fx, y0 - hh * 1.5), (fx + L * 0.045, y0 - hh * 1.5), (fx + L * 0.06, y0 - hh * 3.0), (fx + L * 0.015, y0 - hh * 3.0)], fill=col)
    d.line([(x0 + L * 0.12, y0 - hh), (x0 + L * 0.15, y0 - hh * 4.2)], fill=col, width=3)
    d.line([(x0 + L * 0.90, y0 - hh), (x0 + L * 0.87, y0 - hh * 4.0)], fill=col, width=3)


def ships_photo():
    w, h = 560, 360
    im = gradient(w, h, (190, 196, 200), (150, 156, 160))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 250, w, h], fill=(120, 126, 130))
    liner_silhouette(d, 30, 210, 250, (35, 35, 38))
    liner_silhouette(d, 285, 265, 250, (35, 35, 38))
    return framed(sepia(im, 0.75), 'OLYMPIC  &  TITANIC', ('type', 28))


def gash_photo():
    """The Olympic's stern quarter after the Hawke hit her: a dark hull with a torn hole, the sea below."""
    w, h = 480, 260
    im = gradient(w, h, (200, 200, 196), (170, 170, 166))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 200, w, h], fill=(120, 122, 124))
    d.polygon([(0, 40), (w, 70), (w, 205), (0, 205)], fill=(40, 40, 42))
    d.rectangle([0, 30, w, 48], fill=(225, 222, 214))
    d.polygon([(250, 120), (300, 104), (330, 150), (305, 200), (262, 196), (240, 160)], fill=(8, 8, 8))
    for k in range(9):
        d.ellipse([30 + 48 * k, 70, 40 + 48 * k, 80], fill=(200, 196, 180))
    return sepia(im, 0.85)


def blame_clip():
    return clipping('The Evening Circuit', 'Olympic to blame', 6, 560, 680, 11, date='DECEMBER 1911', photo=gash_photo())


def book_cover():
    w, h = 400, 600
    im = gradient(w, h, (18, 26, 48), (6, 10, 22))
    d = ImageDraw.Draw(im)
    g = np.random.default_rng(4)
    for k in range(120):
        x, y = g.uniform(0, w), g.uniform(0, 260)
        d.point((x, y), fill=(200, 210, 230))
    d.rectangle([0, 420, w, h], fill=(10, 20, 34))
    liner_silhouette(d, 40, 430, 320, (8, 8, 10))
    for k in range(40):
        x = 60 + k * 7.5
        d.point((x, 412), fill=(255, 220, 140))
    d.text((w / 2, 82), 'DID TITANIC', font=F('anton', 52), fill=(235, 225, 200), anchor='mm')
    d.text((w / 2, 146), 'REALLY SINK?', font=F('anton', 52), fill=(220, 60, 50), anchor='mm')
    d.text((w / 2, 560), 'THE SWITCH THEORY', font=F('serifb', 26), fill=(200, 190, 170), anchor='mm')
    d.ellipse([290, 210, 380, 300], fill=(220, 190, 60))
    d.text((335, 255), '1998', font=F('anton', 30), fill=(30, 20, 10), anchor='mm')
    out = Image.new('RGB', (w + 16, h + 16), (230, 228, 220))
    out.paste(im, (8, 8))
    return out


def insure_doc():
    im = typed_doc('MARINE INSURANCE', ['VESSEL: TITANIC  (YARD No. 401)', 'COST TO BUILD:  £1,500,000', 'INSURED FOR:    £1,000,000', '',
                                        'Balance carried by the White Star Line.'], 560, 560, 9, mark=(22, 168, 548, 224),
                    stamp='UNDER-INSURED')
    return im


def date_card():
    im = paper(440, 300, (246, 244, 236), 5, 0.3)
    d = ImageDraw.Draw(im)
    d.text((220, 95), 'APR 15', font=F('anton', 96), fill=(30, 30, 30), anchor='mm')
    d.text((220, 205), '1912', font=F('anton', 80), fill=(190, 20, 20), anchor='mm')
    return im


def yard_board(num):
    """A painted board hung on the gantry: 'YARD No. 400' / '401'."""
    im = paper(520, 300, (238, 236, 228), 2 + int(num), 0.5)
    d = ImageDraw.Draw(im)
    d.rectangle([8, 8, 511, 291], outline=(30, 30, 30), width=8)
    d.text((260, 78), 'YARD No.', font=F('anton', 56), fill=(30, 30, 30), anchor='mm')
    d.text((260, 196), num, font=F('anton', 150), fill=(30, 30, 30) if num == '400' else (180, 20, 20), anchor='mm')
    return im


def blade_401(n=512):
    """'401' stamped into bronze, RGBA (only the stamp is opaque)."""
    im = Image.new('RGBA', (n, n // 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    f = F('anton', 200)
    d.text((n / 2 - 5, n / 4 - 5), '401', font=f, fill=(225, 190, 120, 255), anchor='mm')
    d.text((n / 2, n / 4), '401', font=f, fill=(48, 30, 12, 255), anchor='mm')
    return im


def sonar(w=640, h=480):
    a = np.zeros((h, w, 3)); a[:] = (6, 10, 14)
    g = np.random.default_rng(2)
    yy, xx = np.mgrid[0:h, 0:w]
    a[..., 0] += 10 * g.random((h, w)); a[..., 1] += 28 * g.random((h, w)); a[..., 2] += 34 * g.random((h, w))
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    # the two halves of the wreck, 600 m apart, as bright sonar returns
    d.polygon([(130, 250), (300, 230), (310, 262), (140, 280)], fill=(120, 230, 255))
    d.polygon([(420, 300), (520, 290), (515, 322), (425, 330)], fill=(90, 200, 240))
    for k in range(60):
        x, y = g.uniform(300, 430), g.uniform(250, 320)
        d.point((x, y), fill=(100, 210, 240))
    d.text((24, 20), 'SONAR - 3,800 m', font=F('monob', 28), fill=(120, 220, 250))
    d.text((24, 430), 'BOW', font=F('monob', 24), fill=(120, 220, 250))
    d.text((440, 430), 'STERN', font=F('monob', 24), fill=(120, 220, 250))
    return scanlines(im.filter(ImageFilter.GaussianBlur(0.8)), 0.75)


BOARD_ITEMS = {
    'p_header': lambda: header_card('THE TITANIC SWITCH'), 'p_ships': ships_photo, 'p_blame': blame_clip, 'p_book': book_cover,
    'p_insure': insure_doc, 'p_date': date_card, 'p_q': lambda: sticky('?', PINK, 12, 220),
    'n_sink': lambda: sticky('SUNK ON PURPOSE?', YELLOW, 1, 46), 'n_money': lambda: sticky('FOR THE INSURANCE?', GREEN, 2, 42),
    'n_401': lambda: sticky('401 = TITANIC', BLUE, 3, 50), 'n_1500': lambda: sticky('1,500+ DEAD', PINK, 4, 52),
    'n_ice': lambda: sticky('ICEBERG?', YELLOW, 5, 56),
}


def build_all(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    for k, fn in BOARD_ITEMS.items():
        fn().save(os.path.join(out_dir, k + '.png'))
    sonar().save(os.path.join(out_dir, 'crt.png'))
    yard_board('400').save(os.path.join(out_dir, 'yard400.png'))
    yard_board('401').save(os.path.join(out_dir, 'yard401.png'))
    blade_401().save(os.path.join(out_dir, 'blade401.png'))
    phone_feed(title='Mysteries', posts=['the olympic switch theory is wild', 'wait the insurance didnt even cover it??',
                                         '401 on the propeller. case closed', 'my grandpa believed this lol',
                                         'the olympic sailed till 1935', 'iceberg right ahead']).save(os.path.join(out_dir, 'post.png'))


if __name__ == '__main__':
    build_all(os.path.join(HERE, 'build', 'tex'))
    print('ok')
