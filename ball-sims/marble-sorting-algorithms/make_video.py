#!/usr/bin/env python3
"""Marble Sorting Algorithms: a 16:9 long-form where 16 rainbow marbles are sorted by nine algorithms in a row.
The rack is path-traced once and the marbles are composited per frame; each algorithm opens on its Blender title
card (cards.py); every comparison, swap and move rings the marbles' own notes (pitch = value), and each finished
sort gets a check sweep up the rainbow. No flat text on screen.

  python3 cards.py                      -> build/cards/*.png (run first: the title cards and the thumbnail)
  python3 make_video.py                 -> build/1920x1080/Marble_Sorting_Algorithms.mp4, chapters.txt, thumbnail.png
  python3 make_video.py --stills 300,900
  ONLY=bubble,quick python3 make_video.py   # a shorter cut with just those algorithms
"""
import argparse
import json
import math
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

ap = argparse.ArgumentParser()
ap.add_argument("--stills", default="")
ap.add_argument("--worker", nargs=3, metavar=("F0", "F1", "OUT"))
ap.add_argument("--remux", action="store_true")
args = ap.parse_args()

import numpy as np
import scipy.signal as sig
from PIL import Image

import scene as S
import timeline
import tracers
import compositor as C
import pipeline as P
import bells as B

# ===================================================================== SETTINGS
BUILD = os.environ.get("BUILD_DIR", os.path.join(HERE, "build", f"{S.W}x{S.H}"))
CARDS = os.path.join(HERE, "build", "cards")
WORKERS = int(os.environ.get("WORKERS", "2"))
CRF = int(os.environ.get("CRF", "18"))
SAMPLES = tuple(int(v) for v in os.environ.get("SAMPLES", "36,49").split(","))
FILE = "Marble_Sorting_Algorithms"
GPREFIX = os.path.join(BUILD, "g")
SCENE_TXT = os.path.join(BUILD, "scene.txt")
MESH = os.path.join(BUILD, "mesh.bin")
SCALE = [60, 62, 64, 67, 69, 72, 74, 76, 79, 81, 84, 86, 88, 91, 93, 96]   # value -> note: C major pentatonic
CUP_GLOW = (1.0, 0.80, 0.48)          # main cups glow warm gold
AUX_GLOW = (0.75, 0.88, 1.0)          # front-shelf cups glow cool white
CARD_ZOOM = 0.035                     # slow push-in on a title card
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
    q = np.round(pos / 0.25).astype(np.int64)
    keys, pts = {}, []
    idx = np.zeros(q.shape[:2], np.int64)
    for f in range(len(pos)):
        for j in np.nonzero(vis[f])[0]:
            k = tuple(q[f, j])
            if k not in keys:
                keys[k] = len(pts)
                pts.append([v * 0.25 for v in k])
            idx[f, j] = keys[k]
    log(f"marble lighting: {len(pts)} positions...")
    res = tracers.env_query(binary, SCENE_TXT, np.array(pts, np.float32), BUILD)
    np.savez_compressed(os.path.join(BUILD, "env.npz"), env=res[idx].astype(np.float32))


# ----------------------------------------------------------------------------------------------------- sound
def whoosh(rng, dur=1.1):
    sr = B.SR
    n = int(dur * sr)
    t = np.arange(n) / sr
    y = rng.standard_normal(n)
    f = 400 + 2600 * np.sin(np.pi * t / dur) ** 2
    out = np.zeros(n)
    for i in range(0, n, 512):
        b, a = sig.butter(2, [max(80, f[i] * 0.6) / (sr / 2), min(0.95, f[i] * 1.4 / (sr / 2))], btype="band")
        out[i:i + 512] = sig.lfilter(b, a, y[i:i + 512])
    return out * np.sin(np.pi * t / dur) ** 2


def sound(tl, out_wav):
    B.reset_rng()
    rng = np.random.default_rng(31)
    total = tl["n_frames"] / tl["fps"]
    buf = np.zeros((2, int((total + 6) * B.SR)))
    cache = {}

    def bell(m, kind, dur=None):
        if (m, kind, dur) not in cache:
            cache[(m, kind, dur)] = B.bell(B.mtof(m), dur, kind=kind)
        return cache[(m, kind, dur)]

    half = (S.N - 1) / 2 * S.DX
    for t, kind, v, gain, x in tl["sound"]:
        pan = float(np.clip(x / half, -1, 1)) * 0.65
        if kind == "cmp":
            B.add(buf, bell(SCALE[v], "inner", 0.6), t, gain * 0.55, pan)
        elif kind in ("swap", "sweep"):
            B.add(buf, bell(SCALE[v], "lead", 1.2), t, gain * 0.5, pan)
        elif kind == "land":
            B.add(buf, bell(SCALE[v], "inner", 0.9), t, gain * 0.45, pan)
            B.add(buf, B.knock(rng.uniform(380, 460), 0.03, 0.5, 0.2), t, gain * 0.3, pan)
        elif kind == "pivot":
            B.add(buf, bell(SCALE[v] + 12, "spark", 0.6), t, gain * 0.4, pan)
        elif kind == "chord":
            for j, m in enumerate((48, 60, 64, 67, 72, 76, 79, 84)):
                B.add(buf, bell(m, "bass" if m < 55 else "inner"), t + 0.03 * j, gain * 0.32, -0.4 + 0.1 * j)
            for j, m in enumerate((88, 91, 96, 100)):
                B.add(buf, bell(m, "spark", 0.5), t + 0.25 + 0.07 * j, gain * 0.08, -0.3 + 0.2 * j)
        elif kind == "card":
            for j, m in enumerate((55, 67, 71, 74, 79)):
                B.add(buf, bell(m, "bass" if m < 60 else "inner"), t + 0.12 * j, gain * 0.22, -0.3 + 0.15 * j)
        elif kind == "buzz":
            for m in (36, 37):
                B.add(buf, bell(m, "bass", 0.5), t, gain * 0.5, pan)
            B.add(buf, B.knock(140, 0.08, 0.8, 0.25), t, gain * 0.5, pan)
        elif kind == "whoosh":
            B.add(buf, whoosh(rng), t, gain * 0.12, 0.0)
    B.write_wav(out_wav, B.master(buf, total))


