"""face_atlas: the marble girl's painted features, drawn with skia like the paint on a vinyl figure, in the style of
GJ's lofi art: her eyes are bold closed lash curves with thick lashes at the outer corner, her mouth a tiny smile
line, both painted on her smooth 3D face (build_girl.py projects them onto the head).
  eyes.png    one cell per eye state (settings.EYES), drawn for her left eye (outer corner on the right)
  mouths.png  one cell per mouth shape (settings.MOUTHS)
Cells are CELL px square and cover settings.FACE['eye_cell'] / ['mouth_cell'] metres of face, centred on the
feature (parts.face_uvs projects them).

  python face_atlas.py [--sheet]     -> build/face/eyes.png, mouths.png (+ sheet.png)
"""
import os
import sys

import numpy as np
import skia

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from settings import EYES, MOUTHS, PAL  # noqa: E402

OUT = os.environ.get('FACE_DIR', os.path.join(HERE, 'build', 'face'))
CELL = 1024
S = CELL / 512.0          # drawing below is in 512-px units


def col(name, a=255):
    r, g, b = PAL[name]
    return skia.Color(r, g, b, a)


def stroke(c, w):
    p = skia.Paint(AntiAlias=True, Color=c)
    p.setStyle(skia.Paint.kStroke_Style)
    p.setStrokeWidth(w * S)
    p.setStrokeCap(skia.Paint.kRound_Cap)
    p.setStrokeJoin(skia.Paint.kRound_Join)
    return p


def fill(c):
    return skia.Paint(AntiAlias=True, Color=c)


def canvas():
    surf = skia.Surface(CELL, CELL)
    cv = surf.getCanvas()
    cv.clear(skia.Color(0, 0, 0, 0))
    cv.scale(S, S)
    return surf, cv


def to_np(surf):
    img = surf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType)
    a = img[..., 3:4].astype(np.float32) / 255.0
    rgb = np.where(a > 0, img[..., :3] / np.maximum(a, 1e-6), 0).clip(0, 255)
    return np.concatenate([rgb, img[..., 3:4]], -1).astype(np.uint8)


