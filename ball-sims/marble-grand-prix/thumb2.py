"""Thumbnail candidates (1280x720, no overlays): the gold marble stalled just short of the finish line."""
import os
import sys
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter
import frames as FR
import track as T
from director import project_many

W_ = FR.World()


def shot(cam, t, z, name, focus=(3,), line_w=0.45, dy=0.0, dx=0.0):
    comp = FR.make_comp(cam, "")
    can = comp.render(0.0, W_.marbles(t, rate=0.05))
    f = int(round(t * 150))
    P = W_.pos[f][list(focus)]
    x, y, _ = project_many(cam, P)
    gx, gy = float(np.mean(x)), float(np.mean(y))
    L = T.point(np.array([T.FINISH_S]), np.array([0.0]), np.array([0.0]))
    lx, ly, _ = project_many(cam, L)
    cx = (1 - line_w) * gx + line_w * float(lx[0]) + dx
    cy = (1 - line_w) * gy + line_w * float(ly[0]) + dy
    w, h = 2880 / z, 1620 / z
    cx = min(max(cx, w / 2), 2880 - w / 2)
    cy = min(max(cy, h / 2), 1620 - h / 2)
    out = FR.crop_out(can, cx, cy, z, 1280, 720)
    im = Image.fromarray(out)
    im = ImageEnhance.Color(im).enhance(1.3)
    im = ImageEnhance.Contrast(im).enhance(1.12)
    im = ImageEnhance.Brightness(im).enhance(1.06)
    a = np.asarray(im).astype(np.float32)
    yy, xx = np.mgrid[0:720, 0:1280].astype(np.float32)
    v = ((xx - 640) / 640) ** 2 + ((yy - 360) / 360) ** 2
    a *= (1 - 0.22 * np.clip(v, 0, 1.5) ** 1.4)[..., None]
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).filter(ImageFilter.UnsharpMask(1.2, 60, 2))
    os.makedirs("build/thumbs", exist_ok=True)
    im.save(f"build/thumbs/{name}.jpg", quality=93)
    return im


if __name__ == "__main__":
    c = [("finish_headon", 321.30, 2.2, "c1", (3,), 0.35),
         ("finish_headon", 321.42, 1.8, "c2", (3,), 0.45),
         ("summit_side", 321.38, 2.2, "c3", (3,), 0.5),
         ("finish_headon", 320.90, 2.0, "c4", (3,), 0.4),
         ("lastchance_head", 318.45, 1.6, "c5", (3,), 0.0),
         ("finish_headon", 323.95, 1.6, "c6", (3, 2), 0.2)]
    ims = [shot(cam, t, z, n, foc, lw) for cam, t, z, n, foc, lw in c]
    sheet = Image.new("RGB", (1280, 720 * 3 // 2))
    for i, im in enumerate(ims):
        sheet.paste(im.resize((640, 360)), ((i % 2) * 640, (i // 2) * 360))
    sheet.save("build/thumbs/candidates.jpg", quality=88)
