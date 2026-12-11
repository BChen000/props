#!/usr/bin/env python3
"""One command for the Galton board explainer Short: how a bell curve grows out of coin-flip bounces, with no words.

  python3 make_video.py                          # -> build/Marble_Peg_Board.mp4 + build/thumbnail.png
  python3 make_video.py --stills 150,400,700     # PNG stills only
  PREVIEW=1 python3 make_video.py --stills 400   # half-size set and frames in build_preview/
  python3 make_video.py --thumb-only [--thumb-frame N]
Steps: path-trace the static board once (cached by scene hash) -> physics (sim.py, cached per seed) -> frames in
WORKERS processes (marbles composited onto the board, pegs flash on hits, counters and text drawn on top) ->
soundtrack (audio.py) -> mux at -13 LUFS -> thumbnail (no text).
"""
import argparse
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.join(HERE, "..", "marble-raytrace-kit")
sys.path.insert(0, HERE)
sys.path.insert(0, KIT)

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import settings as C
import scene as S
import sim
import tracers
import compositor as CO
import pipeline as P

ap = argparse.ArgumentParser()
ap.add_argument("--stills", default="")
ap.add_argument("--thumb-only", action="store_true")
ap.add_argument("--thumb-frame", type=int, default=None)
ap.add_argument("--no-thumb", action="store_true")
ap.add_argument("--max-frames", type=int, default=None)
ap.add_argument("--worker", nargs=3, metavar=("F0", "F1", "OUT"))
args = ap.parse_args()
log = P.log
GPREFIX = os.path.join(C.BUILD, "g")
WIN_COL = (255, 205, 70)


def static_render():
    os.makedirs(C.BUILD, exist_ok=True)
    scene_txt = os.path.join(C.BUILD, "scene.txt")
    S.write_scene(scene_txt, 2 * C.W, 2 * C.H, *C.STATIC_SAMPLES)
    binary = tracers.build("boxtrace", C.BUILD)
    if tracers.render_static(binary, scene_txt, GPREFIX, GPREFIX + ".log"):
        log("static set rendered")


def timeline():
    """Frames, marble positions, colours, peg flashes, counters, lead changes and the winner, from the physics."""
    path = sim.sim_path()
    if not os.path.exists(path):
        log(f"physics (seed {C.SEED})...")
        sim.run()
    d = np.load(path)
    rec, act, ev, in_bin = d["rec"], d["act"], d["ev"], d["in_bin"]
    land = ev[ev[:, 1] == 1]
    land = land[np.argsort(land[:, 0])]
    t_last = float(land[-1, 0]) if len(land) else float(d["t_end"])
    t_win = t_last + C.CURVE_DELAY
    land_t0 = float(land[land[:, 3] == 0][0, 0]) if (land[:, 3] == 0).any() else t_last
    n_frames = int(math.ceil((t_win + C.HOLD_S) * C.FPS))
    if args.max_frames:
        n_frames = min(n_frames, args.max_frames)
    ft = np.arange(n_frames) / C.FPS
    fi = np.clip(ft * C.REC_HZ, 0, len(rec) - 1)
    i0 = np.floor(fi).astype(int)
    i1 = np.minimum(i0 + 1, len(rec) - 1)
    a = (fi - i0)[:, None, None]
    xy = rec[i0] * (1 - a) + rec[i1] * a
    pos = np.concatenate([xy, np.full(xy.shape[:2] + (1,), C.Z_MARBLE)], 2)
    vis = act[i1].astype(bool)
    colors = [list(C.BIN_COLORS[int(b)]) if b >= 0 else [246, 246, 246] for b in in_bin]
    colors[0] = [246, 246, 246]                      # the first marble, whose path is drawn, is white
    counts = np.zeros((n_frames, C.BINS), int)
    for t, _, b, *_ in land:
        counts[ft >= t, int(b)] += 1
    final = np.bincount(in_bin[in_bin >= 0], minlength=C.BINS)
    winner = int(np.argmax(final))
    leads = []
    c = np.zeros(C.BINS, int)
    leader = -1
    for t, _, b, *_ in land:
        c[int(b)] += 1
        top = np.flatnonzero(c == c.max())
        now = int(top[0]) if len(top) == 1 else -1
        if now != leader:
            leads.append((float(t), now))
            leader = now
    hits = ev[ev[:, 1] == 0]
    sp = np.zeros(vis.shape)
    sp[1:] = np.linalg.norm(pos[1:] - pos[:-1], axis=2) * C.FPS
    tops = np.full((n_frames, C.BINS), C.BIN_FLOOR_Y)
    for b in range(C.BINS):
        x0, x1 = S.WALL_X[b], S.WALL_X[b + 1]
        m = vis & (pos[..., 0] > x0) & (pos[..., 0] < x1) & (pos[..., 1] < S.BIN_TOP) & (sp < 4.0)
        y = np.where(m, pos[..., 1] + 1.0, C.BIN_FLOOR_Y)
        tops[:, b] = np.maximum.accumulate(y.max(1))
    return dict(n_frames=n_frames, pos=pos, vis=vis, colors=colors, counts=counts, final=final.tolist(), tops=tops,
                t_curve=t_win, land_t0=land_t0,
                winner=winner, t_win=t_win, t_last=t_last, leads=leads, hits=hits, ev=ev, land=land)


