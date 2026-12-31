"""One looping soundtrack per world: every landing plays its note, over a small band in that world's own sound.
Every sound is made once and placed in three copies of the loop; the third copy is kept, so the end flows into the
start with the same tails and the seam can't be heard."""
import os
import sys
import numpy as np
import scipy.signal as sig

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "marble-raytrace-kit"))
import bells as B  # noqa: E402
import settings as S  # noqa: E402
import choreo as C  # noqa: E402

SR = B.SR
_r = np.random.default_rng(21)
U = C.UNIT


# ---- instruments (all synthesized) ---------------------------------------------------------------------------------
def _partials(f, dur, parts, att=0.002, phase=False):
    t = np.arange(int(dur * SR)) / SR
    y = np.zeros(len(t))
    for ratio, amp, tau in parts:
        if f * ratio < SR * 0.45:
            y += amp * np.sin(2 * np.pi * f * ratio * t + (_r.uniform(0, 6.28) if phase else 0)) * np.exp(-t / tau)
    n = max(2, int(att * SR))
    y[:n] *= 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, n))
    k = int(0.03 * SR)
    y[-k:] *= np.linspace(1, 0, k)
    return y


def _tick(y, lo, hi, amp, tau=0.003):
    n = min(len(y), int(0.02 * SR))
    nz = _r.standard_normal(n) * np.exp(-np.arange(n) / (tau * SR))
    y[:n] += amp * sig.lfilter(*sig.butter(2, [lo / (SR / 2), hi / (SR / 2)], btype="band"), nz)
    return y


def marimba(f, tau=0.42):
    k = tau * (261.6 / f) ** 0.5
    return _tick(_partials(f, 6 * k, [(1, 1, k), (3.93, 0.26, k * 0.22), (9.2, 0.08, k * 0.07)]), 900, 5000, 0.18)


def pizz(f, tau=0.20):
    k = tau * (220 / f) ** 0.35
    return _tick(_partials(f, 7 * k, [(n, np.sin(np.pi * n * 0.22) / n ** 1.25, k / (0.7 + 0.3 * n)) for n in range(1, 14)]), 500, 3500, 0.22)


def piano(f, bright=1.0):
    k, b = 1.25 * (261.6 / f) ** 0.55, 0.0004
    p = []
    for n in range(1, 15):
        r = n * np.sqrt(1 + b * n * n)
        a = 1.0 / n ** (1.55 - 0.35 * bright) * (1 if n % 7 else 0.2)
        p += [(r * 0.9996, a * 0.5, k / (1 + 0.38 * n)), (r * 1.0005, a * 0.5, k * 1.25 / (1 + 0.42 * n))]
    return _tick(_partials(f, min(4.0, 5 * k), p, 0.0015), 300, 2600, 0.12, 0.004)


def chip(f, duty=0.25, tau=0.16, dur=0.42):
    p = [(n, 2 / (n * np.pi) * np.sin(np.pi * n * duty), tau) for n in range(1, 40)]
    y = _partials(f, dur, p, 0.0015)
    return sig.lfilter(*sig.butter(2, 7500 / (SR / 2)), y)


def synbass(f, dur=0.30):
    p = [(n, 1 / n, 0.20 / (1 + 0.22 * n)) for n in range(1, 24)]
    return sig.lfilter(*sig.butter(2, 1500 / (SR / 2)), _partials(f, dur, p, 0.003))


def pad(fs, dur, bright=1100):
    """Soft string chord with a slow swell; dur includes the release."""
    t = np.arange(int(dur * SR)) / SR
    y = np.zeros(len(t))
    for f in fs:
        for det in (0.9972, 1.0, 1.0031):
            ph = _r.uniform(0, 6.28)
            for n in range(1, 9):
                y += np.sin(2 * np.pi * f * det * n * t + ph * n) / n ** 1.25
    y = sig.lfilter(*sig.butter(2, bright / (SR / 2)), y) / len(fs) / 3
    a, r = int(0.42 * SR), int(0.75 * SR)
    env = np.ones(len(t))
    env[:a] = 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, a))
    env[-r:] = 0.5 + 0.5 * np.cos(np.linspace(0, np.pi, r))
    return y * env


def timp(f):
    return _tick(_partials(f, 1.6, [(1, 1, 0.42), (1.5, 0.55, 0.28), (1.99, 0.35, 0.20), (2.44, 0.2, 0.14)], 0.003), 80, 700, 0.5, 0.012)


