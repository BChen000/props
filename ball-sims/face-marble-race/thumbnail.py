"""The thumbnails, each a real frame of the video at 1080x1920. By default it is the start grid, where every marble
still has its face turned to the camera; THUMB_SHOT=finish uses the photo finish under the arch instead (the top
two side by side a moment before the line, though the faces are mostly turned away by then).

    python3 thumbnail.py            -> build/thumbnail.jpg (no text, Marble Pop's default for Shorts)
                                       build/thumbnail_text.jpg ("WHO WINS?", for when a text hook is wanted)
                                       build/thumb_candidates.jpg (eight frames around the finish, to pick another)
    THUMB_SHOT=finish THUMB_T=-0.4 python3 thumbnail.py   the finish, this many seconds from the winner's line

Needs build/race.npz (python3 sim.py) and the fonts (get_fonts.py).
"""
import os

import numpy as np
import skia
from PIL import Image, ImageEnhance

import settings as C
import make_video as MV
import hud

THUMB_SHOT = C.env("THUMB_SHOT", "grid")
THUMB_T = C.env("THUMB_T", -0.25)
WORDS = (("WHO", (255, 255, 255)), ("WINS?", (255, 186, 120)))


def grade(rgb, gamma=0.9, color=1.15, contrast=1.06):
    a = (rgb.astype(np.float32) / 255.0) ** gamma
    im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
    return ImageEnhance.Contrast(ImageEnhance.Color(im).enhance(color)).enhance(contrast)


def race_still(t_from_win):
    G = MV.setup()
    k = int(round((G["t_win"] + t_from_win) * C.FPS))
    k = int(np.clip(k, 0, G["n_race"] - 1))
    return MV.race_frame(k)


def with_words(im):
    arr = np.dstack([np.asarray(im), np.full((C.H, C.W), 255, np.uint8)]).copy()
    c = skia.Surface(arr, colorType=skia.kRGBA_8888_ColorType).getCanvas()
    f = hud.font("Bold", 230.0)
    for j, (w, col) in enumerate(WORDS):
        x = (C.W - f.measureText(w)) / 2
        y = (300 + j * 240) * C.S
        sh = skia.Paint(AntiAlias=True, Color=skia.Color(8, 4, 16, 200), ImageFilter=skia.ImageFilters.Blur(14 * C.S, 14 * C.S))
        c.drawString(w, x + 8 * C.S, y + 12 * C.S, f, sh)
        st = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=22 * C.S,
                        StrokeJoin=skia.Paint.kRound_Join, Color=skia.Color(20, 10, 30))
        c.drawString(w, x, y, f, st)
        c.drawString(w, x, y, f, skia.Paint(AntiAlias=True, Color=hud.rgb(col)))
    return Image.fromarray(arr[:, :, :3])


def candidates():
    ts = np.linspace(-1.2, 0.4, 8)
    tiles = [Image.fromarray(race_still(t)).resize((270, 480)) for t in ts]
    sheet = Image.new("RGB", (270 * 4, 480 * 2))
    for i, im in enumerate(tiles):
        sheet.paste(im, ((i % 4) * 270, (i // 4) * 480))
    return sheet, ts


def main():
    os.makedirs(C.BUILD, exist_ok=True)
    MV.setup()
    base = grade(MV.race_frame(0) if THUMB_SHOT == "grid" else race_still(THUMB_T))
    base.save(os.path.join(C.BUILD, "thumbnail.jpg"), quality=93)
    with_words(base).save(os.path.join(C.BUILD, "thumbnail_text.jpg"), quality=93)
    sheet, ts = candidates()
    sheet.save(os.path.join(C.BUILD, "thumb_candidates.jpg"), quality=88)
    print("thumbnail.jpg, thumbnail_text.jpg, thumb_candidates.jpg (THUMB_T = " +
          ", ".join(f"{t:+.2f}" for t in ts) + ")")


if __name__ == "__main__":
    main()
