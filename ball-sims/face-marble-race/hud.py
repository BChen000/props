"""Everything 2D, drawn with skia-python over the 3D frames, in the reference Short's layout (1080x1920):

  timer_pill      race clock in a dark pill at the top centre, with a cream-to-orange progress bar
  ticker          "<name> catches the jet stream" under the pill
  rank_column     the racers' portraits stacked in running order in a dark pill, bottom left, sliding as they pass
  mid_text        3-2-1, GO! and "Photo finish..." (only with MID_TEXT=1; Marble Pop's rule keeps the middle clear)
  intro_card      "Which face wins the <planet> marble race?" over a banded planet, portraits with name tags
  podium_card     "<name> takes the Grand Prix", a 2-1-3 podium with portraits and times, then the rest with gaps
With NO_WORDS the cards keep only the planet, the portraits and the podium blocks: no title, names, numbers or
times, a crown (../crown-icon) over the winner, and the rest in a row. The race HUD is left out (make_video.py).
"""
import functools
import math
import os
import sys

import numpy as np
import skia

import settings as C

S = C.S
CROWN_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "crown-icon")


@functools.lru_cache(None)
def font(weight="SemiBold", size=40.0):
    tf = skia.Typeface.MakeFromFile(os.path.join(C.FONTS, f"ChakraPetch-{weight}.ttf"))
    if tf is None:
        raise SystemExit("fonts missing: run  python3 get_fonts.py")
    f = skia.Font(tf, size * S)
    f.setEdging(skia.Font.Edging.kAntiAlias)
    return f


def rgb(c, a=255):
    return skia.Color(int(c[0]), int(c[1]), int(c[2]), int(np.clip(a, 0, 255)))


def text(canvas, s, x, y, size, weight="SemiBold", col=C.CREAM, a=255, align="center", shadow=True, glow=None):
    f = font(weight, float(size))
    w = f.measureText(s)
    x0 = x - w / 2 if align == "center" else (x - w if align == "right" else x)
    if glow is not None:
        sg = size * S * 0.18                                  # an image-filter blur (a mask blur boxes big glyphs)
        p = skia.Paint(AntiAlias=True, Color=rgb(glow, a * 0.8), ImageFilter=skia.ImageFilters.Blur(sg, sg))
        canvas.drawString(s, x0, y, f, p)
    if shadow:
        p = skia.Paint(AntiAlias=True, Color=skia.Color(0, 0, 0, int(a * 0.55)),
                       ImageFilter=skia.ImageFilters.Blur(3 * S, 3 * S))
        canvas.drawString(s, x0, y + 2 * S, f, p)
    canvas.drawString(s, x0, y, f, skia.Paint(AntiAlias=True, Color=rgb(col, a)))
    return w


@functools.lru_cache(None)
def face_image(key, tex_id):
    arr = _TEX[tex_id]
    rgba = np.dstack([arr, np.full(arr.shape[:2], 255, np.uint8)])
    return skia.Image.fromarray(np.ascontiguousarray(rgba), colorType=skia.kRGBA_8888_ColorType)


_TEX = {}


def register_faces(faces):
    for i, (_, t) in enumerate(faces):
        _TEX[i] = t


def portrait(canvas, i, x, y, r, a=255, ring=C.CREAM, ring_w=None):
    if C.MARBLE_POP:
        ring_w = 0                  # the team marbles are round already: no cream ring
    img = face_image(None, i)
    canvas.save()
    path = skia.Path()
    path.addCircle(x, y, r)
    canvas.clipPath(path, doAntiAlias=True)
    p = skia.Paint(AntiAlias=True, Alphaf=a / 255)
    canvas.drawImageRect(img, skia.Rect(x - r, y - r, x + r, y + r), skia.SamplingOptions(skia.FilterMode.kLinear), p)
    canvas.restore()
    rw = ring_w if ring_w is not None else max(2.0, r * 0.06)
    if rw > 0:
        canvas.drawCircle(x, y, r, skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=rw,
                                              Color=rgb(ring, a)))


def panel(canvas, rect, rad, a=1.0):
    canvas.drawRoundRect(rect, rad, rad, skia.Paint(AntiAlias=True, Color=rgb(C.PANEL, 190 * a)))
    canvas.drawRoundRect(rect, rad, rad, skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style,
                                                    StrokeWidth=1.5 * S, Color=skia.Color(255, 255, 255, int(34 * a))))


