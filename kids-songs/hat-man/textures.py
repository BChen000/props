"""Textures for The Hat Man, drawn with Pillow: the evidence-board papers (a sketch of the figure, a witness note, a world
map of sightings, the 8% clipping under an invented masthead, the names card, a 3:33 clock photo), the CRT hypnogram,
the phone feed and the bedside clock face."""
import paths  # noqa: F401  (../conspiracy-kit on sys.path)
import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from kit_tex import (F, paper, wrap_text, circle_mark, sticky, header_card, clipping, framed, gradient, scanlines, phone_feed,
                     YELLOW, PINK, GREEN, BLUE)

HERE = os.path.dirname(os.path.abspath(__file__))


def clock_digits(w=420, h=200, text='3:33'):
    im = Image.new('RGB', (w, h), (6, 4, 4))
    glow = Image.new('RGB', (w, h), (0, 0, 0))
    d = ImageDraw.Draw(glow)
    d.text((w / 2, h / 2), text, font=F('anton', int(h * 0.78)), fill=(255, 40, 20), anchor='mm')
    im = Image.fromarray(np.clip(np.asarray(im).astype(float) + np.asarray(glow.filter(ImageFilter.GaussianBlur(9))) * 0.8
                                 + np.asarray(glow), 0, 255).astype(np.uint8))
    ImageDraw.Draw(im).text((w - 28, h - 26), 'AM', font=F('sansb', 22), fill=(200, 30, 20), anchor='mm')
    return im


def clock_photo():
    ph = gradient(440, 330, (14, 12, 18), (4, 4, 6))
    d = ImageDraw.Draw(ph)
    d.rounded_rectangle([90, 120, 350, 250], 18, fill=(20, 18, 20))
    ph.paste(clock_digits(220, 100), (110, 135))
    d.rectangle([0, 270, 440, 330], fill=(22, 16, 12))
    return framed(ph, 'every night', ('marker', 30), (190, 20, 20))


def sketch():
    """A graphite sketch of a tall figure in a wide-brimmed hat standing in a doorway."""
    im = paper(520, 700, (238, 234, 222), 3, 0.4)
    d = ImageDraw.Draw(im)
    r = np.random.default_rng(3)
    for k in range(4):
        j = r.normal(0, 2, 4)
        d.line([(110 + j[0], 650), (110 + j[1], 120), (410 + j[2], 120), (410 + j[3], 650)], fill=(70, 70, 70), width=3)
    sil = [(205, 640), (215, 380), (200, 300), (230, 250), (290, 250), (320, 300), (305, 380), (315, 640)]
    d.polygon(sil, fill=(45, 45, 48))
    d.ellipse([228, 178, 292, 262], fill=(45, 45, 48))
    d.ellipse([168, 182, 352, 214], fill=(30, 30, 32))
    d.rectangle([222, 130, 298, 198], fill=(30, 30, 32))
    for k in range(260):
        x = r.uniform(120, 400); y = r.uniform(130, 640)
        d.line([(x, y), (x + 14, y - 22)], fill=(150, 150, 150), width=1)
    d.text((260, 50), 'HE WAS HERE AGAIN', font=F('marker', 40), fill=(170, 20, 20), anchor='mm')
    return im


def witness_note():
    im = paper(520, 420, (244, 242, 232), 8, 0.3)
    d = ImageDraw.Draw(im)
    for y in range(60, 420, 34):
        d.line([(20, y), (500, y)], fill=(150, 180, 220), width=2)
    d.line([(60, 0), (60, 420)], fill=(230, 120, 120), width=2)
    y = 34
    for ln in ("I woke up and couldn't move.", 'Not even a finger.', 'He was in the corner.', 'The hat. No face.', 'Then he was gone.'):
        d.text((74, y), ln, font=F('marker', 30), fill=(30, 40, 90)); y += 68
    return im


def names_card():
    im = paper(560, 430, (246, 244, 236), 9, 0.3)
    d = ImageDraw.Draw(im)
    d.text((280, 44), 'SAME THING, DIFFERENT NAMES', font=F('type', 28), fill=(25, 25, 25), anchor='mm')
    d.line([(40, 72), (520, 72)], fill=(60, 60, 60), width=2)
    y = 100
    for place, nm in (('NEWFOUNDLAND', '"THE OLD HAG"'), ('JAPAN', 'KANASHIBARI'), ('ONLINE', 'THE HAT MAN')):
        d.text((44, y), place, font=F('type', 26), fill=(60, 60, 60))
        d.text((44, y + 30), nm, font=F('anton', 44), fill=(20, 20, 20)); y += 108
    circle_mark(d, (30, 334, 300, 410), seed=12, w=6)
    return im


