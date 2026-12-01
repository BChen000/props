"""The Marble Pop team marbles: names, codes and patterned looks, plus a 2D sphere renderer for icons and cards.

pattern_albedo(team, n_local) gives the linear albedo for unit normals in the marble's own frame; metal teams also
return a specular colour. Everything is deterministic.
"""
import math
import numpy as np


def lin(c):
    c = np.asarray(c, dtype=np.float64) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


# index = grid slot. kind, colours (sRGB), params
TEAMS = [
    dict(code="GRP", name="Grape Soda", kind="ring", cols=[(118, 58, 196), (205, 172, 255)], w=0.26),
    dict(code="LIM", name="Lime Fizz", kind="swirl", cols=[(150, 222, 40), (250, 255, 236)], k=2, tw=2.2, th=0.55),
    dict(code="OCN", name="Ocean Wave", kind="wave", cols=[(24, 96, 222), (236, 248, 255), (70, 196, 255)]),
    dict(code="GLD", name="Golden Nugget", kind="metal", cols=[(255, 196, 70)], f0=(1.0, 0.66, 0.16)),
    dict(code="MNT", name="Mint Chip", kind="speckle", cols=[(156, 236, 200), (88, 52, 34)], n=70, r=0.13),
    dict(code="LAV", name="Lava Lamp", kind="swirl", cols=[(30, 26, 36), (255, 104, 30)], k=1, tw=3.0, th=0.35),
    dict(code="BEE", name="Bumblebee", kind="stripes", cols=[(255, 204, 20), (28, 24, 30)], k=3),
    dict(code="FRS", name="Frostbite", kind="bands", cols=[(160, 226, 255), (250, 252, 255)], k=4),
    dict(code="CHR", name="Chrome Comet", kind="metal", cols=[(220, 224, 236)], f0=(0.92, 0.93, 0.96)),
    dict(code="MEL", name="Watermelon", kind="melon", cols=[(66, 176, 70), (20, 92, 40)]),
    dict(code="BUB", name="Bubblegum", kind="stripes", cols=[(255, 120, 196), (255, 240, 250)], k=4),
    dict(code="CTN", name="Cotton Candy", kind="halves", cols=[(255, 158, 214), (126, 206, 255)]),
    dict(code="GLX", name="Galaxy", kind="galaxy", cols=[(22, 24, 78), (156, 92, 255), (255, 255, 255)]),
    dict(code="CNC", name="Cookies & Cream", kind="speckle", cols=[(246, 242, 236), (36, 30, 34)], n=110, r=0.11),
    dict(code="BLZ", name="Blaze", kind="swirl", cols=[(255, 110, 20), (255, 222, 60)], k=2, tw=2.6, th=0.25),
    dict(code="PCK", name="Peacock", kind="dots", cols=[(20, 168, 170), (126, 60, 200)], n=14, r=0.36),
    dict(code="POP", name="Pop Marble", kind="pop", cols=[(226, 30, 44), (255, 212, 40), (255, 250, 240)]),
]
PACE = 16
N_RACERS = 16


def team_colour(i):
    """A representative sRGB colour for UI chips and map dots."""
    t = TEAMS[i]
    return t["cols"][0]


def _fib(n, seed=0):
    i = np.arange(n) + 0.5
    phi = np.arccos(1 - 2 * i / n)
    th = math.pi * (1 + 5 ** 0.5) * i + seed
    return np.stack([np.cos(th) * np.sin(phi), np.cos(phi), np.sin(th) * np.sin(phi)], 1)


_FIB = {}


def _pts(n, seed):
    k = (n, seed)
    if k not in _FIB:
        rng = np.random.default_rng(seed)
        p = _fib(n, seed * 0.37) + rng.normal(0, 0.05, (n, 3))
        _FIB[k] = p / np.linalg.norm(p, axis=1, keepdims=True)
    return _FIB[k]


def _smooth(x, w):
    """Antialiased step: x in signed distance units, w = transition width."""
    return np.clip(0.5 + x / max(w, 1e-6), 0, 1)


