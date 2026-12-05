from PIL import Image
import random

def mk():
    return Image.new("RGBA", (64, 64), (0, 0, 0, 0))

def jit(c, r, a=6):
    v = r.randint(-a, a)
    return tuple(max(0, min(255, x + v)) for x in c[:3]) + (255,)

def rect(im, x, y, w, h, c, r=None, a=6):
    for i in range(w):
        for j in range(h):
            im.putpixel((x + i, y + j), jit(c, r, a) if r else c + (255,) if len(c) == 3 else c)

def faces(ox, oy, w, h, d):
    return {"top": (ox + d, oy, w, d), "bottom": (ox + d + w, oy, w, d), "right": (ox, oy + d, d, h),
            "front": (ox + d, oy + d, w, h), "left": (ox + d + w, oy + d, d, h), "back": (ox + 2 * d + w, oy + d, w, h)}

def fillbox(im, ox, oy, w, h, d, c, r, a=6):
    for f in faces(ox, oy, w, h, d).values():
        rect(im, *f, c, r, a)

def px(im, x, y, c):
    im.putpixel((x, y), c + (255,) if len(c) == 3 else c)

HEAD, BODY = (0, 0, 8, 8, 8), (16, 16, 8, 12, 4)
RARM, LARM, RLEG, LLEG = (40, 16, 4, 12, 4), (32, 48, 4, 12, 4), (0, 16, 4, 12, 4), (16, 48, 4, 12, 4)
HAT, JACK = (32, 0, 8, 8, 8), (16, 32, 8, 12, 4)
RSLV, LSLV = (40, 32, 4, 12, 4), (48, 48, 4, 12, 4)

def limb_face(im, part, face, fn):
    x, y, w, h = faces(*part)[face]
    for i in range(w):
        for j in range(h):
            c = fn(i, j, w, h)
            if c: px(im, x + i, y + j, c)

def all_side(im, part, fn):
    for f in ["front", "back", "left", "right"]:
        limb_face(im, part, f, fn)

