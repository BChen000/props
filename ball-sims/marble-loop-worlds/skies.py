"""Sky textures for loopworld.c: equirectangular, linear RGB floats, azimuth 0 along +y in the middle.
The fourth channel says how much of the tracer's procedural stars shows. The retro sun is drawn in the tracer too;
everything else is painted here from noise. HAZE is the colour a world's floor fades into at the horizon."""
import os
import sys
import numpy as np

SW = int(os.environ.get("SKYW", 4096))
SH = SW // 2
PX = np.pi / SH                                  # one texel, for soft edges


def _lat(seed, n=64):
    return np.random.default_rng(seed).random((n, n, n)).astype(np.float32)


def noise(p, lat):
    n = lat.shape[0]
    i = np.floor(p).astype(np.int32)
    f = (p - i).astype(np.float32)
    f = f * f * (3 - 2 * f)
    i %= n
    j = (i + 1) % n
    fx, fy, fz = f[..., 0], f[..., 1], f[..., 2]
    x0, y0, z0, x1, y1, z1 = i[..., 0], i[..., 1], i[..., 2], j[..., 0], j[..., 1], j[..., 2]
    c00 = lat[x0, y0, z0] * (1 - fx) + lat[x1, y0, z0] * fx
    c10 = lat[x0, y1, z0] * (1 - fx) + lat[x1, y1, z0] * fx
    c01 = lat[x0, y0, z1] * (1 - fx) + lat[x1, y0, z1] * fx
    c11 = lat[x0, y1, z1] * (1 - fx) + lat[x1, y1, z1] * fx
    return (c00 * (1 - fy) + c10 * fy) * (1 - fz) + (c01 * (1 - fy) + c11 * fy) * fz


def fbm(p, lat, octaves=6, gain=0.52):
    a, s, tot, out = 1.0, 1.0, 0.0, 0.0
    for o in range(octaves):
        out = out + a * noise(p * s + o * 17.3, lat)
        tot += a
        a *= gain
        s *= 2.03
    return out / tot


def dirs():
    az = ((np.arange(SW) + 0.5) / SW - 0.5) * 2 * np.pi
    el = np.pi / 2 - (np.arange(SH) + 0.5) / SH * np.pi
    az, el = np.meshgrid(az.astype(np.float32), el.astype(np.float32))
    d = np.stack([np.cos(el) * np.sin(az), np.cos(el) * np.cos(az), np.sin(el)], -1).astype(np.float32)
    return az, el, d


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def ramp(x, stops):
    xs = [s[0] for s in stops]
    return np.stack([np.interp(x, xs, [s[1][c] for s in stops]) for c in range(3)], -1).astype(np.float32)


def hexl(h):
    c = np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


HAZE = {"aurora": (0.022, 0.085, 0.100), "synth": (0.22, 0.014, 0.21), "ocean": (0.010, 0.150, 0.280),
        "spring": (0.16, 0.34, 0.36), "sea": (0.10, 0.34, 0.46), "moon": (0.27, 0.115, 0.36),
        "isles": (0.10, 0.35, 0.44), "treasure": (0.36, 0.33, 0.22), "rainbow": (0.12, 0.35, 0.46), "alps": (0.17, 0.38, 0.47), "candy": (0.36, 0.30, 0.44),
        "nye": (0.30, 0.15, 0.20), "orchard": (0.16, 0.40, 0.44), "volcano": (0.28, 0.36, 0.38), "crystal": (0.22, 0.36, 0.48), "meadow": (0.26, 0.40, 0.38)}


def horizon(img, el, name, w):
    k = np.exp(-(el / w) ** 2)[..., None]
    return img * (1 - k) + np.array(HAZE[name]) * k


def lava(az, el, d):
    """Black smoke above, a glowing sea of lava far below."""
    img = ramp(el, [(-1.57, (0.22, 0.028, 0.004)), (-0.95, (0.15, 0.017, 0.004)), (-0.55, (0.085, 0.009, 0.004)), (-0.22, (0.050, 0.006, 0.005)),
                    (0.05, (0.018, 0.004, 0.006)), (0.6, (0.007, 0.003, 0.006)), (1.57, (0.003, 0.002, 0.004))])
    n = fbm(d * 2.6, _lat(1))
    m = fbm(d * 5.5 + n[..., None] * 1.6, _lat(2))
    img *= (0.35 + 1.5 * ss(0.32, 0.72, m))[..., None]
    # lava far below, seen from above as a plane: dark crust with bright cracks
    q = np.maximum(-d[..., 2], 0.05)
    p = np.stack([d[..., 0] / q * 5.0, d[..., 1] / q * 5.0, 0 * q], -1)
    w = fbm(p * 0.45 + 3, _lat(3), 4)
    r1 = np.abs(fbm(p * 0.75 + w[..., None] * 2.2, _lat(4), 5) - 0.5)
    crack = np.exp(-(r1 / 0.018) ** 1.2)
    pool = ss(0.60, 0.78, fbm(p * 0.33 + 9, _lat(5), 4))
    below = ss(-0.20, -0.62, el)
    img += (np.array([1.25, 0.24, 0.015]) * (crack * 0.8)[..., None] + np.array([0.55, 0.075, 0.004]) * pool[..., None]) * below[..., None]
    smoke = ss(0.42, 0.70, fbm(d * np.array([2.0, 2.0, 4.5]) + 11, _lat(6))) * np.exp(-((el - 0.02) / 0.42) ** 2)
    img += np.array([0.085, 0.016, 0.010]) * smoke[..., None]
    return img