def pattern_albedo(i, n, aa=0.03):
    """n: (N,3) unit normals in the marble frame -> (N,3) linear albedo."""
    t = TEAMS[i]
    cols = [lin(c) for c in t["cols"]]
    x, y, z = n[:, 0], n[:, 1], n[:, 2]
    kind = t["kind"]
    if kind == "ring":
        m = _smooth(t["w"] - np.abs(y), aa)
        return cols[0] * (1 - m[:, None]) + cols[1] * m[:, None]
    if kind == "bands":
        v = np.arcsin(np.clip(y, -1, 1)) / math.pi * t["k"] * 2
        m = _smooth(np.cos(v * math.pi) - 0.2, aa * 6)
        return cols[0] * (1 - m[:, None]) + cols[1] * m[:, None]
    if kind == "stripes":
        a = np.arctan2(z, x) * t["k"]
        m = _smooth(np.sin(a), aa * 4)
        return cols[0] * (1 - m[:, None]) + cols[1] * m[:, None]
    if kind == "swirl":
        a = np.arctan2(z, x) + t["tw"] * y
        m = _smooth(np.sin(a * t["k"]) - t["th"], aa * 5)
        return cols[0] * (1 - m[:, None]) + cols[1] * m[:, None]
    if kind == "wave":
        a = np.arctan2(z, x)
        yy = y + 0.18 * np.sin(3 * a)
        m1 = _smooth(0.16 - np.abs(yy - 0.25), aa * 2)
        m2 = _smooth(0.10 - np.abs(yy + 0.3), aa * 2)
        c = cols[0] * (1 - m1[:, None]) + cols[1] * m1[:, None]
        return c * (1 - m2[:, None]) + cols[2] * m2[:, None]
    if kind == "halves":
        m = _smooth(y + 0.08 * np.sin(4 * np.arctan2(z, x)), aa * 2)
        return cols[1] * (1 - m[:, None]) + cols[0] * m[:, None]
    if kind == "melon":
        a = np.arctan2(z, x) * 7 + 0.5 * np.sin(y * 9)
        m = _smooth(np.sin(a) - 0.1, aa * 6) * (np.abs(y) < 0.96)
        return cols[0] * (1 - m[:, None]) + cols[1] * m[:, None]
    if kind in ("dots", "speckle", "galaxy"):
        nn, rr = (t.get("n", 160), t.get("r", 0.05))
        if kind == "galaxy":
            nn, rr = 150, 0.045
        P = _pts(nn, i + 3)
        dots = n @ P.T
        cosr = math.cos(rr)
        best = dots.max(1)
        m = _smooth((best - cosr) / (1 - cosr) * 0.5, 0.08)
        if kind == "galaxy":
            a = np.arctan2(z, x) + 2.4 * y
            sw = _smooth(np.sin(a * 2) - 0.45, 0.2)
            base = cols[0] * (1 - sw[:, None] * 0.8) + cols[1] * sw[:, None] * 0.8
            return base * (1 - m[:, None]) + cols[2] * m[:, None]
        return cols[0] * (1 - m[:, None]) + cols[1] * m[:, None]
    if kind == "pop":
        a = np.arctan2(z, x) + 2.1 * y
        s = np.sin(a * 2)
        m1 = _smooth(s - 0.55, aa * 5)
        s2 = np.sin(a * 2 + math.pi * 0.5)
        m2 = _smooth(s2 - 0.72, aa * 5)
        c = cols[0] * (1 - m1[:, None]) + cols[1] * m1[:, None]
        return c * (1 - m2[:, None]) + cols[2] * m2[:, None]
    if kind == "metal":
        return np.broadcast_to(cols[0] * 0.05, n.shape).copy()
    return np.broadcast_to(cols[0], n.shape).copy()


_TEX = {}
TEX_W, TEX_H = 1024, 512


def pattern_texture(i):
    """Lat-long albedo texture of marble i (cached): rows = latitude (+90..-90), cols = longitude (-180..180)."""
    if i not in _TEX:
        lat = (0.5 - (np.arange(TEX_H) + 0.5) / TEX_H) * math.pi
        lon = ((np.arange(TEX_W) + 0.5) / TEX_W * 2 - 1) * math.pi
        LON, LAT = np.meshgrid(lon, lat)
        n = np.stack([np.cos(LAT) * np.cos(LON), np.sin(LAT), np.cos(LAT) * np.sin(LON)], -1).reshape(-1, 3)
        _TEX[i] = pattern_albedo(i, n, aa=0.02).reshape(TEX_H, TEX_W, 3).astype(np.float32)
    return _TEX[i]


def pattern_fast(i, n):
    """Bilinear lookup of the cached texture for unit normals n (N,3)."""
    tex = pattern_texture(i)
    lat = np.arcsin(np.clip(n[:, 1], -1, 1))
    lon = np.arctan2(n[:, 2], n[:, 0])
    fy = (0.5 - lat / math.pi) * TEX_H - 0.5
    fx = (lon / math.pi + 1) * 0.5 * TEX_W - 0.5
    y0 = np.floor(fy).astype(np.int64)
    x0 = np.floor(fx).astype(np.int64)
    wy = (fy - y0)[:, None]
    wx = (fx - x0)[:, None]
    y0c = np.clip(y0, 0, TEX_H - 1)
    y1c = np.clip(y0 + 1, 0, TEX_H - 1)
    x0w = x0 % TEX_W
    x1w = (x0 + 1) % TEX_W
    a = tex[y0c, x0w] * (1 - wx) + tex[y0c, x1w] * wx
    b = tex[y1c, x0w] * (1 - wx) + tex[y1c, x1w] * wx
    return a * (1 - wy) + b * wy


