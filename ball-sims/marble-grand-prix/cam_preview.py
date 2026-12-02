"""Quick low-res previews of candidate cameras: python3 cam_preview.py name1,name2 ...  -> build/look/cams.jpg
Candidates live in NEW below (merged into scene.CAMS for the preview). Draws the track centre line and labels the
marble radius in output pixels at zoom 1."""
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

import scene
import track as T
from scene import P

NEW = {}


def head(sec, off, back, h=4.0, d=0.0, fov=26.0, th=1.0):
    """Camera above the track at sec+off, looking back `back` units toward oncoming marbles."""
    return (tuple(P(sec, off, d, h)), tuple(P(sec, off - back, 0.0, th)), fov)


NEW["launch_head"] = head("launch", 58, 28, h=4.5, fov=24)
NEW["rainbow_low"] = ((71.0, 16.0, 2.0), (56.5, 14.2, -1.0), 30.0)
NEW["cork_exit"] = head("rainbow", 16, 22, h=3.6, d=1.2, fov=34, th=3.0)
NEW["bowl_low"] = ((6.0, 12.0, 31.0), (-6.0, 9.6, 16.0), 30.0)
NEW["chicane_head"] = head("underpass", 26, 30, h=4.0, fov=24)
NEW["esses_head"] = head("esses", 26, 22, h=3.8, fov=26)
NEW["hairpin_out"] = ((-38.0, 41.0, -33.0), (-25.0, 38.0, -33.0), 34.0)
NEW["summit_low"] = (tuple(P("summit", 14, -12.0, 3.0)), tuple(P("summit", 20, 0.0, 1.2)), 30.0)

NEW["bowl_in"] = ((-2.0, 12.5, 9.0), (-4.0, 9.4, 18.0), 34.0)
NEW["bowl_head"] = head("bowl", 36, 26, h=4.2, fov=26)
NEW["cork_in"] = ((47.0, 22.0, -10.0), (57.0, 21.0, -8.0), 40.0)
NEW["cork_head"] = head("corkscrew", 60, 20, h=4.0, fov=30)
NEW["rainbow_tail"] = head("rainbow", 24, 22, h=4.0, fov=26)
NEW["hairpin_head"] = head("hairpin", 34, 26, h=4.0, fov=28)
NEW["wide_left_t"] = ((-150.0, 115.0, 125.0), (22.0, 14.0, -22.0), 25.0)
NEW["wide_back"] = ((215.0, 160.0, -190.0), (30.0, 12.0, -20.0), 34.0)
NEW["lastchance_head"] = head("summit", 4, 24, h=3.6, fov=28)


def preview(name, w=640, h=360):
    cam = NEW.get(name, scene.CAMS.get(name))
    scene.CAMS[name] = cam
    os.makedirs("build/prev", exist_ok=True)
    st = f"build/prev/{name}.txt"
    scene.write_scene(st, name, os.path.abspath("build/set.bin"), w, h, 1, 1)
    subprocess.run(["./gptrace", st, f"build/prev/{name}"], check=True, stdout=subprocess.DEVNULL)
    im = Image.open(f"build/prev/{name}_preview.ppm").convert("RGB")
    for suf in ("D.f32", "A.f32", "O.f32", "Z.f32", "N.f32", "GA.f32", "GC.f32", "GZ.f32", "I.u8"):
        try:
            os.remove(f"build/prev/{name}_{suf}")
        except FileNotFoundError:
            pass
    d = ImageDraw.Draw(im)
    pos, tgt, fov = cam
    ss = np.arange(0, T.LENGTH, 2.0)
    pts = T.point(ss, np.zeros(len(ss)), np.ones(len(ss)))
    x, y, zc = scene.project(name, pts.T if False else pts, w, h) if False else _proj(cam, pts, w, h)
    th = math.tan(math.radians(fov) / 2)
    foc = (h / 2) / th
    best = []
    for k in range(len(ss)):
        if zc[k] > 1 and 0 <= x[k] < w and 0 <= y[k] < h:
            d.point((x[k], y[k]), fill=(255, 255, 0))
            r_out = foc / zc[k] * (1080 / h)
            best.append((r_out, ss[k]))
    if best:
        rs = [b[0] for b in best]
        txt = f"{name} fov{fov:.0f} r_out {min(rs):.0f}-{max(rs):.0f}px s {min(b[1] for b in best):.0f}-{max(b[1] for b in best):.0f}"
    else:
        txt = f"{name}: track not in view"
    d.rectangle((0, 0, w, 16), fill=(0, 0, 0))
    d.text((4, 2), txt, fill=(255, 255, 255))
    return im


def _proj(cam, p, w, h):
    pos, fwd, right, up = scene.look_at(*cam[:2])
    th = math.tan(math.radians(cam[2]) / 2)
    dv = p - pos
    zc = dv @ fwd
    nx = (dv @ right) / (zc * th * (w / h))
    ny = (dv @ up) / (zc * th)
    return (nx + 1) * 0.5 * w, (1 - ny) * 0.5 * h, zc


if __name__ == "__main__":
    names = sys.argv[1].split(",") if len(sys.argv) > 1 else list(NEW)
    ims = [preview(n) for n in names]
    cols = 3
    rows = (len(ims) + cols - 1) // cols
    sheet = Image.new("RGB", (640 * cols, 360 * rows))
    for i, im in enumerate(ims):
        sheet.paste(im, ((i % cols) * 640, (i // cols) * 360))
    sheet.save("build/look/cams.jpg", quality=88)
    print("ok", len(ims))
