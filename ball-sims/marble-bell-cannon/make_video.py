#!/usr/bin/env python3
"""The Marble Bell Cannon: the set is path-traced once and the marbles are composited per frame. A bell lights up in
its colour and throws off a ring of light as it catches its marble; the cannon gives a soft puff for every shot.
The sound is a synthesized handbell choir (a fundamental and a strong twelfth, like real handbells) over deep bass
bells. No words on screen.

  python3 make_video.py                 -> build/<res>/Marble_Bell_Cannon.mp4 + thumbnail.png
  python3 make_video.py --stills 200,500
"""
import argparse
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

ap = argparse.ArgumentParser()
ap.add_argument("--stills", default="")
ap.add_argument("--no-thumb", action="store_true")
ap.add_argument("--thumb-frame", type=int, default=None)
ap.add_argument("--worker", nargs=3, metavar=("F0", "F1", "OUT"))
ap.add_argument("--remux", action="store_true", help="rebuild the soundtrack and mux it with the rendered parts")
args = ap.parse_args()

import numpy as np
import scipy.signal as sig
from PIL import Image, ImageDraw

import scene as S
import timeline
import tracers
import compositor as C
import pipeline as P
import bells as B

# ===================================================================== SETTINGS
BUILD = os.environ.get("BUILD_DIR", os.path.join(HERE, "build", f"{S.W}x{S.H}"))
WORKERS = int(os.environ.get("WORKERS", "2"))
CRF = int(os.environ.get("CRF", "17"))
SAMPLES = tuple(int(v) for v in os.environ.get("SAMPLES", "36,49").split(","))
FILE = "Marble_Bell_Cannon"
GPREFIX = os.path.join(BUILD, "g")
SCENE_TXT = os.path.join(BUILD, "scene.txt")
MESH = os.path.join(BUILD, "mesh.bin")
# handbell partials: (ratio to the note, amplitude, decay in s at G4)
HANDBELL = [(1.0, 1.0, 2.2), (2.0, 0.06, 0.9), (3.0, 0.45, 0.85), (4.17, 0.10, 0.32), (5.43, 0.08, 0.22),
            (6.8, 0.04, 0.12)]
RING_S = 0.34                  # the ring of light a bell throws off when it catches a marble
PUFF_S = 0.22                  # the puff at the muzzle on every shot
# ================================================================= END SETTINGS
log = P.log


def static_render():
    os.makedirs(BUILD, exist_ok=True)
    S.build_mesh().write(MESH)
    S.write_scene(SCENE_TXT, os.path.basename(MESH), 2 * S.W, 2 * S.H, *SAMPLES)
    binary = tracers.build("meshtrace", BUILD)
    log("static set: path tracing (cached after the first run)...")
    tracers.render_static(binary, SCENE_TXT, GPREFIX, GPREFIX + ".log", deps=[MESH])
    return binary


def env_table(binary):
    m = np.load(os.path.join(BUILD, "marbles.npz"))
    pos, vis = m["pos"], m["vis"]
    q = np.round(pos / 0.2).astype(np.int64)
    keys, pts = {}, []
    idx = np.zeros(q.shape[:2], np.int64)
    for f in range(len(pos)):
        for j in np.nonzero(vis[f])[0]:
            k = tuple(q[f, j])
            if k not in keys:
                keys[k] = len(pts)
                pts.append([v * 0.2 for v in k])
            idx[f, j] = keys[k]
    log(f"marble lighting: {len(pts)} positions...")
    res = tracers.env_query(binary, SCENE_TXT, np.array(pts, np.float32), BUILD)
    np.savez_compressed(os.path.join(BUILD, "env.npz"), env=res[idx].astype(np.float32))


