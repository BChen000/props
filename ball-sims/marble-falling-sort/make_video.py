#!/usr/bin/env python3
"""Falling Marbles, the sorting rack: the rack is path-traced three times (both shelves, only the lower one, none),
and the marbles are composited onto whichever trace is current. Every landing lights its column's strip on the back
panel and rings a harp note (the row's chord, low on the left, high on the right); the shelves glow before they
vanish, the block drops twice, and the strips sweep and stay lit. No words on screen.

  python3 make_video.py                 -> build/<res>/Marble_Falling_Sort.mp4 + thumbnail.png
  python3 make_video.py --stills 300,620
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
FILE = "Marble_Falling_Sort"
SEGMENTS = (("AB", ("A", "B")), ("B", ("B",)), ("none", ()))   # trace name, shelves in it
# the row chords (one per row of the block), as the eight column pitches, low to high
CHORDS = {"C": [55, 60, 64, 67, 72, 76, 79, 84], "Am": [57, 60, 64, 69, 72, 76, 81, 84],
          "F": [57, 60, 65, 69, 72, 77, 81, 84], "G": [55, 59, 62, 67, 71, 74, 79, 83],
          "Dm": [57, 62, 65, 69, 74, 77, 81, 86], "G7": [55, 59, 65, 67, 71, 74, 77, 79]}
ROW_CHORDS = ["C", "Am", "F", "G", "C", "Am", "Dm", "G7"]
ROOTS = {"C": 48, "Am": 45, "F": 41, "G": 43, "Dm": 50, "G7": 43}
# ================================================================= END SETTINGS
log = P.log


def seg_dir(name):
    return os.path.join(BUILD, f"set_{name}")


def static_render():
    binary = tracers.build("meshtrace", BUILD)
    for name, shelves in SEGMENTS:
        d = seg_dir(name)
        os.makedirs(d, exist_ok=True)
        S.build_mesh(shelves).write(os.path.join(d, "mesh.bin"))
        S.write_scene(os.path.join(d, "scene.txt"), "mesh.bin", 2 * S.W, 2 * S.H, *SAMPLES)
        log(f"set '{name}': path tracing (cached after the first run)...")
        tracers.render_static(binary, os.path.join(d, "scene.txt"), os.path.join(d, "g"), os.path.join(d, "g.log"),
                              deps=[os.path.join(d, "mesh.bin")])
    return binary


def seg_ranges(tl):
    """Frame ranges [f0, f1) of the three traces."""
    fa = int(math.ceil(tl["t_a"] * S.FPS))
    fb = int(math.ceil(tl["t_b"] * S.FPS))
    return [(0, fa), (fa, fb), (fb, tl["n_frames"])]


def env_tables(binary, tl):
    """Marble lighting for every visible marble position, from the trace that's on screen at that frame
    (positions on a 0.2 grid)."""
    m = np.load(os.path.join(BUILD, "marbles.npz"))
    pos, vis = m["pos"], m["vis"]
    for (name, _), (f0, f1) in zip(SEGMENTS, seg_ranges(tl)):
        out = os.path.join(seg_dir(name), "env.npz")
        q = np.round(pos[f0:f1] / 0.2).astype(np.int64)
        keys, pts = {}, []
        idx = np.zeros(q.shape[:2], np.int64)
        for f in range(f1 - f0):
            for j in np.nonzero(vis[f0 + f])[0]:
                k = tuple(q[f, j])
                if k not in keys:
                    keys[k] = len(pts)
                    pts.append([v * 0.2 for v in k])
                idx[f, j] = keys[k]
        log(f"marble lighting '{name}': {len(pts)} positions...")
        res = tracers.env_query(binary, os.path.join(seg_dir(name), "scene.txt"), np.array(pts, np.float32),
                                seg_dir(name))
        np.savez_compressed(out, env=res[idx].astype(np.float32), f0=f0)


# ----------------------------------------------------------------------------------------------------- sound
def noise_riser(dur, f_lo, f_hi, rng):
    """A short whoosh that swells: high-passed noise plus a sine sweeping from f_lo up to f_hi."""
    import scipy.signal as sig
    n = int(dur * B.SR)
    t = np.arange(n) / B.SR
    nz = sig.lfilter(*sig.butter(2, 1800 / (B.SR / 2), btype="high"), rng.standard_normal(n))
    f = f_lo * (f_hi / f_lo) ** (t / dur)
    y = 0.6 * nz + 0.35 * np.sin(2 * np.pi * np.cumsum(f) / B.SR)
    return y * (t / dur) ** 1.6


def thud(rng):
    n = int(0.5 * B.SR)
    t = np.arange(n) / B.SR
    f = 92 * np.exp(-t * 5) + 46
    y = np.sin(2 * np.pi * np.cumsum(f) / B.SR) * np.exp(-t * 7)
    y += 0.4 * rng.standard_normal(n) * np.exp(-t * 60)
    return y


def sound(tl, out_wav):
    B.reset_rng()
    rng = np.random.default_rng(11)
    total = tl["n_frames"] / tl["fps"]
    sr = B.SR
    buf = np.zeros((2, int((total + 3) * sr)))
    cache = {}

    def bell(p, kind):
        if (p, kind) not in cache:
            cache[(p, kind)] = B.bell(B.mtof(p), kind=kind)
        return cache[(p, kind)]

    pan = lambda k: -0.7 + 1.4 * k / (S.COLS - 1)
    # every landing: the column's note of the row's chord, and a soft click
    for lnd in tl["landings"]:
        ch = ROW_CHORDS[lnd["row"]]
        B.add(buf, bell(CHORDS[ch][lnd["col"]], "lead"), lnd["t"], 0.16, pan(lnd["col"]))
        B.add(buf, B.knock(rng.uniform(2700, 3500), 0.006, 0.5, 0.06), lnd["t"], 0.05, pan(lnd["col"]))
    # every launch: a small pop out of the nozzle
    pop_n = int(0.05 * sr)
    tt = np.arange(pop_n) / sr
    pop = np.sin(2 * np.pi * np.cumsum(420 * np.exp(-tt * 40) + 140) / sr) * np.exp(-tt * 70)
    for t0 in tl["launches"]:
        B.add(buf, pop, t0, 0.05, 0.0)
    # each row: its bass note at the start and halfway, and the chord softly underneath
    starts = [tl["landings"][r * 2 * S.COLS]["t"] for r in range(S.ROWS)]
    mids = [tl["landings"][r * 2 * S.COLS + S.COLS]["t"] for r in range(S.ROWS)]
    for r in range(S.ROWS):
        ch = ROW_CHORDS[r]
        B.add(buf, bell(ROOTS[ch], "bass"), starts[r], 0.20, 0.0)
        B.add(buf, bell(ROOTS[ch] + 7, "bass"), mids[r], 0.13, 0.0)
        for p in CHORDS[ch][2:5]:
            B.add(buf, bell(p, "inner"), starts[r], 0.05, 0.0)
    # the drops: a riser while the shelf glows, a pop when it goes, a thud and a rattle when the block lands
    for t_go, t_land, chord, root in ((tl["t_a"], tl["t_land_a"], [57, 60, 64, 69], 45),
                                      (tl["t_b"], tl["t_land_b"], [48, 55, 60, 64, 67, 72, 76], 36)):
        y = noise_riser(tl["glow_lead"], 600, 6000, rng)
        B.add(buf, y, t_go - tl["glow_lead"], 0.10, 0.0)
        n = int(0.12 * sr)
        tt = np.arange(n) / sr
        y = np.sin(2 * np.pi * np.cumsum(1500 * np.exp(-tt * 30) + 300) / sr) * np.exp(-tt * 30)
        B.add(buf, y, t_go, 0.20, 0.0)
        for j, p in enumerate((96, 100, 103)):
            B.add(buf, bell(p, "spark"), t_go + 0.03 * j, 0.05, -0.3 + 0.3 * j)
        B.add(buf, thud(rng), t_land, 0.55, 0.0)
        for j in range(S.COLS * 2 * S.ROWS):
            B.add(buf, B.knock(rng.uniform(2400, 3600), 0.006, 0.5, 0.05), t_land + rng.uniform(0, 0.07), 0.018,
                  rng.uniform(-0.7, 0.7))
        B.add(buf, bell(root, "bass"), t_land, 0.24, 0.0)
        for p in chord:
            B.add(buf, bell(p, "inner"), t_land + 0.02, 0.09, 0.0)
    # the finish: a run up the columns while the strips sweep, and a sparkle
    t_sw = tl["t_land_b"] + 0.15
    for k in range(S.COLS):
        B.add(buf, bell(CHORDS["C"][k] + 12, "lead"), t_sw + 0.06 * k, 0.12, pan(k))
    for j, p in enumerate((96, 100, 103, 108)):
        B.add(buf, bell(p, "spark"), t_sw + 0.6 + 0.08 * j, 0.06, -0.4 + 0.27 * j)
    B.write_wav(out_wav, B.master(buf, total))


# ---------------------------------------------------------------------------------------------------- frames
def glows_for(tl):
    end = tl["n_frames"] / S.FPS + 1
    land_by_col = [[] for _ in range(S.COLS)]
    for lnd in tl["landings"]:
        land_by_col[lnd["col"]].append(lnd["t"])
    t_sw = tl["t_land_b"] + 0.15
    glows = []
    for k in range(S.COLS):
        col = S.srgb2lin(S.COLORS[k]) * 0.55
        ev = [(t, 0.30, 0.22) for t in land_by_col[k]]
        ev += [(tl["t_land_a"], 0.7, 0.45), (tl["t_land_b"], 0.7, 0.45), (t_sw + 0.06 * k, 0.75, 0.55)]
        glows.append(dict(oid=S.OID_STRIP0 + k, col=tuple(col), events=ev, hold=[(t_sw + 0.06 * k + 0.25, end)]))
    warm = (1.0, 0.86, 0.6)
    glows.append(dict(oid=S.OID_SHELF_A, col=warm, events=[], hold=[(tl["t_a"] - tl["glow_lead"], tl["t_a"])]))
    glows.append(dict(oid=S.OID_SHELF_B, col=warm, events=[], hold=[(tl["t_b"] - tl["glow_lead"], tl["t_b"])]))
    glows.append(dict(oid=S.OID_NOZZLE, col=(1.0, 0.78, 0.45), events=[(t, 0.35, 0.10) for t in tl["launches"]],
                      hold=[]))
    return glows


class Frames:
    """Renders any frame with the compositor of the trace that's on screen then (one loaded at a time)."""

    def __init__(self, tl):
        self.tl = tl
        self.ranges = seg_ranges(tl)
        m = np.load(os.path.join(BUILD, "marbles.npz"))
        self.pos, self.vis = m["pos"], m["vis"]
        self.glows = glows_for(tl)
        self.cur, self.comp = None, None
        rng = np.random.default_rng(3)
        self.sparks = {name: dict(x=rng.uniform(-S.W_IN / 2, S.W_IN / 2, 26), dy=rng.uniform(-0.6, 0.6, 26),
                                  v=rng.uniform(2.0, 6.0, 26), a=rng.uniform(0, 2 * np.pi, 26))
                       for name in ("A", "B")}

    def comp_for(self, f):
        k = next(i for i, (f0, f1) in enumerate(self.ranges) if f0 <= f < f1)
        if k != self.cur:
            self.comp = None
            name = SEGMENTS[k][0]
            envf = np.load(os.path.join(seg_dir(name), "env.npz"))
            env, f0 = envf["env"], int(envf["f0"])

            def env_fn(fr, mi, c, env=env, f0=f0):
                e = env[fr - f0, mi]
                return float(e[0]), e[1:19].reshape(6, 3).astype(np.float64), float(e[19]), float(e[20])

            self.comp = C.Compositor(os.path.join(seg_dir(name), "g"), self.pos, self.vis, self.tl["colors"],
                                     self.glows, titles=[], watermark=None, env_fn=env_fn, hold_level=0.30)
            self.cur = k
        return self.comp

    def render(self, f):
        img = self.comp_for(f).render(f, title=False, watermark=False)
        t = f / S.FPS
        tl = self.tl
        for name, t_go, y_shelf in (("A", tl["t_a"], S.SHELF_A), ("B", tl["t_b"], S.SHELF_B)):
            dt = t - t_go
            if 0 <= dt < 0.45:
                im = Image.fromarray(img).convert("RGBA")
                lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
                dr = ImageDraw.Draw(lay)
                sp = self.sparks[name]
                u = dt / 0.45
                for x, dy, v, a in zip(sp["x"], sp["dy"], sp["v"], sp["a"]):
                    px, py, _ = S.project((x + math.cos(a) * v * dt, y_shelf - 0.4 + dy + math.sin(a) * v * dt, 1.4))
                    r = 9 * (1 - u) + 2
                    al = int(255 * (1 - u) ** 1.3)
                    dr.polygon([(px, py - 2.4 * r), (px + 0.5 * r, py), (px, py + 2.4 * r), (px - 0.5 * r, py)],
                               fill=(255, 244, 210, al))
                    dr.polygon([(px - 2.4 * r, py), (px, py + 0.5 * r), (px + 2.4 * r, py), (px, py - 0.5 * r)],
                               fill=(255, 244, 210, al))
                img = np.asarray(Image.alpha_composite(im, lay).convert("RGB"))
        return img