def tapered(cv, pts, w0, w1, c, n=48, cap=0.35, round_ends=False):
    """A brush stroke along a cubic (4 points), width w0 -> w1 (px at 512), as a filled outline; a smaller `cap`
    keeps the ends blunt (round-ended ink lines like the art's eyes)."""
    p0, p1, p2, p3 = [np.array(p, float) for p in pts]
    t = np.linspace(0, 1, n)[:, None]
    P = (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t * t * p2 + t ** 3 * p3
    D = 3 * (1 - t) ** 2 * (p1 - p0) + 6 * (1 - t) * t * (p2 - p1) + 3 * t * t * (p3 - p2)
    N = np.stack([-D[:, 1], D[:, 0]], 1)
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
    tt = t[:, 0]
    w = (w0 + (w1 - w0) * tt) * np.sin(np.pi * np.clip(tt * 0.92 + 0.04, 0, 1)) ** cap / 2
    L = P + N * w[:, None]
    R = P - N * w[:, None]
    path = skia.Path()
    path.moveTo(*L[0])
    for q in L[1:]:
        path.lineTo(*q)
    for q in R[::-1]:
        path.lineTo(*q)
    path.close()
    cv.drawPath(path, fill(c))
    if round_ends:                                      # ink lines end round, like the art's
        for i in (0, -1):
            cv.drawCircle(float(P[i, 0]), float(P[i, 1]), float(w[i]), fill(c))


# --------------------------------------------------------------------------- eyes (cell centre = eye centre)
def closed(cv, droop=1.0, flick=True, w=50.0):
    """The lofi art's closed eye: a bold ink curve dipping down like a smile, its outer end hooking up, and two thick
    lashes reaching out from the outer corner. Drawn for her left eye (outer corner on the right)."""
    ink = col('lash')
    d = droop
    tapered(cv, [(108, 236 - 4 * d), (166, 236 + 78 * d), (318, 236 + 90 * d), (388, 236 - 26 * d)], w * 0.84, w, ink,
            cap=0.12, round_ends=True)
    if flick:
        for (xa, ya), (xb, yb), wl in (((364, 236 - 4 * d), (452, 236 - 26 * d), 0.70),
                                       ((350, 236 + 28 * d), (440, 236 + 22 * d), 0.64)):
            tapered(cv, [(xa, ya), (xa + (xb - xa) * 0.35, ya + (yb - ya) * 0.30 - 4),
                         (xa + (xb - xa) * 0.70, ya + (yb - ya) * 0.66 - 4), (xb, yb)], w * wl, w * wl * 0.62, ink,
                    cap=0.12, round_ends=True)


def happy(cv, w=50.0):
    """^ : a joyful closed eye, arching up, one thick lash at the outer corner."""
    ink = col('lash')
    x0, x1, y0 = 116, 396, 292
    tapered(cv, [(x0, y0 + 4), (x0 + 72, y0 - 84), (x1 - 82, y0 - 86), (x1, y0 - 2)], w * 0.84, w, ink, cap=0.12,
            round_ends=True)
    tapered(cv, [(x1 - 14, y0 - 22), (x1 + 16, y0 - 30), (x1 + 44, y0 - 40), (x1 + 70, y0 - 52)], w * 0.66, w * 0.42,
            ink, cap=0.12, round_ends=True)


def opened(cv, scale=1.0):
    """A small dark glossy eye (for a surprised beat): a tall oval with a glint, lashes on top."""
    ink = col('lash')
    cx, cy = 256, 262
    rx, ry = 54 * scale, 70 * scale
    sh = skia.GradientShader.MakeLinear([(cx, cy - ry), (cx, cy + ry)], [col('pupil'), col('iris'), col('iris_lo')],
                                        [0.0, 0.55, 1.0])
    cv.drawOval(skia.Rect.MakeLTRB(cx - rx, cy - ry, cx + rx, cy + ry), skia.Paint(AntiAlias=True, Shader=sh))
    cv.drawOval(skia.Rect.MakeXYWH(cx + rx * 0.12, cy - ry * 0.62, rx * 0.52, ry * 0.46), fill(skia.Color(255, 255, 255)))
    cv.drawCircle(cx - rx * 0.38, cy + ry * 0.42, rx * 0.14, fill(skia.Color(255, 255, 255, 220)))
    tapered(cv, [(cx - 120, cy - ry * 0.55), (cx - 60, cy - ry - 26), (cx + 60, cy - ry - 28), (cx + 128, cy - ry * 0.45)],
            16, 26, ink, cap=0.2)
    tapered(cv, [(cx + 122, cy - ry * 0.46), (cx + 138, cy - ry * 0.64), (cx + 152, cy - ry * 0.84),
                 (cx + 164, cy - ry * 1.04)], 20, 5, ink, cap=0.25)


def eye_cells():
    cells = []
    for st in EYES:
        surf, cv = canvas()
        if st == 'closed':
            closed(cv)
        elif st == 'sleepy':
            closed(cv, droop=0.55)
        elif st == 'happy':
            happy(cv)
        elif st == 'open':
            opened(cv)
        elif st == 'wide':
            opened(cv, 1.18)
        elif st == 'squeeze':
            tapered(cv, [(150, 226), (220, 256), (290, 268), (360, 260)], 22, 30, col('lash'), cap=0.2, round_ends=True)
            tapered(cv, [(150, 304), (220, 284), (290, 278), (360, 272)], 18, 26, col('lash'), cap=0.2, round_ends=True)
        cells.append(to_np(surf))
    return cells


# --------------------------------------------------------------------------- mouths (cell centre = mouth centre)
def mouth_cells():
    cells = []
    lip, inside, tongue = col('lip'), col('mouth'), col('tongue')
    for st in MOUTHS:
        surf, cv = canvas()
        cx, cy = 256, 256
        if st in ('smile', 'neutral', 'frown', 'mbp', 'smirk'):
            curve = dict(smile=26, neutral=6, frown=-22, mbp=4, smirk=14)[st]
            hw = dict(smile=98, neutral=66, frown=70, mbp=70, smirk=88)[st]
            pts = [(cx - hw, cy - curve * 0.5), (cx - hw * 0.4, cy + curve), (cx + hw * 0.4, cy + curve),
                   (cx + hw, cy - curve * 0.5)]
            if st == 'smirk':
                pts = [(cx - hw, cy + 4), (cx - 20, cy + 18), (cx + hw * 0.5, cy + 10), (cx + hw, cy - 26)]
            tapered(cv, pts, 11, 17 if st != 'mbp' else 19, lip)
        else:
            # open shapes: a filled dark-red mouth with a soft lip-coloured edge and a hint of tongue
            spec = dict(aa=(70, 18, 74, 0.0), ee=(84, 10, 34, 0.0), oh=(44, 40, 52, 1.0), oo=(28, 26, 32, 1.0),
                        grin=(96, 6, 82, 0.0), gasp=(52, 56, 70, 1.0), talk=(62, 12, 48, 0.0), fv=(70, 8, 22, 0.0),
                        ch=(56, 16, 36, 0.6))[st]
            hw, top, bot, rnd = spec
            p = skia.Path()
            if rnd >= 1.0:
                p.addOval(skia.Rect.MakeLTRB(cx - hw, cy - top, cx + hw, cy + bot))
            else:
                k = 0.5 + 0.4 * rnd
                p.moveTo(cx - hw, cy - top * 0.2)
                p.cubicTo(cx - hw * k, cy - top, cx + hw * k, cy - top, cx + hw, cy - top * 0.2)
                p.cubicTo(cx + hw * 0.85, cy + bot * 0.9, cx - hw * 0.85, cy + bot * 0.9, cx - hw, cy - top * 0.2)
                p.close()
            cv.drawPath(p, fill(inside))
            cv.save()
            cv.clipPath(p, doAntiAlias=True)
            cv.drawOval(skia.Rect.MakeLTRB(cx - hw * 0.7, cy + bot * 0.35, cx + hw * 0.7, cy + bot * 1.25), fill(tongue))
            if st in ('ee', 'grin', 'fv', 'talk'):
                cv.drawRect(skia.Rect.MakeLTRB(cx - hw, cy - top - 10, cx + hw, cy - top + max(10, top * 0.9)),
                            fill(col('teeth')))
            cv.restore()
            cv.drawPath(p, stroke(lip, 5))
        cells.append(to_np(surf))
    return cells


def save(img, name):
    from PIL import Image
    os.makedirs(OUT, exist_ok=True)
    Image.fromarray(img, 'RGBA').save(os.path.join(OUT, name))


def build():
    save(np.concatenate(eye_cells(), 1), 'eyes.png')
    save(np.concatenate(mouth_cells(), 1), 'mouths.png')
    return OUT


def sheet():
    from PIL import Image
    skin = np.array(PAL['skin'], float) / 255
    rows = []
    for cells in (eye_cells(), mouth_cells()):
        tiles = []
        for c in cells:
            c = c.astype(float) / 255
            img = np.ones((CELL, CELL, 3)) * skin
            tiles.append(img * (1 - c[..., 3:]) + c[..., :3] * c[..., 3:])
        rows.append(np.concatenate(tiles, 1))
    w = max(r.shape[1] for r in rows)
    rows = [np.concatenate([r, np.ones((r.shape[0], w - r.shape[1], 3))], 1) for r in rows]
    out = (np.concatenate(rows, 0) * 255).astype(np.uint8)
    Image.fromarray(out).resize((out.shape[1] // 8, out.shape[0] // 8), Image.LANCZOS).save(os.path.join(OUT, 'sheet.png'))


if __name__ == '__main__':
    print('wrote', build())
    if '--sheet' in sys.argv:
        sheet()
