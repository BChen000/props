#!/usr/bin/env python3
"""Solid, Liquid, Gas: the set is path-traced once and the marbles are composited per frame from sim.py's physics.
The heater's coil and the copper floor glow orange while it heats and ice blue while it cools, the back panel warms
up from the bottom, and the thermometer's column follows the marbles' temperature, with its ice-blue and orange
rings flashing as the column passes them. The music's notes come faster as the marbles get hotter; every marble
that hits another, the glass or the floor clicks. No words on screen.

  python3 make_video.py                 -> build/<res>/Marble_States_of_Matter.mp4 + thumbnail.png
  python3 make_video.py --stills 100,340,500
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
FILE = "Marble_States_of_Matter"
GPREFIX = os.path.join(BUILD, "g")
SCENE_TXT = os.path.join(BUILD, "scene.txt")
MESH = os.path.join(BUILD, "mesh.bin")
ENV_STEP = 0.5                 # the marbles' lighting is looked up on a grid this fine inside the tank
HEAT_SRGB = (255, 128, 40)     # the coil, the copper floor and the warm back panel while heating
COOL_SRGB = (110, 196, 255)    # and while cooling
COLUMN_SRGB = (246, 36, 30)    # the thermometer's column
PLATE_LAG = 0.6                # the copper floor warms up and cools down this much slower than the coil (s)
BAND_WARM = 0.16               # how warm the back panel gets: the gas fills it from the bottom up
BAND_NEAR = 0.20               # the warm glow just above the heater
BAND_COOL = 0.13
CLICKS = 6                     # loudest marble clicks kept per frame
NOTE_RATE = (2.2, 7.0)         # music notes per second, cold and hot
CHORDS = [(60, 64, 67), (57, 60, 64), (53, 57, 60), (55, 59, 62)]   # C, Am, F, G, one every CHORD_S
CHORD_S = 2.4
SPARKLES = 5                   # little star glints on the crystal when it has frozen again
# ================================================================= END SETTINGS
log = P.log
lin = S.srgb2lin


def static_render():
    os.makedirs(BUILD, exist_ok=True)
    S.build_mesh().write(MESH)
    S.write_scene(SCENE_TXT, os.path.basename(MESH), 2 * S.W, 2 * S.H, *SAMPLES)
    binary = tracers.build("meshtrace", BUILD)
    log("static set: path tracing (cached after the first run)...")
    tracers.render_static(binary, SCENE_TXT, GPREFIX, GPREFIX + ".log", deps=[MESH])
    return binary


def env_grid(binary):
    """The marbles all move in the plane z = 0, so their lighting is traced once on a grid there."""
    xs = np.arange(-S.HW + 1.0, S.HW - 1.0 + 1e-6, ENV_STEP)
    ys = np.arange(1.0, S.TANK_H - 1.0 + 1e-6, ENV_STEP)
    pts = np.array([(x, S.Y0 + y, 0.0) for y in ys for x in xs], np.float32)
    log(f"marble lighting: {len(pts)} grid points...")
    res = tracers.env_query(binary, SCENE_TXT, pts, BUILD)
    np.savez_compressed(os.path.join(BUILD, "env.npz"), env=res.reshape(len(ys), len(xs), 21).astype(np.float32),
                        x0=xs[0], y0=ys[0], step=ENV_STEP)


# ----------------------------------------------------------------------------------------------------- sound
def blip(f0, f1, dur, rng):
    """A soft water 'bloop': a sine gliding from f0 to f1."""
    sr = B.SR
    n = int(dur * sr)
    t = np.arange(n) / sr
    f = f0 * (f1 / f0) ** (t / dur)
    y = np.sin(2 * np.pi * np.cumsum(f) / sr) * np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 0.7
    return y * np.exp(-t / (dur * 0.6))


def noise_bed(n, lo, hi, rng):
    y = rng.standard_normal(n)
    return sig.lfilter(*sig.butter(2, [lo / (B.SR / 2), hi / (B.SR / 2)], btype="band"), y)


def sound(tl, pos, out_wav):
    B.reset_rng()
    rng = np.random.default_rng(31)
    fps = tl["fps"]
    total = tl["n_frames"] / fps
    sr = B.SR
    buf = np.zeros((2, int((total + 6) * sr)))
    Tq = np.array(tl["T"])
    heat = np.array(tl["heater"])
    tt = np.arange(len(Tq)) / fps
    lvl = np.array([S.level(v) for v in Tq])

    # music: an arpeggio over C, Am, F, G whose notes come faster as the marbles get hotter
    froze = tl["freeze"]
    rate = lambda t: NOTE_RATE[0] + (NOTE_RATE[1] - NOTE_RATE[0]) * float(np.interp(t, tt, lvl)) ** 1.3
    pattern = [0, 1, 2, 3, 2, 1]
    t, ph, k = 0.25, 0.0, 0
    cache = {}

    def bell(m, kind):
        if (m, kind) not in cache:
            cache[(m, kind)] = B.bell(B.mtof(m), kind=kind)
        return cache[(m, kind)]

    while t < froze - 0.05:
        ph += rate(t) * 0.002
        if ph >= 1.0:
            ph -= 1.0
            ch = CHORDS[int(t / CHORD_S) % len(CHORDS)]
            hot = np.interp(t, tt, lvl) > 0.6
            tones = list(ch) + [ch[0] + 12] + ([ch[1] + 12, ch[2] + 12] if hot else [])
            pat = pattern if not hot else [0, 1, 2, 3, 4, 5, 4, 3, 2, 1]
            m = tones[pat[k % len(pat)]] + 12
            B.add(buf, bell(m, "inner"), t, 0.10, -0.35 + 0.7 * ((k % len(pat)) / max(1, len(pat) - 1)))
            k += 1
        t += 0.002
    for c in range(int(froze / CHORD_S) + 1):
        ch = CHORDS[c % len(CHORDS)]
        B.add(buf, bell(ch[0] - 24, "bass"), c * CHORD_S, 0.20, 0.0)
    for j, m in enumerate((48, 60, 64, 67, 72)):                        # the crystal is back: a C major chord
        B.add(buf, bell(m, "bass" if m < 55 else "inner"), froze + 0.02 * j, 0.20 if m < 55 else 0.15, 0.0)
    for j, m in enumerate((84, 88, 91, 96, 100)):
        B.add(buf, B.bell(B.mtof(m), kind="spark"), froze + 0.25 + 0.11 * j, 0.06, -0.4 + 0.2 * j)

    # clicks: the loudest few marble-marble, glass, floor and lid contacts in each frame
    by_f = {}
    for e in tl["contacts"]:
        by_f.setdefault(int(e["t"] * fps), []).append(e)
    for f, es in by_f.items():
        es = sorted(es, key=lambda e: -e["v"])[:CLICKS]
        for e in es:
            x = pos[min(f, len(pos) - 1), e["i"], 0]
            pan = float(np.clip(x / S.HW, -1, 1)) * 0.7
            if e["j"] >= 0:
                y, g = B.impact_sound("ball", e["v"] * 0.30, rng)
                B.add(buf, y, e["t"], g * 0.85, pan)
            elif e["j"] == -2:
                B.add(buf, B.knock(rng.uniform(520, 680), 0.014, 0.3, 0.08), e["t"], min(1.0, e["v"] / 30) * 0.06, pan)
            elif pos[min(f, len(pos) - 1), e["i"], 1] < S.Y0 + 1.3:
                B.add(buf, B.knock(rng.uniform(760, 940), 0.02, 0.3, 0.1), e["t"], min(1.0, e["v"] / 28) ** 1.2 * 0.07,
                      pan)
            else:
                B.add(buf, B.knock(rng.uniform(2300, 3000), 0.008, 0.25, 0.06), e["t"],
                      min(1.0, e["v"] / 24) ** 1.2 * 0.05, pan)

    # the heater: a click when it switches on, up, over to cooling and off; a warm crackle while it heats and cold
    # air while it cools
    for ts_ in timeline.SWITCHES:
        nn = int(0.03 * sr)
        y = rng.standard_normal(nn) * np.exp(-np.arange(nn) / (0.003 * sr))
        y = sig.lfilter(*sig.butter(2, [1500 / (sr / 2), 6000 / (sr / 2)], btype="band"), y)
        y += 0.6 * np.sin(2 * np.pi * 2400 * np.arange(nn) / sr) * np.exp(-np.arange(nn) / (0.004 * sr))
        B.add(buf, y, ts_, 0.10, 0.25)
    n = buf.shape[1]
    ts = np.arange(n) / sr
    hp = np.interp(ts, tt, np.clip(heat, 0, None), right=0.0)
    cp = np.interp(ts, tt, np.clip(-heat, 0, None), right=0.0)
    warm = noise_bed(n, 140, 900, rng) * hp * 0.05
    crack = np.zeros(n)
    nk = int(total * 14)
    for tk in np.sort(rng.uniform(0, total, nk)):
        i = int(tk * sr)
        if rng.uniform() < np.interp(tk, tt, np.clip(heat, 0, None)) ** 2:
            m = min(n - i, int(0.012 * sr))
            crack[i:i + m] += rng.standard_normal(m) * np.exp(-np.arange(m) / (0.0015 * sr)) * rng.uniform(0.4, 1.0)
    crack = sig.lfilter(*sig.butter(2, [1800 / (sr / 2), 7000 / (sr / 2)], btype="band"), crack) * 0.05
    cold = noise_bed(n, 3000, 10000, rng) * cp * 0.03
    buf[0] += warm + crack * 0.8 + cold
    buf[1] += warm + crack + cold * 0.9
    # bloops as it melts and boils, tinks of ice as it freezes
    B.add(buf, blip(700, 330, 0.22, rng), tl["melt"], 0.10, -0.2)
    for j in range(7):
        tb = tl["boil"] + rng.uniform(0, 1.4)
        f0 = rng.uniform(380, 900)
        B.add(buf, blip(f0, f0 * 0.55, 0.16, rng), tb, 0.07, rng.uniform(-0.6, 0.6))
    for j in range(9):
        tb = tl["condense"] + (froze - tl["condense"]) * (j + rng.uniform(0, 1)) / 9
        B.add(buf, B.bell(rng.uniform(2600, 3800), kind="spark"), tb, 0.035, rng.uniform(-0.6, 0.6))
    B.write_wav(out_wav, B.master(buf, total))


# ---------------------------------------------------------------------------------------------------- frames
def glow_tables(tl):
    """Per-frame brightness of every glowing part, and the glows list for the compositor."""
    fps = tl["fps"]
    nf = tl["n_frames"]
    t = np.arange(nf) / fps
    heat = np.array(tl["heater"])
    hp, cp = np.clip(heat, 0, None), np.clip(-heat, 0, None)
    a = 1 - math.exp(-1.0 / (fps * PLATE_LAG))

    def lag(x):
        y = np.zeros_like(x)
        acc = 0.0
        for i, v in enumerate(x):
            acc += a * (v - acc)
            y[i] = acc
        return y

    rng = np.random.default_rng(4)
    flick = np.convolve(rng.standard_normal(nf + 8), np.ones(8) / 8, "same")[:nf]
    hp_l, cp_l = lag(hp), lag(cp)
    Tq = np.array(tl["T"])
    lvl = np.array([S.level(v) for v in Tq])
    hotness = np.clip((Tq - 20) / 480, 0, 1)
    glows, table = [], {}
    heat_c, cool_c, col_c = lin(HEAT_SRGB), lin(COOL_SRGB), lin(COLUMN_SRGB)

    def add(oid, col, amp=None, events=()):
        glows.append(dict(oid=oid, col=tuple(col), events=list(events), hold=[]))
        if amp is not None:
            table[len(glows) - 1] = np.asarray(amp, np.float64)

    add(S.OID_COIL, heat_c * 1.1, hp * (0.9 + 0.1 * flick))
    add(S.OID_COIL, cool_c * 0.9, cp * 0.85)
    add(S.OID_PLATE, heat_c * 0.8, hp_l * 0.75)
    add(S.OID_PLATE, cool_c * 0.7, cp_l * 0.6)
    for k in range(S.N_BAND):
        u = k / (S.N_BAND - 1)
        add(S.OID_BAND0 + k, heat_c, BAND_WARM * hotness * (1 - 0.6 * u) + BAND_NEAR * hp_l * math.exp(-k / 2.2))
    for k in range(S.N_BAND):
        add(S.OID_BAND0 + k, cool_c, BAND_COOL * cp_l * math.exp(-k / 4.0))
    for k in range(S.N_SEG):
        add(S.OID_SEG0 + k, col_c, np.clip(lvl * S.N_SEG - k, 0, 1) * 0.9)
    add(S.OID_BULB, col_c, np.full(nf, 0.55))
    # the rings flash as the column passes them, either way
    for oid, Tr, col in ((S.OID_MELT, S.MELT_T, cool_c), (S.OID_BOIL, S.BOIL_T, heat_c)):
        side = Tq > Tr
        ev = [(float(t[i]), 1.2, 0.5) for i in range(1, nf) if side[i] != side[i - 1]]
        ev2 = [e for j, e in enumerate(ev) if j == 0 or e[0] - ev[j - 1][0] > 0.6]
        add(oid, col, None, ev2)
    return glows, table


class Comp(C.Compositor):
    """The kit's compositor, with glows that follow per-frame tables (heater, thermometer, back panel)."""

    def __init__(self, *a, table=None, **k):
        self.table = table or {}
        super().__init__(*a, **k)

    def glow(self, k, t):
        arr = self.table.get(k)
        if arr is None:
            return super().glow(k, t)
        f = t * S.FPS
        i = int(f)
        if i >= len(arr) - 1:
            return float(arr[-1])
        u = f - i
        return float(arr[i] * (1 - u) + arr[i + 1] * u)