# --- race HUD -------------------------------------------------------------------------------------------------------
def timer_pill(canvas, label, progress, a=1.0, label_col=C.CREAM):
    cx = C.W / 2
    r = skia.Rect(cx - 144 * S, 16 * S, cx + 144 * S, 118 * S)
    panel(canvas, r, 22 * S, a)
    text(canvas, label, cx, 72 * S, 44, "SemiBold", label_col, 255 * a, shadow=False)
    bx0, bx1, by = cx - 120 * S, cx + 120 * S, 94 * S
    canvas.drawRoundRect(skia.Rect(bx0, by, bx1, by + 7 * S), 4 * S, 4 * S,
                         skia.Paint(AntiAlias=True, Color=skia.Color(255, 255, 255, int(40 * a))))
    w = (bx1 - bx0) * float(np.clip(progress, 0, 1))
    if w > 1:
        sh = skia.GradientShader.MakeLinear([skia.Point(bx0, 0), skia.Point(bx1, 0)],
                                            [rgb(C.ACCENT2, 255 * a), rgb(C.ACCENT, 255 * a)])
        canvas.drawRoundRect(skia.Rect(bx0, by, bx0 + w, by + 7 * S), 4 * S, 4 * S,
                             skia.Paint(AntiAlias=True, Shader=sh))


def ticker(canvas, line, a):
    if line and a > 0.01:
        text(canvas, line, C.W / 2, 172 * S, 30, "SemiBold", C.CREAM, 255 * a)


def rank_column(canvas, slots, a=1.0):
    """slots: [(face index, slot position as a float 0..n-1)]"""
    n = len(slots)
    gap, rad = 72 * S, 28 * S
    x = 62 * S
    y0 = C.H - 150 * S - (n - 1) * gap
    panel(canvas, skia.Rect(x - 44 * S, y0 - 46 * S, x + 44 * S, y0 + (n - 1) * gap + 46 * S), 22 * S, a)
    for i, pos in sorted(slots, key=lambda q: -q[1]):
        portrait(canvas, i, x, y0 + pos * gap, rad, 255 * a, ring=(250, 240, 228), ring_w=2.5 * S)


def mid_text(canvas, s, k, size=150, y=None, glow=(236, 110, 60)):
    """k: 0..1 appearance (scale pop and fade)."""
    if k <= 0.01:
        return
    y = y if y is not None else C.H * 0.49
    sc = 0.7 + 0.3 * min(1.0, k * 1.6)
    canvas.save()
    canvas.translate(C.W / 2, y)
    canvas.scale(sc, sc)
    text(canvas, s, 0, size * S * 0.35, size, "Bold", C.CREAM, 255 * min(1.0, k * 2), glow=glow)
    canvas.restore()


# --- intro card -----------------------------------------------------------------------------------------------------
@functools.lru_cache(None)
def planet_image(size, seed=2):
    """A banded gas giant (cream, tan and rust belts, a red spot), as RGBA with a soft limb."""
    n = size
    yy, xx = np.mgrid[-1:1:n * 1j, -1:1:n * 1j]
    rr = np.sqrt(xx ** 2 + yy ** 2)
    inside = rr < 1
    z = np.sqrt(np.clip(1 - rr ** 2, 0, 1))
    lat = np.arcsin(np.clip(yy, -1, 1))
    lon = np.arctan2(xx, z)
    rng = np.random.default_rng(seed)
    wob = 0.05 * np.sin(lon * 3 + rng.uniform(0, 6)) + 0.025 * np.sin(lon * 7 + lat * 5)
    b = np.sin((lat + wob) * 11) * 0.5 + np.sin((lat + wob) * 23 + 1.3) * 0.25
    cream = np.array([226, 206, 176.0])
    tan = np.array([186, 140, 100.0])
    rust = np.array([150, 86, 56.0])
    t = np.clip(b * 0.5 + 0.5, 0, 1)[..., None]
    col = cream * (1 - t) + tan * t
    col = np.where((np.abs(lat - 0.33) < 0.06)[..., None], rust * 0.8 + col * 0.2, col)
    spot = np.exp(-(((lon + 0.4) / 0.22) ** 2 + ((lat + 0.36) / 0.08) ** 2))[..., None]
    col = col * (1 - spot) + np.array([176, 80, 50.0]) * spot
    shade = (0.25 + 0.85 * np.clip(xx * -0.45 + yy * -0.35 + z * 0.75, 0, 1))[..., None]
    col = col * shade
    a = np.clip((1 - rr) * n * 0.5, 0, 1) * inside
    return np.dstack([np.clip(col, 0, 255), a * 255]).astype(np.uint8)