def stat_clip():
    return clipping('The Night Ledger', 'Sleep paralysis: nearly 8% of us', 9, 560, 640, 5, circle=(170, 176, 290, 242),
                    date='Health & Science')


def hypnogram(w=1920, h=480, small=False):
    """Sleep stages over a night (green phosphor), with the REM stretches marked as 'body paralyzed'. The last REM
    stretch wakes up early: AWAKE + PARALYZED."""
    im = Image.new('RGB', (w, h), (4, 14, 8))
    d = ImageDraw.Draw(im)
    left, right, top, bot = 150, w - 30, 60, h - 70
    rows = ['AWAKE', 'REM', 'LIGHT', 'DEEP']
    ys = [top + (bot - top) * k / 3 for k in range(4)]
    for k, nm in enumerate(rows):
        d.line([(left, ys[k]), (right, ys[k])], fill=(20, 60, 30), width=2)
        d.text((left - 14, ys[k]), nm, font=F('monob', 26), fill=(80, 220, 120), anchor='rm')
    hours = ['11 PM', '12', '1', '2', '3', '4', '5', '6', '7 AM']
    for k, hh in enumerate(hours):
        x = left + (right - left) * k / 8
        d.line([(x, bot), (x, bot + 10)], fill=(60, 160, 90), width=2)
        d.text((x, bot + 32), hh, font=F('mono', 24), fill=(70, 190, 100), anchor='mm')
    seq = [(0, 0.03), (2, 0.06), (3, 0.14), (2, 0.18), (1, 0.21), (2, 0.27), (3, 0.34), (2, 0.40), (1, 0.45), (2, 0.52), (3, 0.57),
           (2, 0.63), (1, 0.70), (2, 0.76), (1, 0.84), (0, 0.85), (0, 0.90), (1, 0.93), (2, 0.97), (0, 1.0)]
    xx = lambda u: left + (right - left) * u
    pts, u0 = [(xx(0), ys[0])], 0.0
    for st, u in seq:                          # stage st from u0 to u
        if st == 1:
            d.rectangle([xx(u0), top - 30, xx(u), bot], fill=(40, 10, 10))
        pts += [(xx(u0), ys[st]), (xx(u), ys[st])]
        u0 = u
    d.rectangle([xx(0.84), top - 30, xx(0.86), bot], fill=(90, 14, 14))
    d.line(pts, fill=(110, 255, 150), width=5)
    d.text((xx(0.215), top - 14), 'BODY PARALYZED', font=F('monob', 22 if not small else 18), fill=(255, 90, 80), anchor='mm')
    if not small:
        d.text((xx(0.455), top - 14), 'BODY PARALYZED', font=F('monob', 22), fill=(255, 90, 80), anchor='mm')
    if small:
        return im
    d.rectangle([right - 330, top - 52, right, top - 8], fill=(120, 10, 10))
    d.text((right - 165, top - 30), '! AWAKE + PARALYZED', font=F('monob', 26), fill=(255, 230, 230), anchor='mm')
    return scanlines(im, 0.75)


