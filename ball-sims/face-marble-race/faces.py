"""The racers: a name and a square face image each.

Put your own images in faces/ (gitignored): one per racer, named after the racer ("Case Baker.jpg" ->
"Case Baker"), optionally with a number prefix to fix the order ("1_Case Baker.jpg"). Square crops centred on the
face work best; they're resized to 512x512. With no faces/ folder, built-in cartoon faces with made-up names are
drawn, so the repo never needs photos of real people. With MARBLE_POP=1 the racers are ../marble-grand-prix's
patterned team marbles instead (settings.GP_TEAMS), named after their teams.
"""
import glob
import os
import re

import numpy as np
import skia

import settings as C

MARBLE_POP = C.MARBLE_POP
GP_DIR = C.env("GP_DIR", os.path.join(C.HERE, "..", "marble-grand-prix"))   # the team marbles of the Grand Prix

NAMES = ["Pip Marlow", "Juno Hart", "Rex Fable", "Ivy Quill", "Otto Blaze", "Mira Vale", "Bo Tumble", "Zed Rook"]
SKINS = [(242, 196, 160), (196, 140, 100), (120, 80, 56), (232, 176, 140), (170, 112, 80), (250, 214, 186),
         (150, 98, 70), (222, 170, 128)]
HAIRS = [(196, 96, 40), (30, 24, 20), (60, 40, 30), (232, 200, 120), (110, 60, 30), (20, 20, 24), (200, 200, 200),
         (140, 40, 30)]
BGS = [(120, 170, 110), (90, 120, 170), (170, 140, 200), (200, 170, 120), (120, 160, 170), (180, 120, 120),
       (140, 150, 110), (110, 110, 150)]


def _rgb(c, a=255):
    return skia.Color(int(c[0]), int(c[1]), int(c[2]), a)


def cartoon_face(i, n=512):
    """A big round cartoon face filling a square, in the style of a phone selfie close-up."""
    rng = np.random.default_rng(100 + i)
    arr = np.zeros((n, n, 4), np.uint8)
    surf = skia.Surface(arr, colorType=skia.kRGBA_8888_ColorType)
    c = surf.getCanvas()
    k = i % len(SKINS)
    c.clear(_rgb(BGS[k]))
    p = skia.Paint(AntiAlias=True)
    skin, hair = SKINS[k], HAIRS[(i * 3) % len(HAIRS)]
    # neck and shirt
    p.setColor(_rgb(tuple(int(v * 0.8) for v in skin)))
    c.drawRect(skia.Rect(n * 0.38, n * 0.75, n * 0.62, n), p)
    p.setColor(_rgb(BGS[(k + 3) % len(BGS)]))
    c.drawOval(skia.Rect(n * 0.05, n * 0.88, n * 0.95, n * 1.4), p)
    # hair behind
    style = i % 4
    p.setColor(_rgb(hair))
    if style in (1, 3):
        c.drawOval(skia.Rect(n * 0.12, n * 0.06, n * 0.88, n * 0.86), p)
    # face
    fw = 0.30 + 0.05 * rng.random()
    p.setShader(skia.GradientShader.MakeRadial(skia.Point(n * 0.42, n * 0.40), n * 0.5,
                                               [_rgb(tuple(min(255, v + 18) for v in skin)), _rgb(skin),
                                                _rgb(tuple(int(v * 0.78) for v in skin))], [0, 0.55, 1]))
    c.drawOval(skia.Rect(n * (0.5 - fw), n * 0.14, n * (0.5 + fw), n * 0.84), p)
    p = skia.Paint(AntiAlias=True)
    # hair on top
    p.setColor(_rgb(hair))
    if style == 0:
        c.drawArc(skia.Rect(n * (0.5 - fw), n * 0.10, n * (0.5 + fw), n * 0.52), 180, 180, True, p)
    elif style == 1:
        c.drawArc(skia.Rect(n * (0.5 - fw - 0.02), n * 0.08, n * (0.5 + fw + 0.02), n * 0.46), 175, 190, True, p)
    elif style == 2:
        c.drawOval(skia.Rect(n * 0.36, n * 0.08, n * 0.64, n * 0.26), p)
    else:
        for j in range(7):
            x = n * (0.5 - fw + j * fw / 3)
            c.drawCircle(x, n * 0.2, n * 0.09, p)
    # beard for some
    if i % 3 == 0:
        p.setColor(_rgb(hair, 230))
        c.drawArc(skia.Rect(n * (0.5 - fw), n * 0.40, n * (0.5 + fw), n * 0.86), 0, 180, True, p)
        p.setColor(_rgb(skin))
        c.drawOval(skia.Rect(n * 0.40, n * 0.58, n * 0.60, n * 0.70), p)
    # cheeks
    p.setColor(_rgb((230, 110, 110), 70))
    c.drawCircle(n * (0.5 - fw * 0.6), n * 0.56, n * 0.06, p)
    c.drawCircle(n * (0.5 + fw * 0.6), n * 0.56, n * 0.06, p)
    # eyes
    ey = n * 0.44
    for sx in (-1, 1):
        x = n * 0.5 + sx * n * fw * 0.42
        p.setColor(skia.ColorWHITE)
        c.drawOval(skia.Rect(x - n * 0.065, ey - n * 0.05, x + n * 0.065, ey + n * 0.05), p)
        p.setColor(_rgb((40, 30, 24)))
        c.drawCircle(x + n * 0.012 * sx, ey + n * 0.006, n * 0.032, p)
        p.setColor(skia.ColorWHITE)
        c.drawCircle(x + n * 0.022 * sx, ey - n * 0.01, n * 0.01, p)
        p.setColor(_rgb(tuple(int(v * 0.5) for v in hair)))
        p.setStrokeWidth(n * 0.018)
        p.setStyle(skia.Paint.kStroke_Style)
        tilt = (rng.random() - 0.5) * n * 0.05
        c.drawLine(x - n * 0.06, ey - n * 0.085 + tilt * sx, x + n * 0.06, ey - n * 0.085 - tilt * sx, p)
        p.setStyle(skia.Paint.kFill_Style)
    if i % 5 == 3:  # glasses
        p.setStyle(skia.Paint.kStroke_Style)
        p.setStrokeWidth(n * 0.014)
        p.setColor(_rgb((70, 110, 200)))
        for sx in (-1, 1):
            x = n * 0.5 + sx * n * fw * 0.42
            c.drawRoundRect(skia.Rect(x - n * 0.09, ey - n * 0.07, x + n * 0.09, ey + n * 0.07), n * 0.03, n * 0.03, p)
        c.drawLine(n * 0.47, ey, n * 0.53, ey, p)
        p.setStyle(skia.Paint.kFill_Style)
    # nose
    p.setColor(_rgb(tuple(int(v * 0.82) for v in skin)))
    c.drawOval(skia.Rect(n * 0.47, n * 0.50, n * 0.53, n * 0.58), p)
    # mouth: open, shouting like a race fan
    mw = n * (0.07 + 0.06 * rng.random())
    mh = n * (0.03 + 0.06 * rng.random())
    p.setColor(_rgb((90, 30, 34)))
    c.drawOval(skia.Rect(n * 0.5 - mw, n * 0.67 - mh, n * 0.5 + mw, n * 0.67 + mh), p)
    p.setColor(skia.ColorWHITE)
    c.drawRect(skia.Rect(n * 0.5 - mw * 0.6, n * 0.67 - mh * 0.95, n * 0.5 + mw * 0.6, n * 0.67 - mh * 0.55), p)
    return arr[:, :, :3].copy()