def intro_card(canvas, t, names, title=C.TITLE):
    canvas.clear(rgb((14, 10, 12)))
    bg = skia.GradientShader.MakeRadial(skia.Point(C.W * 0.4, C.H * 0.45), C.H * 0.7,
                                        [rgb((52, 34, 28)), rgb((10, 8, 10))], [0.0, 1.0])
    canvas.drawPaint(skia.Paint(Shader=bg))
    # the planet, dim, behind everything, slowly drifting
    pl = planet_image(int(1300 * S))
    img = skia.Image.fromarray(np.ascontiguousarray(pl), colorType=skia.kRGBA_8888_ColorType)
    sz = 1300 * S * (1 + 0.02 * t)
    x, y = C.W * 0.42 - sz / 2 - 20 * S * t, C.H * 0.42 - sz / 2
    canvas.drawImageRect(img, skia.Rect(x, y, x + sz, y + sz), skia.SamplingOptions(skia.FilterMode.kLinear),
                         skia.Paint(Alphaf=0.42))
    # orbit lines
    p = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=2.2 * S,
                   Color=skia.Color(246, 226, 200, 34))
    for k in range(6):
        path = skia.Path()
        y0 = C.H * (0.62 + 0.06 * k)
        path.moveTo(-50 * S, y0)
        path.cubicTo(C.W * 0.3, y0 - 260 * S + 40 * S * k, C.W * 0.6, y0 + 200 * S, C.W + 60 * S, y0 - 160 * S * (k % 3))
        canvas.drawPath(path, p)
    canvas.drawPaint(skia.Paint(Color=skia.Color(0, 0, 0, 70)))
    # title
    if not C.NO_WORDS:
        for j, line in enumerate(title.split("\n")):
            text(canvas, line, C.W / 2, (230 + j * 84) * S, 70, "SemiBold", C.CREAM)
    # portraits: rows of three, centred, popping in one after another
    n = len(names)
    rad = 152 * S
    for i, name in enumerate(names):
        row, col = divmod(i, 3)
        in_row = min(3, n - row * 3)
        x = C.W / 2 + (col - (in_row - 1) / 2) * 350 * S
        y = (560 + row * 470) * S
        k = float(np.clip((t - 0.08 * i) / 0.35, 0, 1))
        k = 1 - (1 - k) ** 3
        if k <= 0:
            continue
        portrait(canvas, i, x, y, rad * (0.8 + 0.2 * k), 255 * k, ring=(244, 230, 212), ring_w=7 * S)
        if C.NO_WORDS:
            continue
        f = font("SemiBold", 30.0)
        w = f.measureText(name) + 40 * S
        r = skia.Rect(x - w / 2, y + rad + 26 * S, x + w / 2, y + rad + 80 * S)
        panel(canvas, r, 12 * S, k)
        text(canvas, name, x, y + rad + 64 * S, 30, "SemiBold", C.CREAM, 255 * k, shadow=False)


