"""Contact sheets of the 3D models, rendered with ../lowpoly-gl (no Blender, no GPU).

  python3 sheet.py                         -> build/sheets/<pack>.png for every pack
  python3 sheet.py detective               -> one pack
  python3 sheet.py --models fedora,safe    -> just these, build/sheets/pick.png
  python3 sheet.py --flat                  -> every face shaded flat, as the Story Time 3D episodes shade

Glass can't be drawn see-through by lowpoly-gl, so each cell is rendered twice, with and without the glass parts,
and the two are blended where the glass is.
"""
import math
import os
import sys
import time

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "lowpoly-gl"))
import models3d as M3                                        # noqa: E402
from models3d.adapters import lowpoly_parts, lowpoly_items   # noqa: E402

# ===================================================================== SETTINGS (shipped values)
OUT = os.environ.get("SHEET_DIR", os.path.join(HERE, "build", "sheets"))
CELL = (360, 360)            # px per model in the sheet (rendered at SS x this, then shrunk)
SS = 2
COLS = int(os.environ.get("SHEET_COLS", "4"))
AZ, EL = 32.0, 24.0          # camera: degrees to the right of the front (-Y) and above the horizon
FOV = 30.0
GLASS_MIX = 0.38             # how much of the glass surface shows over what's behind it
BG_TOP, BG_BOT = (0.17, 0.19, 0.23), (0.32, 0.34, 0.38)   # sRGB, the cell background gradient
FLOOR = (0.33, 0.35, 0.39)   # linear floor colour
LABEL = (226, 230, 236)
POST = dict(exposure=1.05, bloom=0.18, vignette=0.18, grain=0.0, sat=1.0)
# ================================================================= END SETTINGS

FLOOR_PART = "floor_disc"


def add_floor(r):
    disc = M3.core.cylinder(1.0, 0.001, 64, z0=-0.001)
    fp, _ = lowpoly_parts(_one(disc, "white_matte"), prefix="floor_")
    r.add_meshes({FLOOR_PART: list(fp.values())[0]})


def _font(size):
    import matplotlib
    path = os.path.join(os.path.dirname(matplotlib.__file__), "mpl-data", "fonts", "ttf", "DejaVuSans-Bold.ttf")
    return ImageFont.truetype(path, size)


def frame_camera(model, w, h, az=AZ, el=EL, fov=FOV, fill=0.82):
    lo, hi = model.bounds()
    c = (lo + hi) / 2
    a, e = math.radians(az), math.radians(el)
    d = np.array([math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)])
    # fit the 8 bounding-box corners: distance where every corner projects inside fill * frame
    fy = math.tan(math.radians(fov) / 2)
    fx = fy * w / h
    fwd = -d
    right = np.cross(fwd, [0, 0, 1.0])
    right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    corners = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]) - c
    best = 0.0
    for p in corners:
        px, py, pz = p @ right, p @ up, p @ fwd
        best = max(best, abs(px) / (fx * fill) - pz, abs(py) / (fy * fill) - pz)
    dist = max(best, 1e-3) * 1.02
    return dict(eye=tuple(c + d * dist), target=tuple(c), fov=fov, near=dist * 0.02, far=dist * 20), c, dist


def lights_for(c, dist):
    key_pos = c + np.array([-0.55, -0.75, 1.25]) * dist
    return [
        dict(type="spot", pos=tuple(key_pos), dir=tuple(c - key_pos), col=(1.0, 0.96, 0.9), energy=2.6 * dist ** 2,
             outer=34, inner=24, shadow=True, soft=2.2, sh_fov=62, range=dist * 6, sh_near=dist * 0.2,
             sh_far=dist * 4),
        dict(type="point", pos=tuple(c + np.array([0.9, -0.5, 0.35]) * dist), col=(0.55, 0.65, 0.85),
             energy=0.9 * dist ** 2, range=dist * 5, spec=0.5),
        dict(type="point", pos=tuple(c + np.array([0.2, 1.2, 0.8]) * dist), col=(0.9, 0.85, 0.8),
             energy=0.7 * dist ** 2, range=dist * 5, spec=0.8),
    ]


