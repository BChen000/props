"""Pastes the per-frame crops onto the plate in frame order (feathered edges), so finished keys stay cracked.
Run:  python3 comp.py   -> build/frames/f_0000.png ..."""
import os, sys, json
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import settings as C

FEATHER = 12
os.makedirs(C.FRAMES, exist_ok=True)
cur = np.asarray(Image.open(os.path.join(C.CROPS, 'plate.png')).convert('RGB'), np.float32)
for f in range(C.N_FRAMES):
    js = os.path.join(C.CROPS, f'c_{f:04d}.json')
    box = json.load(open(js))
    for j, (x0, y0, x1, y1) in enumerate(box or []):
        crop = np.asarray(Image.open(os.path.join(C.CROPS, f'c_{f:04d}_{j}.png')).convert('RGB'), np.float32)
        h, w = crop.shape[:2]
        x1, y1 = x0 + w, y0 + h
        ry = np.minimum(np.arange(h) + 1, h - np.arange(h)).astype(np.float32)
        rx = np.minimum(np.arange(w) + 1, w - np.arange(w)).astype(np.float32)
        if y0 == 0: ry[:h // 2] = FEATHER
        if y1 >= C.HEIGHT: ry[h // 2:] = FEATHER
        if x0 == 0: rx[:w // 2] = FEATHER
        if x1 >= C.WIDTH: rx[w // 2:] = FEATHER
        m = np.clip(np.minimum(ry[:, None], rx[None, :]) / FEATHER, 0, 1)[..., None]
        cur[y0:y1, x0:x1] = cur[y0:y1, x0:x1] * (1 - m) + crop * m
    Image.fromarray(np.clip(cur + 0.5, 0, 255).astype(np.uint8)).save(os.path.join(C.FRAMES, f'f_{f:04d}.png'))
print('composited', C.N_FRAMES, 'frames')
