"""The thumbnail: straight down a shaft whose walls change colour room by room, the gold marble over the dark.
Writes build/out/thumbnail.jpg (with a short hook) and build/out/thumbnail_no_text.jpg."""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import levels as LV
import make_video as M
from kit import BLACK, RAINBOW, UP, WHITE, WOOD, X_, Y_, Level, v

BANDS = [(120, 214, 208), (206, 176, 255), (255, 176, 150), (120, 190, 255), (255, 222, 110), (150, 232, 170), (235, 90, 200), (255, 110, 100), (90, 220, 235), (120, 100, 235)]


def build():
    L = Level("thumb", 3.7, 2.15, seed=3)
    L.look.update(wall=(60, 60, 90), amb=0.95, key=1.0, ambtint=(1, 1, 1), exposure=1.12, light=(0.05, 0.08, 1.0))
    z = [1.5] + [-1.15 * 1.50 ** i for i in range(len(BANDS))]
    L.lp = [(5, 1.0), (z[5] * 1.02, 1.0), (z[6] * 1.12, 0.0)]; L.zb0, L.zb1 = z[-1] - 1, 4
    for i, c in enumerate(BANDS):
        a, b = z[i + 1], z[i]
        for x in (-1, 1): L.aabox(*sorted((x * 3.7, x * 3.64)), -2.15, 2.15, a, b, "plaster", c)
        for y in (-1, 1): L.aabox(-3.7, 3.7, *sorted((y * 2.15, y * 2.09)), a, b, "plaster", c)
        if i in (0, 1, 2, 3, 4):            # a ledge of steps winding round, one side per room
            h = b - 0.16; n = 7; side = (0, 1, 2, 3)[i % 4]; w = 0.52 + 0.10 * i; run = (6.2 if side % 2 == 0 else 3.2) / n
            for k in range(n):
                zz = h - k * (b - a) / n * 0.8; s = -1 if side in (0, 1) else 1; p = s * ((k + 0.5) * run - n * run / 2)
                cc = RAINBOW[(k + 2 * i) % 8] if i % 2 else WOOD
                if side % 2 == 0: y0, y1 = (2.09 - w, 2.09) if side == 0 else (-2.09, -2.09 + w); L.aabox(p - run / 2, p + run / 2, y0, y1, zz - 0.1, zz, "gloss", cc)
                else: x0, x1 = (3.64 - w, 3.64) if side == 1 else (-3.64, -3.64 + w); L.aabox(x0, x1, p - run / 2, p + run / 2, zz - 0.1, zz, "gloss", cc)
    L.palette("rainbow", RAINBOW + [(255, 255, 250)])
    for i in range(9):
        a, b = z[min(i + 1, len(z) - 1)], z[i]
        L.emit((-3.4, -1.9, a), (3.4, 1.9, b), (0, 0, -1), (0.8, 0.8, 1.0), 0.0, 0.2, 2500, 2500, "rainbow", nmax=(70, 80, 80, 70, 60, 40, 26, 10, 6)[i], kill=-90)
    L.drop_hero(0.0, 0.0, -0.4, vz=0.0); L.part = (0.85, 60.0, -3.0, 3.0, 1e9); L.herodrag = 30.0; L.drag = [(0, 3.2)]
    L.enter = None; L.exit_z = None; L.dur = 1.5; L.fov = 74.0
    LV.cam(L, (0, (0.0, 0.0, 1.05), (90, -89.9)), (2, (0.0, 0.0, 1.05), (90, -89.9)))
    L.hero_emis = 0.8; L.palette("gold", [(255, 186, 30)], 0.75, 1)
    return L


def main():
    t = 0.55; M.compile_all(); L = build(); M.prep(L); W, H = 1920, 1080
    if len(sys.argv) > 1: W, H = 960, 540
    im = Image.fromarray(M.still(L, t, W, H, 8)); out = os.path.join(M.BUILD, "out"); os.makedirs(out, exist_ok=True)
    im = im.resize((1280, 720), Image.LANCZOS) if W == 1920 else im.resize((1280, 720)); tx = hook(im.copy())
    if W == 1920: im.save(os.path.join(out, "thumbnail_no_text.jpg"), quality=94); tx.save(os.path.join(out, "thumbnail.jpg"), quality=94)
    else: im.save(os.path.join(out, "draft_no_text.jpg"), quality=92); tx.save(os.path.join(out, "draft.jpg"), quality=92)


def hook(im, text="HOW DEEP?"):
    """The short hook, low in the frame, under the dark hole and the gold marble."""
    font = os.environ.get("FONT", os.path.join(M.HERE, "..", "marble-raytrace-kit", "fonts", "Montserrat[wght].ttf"))     # ../marble-raytrace-kit/get_fonts.py
    S = 2; W, H = im.size; lay = Image.new("RGBA", (W * S, H * S)); d = ImageDraw.Draw(lay); f = ImageFont.truetype(font, 160 * S); f.set_variation_by_axes([900])
    x, y = int(W * S * 0.485), int(H * S * 0.825)
    d.text((x, y), text, font=f, anchor="mm", fill=(255, 255, 255, 255), stroke_width=13 * S, stroke_fill=(18, 12, 40, 255))
    sh = Image.new("RGBA", lay.size); sh.putalpha(lay.getchannel("A").filter(ImageFilter.GaussianBlur(14 * S)).point(lambda a: int(a * 0.55)))
    for l in (sh, lay): im.paste(Image.alpha_composite(im.convert("RGBA"), l.resize(im.size, Image.LANCZOS)).convert("RGB"), (0, 0))
    return im


if __name__ == "__main__":
    main()
