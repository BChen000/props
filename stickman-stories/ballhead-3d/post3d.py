"""post3d: the finishing pass of the 3D ball-head look, on toon3d's float output (linear RGB + depth).

Depth of field (strong background blur on close-ups, as in the references), bloom on lamps and the sun, a filmic
tone map tuned bright and saturated (the references look like a sunny game engine), vignette, optional directional
motion blur (whip pans) and a fade. finish(img, cfg) -> uint8 RGB.
"""
import importlib.util
import os

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location('lowpoly_post', os.path.join(HERE, '..', '..', 'shared', 'lowpoly-gl',
                                                                             'post.py'))
lp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lp)

# ---------------------------------------------------------------- settings
CARD_DOF = 0.25               # cut-out people take this share of the depth-of-field blur their distance would give
DEFAULT = dict(dof=0.0, focus=3.0, bloom=0.12, bloom_t=1.6, exposure=0.86, sat=1.22, contrast=1.06,
               vignette=0.22, shadow_tint=(0.97, 1.0, 1.05), high_tint=(1.03, 1.0, 0.97), fade=1.0, mblur=0.0,
               mblur_angle=0.0, lift=0.0)


def tone(x):
    """A gentle filmic curve: linear in the mids, soft shoulder (keeps the toon colours flat and bright)."""
    a = lp.aces(x * 1.18)
    return a


def motion_blur(img, amount, angle):
    if amount < 1:
        return img
    k = int(amount) | 1
    ker = np.zeros((k, k), np.float32)
    ker[k // 2, :] = 1.0 / k
    M = cv2.getRotationMatrix2D((k / 2 - 0.5, k / 2 - 0.5), angle, 1.0)
    ker = cv2.warpAffine(ker, M, (k, k))
    ker /= max(ker.sum(), 1e-6)
    return cv2.filter2D(img, -1, ker, borderType=cv2.BORDER_REFLECT)


def finish(img, cfg=None):
    c = dict(DEFAULT)
    c.update(cfg or {})
    rgb, depth = np.maximum(img[..., :3], 0), img[..., 3]
    card = depth < 0                      # toon3d hands cut-out people back with a negative depth
    depth = np.abs(depth)
    if c['dof'] > 0:
        if card.any():                    # background people stay sharper than the set, as in the references
            depth = np.where(card, c['focus'] + (depth - c['focus']) * CARD_DOF, depth).astype(np.float32)
        rgb = lp.dof(rgb, depth, c['focus'], c['dof'])
    if c['bloom'] > 0:
        rgb = lp.bloom(rgb, c['bloom_t'], c['bloom'])
    if c['mblur'] > 0:
        rgb = motion_blur(rgb, c['mblur'], c['mblur_angle'])
    rgb = rgb * c['exposure']
    rgb = tone(rgb)
    lum = rgb.mean(axis=2, keepdims=True)
    rgb = lum + (rgb - lum) * c['sat']
    rgb = (rgb - 0.5) * c['contrast'] + 0.5 + c['lift']
    sh = np.array(c['shadow_tint'], np.float32)
    hi = np.array(c['high_tint'], np.float32)
    rgb = rgb * (sh + (hi - sh) * np.clip(lum * 1.3, 0, 1))
    h, w = rgb.shape[:2]
    if c['vignette'] > 0:
        rgb = rgb * lp.vignette_mask(h, w, c['vignette'], 0.48)
    rgb = rgb * c['fade']
    idx = (np.clip(rgb, 0, 1) * 4095 + 0.5).astype(np.int16)
    return lp._LUT[idx]
