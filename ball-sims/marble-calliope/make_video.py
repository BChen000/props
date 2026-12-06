#!/usr/bin/env python3
"""The Marble Calliope: the set is path-traced once and the marbles are composited per frame. On every note a
whistle's bell glows gold, its band lights up in the marble's colour, steam billows out of its mouth and pops the
marble up; the sound is a synthesized steam calliope (a bright, breathy whistle with a little wobble) over an
oom-pah-pah waltz, with a hiss for every pop and a clink as the marble drops back into its cup. No words on screen.

  python3 make_video.py                 -> build/<res>/Marble_Calliope.mp4 + thumbnail.png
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
from PIL import Image, ImageDraw, ImageFilter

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
FILE = "Marble_Calliope"
GPREFIX = os.path.join(BUILD, "g")
SCENE_TXT = os.path.join(BUILD, "scene.txt")
MESH = os.path.join(BUILD, "mesh.bin")
WHISTLE = [1.0, 0.42, 0.22, 0.12, 0.05]      # calliope whistle: harmonics 1, 2, 3, ...
CHORDS = {"C": [55, 60, 64], "F": [57, 60, 65], "G": [55, 59, 62], "G7": [53, 59, 62], "D7": [54, 57, 60]}
ROOTS = {"C": (36, 43), "F": (41, 36), "G": (43, 38), "G7": (43, 38), "D7": (38, 45)}
STEAM_LIFE = 0.95              # s, one puff of steam
STEAM_EVERY = 0.05             # s, puffs keep coming while the whistle sounds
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
def whistle(midi, dur, rng, level=1.0, breath=0.35, attack=0.018, release=0.09):
    """One calliope note: a bright whistle (two slightly detuned voices, a quick wobble in pitch) with a breathy
    edge of steam noise."""
    sr = B.SR
    f = B.mtof(midi)
    n = int((dur + release + 0.02) * sr)
    t = np.arange(n) / sr
    wob = 1 + 0.006 * np.sin(2 * np.pi * 6.2 * t + rng.uniform(0, 6.28)) + 0.004 * np.exp(-t / 0.05)
    y = np.zeros(n)
    for det in (-0.003, 0.003):
        ph = 2 * np.pi * np.cumsum(f * (1 + det) * wob) / sr
        for h, a in enumerate(WHISTLE, start=1):
            if f * h > sr * 0.45:
                break
            y += a * np.sin(h * ph + rng.uniform(0, 6.28))
    nz = rng.standard_normal(n)
    b, a = sig.butter(2, [min(f * 1.5, 9000) / (sr / 2), min(f * 5, 20000) / (sr / 2)], btype="band")
    y += breath * 3.0 * sig.lfilter(b, a, nz)
    env = np.minimum(1.0, t / attack) * np.where(t < dur, 1.0, np.exp(-(t - dur) / (release / 3)))
    return y * env * 0.32 * level


def hiss(rng, dur=0.22):
    """The steam that pops a marble up: a quick burst of filtered noise."""
    sr = B.SR
    n = int(dur * sr)
    t = np.arange(n) / sr
    y = sig.lfilter(*sig.butter(2, [2500 / (sr / 2), 9000 / (sr / 2)], btype="band"), rng.standard_normal(n))
    return y * np.minimum(1, t / 0.005) * np.exp(-t / (dur / 3))


def sound(tl, out_wav):
    B.reset_rng()
    rng = np.random.default_rng(23)
    total = tl["n_frames"] / tl["fps"]
    sr = B.SR
    buf = np.zeros((2, int((total + 4) * sr)))
    pan = lambda k: -0.55 + 1.1 * k / (S.NP - 1)
    for nt in tl["notes"]:
        d = max(0.08, nt["dur"] * 0.9)
        B.add(buf, whistle(nt["midi"], d, rng), nt["t"], 0.26, pan(nt["whistle"]))
        B.add(buf, whistle(nt["midi"] + 12, d, rng, breath=0.1), nt["t"], 0.035, pan(nt["whistle"]))
        B.add(buf, hiss(rng), nt["t"], 0.05, pan(nt["whistle"]))
        B.add(buf, B.knock(rng.uniform(2500, 3300), 0.006, 0.45, 0.06), nt["land"], 0.05, pan(nt["whistle"]))
    # the waltz: oom (bass) on the bar, pah-pah (chord) on beats 2 and 3, from the calliope's low whistles
    spb = 60.0 / tl["bpm"]
    for ch in tl["chords"]:
        nbars = int(round(ch["dur"] / (3 * spb)))
        last = ch is tl["chords"][-1]
        for i in range(max(1, nbars)):
            t0 = ch["t"] + 3 * i * spb
            r1, r2 = ROOTS[ch["name"]]
            if last:
                B.add(buf, whistle(r1, 2.4, rng, breath=0.2), t0 + 0.0, 0.20, 0.0)
                for p in CHORDS[ch["name"]] + [72, 76, 79]:
                    B.add(buf, whistle(p, 2.4, rng, breath=0.2), t0, 0.06, rng.uniform(-0.3, 0.3))
                break
            B.add(buf, whistle(r1, spb * 0.9, rng, breath=0.15), t0, 0.17, 0.0)
            for j in (1, 2):
                for p in CHORDS[ch["name"]]:
                    B.add(buf, whistle(p, spb * 0.45, rng, breath=0.15), t0 + j * spb, 0.045, 0.0)
    # the finale: every whistle at once with the last chord, then the marbles clink back in
    for fn in tl["finale"]:
        B.add(buf, hiss(rng, 0.4), fn["t"], 0.05, pan(fn["whistle"]))
        B.add(buf, B.knock(rng.uniform(2500, 3300), 0.006, 0.45, 0.06), fn["land"], 0.06, pan(fn["whistle"]))
    for j, p in enumerate((91, 95, 98, 103)):
        B.add(buf, B.bell(B.mtof(p), kind="spark"), tl["finale"][-1]["land"] + 0.1 + 0.08 * j, 0.07, -0.3 + 0.2 * j)
    B.write_wav(out_wav, B.master(buf, total))


# ---------------------------------------------------------------------------------------------------- frames
def compositor():
    C.configure(S)
    tl = json.load(open(os.path.join(BUILD, "timeline.json")))
    m = np.load(os.path.join(BUILD, "marbles.npz"))
    envtab = np.load(os.path.join(BUILD, "env.npz"))["env"]
    by_k = [[] for _ in range(S.NP)]
    for nt in tl["notes"]:
        by_k[nt["whistle"]].append(nt)
    glows = []
    for k in range(S.NP):
        fin = [fn for fn in tl["finale"] if fn["whistle"] == k]
        hold = [(nt["t"], nt["t"] + nt["dur"] * 0.9) for nt in by_k[k]] + [(f["t"], f["t"] + 1.6) for f in fin]
        col = tuple(S.srgb2lin(S.MARBLE_SRGB[k]) * 1.0)
        warm = tuple(0.22 * c + w for c, w in zip(col, (0.16, 0.09, 0.02)))     # the brass bell: a warm tint
        glows.append(dict(oid=S.OID_BELL0 + k, col=warm, events=[(a, 0.6, 0.25) for a, _ in hold], hold=hold))
        glows.append(dict(oid=S.OID_BAND0 + k, col=col, events=[(a, 0.9, 0.3) for a, _ in hold], hold=hold))

    def env_fn(f, mi, c):
        e = envtab[f, mi]
        return float(e[0]), e[1:19].reshape(6, 3).astype(np.float64), float(e[19]), float(e[20])

    comp = C.Compositor(GPREFIX, m["pos"], m["vis"], tl["colors"], glows, titles=[], watermark=None, env_fn=env_fn,
                        hold_level=0.35)
    return comp, tl


class Frames:
    """The composited frame plus steam: soft puffs billow out of a whistle's mouth while it sounds, and a burst
    comes out of the cup under the marble as it pops up."""

    def __init__(self, comp, tl):
        self.comp, self.tl = comp, tl
        rng = np.random.default_rng(31)
        self.puffs = []          # (t0, whistle, side, kind, jitter)
        for nt in tl["notes"] + [dict(t=f["t"], whistle=f["whistle"], dur=0.9) for f in tl["finale"]]:
            k = nt["whistle"]
            n = max(2, int(nt["dur"] * 0.9 / STEAM_EVERY))
            for i in range(n):
                self.puffs.append((nt["t"] + i * STEAM_EVERY, k, rng.choice((-1.0, 1.0)), "mouth",
                                   rng.uniform(0.7, 1.3)))
            for i in range(4):
                self.puffs.append((nt["t"] + 0.02 * i, k, rng.uniform(-1, 1), "cup", rng.uniform(0.7, 1.3)))
        self.puffs.sort()
        self.t0s = np.array([p[0] for p in self.puffs])

    def render(self, f):
        img = self.comp.render(f, title=False, watermark=False)
        t = f / S.FPS
        lo = np.searchsorted(self.t0s, t - STEAM_LIFE)
        hi = np.searchsorted(self.t0s, t)
        live = self.puffs[lo:hi]
        if not live:
            return img
        im = Image.fromarray(img).convert("RGBA")
        lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
        dr = ImageDraw.Draw(lay)
        for t0, k, side, kind, jit in live:
            u = min(1.0, max(0.0, (t - t0) / STEAM_LIFE))
            if kind == "mouth":
                p = S.mouth(k) + np.array([side * (S.bell_r(k) * 0.7 + 2.6 * u * jit), 1.6 * u + 1.2 * u * u,
                                           1.0])
                rad = 0.6 + 2.0 * u * jit
            else:
                top = S.rest(k) - np.array([0.0, 0.7, 0.0])
                p = top + np.array([side * 1.4 * u, 2.2 * u * jit, 1.0])
                rad = 0.7 + 1.6 * u
            cx, cy, _ = S.project(p)
            x1, _, _ = S.project(p + np.array([rad, 0.0, 0.0]))
            rr = abs(x1 - cx)
            al = int(215 * (1 - u) ** 1.3 * (1.0 if kind == "mouth" else 0.9))
            dr.ellipse([cx - rr, cy - rr * 0.85, cx + rr, cy + rr * 0.85], fill=(250, 250, 255, al))
        lay = lay.filter(ImageFilter.GaussianBlur(6))
        return np.asarray(Image.alpha_composite(im, lay).convert("RGB"))


def pick_thumb_frame(tl):
    """The finale, when all eight marbles are up in the air."""
    fin = tl["finale"]
    return int((fin[-1]["t"] + 0.45 * fin[-1]["flight"]) * S.FPS)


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
    log(f"timeline: {tl['n_frames']} frames ({tl['n_frames'] / S.FPS:.2f} s), {len(tl['notes'])} notes")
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