# ----------------------------------------------------------------------------------------------------- sound
def handbell(midi, rng, decay=1.0):
    sr = B.SR
    f = B.mtof(midi)
    scale = (392.0 / f) ** 0.4 * decay
    dur = min(5.0, 5.5 * scale)
    n = int(dur * sr)
    t = np.arange(n) / sr
    y = np.zeros(n)
    for ratio, amp, tau in HANDBELL:
        fr = f * ratio
        if fr > sr * 0.45:
            continue
        y += amp * np.sin(2 * np.pi * fr * t + rng.uniform(0, 2 * np.pi)) * np.exp(-t / (tau * scale))
    att = int(0.002 * sr)
    y[:att] *= np.linspace(0, 1, att)
    cn = int(0.01 * sr)
    nz = rng.standard_normal(cn) * np.exp(-np.arange(cn) / (0.002 * sr))
    y[:cn] += 0.12 * sig.lfilter(*sig.butter(2, [2500 / (sr / 2), 8000 / (sr / 2)], btype="band"), nz)
    fade = int(0.05 * sr)
    y[-fade:] *= np.linspace(1, 0, fade)
    return y


def shot(rng):
    sr = B.SR
    n = int(0.14 * sr)
    t = np.arange(n) / sr
    y = np.sin(2 * np.pi * np.cumsum(170 * np.exp(-t * 25) + 55) / sr) * np.exp(-t * 28)
    y += 0.3 * sig.lfilter(*sig.butter(2, 900 / (sr / 2)), rng.standard_normal(n)) * np.exp(-t * 60)
    return y


def sound(tl, out_wav):
    B.reset_rng()
    rng = np.random.default_rng(23)
    total = tl["n_frames"] / tl["fps"]
    sr = B.SR
    buf = np.zeros((2, int((total + 6) * sr)))
    cache = {}

    def bell(p, decay=1.0):
        if (p, decay) not in cache:
            cache[(p, decay)] = handbell(p, rng, decay)
        return cache[(p, decay)]

    pan = lambda k: -0.65 + 1.3 * k / (S.NB - 1)
    final = tl["t_final"]
    for h in tl["hits"]:
        last = h["t"] >= final - 1e-6
        B.add(buf, bell(h["midi"], 1.6 if last else 1.0), h["t"], 0.24 if last else 0.20, pan(h["bell"]))
        B.add(buf, shot(rng), h["launch"], 0.05, 0.0)
    for b in tl["bass"]:
        B.add(buf, bell(b["midi"], 1.8), b["t"], 0.30, 0.0)
        B.add(buf, bell(b["midi"] + 12, 1.2), b["t"], 0.06, 0.0)
    for j, p in enumerate((91, 94, 98, 103)):
        B.add(buf, B.bell(B.mtof(p), kind="spark"), final + 0.35 + 0.09 * j, 0.06, -0.3 + 0.2 * j)
    B.write_wav(out_wav, B.master(buf, total))


# ---------------------------------------------------------------------------------------------------- frames
def compositor():
    C.configure(S)
    tl = json.load(open(os.path.join(BUILD, "timeline.json")))
    m = np.load(os.path.join(BUILD, "marbles.npz"))
    envtab = np.load(os.path.join(BUILD, "env.npz"))["env"]
    glows = []
    for k in range(S.NB):
        col = tuple(S.srgb2lin(S.BELL_SRGB[k]) * 0.9)
        ev = [(h["t"], 1.0, 0.42) for h in tl["hits"] if h["bell"] == k]
        glows.append(dict(oid=S.OID_BELL0 + k, col=col, events=ev, hold=[]))

    def env_fn(f, mi, c):
        e = envtab[f, mi]
        return float(e[0]), e[1:19].reshape(6, 3).astype(np.float64), float(e[19]), float(e[20])

    comp = C.Compositor(GPREFIX, m["pos"], m["vis"], tl["colors"], glows, titles=[], watermark=None, env_fn=env_fn)
    return comp, tl


