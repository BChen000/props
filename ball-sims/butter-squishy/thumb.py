"""No-text thumbnail from a rendered frame: zoomed toward the butter, a touch more contrast and warmth.
Run:  python3 thumb.py [frame]   -> build/out/thumb.png (1080x1920)"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageEnhance
import settings as C

f = int(sys.argv[1]) if len(sys.argv) > 1 else C.THUMB_FRAME
im = Image.open(os.path.join(C.FRAMES_DIR, f'f_{f:04d}.png')).convert('RGB')
W, H = im.size
z = C.THUMB_ZOOM
cx, cy = C.THUMB_CENTER[0] * W / 1080, C.THUMB_CENTER[1] * H / 1920
w, h = W / z, H / z
box = (max(0, cx - w / 2), max(0, cy - h / 2))
box = (min(box[0], W - w), min(box[1], H - h))
im = im.crop((int(box[0]), int(box[1]), int(box[0] + w), int(box[1] + h))).resize((W, H), Image.LANCZOS)
im = ImageEnhance.Contrast(im).enhance(1.08)
im = ImageEnhance.Color(im).enhance(1.10)
a = np.asarray(im).astype(np.float32)
yy, xx = np.mgrid[0:H, 0:W]
r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
a *= (1 - 0.22 * np.clip(r - 0.55, 0, 1) ** 1.5)[..., None]
os.makedirs(C.OUT, exist_ok=True)
Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(os.path.join(C.OUT, 'thumb.png'))
print('wrote', os.path.join(C.OUT, 'thumb.png'), 'from frame', f)