def kick():
    t = np.arange(int(0.26 * SR)) / SR
    y = np.sin(2 * np.pi * (48 * t + 95 * 0.032 * (1 - np.exp(-t / 0.032)))) * np.exp(-t / 0.085)
    return _tick(y, 1200, 5000, 0.10)


def noise_hit(lo, hi, tau, dur):
    n = int(dur * SR)
    return sig.lfilter(*sig.butter(2, [lo / (SR / 2), hi / (SR / 2)], btype="band"), _r.standard_normal(n)) * np.exp(-np.arange(n) / SR / tau)


def drop(f):
    """A water-drop blip that glides up to the note."""
    t = np.arange(int(0.16 * SR)) / SR
    fr = f * (1 - 0.45 * np.exp(-t / 0.018))
    y = np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-t / 0.045)
    y[:48] *= np.linspace(0, 1, 48)
    return y


def pop(f):
    """A soap bubble popping: a tiny click and a blip that jumps up."""
    t = np.arange(int(0.09 * SR)) / SR
    fr = f * (1 + 1.6 * (1 - np.exp(-t / 0.012)))
    y = np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-t / 0.018)
    y[:24] *= np.linspace(0, 1, 24)
    return _tick(y, 1800, 9000, 0.55, 0.0025)


def shimmer(f, n=4):
    """A quick run of tiny high bells, for the glints on the gold."""
    y = np.zeros(int(0.9 * SR))
    for j in range(n):
        b = _partials(f * (1, 1.25, 1.5, 2)[j % 4], 0.6, [(1, 1, 0.12), (2.76, 0.2, 0.05)])
        i = int(j * 0.045 * SR)
        y[i:i + len(b)] += b[:len(y) - i] * (0.8 ** j)
    return y


# ---- the band of each world: extra (time, sound, gain, pan) -----------------------------------------------------------
def chords(name):
    return {"Am": [57, 60, 64], "C": [55, 60, 64], "E": [56, 59, 64], "E7": [56, 62, 64], "D": [57, 62, 66], "A7": [57, 61, 67], "A": [57, 61, 64],
            "G": [55, 59, 62], "Bm": [54, 59, 62], "F#m": [54, 57, 61], "Em": [55, 59, 64], "B7": [57, 59, 63],
            "Dm": [57, 62, 65], "D7": [54, 60, 62], "Gm": [55, 58, 62], "Cm": [55, 60, 63], "Adim": [57, 60, 63], "Dm7": [57, 62, 65], "G7": [55, 59, 65],
            "C#m": [56, 61, 64], "D/F#": [57, 62, 66], "G#7": [56, 60, 66], "F#7": [54, 58, 64], "F": [57, 60, 65],
            "Fm": [56, 60, 65], "C7": [55, 58, 64], "Bbm": [53, 58, 61], "Eb7": [55, 58, 61], "Ab": [56, 60, 63], "Db": [56, 61, 65], "Gdim": [55, 58, 61], "C#7": [56, 59, 65]}[name]


def band_lava():
    ev, beat = [], 2 * U
    for bar, (a, b, ch) in enumerate([(45, 40, "Am"), (45, 40, "Am"), (45, 40, "Am"), (48, 43, "C"), (40, 47, "E"), (40, 47, "E"), (40, 47, "E"), (40, 47, "E")]):
        for k in range(4):
            t = (bar * 4 + k) * beat
            ev.append((t, pizz(B.mtof(a if k % 2 == 0 else b), 0.26), 0.85, -0.15))
            for j, n in enumerate(chords(ch)):
                ev.append((t + beat / 2 + 0.004 * j, pizz(B.mtof(n), 0.13), 0.20, (j - 1) * 0.45))
        ev.append((bar * 4 * beat, timp(B.mtof(a)), 0.34, 0.1))
        if bar % 4 == 3:
            for k, g in ((2, .16), (2.5, .20), (3, .26), (3.25, .26), (3.5, .32), (3.75, .36)):
                ev.append(((bar * 4 + k) * beat, timp(B.mtof(b)), g, 0.1))
    return ev


