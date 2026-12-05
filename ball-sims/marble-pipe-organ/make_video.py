#!/usr/bin/env python3
"""The Marble Pipe Organ: the set is path-traced once and the marbles are composited per frame. Each pipe lights
up in its colour while it sounds, and its mouth glows; the sound is a synthesized pipe organ (a principal stop for
the melody, a soft flute for the chords, a 16-foot pedal for the bass), with a puff for every marble the organ
blows out and a clink as it lands in the jar. No words on screen.

  python3 make_video.py                 -> build/<res>/Marble_Pipe_Organ.mp4 + thumbnail.png
  python3 make_video.py --stills 300,700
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
FILE = "Marble_Pipe_Organ"
GPREFIX = os.path.join(BUILD, "g")
SCENE_TXT = os.path.join(BUILD, "scene.txt")
MESH = os.path.join(BUILD, "mesh.bin")
# organ stops: relative amplitudes of the harmonics 1, 2, 3, ...
PRINCIPAL = [1.0, 0.55, 0.30, 0.22, 0.10, 0.08, 0.04, 0.03]
FLUTE = [1.0, 0.16, 0.05]
PEDAL = [1.0, 0.50, 0.22, 0.10]
CHORDS = {"F": [53, 57, 60, 65], "C7": [52, 55, 58, 64], "Bb": [53, 58, 62, 65], "Dm": [53, 57, 62, 65]}
ROOTS = {"F": 29, "C7": 36, "Bb": 34, "Dm": 38}
PUFF_S = 0.32                  # the ring of air at the top of a pipe as it blows a marble out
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
def organ(midi, dur, stop, rng, attack=0.035, release=0.12, chiff=0.0):
    """One organ note: additive harmonics with two slightly detuned ranks, a soft attack and release, and an
    optional breathy 'chiff' at the start."""
    sr = B.SR
    f = B.mtof(midi)
    n = int((dur + release + 0.02) * sr)
    t = np.arange(n) / sr
    y = np.zeros(n)
    for det in (-0.0009, 0.0009):
        for h, a in enumerate(stop, start=1):
            fh = f * h * (1 + det)
            if fh > sr * 0.45:
                break
            y += a * np.sin(2 * np.pi * fh * t + rng.uniform(0, 2 * np.pi))
    env = np.minimum(1.0, t / attack) * np.where(t < dur, 1.0, np.exp(-(t - dur) / (release / 3)))
    y *= env * 0.5
    if chiff > 0:
        cn = int(0.045 * sr)
        nz = rng.standard_normal(cn) * np.exp(-np.arange(cn) / (0.012 * sr))
        b, a = sig.butter(2, [min(f * 2, 9000) / (sr / 2), min(f * 6, 20000) / (sr / 2)], btype="band")
        y[:cn] += chiff * sig.lfilter(b, a, nz)
    return y


def puff(rng):
    """The organ blowing a marble out of a pipe: a short breath of air and a soft pop."""
    sr = B.SR
    n = int(0.12 * sr)
    t = np.arange(n) / sr
    nz = sig.lfilter(*sig.butter(2, [500 / (sr / 2), 3500 / (sr / 2)], btype="band"), rng.standard_normal(n))
    y = nz * np.exp(-t / 0.03) * 0.8
    y += np.sin(2 * np.pi * np.cumsum(520 * np.exp(-t * 30) + 180) / sr) * np.exp(-t * 45)
    return y


def sound(tl, out_wav):
    B.reset_rng()
    rng = np.random.default_rng(17)
    total = tl["n_frames"] / tl["fps"]
    sr = B.SR
    buf = np.zeros((2, int((total + 4) * sr)))
    pan = lambda k: -0.6 + 1.2 * k / (S.NP - 1)
    for nt in tl["notes"]:
        d = nt["dur"] * 0.92
        B.add(buf, organ(nt["midi"], d, PRINCIPAL, rng, chiff=0.35), nt["t"], 0.20, pan(nt["pipe"]))
        B.add(buf, organ(nt["midi"] + 12, d, FLUTE, rng), nt["t"], 0.05, pan(nt["pipe"]))
        B.add(buf, puff(rng), nt["t"], 0.07, pan(nt["pipe"]))
        B.add(buf, B.knock(rng.uniform(2600, 3400), 0.007, 0.45, 0.07), nt["land"], 0.06, 0.1)
    last = tl["chords"][-1]
    for ch in tl["chords"]:
        dur = ch["dur"] * 0.97 if ch is not last else ch["dur"] + 1.6
        for p in CHORDS[ch["name"]]:
            B.add(buf, organ(p, dur, FLUTE, rng, attack=0.07, release=0.4), ch["t"], 0.045, 0.0)
        B.add(buf, organ(ROOTS[ch["name"]], dur, PEDAL, rng, attack=0.06, release=0.5), ch["t"], 0.16, 0.0)
    # the end: the last marble in, a sparkle over the jar
    for j, p in enumerate((89, 93, 96, 101)):
        B.add(buf, B.bell(B.mtof(p), kind="spark"), tl["t_last_land"] + 0.1 + 0.08 * j, 0.07, -0.3 + 0.2 * j)
    B.write_wav(out_wav, B.master(buf, total))


# ---------------------------------------------------------------------------------------------------- frames
def compositor():
    C.configure(S)
    tl = json.load(open(os.path.join(BUILD, "timeline.json")))
    m = np.load(os.path.join(BUILD, "marbles.npz"))
    envtab = np.load(os.path.join(BUILD, "env.npz"))["env"]
    by_pipe = [[] for _ in range(S.NP)]
    for nt in tl["notes"]:
        by_pipe[nt["pipe"]].append(nt)
    t_sw = tl["t_last_land"] + 0.1
    glows = []
    for k in range(S.NP):
        col = tuple(S.srgb2lin(S.PIPE_SRGB[k]) * 0.85)
        ev = [(nt["t"], 0.6, 0.25) for nt in by_pipe[k]] + [(t_sw + 0.07 * k, 0.8, 0.5)]
        glows.append(dict(oid=S.OID_PIPE0 + k, col=col, events=ev,
                          hold=[(nt["t"], nt["t"] + nt["dur"] * 0.9) for nt in by_pipe[k]]))
        glows.append(dict(oid=S.OID_MOUTH0 + k, col=(1.0, 0.85, 0.6), events=[(nt["t"], 0.8, 0.2) for nt in by_pipe[k]],
                          hold=[(nt["t"], nt["t"] + nt["dur"] * 0.9) for nt in by_pipe[k]]))

    def env_fn(f, mi, c):
        e = envtab[f, mi]
        return float(e[0]), e[1:19].reshape(6, 3).astype(np.float64), float(e[19]), float(e[20])

    comp = C.Compositor(GPREFIX, m["pos"], m["vis"], tl["colors"], glows, titles=[], watermark=None, env_fn=env_fn,
                        hold_level=0.40)
    return comp, tl


class Frames:
    """The composited frame plus a puff of air at the top of a pipe each time it blows a marble out."""

    def __init__(self, comp, tl):
        self.comp, self.tl = comp, tl

    def render(self, f):
        img = self.comp.render(f, title=False, watermark=False)
        t = f / S.FPS
        puffs = [nt for nt in self.tl["notes"] if 0 <= t - nt["t"] < PUFF_S]
        if not puffs:
            return img
        im = Image.fromarray(img).convert("RGBA")
        lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
        dr = ImageDraw.Draw(lay)
        for nt in puffs:
            u = (t - nt["t"]) / PUFF_S
            k = nt["pipe"]
            top = S.pipe_top(k)
            cx, cy, _ = S.project(top + np.array([0.0, 0.4 + 1.6 * u, 0.0]))
            x1, _, _ = S.project(top + np.array([S.pipe_r(k) * (1.0 + 1.3 * u), 0.4 + 1.6 * u, 0.0]))
            rx = abs(x1 - cx)
            ry = rx * 0.32
            al = int(200 * (1 - u) ** 1.5)
            dr.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], outline=(255, 250, 240, al), width=max(2, int(5 * (1 - u))))
        return np.asarray(Image.alpha_composite(im, lay).convert("RGB"))


def pick_thumb_frame(tl, pos, vis):
    """Late in the song, the frame with the most marbles in the air."""
    lo = int(tl["t_final"] * S.FPS * 0.55)
    hi = int(tl["t_final"] * S.FPS)
    return max(range(lo, hi), key=lambda f: sum(nt["t"] <= f / S.FPS < nt["land"] for nt in tl["notes"]))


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
        f = args.thumb_frame if args.thumb_frame is not None else pick_thumb_frame(tl, pos, vis)
        Image.fromarray(Frames(comp, tl).render(f)).save(os.path.join(BUILD, "thumbnail.png"))
        log(f"thumbnail frame {f}")


if __name__ == "__main__":
    main()