def clouds(az, el, d):
    """Late sun straight ahead over a sea of clouds: blue above, magenta and orange at the horizon."""
    img = ramp(el, [(-1.57, (0.10, 0.035, 0.17)), (-0.35, (0.24, 0.060, 0.23)), (-0.06, (0.62, 0.15, 0.20)), (0.0, (0.95, 0.30, 0.13)), (0.06, (0.80, 0.19, 0.17)),
                    (0.17, (0.42, 0.105, 0.29)), (0.36, (0.115, 0.095, 0.40)), (0.8, (0.035, 0.075, 0.36)), (1.57, (0.02, 0.05, 0.28))])
    sun = np.array([0.0, 0.9945, 0.105])
    cs = d @ sun
    ang = np.arccos(np.clip(cs, -1, 1))
    disc = ss(0.062, 0.058, ang)[..., None]
    img = img + np.array([1.3, 0.55, 0.16]) * np.exp(-(ang / 0.13) ** 1.3)[..., None] * 0.75 + np.array([0.30, 0.09, 0.05]) * np.exp(-(ang / 0.45))[..., None]
    img = img * (1 - disc) + np.array([2.6, 1.55, 0.62]) * disc
    for side, lat0, scale, lo, hi, kk in ((-1, 20, 0.80, 0.42, 0.60, 1.0), (1, 30, 0.62, 0.50, 0.66, 0.90)):
        q = np.maximum(side * d[..., 2], 0) + 0.085
        p = np.stack([d[..., 0] / q, d[..., 1] / q, 0 * q + 0.5], -1) * scale
        warp = fbm(p * 0.9, _lat(lat0), 3)[..., None] * 1.1
        n = fbm(p * 1.25 + warp, _lat(lat0 + 1), 7, 0.55)
        toward = fbm((p + np.array([0.0, 0.18, 0])) * 1.25 + warp, _lat(lat0 + 1), 7, 0.55)
        dens = ss(lo, hi, n) * ss(0.004, 0.05, side * el) * kk
        lit = np.clip(0.42 + (n - toward) * 6.5, 0, 1.2)[..., None]
        near = np.exp(-(ang / 0.55))[..., None]
        shade = np.array([0.15, 0.050, 0.25]) if side < 0 else np.array([0.20, 0.070, 0.31])
        light = np.array([0.92, 0.36, 0.33]) * (1 - near) + np.array([1.35, 0.62, 0.30]) * near
        c = shade * (1 - lit) + light * lit
        far = np.exp(-np.abs(el) / 0.06)[..., None]
        c = c * (1 - 0.65 * far) + np.array([0.88, 0.27, 0.17]) * 0.65 * far
        img = img * (1 - dens[..., None]) + c * dens[..., None]
    return img


def aurora(az, el, d):
    """Night over a frozen lake: green curtains with violet tops behind a low row of snowy mountains."""
    img = ramp(el, [(-1.57, (0.002, 0.006, 0.012)), (0.0, (0.012, 0.055, 0.075)), (0.10, (0.010, 0.040, 0.066)), (0.30, (0.006, 0.018, 0.048)),
                    (0.8, (0.003, 0.008, 0.028)), (1.57, (0.002, 0.005, 0.018))])
    ca, sa = np.cos(az), np.sin(az)
    glow = 0
    for i, (base, amp, f, h, g) in enumerate(((0.115, 0.11, 2.0, 0.20, 1.05), (0.20, 0.16, 1.4, 0.26, 0.95), (0.46, 0.20, 1.1, 0.34, 0.65))):
        ring = np.stack([ca * f + 5 * i, sa * f, 0 * az + 0.35 * i], -1)
        curve = base + amp * 2.2 * (fbm(ring * 2.4, _lat(40 + i), 3) - 0.5) + 0.03 * (noise(ring * 10, _lat(43 + i)) - 0.5)
        ray = fbm(np.stack([ca * 20 * f, sa * 20 * f, 0 * az + el * 0.6], -1), _lat(46 + i), 4, 0.6)
        patch = 0.35 + 0.65 * ss(0.34, 0.60, fbm(ring * 1.8 + 7, _lat(49 + i), 2))
        y = (el - curve) / h
        prof = np.where(y < 0, np.exp(-(y / 0.06) ** 2), np.exp(-np.maximum(y, 0) / 0.50)) * (0.35 + 1.45 * ss(0.36, 0.70, ray)) * patch * g
        t = np.clip(y / 0.95, 0, 1)[..., None]
        img = img + (np.array([0.03, 0.80, 0.33]) * (1 - t) ** 1.3 + np.array([0.46, 0.06, 0.80]) * t * 1.2) * prof[..., None] * 0.80
        glow = glow + prof
    star = np.clip(1 - glow * 0.7, 0.15, 1) * ss(0.02, 0.12, el)
    for i, (h0, h1, f, dark, snow) in enumerate(((0.020, 0.072, 9.0, (0.010, 0.045, 0.060), (0.050, 0.170, 0.175)), (0.004, 0.044, 14.0, (0.003, 0.014, 0.022), (0.020, 0.072, 0.080)))):
        r3 = lambda sh: np.stack([np.cos(az + sh) * f, np.sin(az + sh) * f, 0 * az + 3 * i + 0.5], -1)
        def ht(sh):
            r = 1 - np.abs(2 * fbm(r3(sh), _lat(55 + i), 5, 0.48) - 1)
            return h0 + h1 * ss(0.45, 1.0, r)
        top = ht(0.0)
        inside = ss(PX, -PX, el - top) * (el > -0.01)
        slope = (ht(0.012) - ht(-0.012)) / 0.024                     # faces turned to the aurora catch its light
        face = ss(-0.7, 0.9, slope + 0.5 * (fbm(r3(0.0) * 4 + el[..., None] * 25, _lat(59 + i), 3) - 0.5))[..., None]
        rim = np.exp(-np.clip((top - el) / 0.0035, 0, 60))[..., None]
        c = np.array(dark) * (1 - face * 0.55) + np.array(snow) * face * 0.55 + np.array(snow) * rim * 0.9
        c = c * (0.55 + 0.45 * np.clip(el / np.maximum(top, 1e-3), 0, 1))[..., None]
        img = img * (1 - inside[..., None]) + c * inside[..., None]
        star = star * (1 - inside)
    return horizon(img, el, "aurora", 0.012), star