def band_clouds():
    ev = []
    for start, notes in ((8, (45, 52, 57)), (14, (40, 52, 56)), (20, (45, 52, 57)), (32, (45, 52, 57)), (38, (40, 52, 56)), (44, (45, 52, 57))):
        for k, n in enumerate(notes):
            ev.append(((start + k) * U, piano(B.mtof(n), 0.6), 0.55, -0.25))
    for start, ch in ((8, "Am"), (14, "E"), (20, "Am"), (32, "Am"), (38, "E"), (44, "Am")):
        ev.append((start * U - 0.12, pad([B.mtof(n) for n in chords(ch)], 6 * U + 0.9, 900), 0.13, 0.0))
    return ev


def band_aurora():
    ev = []
    for k, (root, ch) in enumerate([(50, "D"), (45, "A"), (47, "Bm"), (42, "F#m"), (43, "G"), (50, "D"), (43, "G"), (45, "A")]):
        t = k * 8 * U
        ev.append((t - 0.10, pad([B.mtof(root - 12), B.mtof(root)] + [B.mtof(n) for n in chords(ch)], 8 * U + 0.85, 1200), 0.55, 0.0))
        ev.append((t, B.bell(B.mtof(root), kind="bass"), 0.42, -0.1))
        for j, n in enumerate(chords(ch)):
            ev.append((t + (2 + 2 * j) * U, pizz(B.mtof(n + 12), 0.20), 0.13, (j - 1) * 0.5))
    return ev


def band_synthwave():
    ev, beat = [], 2 * U
    kk, hat, clap = kick(), noise_hit(7000, 15000, 0.020, 0.08), noise_hit(1100, 4200, 0.055, 0.22)
    prog = ["D", "A7", "D", "D", "A7", "A7", "D", "A7"] * 2
    prog[14:] = ["D", "D"]
    roots = {"D": (38, 45), "A7": (45, 40)}
    for bar, ch in enumerate(prog):
        for k in range(2):
            t = (bar * 2 + k) * beat
            for q in range(4):
                ev.append((t + q * beat / 4, synbass(B.mtof(roots[ch][k] + (12 if q in (2,) else 0)), 0.2), 0.42 if q else 0.55, 0.0))
            for j, n in enumerate(chords(ch)):
                ev.append((t + beat / 2, chip(B.mtof(n), 0.5, 0.07, 0.2), 0.075, (j - 1) * 0.6))
            ev.append((t, kk, 0.80, 0.0))
            ev.append((t + beat / 2, hat, 0.10, 0.3))
            if k == 1:
                ev.append((t, clap, 0.17, -0.1))
    v = C.VO[0]                                            # a soft whoosh as each tile snaps into place
    for i in range(v.N):
        n = int(0.20 * SR)
        w = sig.lfilter(*sig.butter(2, [700 / (SR / 2), 3800 / (SR / 2)], btype="band"), _r.standard_normal(n)) * np.linspace(0, 1, n) ** 3
        ev.append((v.t[i] - S.E["settle"] - 0.20, w, 0.055, float(C._SIDE[0][i]) * 0.7))
    return ev


def band_ocean():
    ev, e = [], 2 * U                                      # e = one eighth
    prog = ["Am", "Am", "Am", "Am", "Em", "Em", "Em", "Em"]
    bass = {"Am": (45, 52), "Em": (40, 47)}
    for bar, ch in enumerate(prog):
        t0 = 4 * U + bar * 8 * U
        for k in range(4):
            c = "B7" if bar == 6 and k >= 2 else ch
            if k == 0:
                ev.append((t0, marimba(B.mtof(bass[ch][0]), 0.5), 0.55, -0.1))
            elif not (bar == 7 and k == 3):
                for j, n in enumerate(chords(c)):
                    ev.append((t0 + k * e + 0.003 * j, marimba(B.mtof(n), 0.20), 0.15, (j - 1) * 0.5))
        ev.append((t0, pad([B.mtof(n) for n in chords(ch)], 8 * U + 0.8, 700), 0.10, 0.0))
    return ev


def band_bubbles():
    ev, beat = [], 2 * U
    for bar, (a, b, ch) in enumerate([(43, 50, "G"), (43, 50, "G"), (45, 50, "D7"), (38, 45, "D7")] * 2):
        for k in range(4):
            t = (bar * 4 + k) * beat
            ev.append((t, pizz(B.mtof(a if k % 2 == 0 else b), 0.24), 0.75, -0.15))
            for j, n in enumerate(chords(ch)):
                ev.append((t + beat / 2 + 0.003 * j, pizz(B.mtof(n), 0.12), 0.17, (j - 1) * 0.5))
    v = C.VO[0]
    for i in range(v.N):
        ev.append((v.t[i], pop(_r.uniform(480, 760)), 0.42, float(np.clip(v.P[i, 0] / 6, -1, 1)) * 0.4))
    return ev


