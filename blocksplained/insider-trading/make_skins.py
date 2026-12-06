"""Draws the two made-up politicians of "Insider Trading in Minecraft" as 64x64 Minecraft skins, pixel by pixel (no real people):
  Senator Goldblock: white hair round a bald crown, bushy white brows and mustache, navy suit, white shirt, red tie, gold pin.
  his golf buddy: slicked grey hair, black shades, grey mustache, salmon polo with an open collar, a fat gold chain, a gold watch,
  khaki trousers and white golf shoes.
  python make_skins.py      -> tex/senator.png, tex/buddy.png (and out/skins_preview.png, both fronts at 8x)"""
import os, random
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get('SKIN_OUT', os.path.join(HERE, 'tex'))


def mk(): return Image.new('RGBA', (64, 64), (0, 0, 0, 0))
def jit(c, r, a=6):
    v = r.randint(-a, a); return tuple(max(0, min(255, x + v)) for x in c[:3]) + (255,)
def px(im, x, y, c): im.putpixel((x, y), c + (255,) if len(c) == 3 else c)
def faces(ox, oy, w, h, d):
    return {'top': (ox + d, oy, w, d), 'bottom': (ox + d + w, oy, w, d), 'right': (ox, oy + d, d, h),
            'front': (ox + d, oy + d, w, h), 'left': (ox + d + w, oy + d, d, h), 'back': (ox + 2 * d + w, oy + d, w, h)}
def fill(im, part, c, r, a=5, which=None):
    for n, (x, y, w, h) in faces(*part).items():
        if which and n not in which: continue
        for i in range(w):
            for j in range(h): px(im, x + i, y + j, jit(c, r, a))
def paint(im, part, face, fn):
    x, y, w, h = faces(*part)[face]
    for i in range(w):
        for j in range(h):
            c = fn(i, j, w, h)
            if c: px(im, x + i, y + j, c)

HEAD, BODY = (0, 0, 8, 8, 8), (16, 16, 8, 12, 4)
RARM, LARM, RLEG, LLEG = (40, 16, 4, 12, 4), (32, 48, 4, 12, 4), (0, 16, 4, 12, 4), (16, 48, 4, 12, 4)
HAT = (32, 0, 8, 8, 8)
SIDES = ('front', 'back', 'left', 'right')


def arms(im, r, sleeve, cuff, skin, watch=None):
    for part in (RARM, LARM):
        fill(im, part, sleeve, r, 5)
        for f in SIDES:
            paint(im, part, f, lambda i, j, w, h: jit(skin, r, 4) if j >= 9 else (jit(cuff, r, 3) if j == 8 else None))
        fill(im, part, skin, r, 4, which=('bottom',))
    if watch:
        for f in SIDES: paint(im, LARM, f, lambda i, j, w, h: jit(watch, r, 10) if j == 9 else None)


def legs(im, r, trouser, shoe):
    for part in (RLEG, LLEG):
        fill(im, part, trouser, r, 5)
        for f in SIDES: paint(im, part, f, lambda i, j, w, h: jit(shoe, r, 4) if j >= 10 else None)
        fill(im, part, shoe, r, 4, which=('bottom',))


def senator():
    r = random.Random(7); im = mk()
    SK, SKD, SKR = (236, 196, 170), (214, 168, 140), (232, 160, 150)
    HAIR, HAIRD = (240, 240, 236), (205, 205, 200)
    NAVY, NAVYD, SHIRT, TIE, TIED, GOLD = (32, 42, 78), (22, 30, 58), (240, 240, 240), (178, 24, 30), (130, 14, 20), (230, 186, 60)
    fill(im, HEAD, SK, r, 4)
    # bald crown with white hair round the sides and back
    paint(im, HEAD, 'top', lambda i, j, w, h: jit(HAIR, r, 6) if (i in (0, 7) or j == 7) else jit(SK, r, 4))
    for f in ('left', 'right', 'back'):
        paint(im, HEAD, f, lambda i, j, w, h: jit(HAIR if (i + j) % 4 else HAIRD, r, 5) if j <= 5 and not (f != 'back' and j == 5 and i < 3) else None)
    def front(i, j, w, h):
        if j == 0: return jit(SK, r, 3)
        if j == 1 and i in (0, 7): return jit(HAIR, r, 5)
        if j == 2 and i in (0, 1, 2, 5, 6, 7): return jit(HAIR, r, 4)                     # bushy brows
        if j == 3 and i in (1, 6): return (255, 255, 255, 255)
        if j == 3 and i in (2, 5): return (40, 60, 110, 255)                               # pale blue eyes
        if j == 4 and i in (3, 4): return jit(SKD, r, 3)                                   # nose
        if j == 4 and i in (0, 7): return jit(SKR, r, 3)                                   # rosy cheeks
        if j == 5 and 1 <= i <= 6: return jit(HAIR if i in (2, 3, 4, 5) else HAIRD, r, 4)  # walrus mustache
        if j == 6 and i in (1, 6): return jit(HAIRD, r, 4)
        if j == 6 and i in (3, 4): return (150, 80, 75, 255)
        if j == 7 and i in (2, 3, 4, 5): return jit(SKD, r, 3)                             # jowls
        return None
    paint(im, HEAD, 'front', front)
    # suit: navy jacket, white shirt in a V, red tie, gold pin on the lapel
    fill(im, BODY, NAVY, r, 5)
    def suit(i, j, w, h):
        v = j <= 5 and 3 - j // 2 <= i <= 4 + j // 2
        if i in (3, 4) and j <= 7: return jit(TIE if j < 7 else TIED, r, 6)
        if v: return jit(SHIRT, r, 4)
        if (i, j) == (1, 3): return GOLD + (255,)
        if i in (2, 5) and j == 6: return jit(NAVYD, r, 3)
        if j == 10 and i in (3, 4): return (20, 20, 24, 255)                               # belt
        return None
    paint(im, BODY, 'front', suit)
    arms(im, r, NAVY, SHIRT, SK)
    legs(im, r, NAVY, (25, 22, 22))
    return im


