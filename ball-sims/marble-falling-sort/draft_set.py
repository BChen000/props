"""Draws the empty rack (no marbles) at low resolution, to check the set, the camera or a studio colour in seconds:
    python3 draft_set.py 270 480 9 16 build/draft.png [AB|B|none]     (width, height, samples, ambient samples)
"""
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene as S
import tracers

w, h = int(sys.argv[1]), int(sys.argv[2])
ns, na = int(sys.argv[3]), int(sys.argv[4])
out = sys.argv[5]
shelves = tuple(sys.argv[6]) if len(sys.argv) > 6 and sys.argv[6] != "none" else (() if len(sys.argv) > 6 else ("A", "B"))
d = os.path.join(os.path.dirname(os.path.abspath(__file__)), "build", "prev")
os.makedirs(d, exist_ok=True)
S.build_mesh(shelves).write(os.path.join(d, "mesh.bin"))
S.write_scene(os.path.join(d, "scene.txt"), "mesh.bin", w, h, ns, na)
b = tracers.build("meshtrace", os.path.join(os.path.dirname(os.path.abspath(__file__)), "build"))
tracers.render_static(b, os.path.join(d, "scene.txt"), os.path.join(d, "g"), os.path.join(d, "g.log"),
                      deps=[os.path.join(d, "mesh.bin")])
L = sum(np.fromfile(os.path.join(d, f"g_{k}.f32"), np.float32).reshape(h, w, 3) for k in "DAO")
if os.path.exists(os.path.join(d, "g_GA.f32")):
    GA = np.fromfile(os.path.join(d, "g_GA.f32"), np.float32).reshape(h, w)
    GC = np.fromfile(os.path.join(d, "g_GC.f32"), np.float32).reshape(h, w, 3)
    L = L * (1 - GA[..., None]) + GC
sy, sx = np.mgrid[0:h, 0:w]
vig = S.vignette((sx + 0.5) / w, (sy + 0.5) / h)[..., None]
Image.fromarray((S.tonemap(L * vig) * 255 + 0.5).astype(np.uint8)).save(out)
print("saved", out)
