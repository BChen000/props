"""Bakes everything the live game draws, from the path-traced board, into assets/:

  plate.png        the board in the studio, no marbles (1920x1080)
  front.png        the parts of the set in front of the marbles (peg and wall faces, plinth), drawn over them
  marbles/<c>.png  one glossy marble per colour, shaded by the raytrace kit's compositor (RGBA)
  shadow.png       the marble's soft shadow and contact shadow on the board, as a multiply layer
  board.json       where things land on screen: board plane -> screen homography, pegs, bins, plinth, sign
  sounds.npz       peg bells, clunks, clicks and the jackpot fanfare at 44.1 kHz, with reverb baked in

  python3 trace.py && python3 bake.py
"""
import json
import math
import os
import subprocess
import sys
import types

import numpy as np
import scipy.ndimage as ndi
import scipy.signal as sig
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import board as B  # noqa: E402
import scene as S  # noqa: E402
import trace as T  # noqa: E402
import compositor as CO  # noqa: E402  (raytrace kit)
import look  # noqa: E402
import tracers  # noqa: E402
import bells  # noqa: E402

ASSETS = os.environ.get("ASSETS_DIR", os.path.join(T.BUILD, "assets"))
COLORS = {"red": (255, 82, 82), "orange": (255, 150, 56), "yellow": (255, 214, 64), "green": (76, 222, 128),
          "cyan": (64, 224, 240), "blue": (72, 140, 255), "purple": (168, 112, 255), "pink": (255, 112, 196),
          "white": (236, 238, 250)}
REF = np.array([0.0, 40.0, B.Z_MARBLE])     # where the sample marble sits on a plain board for the sprites
SR_OUT = 44100


def plain_scene():
    """The same camera and light, with only the back board: a clean place to shade one marble and its shadow."""
    ns = types.SimpleNamespace(**{k: getattr(S, k) for k in dir(S) if not k.startswith("__")})
    full = S.boxes()
    ns.boxes = lambda: [b for b in full if b["oid"] == S.OID_BOARD]
    return ns


def trace_plain(ns):
    build = os.path.join(T.BUILD, "plain")
    os.makedirs(build, exist_ok=True)
    scene_txt = os.path.join(build, "scene.txt")
    with open(scene_txt, "w") as f:
        look.write_scene_header(f, S.camera(), S.CAM_FOVY, S.CAM_SHIFT, 2 * S.W, 2 * S.H, 16, 25, S.FOG_START,
                                S.FOG_DIST)
        look.write_boxes(f, ns.boxes())
    prefix = os.path.join(build, "g")
    tracers.render_static(T.build_tracer(), scene_txt, prefix, prefix + ".log")
    return prefix


def coverage(c, x0, y0, x1, y1):
    """The marble's coverage of output pixels [x0, x1) x [y0, y1), exactly as the compositor antialiases it."""
    d = CO.dirs_block(2 * x0, 2 * y0, 2 * x1, 2 * y1).astype(np.float64)
    oc = CO.CAM - c
    bb = (d * oc).sum(-1)
    q = np.sqrt(np.maximum(oc @ oc - bb * bb, 0))
    pxw = -bb * (2 * CO.TH / CO.H2)
    return CO.down2(np.clip(0.5 + (CO.R - q) / pxw, 0, 1))