def synth(az, el, d):
    """Deep purple dusk behind the retro sun, with thin glowing haze and a bright studio strip behind the camera for the chrome."""
    img = ramp(el, [(-1.57, (0.008, 0.002, 0.018)), (-0.01, (0.20, 0.012, 0.20)), (0.012, (0.42, 0.030, 0.34)), (0.10, (0.20, 0.018, 0.27)), (0.28, (0.060, 0.012, 0.17)),
                    (0.6, (0.016, 0.006, 0.075)), (1.57, (0.006, 0.003, 0.035))])
    haze = fbm(np.stack([np.cos(az) * 2, np.sin(az) * 2, el * 16], -1), _lat(70), 5)
    img *= (0.70 + 0.7 * haze)[..., None]
    back = np.exp(-((np.abs(az) - np.pi) / 0.95) ** 2)
    img += (np.array([0.20, 0.95, 1.30]) * np.exp(-((el - 0.62) / 0.16) ** 2)[..., None] + np.array([1.25, 0.22, 0.95]) * np.exp(-((el - 0.12) / 0.12) ** 2)[..., None]
            + np.array([1.1, 1.05, 1.2]) * np.exp(-((el - 1.12) / 0.15) ** 2)[..., None]) * back[..., None]
    # far neon mountains
    ring = np.stack([np.cos(az) * 7, np.sin(az) * 7, 0 * az], -1)
    away = ss(0.10, 0.42, np.abs(az))
    top = 0.004 + 0.085 * away * ss(0.30, 0.95, 1 - np.abs(2 * fbm(ring, _lat(71), 4) - 1))
    m = (ss(PX, -PX, el - top) * (el > -0.02) * (np.abs(az) < 2.2))[..., None]
    img = img * (1 - m) + np.array([0.020, 0.004, 0.045]) * m
    img += np.array([0.25, 0.95, 1.1]) * (np.exp(-((el - top) / PX) ** 2) * (np.abs(az) < 2.2) * away)[..., None] * 0.9
    return horizon(img, el, "synth", 0.010), (1 - m[..., 0]) * ss(0.03, 0.12, el)


def ocean(az, el, d):
    """Under water: bright surface above with light shafts, blue haze ahead, dark below."""
    img = ramp(el, [(-1.57, (0.004, 0.045, 0.10)), (-0.35, (0.006, 0.075, 0.16)), (0.0, (0.008, 0.135, 0.27)), (0.18, (0.010, 0.22, 0.40)), (0.42, (0.025, 0.42, 0.60)),
                    (0.75, (0.16, 0.85, 1.0)), (1.57, (0.55, 1.25, 1.3))])
    # shafts fan out from a point high ahead
    src = np.array([0.35, 0.62, 0.70]) / np.linalg.norm([0.35, 0.62, 0.70])
    u = np.cross(src, [0, 0, 1.0]); u /= np.linalg.norm(u)
    v = np.cross(u, src)
    ang = np.arctan2(d @ u, -(d @ v))
    far = np.arccos(np.clip(d @ src, -1, 1))
    ray = fbm(np.stack([np.cos(ang) * 5, np.sin(ang) * 5, 0 * ang], -1), _lat(80), 4, 0.65)
    shaft = ss(0.46, 0.74, ray) * np.exp(-far / 0.62) * ss(0.02, 0.25, far)
    img += np.array([0.16, 0.85, 0.95]) * shaft[..., None] * 1.15
    img += np.array([0.35, 1.0, 1.0]) * np.exp(-(far / 0.20) ** 2)[..., None] * 0.9
    img *= (0.86 + 0.28 * fbm(d * 3.0, _lat(81), 4))[..., None]
    return horizon(img, el, "ocean", 0.085)


# ---- bright worlds (Dec 30 2026)
def puffs(img, az, el, base, h, f, seed, light, shade, haze=(1, 1, 1), hz=0.0, cover=0.45):
    """A bank of cumulus standing on the horizon: round tops, lit from above, soft shaded undersides."""
    ca, sa = np.cos(az) * f, np.sin(az) * f
    bil = lambda p, s, o: 1 - np.abs(2 * fbm(p, _lat(s), o, 0.5) - 1)
    ring = np.stack([ca, sa, 0 * az + seed * 0.37], -1)
    big = ss(cover, 0.95, fbm(ring * 0.55, _lat(seed), 3, 0.5) * 0.55 + bil(ring * 1.0, seed + 1, 3) * 0.45)
    lump = np.stack([ca * 3.2, sa * 3.2, el * f * 3.2], -1)
    b1 = bil(lump, seed + 2, 5)
    top = base + h * big * (0.72 + 0.42 * b1)
    y = (top - el) / np.maximum(h, 1e-3)
    a = ss(0.0, 0.035, y) * ss(base - 0.02, base + 0.012, el) * ss(0.02, 0.10, big)
    up = np.stack([ca * 3.2, sa * 3.2, (el + 0.035) * f * 3.2], -1)
    lit = np.clip(0.80 - 0.55 * y / np.maximum(big, 0.15) + 2.0 * (b1 - bil(up, seed + 2, 5)) + 0.45 * (b1 - 0.55), 0, 1.12)[..., None]
    c = np.array(shade) * (1 - lit) + np.array(light) * lit
    c = c * (1 - hz) + np.array(haze) * hz
    return img * (1 - a[..., None]) + c * a[..., None]


def deck(img, d, el, seed, light, shade, far, lo=0.40, hi=0.60, scale=0.8, k=1.0, side=-1):
    """A sheet of cloud below (side -1) or high above (side 1), shrinking toward the horizon."""
    q = np.maximum(side * d[..., 2], 0) + 0.085
    p = np.stack([d[..., 0] / q, d[..., 1] / q, 0 * q + 0.5], -1) * scale
    warp = fbm(p * 0.9, _lat(seed), 3)[..., None] * 1.1
    n = fbm(p * 1.25 + warp, _lat(seed + 1), 7, 0.55)
    toward = fbm((p + np.array([0.0, 0.18, 0])) * 1.25 + warp, _lat(seed + 1), 7, 0.55)
    dens = ss(lo, hi, n) * ss(0.004, 0.05, side * el) * k
    lit = np.clip(0.50 + (n - toward) * 6.5, 0, 1.15)[..., None]
    c = np.array(shade) * (1 - lit) + np.array(light) * lit
    w = np.exp(-np.abs(el) / 0.07)[..., None]
    c = c * (1 - 0.7 * w) + np.array(far) * 0.7 * w
    return img * (1 - dens[..., None]) + c * dens[..., None]