def render_model(r, model, w, h, flat=False, cache=None):
    import post
    key = id(model)
    if cache is not None and key in cache:
        entries = cache[key]
    else:
        parts, entries = lowpoly_parts(model, prefix=f"m{key}_", smooth=not flat)
        r.add_meshes(parts)
        if cache is not None:
            cache[key] = entries
    cam, c, dist = frame_camera(model, w, h)
    lo, hi = model.bounds()
    S = np.diag([dist * 3, dist * 3, 1.0, 1.0])
    S[:2, 3] = c[:2]
    S[2, 3] = lo[2]
    floor = (FLOOR_PART, S, dict(spec=0.05, tint=FLOOR, cast=False))
    env = dict(amb_top=(0.28, 0.3, 0.34), amb_bot=(0.09, 0.09, 0.1), bg=(0, 0, 0))
    lights = lights_for(c, dist)
    items = lowpoly_items(model, entries)
    img = r.render(items + [floor], cam, lights, env)
    glass = [e for e in entries if e[2].glass > 0.7]
    if glass:
        img2 = r.render(lowpoly_items(model, entries, skip_glass=True) + [floor], cam, lights, env)
        is_glass = np.abs(img[..., 3] - img2[..., 3]) > 1e-4
        mix = np.where(is_glass[..., None], GLASS_MIX, 1.0)
        img[..., :3] = img[..., :3] * mix + img2[..., :3] * (1 - mix)
        img[..., 3] = np.where(is_glass, img2[..., 3], img[..., 3])
    rgb = post.finish(img, POST)
    a = (img[..., 3] < 999).astype(np.float32)
    return rgb, a


def _one(mesh, material):
    m = M3.Model("floor")
    m.add(mesh, material)
    return m


def background(w, h):
    t = np.linspace(0, 1, h)[:, None, None]
    top, bot = np.array(BG_TOP) * 255, np.array(BG_BOT) * 255
    return np.broadcast_to(top * (1 - t) + bot * t, (h, w, 3)).astype(np.float32)


def sheet(models, title, path, flat=False, cols=COLS):
    from glr import Renderer
    w, h = CELL[0] * SS, CELL[1] * SS
    r = Renderer(w, h, msaa=4, shadow=2048)
    add_floor(r)
    rows = math.ceil(len(models) / cols)
    head = 70
    W, H = cols * CELL[0], rows * CELL[1] + head
    canvas = Image.new("RGB", (W, H), tuple(int(c * 255) for c in BG_TOP))
    dr = ImageDraw.Draw(canvas)
    dr.text((24, 18), title, font=_font(30), fill=LABEL)
    f = _font(17)
    t0 = time.time()
    for i, m in enumerate(models):
        rgb, a = render_model(r, m, w, h, flat)
        bg = background(w, h)
        cell = rgb.astype(np.float32) * a[..., None] + bg * (1 - a[..., None])
        im = Image.fromarray(cell.clip(0, 255).astype(np.uint8)).resize(CELL, Image.LANCZOS)
        x, y = (i % cols) * CELL[0], (i // cols) * CELL[1] + head
        canvas.paste(im, (x, y))
        sz = m.size()
        band = Image.new("RGBA", (CELL[0], 34), (18, 20, 26, 150))
        canvas.paste(band, (x, y), band)
        canvas.paste(band, (x, y + CELL[1] - 30), band)
        dr.text((x + 10, y + 7), m.name, font=f, fill=LABEL)
        dr.text((x + 10, y + CELL[1] - 24), f"{sz[0]:.2f} x {sz[1]:.2f} x {sz[2]:.2f} m", font=_font(14),
                fill=(196, 202, 212))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    canvas.save(path, optimize=True)
    print(f"{path}: {len(models)} models in {time.time() - t0:.1f} s")
    return path


def main():
    args = sys.argv[1:]
    flat = "--flat" in args
    args = [a for a in args if a != "--flat"]
    if args[:1] == ["--models"]:
        names = args[1].split(",")
        sheet([M3.build(n) for n in names], "pick", os.path.join(OUT, "pick.png"), flat)
        return
    packs = args or M3.packs()
    for p in packs:
        names = M3.names(p)
        sheet([M3.build(n) for n in names], f"{p} ({len(names)})", os.path.join(OUT, f"{p}.png"), flat)


if __name__ == "__main__":
    main()