def _blob(r):
    """A soft round glow sprite of radius r px (float, peak 1)."""
    n = int(math.ceil(r * 2.2))
    yy, xx = np.mgrid[-n:n + 1, -n:n + 1]
    return np.exp(-(xx * xx + yy * yy) / (2 * (r / 1.6) ** 2)).astype(np.float32)


class Frames:
    """The compositor plus the explainer overlay, with no words: the first marble's path drawn as it falls, pegs
    that glow by how many marbles have hit them (each row against its own busiest peg, so Pascal's triangle shows
    up as light), and at the end the bell curve fitted to the piles, swept in from left to right."""

    def __init__(self, tl, comp, hud=True):
        self.tl, self.comp, self.hud = tl, comp, hud
        self.k = C.W / 1080.0
        hits = tl["hits"]
        self.peg_t = [np.sort(hits[hits[:, 2] == p, 0]) for p in range(len(S.PEGS))]
        rows = np.array([r for _, _, r in S.PEGS])
        tot = np.array([len(h) for h in self.peg_t], float)
        self.peg_norm = np.array([max(1.0, tot[rows == r].max()) for r in rows])
        self.peg_px = [self.px((x, y, C.PEG_DEPTH)) for x, y, _ in S.PEGS]
        x0, _ = self.px((0.0, S.ROW_Y[0], C.PEG_DEPTH))
        x1, _ = self.px((C.DX, S.ROW_Y[0], C.PEG_DEPTH))
        self.blob = _blob(abs(x1 - x0) * 0.42)
        self.heat_col = np.array(C.HEAT_SRGB, np.float32) / 255.0
        pos = tl["pos"]
        self.trail_vis = tl["vis"][:, 0]
        self.trail = [self.px(p) for p in pos[:, 0]]
        self.t_trail_end = float(tl["land_t0"])
        cnt = np.array(tl["final"], float)
        bx = np.array(S.BIN_X)
        mu = (cnt * bx).sum() / cnt.sum()
        sd = math.sqrt((cnt * (bx - mu) ** 2).sum() / cnt.sum())
        hgt = tl["tops"][-1] - C.BIN_FLOOR_Y
        g = np.exp(-(bx - mu) ** 2 / (2 * sd * sd))
        amp = float((hgt * g).sum() / (g * g).sum())
        xs = np.linspace(-S.HALF + C.WALL_T, S.HALF - C.WALL_T, 160)
        ys = C.BIN_FLOOR_Y + 0.6 + amp * np.exp(-(xs - mu) ** 2 / (2 * sd * sd))
        self.curve = [self.px((x, y, C.PEG_DEPTH + 0.3)) for x, y in zip(xs, ys)]

    def px(self, p):
        x, y, _ = S.project(p)
        return x, y

    def heat(self, img, t):
        out = img.astype(np.float32) / 255.0
        b = self.blob
        n = b.shape[0] // 2
        H, W = out.shape[:2]
        for p, (x, y) in enumerate(self.peg_px):
            c = np.searchsorted(self.peg_t[p], t, side="right")
            if c == 0:
                continue
            a = C.HEAT_MAX * math.sqrt(c / self.peg_norm[p])
            xi, yi = int(round(x)), int(round(y))
            x0, y0 = max(0, xi - n), max(0, yi - n)
            x1, y1 = min(W, xi + n + 1), min(H, yi + n + 1)
            if x1 <= x0 or y1 <= y0:
                continue
            out[y0:y1, x0:x1] += b[y0 - yi + n:y1 - yi + n, x0 - xi + n:x1 - xi + n, None] * self.heat_col * a
        return np.clip(out * 255.0, 0, 255).astype(np.uint8)

    def render(self, f, title=True, watermark=True):
        img = self.comp.render(f, title=False, watermark=False)
        t = f / C.FPS
        img = self.heat(img, t)
        im = Image.fromarray(img).convert("RGBA")
        lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
        dr = ImageDraw.Draw(lay)
        fade = 1.0 - min(1.0, max(0.0, (t - C.T_FLOOD - 0.6) / 1.6))
        if fade > 0 and t > C.T_FIRST:
            n = int(min(len(self.trail) - 1, (min(t, self.t_trail_end) - 0.04) * C.FPS))
            pts = [self.trail[i] for i in range(n) if self.trail_vis[i]]
            if len(pts) > 1:
                w = 10 * self.k
                dr.line(pts, fill=(*C.TRAIL_SRGB, int(70 * fade)), width=int(w * 2.4), joint="curve")
                dr.line(pts, fill=(*C.TRAIL_SRGB, int(235 * fade)), width=int(w), joint="curve")
        tc = self.tl["t_curve"]
        if t >= tc:
            u = min(1.0, (t - tc) / C.CURVE_SWEEP)
            u = u * u * (3 - 2 * u)
            n = max(2, int(len(self.curve) * u))
            pts = self.curve[:n]
            pulse = 1.0 + 0.25 * math.sin(max(0.0, t - tc - C.CURVE_SWEEP) * 4.0)
            w = 12 * self.k
            dr.line(pts, fill=(*C.CURVE_SRGB, int(min(255, 80 * pulse))), width=int(w * 3.2), joint="curve")
            dr.line(pts, fill=(*C.CURVE_SRGB, 255), width=int(w), joint="curve")
            dr.line(pts, fill=(255, 250, 225, 230), width=max(2, int(w * 0.35)), joint="curve")
        return np.asarray(Image.alpha_composite(im, lay).convert("RGB"))