def blockrates():
    r = random.Random(1)
    im = mk()
    SK, SKD = (226, 178, 140), (200, 150, 115)
    BEARD, BEARDD = (236, 236, 230), (200, 200, 196)
    TOGA, TOGAD, GOLD = (245, 240, 225), (215, 208, 190), (212, 170, 50)
    LEATH = (130, 85, 45)
    fillbox(im, *HEAD, SK, r, 5)
    hx, hy, _, _ = faces(*HEAD)["front"]
    for i in range(8):
        for j in range(8):
            if j >= 5 or (j == 4 and i in (0, 1, 6, 7)) or (j >= 3 and i in (0, 7)):
                px(im, hx + i, hy + j, jit(BEARD if (i + j) % 3 else BEARDD, r, 5))
    for i in (1, 2, 5, 6): px(im, hx + i, hy + 2, (185, 185, 180))
    px(im, hx + 1, hy + 3, (255, 255, 255)); px(im, hx + 2, hy + 3, (70, 50, 35))
    px(im, hx + 5, hy + 3, (70, 50, 35)); px(im, hx + 6, hy + 3, (255, 255, 255))
    px(im, hx + 3, hy + 4, SKD); px(im, hx + 4, hy + 4, SKD)
    for i in (3, 4): px(im, hx + i, hy + 6, (150, 90, 80))
    for f in ["left", "right", "back"]:
        x, y, w, h = faces(*HEAD)[f]
        for i in range(w):
            for j in range(3, 8):
                if f == "back" or j >= 2:
                    px(im, x + i, y + j, jit(BEARD, r, 8))
    x, y, w, h = faces(*HEAD)["right"]
    px(im, x + 4, y + 4, SKD); px(im, x + 3, y + 4, SKD)
    x, y, w, h = faces(*HEAD)["left"]
    px(im, x + 3, y + 4, SKD); px(im, x + 4, y + 4, SKD)
    hx, hy, _, _ = faces(*HAT)["front"]
    for i in range(1, 7): px(im, hx + i, hy + 7, jit(BEARD, r, 6))
    for i in (2, 3, 4, 5): px(im, hx + i, hy + 8 - 1, jit(BEARDD, r, 4))
    for f in ["left", "right", "back", "top"]:
        x, y, w, h = faces(*HAT)[f]
        for i in range(w):
            if f == "top":
                for j in range(8):
                    if i in (0, 7) and j in (0, 7): pass
                    elif i in (0, 7) or j == 7: px(im, x + i, y + j, (60, 100, 40))
                continue
            for j in range(h):
                if j == 1 and r.random() < 0.85:
                    px(im, x + i, y + j, jit((70, 120, 45), r, 15))
    fillbox(im, *BODY, TOGA, r, 5)
    def toga(i, j, w, h):
        return jit(GOLD, r, 10) if i + j * 0 == (j * 2 // 3) else (jit(TOGAD, r, 4) if (i + j) % 4 == 0 else None)
    limb_face(im, BODY, "front", lambda i, j, w, h: jit(GOLD, r, 10) if i == j * 7 // 11 else (jit(TOGAD, r, 4) if (i - j) % 4 == 0 and i > j * 7 // 11 else None))
    limb_face(im, BODY, "front", lambda i, j, w, h: jit((150, 110, 40), r, 5) if j == 7 else None)
    limb_face(im, BODY, "back", lambda i, j, w, h: jit(GOLD, r, 10) if 7 - i == j * 7 // 11 else None)
    for arm in (RARM, LARM):
        fillbox(im, *arm, SK, r, 5)
        all_side(im, arm, lambda i, j, w, h: jit(TOGA, r, 5) if j < 4 else (jit(GOLD, r, 8) if j == 4 else None))
        limb_face(im, arm, "top", lambda i, j, w, h: jit(TOGA, r, 5))
    for leg in (RLEG, LLEG):
        fillbox(im, *leg, SK, r, 5)
        all_side(im, leg, lambda i, j, w, h: jit(TOGA, r, 5) if j < 5 else (jit(GOLD, r, 8) if j == 5 else (jit(LEATH, r, 8) if j >= 11 or (j in (7, 9) ) else None)))
        limb_face(im, leg, "bottom", lambda i, j, w, h: jit(LEATH, r, 8))
    all_side(im, LSLV, lambda i, j, w, h: None)
    x, y, w, h = faces(*JACK)["left"]
    return im

def _unused_sussy():
    r = random.Random(7)
    im = mk()
    SK, SKD = (232, 186, 150), (205, 155, 120)
    HAIR = (190, 90, 35)
    HOOD, HOODD = (200, 40, 50), (160, 28, 38)
    JEAN, JEAND = (45, 55, 90), (32, 40, 70)
    SHOE, SOLE = (240, 240, 240), (40, 40, 40)
    fillbox(im, *HEAD, SK, r, 4)
    fillbox(im, *HEAD[:2], 8, 8, 8, HAIR, r, 10) if False else None
    for f in ["top", "back"]:
        rect(im, *faces(*HEAD)[f], HAIR, r, 12)
    for f in ["left", "right"]:
        x, y, w, h = faces(*HEAD)[f]
        for i in range(w):
            for j in range(h):
                if j < 3 or (f == "left" and i > 4 and j < 5) or (f == "right" and i < 3 and j < 5):
                    px(im, x + i, y + j, jit(HAIR, r, 12))
    hx, hy, _, _ = faces(*HEAD)["front"]
    for i in range(8):
        for j in range(2):
            px(im, hx + i, hy + j, jit(HAIR, r, 12))
    px(im, hx + 0, hy + 2, HAIR); px(im, hx + 7, hy + 2, HAIR); px(im, hx + 6, hy + 2, HAIR)
    for i in (1, 2): px(im, hx + i, hy + 2, (110, 50, 20))
    px(im, hx + 5, hy + 3, (110, 50, 20)); px(im, hx + 6, hy + 3, (110, 50, 20))
    for e in (1, 5):
        px(im, hx + e, hy + 4, (255, 255, 255)); px(im, hx + e + 1, hy + 4, (25, 25, 25))
    px(im, hx + 1, hy + 3, SKD); px(im, hx + 2, hy + 3, SKD)
    px(im, hx + 4, hy + 5, SKD)
    px(im, hx + 3, hy + 6, (120, 60, 50)); px(im, hx + 4, hy + 6, (120, 60, 50)); px(im, hx + 5, hy + 6, (120, 60, 50)); px(im, hx + 6, hy + 5, (120, 60, 50))
    for f in ["top", "back", "left", "right"]:
        x, y, w, h = faces(*HAT)[f]
        for i in range(w):
            for j in range(h):
                edge = (f == "left" and i == 7) or (f == "right" and i == 0)
                c = HOODD if edge else HOOD
                if f in ("left", "right") and j == 7 and not edge: continue
                px(im, x + i, y + j, jit(c, r, 6))
    hx, hy, _, _ = faces(*HAT)["front"]
    for i in range(8): px(im, hx + i, hy, jit(HOODD, r, 5))
    px(im, hx, hy + 1, HOODD); px(im, hx + 7, hy + 1, HOODD)
    fillbox(im, *BODY, HOOD, r, 6)
    limb_face(im, BODY, "front", lambda i, j, w, h: jit(HOODD, r, 4) if (j >= 7 and j <= 10 and 1 <= i <= 6 and (j in (7, 10) or i in (1, 6))) else None)
    limb_face(im, BODY, "front", lambda i, j, w, h: (240, 240, 240) if j in (1, 2, 3) and i in (3, 4) and not (j == 1) else None)
    limb_face(im, BODY, "front", lambda i, j, w, h: (250, 210, 60) if (i, j) in [(2, 4), (5, 4)] else None)
    limb_face(im, BODY, "front", lambda i, j, w, h: jit((25, 25, 30), r, 3) if (i, j) in [(3, 4), (4, 4), (2, 5), (5, 5), (3, 5), (4, 5)] and False else None)
    limb_face(im, BODY, "front", lambda i, j, w, h: (25, 25, 30) if j == 11 else None)
    for arm in (RARM, LARM):
        fillbox(im, *arm, HOOD, r, 6)
        all_side(im, arm, lambda i, j, w, h: jit(HOODD, r, 3) if j == 10 else (jit(SK, r, 4) if j == 11 else None))
        limb_face(im, arm, "bottom", lambda i, j, w, h: jit(SK, r, 4))
    for leg in (RLEG, LLEG):
        fillbox(im, *leg, JEAN, r, 8)
        all_side(im, leg, lambda i, j, w, h: jit(JEAND, r, 4) if j in (4, 8) and i == 1 else (jit(SHOE, r, 6) if j in (9, 10) else (SOLE if j == 11 else None)))
        limb_face(im, leg, "front", lambda i, j, w, h: (200, 40, 50) if j == 9 and i in (1, 2) else None)
        limb_face(im, leg, "bottom", lambda i, j, w, h: SOLE)
    return im

import os
HERE=os.path.dirname(os.path.abspath(__file__))
OUT=os.environ.get("OUT",os.path.join(HERE,"out"))
os.makedirs(OUT,exist_ok=True)
blockrates().save(os.path.join(OUT,"blockrates.png"))
