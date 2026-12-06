#!/usr/bin/env python3
"""Chords with marbles: the keyboard is path-traced once and the marbles are composited per frame. A key glows in a
marble's colour while the marble stands on it; the keys between the marbles glow softly in the upper marble's
colour, so the steps can be counted (4 + 3 major, 3 + 4 minor); major chords warm the frame's edges, minor ones cool
them. Every landing is a note; each chord also rings as a soft organ pad. No words on screen.

  python3 make_video.py                 -> build/<res>/Marble_Chords.mp4 + thumbnail.png
  python3 make_video.py --stills 300,700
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
FILE = "Marble_Chords"
GPREFIX = os.path.join(BUILD, "g")
SCENE_TXT = os.path.join(BUILD, "scene.txt")
MESH = os.path.join(BUILD, "mesh.bin")
TRAIL = 0.20                   # the keys between the marbles glow this much of the marble's colour
OCC = 0.32                     # a key under a marble glows this much of its colour
FLUTE = [1.0, 0.16, 0.05]
PADS = {"C": (48, [60, 64, 67]), "Cm": (48, [60, 63, 67]), "F": (41, [60, 65, 69]), "G": (43, [59, 62, 67]),
        "Am": (45, [60, 64, 69])}
WARM, COOL = (255, 204, 96), (70, 140, 255)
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


def landed_keys(tl, t):
    """Each marble's last landed key at time t (None before its first landing)."""
    out = [None, None, None]
    for n in tl["notes"]:
        if n["t"] > t:
            break
        if n["kind"] != "bounce":
            out[n["marble"]] = n["midi"]
    return out


# ----------------------------------------------------------------------------------------------------- sound
def organ(midi, dur, rng, attack=0.09, release=0.5):
    sr = B.SR
    f = B.mtof(midi)
    n = int((dur + release + 0.02) * sr)
    t = np.arange(n) / sr
    y = np.zeros(n)
    for det in (-0.0012, 0.0012):
        for h, a in enumerate(FLUTE, start=1):
            y += a * np.sin(2 * np.pi * f * h * (1 + det) * t + rng.uniform(0, 6.28))
    env = np.minimum(1.0, t / attack) * np.where(t < dur, 1.0, np.exp(-(t - dur) / (release / 3)))
    return y * env * 0.5


def sound(tl, out_wav):
    B.reset_rng()
    rng = np.random.default_rng(29)
    total = tl["n_frames"] / tl["fps"]
    sr = B.SR
    buf = np.zeros((2, int((total + 4) * sr)))
    cache = {}

    def bell(m, kind):
        if (m, kind) not in cache:
            cache[(m, kind)] = B.bell(B.mtof(m), kind=kind)
        return cache[(m, kind)]

    pan = lambda m: float(np.clip((S.key_x(m)) / 30.0, -0.5, 0.5))
    counting_end = tl["chords"][0]["t"] + 0.05
    for n in tl["notes"]:
        m = n["midi"] + 12
        if n["kind"] == "land":
            B.add(buf, bell(m, "lead"), n["t"], 0.30, pan(n["midi"]))
        elif n["kind"] == "hop" and n["t"] < counting_end:
            B.add(buf, bell(m, "lead"), n["t"], 0.22, pan(n["midi"]))          # counting: each step is its note
        elif n["kind"] == "hop":
            B.add(buf, bell(m, "lead"), n["t"], 0.24, pan(n["midi"]))
        elif n["kind"] == "bounce":
            B.add(buf, bell(m, "lead"), n["t"], 0.20, pan(n["midi"]))
        else:
            B.add(buf, bell(m, "lead"), n["t"], 0.26, pan(n["midi"]))
        yb, g = B.impact_sound("floor", 3.0, rng)
        B.add(buf, yb, n["t"], 0.25 * g, pan(n["midi"]))
    chords = tl["chords"]
    for i, c in enumerate(chords):
        nxt = chords[i + 1]["t"] if i + 1 < len(chords) else c["t"] + 2.6
        dur = max(0.6, nxt - c["t"] - 0.05)
        bass, tones = PADS[c["name"]]
        for p in tones:
            B.add(buf, organ(p, dur, rng), c["t"], 0.05, 0.0)
        B.add(buf, organ(bass, dur, rng), c["t"], 0.08, 0.0)
        B.add(buf, bell(bass, "bass"), c["t"], 0.18, 0.0)
        if c["quality"] in ("major", "minor") and i < 3:      # the first chords: ring all three notes together
            for p in tones:
                B.add(buf, bell(p + 12, "inner"), c["t"] + 0.02, 0.14, pan(p))
        if c["quality"] == "final":
            for p in tones + [72]:
                B.add(buf, bell(p + 12, "lead"), c["t"], 0.16, pan(min(p, 76)))
            for j, p in enumerate((91, 96, 100, 103)):
                B.add(buf, bell(p, "spark"), c["t"] + 0.15 + 0.08 * j, 0.08, -0.3 + 0.2 * j)
    B.write_wav(out_wav, B.master(buf, total))