def world_map():
    W_, H_ = 640, 380
    im = paper(W_ + 40, H_ + 70, (236, 232, 214), 4, 0.4)
    d = ImageDraw.Draw(im)
    P = lambda lon, lat: (20 + (lon + 180) / 360 * W_, 20 + (85 - lat) / 145 * H_)
    lands = [
        [(-165, 65), (-140, 70), (-95, 72), (-75, 62), (-60, 50), (-80, 25), (-97, 17), (-105, 22), (-118, 33), (-125, 48), (-140, 60), (-165, 60)],
        [(-50, 82), (-20, 78), (-30, 62), (-45, 60), (-55, 72)],
        [(-80, 10), (-60, 8), (-35, -7), (-40, -22), (-57, -38), (-70, -55), (-75, -40), (-70, -18), (-81, -5)],
        [(-10, 36), (-10, 44), (-5, 48), (5, 58), (20, 70), (40, 68), (45, 45), (30, 40), (20, 36), (10, 38)],
        [(-17, 15), (-5, 35), (10, 37), (32, 31), (43, 12), (51, 11), (40, -15), (32, -28), (20, -35), (12, -15), (8, 4), (-8, 5)],
        [(40, 68), (70, 75), (110, 77), (140, 72), (170, 68), (160, 58), (140, 50), (128, 38), (122, 30), (110, 20), (105, 10),
         (100, 2), (92, 22), (80, 8), (72, 20), (60, 25), (48, 30), (35, 35), (45, 45)],
        [(130, 31), (135, 34), (141, 38), (142, 45), (140, 41), (133, 33)],
        [(114, -22), (130, -12), (142, -11), (153, -27), (146, -39), (135, -35), (115, -34)],
        [(-6, 50), (2, 51), (0, 56), (-5, 58), (-5, 54)],
        [(-59, 47.5), (-53, 47), (-55, 51.5), (-57, 50)],
    ]
    for poly in lands:
        d.polygon([P(*p) for p in poly], fill=(206, 190, 154), outline=(90, 75, 55))
    r = np.random.default_rng(6)
    spots = [(-56, 49), (139, 36), (-74, 41), (-118, 34), (-0.1, 51.5), (2, 48), (13, 52), (-46, -23), (151, -34), (77, 28),
             (-99, 19), (31, 30), (18, 59), (-79, 44), (126, 37), (100, 14), (-58, -34), (28, -26), (-122, 47), (37, 55)]
    for lon, lat in spots:
        x, y = P(lon, lat)
        d.ellipse([x - 6, y - 6, x + 6, y + 6], fill=(200, 20, 20), outline=(90, 10, 10))
    for (lon, lat), lab in (((-56, 49), 'OLD HAG'), ((139, 36), 'KANASHIBARI')):
        x, y = P(lon, lat)
        circle_mark(d, (x - 26, y - 22, x + 26, y + 22), seed=int(lon) % 7, w=5)
        d.text((x + (-70 if lon > 0 else 40), y + 42), lab, font=F('marker', 26), fill=(170, 20, 20), anchor='mm')
    d.text(((W_ + 40) / 2, H_ + 45), 'SIGHTINGS', font=F('anton', 40), fill=(40, 40, 40), anchor='mm')
    return im


BOARD_ITEMS = {
    'p_header': lambda: header_card('THE HAT MAN'), 'p_clock': clock_photo, 'p_sketch': sketch, 'p_names': names_card,
    'p_stat': stat_clip, 'p_rem': lambda: framed(hypnogram(960, 360, small=True), 'REM', ('type', 34)), 'p_map': world_map,
    'p_hand': witness_note, 'p_q': lambda: sticky('?', PINK, 12, 220),
    'n_333': lambda: sticky('3:33 AM', YELLOW, 1, 56), 'n_move': lambda: sticky("CAN'T MOVE", PINK, 2, 50),
    'n_same': lambda: sticky('SAME MAN??', GREEN, 3, 52), 'n_hat': lambda: sticky('WHY A HAT?', YELLOW, 4, 52),
    'n_eyes': lambda: sticky('ONLY EYES MOVE', BLUE, 5, 44),
}


def night_sky(w=640, h=400):
    """What the window shows: a deep blue night with a bright moon, thin clouds and a few stars."""
    im = gradient(w, h, (10, 18, 46), (30, 44, 80))
    a = np.asarray(im).astype(float)
    yy, xx = np.mgrid[0:h, 0:w]
    rr = np.sqrt((xx - w * 0.62) ** 2 + (yy - h * 0.30) ** 2)
    a += np.exp(-(rr / 130.0) ** 2)[..., None] * np.array([90, 110, 160])
    a[rr < 34] = (235, 238, 245)
    g = np.random.default_rng(2)
    for _ in range(70):
        x, y = g.integers(0, w), g.integers(0, int(h * 0.7))
        a[y, x] = 200
    cl = np.asarray(Image.fromarray((g.random((h // 20, w // 20)) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)).astype(float) / 255
    a = a * (1 - 0.35 * cl[..., None] * (yy[..., None] / h))
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))


def build_all(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    for k, fn in BOARD_ITEMS.items():
        fn().save(os.path.join(out_dir, k + '.png'))
    hypnogram().save(os.path.join(out_dir, 'crt.png'))
    phone_feed(title='Sleep forum', posts=['anyone else wake up and see a man in a hat??', "couldn't move for like a minute",
                                          'tall, dark, a hat. every time', 'it happened to me at 3am too',
                                          'is this sleep paralysis?', 'he was in the corner. no face.',
                                          'my grandma called it the old hag', 'why is it always a hat',
                                          'I just keep my eyes shut now', 'same here. same man.']).save(os.path.join(out_dir, 'post.png'))
    clock_digits().save(os.path.join(out_dir, 'clockface.png'))
    night_sky().save(os.path.join(out_dir, 'nightsky.png'))


if __name__ == '__main__':
    build_all(os.path.join(HERE, 'build', 'tex'))
    print('ok')