def pick_thumb_frame(tl):
    """Late in the fill, when the fountain is busiest: the frame with the most marbles in flight."""
    m = np.load(os.path.join(BUILD, "marbles.npz"))
    pos, vis = m["pos"], m["vis"]
    fl = [(f, int((vis[f] & (pos[f, :, 1] > S.DIV_TOP + 1.0)).sum())) for f in
          range(int((tl["t_last"] - 4.0) * S.FPS), int((tl["t_last"] - 0.8) * S.FPS))]
    return max(fl, key=lambda v: v[1])[0]


def main():
    os.makedirs(BUILD, exist_ok=True)
    C.configure(S)
    if args.worker:
        tl = json.load(open(os.path.join(BUILD, "timeline.json")))
        sys.exit(C.render_video(Frames(tl), int(args.worker[0]), int(args.worker[1]), args.worker[2], CRF))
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
    env_tables(binary, tl)
    wav = os.path.join(BUILD, "music.wav")
    sound(tl, wav)
    if args.stills:
        fr = Frames(tl)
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
        f = args.thumb_frame if args.thumb_frame is not None else pick_thumb_frame(tl)
        Image.fromarray(Frames(tl).render(f)).save(os.path.join(BUILD, "thumbnail.png"))
        log(f"thumbnail frame {f}")


if __name__ == "__main__":
    main()