def band_stars():
    ev, beat = [], 2 * U
    for bar, (a, b, ch) in enumerate([(45, 52, "Am"), (45, 52, "Am"), (40, 47, "E"), (45, 52, "Am"), (38, 45, "Dm"), (48, 43, "C"), (40, 47, "E"), (45, 52, "Am")]):
        for k in range(4):
            t = (bar * 4 + k) * beat
            ev.append((t, marimba(B.mtof(a if k % 2 == 0 else b), 0.45), 0.62, -0.1))
            for j, n in enumerate(chords(ch)):
                ev.append((t + beat / 2 + 0.003 * j, marimba(B.mtof(n), 0.18), 0.16, (j - 1) * 0.5))
        ev.append((bar * 4 * beat - 0.05, pad([B.mtof(n) for n in chords(ch)], 8 * U + 0.8, 800), 0.09, 0.0))
    return ev


def band_bloom():
    ev = []
    for bar, (a, ch) in enumerate([(48, "C"), (48, "Dm7"), (47, "G7"), (48, "C")]):
        t = bar * 16 * U
        for h in range(2):
            ev.append((t + h * 8 * U, piano(B.mtof(a - 12), 0.5), 0.40, -0.2))
            ev.append((t + h * 8 * U, piano(B.mtof(a), 0.6), 0.42, -0.2))
        ev.append((t - 0.12, pad([B.mtof(n) for n in chords(ch)], 16 * U + 0.9, 900), 0.17, 0.0))
    return ev