def buddy():
    r = random.Random(11); im = mk()
    SK, SKD = (214, 158, 118), (188, 132, 96)
    HAIR, HAIRD = (176, 176, 172), (140, 140, 136)
    POLO, POLOD, GOLD, GOLDD, KHAKI = (236, 138, 142), (206, 110, 116), (250, 206, 60), (200, 150, 30), (196, 178, 130)
    fill(im, HEAD, SK, r, 4)
    paint(im, HEAD, 'top', lambda i, j, w, h: jit(HAIR if (i + j) % 3 else HAIRD, r, 4))
    for f in ('left', 'right', 'back'):
        paint(im, HEAD, f, lambda i, j, w, h: jit(HAIR if (i + j) % 3 else HAIRD, r, 4) if j <= (6 if f == 'back' else 2) else None)
    def front(i, j, w, h):
        if j == 0: return jit(HAIR, r, 4)
        if j == 1 and i in (0, 1, 6, 7): return jit(HAIRD, r, 3)
        if j == 2 and i in (1, 2, 5, 6): return (200, 200, 196, 255)                       # grey brows
        if j == 3: return (14, 14, 18, 255) if i not in (0, 7) else (30, 30, 34, 255)       # shades
        if j == 4 and i in (1, 2, 5, 6): return (14, 14, 18, 255)
        if j == 4 and i in (2, 5): return (70, 70, 80, 255)                                 # glint
        if j == 5 and i in (3, 4): return jit(SKD, r, 3)
        if j == 6 and 2 <= i <= 5: return jit(HAIR, r, 4)                                   # mustache
        if j == 7 and i in (3, 4): return (140, 70, 60, 255)
        return None
    paint(im, HEAD, 'front', front)
    for f in ('left', 'right'):                                                               # the shades' arms
        paint(im, HEAD, f, lambda i, j, w, h: (14, 14, 18, 255) if j == 3 and (i >= 4 if f == 'right' else i <= 3) else None)
    fill(im, BODY, POLO, r, 5)
    def polo(i, j, w, h):
        if j == 0 and i in (2, 5): return (250, 245, 245, 255)                             # collar
        if j <= 3 and 3 <= i <= 4: return jit(SK, r, 3)                                     # open neck
        if j == 4 and 2 <= i <= 5: return GOLD + (255,)                                    # the chain
        if j == 3 and i in (2, 5): return GOLD + (255,)
        if j == 5 and i in (3, 4): return GOLDD + (255,)
        if j == 6 and i in (3, 4): return GOLD + (255,)                                    # the pendant
        if j == 10: return (90, 60, 40, 255)                                               # belt
        return None
    paint(im, BODY, 'front', polo)
    paint(im, BODY, 'back', lambda i, j, w, h: GOLD + (255,) if j == 0 and 2 <= i <= 5 else None)
    arms(im, r, POLO, POLOD, SK, watch=GOLD)
    for part in (RARM, LARM):                                                                # short sleeves: arms bare below the sleeve
        for f in SIDES: paint(im, part, f, lambda i, j, w, h: jit(SK, r, 4) if 4 <= j <= 8 else None)
    for f in SIDES: paint(im, LARM, f, lambda i, j, w, h: GOLD + (255,) if j == 8 else None)
    legs(im, r, KHAKI, (245, 245, 240))
    return im


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    s, b = senator(), buddy(); s.save(os.path.join(OUT, 'senator.png')); b.save(os.path.join(OUT, 'buddy.png'))
    os.makedirs(os.path.join(HERE, 'out'), exist_ok=True)
    prev = Image.new('RGBA', (2 * 16 * 8 + 16, 32 * 8), (40, 40, 40, 255))
    for k, im in enumerate((s, b)):   # flat front view: head, body, arms, legs
        f = Image.new('RGBA', (16, 32), (0, 0, 0, 0))
        f.paste(im.crop((8, 8, 16, 16)), (4, 0)); f.paste(im.crop((20, 20, 28, 32)), (4, 8))
        f.paste(im.crop((44, 20, 48, 32)), (0, 8)); f.paste(im.crop((36, 52, 40, 64)), (12, 8))
        f.paste(im.crop((4, 20, 8, 32)), (4, 20)); f.paste(im.crop((20, 52, 24, 64)), (8, 20))
        prev.paste(f.resize((128, 256), Image.NEAREST), (k * 144, 0))
    prev.save(os.path.join(HERE, 'out', 'skins_preview.png')); print('skins ok')
