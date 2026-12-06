#!/usr/bin/env python3
"""Marble Red Light, Green Light: the static set is path-traced once and the marbles are composited per frame. The
traffic light's lamps glow, the frame's edges blush red while the light is red, a caught marble flashes red, and
the winner gets the crown and confetti. Jingle Bells plays only while the light is green. No words on screen.

  python3 make_video.py            -> build/<res>/Marble_Red_Light_Green_Light.mp4 + thumbnail.png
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

BUILD = os.environ.get("BUILD_DIR", os.path.join(HERE, "build", *([S.EPISODE] if (S.EP2 or S.EP3) else []),
                                                   f"{S.W}x{S.H}"))
WORKERS = int(os.environ.get("WORKERS", "2"))
CRF = int(os.environ.get("CRF", "17"))
SAMPLES = tuple(int(v) for v in os.environ.get("SAMPLES", "36,49").split(","))
GPREFIX = os.path.join(BUILD, "g")
SCENE_TXT = os.path.join(BUILD, "scene.txt")
MESH = os.path.join(BUILD, "mesh.bin")
FILE = ("Marble_Red_Light_Green_Light_3" if S.EP3 else "Marble_Red_Light_Green_Light_2" if S.EP2
        else "Marble_Red_Light_Green_Light")
log = P.log
_CROWN = []
RED_LIN = (1.0, 0.07, 0.05)
GREEN_LIN = (0.10, 1.0, 0.30)
YELLOW_LIN = (1.0, 0.62, 0.04)
EP3_BPM = 168.0             # Camptown Races on green; on yellow it plays at half speed (slow motion)
EP3_YELLOW_RATE = 0.5


def static_render():
    os.makedirs(BUILD, exist_ok=True)
    S.build_mesh().write(MESH)
    S.write_scene(SCENE_TXT, os.path.basename(MESH), 2 * S.W, 2 * S.H, *SAMPLES)
    binary = tracers.build("meshtrace", BUILD)
    log("static set: path tracing (cached after the first run)...")
    tracers.render_static(binary, SCENE_TXT, GPREFIX, GPREFIX + ".log", deps=[MESH])
    return binary


def env_table(binary):
    """Lighting for every marble position, on a 0.2-radius grid along each lane (the marbles only move along z)."""
    m = np.load(os.path.join(BUILD, "marbles.npz"))
    pos = m["pos"]
    nf, nm = pos.shape[:2]
    zq = np.round(pos[..., 2] / 0.2).astype(np.int64)
    keys, pts = {}, []
    idx = np.zeros((nf, nm), np.int64)
    for f in range(nf):
        for j in range(nm):
            k = (j, int(zq[f, j]))
            if k not in keys:
                keys[k] = len(pts)
                pts.append([pos[f, j, 0], pos[f, j, 1], zq[f, j] * 0.2])
            idx[f, j] = keys[k]
    log(f"marble lighting: {len(pts)} positions...")
    res = tracers.env_query(binary, SCENE_TXT, np.array(pts, np.float32), BUILD)
    np.savez_compressed(os.path.join(BUILD, "env.npz"), env=res[idx].astype(np.float32))


def melody():
    """Jingle Bells (public domain), the chorus, as (time from its start, midi, kind), and its length."""
    sys.path.insert(0, os.path.join(S.PROPS, "ball-sims", "marble-song-battle"))
    import music as SB
    jb = SB.jingle_bells()
    spb = 60.0 / 168.0
    notes = [(b * spb, p + 12, "lead") for b, p, d, hit in jb["notes"] if b < 32]
    for b, d, ch, bass in jb["chords"]:
        if b < 32:
            notes.append((b * spb, bass + 12, "bass"))
            notes.append(((b + 2) * spb, bass + 19, "bass"))
            for q in ch:
                notes.append(((b + 1) * spb, q + 12, "inner"))
                notes.append(((b + 3) * spb, q + 12, "inner"))
    return sorted(notes), 32 * spb


def mountain_king():
    """In the Hall of the Mountain King (Grieg, 1875, public domain): the theme's first four bars, played twice, in
    A minor, as [(eighth-note index, midi, kind)] over a 64-eighth loop, with a pizzicato bass and off-beat chords."""
    bar1 = [(0, 69), (1, 71), (2, 72), (3, 74), (4, 76), (5, 72), (6, 76)]
    bar2 = [(0, 75), (1, 71), (2, 75), (4, 74), (5, 70), (6, 74)]
    bar3 = [(0, 69), (1, 71), (2, 72), (3, 74), (4, 76), (5, 72), (6, 76), (7, 81)]
    bar4 = [(0, 79), (1, 76), (2, 72), (3, 76), (4, 79)]
    bass = [(45, 52, 45, 52), (47, 54, 46, 53), (45, 52, 45, 52), (48, 55, 48, 55)]
    chords = [((60, 64), (60, 64)), ((63, 66), (62, 65)), ((60, 64), (60, 64)), ((64, 67), (64, 67))]
    notes = []
    for rep in range(2):
        for b, bar in enumerate((bar1, bar2, bar3, bar4)):
            e0 = (rep * 4 + b) * 8
            notes += [(e0 + e, p, "lead") for e, p in bar]
            notes += [(e0 + 2 * q, p, "bass") for q, p in enumerate(bass[b])]
            notes += [(e0 + 2 + 4 * h, p, "inner") for h in range(2) for p in chords[b][h]]
    return sorted(notes), 64


def camptown():
    """Camptown Races (Stephen Foster, 1850, public domain), verse and chorus in C, as [(beat, midi, kind)] over a
    64-beat loop (one beat = a quarter note), with an oom-pah bass and off-beat chords."""
    G4, C5, D5, E5, F5, G5, A5, C6 = 67, 72, 74, 76, 77, 79, 81, 84
    mel = [(0, G5), (1, G5), (2, E5), (3, G5), (4, A5), (5, G5), (6, E5),          # Camp-town la-dies sing this song,
           (8, E5), (9, D5), (12, E5), (13, D5),                                     # doo-dah! doo-dah!
           (16, G5), (17, G5), (18, E5), (19, G5), (20, A5), (21, G5), (22, E5),   # Camp-town race-track five miles long,
           (24, D5), (26, E5), (27, D5), (28, C5),                                   # oh, doo-dah day!
           (32, C5), (33.5, C5), (34, E5), (35, G5), (36, C6),                      # Goin' to run all night!
           (40, A5), (41.5, A5), (42, C6), (43, A5), (44, G5),                      # Goin' to run all day!
           (48, G5), (49, G5), (50, E5), (51, E5), (52, G5), (53, G5), (54, E5),   # I'll bet my mon-ey on the bob-tail nag,
           (56, D5), (57, D5), (58, E5), (59, D5), (60, C5)]                         # some-bod-y bet on the bay.
    bars = ["C", "C", "CG", "CG", "C", "C", "G", "C", "C", "C", "F", "C", "C", "C", "G", "C"]
    root = {"C": 48, "F": 41, "G": 43}
    tones = {"C": (64, 67, 72), "F": (65, 69, 72), "G": (62, 67, 71)}
    notes = [(b, p, "lead") for b, p in mel]
    for k, bar in enumerate(bars):
        for h in range(2):
            ch = bar[h] if len(bar) == 2 else bar
            b0 = 4 * k + 2 * h
            notes.append((b0, root[ch], "bass"))
            notes += [(b0 + 1, q, "inner") for q in tones[ch][:2]]
    return sorted(notes), 64


def music_clock(windows):
    """windows: [(t0, t1, rate)] in time order. Returns a function from song position (beats) to absolute time, so
    the song picks up where it stopped and plays at `rate` x speed inside each window (None outside them)."""
    spb = 60.0 / EP3_BPM
    segs, pos = [], 0.0
    for a, b, rate in windows:
        segs.append((a, b, pos, rate))
        pos += (b - a) / spb * rate
    def at(p):
        for a, b, p0, rate in segs:
            t = a + (p - p0) * spb / rate
            if a - 1e-6 <= t < b:
                return t
        return None
    return at, pos


def sound(tl, out_wav):
    B.reset_rng()
    rng = np.random.default_rng(21)
    total = tl["n_frames"] / tl["fps"]
    sr = B.SR
    mus = np.zeros((2, int((total + 3) * sr)))
    fx = np.zeros_like(mus)
    cache = {}

    def bell(p, kind):
        if (p, kind) not in cache:
            cache[(p, kind)] = B.bell(B.mtof(p), kind=kind)
        return cache[(p, kind)]

    gate = np.zeros(mus.shape[1])
    gains = {"lead": 0.30, "inner": 0.09, "bass": 0.17}
    if S.EP3:
        # Camptown Races on green, at half speed on yellow (it slows down with the marbles), silent on red
        mel, L = camptown()
        wins = sorted([(a, b, 1.0) for a, b in tl["greens"]] + [(a, b, EP3_YELLOW_RATE) for a, b in tl["yellows"]])
        at, total_pos = music_clock(wins)
        for rep in range(int(total_pos // L) + 2):
            for bt, p, kind in mel:
                tabs = at(rep * L + bt)
                if tabs is not None:
                    B.add(mus, bell(p, kind), tabs, gains[kind], 0.0 if kind == "bass" else rng.uniform(-0.3, 0.3))
        for a, b, _ in wins:
            i0, i1 = int(a * sr), int(b * sr)
            gate[i0:i1] = 1.0
        for a, b, _ in wins:
            i1 = int(b * sr)
            if gate[min(i1, len(gate) - 1)] == 0:
                nf = int(0.06 * sr)
                gate[i1:i1 + nf] = np.linspace(1, 0, min(nf, len(gate) - i1))
    elif S.EP2:
        # the Mountain King picks up where it stopped, a little faster every green
        mel, L = mountain_king()
        pos = 0.0                                   # in eighth notes
        for (a, b), bpm in zip(tl["greens"], tl["bpm"]):
            e = 30.0 / bpm
            for rep in range(3):
                for k, p, kind in mel:
                    tabs = a + (rep * L + k - pos) * e
                    if a - 1e-6 <= tabs < b:
                        B.add(mus, bell(p, kind), tabs, gains[kind], 0.0 if kind == "bass" else rng.uniform(-0.3, 0.3))
            pos = (pos + (b - a) / e) % L
            i0, i1 = int(a * sr), int(b * sr)
            gate[i0:i1] = 1.0
            nf = int(0.06 * sr)
            gate[i1:i1 + nf] = np.linspace(1, 0, min(nf, len(gate) - i1))
    else:
        mel, L = melody()
        pos = 0.0
        for a, b in tl["greens"]:
            for rep in range(3):
                for tt, p, kind in mel:
                    tabs = a + rep * L + tt - pos
                    if a - 1e-6 <= tabs < b:
                        B.add(mus, bell(p, kind), tabs, gains[kind], 0.0 if kind == "bass" else rng.uniform(-0.3, 0.3))
            pos = (pos + (b - a)) % L
            i0, i1 = int(a * sr), int(b * sr)
            gate[i0:i1] = 1.0
            nf = int(0.06 * sr)
            gate[i1:i1 + nf] = np.linspace(1, 0, min(nf, len(gate) - i1))
    mus *= gate[None]
    # ready: beeps while the light is red at the start, like a race start (episode 2: one per gantry lamp)
    for j, t in enumerate(lamp_times() if S.EP2 else (0.25, 0.65, 1.05)):
        n = int(0.16 * sr)
        tt = np.arange(n) / sr
        y = np.sin(2 * np.pi * 660 * tt) * np.minimum(1, tt / 0.005) * np.exp(-tt * 14)
        B.add(fx, y, t, 0.30, 0.0)
    if S.EP2:
        n = int(0.32 * sr)
        tt = np.arange(n) / sr
        y = np.sin(2 * np.pi * 1320 * tt) * np.minimum(1, tt / 0.005) * np.exp(-tt * 7)
        B.add(fx, y, tl["go"][0], 0.30, 0.0)
    # green: a bright "go" chime; red: the music cuts with a dropping blip and a low bell
    for t in tl["go"]:
        for j, p in enumerate((84, 91)):
            B.add(fx, bell(p, "spark"), t + 0.04 * j, 0.16, 0.0)
    for t in tl.get("slows", []):
        n = int(0.55 * sr)
        tt = np.arange(n) / sr
        f = 520 * np.exp(-tt * 2.2) + 140
        y = np.sin(2 * np.pi * np.cumsum(f) / sr) * np.sin(np.pi * np.minimum(1, tt / 0.55)) * 0.45
        B.add(fx, y, t, 0.35, 0.0)
        for j, p in enumerate((79, 76)):
            B.add(fx, bell(p, "inner"), t + 0.05 + 0.09 * j, 0.14, 0.0)
    for t in tl["stops"]:
        n = int(0.34 * sr)
        tt = np.arange(n) / sr
        f = 620 * np.exp(-tt * 8) + 70
        y = np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-tt * 8) * 0.5
        B.add(fx, y, t, 0.55, 0.0)
        B.add(fx, bell(43, "bass"), t + 0.02, 0.20, 0.0)
    # quiet clock ticks while everyone holds still
    for a, b in (tl["reds"][1:] if S.EP2 else tl["reds"]):      # episode 2's countdown has its own beeps
        k = 0
        while a + 0.45 + 0.5 * k < b - 0.15:
            t = a + 0.45 + 0.5 * k
            n = int(0.05 * sr)
            tt = np.arange(n) / sr
            y = np.sin(2 * np.pi * (1900 if k % 2 == 0 else 1500) * tt) * np.exp(-tt * 90)
            B.add(fx, y, t, 0.10, 0.0)
            k += 1
    # caught: a buzzer, a whoosh back to the start, a thud on the pad
    for tc, i in tl["caught"]:
        n = int(0.6 * sr)
        tt = np.arange(n) / sr
        sq = np.sign(np.sin(2 * np.pi * 98 * tt)) + 0.6 * np.sign(np.sin(2 * np.pi * 104 * tt))
        env = np.minimum(1, tt / 0.01) * np.exp(-tt * 3.2)
        y = sq * env
        k = np.exp(-2 * np.pi * 1800 / sr)
        for j in range(1, n):
            y[j] = (1 - k) * y[j] + k * y[j - 1]
        B.add(fx, y, tc, 0.22, float(np.clip(S.lane_x(i) / 12, -0.6, 0.6)))
    for t0, t1, i, s0 in tl["resets"]:
        n = int((t1 - t0) * sr)
        tt = np.arange(n) / sr
        u = tt / max(1e-6, t1 - t0)
        f = 900 * (1 - u) + 180
        y = np.sin(2 * np.pi * np.cumsum(f) / sr) * np.sin(np.pi * u) * 0.35
        B.add(fx, y, t0, 0.30, float(np.clip(S.lane_x(i) / 12, -0.6, 0.6)))
        yb, g = B.impact_sound("ball", 8.0, rng)
        B.add(fx, yb, t1 - 0.02, 0.45, float(np.clip(S.lane_x(i) / 12, -0.6, 0.6)))
    # the win: a run up, a chord, a sparkle
    tw = tl["t_win"]
    for j, p in enumerate([67, 71, 74, 79, 83, 86, 91]):
        B.add(fx, bell(p, "lead"), tw + 0.06 * j, 0.20, -0.45 + j * 0.15)
    for p in (55, 59, 62, 67, 71):
        B.add(fx, bell(p, "inner"), tw + 0.5, 0.16, 0.0)
    B.add(fx, bell(43, "bass"), tw + 0.5, 0.22, 0.0)
    for j, p in enumerate([91, 95, 98, 103]):
        B.add(fx, bell(p, "spark"), tw + 0.9 + 0.08 * j, 0.08, -0.4 + j * 0.25)
    # felt rumble that follows the rolling
    m = np.load(os.path.join(BUILD, "marbles.npz"))
    pz = m["pos"][..., 2]
    sp = np.abs(np.gradient(pz, axis=0)) * tl["fps"]
    pan = np.array([S.lane_x(i) for i in range(pz.shape[1])]) / 12
    lw = (np.clip(sp / 8, 0, 1.5) * (1 - pan) / 2).sum(1)
    rw = (np.clip(sp / 8, 0, 1.5) * (1 + pan) / 2).sum(1)
    ns = mus.shape[1]
    noise = rng.standard_normal(ns)
    k = np.exp(-2 * np.pi * 700 / sr)
    from scipy.signal import lfilter
    noise = lfilter([1 - k], [1, -k], noise)
    noise = lfilter([1 - k], [1, -k], noise)
    ts = np.arange(ns) / sr
    tf = (np.arange(len(lw)) + 0.5) / tl["fps"]
    fx[0] += 0.3 * noise * np.interp(ts, tf, lw, right=0)
    fx[1] += 0.3 * noise * np.interp(ts, tf, rw, right=0)
    B.write_wav(out_wav, B.master(mus + fx, total))


def lamp_times():
    """Episode 2: the gantry's lamps light red one by one before the first green."""
    return [0.45 + 0.5 * k for k in range(S.N_LAMPS)]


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


