"""Bakes Blender's view transform (AgX, Medium High Contrast) into a 33^3 LUT over log-encoded linear RGB, so
plate pixels composited in numpy match what Cycles writes. Run once: python3 lut.py -> build/plates/agx_lut33.npy"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bpy
from PIL import Image
import settings as C
import scene as S

n = 33
sc = S.reset()
S.setup_cycles(sc, 64, 64)
sc.render.dither_intensity = 0.0
u = np.linspace(0, 1, n)
v = 2.0 ** (u * 14.0 - 10.0) - 2.0 ** -10
R, G, B = np.meshgrid(v, v, v, indexing='ij')
cols = np.stack([R, G, B], -1).reshape(-1, 3)
w, h = n * n, n
img = bpy.data.images.new("lutsrc", w, h, alpha=False, float_buffer=True)
img.colorspace_settings.name = 'Linear Rec.709'
px = np.ones((h, w, 4), np.float32)
px[..., :3] = cols.reshape(h, w, 3)[::-1]
img.pixels.foreach_set(px.ravel())
img.update()
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'RGB'
sc.render.image_settings.color_depth = '16'
os.makedirs(C.PLATES, exist_ok=True)
p = os.path.join(C.PLATES, 'lut_out.png')
img.save_render(p, scene=sc)
o = np.asarray(Image.open(p)).astype(np.float64)
o = o / (65535.0 if o.max() > 255 else 255.0)
lut = o.reshape(n, n, n, 3)
np.save(os.path.join(C.PLATES, f'agx_lut{n}.npy'), lut.astype(np.float32))
print('lut', lut.shape, lut.min(), lut.max(), 'mid grey ->', lut[n // 2, n // 2, n // 2])