# ---------------------------------------------------------------------------------------------------- frames
def compositor():
    C.configure(S)
    tl = json.load(open(os.path.join(BUILD, "timeline.json")))
    m = np.load(os.path.join(BUILD, "marbles.npz"))
    envtab = np.load(os.path.join(BUILD, "env.npz"))["env"]
    glows = []
    for k in range(S.N):
        for oid, col in ((S.OID_MAIN0 + k, CUP_GLOW), (S.OID_AUX0 + k, AUX_GLOW)):
            glows.append(dict(oid=oid, col=tuple(S.srgb2lin(np.array(col) * 255) * 0.9),
                              events=[tuple(e) for e in tl["glow"].get(str(oid), [])],
                              hold=[tuple(h) for h in tl["hold"].get(str(oid), [])]))

    def env_fn(f, mi, c):
        e = envtab[f, mi]
        return float(e[0]), e[1:19].reshape(6, 3).astype(np.float64), float(e[19]), float(e[20])

    comp = C.Compositor(GPREFIX, m["pos"], m["vis"], tl["colors"], glows, titles=[], watermark=None, env_fn=env_fn,
                        hold_level=0.22)
    return comp, tl


def smooth(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


class Frames:
    """The composited rack, with each algorithm's Blender title card faded over it and slowly pushed in."""

    def __init__(self, comp, tl):
        self.comp, self.tl = comp, tl
        self.cards = {}
        for s in tl["segments"]:
            p = os.path.join(CARDS, s["key"] + ".png")
            if os.path.exists(p):
                self.cards[s["key"]] = Image.open(p).convert("RGB").resize((S.W, S.H), Image.LANCZOS)

    def card(self, key, u):
        im = self.cards[key]
        z = 1.0 + CARD_ZOOM * u
        w, h = S.W / z, S.H / z
        x0, y0 = (S.W - w) / 2, (S.H - h) * 0.42
        return np.asarray(im.resize((S.W, S.H), Image.BICUBIC, box=(x0, y0, x0 + w, y0 + h)), np.float32)

    def render(self, f):
        t = f / S.FPS
        for s in self.tl["segments"]:
            if s["card0"] <= t < s["card1"] and s["key"] in self.cards:
                fade = timeline.CARD_FADE
                a = min(smooth((t - s["card0"]) / fade), smooth((s["card1"] - t) / fade))
                c = self.card(s["key"], (t - s["card0"]) / (s["card1"] - s["card0"]))
                if a >= 0.999:
                    return c.astype(np.uint8)
                base = self.comp.render(f, title=False, watermark=False).astype(np.float32)
                return (base * (1 - a) + c * a + 0.5).astype(np.uint8)
        return self.comp.render(f, title=False, watermark=False)


def chapters(tl):
    lines = ["0:00 The marbles"]
    for s in tl["segments"]:
        m, sec = divmod(int(s["card0"]), 60)
        lines.append(f"{m}:{sec:02d} {s['name']}")
    return "\n".join(lines)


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
    bonus = os.environ.get("BONUS")
    tl, pos, vis = (timeline.build_bogo(BUILD) if bonus == "bogo" else timeline.build_intro(BUILD) if bonus == "intro"
                    else timeline.build(BUILD))
    log(f"timeline: {tl['n_frames']} frames ({tl['t_end']:.1f} s), {len(tl['segments'])} algorithms")
    missing = [s["key"] for s in tl["segments"] if not os.path.exists(os.path.join(CARDS, s["key"] + ".png"))]
    if missing:
        log(f"WARNING: no title card for {missing}: run cards.py first")
    env_table(binary)
    wav = os.path.join(BUILD, "music.wav")
    sound(tl, wav)
    open(os.path.join(BUILD, "chapters.txt"), "w").write(chapters(tl) + "\n")
    if args.stills:
        comp, tl = compositor()
        fr = Frames(comp, tl)
        for fs in sorted(int(s) for s in args.stills.split(",") if s):
            p = os.path.join(BUILD, f"still_{fs:05d}.png")
            Image.fromarray(fr.render(fs)).save(p)
            log(p)
        return
    parts = P.run_workers([sys.executable, __file__], tl["n_frames"], WORKERS, BUILD, P.frame_costs(pos, vis))
    out = os.path.join(BUILD, FILE + ".mp4")
    P.mux(parts, wav, out)
    log(f"video -> {out}")
    th = os.path.join(CARDS, "thumbnail.png")
    if os.path.exists(th):
        shutil.copy(th, os.path.join(BUILD, "thumbnail.png"))
    log("chapters:\n" + chapters(tl))


if __name__ == "__main__":
    main()