def make_frames(tl, hud=True):
    CO.configure(S)
    glows = []
    peg_glow = np.clip(S.PEG_GLOW_LIN * 1.6, 0, None)
    for p in range(len(S.PEGS)):
        h = tl["hits"][tl["hits"][:, 2] == p]
        evs = [(float(t), float(min(1.0, sp / 14.0) * 0.9 + 0.1), 0.22) for t, _, _, _, sp, _ in h]
        glows.append(dict(oid=S.OID_PEG0 + p, col=peg_glow, events=evs))
    comp = CO.Compositor(GPREFIX, tl["pos"], tl["vis"], tl["colors"], glows, titles=[], watermark=None)
    return Frames(tl, comp, hud)


def pick_thumb_frame(tl):
    """The end: every pile in, the bell curve drawn over them."""
    return tl["n_frames"] - 1


def main():
    os.makedirs(C.BUILD, exist_ok=True)
    tl = timeline()
    if args.worker:                        # the main process has rendered the static set already
        fr = make_frames(tl)
        sys.exit(CO.render_video(fr, int(args.worker[0]), int(args.worker[1]), args.worker[2], C.CRF))
    log(f"timeline: {tl['n_frames']} frames ({tl['n_frames'] / C.FPS:.2f} s), final counts {tl['final']}, "
        f"winner bin {tl['winner'] + 1}, last landing {tl['t_last']:.2f} s, lead changes {len(tl['leads'])}")
    static_render()
    if args.stills:
        fr = make_frames(tl)
        for fs in args.stills.split(","):
            p = os.path.join(C.BUILD, f"still_{int(fs):04d}.png")
            Image.fromarray(fr.render(int(fs))).save(p)
            log(p)
        return
    if args.thumb_only:
        thumbnail(tl)
        return
    import audio
    wav = os.path.join(C.BUILD, "soundtrack.wav")
    audio.build(tl, wav)
    parts = P.run_workers([sys.executable, __file__] + (["--max-frames", str(args.max_frames)] if args.max_frames
                                                          else []), tl["n_frames"], C.WORKERS, C.BUILD,
                          P.frame_costs(tl["pos"], tl["vis"]))
    out = os.path.join(C.BUILD, C.FILE + ".mp4")
    P.mux(parts, wav, out)
    log(f"video -> {out}")
    if not args.no_thumb:
        thumbnail(tl)


def thumbnail(tl):
    fr = make_frames(tl, hud=False)
    f = args.thumb_frame if args.thumb_frame is not None else pick_thumb_frame(tl)
    out = os.path.join(C.BUILD, "thumbnail.png")
    Image.fromarray(fr.render(f)).save(out)
    log(f"thumbnail (frame {f}) -> {out}")


if __name__ == "__main__":
    main()