def band_gold():
    ev = []
    prog = [("Gm", 43)] * 5 + [("Cm", 48), ("Cm", 48), ("Adim", 45)] + [("D7", 38)] * 4 + [("D7", 42), ("D7", 38), ("Gm", 43), ("Gm", 43)]
    for h, (ch, b) in enumerate(prog):
        t = h * 4 * U
        ev.append((t, piano(B.mtof(b), 0.7), 0.52, -0.2))
        ev.append((t, pizz(B.mtof(b), 0.25), 0.42, -0.2))
        for q in range(4):                                  # the restless inner eighths of the original
            for j, n in enumerate(chords(ch)):
                ev.append((t + q * U + 0.002 * j, pizz(B.mtof(n), 0.10), 0.15 if q % 2 == 0 else 0.11, (j - 1) * 0.5))
        ev.append((t - 0.05, pad([B.mtof(n) for n in chords(ch)], 4 * U + 0.6, 1000), 0.09, 0.0))
    v = C.VO[0]
    for i in range(v.N):
        ev.append((v.t[i] + 0.05, shimmer(B.mtof(98 + int(_r.integers(0, 3)) * 2 + (int(v.midi[i]) - 74) // 4)), 0.045, float(_r.uniform(-.6, .6))))
    return ev


def band_hearts():
    ev = []
    for start, b in ((0, 49), (12, 47), (24, 45), (30, 42), (36, 44), (42, 44)):
        ev.append((start * U, piano(B.mtof(b), 0.6), 0.55, -0.2))
        ev.append((start * U, piano(B.mtof(b - 12), 0.7), 0.50, -0.2))
    for start, n, ch in ((0, 12, "C#m"), (12, 12, "C#m"), (24, 6, "A"), (30, 6, "D/F#"), (42, 6, "G#7")):
        ev.append((start * U - 0.12, pad([B.mtof(x) for x in chords(ch)], n * U + 0.8, 850), 0.14, 0.0))
    return ev


def _oompah(prog, step, bass, chord, vol=0.6, off=0.17, padv=0.09, cut=900):
    """prog: (units, chord, bass note, answering bass note). Bass on the beats, the chord on the off-beats."""
    ev, u = [], 0
    for n, ch, a, b in prog:
        for k in range(int(n / step)):
            t = (u + k * step) * U
            ev.append((t, bass(B.mtof(a if k % 2 == 0 else b)), vol, -0.15))
            for j, m in enumerate(chords(ch)):
                ev.append((t + step / 2 * U + 0.003 * j, chord(B.mtof(m)), off, (j - 1) * 0.5))
        ev.append((u * U - 0.05, pad([B.mtof(m) for m in chords(ch)], n * U + 0.7, cut), padv, 0.0))
        u += n
    return ev


def band_diamond():
    ev = _oompah([(4, "Bm", 47, 42), (8, "Bm", 47, 42), (8, "Bm", 47, 42), (8, "F#7", 42, 46), (4, "Bm", 47, 47)] * 2, 4,
                 lambda f: pizz(f, 0.26), lambda f: pizz(f, 0.12), 0.78, 0.17, 0.08)
    v = C.VO[0]
    for i in range(v.N):                                    # a run of glassy bells as the coal cracks into diamond
        ev.append((v.t[i] + 0.06, shimmer(B.mtof(95 + (0, 4, 7)[i % 3]), 5), 0.070, float(_r.uniform(-.6, .6))))
        ev.append((v.t[i], noise_hit(3500, 9000, 0.018, 0.08), 0.10, 0.0))
    return ev


def band_thief():
    ev = _oompah([(8, "Am", 45, 40), (8, "E7", 40, 44), (8, "A7", 45, 49), (8, "Dm", 50, 45), (8, "G7", 43, 47), (8, "C", 48, 43), (4, "F", 41, 41), (4, "E7", 40, 40), (8, "Am", 45, 45)], 4,
                 lambda f: pizz(f, 0.28), lambda f: pizz(f, 0.13), 0.85, 0.18, 0.08)
    v = C.VO[0]
    for i in range(v.N):                                    # coins leaving the bar
        for j in range(3):
            ev.append((v.t[i] + 0.03 + 0.045 * j, _partials(_r.uniform(2300, 3600), 0.25, [(1, 1, 0.05), (1.51, 0.6, 0.04), (2.32, 0.35, 0.03)], 0.001), 0.055, float(_r.uniform(-.5, .5))))
    return ev


def band_paint():
    ev = []
    for u, n, ch, b in ((3, 5, "Cm", 36), (11, 5, "G7", 43), (19, 4, "Cm", 36), (23, 4, "Cm", 48), (27, 5, "Cm", 36), (35, 4, "G7", 43), (39, 4, "G7", 47), (43, 5, "G7", 43),
                        (51, 4, "Cm", 48), (55, 4, "G7", 47), (59, 4, "Cm", 48), (63, 4, "G7", 47), (67, 4, "Cm", 48), (71, 4, "Adim", 42), (75, 5, "G7", 43)):
        ev.append((u * U, timp(B.mtof(b)), 0.55, 0.0))
        ev.append((u * U, piano(B.mtof(b), 0.7), 0.50, -0.1))
        ev.append((u * U - 0.03, pad([B.mtof(b)] + [B.mtof(m) for m in chords(ch)], n * U + 0.45, 1300), 0.24, 0.0))
        for k in range(1, n):
            for j, m in enumerate(chords(ch)):
                ev.append(((u + k) * U + 0.002 * j, pizz(B.mtof(m), 0.10), 0.13, (j - 1) * 0.5))
    v = C.VO[0]
    for i in range(v.N):                                    # a wet splat under every landing
        n = int(0.16 * SR)
        y = sig.lfilter(*sig.butter(2, [260 / (SR / 2), 2100 / (SR / 2)], btype="band"), _r.standard_normal(n)) * np.exp(-np.arange(n) / SR / 0.030)
        ev.append((v.t[i], y, 0.42, 0.0))
        ev.append((v.t[i] + 0.05, drop(_r.uniform(500, 1100)), 0.10, float(_r.uniform(-.5, .5))))
    return ev


def band_ice():
    ev = []
    for h, (ch, b) in enumerate([("C7", 48), ("Fm", 41), ("Bbm", 46), ("Eb7", 39), ("Ab", 44), ("Db", 37), ("Gdim", 43), ("C7", 36)]):
        t = h * 8 * U
        for k in range(8 if h % 2 else 4):                  # the stamping octaves of the original
            ev.append((t + k * (1 if h % 2 else 2) * U, pizz(B.mtof(b + (12 if h % 2 and k % 2 == 0 else 0)), 0.22), 0.62 if k % 2 == 0 else 0.48, -0.15))
        for k in range(4):
            for j, m in enumerate(chords(ch)):
                ev.append((t + k * 2 * U + 0.002 * j, pizz(B.mtof(m), 0.12), 0.16, (j - 1) * 0.5))
        ev.append((t - 0.05, pad([B.mtof(b)] + [B.mtof(m) for m in chords(ch)], 8 * U + 0.7, 1500), 0.17, 0.0))
    v = C.VO[0]
    for i in range(v.N):                                    # ice crackling outward
        for j in range(4):
            ev.append((v.t[i] + 0.03 + 0.03 * j + _r.uniform(0, 0.02), noise_hit(4200, 11000, 0.006, 0.04), 0.13 * 0.8 ** j, float(_r.uniform(-.6, .6))))
        ev.append((v.t[i] + 0.04, shimmer(B.mtof(96 + (0, 3, 7)[i % 3]), 3), 0.035, float(_r.uniform(-.6, .6))))
    return ev


def boing(f, depth=0.55):
    """Jelly: a soft low note that wobbles as it dies."""
    t = np.arange(int(0.42 * SR)) / SR
    ph = 2 * np.pi * np.cumsum(f * (1 + depth * 0.30 * np.sin(2 * np.pi * 9.0 * t) * np.exp(-t / 0.13))) / SR
    y = (np.sin(ph) + 0.25 * np.sin(2 * ph)) * np.exp(-t / 0.11)
    y[:96] *= np.linspace(0, 1, 96)
    y[-480:] *= np.linspace(1, 0, 480)
    return y


def band_jelly():
    ev = _oompah([(8, "A", 45, 40), (8, "A", 45, 40), (8, "A", 45, 44), (4, "B7", 42, 42), (4, "E7", 40, 40), (8, "D", 50, 45), (8, "D", 50, 45), (4, "D", 50, 50), (4, "Bm", 44, 44), (4, "C#7", 49, 49), (4, "E7", 40, 40)], 4,
                 lambda f: marimba(f, 0.42), lambda f: pizz(f, 0.12), 0.72, 0.20, 0.08)
    v = C.VO[0]
    for i in range(v.N):
        ev.append((v.t[i], boing(B.mtof(int(v.midi[i]) - 24)), 0.34, 0.0))
    return ev


LEAD = {   # what plays each landing: (sound, gain) layers over the channel's bell
    "lava": lambda m, T: [(B.bell(B.mtof(m), kind="lead"), 0.62), (pizz(B.mtof(m), 0.30), 0.62), (marimba(B.mtof(m - 12), 0.35), 0.30)],
    "clouds": lambda m, T: [(piano(B.mtof(m), 1.0), 0.80), (B.bell(B.mtof(m + 12), kind="spark"), 0.17), (B.bell(B.mtof(m), kind="lead"), 0.30)],
    "aurora": lambda m, T: [(B.bell(B.mtof(m), kind="lead"), 0.80), (B.bell(B.mtof(m + 12), kind="spark"), 0.13 if T < 0.5 else 0.26), (pizz(B.mtof(m), 0.32), 0.30)],
    "synthwave": lambda m, T: [(chip(B.mtof(m), 0.25, 0.17), 0.62), (chip(B.mtof(m) * 1.004, 0.5, 0.12), 0.20), (B.bell(B.mtof(m), kind="lead"), 0.42)],
    "ocean": lambda m, T: [(marimba(B.mtof(m), 0.50), 0.85), (B.bell(B.mtof(m), kind="lead"), 0.34), (drop(B.mtof(m)), 0.30)],
    "bubbles": lambda m, T: [(pizz(B.mtof(m), 0.34), 0.62), (B.bell(B.mtof(m), kind="lead"), 0.46), (marimba(B.mtof(m), 0.35), 0.30)],
    "stars": lambda m, T: [(marimba(B.mtof(m), 0.48), 0.70), (B.bell(B.mtof(m), kind="lead"), 0.40), (pizz(B.mtof(m), 0.26), 0.36)],
    "bloom": lambda m, T: [(piano(B.mtof(m), 0.9), 0.66), (B.bell(B.mtof(m), kind="lead"), 0.24), (B.bell(B.mtof(m + 12), kind="spark"), 0.10)],
    "gold": lambda m, T: [(piano(B.mtof(m), 1.0), 0.80), (B.bell(B.mtof(m), kind="lead"), 0.36), (pizz(B.mtof(m - 12), 0.24), 0.26)],
    "hearts": lambda m, T: [(piano(B.mtof(m), 0.8), 0.74), (B.bell(B.mtof(m), kind="lead"), 0.24), (B.bell(B.mtof(m + 12), kind="spark"), 0.09)],
    "diamond": lambda m, T: [(B.bell(B.mtof(m), kind="lead"), 0.70), (pizz(B.mtof(m), 0.30), 0.44), (B.bell(B.mtof(m + 12), kind="spark"), 0.16)],
    "thief": lambda m, T: [(pizz(B.mtof(m), 0.34), 0.70), (piano(B.mtof(m), 1.1), 0.52), (B.bell(B.mtof(m), kind="lead"), 0.32)],
    "paint": lambda m, T: [(piano(B.mtof(m), 1.1), 0.72), (piano(B.mtof(m - 12), 0.9), 0.40), (B.bell(B.mtof(m), kind="lead"), 0.34), (marimba(B.mtof(m), 0.4), 0.26)],
    "ice": lambda m, T: [(B.bell(B.mtof(m), kind="lead"), 0.62), (pizz(B.mtof(m), 0.28), 0.60), (B.bell(B.mtof(m + 12), kind="spark"), 0.12)],
    "jelly": lambda m, T: [(marimba(B.mtof(m), 0.46), 0.72), (B.bell(B.mtof(m), kind="lead"), 0.42), (pizz(B.mtof(m), 0.24), 0.40)],
}
WET = {"lava": 0.34, "clouds": 0.36, "aurora": 0.42, "synthwave": 0.20, "ocean": 0.34, "bubbles": 0.28, "stars": 0.32, "bloom": 0.38, "gold": 0.32, "hearts": 0.42,
       "diamond": 0.36, "thief": 0.28, "paint": 0.30, "ice": 0.38, "jelly": 0.24}


def choke(y, gap, fade=0.018):
    """Let a note ring until its bar is struck again."""
    n, m = int(gap * SR), int(fade * SR)
    if len(y) <= n:
        return y
    y = np.array(y[:n + m // 3])
    y[-m:] *= np.cos(np.linspace(0, np.pi / 2, len(y[-m:]))) ** 2
    return y


OCTAVE_BELOW = {"paint"}   # leads with a layer an octave down


def events():
    B.reset_rng()
    ev = []
    for v in C.VO:
        for i in range(v.N):
            pan = float(np.clip(v.P[i, 0] / 6.0, -1, 1)) * (0.0 if C._turns else 0.40)
            t, f = v.t[i], B.mtof(int(v.midi[i]))
            if S.E.get("in_phase"):   # the same pitch again can land half a wave off and cancel what still rings: put every landing of a pitch on one phase, under 4 ms away
                g0 = f / 2 if S.EPISODE in OCTAVE_BELOW else f
                t += ((-g0 * t + 0.5) % 1.0 - 0.5) / g0
            for y, g in LEAD[S.EPISODE](int(v.midi[i]), v.T[i]):
                if S.E.get("in_phase"):                     # striking a ringing bar again stops the old ring, so repeats don't pile up louder and louder
                    gap = min((v.t[j] - v.t[i]) % C.PERIOD or C.PERIOD for j in range(v.N) if v.midi[j] == v.midi[i])
                    y = choke(y, gap)
                ev.append((t, y, g, pan))
            ev.append((v.t[i], B.knock(_r.uniform(2400, 2900), 0.006, 0.45, 0.07), 0.09, pan))
    return ev + globals()["band_" + S.EPISODE]()


def soundtrack():
    T = C.PERIOD
    n = int(round(T * SR))
    buf = np.zeros((2, 3 * n + SR * 6))
    for t, y, g, p in events():
        for k in range(3):
            B.add(buf, y, t % T + k * T, g, p)
    ir = B.reverb_ir()
    wet = np.stack([sig.fftconvolve(buf[c], ir[c])[:buf.shape[1]] for c in range(2)])
    mix = buf * 0.82 + wet * WET[S.EPISODE]
    mix = sig.lfilter(*sig.butter(2, 35 / (SR / 2), btype="high"), mix, axis=1)
    mix = mix[:, 2 * n:3 * n]                               # third copy: everything before it is in steady state
    mix = mix / np.abs(mix).max() * 0.89
    mix = np.tanh(mix * 1.12) / np.tanh(1.12)
    return (mix.T * 32767 * 0.97).astype(np.int16)


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(S.BUILD, "music.wav")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    B.write_wav(out, soundtrack())
    print(out, C.PERIOD, "s")
