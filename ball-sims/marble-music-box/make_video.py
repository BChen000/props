#!/usr/bin/env python3
"""The Marble Music Box: the set is path-traced once and the marbles are composited per frame. A comb tooth lights up
in its colour and throws off a ring of light when its marble flicks it. The sound is a synthesized music-box comb
(a bright fundamental with the tooth's inharmonic overtones and a pluck), soft bass under it and the drum's ratchet
ticking. No words on screen.

  python3 make_video.py                 -> build/<res>/Marble_Music_Box.mp4 + thumbnail.png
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
FILE = "Marble_Music_Box"
GPREFIX = os.path.join(BUILD, "g")
SCENE_TXT = os.path.join(BUILD, "scene.txt")
MESH = os.path.join(BUILD, "mesh.bin")
# music-box tooth partials: (ratio to the note, amplitude, decay in s at C6), a cantilever's overtones
TOOTH = [(1.0, 1.0, 1.5), (2.0, 0.10, 0.6), (5.4, 0.16, 0.22), (8.9, 0.05, 0.09)]
OCTAVE_UP = 12                 # the teeth sound an octave above the written melody, like a real music box
FILL_GAIN = 0.55               # the accompaniment, under the tune
RING_S = 0.34                  # the ring of light a tooth throws off when it's flicked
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
def tooth(midi, rng, decay=1.0):
    sr = B.SR
    f = B.mtof(midi)
    scale = (1046.5 / f) ** 0.5 * decay
    dur = min(4.0, 4.0 * scale)
    n = int(dur * sr)
    t = np.arange(n) / sr
    y = np.zeros(n)
    for ratio, amp, tau in TOOTH:
        fr = f * ratio
        if fr > sr * 0.45:
            continue
        y += amp * np.sin(2 * np.pi * fr * t + rng.uniform(0, 2 * np.pi)) * np.exp(-t / (tau * scale))
    att = int(0.0015 * sr)
    y[:att] *= np.linspace(0, 1, att)
    cn = int(0.006 * sr)
    nz = rng.standard_normal(cn) * np.exp(-np.arange(cn) / (0.0012 * sr))
    y[:cn] += 0.18 * sig.lfilter(*sig.butter(2, [3000 / (sr / 2), 9000 / (sr / 2)], btype="band"), nz)
    fade = int(0.05 * sr)
    y[-fade:] *= np.linspace(1, 0, fade)
    return y


def bass_note(midi, dur, rng):
    sr = B.SR
    f = B.mtof(midi)
    n = int((dur + 1.2) * sr)
    t = np.arange(n) / sr
    y = (np.sin(2 * np.pi * f * t) + 0.25 * np.sin(4 * np.pi * f * t)) * np.exp(-t / (0.9 + 0.3 * dur))
    a = int(0.01 * sr)
    y[:a] *= np.linspace(0, 1, a)
    return y


def tick(rng):
    sr = B.SR
    n = int(0.02 * sr)
    y = rng.standard_normal(n) * np.exp(-np.arange(n) / (0.002 * sr))
    return sig.lfilter(*sig.butter(2, [1800 / (sr / 2), 5000 / (sr / 2)], btype="band"), y)


def sound(tl, out_wav):
    B.reset_rng()
    rng = np.random.default_rng(23)
    total = tl["n_frames"] / tl["fps"]
    sr = B.SR
    buf = np.zeros((2, int((total + 6) * sr)))
    cache = {}

    def tone(p, decay=1.0):
        if (p, decay) not in cache:
            cache[(p, decay)] = tooth(p, rng, decay)
        return cache[(p, decay)]

    pan = lambda k: -0.6 + 1.2 * k / (S.NB - 1)
    for h in tl["hits"]:
        g = 0.22 * (FILL_GAIN if h["fill"] else 1.0)
        B.add(buf, tone(h["midi"] + OCTAVE_UP), h["t"], g, pan(h["lane"]))
    for b in tl["bass"]:
        B.add(buf, bass_note(b["midi"], b["dur"], rng), b["t"], 0.16, 0.0)
    final = tl["t_final"]
    for j, p in enumerate((72, 76, 79, 84, 88, 91, 96)):
        B.add(buf, tone(p + OCTAVE_UP - 12, 1.6), final + 0.05 * j, 0.14, -0.6 + 0.2 * j)
    beat = tl["beat"]
    tk = tick(rng)
    t = 0.0
    while t < final:
        B.add(buf, tk, t, 0.035, 0.0)
        t += beat
    B.write_wav(out_wav, B.master(buf, total))


# ---------------------------------------------------------------------------------------------------- frames
def compositor():
    C.configure(S)
    tl = json.load(open(os.path.join(BUILD, "timeline.json")))
    m = np.load(os.path.join(BUILD, "marbles.npz"))
    envtab = np.load(os.path.join(BUILD, "env.npz"))["env"]
    glows = []
    for k in range(S.NB):
        col = tuple(S.srgb2lin(S.TINE_SRGB[k]) * 0.9)
        ev = [(h["t"], 0.7 if h["fill"] else 1.0, 0.38) for h in tl["hits"] if h["lane"] == k]
        ev.append((tl["t_final"] + 0.05 * k, 1.2, 1.2))
        glows.append(dict(oid=S.OID_TINE0 + k, col=col, events=ev, hold=[]))

    def env_fn(f, mi, c):
        e = envtab[f, mi]
        return float(e[0]), e[1:19].reshape(6, 3).astype(np.float64), float(e[19]), float(e[20])

    comp = C.Compositor(GPREFIX, m["pos"], m["vis"], tl["colors"], glows, titles=[], watermark=None, env_fn=env_fn)
    return comp, tl


class Frames:
    """The composited frame plus the ring of light round a comb tooth's tip when its marble flicks it."""

    def __init__(self, comp, tl):
        self.comp, self.tl = comp, tl

    def render(self, f):
        img = self.comp.render(f, title=False, watermark=False)
        t = f / S.FPS
        rings = [h for h in self.tl["hits"] if 0 <= t - h["t"] < RING_S]
        if not rings:
            return img
        im = Image.fromarray(img).convert("RGBA")
        lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
        dr = ImageDraw.Draw(lay)
        for h in rings:
            u = (t - h["t"]) / RING_S
            k = h["lane"]
            tip = S.tine_tip(k)
            cx, cy, _ = S.project(tip)
            x1, _, _ = S.project(tip + np.array([1.0 + 1.6 * u, 0.0, 0.0]))
            rad = abs(x1 - cx)
            col = tuple(int(min(255, 90 + v)) for v in S.TINE_SRGB[k])
            al = int((150 if h["fill"] else 230) * (1 - u) ** 1.4)
            dr.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], outline=(*col, al), width=max(2, int(7 * (1 - u))))
        return np.asarray(Image.alpha_composite(im, lay).convert("RGB"))


def pick_thumb_frame(tl):
    """In the second half, the frame with the most marbles on the drum and in the lanes."""
    m = np.load(os.path.join(BUILD, "marbles.npz"))
    vis = m["vis"]
    lo = int(tl["t_final"] * S.FPS * 0.5)
    hi = int(tl["t_final"] * S.FPS * 0.95)
    return int(lo + np.argmax(vis[lo:hi].sum(1)))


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