def windows_level(t, wins, rise=0.08, fall=0.12):
    lv = 0.0
    for a, b in wins:
        if a - 1e-6 <= t < b:
            lv = max(lv, min(1.0, (t - a) / rise))
        elif b <= t < b + fall:
            lv = max(lv, 1 - (t - b) / fall)
    return lv


class Frames:
    def __init__(self, tl, comp, pos):
        self.tl, self.comp, self.pos = tl, comp, pos
        rng = np.random.default_rng(9)
        n = 150
        self.conf = dict(x=rng.uniform(0, S.W, n), y0=rng.uniform(-0.6, -0.02, n) * S.H,
                         vy=rng.uniform(0.35, 0.6, n) * S.H, vx=rng.uniform(-60, 60, n), rot=rng.uniform(0, 6.3, n),
                         vr=rng.uniform(-7, 7, n),
                         col=[tuple(tl["colors"][i]) for i in rng.integers(0, len(tl["colors"]), n)],
                         w=rng.uniform(10, 18, n))
        yy, xx = np.mgrid[0:S.H, 0:S.W]
        dx = (xx + 0.5) / S.W - 0.5
        dy = (yy + 0.5) / S.H - 0.5
        r = np.sqrt((dx / 0.5) ** 2 + (dy / 0.5) ** 2)
        self.edge = np.clip((r - 0.62) / 0.55, 0, 1) ** 1.6
        self.edge = self.edge.astype(np.float32)[..., None]

    def marble_px(self, f, i):
        c = self.pos[f, i]
        x0, y0, _ = S.project(c)
        x1, _, _ = S.project(c + np.array([S.R, 0, 0]))
        return x0, y0, abs(x1 - x0)

    def render(self, f, title=True, watermark=True):
        img = self.comp.render(f, title=False, watermark=False)
        t = f / S.FPS
        tl = self.tl
        red = windows_level(t, tl["reds"][1:] if S.EP2 else tl["reds"])
        out = img.astype(np.float32)
        if red > 0.01:
            a = self.edge * (0.30 * red)
            out = out * (1 - a) + np.array([235, 30, 36], np.float32) * a
        yel = windows_level(t, tl.get("yellows", []))
        if yel > 0.01:
            a = self.edge * (0.24 * yel)
            out = out * (1 - a) + np.array([255, 190, 30], np.float32) * a
        if t >= tl["t_win"]:
            g = min(1.0, (t - tl["t_win"]) / 0.3)
            a = self.edge * (0.16 * g)
            out = out * (1 - a) + np.array([255, 214, 90], np.float32) * a
        im = Image.fromarray(np.clip(out + 0.5, 0, 255).astype(np.uint8)).convert("RGBA")
        lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
        dr = ImageDraw.Draw(lay)
        for tc, i in tl["caught"]:
            dt = t - tc
            if 0 <= dt < 0.75:
                x, y, pr = self.marble_px(f, i)
                u = dt / 0.75
                for grow, wid in ((1.0, 7.0), (0.55, 4.5)):
                    rad = pr * (1.2 + 2.2 * grow * (1 - (1 - u) ** 2))
                    al = int(240 * (1 - u) ** 1.2)
                    dr.ellipse([x - rad, y - rad, x + rad, y + rad], outline=(255, 50, 50, al),
                               width=max(2, int(wid * (1 - 0.5 * u))))
                blink = 0.5 + 0.5 * math.cos(dt * 2 * math.pi * 4.0)
                al = int(170 * blink * (1 - u))
                dr.ellipse([x - pr * 1.02, y - pr * 1.02, x + pr * 1.02, y + pr * 1.02], fill=(255, 40, 40, al))
        tw = tl["t_win"]
        if t >= tw:
            dt = t - tw
            x0, y0, pr = self.marble_px(f, tl["winner"])
            if dt < 0.8:
                u = dt / 0.8
                for grow, wid in ((1.0, 8.0), (0.6, 5.0)):
                    rad = pr * (1.2 + 2.6 * grow * (1 - (1 - u) ** 2))
                    al = int(240 * (1 - u) ** 1.2)
                    dr.ellipse([x0 - rad, y0 - rad, x0 + rad, y0 + rad], outline=(255, 222, 110, al),
                               width=max(2, int(wid * (1 - 0.5 * u))))
            sc = 1.0 if dt > 0.35 else max(0.01, 1 - (1 - dt / 0.35) ** 3) * 1.1
            spr = crown_sprite()
            w = 5.2 * pr * sc
            h = w * spr.height / spr.width
            spr = spr.resize((max(2, int(w)), max(2, int(h))), Image.LANCZOS)
            cy = y0 - pr * (2.15 + 0.15 * math.sin(dt * 5.0))
            lay.alpha_composite(spr, (int(x0 - spr.width / 2), max(0, int(cy - spr.height / 2))))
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
        im = Image.alpha_composite(im, lay)
        return np.asarray(im.convert("RGB"))