def compositor():
    C.configure(S)
    tl = json.load(open(os.path.join(BUILD, "timeline.json")))
    m = np.load(os.path.join(BUILD, "marbles.npz"))
    e = np.load(os.path.join(BUILD, "env.npz"))
    grid, x0, y0, step = e["env"], float(e["x0"]), float(e["y0"]), float(e["step"])
    ny, nx = grid.shape[:2]

    def env_fn(f, mi, c):
        gx = np.clip((c[0] - x0) / step, 0, nx - 1.001)
        gy = np.clip((c[1] - S.Y0 - y0) / step, 0, ny - 1.001)
        ix, iy = int(gx), int(gy)
        ux, uy = gx - ix, gy - iy
        q = (grid[iy, ix] * (1 - ux) * (1 - uy) + grid[iy, ix + 1] * ux * (1 - uy) + grid[iy + 1, ix] * (1 - ux) * uy +
             grid[iy + 1, ix + 1] * ux * uy)
        return float(q[0]), q[1:19].reshape(6, 3).astype(np.float64), float(q[19]), float(q[20])

    glows, table = glow_tables(tl)
    plate = {i for i, g in enumerate(glows) if g["oid"] == S.OID_PLATE}

    def spill_fn(k, c):
        if k in plate and c[1] - S.Y0 < 4.5:
            return np.array([c[0], S.Y0, 0.0])
        return None

    comp = Comp(GPREFIX, m["pos"], m["vis"], tl["colors"], glows, titles=[], watermark=None, env_fn=env_fn,
                spill_fn=spill_fn, table=table)
    return comp, tl