def gp():
    import sys
    if GP_DIR not in sys.path:
        sys.path.insert(0, GP_DIR)
    import marbles as MB
    return MB


def marble_portrait(team, n=512, bg=C.PANEL):
    """The Grand Prix team marble as a square RGB portrait on the panel colour."""
    MB = gp()
    icon = MB.render_icon(team, n, rot=0.6).astype(np.float32) / 255.0
    a = icon[..., 3:4]
    base = np.array(bg, np.float32)[None, None] / 255.0
    rgb = icon[..., :3] * a + base * (1 - a)
    return (rgb * 255 + 0.5).clip(0, 255).astype(np.uint8)


def team_ids():
    """With MARBLE_POP, the Grand Prix team numbers of the racers (settings.GP_TEAMS), else []."""
    return C.GP_TEAMS if MARBLE_POP else []


def load(n=512):
    """[(name, rgb uint8 n x n x 3)], in racing order."""
    if MARBLE_POP:
        MB = gp()
        return [(MB.TEAMS[t]["name"], marble_portrait(t, n)) for t in C.GP_TEAMS]
    files = sorted(f for f in glob.glob(os.path.join(C.FACES_DIR, "*"))
                   if f.lower().endswith((".png", ".jpg", ".jpeg", ".webp")))
    out = []
    if files:
        from PIL import Image
        for f in files:
            name = os.path.splitext(os.path.basename(f))[0]
            name = re.sub(r"^\d+[_\- ]+", "", name).replace("_", " ")
            im = Image.open(f).convert("RGB")
            s = min(im.size)
            im = im.crop(((im.width - s) // 2, (im.height - s) // 2, (im.width + s) // 2, (im.height + s) // 2))
            out.append((name, np.asarray(im.resize((n, n), Image.LANCZOS))))
        return out
    for i in range(C.N_RACERS):
        out.append((NAMES[i % len(NAMES)], cartoon_face(i, n)))
    return out


if __name__ == "__main__":
    from PIL import Image
    os.makedirs(C.BUILD, exist_ok=True)
    fs = load()
    sheet = np.concatenate([f for _, f in fs], axis=1)
    Image.fromarray(sheet).save(os.path.join(C.BUILD, "faces.png"))
    print(", ".join(n for n, _ in fs), "->", os.path.join(C.BUILD, "faces.png"))