def compositor():
    C.configure(S)
    tl = json.load(open(os.path.join(BUILD, "timeline.json")))
    m = np.load(os.path.join(BUILD, "marbles.npz"))
    envtab = np.load(os.path.join(BUILD, "env.npz"))["env"]
    end = tl["n_frames"] / S.FPS + 1
    greens = [tuple(g) for g in tl["greens"][:-1]] + [(tl["greens"][-1][0], end + 0.2)]   # green stays on after the win
    if S.EP2:
        # five lamps: red one by one in the countdown, then all red or all green; the rails glow with them
        reds = [tuple(r) for r in tl["reds"][1:]]
        glows = []
        for k, tk in enumerate(lamp_times()):
            glows.append(dict(oid=S.OID_LAMP0 + k, col=RED_LIN, events=[(a, 0.6, 0.25) for a in [tk] + [r[0] for r in reds]],
                              hold=[(tk, tl["go"][0] - 0.15)] + [(a, b - 0.15) for a, b in reds]))
            glows.append(dict(oid=S.OID_LAMP0 + k, col=GREEN_LIN, events=[(a, 0.6, 0.25) for a, b in greens],
                              hold=[(a, b - 0.15) for a, b in greens]))
        glows.append(dict(oid=S.OID_RAIL, col=tuple(0.30 * c for c in RED_LIN), events=[],
                          hold=[(a, b - 0.15) for a, b in reds]))
        glows.append(dict(oid=S.OID_RAIL, col=tuple(0.26 * c for c in GREEN_LIN), events=[],
                          hold=[(a, b - 0.15) for a, b in greens]))
        glows.append(dict(oid=S.OID_FINW, col=(1.0, 0.85, 0.45), events=[(tl["t_win"], 1.0, 0.6)], hold=[]))
    else:
        # a lamp starts fading 0.15 s before the other one comes on, so they never look lit together
        glows = [dict(oid=S.OID_RED, col=RED_LIN, events=[(a, 0.6, 0.25) for a, b in tl["reds"]],
                      hold=[(a, b - 0.15) for a, b in tl["reds"]]),
                 dict(oid=S.OID_GREEN, col=GREEN_LIN, events=[(a, 0.6, 0.25) for a, b in greens],
                      hold=[(a, b - 0.15) for a, b in greens]),
                 dict(oid=S.OID_FINW, col=(1.0, 0.85, 0.45), events=[(tl["t_win"], 1.0, 0.6)], hold=[]),
                 ]
        if S.EP3:
            glows.append(dict(oid=S.OID_YELLOW, col=YELLOW_LIN, events=[(a, 0.6, 0.25) for a, b in tl["yellows"]],
                              hold=[(a, b - 0.15) for a, b in tl["yellows"]]))
    for k in range(len(S.TEAM)):
        col = S.srgb2lin(S.TEAM[k][1])
        ev = [(t1, 0.9, 0.5) for t0, t1, i, s0 in tl["resets"] if i == k]
        glows.append(dict(oid=S.OID_PAD0 + k, col=tuple(0.6 * c for c in col), events=ev, hold=[]))

    def env_fn(f, mi, c):
        e = envtab[f, mi]
        return float(e[0]), e[1:19].reshape(6, 3).astype(np.float64), float(e[19]), float(e[20])

    comp = C.Compositor(GPREFIX, m["pos"], m["vis"], tl["colors"], glows, titles=[], watermark=None,
                        env_fn=env_fn, hold_level=1.0)
    return Frames(tl, comp, m["pos"]), tl