# --- podium card ----------------------------------------------------------------------------------------------------
def podium_card(canvas, t, names, finish, bg=None, line=C.WIN_LINE):
    """finish: finish times per racer (seconds). bg: an RGB frame to blur behind (the finish shot)."""
    if bg is not None:
        rgba = np.dstack([bg, np.full(bg.shape[:2], 255, np.uint8)])
        img = skia.Image.fromarray(np.ascontiguousarray(rgba), colorType=skia.kRGBA_8888_ColorType)
        p = skia.Paint(ImageFilter=skia.ImageFilters.Blur(14 * S, 14 * S))
        canvas.drawImage(img, 0, 0, skia.SamplingOptions(), p)
    else:
        canvas.clear(rgb((12, 9, 10)))
    warm = skia.GradientShader.MakeRadial(skia.Point(C.W / 2, C.H * 0.55), C.H * 0.75,
                                          [skia.Color(90, 52, 30, 150), skia.Color(12, 8, 8, 230)], [0.0, 1.0])
    canvas.drawPaint(skia.Paint(Shader=warm))
    order = list(np.argsort(finish))
    win = order[0]
    k0 = float(np.clip(t / 0.4, 0, 1))
    if not C.NO_WORDS:
        text(canvas, line.format(name=names[win]), C.W / 2, 500 * S, 58, "SemiBold", C.CREAM, 255 * k0)
    # blocks: 2nd left, 1st centre, 3rd right
    spots = [(1, 324 * S, 912 * S, 168 * S), (0, 548 * S, 840 * S, 168 * S), (2, 772 * S, 976 * S, 168 * S)]
    base = 1140 * S
    for rank, cx, top, w in spots:
        if rank >= len(order):
            continue
        i = order[rank]
        k = float(np.clip((t - 0.15 - 0.15 * (2 - rank)) / 0.45, 0, 1))
        k = 1 - (1 - k) ** 3
        if k <= 0:
            continue
        ytop = base - (base - top) * k
        sh = skia.GradientShader.MakeLinear([skia.Point(0, ytop), skia.Point(0, base)],
                                            [rgb((246, 226, 196)), rgb((196, 160, 120))])
        canvas.drawRoundRect(skia.Rect(cx - w / 2, ytop, cx + w / 2, base), 6 * S, 6 * S,
                             skia.Paint(AntiAlias=True, Shader=sh))
        if not C.NO_WORDS:
            text(canvas, str(rank + 1), cx, ytop + (base - ytop) * 0.5 + 14 * S, 40, "Bold", (70, 50, 36), 255 * k,
                 shadow=False)
        r = (92 if rank == 0 else 68) * S
        py = ytop - r - 70 * S
        portrait(canvas, i, cx, py, r, 255 * k, ring=(246, 232, 212), ring_w=5 * S)
        if rank == 0 and C.NO_WORDS:
            kc = float(np.clip((t - 0.55) / 0.35, 0, 1))
            if kc > 0:
                if CROWN_DIR not in sys.path:
                    sys.path.append(CROWN_DIR)
                from crown_icon import draw_crown
                sc = 1.5 * S * (0.6 + 0.4 * (1 - (1 - kc) ** 3))
                canvas.save()
                canvas.translate(cx, py - r - 40 * S - 6 * S * math.sin(t * 5.0))
                draw_crown(canvas, 0, 0, s=sc, glow=1.0)
                canvas.restore()
        if C.NO_WORDS:
            continue
        text(canvas, names[i], cx, ytop - 38 * S, 24, "SemiBold", C.CREAM, 255 * k)
        text(canvas, f"{finish[i]:.2f}s", cx, ytop - 12 * S, 20, "Medium", (210, 196, 180), 255 * k)
    if C.NO_WORDS:
        rest = order[3:]
        for j, i in enumerate(rest):
            k = float(np.clip((t - 0.9 - 0.12 * j) / 0.3, 0, 1))
            k = 1 - (1 - k) ** 3
            if k <= 0:
                continue
            x = C.W / 2 + (j - (len(rest) - 1) / 2) * 150 * S
            portrait(canvas, i, x, 1290 * S, 52 * S * (0.8 + 0.2 * k), 230 * k)
        return
    for j, i in enumerate(order[3:]):
        k = float(np.clip((t - 0.9 - 0.12 * j) / 0.3, 0, 1))
        y = (1222 + 64 * j) * S
        text(canvas, f"{j + 4}. {names[i]}", 120 * S, y, 26, "Medium", C.CREAM, 255 * k, align="left")
        text(canvas, f"+{finish[i] - finish[win]:.2f}s", C.W - 120 * S, y, 26, "Medium", C.CREAM, 255 * k,
             align="right")
        canvas.drawLine(120 * S, y + 22 * S, C.W - 120 * S, y + 22 * S,
                        skia.Paint(AntiAlias=True, StrokeWidth=1.5 * S, Color=skia.Color(255, 255, 255, int(30 * k))))
