"""Kenji, the storyteller of Fedora Fables (first drawn as Story Time with Kenji's), as a ball-head cut-out from
../../stickman-stories/ballhead-toon in the look of the Dec 2026 ball-head Shorts (The Pearl Vase, The Thump-Thump
Road): a flat drawing with heavy outlines, drawn over a 3D Blender world.

  lib = make_lib(w, h)
  items, anchors = pose(lib, at=(x, y), yaw=0, expr='smile', book=True)
  rgb, alpha = draw(lib, items, cam)          # sRGB uint8 (h, w, 3) and coverage (h, w), from cam's point of view
  cam = dict(eye=(x, y, z), target=(x, y, z), fov=vertical degrees)    # the same camera as library.py's plates

Kenji wears the hooded man's fedora and dark hoodie (the channel's 3D episodes) and holds an open storybook.
"""
import math
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.environ.get('BALLHEAD_TOON', os.path.join(HERE, '..', '..', 'stickman-stories', 'ballhead-toon'))
os.environ.setdefault('CUTOUTS', '1')        # people are flat drawings stood in the world (before stage is imported)
sys.path.insert(0, KIT)
import geo  # noqa: E402
import people  # noqa: E402
import post3d  # noqa: E402
import stage  # noqa: E402
from geo import T, Rx, Ry, Rz, chain  # noqa: E402

# --------------------------------------------------------------------------- settings
CUT_INK = 1.8                 # the cut-out look's outline width (../../stickman-stories/pearl-vase/look.py)
LIGHT = 'sunny'               # the kit's light preset for the drawing: cream heads, light blue underneath
LOOK = dict(hat='fedora', hat_col='#5C5F68', hat_trim='#1D1B21', hat_tilt=0.0, hair='short', hair_col='#2A211E',
            outfit='hoodie', top='#343842', bottom='#6B5440', build='regular', seed=17)
BOOK = dict(cover='#8E2430', pages='#F4E7C6', edge='#E2CF9F', lines='#B9A27A', w=0.33, h=0.24, open_deg=9.0)
POST = dict(dof=0.0, bloom=0.0, vignette=0.0, mblur=0.0)

stage.CUT_INK = CUT_INK
_PERSON = {}


def make_lib(w, h):
    return stage.Lib(w=w, h=h)


def person(look=None):
    key = repr(sorted((look or LOOK).items()))
    if key not in _PERSON:
        _PERSON[key] = people.Person(dict(look or LOOK))
    return _PERSON[key]


# --------------------------------------------------------------------------- the open book
def _book_meshes(lib):
    b = BOOK
    hw = b['w'] / 2
    cover = lib.mesh('kenji_book_cover', lambda: geo.rbox(hw + 0.008, b['h'] + 0.012, 0.012, 0.004))
    block = lib.mesh('kenji_book_block', lambda: geo.rbox(hw - 0.006, b['h'] - 0.004, 0.026, 0.006))
    line = lib.mesh('kenji_book_line_flat', lambda: geo.plane(hw * 0.62, 0.0085))   # flat: no sides to ink
    return cover, block, line


def book(lib, M):
    """An open hardback, spine along local Y, pages up (+Z), centred on M's origin. The halves rise in a shallow V."""
    b = BOOK
    cover, block, line = _book_meshes(lib)
    hw = b['w'] / 2
    out = []
    for i, side in enumerate((-1, 1)):
        H = M @ Ry(-side * math.radians(b['open_deg']))
        out.append((cover, H @ T(side * (hw / 2 + 0.002), 0, -0.006), dict(tint=geo.hexrgb(b['cover']), edges=1.0,
                                                                            spec=0.3, oid=910 + i)))
        # the page block and its lines of text share an object id, so the ink pass draws no outline round each line
        out.append((block, H @ T(side * (hw / 2 - 0.002), 0, 0.013), dict(tint=geo.hexrgb(b['pages']), edges=1.0,
                                                                           oid=900 + i)))
        for k in range(5):
            y = b['h'] * (0.32 - k * 0.15)
            out.append((line, H @ T(side * (hw / 2), y, 0.0262), dict(tint=geo.hexrgb(b['lines']), edges=1.0,
                                                                       oid=900 + i, cast=False)))
    return out


