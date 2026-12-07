"""The racers: (name, square face image) pairs.

Faces come from FACES_DIR (any .jpg/.jpeg/.png/.webp; the file name is the racer's name, "_" -> " ", a leading
"1-" style order prefix is dropped). With no images there, it draws the built-in cartoon faces: original big-head
drawings in skia, no real people. `python3 faces.py` writes a sheet of whatever it finds to build/faces.png.
"""
import glob
import math
import os
import re
import numpy as np
import cv2
import skia

import settings as S


def _c(h, a=255):
    h = h.lstrip("#")
    return skia.Color(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


def _shade(h, k):
    h = h.lstrip("#"); rgb = [min(255, max(0, int(int(h[i:i + 2], 16) * k))) for i in (0, 2, 4)]
    return "#%02X%02X%02X" % tuple(rgb)


def cartoon(skin, hair, style, expr, size=512, seed=0):
    """An original cartoon face filling a square (the marble wrap stretches it round the sphere)."""
    rng = np.random.default_rng(seed)
    surf = skia.Surface(size, size); c = surf.getCanvas(); s = size / 512
    bgs = ["#6FA8DC", "#93C47D", "#E06666", "#8E7CC3", "#F6B26B", "#76A5AF", "#C27BA0", "#FFD966"]
    c.clear(_c(bgs[seed % len(bgs)]))
    p = skia.Paint(AntiAlias=True)
    # hair behind the head
    if style == "long":
        p.setColor(_c(hair)); c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(70 * s, 60 * s, 442 * s, 512 * s), 150 * s, 150 * s), p)
    # head
    p.setShader(skia.GradientShader.MakeRadial((210 * s, 220 * s), 300 * s, [_c(_shade(skin, 1.12)), _c(_shade(skin, 0.78))]))
    c.drawOval(skia.Rect(96 * s, 70 * s, 416 * s, 470 * s), p); p = skia.Paint(AntiAlias=True)
    # ears
    p.setColor(_c(_shade(skin, 0.9)))
    c.drawOval(skia.Rect(70 * s, 240 * s, 120 * s, 320 * s), p); c.drawOval(skia.Rect(392 * s, 240 * s, 442 * s, 320 * s), p)
    # hair on top
    p.setColor(_c(hair))
    if style == "curly":
        for k in range(14):
            a = math.pi * (0.05 + 0.9 * k / 13); x = 256 - 170 * math.cos(a); y = 150 - 85 * math.sin(a)
            c.drawCircle(x * s, y * s, (46 + rng.uniform(-6, 6)) * s, p)
    elif style == "flat":
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(100 * s, 52 * s, 412 * s, 160 * s), 60 * s, 60 * s), p)
    elif style == "spiky":
        path = skia.Path(); path.moveTo(100 * s, 170 * s)
        for k in range(9):
            x0 = 100 + 312 * k / 8
            path.lineTo((x0 + 19) * s, (40 + 20 * (k % 2)) * s); path.lineTo((x0 + 39) * s, 150 * s)
        path.lineTo(412 * s, 170 * s); path.close(); c.drawPath(path, p)
    elif style == "long":
        c.drawOval(skia.Rect(96 * s, 50 * s, 416 * s, 200 * s), p)
    elif style == "bald":
        p.setColor(_c("#FFFFFF", 70)); c.drawOval(skia.Rect(200 * s, 90 * s, 300 * s, 130 * s), p)
        p.setColor(_c(hair)); c.drawOval(skia.Rect(150 * s, 345 * s, 362 * s, 420 * s), p)   # beard
    # eyes
    ey = 255; ew = {"wow": 34, "shout": 22, "grin": 26}.get(expr, 26)
    for ex in (195, 317):
        p.setColor(_c("#FFFFFF")); c.drawOval(skia.Rect((ex - ew - 6) * s, (ey - ew) * s, (ex + ew + 6) * s, (ey + ew) * s), p)
        p.setColor(_c("#2B1D14")); c.drawCircle((ex + 4) * s, (ey + 3) * s, ew * 0.55 * s, p)
        p.setColor(_c("#FFFFFF")); c.drawCircle((ex + 9) * s, (ey - 4) * s, ew * 0.18 * s, p)
    # brows
    st = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=11 * s, StrokeCap=skia.Paint.kRound_Cap)
    st.setColor(_c(_shade(hair, 0.8)))
    tilt = {"shout": 18, "smirk": -8}.get(expr, 0)
    c.drawLine(160 * s, (205 + tilt) * s, 228 * s, (205 - tilt * 0.3) * s, st)
    c.drawLine(284 * s, (205 - tilt * 0.3) * s, 352 * s, (205 + (tilt if expr != "smirk" else 10)) * s, st)
    # nose
    p.setColor(_c(_shade(skin, 0.85))); c.drawOval(skia.Rect(232 * s, 280 * s, 280 * s, 330 * s), p)
    # mouth
    p.setColor(_c("#5A1E1E"))
    if expr in ("shout", "wow"):
        r = skia.Rect(206 * s, 352 * s, 306 * s, 440 * s) if expr == "shout" else skia.Rect(226 * s, 360 * s, 286 * s, 420 * s)
        c.drawOval(r, p)
        p.setColor(_c("#E06C75")); c.drawOval(skia.Rect(r.left() + 15 * s, r.centerY(), r.right() - 15 * s, r.bottom() - 4 * s), p)
    else:
        path = skia.Path(); w = 70 if expr == "grin" else 55
        path.moveTo((256 - w) * s, 360 * s); path.quadTo(256 * s, (430 if expr != "smirk" else 400) * s, (256 + w) * s,
                                                        (360 if expr != "smirk" else 345) * s)
        path.close(); c.drawPath(path, p)
        if expr == "grin":
            p.setColor(_c("#FFFFFF")); c.drawRect(skia.Rect(205 * s, 360 * s, 307 * s, 378 * s), p)
    # cheeks
    p.setColor(_c("#FF6B6B", 60))
    c.drawCircle(160 * s, 330 * s, 30 * s, p); c.drawCircle(352 * s, 330 * s, 30 * s, p)
    img = surf.makeImageSnapshot().toarray()[..., :3]
    return np.ascontiguousarray(img[..., [2, 1, 0]])          # skia's snapshot is BGRA