class Frames:
    """The composited frame plus the ring of light round a bell that catches a marble and a puff at the muzzle."""

    def __init__(self, comp, tl):
        self.comp, self.tl = comp, tl

    def render(self, f):
        img = self.comp.render(f, title=False, watermark=False)
        t = f / S.FPS
        rings = [h for h in self.tl["hits"] if 0 <= t - h["t"] < RING_S]
        puffs = [h for h in self.tl["hits"] if 0 <= t - h["launch"] < PUFF_S]
        if not rings and not puffs:
            return img
        im = Image.fromarray(img).convert("RGBA")
        lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
        dr = ImageDraw.Draw(lay)
        for h in rings:
            u = (t - h["t"]) / RING_S
            k = h["bell"]
            mo = S.bell_mouth(k) + np.array([0.0, 0.7 * S.bell_r(k), 0.0])
            cx, cy, _ = S.project(mo)
            x1, _, _ = S.project(mo + np.array([S.bell_r(k) * (1.3 + 1.6 * u), 0.0, 0.0]))
            rad = abs(x1 - cx)
            col = tuple(int(min(255, 90 + v)) for v in S.BELL_SRGB[k])
            al = int(230 * (1 - u) ** 1.4)
            dr.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], outline=(*col, al), width=max(2, int(7 * (1 - u))))
        for h in puffs:
            u = (t - h["launch"]) / PUFF_S
            cx, cy, _ = S.project(S.MUZZLE + np.array([0.0, 0.3 + 1.2 * u, 0.0]))
            x1, _, _ = S.project(S.MUZZLE + np.array([1.6 * (1.0 + 1.2 * u), 0.3 + 1.2 * u, 0.0]))
            rx = abs(x1 - cx)
            al = int(170 * (1 - u) ** 1.5)
            dr.ellipse([cx - rx, cy - 0.33 * rx, cx + rx, cy + 0.33 * rx], outline=(255, 248, 236, al),
                       width=max(2, int(4 * (1 - u))))
        return np.asarray(Image.alpha_composite(im, lay).convert("RGB"))


def pick_thumb_frame(tl):
    """In the last third, the frame with the most marbles in the air."""
    lo = int(tl["t_final"] * S.FPS * 0.66)
    hi = int(tl["t_final"] * S.FPS)
    return max(range(lo, hi), key=lambda f: sum(h["launch"] <= f / S.FPS < h["t"] for h in tl["hits"]))


def main():
    os.makedirs(BUILD, exist_ok=True)
    if args.worker:
        comp, tl = compositor()
        sys.exit(C.render_video(Frames(comp, tl), int(args.worker[0]), int(args.worker[1]), args.worker[2], CRF))
    if args.remux:
        tl = json.load(open(os.path.join(BUILD, "timeline.json")))
        wav = os.path.join(BUILD, "music.wav")
        sound(tl, wav)
        parts = [os.path.join(BUILD, f"part{k}.mp4") for k in range(1, WORKERS + 1)]
        P.mux(parts, wav, os.path.join(BUILD, FILE + ".mp4"))
        return
    binary = static_render()
    tl, pos, vis = timeline.build(BUILD)
    log(f"timeline: {tl['n_frames']} frames ({tl['n_frames'] / S.FPS:.2f} s), {tl['n']} marbles")
    env_table(binary)
    wav = os.path.join(BUILD, "music.wav")
    sound(tl, wav)
    if args.stills:
        comp, tl = compositor()
        fr = Frames(comp, tl)
        for fs in sorted(int(s) for s in args.stills.split(",") if s):
            p = os.path.join(BUILD, f"still_{fs:04d}.png")
            Image.fromarray(fr.render(fs)).save(p)
            log(p)
        return
    parts = P.run_workers([sys.executable, __file__], tl["n_frames"], WORKERS, BUILD, P.frame_costs(pos, vis))
    out = os.path.join(BUILD, FILE + ".mp4")
    P.mux(parts, wav, out)
    log(f"video -> {out}")
    if not args.no_thumb:
        comp, tl = compositor()
        f = args.thumb_frame if args.thumb_frame is not None else pick_thumb_frame(tl)
        Image.fromarray(Frames(comp, tl).render(f)).save(os.path.join(BUILD, "thumbnail.png"))
        log(f"thumbnail frame {f}")


if __name__ == "__main__":
    main()