def main():
    os.makedirs(BUILD, exist_ok=True)
    if args.worker:
        fr, _ = compositor()
        sys.exit(C.render_video(fr, int(args.worker[0]), int(args.worker[1]), args.worker[2], CRF))
    if args.remux:
        tl = json.load(open(os.path.join(BUILD, "timeline.json")))
        wav = os.path.join(BUILD, "music.wav")
        sound(tl, wav)
        parts = [os.path.join(BUILD, f"part{k}.mp4") for k in range(1, WORKERS + 1)]
        P.mux(parts, wav, os.path.join(BUILD, FILE + ".mp4"))
        log("remuxed")
        return
    binary = static_render()
    tl, pos, vis = timeline.build(BUILD)
    log(f"timeline: {tl['n_frames']} frames ({tl['n_frames'] / S.FPS:.2f} s), winner {tl['names'][tl['winner']]}")
    env_table(binary)
    wav = os.path.join(BUILD, "music.wav")
    sound(tl, wav)
    if args.stills:
        fr, _ = compositor()
        for fs in [s for s in args.stills.split(",") if s]:
            p = os.path.join(BUILD, f"still_{int(fs):04d}.png")
            Image.fromarray(fr.render(int(fs))).save(p)
            log(p)
        return
    parts = P.run_workers([sys.executable, __file__], tl["n_frames"], WORKERS, BUILD, P.frame_costs(pos, vis))
    out = os.path.join(BUILD, FILE + ".mp4")
    P.mux(parts, wav, out)
    log(f"video -> {out}")
    if not args.no_thumb:
        fr, _ = compositor()
        thumb_name = "BLUE" if S.EP3 else "YELLOW" if S.EP2 else "RED"   # the catch nearest the finish
        caught_at = [tc for tc, i in tl["caught"] if tl["names"][i] == thumb_name]
        f = args.thumb_frame if args.thumb_frame is not None else int((caught_at[0] + 0.12) * S.FPS)
        Image.fromarray(fr.render(f)).save(os.path.join(BUILD, "thumbnail.png"))
        log(f"thumbnail frame {f}")


if __name__ == "__main__":
    main()