def sundisc(img, d, az, el, r, col, glow, w):
    s = np.array([np.cos(el) * np.sin(az), np.cos(el) * np.cos(az), np.sin(el)])
    ang = np.arccos(np.clip(d @ s, -1, 1))
    img = img + np.array(glow) * np.exp(-(ang / w) ** 1.2)[..., None]
    m = (ss(r * 1.04, r * 0.96, ang) if r else 0 * ang)[..., None]
    return img * (1 - m) + np.array(col) * m


def deepen(img, gain, sat):
    """Take a bright sky down to the winners' level (50-66% on screen) and push its colour."""
    y = (img @ np.array([0.3, 0.59, 0.11]))[..., None]
    return np.maximum(y + (img - y) * sat, 0.002) * gain


def noon(az, el, d):
    """A clear blue day high above white clouds."""
    img = ramp(el, [(-1.57, (0.05, 0.20, 0.52)), (-0.35, (0.09, 0.32, 0.72)), (-0.05, (0.36, 0.66, 0.95)), (0.0, (0.52, 0.78, 0.98)), (0.08, (0.32, 0.64, 0.96)),
                    (0.28, (0.085, 0.36, 0.86)), (0.7, (0.035, 0.20, 0.68)), (1.57, (0.02, 0.12, 0.50))])
    img = sundisc(img, d, -0.30, 0.52, 0.03, (3, 2.8, 2.4), (0.55, 0.45, 0.28), 0.25)
    img = deck(img, d, el, 120, (1.15, 1.18, 1.22), (0.30, 0.52, 0.86), (0.80, 0.92, 1.02), 0.44, 0.60)
    img = puffs(img, az, el, -0.015, 0.20, 3.2, 130, (1.05, 1.10, 1.16), (0.42, 0.62, 0.92), (0.52, 0.78, 0.98), 0.30)
    img = puffs(img, az, el, -0.03, 0.105, 5.2, 140, (1.30, 1.28, 1.26), (0.42, 0.62, 0.95), (0.6, 0.82, 1.0), 0.06, 0.40)
    return deepen(img, 0.52, 1.30)


def cotton(az, el, d):
    """Cotton-candy clouds: pink and white heaps in a mint and baby-blue sky."""
    img = ramp(el, [(-1.57, (0.30, 0.16, 0.52)), (-0.35, (0.62, 0.26, 0.60)), (-0.05, (0.98, 0.55, 0.62)), (0.0, (1.0, 0.70, 0.66)), (0.07, (0.62, 0.80, 0.82)),
                    (0.18, (0.16, 0.66, 0.78)), (0.5, (0.07, 0.40, 0.78)), (1.57, (0.05, 0.22, 0.60))])
    img = sundisc(img, d, 0.22, 0.40, 0.03, (3, 2.6, 2.3), (0.50, 0.32, 0.28), 0.30)
    img = deck(img, d, el, 150, (1.18, 0.74, 0.86), (0.52, 0.20, 0.60), (1.02, 0.66, 0.70), 0.42, 0.60)
    img = puffs(img, az, el, -0.015, 0.135, 2.8, 160, (1.20, 0.70, 0.86), (0.70, 0.26, 0.72), (1.0, 0.66, 0.70), 0.16)
    img = puffs(img, az, el, -0.03, 0.075, 4.6, 170, (1.32, 0.82, 0.90), (0.85, 0.24, 0.60), (1.0, 0.66, 0.70), 0.05, 0.40)
    return deepen(img, 0.54, 1.40)


def spring(az, el, d):
    """A mild spring morning: pale blue sky, small clouds, three rows of soft green hills behind a lake."""
    img = ramp(el, [(-1.57, (0.10, 0.34, 0.36)), (0.0, (0.72, 0.88, 0.92)), (0.10, (0.46, 0.76, 0.95)), (0.32, (0.16, 0.50, 0.90)), (0.8, (0.06, 0.28, 0.76)), (1.57, (0.03, 0.17, 0.58))])
    img = sundisc(img, d, -0.16, 0.42, 0.0, (1, 1, 1), (0.50, 0.40, 0.22), 0.22)
    img = puffs(img, az, el, 0.05, 0.17, 3.0, 180, (1.16, 1.12, 1.12), (0.58, 0.66, 0.86), (0.72, 0.88, 0.94), 0.22, 0.52)
    for i, (h0, h1, f, lo, hi, hz) in enumerate(((0.050, 0.075, 3.0, (0.10, 0.34, 0.30), (0.26, 0.58, 0.40), 0.52), (0.022, 0.055, 4.4, (0.06, 0.32, 0.12), (0.26, 0.62, 0.16), 0.24),
                                                  (0.004, 0.030, 7.0, (0.05, 0.30, 0.05), (0.38, 0.70, 0.10), 0.05))):
        ring = np.stack([np.cos(az) * f, np.sin(az) * f, 0 * az + 2.3 * i], -1)
        top = h0 + h1 * ss(0.25, 0.75, fbm(ring, _lat(190 + i), 3, 0.42)) + (0.004 * (fbm(ring * 22, _lat(193 + i), 3, 0.6) - 0.5) if i else 0)
        tree = fbm(np.stack([np.cos(az) * f * 14, np.sin(az) * f * 14, el * f * 26], -1), _lat(196 + i), 4, 0.6)
        g = np.clip(el / np.maximum(top, 1e-3), 0, 1)
        t = np.clip(0.25 + 0.55 * g + 1.5 * (tree - 0.5), 0, 1)[..., None]
        c = np.array(lo) * (1 - t) + np.array(hi) * t
        c = c * (1 - hz) + np.array((0.66, 0.84, 0.92)) * hz
        m = (ss(PX, -PX, el - top) * (el > -0.01))[..., None]
        img = img * (1 - m) + c * m
        if i == 2:                                           # blossom trees along the shore
            tr = np.stack([np.cos(az) * 17, np.sin(az) * 17, 0 * az], -1)
            crown = 0.004 + 0.034 * np.sqrt(ss(0.42, 0.80, noise(tr, _lat(200)))) * (0.55 + 0.9 * fbm(tr * 4, _lat(201), 3))
            leaf = fbm(np.stack([np.cos(az) * 150, np.sin(az) * 150, el * 150], -1), _lat(202), 3, 0.6)
            t = np.clip(0.35 + 0.5 * el / np.maximum(crown, 1e-3) + 1.3 * (leaf - 0.5), 0, 1.1)[..., None]
            c = np.array((0.70, 0.12, 0.30)) * (1 - t) + np.array((1.10, 0.62, 0.74)) * t
            m = (ss(PX, -PX, el - crown + 0.006 * (leaf - 0.5)) * (crown > 0.010) * (el > -0.01))[..., None]
            img = img * (1 - m) + c * m
    return horizon(deepen(img, 0.60, 1.30), el, "spring", 0.004)