class Frames:
    """The composited frame, plus little star glints on the crystal once it has frozen again."""

    def __init__(self, comp, tl):
        self.comp, self.tl = comp, tl
        pos = comp.pos[-1]
        top = np.argsort(-pos[:, 1])[:16]
        rng = np.random.default_rng(12)
        pick = rng.choice(top, size=min(SPARKLES, len(top)), replace=False)
        t0 = tl["freeze"] + 0.35
        self.spark = [(int(j), t0 + 0.32 * i) for i, j in enumerate(pick)]

    def render(self, f):
        img = self.comp.render(f, title=False, watermark=False)
        t = f / S.FPS
        live = [(j, ts) for j, ts in self.spark if 0 <= t - ts < 0.7]
        if not live:
            return img
        im = Image.fromarray(img).convert("RGBA")
        lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
        dr = ImageDraw.Draw(lay)
        for j, ts in live:
            u = (t - ts) / 0.7
            a = math.sin(math.pi * u)
            c = self.comp.pos[f, j] + np.array([-0.35, 0.45, 0.9])
            cx, cy, _ = S.project(c)
            r = 26 * a + 4
            w = 2.2 * a + 1
            col = (255, 255, 255, int(235 * a))
            dr.polygon([(cx, cy - r), (cx + w, cy - w), (cx + r, cy), (cx + w, cy + w), (cx, cy + r), (cx - w, cy + w),
                        (cx - r, cy), (cx - w, cy - w)], fill=col)
        glow = lay.filter(ImageFilter.GaussianBlur(5))
        im = Image.alpha_composite(Image.alpha_composite(im, glow), lay)
        return np.asarray(im.convert("RGB"))


def pick_thumb_frame(tl):
    """Just after it starts to boil: a puddle on the glowing floor with marbles leaping out of it."""
    return int(round((tl["boil"] + 0.45) * S.FPS))


def main():
    os.makedirs(BUILD, exist_ok=True)
    if args.worker:
        comp, tl = compositor()
        sys.exit(C.render_video(Frames(comp, tl), int(args.worker[0]), int(args.worker[1]), args.worker[2], CRF))
    if args.remux:
        tl = json.load(open(os.path.join(BUILD, "timeline.json")))
        pos = np.load(os.path.join(BUILD, "marbles.npz"))["pos"]
        wav = os.path.join(BUILD, "music.wav")
        sound(tl, pos, wav)
        parts = [os.path.join(BUILD, f"part{k}.mp4") for k in range(1, WORKERS + 1)]
        P.mux(parts, wav, os.path.join(BUILD, FILE + ".mp4"))
        return
    binary = static_render()
    tl, pos, vis = timeline.build(BUILD, log)
    env_grid(binary)
    wav = os.path.join(BUILD, "music.wav")
    sound(tl, pos, wav)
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
