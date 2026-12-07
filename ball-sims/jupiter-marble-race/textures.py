"""Procedural textures: Jupiter's bands (equirectangular, numpy only), plain moon textures and the face marbles'
wrap (a face image stretched round the sphere, as in the reference Short)."""
import math
import numpy as np
import cv2


def _noise(h, w, seed, octaves=5, base=4):
    """Tileable-in-x value noise, sum of octaves, in [-1, 1]."""
    rng = np.random.default_rng(seed); out = np.zeros((h, w), np.float32); amp = 1.0; tot = 0
    for o in range(octaves):
        gw, gh = base * 2 ** o, max(2, base * 2 ** o // 2)
        g = rng.uniform(-1, 1, (gh + 1, gw)).astype(np.float32)
        g = np.concatenate([g, g[:, :1]], 1)
        up = cv2.resize(g, (w + w // gw, h), interpolation=cv2.INTER_CUBIC)[:, :w]
        out += amp * up; tot += amp; amp *= 0.55
    return out / tot


def jupiter(w=2048, h=1024, seed=3):
    v = (np.arange(h) + 0.5) / h; u = (np.arange(w) + 0.5) / w
    U, V = np.meshgrid(u, v)
    lat = (V - 0.5) * math.pi
    warp = 0.025 * _noise(h, w, seed, 6, 6) + 0.006 * np.sin(U * 2 * math.pi * 9 + V * 40)
    y = V + warp
    # band pattern: a few strong belts and many fine ones
    band = (0.55 * np.sin(y * math.pi * 7.0 + 0.6) + 0.3 * np.sin(y * math.pi * 17 + 1.3)
            + 0.15 * np.sin(y * math.pi * 33 + 2.0))
    band += 0.25 * _noise(h, w, seed + 1, 5, 8) * np.exp(-((V - 0.5) / 0.35) ** 2)
    t = np.clip(band * 0.5 + 0.5, 0, 1)
    pal = np.array([[0.95, 0.90, 0.80], [0.93, 0.84, 0.70], [0.85, 0.66, 0.46], [0.72, 0.50, 0.32],
                    [0.62, 0.40, 0.25]], np.float32)
    x = t * (len(pal) - 1); i = np.clip(x.astype(int), 0, len(pal) - 2); f = (x - i)[..., None]
    img = pal[i] * (1 - f) + pal[i + 1] * f
    # paler poles
    pole = np.clip((np.abs(lat) - 1.05) / 0.5, 0, 1)[..., None]
    img = img * (1 - pole) + np.array([0.80, 0.74, 0.66]) * pole
    # the great red spot
    du = (U - 0.62) / 0.045; dv = (V - 0.66) / 0.028
    d = du ** 2 + dv ** 2
    spot = np.exp(-d * 1.4)[..., None]
    img = img * (1 - 0.7 * spot) + np.array([0.78, 0.42, 0.28]) * 0.7 * spot
    img *= (0.92 + 0.08 * _noise(h, w, seed + 2, 4, 32))[..., None]
    return (np.clip(img, 0, 1) * 255).astype(np.uint8)


def flat(colour, w=64, h=32, seed=0):
    c = np.array([int(colour.lstrip("#")[k:k + 2], 16) for k in (0, 2, 4)], np.float32)
    n = 0.85 + 0.15 * _noise(h, w, seed, 3, 4)[..., None]
    return np.clip(c * n, 0, 255).astype(np.uint8)


def face_wrap(face, w=1024, h=512):
    """Equirectangular marble texture from a square face image (uint8 RGB): the face covers the front half
    (u 0.25..0.75), a mirrored copy the back half, so the photo wraps all the way round like the reference."""
    f = cv2.resize(face, (w // 2, h), interpolation=cv2.INTER_AREA)
    back = f[:, ::-1]
    out = np.concatenate([back[:, w // 4:], f, back[:, :w // 4]], 1)
    return np.ascontiguousarray(out)                 # row 0 = top (Renderer.add_texture flips it to v = 1)