def sea(az, el, d):
    """A tropical noon: deep blue sky, towering white clouds, sun high ahead."""
    img = ramp(el, [(-1.57, (0.01, 0.20, 0.32)), (0.0, (0.46, 0.78, 0.95)), (0.09, (0.24, 0.62, 0.95)), (0.30, (0.050, 0.34, 0.84)), (0.7, (0.02, 0.17, 0.62)), (1.57, (0.015, 0.10, 0.45))])
    img = sundisc(img, d, 0.10, 0.46, 0.009, (14, 12.5, 10), (0.75, 0.62, 0.36), 0.28)
    img = puffs(img, az, el, 0.004, 0.27, 2.4, 210, (1.18, 1.16, 1.12), (0.46, 0.62, 0.88), (0.46, 0.78, 0.95), 0.22, 0.48)
    img = puffs(img, az, el, 0.0, 0.10, 5.0, 220, (1.25, 1.22, 1.18), (0.52, 0.68, 0.90), (0.5, 0.80, 0.95), 0.10, 0.46)
    return horizon(deepen(img, 0.55, 1.25), el, "sea", 0.004)


def ridge_line(img, az, el, i, h0, h1, f, lo, hi, hz, haze, seed):
    """One row of rounded green land on the horizon."""
    q = fbm(np.stack([np.cos(az) * f, np.sin(az) * f, 0 * az + 2.3 * i + seed * 0.11], -1), _lat(seed), 3, 0.42)
    top = h0 + h1 * ss(0.46, 0.78, q) - 0.012
    tree = fbm(np.stack([np.cos(az) * f * 14, np.sin(az) * f * 14, el * f * 26], -1), _lat(seed + 1), 4, 0.6)
    t = np.clip(0.25 + 0.55 * np.clip(el / np.maximum(top, 1e-3), 0, 1) + 1.5 * (tree - 0.5), 0, 1)[..., None]
    c = np.array(lo) * (1 - t) + np.array(hi) * t
    c = c * (1 - hz) + np.array(haze) * hz
    m = (ss(PX, -PX, el - top) * (el > -0.01))[..., None]
    return img * (1 - m) + c * m


def isles(az, el, d):
    """A bright lagoon: high blue sky, a few clouds, green islands far out."""
    img = ramp(el, [(-1.57, (0.01, 0.20, 0.32)), (0.0, (0.55, 0.84, 0.94)), (0.09, (0.26, 0.66, 0.94)), (0.30, (0.055, 0.38, 0.84)), (0.7, (0.02, 0.20, 0.64)), (1.57, (0.015, 0.11, 0.46))])
    img = sundisc(img, d, -0.22, 0.50, 0.009, (14, 12.5, 10), (0.70, 0.60, 0.36), 0.26)
    img = puffs(img, az, el, 0.05, 0.20, 2.8, 310, (1.18, 1.16, 1.12), (0.50, 0.66, 0.90), (0.5, 0.80, 0.94), 0.22, 0.54)
    img = puffs(img, az, el, 0.0, 0.08, 5.4, 320, (1.25, 1.22, 1.18), (0.54, 0.70, 0.90), (0.55, 0.84, 0.94), 0.14, 0.50)
    img = ridge_line(img, az, el, 0, 0.006, 0.105, 3.2, (0.10, 0.30, 0.32), (0.24, 0.50, 0.44), 0.46, (0.50, 0.80, 0.92), 330)
    img = ridge_line(img, az, el, 1, 0.002, 0.060, 5.0, (0.03, 0.22, 0.10), (0.26, 0.56, 0.16), 0.14, (0.50, 0.80, 0.92), 334)
    return horizon(deepen(img, 0.56, 1.28), el, "isles", 0.003)


def treasure(az, el, d):
    """Late gold light: warm clouds and a low sun over a teal sea."""
    img = ramp(el, [(-1.57, (0.02, 0.22, 0.30)), (0.0, (1.10, 0.74, 0.36)), (0.035, (0.98, 0.78, 0.50)), (0.085, (0.46, 0.74, 0.80)), (0.17, (0.12, 0.52, 0.78)), (0.34, (0.05, 0.36, 0.72)), (0.8, (0.03, 0.22, 0.58)), (1.57, (0.02, 0.13, 0.44))])
    img = sundisc(img, d, 0.10, 0.085, 0.024, (5, 4.0, 2.2), (0.55, 0.32, 0.08), 0.13)
    img = puffs(img, az, el, 0.004, 0.16, 3.4, 340, (1.34, 1.02, 0.62), (0.62, 0.46, 0.56), (0.98, 0.76, 0.48), 0.06, 0.60)
    img = puffs(img, az, el, 0.0, 0.055, 6.0, 350, (1.40, 1.04, 0.56), (0.74, 0.46, 0.46), (1.05, 0.78, 0.44), 0.05, 0.50)
    return horizon(deepen(img, 0.55, 1.22), el, "treasure", 0.004)