def bake_marbles(gplain):
    """Sprites (RGBA, straight alpha) for every colour and one shadow multiply layer, all around REF."""
    ns = plain_scene()
    CO.configure(ns)
    sx, sy, _ = S.project(REF)
    pxr = S.project(REF + [1, 0, 0])[0] - sx
    half = int(math.ceil(pxr + 3))
    cx, cy = int(round(sx)), int(round(sy))
    x0, y0, x1, y1 = cx - 110, cy - 50, cx + 50, cy + 140          # the shadow falls down and to the left
    alpha = coverage(REF, x0, y0, x1, y1)
    os.makedirs(os.path.join(ASSETS, "marbles"), exist_ok=True)
    shadow = None
    for name, srgb in COLORS.items():
        comp = CO.Compositor(gplain, REF[None, None], np.ones((1, 1), bool), [srgb], [], titles=[], watermark=None)
        base = comp.static8[y0:y1, x0:x1].astype(np.float64)
        out = comp.render(0, title=False, watermark=False)[y0:y1, x0:x1].astype(np.float64)
        if shadow is None:
            mult = np.where(alpha[..., None] > 0, 1.0, out / np.maximum(base, 1.0))
            inside = alpha > 0
            idx = ndi.distance_transform_edt(inside, return_distances=False, return_indices=True)
            mult = mult[idx[0], idx[1]]
            mult = np.clip(mult, 0, 1)
            lum = mult.mean(-1)
            ys, xs = np.nonzero(lum < 0.996)
            bx0, by0, bx1, by1 = xs.min() - 2, ys.min() - 2, xs.max() + 3, ys.max() + 3
            shadow = (mult[by0:by1, bx0:bx1], (x0 + bx0 - sx, y0 + by0 - sy))
            mult_full = mult
        bgs = base * mult_full
        a = alpha[..., None]
        col = (out - (1 - a) * bgs) / np.maximum(a, 1e-3)
        solid = alpha > 0.6
        idx = ndi.distance_transform_edt(~solid, return_distances=False, return_indices=True)
        col = np.where(a > 0.6, col, col[idx[0], idx[1]] * 0.5 + np.clip(col, 0, 255) * 0.5)
        col = np.where(a > 0.15, col, col[idx[0], idx[1]])
        rgba = np.dstack([np.clip(col, 0, 255), alpha * 255])
        ox, oy = cx - x0, cy - y0
        spr = rgba[oy - half:oy + half, ox - half:ox + half]
        Image.fromarray((spr + 0.5).astype(np.uint8), "RGBA").save(os.path.join(ASSETS, "marbles", name + ".png"))
    mult, (offx, offy) = shadow
    Image.fromarray((mult * 255 + 0.5).astype(np.uint8), "RGB").save(os.path.join(ASSETS, "shadow.png"))
    return dict(marble_px=float(pxr), sprite_half=half, sprite_center=[sx - (cx - half), sy - (cy - half)],
                shadow_offset=[float(offx), float(offy)])


def bake_plate():
    CO.configure(S)
    comp = CO.Compositor(T.GPREFIX, np.zeros((1, 0, 3)), np.zeros((1, 0), bool), [], [], titles=[], watermark=None)
    plate = comp.static8
    Image.fromarray(plate).save(os.path.join(ASSETS, "plate.png"))
    z = comp.Z
    front = np.zeros(z.shape, np.float32)
    for y0 in range(0, CO.H2, 270):                                  # in bands, to keep memory down
        y1 = min(CO.H2, y0 + 270)
        d = CO.dirs_block(0, y0, CO.W2, y1)
        zz = z[y0:y1]
        hit = zz < 1e29
        pz = CO.CAM[2] + d[..., 2] * np.where(hit, zz, 0)
        front[y0:y1] = (hit & (pz > B.Z_MARBLE + 0.05)).astype(np.float32)
    oid = comp.I
    front *= (oid != 255)                                            # never the studio
    a = CO.down2(front)
    rgba = np.dstack([plate, (a * 255 + 0.5).astype(np.uint8)])
    Image.fromarray(rgba, "RGBA").save(os.path.join(ASSETS, "front.png"))


def homography():
    """Board plane (x, y in marble radii, z = Z_MARBLE) -> screen pixels, as a 3x3 matrix."""
    src = [(-20, 5), (20, 5), (20, 70), (-20, 70), (0, 38)]
    A = []
    for (x, y) in src:
        u, v, _ = S.project((x, y, B.Z_MARBLE))
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y, -u])
        A.append([0, 0, 0, x, y, 1, -v * x, -v * y, -v])
    _, _, vt = np.linalg.svd(np.array(A))
    Hm = vt[-1].reshape(3, 3)
    Hm /= Hm[2, 2]
    for (x, y) in src + [(7.3, 22.1)]:
        u, v, _ = S.project((x, y, B.Z_MARBLE))
        p = Hm @ [x, y, 1]
        assert abs(p[0] / p[2] - u) < 0.01 and abs(p[1] / p[2] - v) < 0.01
    return Hm


def pt(p):
    u, v, _ = S.project(p)
    return [round(float(u), 2), round(float(v), 2)]