# ---------------------------------------------------------------------------------------------------- frames
def compositor():
    C.configure(S)
    tl = json.load(open(os.path.join(BUILD, "timeline.json")))
    m = np.load(os.path.join(BUILD, "marbles.npz"))
    envtab = np.load(os.path.join(BUILD, "env.npz"))["env"]
    nf = tl["n_frames"]
    # per frame: which keys are occupied (by which marble) and which are in a trail
    occ = {}                   # (key, marble) -> list of frames
    trail = {}
    for f in range(nf):
        t = f / S.FPS
        lk = landed_keys(tl, t)
        for mi, k in enumerate(lk):
            if k is not None:
                occ.setdefault((k, mi), []).append(f)
        if lk[0] is not None and lk[1] is not None:
            for k in range(lk[0] + 1, lk[1] + 1):
                if k != lk[1]:
                    trail.setdefault((k, 1), []).append(f)
        if lk[1] is not None and lk[2] is not None:
            for k in range(lk[1] + 1, lk[2] + 1):
                if k != lk[2]:
                    trail.setdefault((k, 2), []).append(f)

    def intervals(frames):
        out, a, prev = [], None, None
        for f in frames:
            if a is None:
                a = f
            elif f != prev + 1:
                out.append((a / S.FPS, (prev + 1) / S.FPS))
                a = f
            prev = f
        if a is not None:
            out.append((a / S.FPS, (prev + 1) / S.FPS))
        return out

    glows = []
    lin = [np.array(S.srgb2lin(c)) for c in S.MARBLE_SRGB]
    for (k, mi), frames in occ.items():
        ev = [(n["t"], 0.7, 0.3) for n in tl["notes"] if n["midi"] == k and n["marble"] == mi]
        glows.append(dict(oid=S.OID_KEY0 + k - S.LOW, col=tuple(lin[mi] * OCC), events=ev, hold=intervals(frames)))
    for (k, mi), frames in trail.items():
        glows.append(dict(oid=S.OID_KEY0 + k - S.LOW, col=tuple(lin[mi] * TRAIL), events=[], hold=intervals(frames)))
    gold = (0.55, 0.40, 0.15)
    for c in tl["chords"]:
        lk = landed_keys(tl, c["t"] + 0.01)
        for k in lk:
            if k is not None:
                glows.append(dict(oid=S.OID_KEY0 + k - S.LOW, col=gold, events=[(c["t"], 0.6, 0.45)], hold=[]))

    def env_fn(f, mi, c):
        e = envtab[f, mi]
        return float(e[0]), e[1:19].reshape(6, 3).astype(np.float64), float(e[19]), float(e[20])

    comp = C.Compositor(GPREFIX, m["pos"], m["vis"], tl["colors"], glows, titles=[], watermark=None, env_fn=env_fn,
                        hold_level=0.6)
    return comp, tl


class Frames:
    """The composited frame, with the edges warmed by major chords and cooled by minor ones, and a sparkle burst on
    the last chord."""

    def __init__(self, comp, tl):
        self.comp, self.tl = comp, tl
        yy, xx = np.mgrid[0:S.H, 0:S.W]
        dx = (xx + 0.5) / S.W - 0.5
        dy = (yy + 0.5) / S.H - 0.5
        r = np.sqrt((dx / 0.5) ** 2 + (dy / 0.5) ** 2)
        self.edge = (np.clip((r - 0.6) / 0.55, 0, 1) ** 1.5).astype(np.float32)[..., None]
        rng = np.random.default_rng(5)
        self.sp = dict(a=rng.uniform(0, 6.28, 40), v=rng.uniform(3, 9, 40), up=rng.uniform(4, 9, 40))

    def mood(self, t):
        ch = self.tl["chords"]
        cur = None
        for i, c in enumerate(ch):
            if c["t"] <= t:
                cur = (i, c)
        if cur is None:
            return None, 0.0
        i, c = cur
        nxt = ch[i + 1]["t"] if i + 1 < len(ch) else c["t"] + 3.0
        u = t - c["t"]
        lv = min(1.0, u / 0.25) * min(1.0, max(0.0, (nxt - 0.1 - t) / 0.3))
        return c["quality"], lv

    def render(self, f):
        img = self.comp.render(f, title=False, watermark=False)
        t = f / S.FPS
        q, lv = self.mood(t)
        out = img.astype(np.float32)
        if q is not None and lv > 0.01:
            col, k = (COOL, 0.30) if q == "minor" else (WARM, 0.22)
            a = self.edge * (k * lv)
            out = out * (1 - a) + np.array(col, np.float32) * a
        img = np.clip(out + 0.5, 0, 255).astype(np.uint8)
        fin = self.tl["chords"][-1]
        u = t - fin["t"]
        if 0 <= u < 1.4:
            im = Image.fromarray(img).convert("RGBA")
            lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
            dr = ImageDraw.Draw(lay)
            lk = landed_keys(self.tl, fin["t"] + 0.01)
            for mi, k in enumerate(lk):
                base = S.rest(k)
                for j in range(12):
                    i = mi * 12 + j
                    a, v, up = self.sp["a"][i % 40], self.sp["v"][i % 40], self.sp["up"][i % 40]
                    p = base + np.array([np.cos(a) * v * u, up * u - 6 * u * u + 1.0, np.sin(a) * v * u * 0.4])
                    x, y, _ = S.project(p)
                    r = 9 * (1 - u / 1.4) + 2
                    al = int(230 * (1 - u / 1.4))
                    c = S.MARBLE_SRGB[mi]
                    dr.ellipse([x - r, y - r, x + r, y + r], fill=(*[min(255, v2 + 60) for v2 in c], al))
            lay = lay.filter(ImageFilter.GaussianBlur(1.5))
            img = np.asarray(Image.alpha_composite(im, lay).convert("RGB"))
        return img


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
        f = args.thumb_frame if args.thumb_frame is not None else int((tl["chords"][0]["t"] + 0.35) * S.FPS)
        Image.fromarray(Frames(comp, tl).render(f)).save(os.path.join(BUILD, "thumbnail.png"))
        log(f"thumbnail frame {f}")


if __name__ == "__main__":
    main()
