"""Nebula sky as an equirectangular linear-RGB float texture for loophop.c (stars are drawn in the tracer).
Azimuth 0 looks down the path (+y); the horizon gets a magenta glow band and violet / pink / teal clouds."""
import sys
import numpy as np

SW, SH = 2048, 1024
SEED = 5
BASE_LOW = np.array([0.004, 0.0035, 0.018])      # space below the path
BASE_HIGH = np.array([0.007, 0.006, 0.026])
GLOW = np.array([0.075, 0.020, 0.090])          # thin horizon band
GLOW_WIDE = np.array([0.018, 0.008, 0.045])
CLOUD_A = np.array([0.15, 0.022, 0.11])         # pink
CLOUD_B = np.array([0.045, 0.028, 0.17])        # violet
CLOUD_C = np.array([0.010, 0.085, 0.11])         # teal


def _lattice(rng, n=64):
    return rng.random((n, n, n)).astype(np.float32)


def vnoise(p, lat):
    n = lat.shape[0]
    i = np.floor(p).astype(np.int64)
    f = p - i
    f = f * f * (3 - 2 * f)
    out = 0
    for dz in (0, 1):
        for dy in (0, 1):
            for dx in (0, 1):
                v = lat[(i[..., 0] + dx) % n, (i[..., 1] + dy) % n, (i[..., 2] + dz) % n]
                w = (f[..., 0] if dx else 1 - f[..., 0]) * (f[..., 1] if dy else 1 - f[..., 1]) * (f[..., 2] if dz else 1 - f[..., 2])
                out = out + v * w
    return out


def fbm(p, lat, octaves=6, gain=0.55):
    a, s, tot = 1.0, 1.0, 0.0
    out = 0
    for o in range(octaves):
        out = out + a * vnoise(p * s + o * 17.3, lat)
        tot += a
        a *= gain
        s *= 2.03
    return out / tot


def build():
    rng = np.random.default_rng(SEED)
    lat1, lat2, lat3 = _lattice(rng), _lattice(rng), _lattice(rng)
    u = (np.arange(SW) + 0.5) / SW
    v = (np.arange(SH) + 0.5) / SH
    az = (u - 0.5) * 2 * np.pi
    pol = v * np.pi
    az, pol = np.meshgrid(az, pol)
    d = np.stack([np.sin(pol) * np.sin(az), np.sin(pol) * np.cos(az), np.cos(pol)], -1).astype(np.float32)
    el = np.arcsin(np.clip(d[..., 2], -1, 1))
    img = np.where((el < 0)[..., None], BASE_LOW, BASE_HIGH) * (1 + 0.6 * np.exp(-np.abs(el) / 0.5))[..., None]
    img = img + GLOW * np.exp(-(el / 0.085) ** 2)[..., None] + GLOW_WIDE * np.exp(-(el / 0.33) ** 2)[..., None]
    n1 = fbm(d * 2.2, lat1)
    n2 = fbm(d * 3.1 + 5.0, lat2, 5)
    n3 = fbm(d * 7.0 + 9.0, lat3, 4)
    band = np.exp(-((el + 0.05) / 0.42) ** 2) * (0.55 + 0.45 * np.cos(az) ** 2)
    dens = np.clip((n1 - 0.40) * 2.6, 0, 1) ** 1.6 * band
    dens = dens * (0.65 + 0.7 * n3)
    mixab = np.clip((n2 - 0.35) * 3, 0, 1)
    cloud = CLOUD_A * (1 - mixab)[..., None] + CLOUD_B * mixab[..., None]
    teal = np.clip((n3 - 0.55) * 4, 0, 1) * np.clip((n1 - 0.45) * 3, 0, 1) * band
    img = img + cloud * dens[..., None] + CLOUD_C * teal[..., None]
    # faint dark dust lanes
    lane = np.clip((fbm(d * 4.0 + 2.0, lat2, 4) - 0.5) * 3, 0, 1)
    img = img * (1 - 0.45 * lane * band)[..., None]
    return img.astype(np.float32)


def write(path):
    img = build()
    with open(path, "wb") as fh:
        np.array([SW, SH], np.int32).tofile(fh)
        img.tofile(fh)


if __name__ == "__main__":
    write(sys.argv[1] if len(sys.argv) > 1 else "build/sky.bin")
