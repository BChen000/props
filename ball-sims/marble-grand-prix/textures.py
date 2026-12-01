"""Post-processing of a traced G-buffer: edge-aware denoise of the key and sky layers, then painted textures
(wood floor and Marble Pop rug, trackside boards, the Grand Prix poster, the night sky in the round window).
Writes D/A/O/N/GA/GC as float16 (.f16) next to the float32 layers and deletes those.

    python3 textures.py <camera> [<camera> ...]
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy.ndimage import map_coordinates

import scene
import set_mesh
import marbles as MB

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.environ.get("MGP_FONT", os.path.join(HERE, "..", "marble-raytrace-kit", "fonts", "Montserrat[wght].ttf"))


def font(size, wght=800):
    f = ImageFont.truetype(FONT, size)
    try:
        f.set_variation_by_axes([wght])
    except Exception:
        pass
    return f


def lin(img):
    a = np.asarray(img, np.float32)[..., :3] / 255.0
    return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)


# ------------------------------------------------------------------ texture images
def _centered(d, xy, text, f, fill, stroke=0, sfill=None):
    bb = d.textbbox((0, 0), text, font=f, stroke_width=stroke)
    w, h = bb[2] - bb[0], bb[3] - bb[1]
    d.text((xy[0] - w / 2 - bb[0], xy[1] - h / 2 - bb[1]), text, font=f, fill=fill, stroke_width=stroke,
           stroke_fill=sfill)


def board_image_v1(k, W=1480, H=400):
    im = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(im)
    if k == 0:
        d.rectangle((0, 0, W, H), fill=(226, 30, 44))
        for i in range(-6, 14):
            x = i * 130
            d.polygon([(x, H), (x + 60, H), (x + 260, 0), (x + 200, 0)], fill=(255, 212, 40) if i % 2 else (255, 236, 220))
        d.rounded_rectangle((70, 50, W - 70, H - 50), 40, fill=(226, 30, 44))
        icon = Image.fromarray(MB.render_icon(16, 230, rot=0.5))
        im.paste(icon, (110, 85), icon)
        _centered(d, (W / 2 + 150, H / 2), "MARBLE POP", font(146, 900), (255, 255, 255), 7, (120, 10, 20))
    elif k == 1:
        sq = 50
        for y in range(0, H, sq):
            for x in range(0, W, sq):
                d.rectangle((x, y, x + sq, y + sq), fill=(20, 20, 26) if (x // sq + y // sq) % 2 else (246, 246, 250))
        d.rounded_rectangle((150, 70, W - 150, H - 70), 36, fill=(20, 18, 30))
        _centered(d, (W / 2, H / 2), "GRAND PRIX", font(170, 900), (255, 212, 40))
    elif k == 2:
        d.rectangle((0, 0, W, H), fill=(92, 52, 170))
        for i in range(7):
            icon = Image.fromarray(MB.render_icon([2, 1, 10, 3, 6, 15, 14][i], 150, rot=i))
            im.paste(icon, (40 + i * 205, 210), icon)
        _centered(d, (W / 2, 110), "PICK YOUR MARBLE!", font(140, 900), (255, 255, 255))
    elif k == 3:
        d.rectangle((0, 0, W, H), fill=(36, 172, 170))
        _centered(d, (W / 2, H / 2 - 10), "THE POP TUBE", font(160, 900), (255, 255, 255), 6, (10, 90, 90))
    elif k == 4:
        d.rectangle((0, 0, W, H), fill=(255, 196, 40))
        d.polygon([(70, H - 60), (230, 90), (390, H - 60)], fill=(92, 52, 170))
        d.polygon([(190, 160), (230, 90), (270, 160)], fill=(255, 255, 255))
        _centered(d, (W / 2 + 150, H / 2), "SUMMIT HILL", font(160, 900), (40, 24, 70))
    else:
        cols = [(232, 52, 60), (255, 140, 40), (255, 210, 40), (80, 200, 90), (60, 150, 240), (140, 80, 220)]
        bh = H / len(cols)
        for i, c in enumerate(cols):
            d.rectangle((0, i * bh, W, (i + 1) * bh), fill=c)
        d.rounded_rectangle((120, 60, W - 120, H - 60), 40, fill=(255, 255, 255))
        _centered(d, (W / 2, H / 2), "RAINBOW DROP", font(150, 900), (60, 40, 110))
    return im


def poster_image_v1(W=900, H=1270):
    im = Image.new("RGB", (W, H), (36, 24, 74))
    d = ImageDraw.Draw(im)
    for i in range(14):
        d.ellipse((W / 2 - 900 + i * 60, -400 + i * 60, W / 2 + 900 - i * 60, 1400 - i * 60),
                  outline=(48 + i * 3, 30 + i * 2, 96 + i * 4), width=30)
    _centered(d, (W / 2, 150), "MARBLE", font(150, 900), (255, 255, 255))
    _centered(d, (W / 2, 300), "POP", font(210, 900), (255, 212, 40), 6, (150, 20, 40))
    big = Image.fromarray(MB.render_icon(16, 420, rot=0.4))
    im.paste(big, (W // 2 - 210, 400), big)
    sq = 45
    for y in range(0, 2):
        for x in range(0, W // sq + 1):
            d.rectangle((x * sq, 870 + y * sq, x * sq + sq, 870 + y * sq + sq),
                        fill=(20, 20, 26) if (x + y) % 2 else (246, 246, 250))
    _centered(d, (W / 2, 1050), "GRAND PRIX", font(120, 900), (255, 120, 196))
    _centered(d, (W / 2, 1170), "POP VALLEY CIRCUIT", font(52, 700), (230, 220, 255))
    return im

GIRL_ART = os.environ.get("GIRL_ART", os.path.join(HERE, "assets", "girl", "marble_girl_4x.png"))
GIRL_BG = (58, 38, 118)


def _girl_crop(h, x0=0, y0=0, x1=720, y1=820):
    im = Image.open(GIRL_ART).convert("RGB").crop((700 + x0, 60 + y0, 700 + x1, 60 + y1))
    w = round(im.width * h / im.height)
    return im.resize((w, h), Image.LANCZOS)


def _fade_edge(im, side, width):
    """Alpha mask that fades the given side of `im` into the board background."""
    a = np.ones((im.height, im.width), np.float32)
    ramp = np.linspace(0, 1, width, dtype=np.float32)
    if side == "right":
        a[:, -width:] = ramp[::-1][None]
    else:
        a[:, :width] = ramp[None]
    return Image.fromarray((a * 255).astype(np.uint8))


def board_image(k, W=1480, H=400):
    """Trackside boards; 2 and 4 carry the Marble Pop girl."""
    if k not in (2, 4):
        return board_image_v1(k, W, H)
    im = Image.new("RGB", (W, H), GIRL_BG)
    d = ImageDraw.Draw(im)
    yy = np.linspace(0, 1, H)[:, None, None]
    grad = (np.array(GIRL_BG)[None, None] * (1.15 - 0.35 * yy)).clip(0, 255).astype(np.uint8)
    im = Image.fromarray(np.repeat(grad, W, axis=1))
    d = ImageDraw.Draw(im)
    g = _girl_crop(H)
    if k == 2:
        im.paste(g, (0, 0), _fade_edge(g, "right", 70))
        tx = g.width + (W - g.width) / 2
    else:
        im.paste(g, (W - g.width, 0), _fade_edge(g, "left", 70))
        tx = (W - g.width) / 2
    _centered(d, (tx, H * 0.40), "MARBLE POP", font(150, 900), (255, 255, 255))
    _centered(d, (tx, H * 0.75), "lofi marbles", font(78, 700), (255, 200, 60))
    d.rectangle((0, 0, W - 1, H - 1), outline=(255, 255, 255), width=10)
    return im


def poster_image(W=900, H=1270):
    """The bedroom poster: a framed print of the Marble Pop girl."""
    im = Image.new("RGB", (W, H), (246, 242, 236))
    art = Image.open(GIRL_ART).convert("RGB").crop((560, 0, 1660, 1376))
    aw = W - 80
    ah = H - 80 - 170
    sc = max(aw / art.width, ah / art.height)
    art = art.resize((round(art.width * sc), round(art.height * sc)), Image.LANCZOS)
    ox = (art.width - aw) // 2
    art = art.crop((ox, 0, ox + aw, ah))
    im.paste(art, (40, 40))
    d = ImageDraw.Draw(im)
    _centered(d, (W / 2, H - 125), "MARBLE POP", font(96, 900), (58, 38, 118))
    _centered(d, (W / 2, H - 52), "lofi marbles", font(52, 700), (230, 150, 30))
    return im


def window_image(S=1024):
    """Night sky: linear albedo-ish colours and an emission map (moon + stars)."""
    yy, xx = np.mgrid[0:S, 0:S] / S
    sky = np.zeros((S, S, 3), np.float32)
    top = np.array([0.012, 0.014, 0.06])
    bot = np.array([0.06, 0.04, 0.16])
    sky[:] = top * (1 - yy[..., None]) + bot * yy[..., None]
    em = np.zeros((S, S, 3), np.float32)
    rng = np.random.default_rng(3)
    for _ in range(140):
        x, y = rng.random(2)
        r = rng.uniform(0.6, 1.8) / S
        g = np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / (2 * (r * 1.4) ** 2))
        em += g[..., None] * np.array([1.0, 0.95, 0.85]) * rng.uniform(0.6, 2.5)
    mx, my, mr = 0.68, 0.3, 0.13
    dist = np.sqrt((xx - mx) ** 2 + (yy - my) ** 2)
    moon = np.clip((mr - dist) * S / 2.0, 0, 1)
    crater = np.zeros_like(xx)
    for (cx, cy, cr) in ((0.64, 0.27, 0.025), (0.71, 0.34, 0.02), (0.69, 0.24, 0.012), (0.62, 0.34, 0.015)):
        crater += np.clip((cr - np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)) * S / 2.0, 0, 1) * 0.12
    em += moon[..., None] * np.array([3.2, 3.0, 2.5]) * (1 - crater[..., None])
    halo = np.exp(-np.maximum(dist - mr, 0) ** 2 / (2 * 0.06 ** 2)) * (dist > mr)
    em += halo[..., None] * np.array([0.25, 0.22, 0.35])
    return sky, em


# ------------------------------------------------------------------ floor
def floor_albedo(x, z):
    """Linear albedo of the bedroom floor (wood planks) and the Marble Pop rug under the track."""
    out = np.zeros(x.shape + (3,), np.float32)
    pw = 11.0
    row = np.floor(z / pw)
    rng_off = (np.sin(row * 12.9898) * 43758.5453) % 1.0
    plen = 74.0
    seg = np.floor((x + rng_off * plen) / plen)
    h = (np.sin(row * 78.233 + seg * 37.719) * 43758.5453) % 1.0
    base = np.array([0.40, 0.21, 0.10], np.float32)
    shade = 0.78 + 0.32 * h
    grain = 1 + 0.06 * np.sin(x * 0.55 + 2.5 * np.sin(z * 0.37 + row * 1.7)) + 0.04 * np.sin(x * 2.3 + row)
    wood = base[None] * (shade * grain)[..., None]
    wood[..., 0] *= 1 + 0.06 * (h - 0.5)
    gz = np.abs((z / pw) - np.round(z / pw)) * pw
    gx = np.abs(((x + rng_off * plen) / plen) - np.round((x + rng_off * plen) / plen)) * plen
    gap = np.clip(1 - np.minimum(gz, gx) / 0.35, 0, 1)
    wood *= (1 - 0.65 * gap)[..., None]
    out[:] = wood
    # rug
    cx, cz, a, b = 30.0, -25.0, 118.0, 96.0
    rho = np.sqrt(((x - cx) / a) ** 2 + ((z - cz) / b) ** 2)
    ang = np.arctan2((z - cz) / b, (x - cx) / a)
    rho_n = rho * (1 + 0.006 * np.sin(ang * 40))

    def ring(r0, r1):
        return np.clip((rho_n - r0) * 300, 0, 1) * np.clip((r1 - rho_n) * 300, 0, 1)
    rug = np.zeros_like(out)
    violet = np.array([0.085, 0.040, 0.24], np.float32)
    rug[:] = violet * (1 + 0.12 * np.sin(rho_n * 70))[..., None]
    fuzz = (np.sin(x * 3.1) * np.sin(z * 2.7) * 0.5 + 0.5) * 0.06
    rug *= (1 + fuzz)[..., None]
    pink = np.array([0.95, 0.20, 0.45], np.float32)
    yellow = np.array([0.88, 0.48, 0.05], np.float32)
    deep = np.array([0.05, 0.022, 0.13], np.float32)
    for (r0, r1, c) in ((0.86, 0.885, pink), (0.885, 0.925, deep), (0.925, 1.0, yellow)):
        m = ring(r0, r1)[..., None]
        rug = rug * (1 - m) + c[None] * m
    inside = np.clip((1.0 - rho_n) * 300, 0, 1)[..., None]
    return out * (1 - inside) + rug * inside


# ------------------------------------------------------------------ denoise (a-trous, edge stopping)
def atrous(img, Z, N, I, iters=3, sz=0.02, sn=24.0, sc=None, keep=()):
    k = np.array([1 / 16, 1 / 4, 3 / 8, 1 / 4, 1 / 16], np.float32)
    out = img.copy()
    Hh, Ww = Z.shape
    Zl = np.log(np.maximum(Z, 1e-3))
    for it in range(iters):
        step = 1 << it
        acc = np.zeros_like(out)
        wsum = np.zeros(Z.shape, np.float32)
        pad = 2 * step
        Op = np.pad(out, ((pad, pad), (pad, pad), (0, 0)), mode="edge")
        Zp = np.pad(Zl, pad, mode="edge")
        Np = np.pad(N, ((pad, pad), (pad, pad), (0, 0)), mode="edge")
        Ip = np.pad(I, pad, mode="edge")
        for dy in range(-2, 3):
            for dx in range(-2, 3):
                ys, xs = pad + dy * step, pad + dx * step
                o = Op[ys:ys + Hh, xs:xs + Ww]
                w = k[dy + 2] * k[dx + 2] * np.ones(Z.shape, np.float32)
                w *= np.exp(-np.abs(Zp[ys:ys + Hh, xs:xs + Ww] - Zl) / sz)
                nd = np.clip((Np[ys:ys + Hh, xs:xs + Ww] * N).sum(-1), 0, 1)
                w *= nd ** sn
                w *= (Ip[ys:ys + Hh, xs:xs + Ww] == I)
                acc += o * w[..., None]
                wsum += w
        new = acc / np.maximum(wsum, 1e-6)[..., None]
        if len(keep):
            km = np.isin(I, keep)[..., None]
            new = np.where(km, out, new)
        out = new.astype(np.float32)
    return out


# ------------------------------------------------------------------ main pass
def process(name, tag=""):
    pre = f"build/g/{name}{tag}"
    if os.path.exists(pre + "_D.f16"):
        return
    W, H = scene.GW, scene.GH
    rd = lambda n, c=3: np.fromfile(f"{pre}_{n}.f32", np.float32).reshape((H, W, c) if c > 1 else (H, W))
    D, A, O, N = rd("D"), rd("A"), rd("O"), rd("N")
    Z = rd("Z", 1)
    I = np.fromfile(pre + "_I.u8", np.uint8).reshape(H, W)
    GA, GC = rd("GA", 1), rd("GC")
    # denoise: sky/bounce layer strongly, key layer gently (shadow edges)
    A = atrous(A, Z, N, I, iters=3, keep=(set_mesh.OID["jar_marble"], set_mesh.OID["jar_marble2"]))
    D = atrous(D, Z, N, I, iters=2, sz=0.01, sn=48.0, keep=(set_mesh.OID["jar_marble"], set_mesh.OID["jar_marble2"]))
    # world positions for sub-pixel rays (2x2) on planes
    pos, fwd, right, up = scene.look_at(*scene.CAMS[name][:2])
    th = math.tan(math.radians(scene.CAMS[name][2]) / 2)
    asp = W / H

    def rays(jx, jy):
        xs = ((np.arange(W) + 0.5 + jx) / W * 2 - 1) * th * asp
        ys = (1 - (np.arange(H) + 0.5 + jy) / H * 2) * th
        d = fwd[None, None] + xs[None, :, None] * right[None, None] + ys[:, None, None] * up[None, None]
        return d / np.linalg.norm(d, axis=-1, keepdims=True)
    subs = [(-0.25, -0.25), (0.25, -0.25), (-0.25, 0.25), (0.25, 0.25)]
    # floor
    fm = I == set_mesh.OID["floor"]
    if fm.any():
        ys_, xs_ = np.nonzero(fm)
        alb = np.zeros((len(ys_), 3), np.float32)
        for jx, jy in subs:
            xsn = ((xs_ + 0.5 + jx) / W * 2 - 1) * th * asp
            ysn = (1 - (ys_ + 0.5 + jy) / H * 2) * th
            d = fwd[None] + xsn[:, None] * right[None] + ysn[:, None] * up[None]
            d /= np.linalg.norm(d, axis=1, keepdims=True)
            t = -pos[1] / np.minimum(d[:, 1], -1e-6)
            P = pos[None] + d * t[:, None]
            alb += floor_albedo(P[:, 0], P[:, 2]) / 4
        ratio = alb / scene.FLOOR_LIN[None].astype(np.float32)
        D[ys_, xs_] *= ratio
        A[ys_, xs_] *= ratio
    # textured quads
    M_, tq = set_mesh.build()
    texcache = {}
    for (qname, oid, p0, p1, p2, p3, extra) in tq:
        m = I == oid
        if not m.any():
            continue
        ys_, xs_ = np.nonzero(m)
        p0, p1, p2, p3 = (np.asarray(p, float) for p in (p0, p1, p2, p3))
        ex, ey = p1 - p0, p3 - p0
        nrm = np.cross(ex, ey)
        nrm /= np.linalg.norm(nrm)
        # readable from this camera: flip u if p1 projects left of p0
        x0p = scene.project(name, p0)[0]
        x1p = scene.project(name, p1)[0]
        flip = x1p < x0p
        if qname == "window":
            if "window" not in texcache:
                texcache["window"] = window_image()
            sky, em = texcache["window"]
            img_lin, img_em = sky, em
            base = set_mesh.srgb2lin((40, 46, 96))
        else:
            if qname not in texcache:
                im = poster_image() if qname == "poster" else board_image(int(qname[-1]))
                texcache[qname] = lin(im)
            img_lin, img_em = texcache[qname], None
            base = set_mesh.srgb2lin((235, 235, 240))
        acc = np.zeros((len(ys_), 3), np.float32)
        acce = np.zeros((len(ys_), 3), np.float32)
        Ht, Wt = img_lin.shape[:2]
        for jx, jy in subs:
            xsn = ((xs_ + 0.5 + jx) / W * 2 - 1) * th * asp
            ysn = (1 - (ys_ + 0.5 + jy) / H * 2) * th
            d = fwd[None] + xsn[:, None] * right[None] + ysn[:, None] * up[None]
            d /= np.linalg.norm(d, axis=1, keepdims=True)
            t = ((p0 - pos) @ nrm) / np.where(np.abs(d @ nrm) < 1e-9, 1e-9, d @ nrm)
            P = pos[None] + d * t[:, None]
            u = ((P - p0) @ ex) / (ex @ ex)
            v = ((P - p0) @ ey) / (ey @ ey)
            if flip:
                u = 1 - u
            cu = np.clip(u, 0, 1) * (Wt - 1)
            cv = np.clip(1 - v, 0, 1) * (Ht - 1)
            for ch in range(3):
                acc[:, ch] += map_coordinates(img_lin[..., ch], [cv, cu], order=1, mode="nearest") / 4
                if img_em is not None:
                    acce[:, ch] += map_coordinates(img_em[..., ch], [cv, cu], order=1, mode="nearest") / 4
        ratio = acc / base[None].astype(np.float32)
        D[ys_, xs_] *= ratio
        A[ys_, xs_] *= ratio
        if qname == "window":
            O[ys_, xs_] = O[ys_, xs_] * 0.35 + acce
        elif qname.startswith("board") or qname == "poster":
            O[ys_, xs_] *= 0.5
    for nm_, arr in (("D", D), ("A", A), ("O", O), ("N", N), ("GA", GA), ("GC", GC)):
        arr.astype(np.float16).tofile(f"{pre}_{nm_}.f16")
        os.remove(f"{pre}_{nm_}.f32")
    # preview
    L1 = (D + A + O) * (1 - GA[..., None]) + GC
    x = np.maximum(L1, 0) * scene.EXPOSURE
    y = np.clip((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0, 1)
    s8 = (np.where(y <= 0.0031308, 12.92 * y, 1.055 * np.power(y, 1 / 2.4) - 0.055) * 255 + 0.5).astype(np.uint8)
    Image.fromarray(s8).resize((W // 2, H // 2), Image.LANCZOS).save(f"{pre}_post.jpg", quality=90)


if __name__ == "__main__":
    import time
    for n in sys.argv[1:]:
        t = time.time()
        name, _, tag = n.partition("+")
        process(name, ("_" + tag) if tag else "")
        print(n, "post", round(time.time() - t, 1), "s", flush=True)