def rainbow(az, el, d):
    """After the rain: blue sky, white clouds and a wide rainbow standing on the water."""
    img = ramp(el, [(-1.57, (0.01, 0.20, 0.32)), (0.0, (0.60, 0.84, 0.95)), (0.10, (0.34, 0.68, 0.95)), (0.32, (0.09, 0.42, 0.88)), (0.7, (0.03, 0.22, 0.68)), (1.57, (0.02, 0.12, 0.48))])
    c = np.array([np.sin(0.02), np.cos(0.02), -0.16])
    c /= np.linalg.norm(c)
    ang = np.arccos(np.clip(d @ c, -1, 1))
    x = (ang - 0.315) / 0.070                                # 0 violet inside .. 1 red outside
    band = ss(0.0, 0.10, x) * ss(1.0, 0.90, x) * ss(-0.01, 0.03, el)
    hue = np.stack([np.interp(x, [0, .18, .36, .54, .72, 1], [ch[k] for ch in ((.50, .12, .95), (.10, .35, 1.0), (.05, .85, .55), (1.0, .95, .12), (1.0, .50, .06), (1.0, .12, .14))]) for k in range(3)], -1)
    img = img * (1 - 0.52 * band[..., None]) + hue * 1.15 * 0.52 * band[..., None]
    img = img + 0.07 * (ss(0.0, -0.2, x) * ss(-0.01, 0.03, el))[..., None]
    img = puffs(img, az, el, 0.0, 0.19, 2.6, 360, (1.20, 1.18, 1.16), (0.50, 0.64, 0.88), (0.6, 0.84, 0.95), 0.14, 0.52)
    img = puffs(img, az, el, 0.0, 0.07, 5.4, 370, (1.28, 1.25, 1.22), (0.56, 0.70, 0.92), (0.6, 0.84, 0.95), 0.06, 0.46)
    return horizon(deepen(img, 0.56, 1.30), el, "rainbow", 0.004)


def alps(az, el, d):
    """A cold clear morning: snowy peaks behind a teal lake."""
    img = ramp(el, [(-1.57, (0.02, 0.22, 0.30)), (0.0, (0.80, 0.92, 0.98)), (0.10, (0.52, 0.80, 0.97)), (0.32, (0.17, 0.52, 0.92)), (0.8, (0.05, 0.27, 0.74)), (1.57, (0.03, 0.15, 0.52))])
    img = sundisc(img, d, -0.30, 0.44, 0.009, (12, 11.5, 10.5), (0.55, 0.52, 0.42), 0.24)
    img = puffs(img, az, el, 0.10, 0.12, 3.4, 380, (1.18, 1.18, 1.18), (0.62, 0.74, 0.92), (0.75, 0.90, 0.97), 0.25, 0.58)
    for i, (h0, h1, f, hz) in enumerate(((0.024, 0.088, 5.0, 0.42), (0.006, 0.060, 8.0, 0.16))):
        r3 = lambda sh, up=0.0: np.stack([np.cos(az + sh) * f, np.sin(az + sh) * f, 0 * az + 3.1 * i + up], -1)

        def ht(sh):                                          # peaks: folded noise, sharp at the top
            a = 1 - np.abs(2 * fbm(r3(sh), _lat(390 + i), 2, 0.45) - 1)
            b = 1 - np.abs(2 * fbm(r3(sh) * 3.1, _lat(392 + i), 3, 0.5) - 1)
            return h0 + h1 * (0.80 * ss(0.35, 1.0, a) ** 1.2 + 0.34 * (b - 0.5))
        top = ht(0.0)
        y = np.clip((top - el) / h1, 0, 3)                   # how far below the ridge
        # gullies run down and outward from the ridge, so light and shadow streak down the faces
        fold = lambda sh: 1 - np.abs(2 * fbm(np.stack([np.cos(az + sh) * f * 5, np.sin(az + sh) * f * 5, y * 1.6 + 7 * i], -1), _lat(395 + i), 4, 0.55) - 1)
        slope = (ht(0.006) - ht(-0.006)) / 0.012 * 0.55 + (fold(0.004) - fold(-0.004)) / 0.008 * 0.030
        t = ss(-0.55, 0.55, slope)[..., None]
        bare = ss(0.62, 0.80, fold(0.0) * 0.55 + 0.30 * y + 0.12 * (1 - t[..., 0]))[..., None]
        snow = np.array((0.50, 0.68, 0.94)) * (1 - t) + np.array((1.30, 1.27, 1.22)) * t
        rock = np.array((0.10, 0.17, 0.28)) * (1 - t) + np.array((0.36, 0.42, 0.50)) * t
        c = snow * (1 - bare) + rock * bare
        c = c * (1 - hz) + np.array((0.70, 0.87, 0.97)) * hz
        m = (ss(PX, -PX, el - top) * (el > -0.01))[..., None]
        img = img * (1 - m) + c * m
    img = ridge_line(img, az, el, 2, 0.014, 0.016, 9.0, (0.02, 0.11, 0.11), (0.14, 0.33, 0.27), 0.06, (0.7, 0.87, 0.97), 402)
    return horizon(deepen(img, 0.56, 1.22), el, "alps", 0.003)


def candy(az, el, d):
    """Pink heaps of cloud over a mint sea."""
    img = ramp(el, [(-1.57, (0.05, 0.28, 0.34)), (0.0, (1.0, 0.76, 0.78)), (0.07, (0.86, 0.80, 0.90)), (0.20, (0.36, 0.72, 0.94)), (0.5, (0.12, 0.46, 0.88)), (1.57, (0.06, 0.24, 0.62))])
    img = sundisc(img, d, 0.24, 0.42, 0.0, (1, 1, 1), (0.45, 0.32, 0.26), 0.28)
    img = puffs(img, az, el, 0.004, 0.25, 2.5, 410, (1.24, 0.92, 1.02), (0.72, 0.46, 0.80), (0.96, 0.76, 0.84), 0.18, 0.48)
    img = puffs(img, az, el, 0.0, 0.10, 5.0, 420, (1.32, 0.96, 1.02), (0.86, 0.46, 0.74), (1.0, 0.78, 0.82), 0.08, 0.46)
    return horizon(deepen(img, 0.56, 1.30), el, "candy", 0.004)


