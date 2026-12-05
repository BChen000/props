#!/usr/bin/env python3
"""Pythagoras with marbles: the board is path-traced once and the marbles are composited per frame. The big tray
lights up while it waits, each hop's landing rings the next note of a rising scale, and at the end the rims pulse
red, blue, then gold, with a three-note fanfare: a^2 + b^2 = c^2 in light and sound. No words on screen.

  python3 make_video.py                 -> build/<res>/Marble_Pythagoras.mp4 + thumbnail.png
  python3 make_video.py --stills 100,300
"""
import argparse
import json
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
from PIL import Image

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
FILE = "Marble_Pythagoras"
GPREFIX = os.path.join(BUILD, "g")
SCENE_TXT = os.path.join(BUILD, "scene.txt")
MESH = os.path.join(BUILD, "mesh.bin")
MAJOR = [0, 2, 4, 5, 7, 9, 11]
PULSES = (0.7, 1.15, 1.6)      # after the last landing: red rim, blue rim, gold rim
FANFARE = (76, 79, 84)         # E5, G5, C6 with the pulses
# ================================================================= END SETTINGS
log = P.log


def scale_note(i, root=60):
    return root + 12 * (i // 7) + MAJOR[i % 7]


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


def sound(tl, out_wav):
    B.reset_rng()
    rng = np.random.default_rng(31)
    total = tl["n_frames"] / tl["fps"]
    sr = B.SR
    buf = np.zeros((2, int((total + 3) * sr)))
    cache = {}

    def bell(p, kind="lead"):
        if (p, kind) not in cache:
            cache[(p, kind)] = B.bell(B.mtof(p), kind=kind)
        return cache[(p, kind)]

    # drops: a clack, and a soft bell climbing with every marble
    for i, d in enumerate(tl["drops"]):
        B.add(buf, B.knock(rng.uniform(900, 1200), 0.014, 0.4, 0.08), d["t"], 0.16, -0.3 if d["tray"] == "a" else 0.2)
        B.add(buf, bell(scale_note(i, 72), "inner"), d["t"], 0.07, -0.3 if d["tray"] == "a" else 0.2)
    # the big tray lights up: a little rising shimmer
    for j, p in enumerate((84, 88, 91, 96)):
        B.add(buf, bell(p, "spark"), tl["t_full"] + 0.15 + 0.1 * j, 0.06, -0.3 + 0.2 * j)
    # hops: a tick on take-off, the next note of a rising scale on landing (the red run, then the longer blue run)
    nr = sum(1 for h in tl["hops"] if h["tray"] == "a")
    for i, h in enumerate(tl["hops"]):
        B.add(buf, B.knock(rng.uniform(2600, 3300), 0.006, 0.5, 0.05), h["t"], 0.05, 0.0)
        note = scale_note(i, 60) if i < nr else scale_note(i - nr, 60)
        B.add(buf, bell(note, "lead"), h["land"], 0.20, 0.25)
        B.add(buf, B.knock(rng.uniform(1000, 1300), 0.012, 0.4, 0.07), h["land"], 0.10, 0.25)
        if i == nr - 1 or i == len(tl["hops"]) - 1:
            for p in ((48, 55, 64) if i == nr - 1 else (36, 48, 55, 60, 64, 67)):
                B.add(buf, bell(p, "bass" if p < 50 else "inner"), h["land"] + 0.02, 0.14, 0.0)
    # the finale: red, blue, gold, a fanfare, a sparkle
    for dt, p in zip(PULSES, FANFARE):
        B.add(buf, bell(p, "lead"), tl["t_last"] + dt, 0.24, 0.0)
        B.add(buf, bell(p - 12, "inner"), tl["t_last"] + dt, 0.10, 0.0)
    for j, p in enumerate((96, 100, 103, 108)):
        B.add(buf, bell(p, "spark"), tl["t_last"] + PULSES[2] + 0.2 + 0.08 * j, 0.07, -0.3 + 0.2 * j)
    B.add(buf, bell(36, "bass"), tl["t_last"] + PULSES[2], 0.20, 0.0)
    B.write_wav(out_wav, B.master(buf, total))


def compositor():
    C.configure(S)
    tl = json.load(open(os.path.join(BUILD, "timeline.json")))
    m = np.load(os.path.join(BUILD, "marbles.npz"))
    envtab = np.load(os.path.join(BUILD, "env.npz"))["env"]
    end = tl["n_frames"] / S.FPS + 1
    lin = lambda c, k: tuple(S.srgb2lin(c) * k)
    tl_ = tl["t_last"]
    gold = S.RIM["c"]
    land_c = [h["land"] for h in tl["hops"]]
    glows = [
        dict(oid=S.OID_RIM_A, col=lin(S.RIM["a"], 1.0),
             events=[(d["t"], 0.25, 0.2) for d in tl["drops"] if d["tray"] == "a"] + [(tl_ + PULSES[0], 1.2, 0.5)],
             hold=[]),
        dict(oid=S.OID_RIM_B, col=lin(S.RIM["b"], 1.0),
             events=[(d["t"], 0.25, 0.2) for d in tl["drops"] if d["tray"] == "b"] + [(tl_ + PULSES[1], 1.2, 0.5)],
             hold=[]),
        dict(oid=S.OID_RIM_C, col=lin(gold, 1.0), events=[(t, 0.3, 0.2) for t in land_c] + [(tl_ + PULSES[2], 1.0, 0.6)],
             hold=[(tl["t_full"] + 0.1, tl["t_hop0"]), (tl_ + PULSES[2] + 0.4, end)]),
        dict(oid=S.OID_CELL_C, col=lin(gold, 0.35), events=[(tl_, 0.35, 0.5), (tl_ + PULSES[2], 0.35, 0.5)],
             hold=[(tl["t_full"] + 0.1, tl["t_hop0"])]),
    ]

    def env_fn(f, mi, c):
        e = envtab[f, mi]
        return float(e[0]), e[1:19].reshape(6, 3).astype(np.float64), float(e[19]), float(e[20])

    comp = C.Compositor(GPREFIX, m["pos"], m["vis"], tl["colors"], glows, titles=[], watermark=None, env_fn=env_fn,
                        hold_level=0.45)
    return comp, tl


class Frames:
    def __init__(self, comp):
        self.comp = comp

    def render(self, f):
        return self.comp.render(f, title=False, watermark=False)


def main():
    os.makedirs(BUILD, exist_ok=True)
    if args.worker:
        comp, _ = compositor()
        sys.exit(C.render_video(Frames(comp), int(args.worker[0]), int(args.worker[1]), args.worker[2], CRF))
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
        comp, _ = compositor()
        for fs in sorted(int(s) for s in args.stills.split(",") if s):
            p = os.path.join(BUILD, f"still_{fs:04d}.png")
            Image.fromarray(comp.render(fs, title=False, watermark=False)).save(p)
            log(p)
        return
    parts = P.run_workers([sys.executable, __file__], tl["n_frames"], WORKERS, BUILD, P.frame_costs(pos, vis))
    out = os.path.join(BUILD, FILE + ".mp4")
    P.mux(parts, wav, out)
    log(f"video -> {out}")
    if not args.no_thumb:
        comp, _ = compositor()
        hops = tl["hops"]
        f = args.thumb_frame if args.thumb_frame is not None else int((hops[14]["t"] + 0.18) * S.FPS)
        Image.fromarray(comp.render(f, title=False, watermark=False)).save(os.path.join(BUILD, "thumbnail.png"))
        log(f"thumbnail frame {f}")


if __name__ == "__main__":
    main()