# --------------------------------------------------------------------------- Kenji
def pose(lib, at=(0.0, 0.0), yaw=0.0, expr='smile', book_on=True, look=None, tilt=0.0, gaze=None, head_tilt=0.0,
         book_at=(0.30, 0.86), book_pitch=38.0, face_style=None):
    """Kenji standing at `at`, turned by yaw (0 faces -Y, the camera's way), holding his book open in front of his chest
    (book_at: how far in front of him and how high, in metres; book_pitch tips the pages towards the viewer)."""
    p = person(look)
    x0, y0 = at
    R = Rz(yaw)
    fwd = (R @ np.array([0.0, -1.0, 0.0, 0.0]))[:3]
    right = (R @ np.array([1.0, 0.0, 0.0, 0.0]))[:3]
    c = np.array([x0, y0, 0.0]) + fwd * book_at[0] + np.array([0, 0, book_at[1]])
    M = chain(T(*c), Rz(yaw), Rx(math.radians(book_pitch)))
    arms = ('down', 'down')
    if book_on:
        hw = BOOK['w'] / 2
        hl = c - right * (hw + 0.005) + np.array([0, 0, -0.025])
        hr = c + right * (hw + 0.005) + np.array([0, 0, -0.025])
        arms = (('world', tuple(hl)), ('world', tuple(hr)))
    kw = {}
    if gaze is not None:
        kw['gaze'] = gaze
    items, an = p.pose(lib, at=at, yaw=yaw, expr=expr, arms=arms, head_tilt=head_tilt, face_style=face_style, **kw)
    if book_on:
        items += stage.attach(book(lib, M), an)
        an['book'] = c
        an['book_M'] = M
    return items, an


# --------------------------------------------------------------------------- drawing (from thump-road/hybrid.py)
def draw(lib, items, cam, light=LIGHT):
    """The cut-outs as sRGB uint8 with coverage, seen from cam (the plate's camera, so they stand in the set)."""
    env = dict(stage.LIGHT[light])
    env['head_key'] = stage.head_key(env)
    env['sky'] = None
    env['shadow'] = None
    env['fog_d'] = 0.0
    scene, groups, idx = [], [], {}
    for it in items:
        cut = it[2].get('cut')
        if cut is None:
            scene.append(it)
            continue
        if id(cut) not in idx:
            idx[id(cut)] = len(groups)
            groups.append((cut, []))
        groups[idx[id(cut)]][1].append(it)
    cutouts = []
    if groups:
        cutouts, _ = stage.plan_cutouts(lib, groups, cam, env, (), None)
    img = lib.r.render(scene, cam, env, sprites=(), lamps=(), cutouts=cutouts)
    lib._limb_n = 0
    A = np.abs(img[..., 3])
    full = cv2.dilate(A, np.ones((3, 3), np.uint8))
    alpha = np.where(full > 1e-6, np.clip(A / np.maximum(full, 1e-6), 0, 1), 0.0).astype(np.float32)
    alpha[A <= 1e-6] = 0.0
    rgb = img[..., :3] / np.maximum(alpha[..., None], 1e-4)
    rgb = np.where(alpha[..., None] > 0, rgb, 0).astype(np.float32)
    out = post3d.finish(np.dstack([rgb, np.zeros_like(alpha)]), POST)
    return out, alpha


def over(dst, rgb, alpha):
    a = alpha[..., None]
    return (dst.astype(np.float32) * (1 - a) + rgb.astype(np.float32) * a).clip(0, 255).astype(np.uint8)


def project(cam, pts, w, h):
    """World points to pixels (and depth) for cam, as the kit's renderer sees them."""
    from toon3d import look_at
    V = look_at(cam['eye'], cam['target'], (0, 0, 1), cam.get('roll', 0.0))
    f = (h / 2) / math.tan(math.radians(cam['fov']) / 2)
    P = np.c_[np.asarray(pts, float), np.ones(len(pts))] @ V.T
    z = -P[:, 2]
    return np.c_[w / 2 + f * P[:, 0] / z, h / 2 - f * P[:, 1] / z], z