def nye(az, el, d):
    """New Year's dusk: a bright peach and rose horizon under deep teal-blue, hills far out."""
    img = ramp(el, [(-1.57, (0.03, 0.14, 0.26)), (0.0, (1.10, 0.52, 0.30)), (0.025, (0.92, 0.38, 0.34)), (0.065, (0.46, 0.22, 0.42)), (0.13, (0.13, 0.13, 0.38)), (0.24, (0.045, 0.085, 0.28)), (0.9, (0.018, 0.045, 0.19)), (1.57, (0.012, 0.030, 0.14))])
    img = puffs(img, az, el, 0.004, 0.055, 4.6, 430, (1.05, 0.50, 0.44), (0.34, 0.20, 0.46), (0.90, 0.44, 0.44), 0.10, 0.58)
    img = ridge_line(img, az, el, 0, 0.004, 0.070, 3.4, (0.10, 0.10, 0.26), (0.20, 0.14, 0.32), 0.30, (0.80, 0.42, 0.46), 440)
    star = ss(0.20, 0.5, el)
    return horizon(deepen(img, 0.62, 1.25), el, "nye", 0.004), star


def orchard(az, el, d):
    """A juicy summer noon: warm-white clouds and lush green islands."""
    img = ramp(el, [(-1.57, (0.02, 0.24, 0.30)), (0.0, (0.72, 0.90, 0.88)), (0.09, (0.34, 0.76, 0.93)), (0.28, (0.06, 0.46, 0.88)), (0.7, (0.02, 0.24, 0.70)), (1.57, (0.015, 0.13, 0.50))])
    img = sundisc(img, d, 0.26, 0.45, 0.009, (14, 12.5, 9), (0.75, 0.62, 0.30), 0.28)
    img = puffs(img, az, el, 0.004, 0.24, 2.7, 450, (1.24, 1.18, 1.06), (0.60, 0.72, 0.86), (0.70, 0.88, 0.90), 0.18, 0.50)
    img = ridge_line(img, az, el, 0, 0.004, 0.085, 3.0, (0.05, 0.32, 0.26), (0.20, 0.60, 0.34), 0.34, (0.62, 0.86, 0.88), 460)
    img = ridge_line(img, az, el, 1, 0.004, 0.050, 5.4, (0.03, 0.26, 0.05), (0.44, 0.74, 0.10), 0.08, (0.62, 0.86, 0.88), 464)
    return horizon(deepen(img, 0.56, 1.30), el, "orchard", 0.003)


def volcano(az, el, d):
    """Clear morning sea with one smoking volcano straight ahead."""
    img = ramp(el, [(-1.57, (0.02, 0.22, 0.30)), (0.0, (0.94, 0.80, 0.66)), (0.06, (0.72, 0.80, 0.82)), (0.16, (0.30, 0.66, 0.88)), (0.36, (0.09, 0.42, 0.82)), (0.8, (0.03, 0.22, 0.62)), (1.57, (0.02, 0.12, 0.46))])
    img = sundisc(img, d, -0.34, 0.40, 0.009, (13, 11.5, 8.5), (0.72, 0.55, 0.30), 0.26)
    img = puffs(img, az, el, 0.004, 0.16, 3.2, 470, (1.24, 1.12, 1.00), (0.62, 0.62, 0.76), (0.86, 0.80, 0.74), 0.10, 0.56)
    k = 0.64                                                 # the whole mountain and its smoke fit above the horizon line of the Shorts
    a, e = ((az + np.pi) % (2 * np.pi) - np.pi - 0.01) / k, el / k
    rough = fbm(np.stack([a * 26, e * 26, 0 * a], -1), _lat(480), 4, 0.55) - 0.5
    for j in range(9):                                       # smoke leaning with the wind, lit from the left
        q = j / 8.0
        cx, cy, R = 0.004 + 0.105 * q ** 1.4, 0.158 + 0.062 * q ** 0.9, 0.017 + 0.030 * q
        n = fbm(np.stack([a * 34 + 3 * j, e * 34, 0 * a + j], -1), _lat(482), 4, 0.55)
        rr = np.hypot(a - cx, e - cy) / R + 1.1 * (n - 0.5)
        m = (ss(1.0, 0.45, rr) * (0.92 - 0.45 * q))[..., None]
        lit = np.clip(0.5 - 0.45 * (a - cx) / R + 0.5 * (e - cy) / R + 0.9 * (n - 0.5), 0, 1)[..., None]
        c = np.array((0.42, 0.38, 0.46)) * (1 - lit) + np.array((1.10, 0.98, 0.90)) * lit
        under = np.array((1.3, 0.38, 0.08)) * (0.55 * np.exp(-np.hypot(a, e - 0.155) / 0.022))[..., None]
        img = img * (1 - m) + (c + under) * m
    top = 0.150 - np.maximum(0, np.abs(a) - 0.021) ** 0.80 * 0.92 + 0.014 * rough
    top = np.where(np.abs(a) < 0.021, 0.147 + 0.010 * rough - 0.006 * np.cos(a / 0.021 * 1.57), top)
    s_ = np.clip(0.52 - a * 5.0 + 1.5 * rough, 0, 1)[..., None]
    c = np.array((0.10, 0.12, 0.17)) * (1 - s_) + np.array((0.36, 0.27, 0.22)) * s_
    green = ss(0.075, 0.02, e + 0.05 * rough)[..., None]
    c = c * (1 - green) + (np.array((0.04, 0.20, 0.12)) * (1 - s_) + np.array((0.20, 0.42, 0.13)) * s_) * green
    for off, wd, end in ((-0.010, 0.0050, 0.060), (0.013, 0.0045, 0.085), (0.001, 0.0065, 0.035)):   # streams of lava running apart
        x = a - off * (1 + 3.2 * (0.150 - e) / 0.12) - 0.006 * np.sin(e * 85 + off * 400)
        c = c + np.array((2.6, 0.62, 0.06)) * (np.exp(-(x / wd) ** 2) * ss(end, end + 0.03, e) * ss(0.156, 0.146, e))[..., None]
    c = c * 0.84 + np.array((0.70, 0.78, 0.82)) * 0.16
    m = (ss(PX, -PX, el - top * k) * (el > -0.01))[..., None]
    img = img * (1 - m) + c * m
    img = ridge_line(img, az, el, 2, 0.004, 0.030, 6.0, (0.03, 0.20, 0.10), (0.24, 0.48, 0.14), 0.12, (0.75, 0.82, 0.84), 490)
    return horizon(deepen(img, 0.56, 1.26), el, "volcano", 0.003)


