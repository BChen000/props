"""Textures for The Bermuda Triangle, drawn with Pillow: the evidence-board papers (the triangle map, the Coast Guard note,
'6 planes, 27 men', Flight 19 in formation, the date, a shipping-lanes card), the compass face, the CRT radar and the phone feed."""
import paths  # noqa: F401  (../conspiracy-kit on sys.path)
import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from kit_tex import (F, paper, wrap_text, circle_mark, sticky, header_card, clipping, typed_doc, framed, gradient, scanlines,
                     phone_feed, sepia, YELLOW, PINK, GREEN, BLUE)

HERE = os.path.dirname(os.path.abspath(__file__))


def tri_map():
    im = paper(600, 520, (226, 232, 236), 2, 0.4)
    d = ImageDraw.Draw(im)
    d.polygon([(0, 0), (150, 0), (150, 110), (120, 200), (140, 290), (175, 330), (150, 360), (110, 330), (80, 230), (0, 200)], fill=(214, 200, 168), outline=(90, 75, 55))
    d.polygon([(160, 420), (300, 405), (330, 430), (200, 445)], fill=(214, 200, 168), outline=(90, 75, 55))
    d.polygon([(390, 445), (455, 440), (460, 458), (395, 462)], fill=(214, 200, 168), outline=(90, 75, 55))
    pts = {'MIAMI': (150, 320), 'BERMUDA': (470, 120), 'PUERTO RICO': (425, 452)}
    d.polygon([pts['MIAMI'], pts['BERMUDA'], pts['PUERTO RICO']], outline=(200, 20, 20))
    d.line([pts['MIAMI'], pts['BERMUDA'], pts['PUERTO RICO'], pts['MIAMI']], fill=(200, 20, 20), width=6)
    for nm, (x, y) in pts.items():
        d.ellipse([x - 8, y - 8, x + 8, y + 8], fill=(200, 20, 20))
        d.text((x + (10 if x < 400 else -10), y - 22), nm, font=F('marker', 26), fill=(30, 40, 90), anchor='lm' if x < 400 else 'rm')
    d.text((300, 500), 'NO TRACE', font=F('anton', 36), fill=(40, 40, 40), anchor='mm')
    return im


def cg_note():
    return typed_doc('U.S. COAST GUARD  FAQ', ['The Coast Guard does not recognize the existence of the so-called',
                                               'Bermuda Triangle as a geographic area of specific hazard to ships or planes.',
                                               None, 'No extraordinary factors have ever been identified.'],
                     560, 600, 8, mark=(30, 90, 540, 190))


def count_card():
    im = paper(480, 340, (246, 244, 236), 4, 0.3)
    d = ImageDraw.Draw(im)
    d.text((240, 100), '6 PLANES', font=F('anton', 86), fill=(30, 30, 30), anchor='mm')
    d.text((240, 230), '27 MEN', font=F('anton', 86), fill=(190, 20, 20), anchor='mm')
    return im


def f19_photo():
    w, h = 520, 360
    im = gradient(w, h, (150, 165, 180), (200, 205, 210))
    d = ImageDraw.Draw(im)
    for k, (x, y) in enumerate(((260, 150), (200, 185), (320, 185), (140, 220), (380, 220))):
        d.polygon([(x - 50, y), (x + 50, y), (x + 50, y + 6), (x - 50, y + 6)], fill=(40, 45, 55))
        d.polygon([(x - 6, y - 25), (x + 6, y - 25), (x + 5, y + 30), (x - 5, y + 30)], fill=(40, 45, 55))
        d.polygon([(x - 16, y + 24), (x + 16, y + 24), (x + 16, y + 29), (x - 16, y + 29)], fill=(40, 45, 55))
    return framed(sepia(im, 0.5), 'FLIGHT 19', ('type', 28))


