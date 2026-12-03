"""The two thumbnails, each a real frame of the race (1280x720): Golden Nugget stalled just short of the finish line,
seen head-on past the chequered line.

    python3 thumbnail.py      -> build/thumbnail.jpg (no text) and build/thumbnail_longform.jpg ("SO CLOSE" + arrow)

GJ asked for the long-form one ("too shorts like" without text). Needs the race positions and the finish_headon G-buffer.
"""
import math
import os

import cairo
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

import thumb2 as TH
import overlay as OV

SIM_T = 321.30                 # sim seconds: the stall
WORDS = ("SO", "CLOSE")
WORD_COLS = ((255, 255, 255, 255), (255, 214, 40, 255))
ARROW = (232, 28, 40)


def grade(im, gamma=0.86, color=1.15):
    a = (np.asarray(im).astype(np.float32) / 255.0) ** gamma
    return ImageEnhance.Color(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))).enhance(color)


def plain():
    im = TH.shot("finish_headon", SIM_T, 2.2, "plain_base", (3,), 0.50, dy=-115)
    grade(im, 0.88, 1.12).save("build/thumbnail.jpg", quality=93)


def longform():
    im = grade(TH.shot("finish_headon", SIM_T, 2.25, "longform_base", (3,), 0.50, dy=-100, dx=-265))
    W, H = im.size
    hsv = np.asarray(im.convert("HSV")).astype(np.float32)
    rgb = np.asarray(im).astype(np.float32)
    gold = (hsv[..., 0] > 12) & (hsv[..., 0] < 45) & (hsv[..., 1] > 140) & (hsv[..., 2] > 70)
    ys, xs = np.nonzero(gold)
    mx, mb = float(np.median(xs)), float(np.percentile(ys, 99.5))
    lum = rgb.mean(-1)
    rows = [y for y in range(int(mb) + 20, H) if (lum[y, int(mx) - 300:int(mx) + 300] > 200).mean() > 0.25]
    ly = float(rows[0]) if rows else mb + 90
    xx = np.linspace(0, 1, W)[None]
    rgb *= (0.6 + 0.4 * np.clip((xx - 0.05) / 0.45, 0, 1))[..., None]
    out = Image.fromarray(rgb.clip(0, 255).astype(np.uint8)).convert("RGBA")
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    f = OV.font(166, 900)
    for (x, y, text, fill) in ((44, 64, WORDS[0], WORD_COLS[0]), (44, 236, WORDS[1], WORD_COLS[1])):
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(sh).text((x + 8, y + 10), text, font=f, fill=(10, 4, 24, 210), stroke_width=16,
                                stroke_fill=(10, 4, 24, 210))
        layer.alpha_composite(sh.filter(ImageFilter.GaussianBlur(7)))
        ImageDraw.Draw(layer).text((x, y), text, font=f, fill=fill, stroke_width=14, stroke_fill=(20, 8, 40, 255))
    out = Image.alpha_composite(out, layer)
    # smooth arrow (cairo) from under the words to the gap between the marble and the finish line
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    cr = cairo.Context(surf)
    x0, y0 = 290, 460
    tx, ty = mx - 20, (mb + ly) / 2 + 4
    c1, c2 = (300, 600), (tx - 260, ty + 10)
    ang = math.atan2(ty - c2[1], tx - c2[0])

    def stroke_path():
        cr.move_to(x0, y0)
        cr.curve_to(c1[0], c1[1], c2[0], c2[1], tx - 40 * math.cos(ang), ty - 40 * math.sin(ang))

    def head(s):
        L, wdt = 66 * s, 46 * s
        bx, by = tx - L * math.cos(ang), ty - L * math.sin(ang)
        cr.move_to(tx + 9 * (s - 1) * math.cos(ang) * 3, ty + 9 * (s - 1) * math.sin(ang) * 3)
        cr.line_to(bx + wdt * math.sin(ang), by - wdt * math.cos(ang))
        cr.line_to(bx - wdt * math.sin(ang), by + wdt * math.cos(ang))
        cr.close_path()
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    cr.set_source_rgba(1, 1, 1, 1)
    cr.set_line_width(36)
    stroke_path()
    cr.stroke()
    head(1.3)
    cr.fill()
    cr.set_source_rgba(*(c / 255 for c in ARROW), 1)
    cr.set_line_width(22)
    stroke_path()
    cr.stroke()
    head(1.0)
    cr.fill()
    buf = np.ndarray((H, W, 4), np.uint8, buffer=surf.get_data())
    rgba = buf[..., [2, 1, 0, 3]].copy()
    sa = np.zeros((H, W, 4), np.uint8)
    sa[..., 3] = (rgba[..., 3] * 0.55).astype(np.uint8)
    out.alpha_composite(Image.fromarray(sa, "RGBA").filter(ImageFilter.GaussianBlur(6)), (6, 8))
    out.alpha_composite(Image.fromarray(rgba, "RGBA"))
    out.convert("RGB").save("build/thumbnail_longform.jpg", quality=93)


if __name__ == "__main__":
    os.makedirs("build", exist_ok=True)
    plain()
    longform()
    print("build/thumbnail.jpg, build/thumbnail_longform.jpg")
