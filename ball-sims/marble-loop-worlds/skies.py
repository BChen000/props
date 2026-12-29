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


HAZE = {"aurora": (0.022, 0.085, 0.100), "synth": (0.22, 0.014, 0.21), "ocean": (0.010, 0.150, 0.280)}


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


def write(name, path):
    r = globals()[name](*dirs())
    img, star = r if isinstance(r, tuple) else (r, np.ones(r.shape[:2]))
    img = np.concatenate([img, star[..., None]], -1).astype(np.float32)
    with open(path, "wb") as fh:
        np.array([SW, SH], np.int32).tofile(fh)
        img.tofile(fh)


if __name__ == "__main__":
    write(sys.argv[1], sys.argv[2])
