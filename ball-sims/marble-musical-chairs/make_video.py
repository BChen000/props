#!/usr/bin/env python3
"""Marble Musical Chairs: static set path-traced once, marbles composited per frame, crown and confetti for the
winner, and a soundtrack where the music stopping is the cue. No words on screen.

  python3 make_video.py            -> build/<res>/Marble_Musical_Chairs.mp4 + thumbnail.png
  python3 make_video.py --stills 100,300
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
args = ap.parse_args()

import numpy as np
from PIL import Image, ImageDraw

import scene as S
import timeline
import tracers
import compositor as C
import pipeline as P
import bells as B

BUILD = os.environ.get("BUILD_DIR", os.path.join(HERE, "build", f"{S.W}x{S.H}"))
WORKERS = int(os.environ.get("WORKERS", "2"))
CRF = int(os.environ.get("CRF", "17"))
SAMPLES = tuple(int(v) for v in os.environ.get("SAMPLES", "49,64").split(","))
GPREFIX = os.path.join(BUILD, "g")
SCENE_TXT = os.path.join(BUILD, "scene.txt")
MESH = os.path.join(BUILD, "mesh.bin")
log = P.log
_CROWN = []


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
    nf, nm = vis.shape
    keys, pts = {}, []
    idx = np.full((nf, nm), -1, np.int64)
    for f in range(nf):
        for j in range(nm):
            k = tuple(np.round(pos[f, j], 3))
            if k not in keys:
                keys[k] = len(pts)
                pts.append(pos[f, j])
            idx[f, j] = keys[k]
    log(f"marble lighting: {len(pts)} positions...")
    res = tracers.env_query(binary, SCENE_TXT, np.array(pts, np.float32), BUILD)
    env = res[idx]
    np.savez_compressed(os.path.join(BUILD, "env.npz"), env=env.astype(np.float32))


def melody():
    """Turkish March (Mozart, Rondo alla Turca), the opening phrase, as (time from its start, midi, kind)."""
    sys.path.insert(0, os.path.join(S.PROPS, "ball-sims", "marble-song-battle"))
    import music as SB
    tm = SB.turkish_march()
    spb = 60.0 / tm["bpm"]
    notes = [(b * spb, p, "lead") for b, p, d, hit in tm["notes"] if b < 32]
    for b, d, ch, bass in tm["chords"]:
        if b < 32:
            notes.append((b * spb, bass + 12, "bass"))
    return sorted(notes), 32 * spb


def sound(tl, out_wav):
    B.reset_rng()
    rng = np.random.default_rng(12)
    total = tl["n_frames"] / tl["fps"]
    sr = B.SR
    mus = np.zeros((2, int((total + 3) * sr)))
    fx = np.zeros_like(mus)
    cache = {}

    def bell(p, kind):
        if (p, kind) not in cache:
            cache[(p, kind)] = B.bell(B.mtof(p), kind=kind)
        return cache[(p, kind)]

    mel, L = melody()
    gate = np.zeros(mus.shape[1])
    pos = 0.0
    beats = []
    for a, b in tl["plays"]:
        for rep in range(4):
            for tt, p, kind in mel:
                tabs = a + rep * L + tt - pos
                if a - 1e-6 <= tabs < b:
                    g = 0.30 if kind == "lead" else 0.20
                    B.add(mus, bell(p, kind), tabs, g, 0.0 if kind == "bass" else rng.uniform(-0.25, 0.25))
                    if kind == "lead":
                        beats.append(tabs)
        pos = (pos + (b - a)) % L
        i0, i1 = int(a * sr), int(b * sr)
        gate[i0:i1] = 1.0
        nf = int(0.05 * sr)
        gate[i1:i1 + nf] = np.linspace(1, 0, min(nf, len(gate) - i1))
    mus *= gate[None]
    for t in tl["stops"]:
        n = int(0.32 * sr)
        tt = np.arange(n) / sr
        f = 520 * np.exp(-tt * 9) + 60
        y = np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-tt * 9) * 0.5
        B.add(fx, y, t, 0.5, 0.0)
    for t, k, i in tl["lands"]:
        y, g = B.impact_sound("ball", 7.0, rng)
        B.add(fx, y, t, 0.5, 0.0)
        B.add(fx, bell(84, "inner"), t, 0.10, 0.0)
    for t, i in tl["bounces"]:
        y, g = B.impact_sound("ball", 9.0, rng)
        B.add(fx, y, t, 0.6, 0.0)
        for j, p in enumerate([67, 64, 60]):
            B.add(fx, bell(p, "inner"), t + 0.14 + 0.13 * j, 0.16, 0.0)
    for t, i, x in tl["benches"]:
        y, g = B.impact_sound("floor", 10.0, rng)
        B.add(fx, y, t, g, float(np.clip(x / 12, -0.7, 0.7)))
    for t, k in tl["removes"]:
        B.add(fx, bell(48, "bass"), t, 0.16, 0.0)
    tw = tl["t_win"]
    for j, p in enumerate([72, 76, 79, 84, 88, 91, 96]):
        B.add(fx, bell(p, "spark"), tw + 0.05 + 0.07 * j, 0.10, -0.5 + j / 6)
    for p in (60, 64, 67, 72):
        B.add(fx, bell(p, "inner"), tw + 0.55, 0.14, 0.0)
    B.write_wav(out_wav, B.master(mus + fx, total))
    return beats


def crown_sprite():
    if not _CROWN:
        import skia
        sys.path.append(os.path.join(S.PROPS, "ball-sims", "crown-icon"))
        from crown_icon import draw_crown
        s = 5.0
        w, h = int(112 * s), int(86 * s)
        surf = skia.Surface.MakeRaster(skia.ImageInfo.Make(w, h, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType))
        cv = surf.getCanvas()
        cv.clear(skia.ColorTRANSPARENT)
        draw_crown(cv, w / 2, h / 2 + 4 * s, s=s, glow=1.0)
        a = surf.makeImageSnapshot().toarray().astype(np.float32)
        al = a[..., 3:4]
        a[..., :3] = np.where(al > 0, a[..., :3] * 255.0 / np.maximum(al, 1), 0)
        _CROWN.append(Image.fromarray(np.clip(a + 0.5, 0, 255).astype(np.uint8), "RGBA"))
    return _CROWN[0]


class Frames:
    def __init__(self, tl, comp, pos):
        self.tl, self.comp, self.pos = tl, comp, pos
        rng = np.random.default_rng(9)
        n = 140
        self.conf = dict(x=rng.uniform(0, S.W, n), y0=rng.uniform(-0.6, -0.02, n) * S.H,
                         vy=rng.uniform(0.35, 0.6, n) * S.H, vx=rng.uniform(-60, 60, n), rot=rng.uniform(0, 6.3, n),
                         vr=rng.uniform(-7, 7, n), col=[tuple(tl["colors"][i]) for i in rng.integers(0, 6, n)],
                         w=rng.uniform(10, 18, n))

    def render(self, f, title=True, watermark=True):
        img = self.comp.render(f, title=False, watermark=False)
        t = f / S.FPS
        dt = t - self.tl["t_win"]
        if dt < 0:
            return img
        im = Image.fromarray(img).convert("RGBA")
        c = self.pos[f, self.tl["winner"]]
        x0, y0, _ = S.project(c)
        x1, _, _ = S.project(c + np.array([S.R, 0, 0]))
        pr = abs(x1 - x0)
        s = 1.0 if dt > 0.35 else max(0.01, 1 - (1 - dt / 0.35) ** 3) * 1.1
        spr = crown_sprite()
        w = 8.5 * pr * s
        h = w * spr.height / spr.width
        spr = spr.resize((max(2, int(w)), max(2, int(h))), Image.LANCZOS)
        cy = y0 - pr * (2.6 + 0.2 * math.sin(dt * 5.0))
        im.alpha_composite(spr, (int(x0 - spr.width / 2), int(cy - spr.height / 2)))
        dr = ImageDraw.Draw(im)
        cf = self.conf
        yy = cf["y0"] + cf["vy"] * dt
        xx = cf["x"] + cf["vx"] * dt + 22 * np.sin(dt * 3 + cf["rot"])
        for i in range(len(yy)):
            if -20 < yy[i] < S.H + 20:
                a = cf["rot"][i] + cf["vr"][i] * dt
                wd, ht = cf["w"][i], cf["w"][i] * 0.55 * (0.35 + 0.65 * abs(math.cos(a * 1.3)))
                ca, sa = math.cos(a), math.sin(a)
                pts = [(xx[i] + ca * px - sa * py, yy[i] + sa * px + ca * py) for px, py in
                       ((-wd / 2, -ht / 2), (wd / 2, -ht / 2), (wd / 2, ht / 2), (-wd / 2, ht / 2))]
                dr.polygon(pts, fill=(*cf["col"][i], 255))
        return np.asarray(im.convert("RGB"))


def compositor():
    C.configure(S)
    tl = json.load(open(os.path.join(BUILD, "timeline.json")))
    m = np.load(os.path.join(BUILD, "marbles.npz"))
    envtab = np.load(os.path.join(BUILD, "env.npz"))["env"]
    beats = json.load(open(os.path.join(BUILD, "beats.json")))
    glows = []
    for k in range(S.N_CUPS):
        ev = [(t, 1.0, 0.45) for t, kk, i in tl["lands"] if kk == k]
        ev += [(t, 0.9, 0.6) for t, kk in tl["removes"] if kk == k]
        hold = [tuple(h) for h in tl["cup_hold"][str(k)]]
        glows.append(dict(oid=S.OID_CUP0 + k, col=S.srgb2lin(S.CUP_SRGB), events=ev, hold=hold))
    ev = [(t, 0.75, 0.18) for t in beats] + [(tl["t_win"], 1.0, 1.2)]
    glows.append(dict(oid=S.OID_POST, col=S.srgb2lin((255, 228, 170)), events=ev,
                      hold=[(tl["t_win"] + 0.2, tl["n_frames"] / S.FPS + 1)]))

    def env_fn(f, mi, c):
        e = envtab[f, mi]
        return float(e[0]), e[1:19].reshape(6, 3).astype(np.float64), float(e[19]), float(e[20])

    def spill(k, c):
        if k < S.N_CUPS:
            p = S.cup_pos(k)
            return np.array([p[0], S.TABLE_Y + S.CUP_H, p[2]])
        return np.array([0.0, S.TABLE_Y + S.POST_H + 1.0, 0.0])

    comp = C.Compositor(GPREFIX, m["pos"], m["vis"], tl["colors"], glows, titles=[], watermark=None,
                        env_fn=env_fn, spill_fn=spill, hold_level=0.55)
    return Frames(tl, comp, m["pos"]), tl


def main():
    os.makedirs(BUILD, exist_ok=True)
    if args.worker:
        fr, _ = compositor()
        sys.exit(C.render_video(fr, int(args.worker[0]), int(args.worker[1]), args.worker[2], CRF))
    binary = static_render()
    tl, pos, vis = timeline.build(BUILD)
    log(f"timeline: {tl['n_frames']} frames ({tl['n_frames'] / S.FPS:.2f} s)")
    env_table(binary)
    wav = os.path.join(BUILD, "music.wav")
    beats = sound(tl, wav)
    json.dump(beats, open(os.path.join(BUILD, "beats.json"), "w"))
    if args.stills:
        fr, _ = compositor()
        for fs in [s for s in args.stills.split(",") if s]:
            p = os.path.join(BUILD, f"still_{int(fs):04d}.png")
            Image.fromarray(fr.render(int(fs))).save(p)
            log(p)
        return
    parts = P.run_workers([sys.executable, __file__], tl["n_frames"], WORKERS, BUILD, P.frame_costs(pos, vis))
    out = os.path.join(BUILD, "Marble_Musical_Chairs.mp4")
    P.mux(parts, wav, out)
    log(f"video -> {out}")
    if not args.no_thumb:
        fr, _ = compositor()
        f = args.thumb_frame if args.thumb_frame is not None else int((tl["stops"][0] + 0.45) * S.FPS)
        Image.fromarray(fr.render(f)).save(os.path.join(BUILD, "thumbnail.png"))
        log(f"thumbnail frame {f}")


if __name__ == "__main__":
    main()