def bake_geometry(marble):
    d = B.PEG_DEPTH
    h = B.PEG_HALF * math.sqrt(2)
    pegs = [dict(row=r, quad=[pt((x + h, y, d)), pt((x, y + h, d)), pt((x - h, y, d)), pt((x, y - h, d))],
                 c=pt((x, y, d))) for (x, y, r) in B.PEGS]
    bins = []
    for k in range(B.BINS):
        x0 = B.WALL_X[k] + (B.WALL_T / 2 if k > 0 else 0.0)
        x1 = B.WALL_X[k + 1] - (B.WALL_T / 2 if k < B.BINS - 1 else 0.0)
        y0, y1, z = B.PLINTH_TOP, B.BIN_TOP - 0.25, 0.07
        zf = d + B.PLINTH_FRONT
        bins.append(dict(quad=[pt((x0, y0, z)), pt((x1, y0, z)), pt((x1, y1, z)), pt((x0, y1, z))],
                         top=pt((B.BIN_X[k], B.BIN_TOP + 1.2, 0)), value_at=pt((B.BIN_X[k], B.PLINTH_TOP * 0.45, zf)),
                         value=B.VALUES[k]))
    zf = d + 0.18
    sign = [pt((-B.HALF + 0.7, B.TOP_Y - 0.75, zf)), pt((B.HALF - 0.7, B.TOP_Y - 0.75, zf)),
            pt((B.HALF - 0.7, B.HEADER_Y0 + 0.75, zf)), pt((-B.HALF + 0.7, B.HEADER_Y0 + 0.75, zf))]
    drops = [dict(num=pt((x, B.DROP_Y + 1.75, 0)), arrow=pt((x, B.DROP_Y + 0.55, 0))) for x in B.BIN_X]
    hb = B.BUMP_HALF
    bumps = [dict(quad=[pt((x, y + hb, d)), pt((x - math.copysign(hb, x), y, d)), pt((x, y - hb, d))],
                  c=pt((x - math.copysign(hb * 0.45, x), y, d))) for (x, y, _) in B.BUMPS]
    plinth_front_y = pt((0, B.PLINTH_TOP * 0.45, d + B.PLINTH_FRONT))[1]
    g = dict(W=S.W, H=S.H, homography=homography().tolist(), pegs=pegs, bins=bins, sign=sign, drops=drops, bumps=bumps,
             plinth_front_y=plinth_front_y, board_top=pt((0, B.BOARD_TOP, 0))[1], **marble)
    with open(os.path.join(ASSETS, "board.json"), "w") as f:
        json.dump(g, f)


def bake_sounds():
    """Every sound the game plays, synthesized with the kit's bells.py at 48 kHz, given a touch of reverb (the same
    for each, so mixing them live is like reverb on the mix), resampled to 44.1 kHz."""
    bells.reset_rng()
    rng = np.random.default_rng(11)
    ir = bells.reverb_ir(1.6, 1.3)
    out = {}

    def keep(name, y, wet=0.30):
        y = np.asarray(y, np.float64)
        tail = np.zeros(len(y) + len(ir[0]) - 1)
        tail[:len(y)] = y * 0.85
        tail += wet * sig.fftconvolve(y, (ir[0] + ir[1]) / 2)[:len(tail)]
        tail = tail[:np.flatnonzero(np.abs(tail) > 3e-4).max() + 1]
        y44 = sig.resample_poly(tail, 147, 160)
        out[name] = np.clip(np.round(y44 * 16384), -32768, 32767).astype(np.int16)   # 16-bit, 2x headroom

    scale = [60, 62, 64, 67, 69, 72, 74, 76, 79, 81, 84, 86, 88, 91]      # C major pentatonic, low to high
    for i, m in enumerate(scale):
        keep(f"peg{i}", bells.bell(bells.mtof(m), 1.3, kind="lead"))
    for i in range(4):
        keep(f"clunk{i}", bells.knock(rng.uniform(330, 420), 0.035, 0.5, 0.18), 0.18)
        keep(f"click{i}", bells.knock(rng.uniform(2600, 3600), 0.006, 0.5, 0.06), 0.12)
        keep(f"bump{i}", bells.knock(rng.uniform(620, 820), 0.020, 0.35, 0.12), 0.15)
    for m in (84, 88, 91, 96):
        keep(f"spark{m}", bells.bell(bells.mtof(m), 0.5, kind="spark"))
    for m in (48, 55, 60, 64, 67, 72, 76, 79):
        keep(f"inner{m}", bells.bell(bells.mtof(m), 2.2, kind="bass" if m < 55 else "inner"))
    keep("drop", bells.knock(1500, 0.010, 0.25, 0.07), 0.1)
    np.savez_compressed(os.path.join(ASSETS, "sounds.npz"), **out)
    return len(out)


if __name__ == "__main__":
    os.makedirs(ASSETS, exist_ok=True)
    T.trace()
    gplain = trace_plain(plain_scene())
    marble = bake_marbles(gplain)
    bake_plate()
    bake_geometry(marble)
    n = bake_sounds()
    print(f"baked into {ASSETS}: plate, front, {len(COLORS)} marbles, shadow, board.json, {n} sounds")