def _square(img, size=512):
    h, w = img.shape[:2]; k = min(h, w)
    y0, x0 = (h - k) // 2, (w - k) // 2
    return cv2.resize(img[y0:y0 + k, x0:x0 + k], (size, size), interpolation=cv2.INTER_AREA)


def racers():
    files = sorted(f for f in glob.glob(os.path.join(S.FACES_DIR, "*"))
                   if f.lower().endswith((".jpg", ".jpeg", ".png", ".webp")))
    out = []
    for f in files[:S.MAX_RACERS]:
        img = cv2.imread(f, cv2.IMREAD_COLOR)
        if img is None:
            continue
        name = re.sub(r"^\d+[-_ ]+", "", os.path.splitext(os.path.basename(f))[0]).replace("_", " ")
        out.append((name, _square(img[..., ::-1])))
    if len(out) >= 2:
        return out
    return [(n, cartoon(sk, hc, st, ex, seed=i)) for i, (n, sk, hc, st, ex) in enumerate(S.CARTOON_RACERS)]


if __name__ == "__main__":
    os.makedirs(S.BUILD, exist_ok=True)
    rs = racers()
    sheet = np.concatenate([cv2.resize(f, (256, 256)) for _, f in rs], 1)
    cv2.imwrite(os.path.join(S.BUILD, "faces.png"), sheet[..., ::-1])
    print([n for n, _ in rs], "->", os.path.join(S.BUILD, "faces.png"))