def date_card():
    im = paper(440, 300, (246, 244, 236), 5, 0.3)
    d = ImageDraw.Draw(im)
    d.text((220, 95), 'DEC 5', font=F('anton', 96), fill=(30, 30, 30), anchor='mm')
    d.text((220, 205), '1945', font=F('anton', 80), fill=(190, 20, 20), anchor='mm')
    return im


def ships_card():
    im = paper(460, 320, (240, 244, 246), 7, 0.3)
    d = ImageDraw.Draw(im)
    g = np.random.default_rng(3)
    for k in range(40):
        x, y = g.uniform(30, 430), g.uniform(40, 240)
        d.polygon([(x, y), (x + 16, y + 4), (x, y + 8)], fill=(40, 60, 120))
    d.text((230, 285), 'BUSIEST SEAS ON EARTH', font=F('anton', 32), fill=(30, 30, 30), anchor='mm')
    return im


def compass_face(n=512):
    im = Image.new('RGB', (n, n), (235, 228, 205))
    d = ImageDraw.Draw(im)
    c = n / 2
    d.ellipse([10, 10, n - 10, n - 10], outline=(40, 30, 20), width=10)
    for k in range(72):
        a = 2 * math.pi * k / 72
        r0 = c - 30 if k % 9 == 0 else c - 22
        d.line([(c + r0 * math.sin(a), c - r0 * math.cos(a)), (c + (c - 14) * math.sin(a), c - (c - 14) * math.cos(a))], fill=(40, 30, 20), width=4 if k % 9 == 0 else 2)
    for lab, a in (('N', 0), ('E', 90), ('S', 180), ('W', 270)):
        r = c - 70
        d.text((c + r * math.sin(math.radians(a)), c - r * math.cos(math.radians(a))), lab, font=F('serifb', 60), fill=(150, 20, 20) if lab == 'N' else (40, 30, 20), anchor='mm')
    return im


def radar(w=640, h=480):
    a = np.zeros((h, w, 3)); a[:] = (4, 12, 6)
    im = Image.fromarray(a.astype(np.uint8))
    d = ImageDraw.Draw(im)
    cx, cy = 320, 260
    for r in (60, 120, 180):
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(40, 140, 70), width=2)
    for k in range(5):
        x, y = cx - 60 + 22 * k, cy - 40 - 6 * k
        d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=(150, 255, 160))
    d.text((24, 20), 'FLIGHT 19 - LAST CONTACT', font=F('monob', 28), fill=(110, 240, 150))
    return scanlines(im, 0.75)


BOARD_ITEMS = {
    'p_header': lambda: header_card('BERMUDA TRIANGLE'), 'p_cg': cg_note, 'p_map': tri_map, 'p_count': count_card,
    'p_date': date_card, 'p_f19': f19_photo, 'p_ships': ships_card, 'p_q': lambda: sticky('?', PINK, 12, 220),
    'p_fuel': lambda: sticky('OUT OF FUEL?', BLUE, 7, 54),
    'n_alien': lambda: sticky('ALIENS?', YELLOW, 1, 60), 'n_atl': lambda: sticky('ATLANTIS?', GREEN, 2, 56),
    'n_vortex': lambda: sticky('MAGNETIC VORTEX?', PINK, 3, 44), 'n_gas': lambda: sticky('FLYING GAS TANK', YELLOW, 4, 46),
    'n_27': lambda: sticky('27 MEN', BLUE, 5, 64),
}


def build_all(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    for k, fn in BOARD_ITEMS.items():
        fn().save(os.path.join(out_dir, k + '.png'))
    radar().save(os.path.join(out_dir, 'crt.png'))
    compass_face().save(os.path.join(out_dir, 'compassface.png'))
    phone_feed(title='Mysteries', posts=['flight 19 still gets me', 'the RESCUE plane vanished too??', 'compasses failed... creepy',
                                         'its just a busy ocean lol', 'the coast guard doesnt even recognize it',
                                         'atlantis is down there trust']).save(os.path.join(out_dir, 'post.png'))


if __name__ == '__main__':
    build_all(os.path.join(HERE, 'build', 'tex'))
    print('ok')
