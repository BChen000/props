"""Removes the YouTube timestamp pill from the marble girl screenshot: un-blends the 64% black pill, inpaints the
white glyphs.  python3 tools/girl_clean.py screenshot.png clean.png
PILL is the pill's box in the 628x344 screenshot GJ sent; measure it again for another screenshot."""
import sys
import cv2
import numpy as np
from PIL import Image, ImageDraw

PILL = (514.6, 303.6, 621.4, 339.4)   # x0, y0, x1, y1 of the timestamp pill
ALPHA = 0.64                          # its black opacity
SRC, DST = (sys.argv[1], sys.argv[2]) if len(sys.argv) > 2 else ("src.png", "clean.png")

src = np.asarray(Image.open(SRC).convert("RGB")).astype(np.float32)
H, W = src.shape[:2]
SS = 8
m = Image.new("L", (W * SS, H * SS), 0)
ImageDraw.Draw(m).rounded_rectangle(tuple(v * SS for v in PILL), 5 * SS, fill=255)
m = np.asarray(m.resize((W, H), Image.BOX)).astype(np.float32) / 255.0
A = ALPHA
bg = src / (1 - A * m[..., None])
lum = src.mean(-1)
txt = (m > 0.5) & (lum > 24)
txt = cv2.dilate(txt.astype(np.uint8), np.ones((3, 3), np.uint8), iterations=1)
out = np.clip(bg, 0, 255).astype(np.uint8)
out = cv2.inpaint(out, txt, 4, cv2.INPAINT_TELEA)
# soften the seam of the pill outline
band = ((m > 0.02) & (m < 0.98)).astype(np.uint8)
band = cv2.dilate(band, np.ones((3, 3), np.uint8))
blur = cv2.GaussianBlur(out, (5, 5), 1.0)
out = np.where(band[..., None] > 0, blur, out)
Image.fromarray(out).save(DST)
