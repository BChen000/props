"""1280x720 thumbnail in the channel's comparison look: a Claude-orange top bar with the hook, one vertical strip
per run at the same moment (cream dividers), and each model's name outlined at the bottom of its strip.

  python3 thumbnail.py <clips_dir>      -> out/<name> thumbnail.jpg
Each model's "thumb" in comparison.json picks the frame (t, seconds), the centre (cx, cy, 0-1) and how much of the
frame's height fills the clear area between the bar and the names (zoom).
"""
import json
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
CONFIG = os.environ.get("CONFIG", os.path.join(HERE, "comparison.json"))
OUT = os.environ.get("OUT", os.path.join(HERE, "out"))
BUILD = os.environ.get("BUILD", os.path.join(HERE, "build"))
FONTS = os.environ.get("FONTS", os.path.join(HERE, "fonts"))
W, H = 1280, 720
GAP, TOP, BOT = 5, 140, 70
BAR = (217, 119, 87)
CREAM = (240, 238, 230)
TEXT = (250, 249, 245)
TEXT_SHADOW = (110, 45, 25)
NAME_STROKE = (140, 58, 32)
NAME_SIZE, TITLE_MAX = 78, 104


def anton(size):
    p = os.path.join(FONTS, "Anton-Regular.ttf")
    if not os.path.exists(p):
        p = "/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf"
    return ImageFont.truetype(p, size)


def main(clips):
    C = json.load(open(CONFIG))
    models = C["models"]
    n = len(models)
    sw = (W - (n - 1) * GAP) // n
    vh = H - TOP - BOT
    os.makedirs(BUILD, exist_ok=True); os.makedirs(OUT, exist_ok=True)
    canvas = Image.new("RGB", (W, H), CREAM)
    for k, m in enumerate(models):
        th = m["thumb"]
        p = os.path.join(BUILD, f"thumb{k}.png")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(th["t"]), "-i", os.path.join(clips, m["clip"]),
                        "-frames:v", "1", p], check=True)
        im = Image.open(p).convert("RGB")
        s = max(vh / (th["zoom"] * im.height), H / im.height)
        im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
        x0 = int(min(max(th["cx"] * im.width - sw / 2, 0), im.width - sw))
        y0 = int(min(max(th["cy"] * im.height - (TOP + vh / 2), 0), im.height - H))
        canvas.paste(ImageEnhance.Color(im.crop((x0, y0, x0 + sw, y0 + H))).enhance(1.15), (k * (sw + GAP), 0))
    canvas = canvas.convert("RGBA")
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    d.rectangle([0, 0, W, TOP], fill=BAR + (255,))
    d.rectangle([0, TOP - 6, W, TOP], fill=CREAM + (255,))
    for y in range(H - 170, H):
        d.line([(0, y), (W, y)], fill=(0, 0, 0, int(120 * ((y - (H - 170)) / 170) ** 1.6)))
    canvas.alpha_composite(ov)
    txt = C["thumbnail"]["text"]
    fs = TITLE_MAX
    while anton(fs).getlength(txt) > W - 70:
        fs -= 2
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((W / 2 + 4, TOP / 2 + 3), txt, font=anton(fs), fill=TEXT_SHADOW + (255,), anchor="mm")
    canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(1.2)))
    ImageDraw.Draw(canvas).text((W / 2, TOP / 2 - 1), txt, font=anton(fs), fill=TEXT, anchor="mm")
    for k, m in enumerate(models):
        cx = k * (sw + GAP) + sw / 2
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(sh).text((cx + 4, H - 47), m["short"], font=anton(NAME_SIZE), fill=(0, 0, 0, 230), anchor="mm",
                                stroke_width=5, stroke_fill=(0, 0, 0, 230))
        canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(3)))
        ImageDraw.Draw(canvas).text((cx, H - 52), m["short"], font=anton(NAME_SIZE), fill=TEXT, anchor="mm",
                                    stroke_width=5, stroke_fill=NAME_STROKE)
    out = os.path.join(OUT, C["name"] + " thumbnail.jpg")
    canvas.convert("RGB").save(out, quality=93)
    print(out)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(os.path.abspath(sys.argv[1]))
