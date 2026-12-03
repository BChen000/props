"""Draws the empty set (no marbles) at low resolution, to check a new set or studio colour before the full
path trace:  python3 draft_set.py 270 480 9 16 build/draft.png   (width, height, samples, ambient samples).
"""
import os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene as S
import tracers
from PIL import Image
w, h = int(sys.argv[1]), int(sys.argv[2])
ns, na = int(sys.argv[3]), int(sys.argv[4])
out = sys.argv[5]
d = os.path.join(os.path.dirname(os.path.abspath(__file__)), "build", "prev")
os.makedirs(d, exist_ok=True)
S.build_mesh().write(os.path.join(d, "mesh.bin"))
S.write_scene(os.path.join(d, "scene.txt"), "mesh.bin", w, h, ns, na)
b = tracers.build("meshtrace", os.path.join(os.path.dirname(os.path.abspath(__file__)), "build"))
tracers.render_static(b, os.path.join(d, "scene.txt"), os.path.join(d, "g"), os.path.join(d, "g.log"), deps=[os.path.join(d, "mesh.bin")])
D = np.fromfile(os.path.join(d, "g_D.f32"), np.float32).reshape(h, w, 3)
A = np.fromfile(os.path.join(d, "g_A.f32"), np.float32).reshape(h, w, 3)
O = np.fromfile(os.path.join(d, "g_O.f32"), np.float32).reshape(h, w, 3)
L = D + A + O
if os.path.exists(os.path.join(d, "g_GA.f32")):
    GA = np.fromfile(os.path.join(d, "g_GA.f32"), np.float32).reshape(h, w)
    GC = np.fromfile(os.path.join(d, "g_GC.f32"), np.float32).reshape(h, w, 3)
    L = L * (1 - GA[..., None]) + GC
sy, sx = np.mgrid[0:h, 0:w]
vig = S.vignette((sx + 0.5) / w, (sy + 0.5) / h)[..., None]
img = (S.tonemap(L * vig) * 255 + 0.5).astype(np.uint8)
Image.fromarray(img).save(out)
print("saved", out)