def crystal(az, el, d):
    """Cool mint and lilac morning with high white cloud banks."""
    img = ramp(el, [(-1.57, (0.02, 0.24, 0.32)), (0.0, (0.86, 0.92, 0.96)), (0.08, (0.58, 0.84, 0.96)), (0.26, (0.24, 0.58, 0.95)), (0.6, (0.10, 0.32, 0.84)), (1.57, (0.05, 0.16, 0.56))])
    img = sundisc(img, d, 0.16, 0.43, 0.010, (15, 14, 12), (0.70, 0.66, 0.55), 0.30)
    img = puffs(img, az, el, 0.004, 0.26, 2.5, 500, (1.24, 1.20, 1.24), (0.62, 0.66, 0.94), (0.80, 0.90, 0.97), 0.18, 0.50)
    img = puffs(img, az, el, 0.0, 0.10, 5.2, 510, (1.30, 1.24, 1.28), (0.66, 0.68, 0.96), (0.84, 0.90, 0.97), 0.08, 0.46)
    return horizon(deepen(img, 0.56, 1.24), el, "crystal", 0.004)


def meadow(az, el, d):
    """Spring sky over hills in flower."""
    img = ramp(el, [(-1.57, (0.03, 0.26, 0.28)), (0.0, (0.98, 0.92, 0.78)), (0.07, (0.74, 0.88, 0.90)), (0.20, (0.34, 0.72, 0.94)), (0.45, (0.12, 0.46, 0.88)), (1.57, (0.04, 0.20, 0.58))])
    img = sundisc(img, d, -0.20, 0.40, 0.009, (14, 12.5, 9.5), (0.74, 0.60, 0.32), 0.30)
    img = puffs(img, az, el, 0.02, 0.20, 2.9, 520, (1.24, 1.16, 1.08), (0.70, 0.72, 0.90), (0.90, 0.90, 0.86), 0.16, 0.54)
    img = ridge_line(img, az, el, 0, 0.010, 0.080, 2.6, (0.16, 0.40, 0.34), (0.40, 0.66, 0.38), 0.36, (0.86, 0.90, 0.84), 530)
    img = ridge_line(img, az, el, 1, 0.008, 0.050, 4.2, (0.52, 0.16, 0.40), (1.02, 0.56, 0.72), 0.10, (0.86, 0.90, 0.84), 534)
    img = ridge_line(img, az, el, 2, 0.006, 0.022, 6.4, (0.05, 0.28, 0.08), (0.46, 0.70, 0.16), 0.04, (0.86, 0.90, 0.84), 538)
    return horizon(deepen(img, 0.56, 1.26), el, "meadow", 0.003)


def moon(az, el, d):
    """Lilac dusk with a huge pale moon over still water."""
    img = ramp(el, [(-1.57, (0.10, 0.05, 0.26)), (0.0, (0.86, 0.42, 0.62)), (0.07, (0.80, 0.40, 0.70)), (0.20, (0.50, 0.28, 0.72)), (0.42, (0.24, 0.17, 0.62)), (0.9, (0.10, 0.09, 0.42)), (1.57, (0.06, 0.05, 0.30))])
    ma, me, R = 0.0, 0.172, 0.118
    s = np.array([np.cos(me) * np.sin(ma), np.cos(me) * np.cos(ma), np.sin(me)])
    rt = np.array([np.cos(ma), -np.sin(ma), 0.0]); up = np.cross(rt, s)
    ang = np.arccos(np.clip(d @ s, -1, 1))
    x, y = (d @ rt) / R, (d @ up) / R
    img = img + np.array((0.46, 0.30, 0.36)) * np.exp(-np.maximum(ang - R, 0) / 0.11)[..., None] * 0.75
    p = np.stack([x * 1.5, y * 1.5, 0 * x], -1)
    sea_ = ss(0.48, 0.62, fbm(p + 4, _lat(230), 5, 0.55))
    fine = fbm(p * 5, _lat(231), 4, 0.6)
    face = (np.array((1.42, 1.22, 1.12)) * (1 - 0.30 * sea_)[..., None]) * (0.90 + 0.22 * fine)[..., None] * (0.82 + 0.18 * np.sqrt(np.clip(1 - x * x - y * y, 0, 1)))[..., None]
    m = ss(R + PX, R - PX, ang)[..., None]
    img = img * (1 - m) + face * m
    img = puffs(img, az, el, 0.0, 0.13, 3.4, 240, (1.12, 0.66, 0.78), (0.46, 0.22, 0.60), (0.84, 0.44, 0.64), 0.25, 0.50)
    img = puffs(img, az, el, -0.004, 0.055, 6.0, 250, (1.18, 0.72, 0.80), (0.56, 0.26, 0.60), (0.84, 0.44, 0.64), 0.10, 0.44)
    star = ss(0.22, 0.6, el) * (1 - m[..., 0])
    return horizon(deepen(img, 0.62, 1.30), el, "moon", 0.004), star


def write(name, path):
    r = globals()[name](*dirs())
    img, star = r if isinstance(r, tuple) else (r, np.ones(r.shape[:2]))
    img = np.concatenate([img, star[..., None]], -1).astype(np.float32)
    with open(path, "wb") as fh:
        np.array([SW, SH], np.int32).tofile(fh)
        img.tofile(fh)


if __name__ == "__main__":
    write(sys.argv[1], sys.argv[2])