def is_metal(i):
    return TEAMS[i]["kind"] == "metal"


def metal_f0(i):
    return np.array(TEAMS[i]["f0"], float)


# ---------------------------------------------------------------- quaternions (w, x, y, z)
def qmul(a, b):
    w1, x1, y1, z1 = a
    w2, x2, y2, z2 = b
    return np.array([w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2, w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2,
                     w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2, w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2])


def qaxis(axis, ang):
    a = np.asarray(axis, float)
    n = np.linalg.norm(a)
    if n < 1e-12 or abs(ang) < 1e-12:
        return np.array([1.0, 0, 0, 0])
    a = a / n
    s = math.sin(ang / 2)
    return np.array([math.cos(ang / 2), a[0] * s, a[1] * s, a[2] * s])


def qmat(q):
    w, x, y, z = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)],
                     [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)],
                     [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])


# ---------------------------------------------------------------- 2D sphere renderer for UI
def render_icon(i, size, rot=0.0, tilt=0.35, bg=None, light=(-0.5, 0.7, 0.6), shadow=True, ss=None):
    """An RGBA uint8 image of marble i, lit like the 3D marbles (for leaderboard chips, cards and the podium)."""
    ss = ss or (3 if size <= 200 else 2)
    S = size * ss
    yy, xx = np.mgrid[0:S, 0:S]
    u = (xx + 0.5) / S * 2 - 1
    v = 1 - (yy + 0.5) / S * 2
    r2 = u * u + v * v
    mask = r2 <= 1.0
    nz = np.sqrt(np.clip(1 - r2, 0, 1))
    n = np.stack([u, v, nz], -1)[mask]
    # marble frame: rotate about y by rot, tilt about x
    Ry = np.array([[math.cos(rot), 0, math.sin(rot)], [0, 1, 0], [-math.sin(rot), 0, math.cos(rot)]])
    Rx = np.array([[1, 0, 0], [0, math.cos(tilt), -math.sin(tilt)], [0, math.sin(tilt), math.cos(tilt)]])
    nl = n @ (Rx @ Ry)
    alb = pattern_albedo(i, nl, aa=0.02)
    L = np.array(light, float)
    L /= np.linalg.norm(L)
    ndl = np.clip(n @ L, 0, 1)
    vdir = np.array([0, 0, 1.0])
    h = L + vdir
    h /= np.linalg.norm(h)
    ndh = np.clip(n @ h, 0, 1)
    fres = 0.05 + 0.95 * (1 - np.clip(n @ vdir, 0, 1)) ** 5
    amb = np.array([0.30, 0.26, 0.42])
    if is_metal(i):
        f0 = metal_f0(i)
        refl_up = np.clip(n[:, 1], -1, 1)
        env = np.where(refl_up[:, None] > 0, np.array([0.9, 0.85, 1.1]) * (0.6 + 0.6 * refl_up[:, None]),
                       np.array([0.45, 0.25, 0.14]) * (1 + refl_up[:, None]))
        col = f0[None] * env * 0.9 + f0[None] * (2.2 * ndh ** 60)[:, None] + f0[None] * 0.12 * ndl[:, None]
    else:
        col = alb * (ndl[:, None] * np.array([1.05, 0.98, 0.9]) * 1.0 + amb * 0.85)
        col += (1.4 * ndh ** 220 + 0.25 * ndh ** 30)[:, None] * 0.9
        col += fres[:, None] * np.array([0.35, 0.3, 0.5]) * 0.6
    col = np.clip(col, 0, None)
    x = col * 0.95
    y = (x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14)
    srgb = np.where(y <= 0.0031308, 12.92 * y, 1.055 * np.power(np.clip(y, 0, 1), 1 / 2.4) - 0.055)
    img = np.zeros((S, S, 4))
    img[mask, :3] = srgb
    # coverage alpha with a soft edge
    edge = np.clip((1 - np.sqrt(r2)) * S / 2 + 0.5, 0, 1)
    img[..., 3] = edge
    img[..., :3] = np.where(mask[..., None], img[..., :3], 0)
    out = img.reshape(size, ss, size, ss, 4).mean((1, 3))
    a = out[..., 3:4]
    rgb = np.where(a > 1e-4, out[..., :3] / np.maximum(a, 1e-4), 0)
    return (np.concatenate([rgb, a], -1) * 255 + 0.5).clip(0, 255).astype(np.uint8)


if __name__ == "__main__":
    from PIL import Image
    tiles = [render_icon(i, 160, rot=0.6) for i in range(len(TEAMS))]
    sheet = Image.new("RGBA", (160 * 9, 160 * 2), (40, 30, 70, 255))
    for k, t in enumerate(tiles):
        sheet.alpha_composite(Image.fromarray(t), ((k % 9) * 160, (k // 9) * 160))
    sheet.save("build/marbles_sheet.png")
    print([t["code"] for t in TEAMS])
