"""tex: procedural textures for the 3D ball-head sets, painted with numpy, OpenCV and skia (no image files).

Every painter returns uint8 RGB(A). get(name, **kw) paints once per process and caches; the renderer uploads it.
Ground and wall textures are tiles meant for world-space mapping (mat wsc = tiles per metre).
  sky(kind)       equirectangular sky, 2048 x 1024: 'day' (blue with cumulus), 'sunset', 'night', 'overcast', 'dusk'
  gravel, grass, dirt, sand, asphalt, concrete, sidewalk, planks, parquet, bricks, stones, blocks (cinder block),
  tiles (checker / square), carpet, ceiling, strata (canyon rock), wallpaper, plaster, stripes, fabric
"""
import math

import cv2
import numpy as np
import skia

_CACHE = {}


def get(name, **kw):
    key = (name, tuple(sorted(kw.items())))
    if key not in _CACHE:
        _CACHE[key] = globals()[name](**kw)
    return _CACHE[key]


def key(name, **kw):
    return name + ':' + ','.join(f'{k}={v}' for k, v in sorted(kw.items()))


def rgb(h):
    if isinstance(h, str):
        h = h.lstrip('#')
        return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32)
    return np.array(h, np.float32)


def noise(h, w, scale, seed=0, octaves=4, tile=True):
    """Tileable value noise in 0..1: random grids upscaled with cubic interpolation, summed over octaves."""
    rng = np.random.default_rng(seed)
    out = np.zeros((h, w), np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        gh, gw = max(2, int(h / scale * 2 ** o)), max(2, int(w / scale * 2 ** o))
        g = rng.random((gh, gw)).astype(np.float32)
        if tile:
            g = np.pad(g, ((2, 2), (2, 2)), mode='wrap')
            big = cv2.resize(g, ((gw + 4) * w // gw, (gh + 4) * h // gh), interpolation=cv2.INTER_CUBIC)
            oy, ox = 2 * h // gh, 2 * w // gw
            big = big[oy:oy + h, ox:ox + w]
        else:
            big = cv2.resize(g, (w, h), interpolation=cv2.INTER_CUBIC)
        out += big * amp
        tot += amp
        amp *= 0.5
    return np.clip(out / tot, 0, 1)


def _u8(a):
    return np.clip(a, 0, 255).astype(np.uint8)


def _surf(h, w, bg=None):
    arr = np.zeros((h, w, 4), np.uint8)
    s = skia.Surface(arr)
    c = s.getCanvas()
    if bg is not None:
        c.clear(skia.Color(*[int(v) for v in rgb(bg)], 255))
    return arr, s, c


def _paint(col, a=255):
    v = [int(x) for x in rgb(col)]
    return skia.Paint(AntiAlias=True, Color=skia.Color(v[0], v[1], v[2], int(a)))


# ---------------------------------------------------------------- sky
def sky(kind='day', seed=3, w=2048, h=1024):
    """Equirectangular: x = azimuth, top row = straight up, middle row = horizon."""
    pal = {
        'day': ('#2A64C8', '#4C8EE0', '#8EC2EE', '#C4E0F4', '#9AB0C0'),
        'clear': ('#2E6CCB', '#5B98E2', '#B9D8F0', '#E4EEF2', '#9AB0C0'),
        'sunset': ('#3A3E8C', '#B06AA8', '#F29A6A', '#FFD49A', '#6A4A5A'),
        'dusk': ('#1E2A5E', '#4A4C8E', '#C2789A', '#F2B08A', '#3A3048'),
        'night': ('#060A1C', '#0E1838', '#1E2E5A', '#2E3E68', '#101420'),
        'overcast': ('#7E8A98', '#98A4B0', '#B8C0C8', '#C8CED2', '#7A7E80'),
        'storm': ('#2A2E36', '#3A4048', '#565C64', '#6A6E72', '#2A2C2E'),
    }[kind]
    el = (0.5 - (np.arange(h) + 0.5) / h) * math.pi                  # +pi/2 at the top row
    t = np.clip(el / (math.pi / 2), -1, 1)
    stops = [(1.0, pal[0]), (0.55, pal[1]), (0.12, pal[2]), (0.0, pal[3]), (-0.05, pal[4]), (-1.0, pal[4])]
    col = np.zeros((h, 3), np.float32)
    for i in range(len(stops) - 1):
        a, ca = stops[i]
        b, cb = stops[i + 1]
        m = (t <= a) & (t >= b)
        k = ((a - t[m]) / (a - b))[:, None]
        col[m] = rgb(ca) * (1 - k) + rgb(cb) * k
    img = np.broadcast_to(col[:, None, :], (h, w, 3)).copy()
    rng = np.random.default_rng(seed)
    if kind in ('day', 'clear', 'sunset', 'dusk', 'overcast', 'storm'):
        n_cl = {'day': 26, 'clear': 9, 'sunset': 18, 'dusk': 14, 'overcast': 60, 'storm': 60}[kind]
        top_c, bot_c = {'day': ('#FFFFFF', '#AFC3DA'), 'clear': ('#FFFFFF', '#B5C8DE'),
                        'sunset': ('#FFD9B0', '#B07090'), 'dusk': ('#E8B0A8', '#5A4A7A'),
                        'overcast': ('#D8DCE0', '#8A929C'), 'storm': ('#6A7078', '#2A2E34')}[kind]
        acc = np.zeros((h, w), np.float32)
        shade = np.zeros((h, w), np.float32)
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        for k in range(n_cl):
            cx = rng.uniform(0, w)
            ce = rng.uniform(0.04, 0.42 if kind != 'overcast' else 0.6) ** 1.3 * math.pi / 2
            cy = (0.5 - ce / math.pi) * h
            sz = rng.uniform(26, 70) * (1.0 - ce / 2.0) * (1.6 if kind in ('overcast', 'storm') else 1.0)
            for j in range(rng.integers(5, 11)):
                bx = cx + rng.normal(0, sz * 1.3)
                by = cy - abs(rng.normal(0, sz * 0.35))
                br = sz * rng.uniform(0.45, 1.0)
                x0, x1 = int(max(bx - br * 1.5, 0)), int(min(bx + br * 1.5, w))
                y0, y1 = int(max(by - br * 1.5, 0)), int(min(cy + br * 0.6, h))
                if x1 <= x0 or y1 <= y0:
                    continue
                d = np.hypot(xx[y0:y1, x0:x1] - bx, (yy[y0:y1, x0:x1] - by) * 1.15) / br
                a = np.clip((1.0 - d) * 3.0, 0, 1) * (yy[y0:y1, x0:x1] < cy + br * 0.25)
                acc[y0:y1, x0:x1] = np.maximum(acc[y0:y1, x0:x1], a)
                sh = np.clip((yy[y0:y1, x0:x1] - (by - br * 0.3)) / (br * 1.3), 0, 1)
                shade[y0:y1, x0:x1] = np.where(a > 0.01, np.maximum(shade[y0:y1, x0:x1] * (acc[y0:y1, x0:x1] > a),
                                                                   sh), shade[y0:y1, x0:x1])
        acc = cv2.GaussianBlur(acc, (0, 0), 1.2)
        shade = cv2.GaussianBlur(shade, (0, 0), 6)
        cc = rgb(top_c)[None, None] * (1 - shade[..., None] * 0.85) + rgb(bot_c)[None, None] * shade[..., None] * 0.85
        img = img * (1 - acc[..., None] * 0.96) + cc * acc[..., None] * 0.96
    if kind == 'night':
        n = int(w * h * 0.0009)
        sy = rng.integers(0, h // 2, n)
        sx = rng.integers(0, w, n)
        b = rng.uniform(120, 255, n)
        img[sy, sx] = np.maximum(img[sy, sx], b[:, None])
    return _u8(img)


# ---------------------------------------------------------------- ground
def gravel(palette='desert', size=1024, seed=1, density=1.0):
    pals = {'desert': ['#8E4A3A', '#A65A44', '#B87458', '#9A5A44', '#7A6E68', '#8A8078', '#B8A48E', '#6E3A30',
                       '#B86A50', '#C8946E', '#A0503A', '#7E4434'],
            'grey': ['#6E6E70', '#8A8A8C', '#A2A2A0', '#5A5A5E', '#B4B0A8', '#7A746E'],
            'river': ['#8A8478', '#A49A88', '#6E6A64', '#C2B8A4', '#5E5A56', '#9A8E7A']}[palette]
    arr, s, c = _surf(size, size, '#3A2420' if palette == 'desert' else '#3A3836')
    rng = np.random.default_rng(seed)
    n = int(1100 * density * (size / 1024) ** 2)
    for _ in range(n):
        x, y = rng.uniform(0, size), rng.uniform(0, size)
        r = rng.uniform(12, 34) * size / 1024
        e = rng.uniform(0.6, 1.0)
        rot = rng.uniform(0, 180)
        base = rgb(pals[rng.integers(len(pals))]) * rng.uniform(0.85, 1.12)
        for ox in (-size, 0, size):
            for oy in (-size, 0, size):
                xx, yy = x + ox, y + oy
                if -40 < xx < size + 40 and -40 < yy < size + 40:
                    c.save()
                    c.translate(xx, yy)
                    c.rotate(rot)
                    rect = skia.Rect.MakeLTRB(-r, -r * e, r, r * e)
                    c.drawOval(rect.makeOffset(r * 0.12, r * 0.18), _paint('#1E1412', 140))
                    hi = np.clip(base * 1.28, 0, 255)
                    lo = np.clip(base * 0.7, 0, 255)
                    g = skia.GradientShader.MakeRadial(skia.Point(-r * 0.35, -r * 0.4 * e), r * 1.5,
                                                       [skia.Color(*[int(v) for v in hi]), skia.Color(*[int(v) for v in base]),
                                                        skia.Color(*[int(v) for v in lo])], [0, 0.45, 1])
                    c.drawOval(rect, skia.Paint(AntiAlias=True, Shader=g))
                    c.restore()
    return arr[..., :3].copy()


def grass(size=1024, seed=2, base='#4E8E2E', light='#8CCB4A', dark='#2E5E1E', dry=0.0):
    rng = np.random.default_rng(seed)
    n1 = noise(size, size, 300, seed, 4)
    n2 = noise(size, size, 60, seed + 1, 3)
    b, li, d = rgb(base), rgb(light), rgb(dark)
    img = b * (0.82 + 0.3 * n1[..., None]) * (0.9 + 0.2 * n2[..., None])
    if dry:
        img = img * (1 - dry) + rgb('#B8A45A') * dry * (0.8 + 0.4 * n1[..., None])
    arr = np.dstack([_u8(img), np.full((size, size), 255, np.uint8)])
    s = skia.Surface(arr)
    c = s.getCanvas()
    for _ in range(int(9000 * (size / 1024) ** 2)):
        x, y = rng.uniform(0, size), rng.uniform(0, size)
        L = rng.uniform(10, 28)
        a = rng.uniform(0, 2 * math.pi)
        k = rng.random()
        col = li * k + d * (1 - k)
        if dry and rng.random() < dry:
            col = rgb('#C8B470') * rng.uniform(0.8, 1.1)
        p = skia.Paint(AntiAlias=True, Color=skia.Color(*[int(v) for v in col], 220), StrokeWidth=rng.uniform(1.5, 3.2),
                       Style=skia.Paint.kStroke_Style, StrokeCap=skia.Paint.kRound_Cap)
        for ox in (-size, 0, size):
            for oy in (-size, 0, size):
                c.drawLine(x + ox, y + oy, x + ox + L * math.cos(a), y + oy + L * math.sin(a), p)
    return arr[..., :3].copy()


def dirt(size=1024, seed=4, base='#9A6E4A'):
    n1 = noise(size, size, 200, seed, 5)
    n2 = noise(size, size, 20, seed + 3, 2)
    img = rgb(base) * (0.75 + 0.4 * n1[..., None]) * (0.92 + 0.16 * n2[..., None])
    return _u8(img)


def sand(size=1024, seed=5, base='#E0A87A'):
    n1 = noise(size, size, 260, seed, 4)
    n2 = noise(size, size, 8, seed + 1, 1)
    img = rgb(base) * (0.88 + 0.2 * n1[..., None]) * (0.95 + 0.1 * n2[..., None])
    return _u8(img)


def asphalt(size=1024, seed=6, base='#54565C'):
    rng = np.random.default_rng(seed)
    n1 = noise(size, size, 240, seed, 4)
    img = rgb(base) * (0.85 + 0.25 * n1[..., None])
    sp = rng.random((size, size)).astype(np.float32)
    img *= (0.9 + 0.2 * (sp > 0.5))[..., None]
    img = cv2.GaussianBlur(img, (0, 0), 0.6)
    return _u8(img)


def concrete(size=1024, seed=7, base='#C9C4BA'):
    n1 = noise(size, size, 300, seed, 5)
    n2 = noise(size, size, 12, seed + 1, 2)
    img = rgb(base) * (0.88 + 0.18 * n1[..., None]) * (0.96 + 0.08 * n2[..., None])
    return _u8(img)


def sidewalk(size=1024, seed=8, base='#D6D0C4', tiles=2, line='#9A9488'):
    img = concrete(size, seed, base).astype(np.float32)
    step = size // tiles
    for k in range(tiles + 1):
        for w_, a in ((5, 0.55), (2, 0.9)):
            cv2.line(img, (k * step, 0), (k * step, size), rgb(line).tolist(), w_)
            cv2.line(img, (0, k * step), (size, k * step), rgb(line).tolist(), w_)
    return _u8(img)


def planks(size=1024, seed=9, base='#A8744A', boards=6, vertical=False, gap='#4A2E1C', var=0.16):
    """Wooden boards with grain, seams and nail dots: decks, floors, crates, stalls."""
    rng = np.random.default_rng(seed)
    img = np.zeros((size, size, 3), np.float32)
    bh = size // boards
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    n = noise(size, size, 90, seed, 3)
    for b in range(boards):
        y0, y1 = b * bh, (b + 1) * bh
        col = rgb(base) * rng.uniform(1 - var, 1 + var * 0.8)
        ph = rng.uniform(0, 100)
        grain = 0.5 + 0.5 * np.sin((yy[y0:y1] * 0.55 + 18 * n[y0:y1] + ph) * (0.7 + 0.2 * rng.random()))
        img[y0:y1] = col * (0.86 + 0.16 * grain[..., None])
        cut = rng.integers(size // 4, size)
        img[y0:y1, cut:cut + 3] = rgb(gap)
        for nx in (cut - 18, (cut + size // 2) % size):
            cv2.circle(img, (int(nx) % size, int(y0 + bh * 0.3)), 3, rgb(gap).tolist(), -1)
            cv2.circle(img, (int(nx) % size, int(y0 + bh * 0.7)), 3, rgb(gap).tolist(), -1)
        img[y0:y0 + 4] = rgb(gap)
    img *= (0.94 + 0.1 * noise(size, size, 40, seed + 2, 2))[..., None]
    out = _u8(img)
    return np.ascontiguousarray(out.transpose(1, 0, 2)) if vertical else out


def parquet(size=1024, seed=10, base='#B07A4C'):
    return planks(size, seed, base, boards=8, var=0.2)


def bricks(size=1024, seed=11, base='#A8503C', mortar='#CDBFAE', rows=8, cols=4, var=0.14):
    rng = np.random.default_rng(seed)
    img = np.full((size, size, 3), rgb(mortar), np.float32)
    bh = size / rows
    bw = size / cols
    n = noise(size, size, 50, seed, 3)
    for r in range(rows):
        off = (bw / 2) * (r % 2)
        for k in range(-1, cols + 1):
            x0 = int(k * bw + off) + 4
            x1 = int((k + 1) * bw + off) - 4
            y0, y1 = int(r * bh) + 4, int((r + 1) * bh) - 4
            col = rgb(base) * rng.uniform(1 - var, 1 + var)
            xa, xb = max(x0, 0), min(x1, size)
            if xb > xa:
                img[y0:y1, xa:xb] = col
    img *= (0.88 + 0.22 * n)[..., None]
    return _u8(img)


def stones(size=1024, seed=12, base='#8C8C90', mortar='#5A5A5E', rows=6, cols=3, var=0.12):
    """Castle stone blocks: big grey blocks, bevelled, with dark mortar."""
    rng = np.random.default_rng(seed)
    img = np.full((size, size, 3), rgb(mortar), np.float32)
    bh = size / rows
    n = noise(size, size, 70, seed, 4)
    for r in range(rows):
        x = -rng.uniform(0, size / cols)
        while x < size:
            w_ = size / cols * rng.uniform(0.7, 1.3)
            x0, x1 = int(x) + 5, int(x + w_) - 5
            y0, y1 = int(r * bh) + 5, int((r + 1) * bh) - 5
            col = rgb(base) * rng.uniform(1 - var, 1 + var)
            xa, xb = max(x0, 0), min(x1, size)
            if xb > xa:
                blk = np.ones((y1 - y0, xb - xa), np.float32)
                ax_ = np.minimum(np.arange(xb - xa), np.arange(xb - xa)[::-1])[None, :] + 1
                ay_ = np.minimum(np.arange(y1 - y0), np.arange(y1 - y0)[::-1])[:, None] + 1
                bev = np.minimum(ax_, ay_).astype(np.float32)
                blk = 0.82 + 0.18 * np.clip(bev / 10.0, 0, 1)
                img[y0:y1, xa:xb] = col * blk[..., None]
            x += w_
    img *= (0.84 + 0.26 * n)[..., None]
    return _u8(img)


def blocks(size=1024, seed=13, base='#E6E2D6', mortar='#B8B2A4', rows=4, cols=2):
    """Painted cinder blocks (prison, school, back office)."""
    img = bricks(size, seed, base, mortar, rows, cols, var=0.03).astype(np.float32)
    img *= (0.97 + 0.05 * noise(size, size, 30, seed, 2))[..., None]
    return _u8(img)


def tiles(size=1024, a='#E8E8E4', b='#3A5A9A', n=4, grout='#9A9A96', checker=True, seed=14):
    img = np.zeros((size, size, 3), np.float32)
    st = size // n
    for i in range(n):
        for j in range(n):
            colr = rgb(a) if (not checker or (i + j) % 2 == 0) else rgb(b)
            img[i * st:(i + 1) * st, j * st:(j + 1) * st] = colr
    for k in range(n + 1):
        cv2.line(img, (k * st, 0), (k * st, size), rgb(grout).tolist(), 4)
        cv2.line(img, (0, k * st), (size, k * st), rgb(grout).tolist(), 4)
    img *= (0.95 + 0.08 * noise(size, size, 200, seed, 3))[..., None]
    return _u8(img)


def carpet(size=1024, seed=15, base='#2A4EB8', pattern=None):
    n1 = noise(size, size, 6, seed, 2)
    n2 = noise(size, size, 200, seed + 1, 3)
    img = rgb(base) * (0.85 + 0.2 * n1[..., None]) * (0.92 + 0.14 * n2[..., None])
    if pattern == 'squares':
        st = size // 4
        for k in range(5):
            cv2.line(img, (k * st, 0), (k * st, size), (rgb(base) * 0.85).tolist(), 3)
            cv2.line(img, (0, k * st), (size, k * st), (rgb(base) * 0.85).tolist(), 3)
    return _u8(img)


def ceiling(size=1024, base='#F2F2EE', grid='#C8C8C2', n=2):
    img = np.full((size, size, 3), rgb(base), np.float32)
    st = size // n
    for k in range(n + 1):
        cv2.line(img, (k * st, 0), (k * st, size), rgb(grid).tolist(), 10)
        cv2.line(img, (0, k * st), (size, k * st), rgb(grid).tolist(), 10)
    img *= (0.97 + 0.05 * noise(size, size, 100, 3, 2))[..., None]
    return _u8(img)


def strata(size=1024, seed=16, cols=('#C8442E', '#D8582E', '#E2703A', '#C23C2C', '#E8843E', '#B43426')):
    """Banded canyon rock (the railroad Short): warm red-orange layers, darker diagonal brush streaks and
    fine vertical cracks, like the reference's painted cliff."""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    n = noise(size, size, 180, seed, 4)
    band = (yy / size * len(cols) + (n - 0.5) * 0.6) % len(cols)
    pal = np.array([rgb(c_) for c_ in cols], np.float32)
    k0 = np.floor(band).astype(int) % len(cols)
    k1 = (k0 + 1) % len(cols)
    f = band - np.floor(band)
    f = np.clip((f - 0.75) / 0.25, 0, 1)                  # wide flat layers, a short blend into the next
    f = f * f * (3 - 2 * f)
    img = pal[k0] * (1 - f[..., None]) + pal[k1] * f[..., None]
    streak = np.zeros((size, size), np.float32)
    for _ in range(70):
        x0, y0 = rng.uniform(0, size), rng.uniform(0, size)
        L, ang = rng.uniform(60, 220), rng.uniform(-0.5, -0.2)
        th = rng.uniform(10, 28)
        for ox in (-size, 0, size):
            for oy in (-size, 0, size):
                p0 = (int(x0 + ox), int(y0 + oy))
                p1 = (int(x0 + ox + L * math.cos(ang)), int(y0 + oy + L * math.sin(ang)))
                cv2.line(streak, p0, p1, float(rng.uniform(0.5, 1.0)), int(th))
    streak = cv2.GaussianBlur(streak, (0, 0), 6)
    img *= (1 - 0.3 * np.clip(streak, 0, 1))[..., None]
    v = np.abs(np.sin(xx / size * 2 * math.pi * 13 + n * 5))
    img *= (0.9 + 0.1 * v)[..., None]
    img *= (0.92 + 0.12 * noise(size, size, 25, seed + 5, 2))[..., None]
    return _u8(img)


def plaster(size=1024, seed=17, base='#EDE6D8'):
    n = noise(size, size, 160, seed, 4)
    img = rgb(base) * (0.94 + 0.08 * n[..., None])
    return _u8(img)


def wallpaper(size=1024, base='#7EB59A', stripe='#6AA088', n=8):
    img = np.full((size, size, 3), rgb(base), np.float32)
    st = size // n
    for k in range(n):
        img[:, k * st:k * st + st // 3] = rgb(stripe)
    return _u8(img)


def stripes(size=512, a='#3C5A9A', b='#EEF2F6', n=12, vertical=True):
    img = np.zeros((size, size, 3), np.uint8)
    st = size / n
    for k in range(n):
        x0, x1 = int(k * st), int((k + 0.55) * st)
        img[:, x0:x1] = rgb(a)
        img[:, x1:int((k + 1) * st)] = rgb(b)
    return img if vertical else np.ascontiguousarray(img.transpose(1, 0, 2))


def fabric(size=512, base='#C83A3A', check='#FFFFFF', n=8, seed=18):
    img = np.full((size, size, 3), rgb(base), np.float32)
    st = size // n
    for k in range(n):
        img[k * st:k * st + st // 4] = img[k * st:k * st + st // 4] * 0.6 + rgb(check) * 0.4
        img[:, k * st:k * st + st // 4] = img[:, k * st:k * st + st // 4] * 0.6 + rgb(check) * 0.4
    return _u8(img)


def wire(size=256, n=8, w=5):
    """A see-through wire grid (RGBA): use with tmode=3 for baskets, fences and cages."""
    img = np.zeros((size, size, 4), np.uint8)
    st = size // n
    for k in range(n + 1):
        img[:, max(0, k * st - w // 2):k * st + w // 2 + 1] = (220, 225, 230, 255)
        img[max(0, k * st - w // 2):k * st + w // 2 + 1, :] = (220, 225, 230, 255)
    return img


# ---------------------------------------------------------------- the toon look (cheese-and-pirates reference, Dec 2026)
def toon_sky(kind='day', seed=5, w=4096, h=2048):
    """Equirectangular sky of the reference: a deep blue gradient and big cel-shaded cumulus clouds (crisp white tops,
    a flat blue-grey underside) low over the horizon. kind: day, dawn, night (stars, no clouds), storm (night clouds).
    Top row = straight up, middle row = horizon."""
    import skia
    pal = {'day': ('#2D63C8', '#3F7FDB', '#79AEEA', '#A9CFF2', '#8FA9BF'),
           'dawn': ('#3C4A9E', '#7A6AB8', '#E89AA0', '#FFC98E', '#7A5A62'),
           'night': ('#0B1030', '#1A2156', '#33357A', '#4A4A8E', '#14162A'),
           'storm': ('#141936', '#262C5E', '#3B3F7C', '#55528E', '#151729')}[kind]
    el = (0.5 - (np.arange(h) + 0.5) / h) * math.pi
    t = np.clip(el / (math.pi / 2), -1, 1)
    stops = [(1.0, pal[0]), (0.5, pal[1]), (0.14, pal[2]), (0.0, pal[3]), (-0.04, pal[4]), (-1.0, pal[4])]
    col = np.zeros((h, 3), np.float32)
    for i in range(len(stops) - 1):
        a, ca = stops[i]
        b, cb = stops[i + 1]
        m = (t <= a) & (t >= b)
        k = ((a - t[m]) / (a - b))[:, None]
        col[m] = rgb(ca) * (1 - k) + rgb(cb) * k
    img = np.broadcast_to(col[:, None, :], (h, w, 3)).copy()
    rng = np.random.default_rng(seed)
    if kind == 'night':
        n = int(w * h * 0.0011)
        sy, sx = rng.integers(0, int(h * 0.46), n), rng.integers(0, w, n)
        b = rng.uniform(140, 255, n)
        img[sy, sx] = np.maximum(img[sy, sx], b[:, None])
    rgba = np.dstack([_u8(img), np.full((h, w), 255, np.uint8)])
    surf = skia.Surface(rgba)
    c = surf.getCanvas()
    if kind in ('day', 'dawn', 'storm'):
        top_c, mid_c, bot_c = {'day': ('#FFFFFF', '#E4EEFA', '#A9C0DE'), 'dawn': ('#FFE4D2', '#F4B8B4', '#B07EA6'),
                               'storm': ('#6A6E9E', '#4E5288', '#30335E')}[kind]
        n_cl = {'day': 13, 'dawn': 11, 'storm': 22}[kind]
        for k in range(n_cl):
            cx = (k + rng.uniform(0.1, 0.9)) * w / n_cl
            ce = rng.uniform(0.03, 0.42) ** 1.1
            base = h * 0.5 - ce * h * 0.5                        # the flat bottom of the cloud
            sz = rng.uniform(60, 135) * (1.0 - ce * 0.8)
            circles = []
            nb = int(rng.integers(5, 9))
            span = sz * rng.uniform(2.2, 3.6)
            for j in range(nb):
                u = (j + 0.5) / nb
                bx = cx - span / 2 + span * u + rng.normal(0, sz * 0.15)
                br = sz * (0.55 + 0.6 * math.sin(math.pi * u)) * rng.uniform(0.8, 1.1)
                by = base - br * rng.uniform(0.35, 0.75)
                circles.append((bx, by, br))
            for xs in (0.0, -w, w):
                body = skia.Path()
                for bx, by, br in circles:
                    body.addCircle(bx + xs, by, br)
                clip = skia.Path()
                clip.addRect(skia.Rect.MakeLTRB(cx + xs - span, 0, cx + xs + span, base))
                body = skia.Op(body, clip, skia.PathOp.kIntersect_PathOp)
                c.save()
                c.clipPath(body, doAntiAlias=True)
                c.drawPaint(skia.Paint(AntiAlias=True, Color=skia.Color(*rgb(bot_c).astype(int))))
                mid = skia.Path()
                for bx, by, br in circles:
                    mid.addCircle(bx + xs + br * 0.12, by - br * 0.22, br * 0.92)
                c.drawPath(mid, skia.Paint(AntiAlias=True, Color=skia.Color(*rgb(mid_c).astype(int))))
                top = skia.Path()
                for bx, by, br in circles:
                    top.addCircle(bx + xs + br * 0.22, by - br * 0.36, br * 0.8)
                c.drawPath(top, skia.Paint(AntiAlias=True, Color=skia.Color(*rgb(top_c).astype(int))))
                c.restore()
    return rgba[..., :3].copy()


def straw(size=512, base='#D8A447', seed=21, rows=9):
    """Coiled straw for skep beehives: fat horizontal rope bands, each with slanted strands and a dark groove."""
    rng = np.random.default_rng(seed)
    img = np.zeros((size, size, 3), np.float32)
    b = rgb(base)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    ph = (yy / size * rows) % 1.0
    band = np.sin(ph * math.pi) ** 0.6
    img[:] = b * (0.55 + 0.5 * band[..., None])
    strands = np.sin((xx * 0.18 + yy * 0.55) + rng.uniform(0, 6)) * 0.5 + 0.5
    img *= (0.88 + 0.16 * strands[..., None])
    n = noise(size, size, 40, seed) if 'noise' in globals() else 0.0
    img *= (0.92 + 0.12 * np.asarray(n)[..., None]) if not np.isscalar(n) else 1.0
    groove = np.clip(1 - np.abs(ph - 0.0) * 14, 0, 1) + np.clip(1 - np.abs(ph - 1.0) * 14, 0, 1)
    img = img * (1 - 0.55 * groove[..., None])
    return _u8(img)


def flagstones(size=1024, base='#A69684', mortar='#5C5045', seed=22, n=7, var=0.13):
    """Irregular paving stones (a jittered Voronoi), soft painterly variation, dark mortar lines."""
    rng = np.random.default_rng(seed)
    g = n
    pts = []
    for i in range(g):
        for j in range(g):
            pts.append(((i + rng.uniform(0.15, 0.85)) / g * size, (j + rng.uniform(0.15, 0.85)) / g * size))
    pts = np.array(pts, np.float32)
    allp = np.concatenate([pts + np.array([dx, dy]) * size for dx in (-1, 0, 1) for dy in (-1, 0, 1)])
    cols = np.concatenate([rng.uniform(1 - var, 1 + var, len(pts))] * 9)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    d1 = np.full((size, size), 1e9, np.float32)
    d2 = np.full((size, size), 1e9, np.float32)
    idx = np.zeros((size, size), np.int32)
    for k, (px, py) in enumerate(allp):
        d = (xx - px) ** 2 + (yy - py) ** 2
        closer = d < d1
        d2 = np.where(closer, d1, np.minimum(d2, d))
        idx = np.where(closer, k, idx)
        d1 = np.where(closer, d, d1)
    edge = np.sqrt(d2) - np.sqrt(d1)
    b = rgb(base)
    img = b[None, None] * cols[idx][..., None]
    img *= (0.9 + 0.2 * noise(size, size, 60, seed)[..., None])
    rim = np.clip(edge / 14.0, 0, 1)
    img = img * (0.78 + 0.22 * rim[..., None])
    m = np.clip(1 - edge / 5.0, 0, 1)
    img = img * (1 - m[..., None]) + rgb(mortar)[None, None] * m[..., None]
    return _u8(img)
