"""The soundtrack: the Can-can (Offenbach's Galop infernal, 1858, public domain) on mallet bells, a little faster every
round; a whistle for each volley of black balls, a heavy thud and a tile crack on every impact, a falling whoop when a
marble drops, a pop from its chute and a chime when it lands on its pad (each colour its own note), a whoosh when the
studio changes colour, the treadmill's rumble and tick, and a run, chord and sparkle for the winner.
"""
import math
import os
import sys

import numpy as np
import scipy.signal as sig

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import settings as S  # noqa: E402

sys.path.insert(0, S.KIT)
import bells as B  # noqa: E402

BPM0, BPM_STEP = 138.0, 1.045          # quarter notes per minute in round 1, and the speed-up per round
PAD_NOTES = [72, 74, 76, 79, 81, 84, 86, 88]   # each colour's landing chime (C major pentatonic up the rack)

# Can-can theme, 2/4, in sixteenths: (start, midi, length)
_M = []


def _bar(b, notes):
    t = 0
    for p, d in notes:
        if p:
            _M.append((b * 8 + t, p, d))
        t += d


_A = [[(72, 4), (74, 1), (77, 1), (76, 1), (74, 1)],
      [(79, 2), (79, 2), (79, 1), (81, 1), (76, 1), (77, 1)],
      [(74, 2), (74, 2), (74, 1), (77, 1), (76, 1), (74, 1)],
      [(72, 1), (84, 1), (83, 1), (81, 1), (79, 1), (77, 1), (76, 1), (74, 1)]]
_END = [(72, 1), (67, 1), (74, 1), (76, 1), (72, 4)]
for i, bar in enumerate(_A + _A[:3] + [_END]):
    _bar(i, bar)
THEME = _M
THEME_LEN = 64                         # sixteenths
HARM = ["C", "C", "G", "C", "C", "C", "G", "C"]
CHORD = {"C": (48, [60, 64, 67]), "G": (43, [59, 62, 65])}


def music_clock(t_win):
    """Sixteenth-note position as a function of time: tempo steps up each round, continuous phase."""
    def pos(t):
        r = min(int(t // S.ROUND_LEN), len(S.VOLLEYS) - 1)
        p = 0.0
        for k in range(r):
            p += S.ROUND_LEN * BPM0 * BPM_STEP ** k / 60 * 4
        return p + (t - r * S.ROUND_LEN) * BPM0 * BPM_STEP ** r / 60 * 4
    return pos


def build(st, wav):
    B.reset_rng()
    rng = np.random.default_rng(31)
    sr = B.SR
    total = st.n_frames / S.FPS
    mus = np.zeros((2, int((total + 3) * sr)))
    fx = np.zeros_like(mus)
    cache = {}

    def bell(p, kind):
        if (p, kind) not in cache:
            cache[(p, kind)] = B.bell(B.mtof(p), kind=kind)
        return cache[(p, kind)]

    t_stop = st.t_win - 0.05
    pos = music_clock(st.t_win)
    # invert the clock on a fine grid to place notes
    tg = np.arange(0, t_stop, 0.001)
    pg = np.array([pos(t) for t in tg])
    n_rep = int(pg[-1] // THEME_LEN) + 2
    for rep in range(n_rep):
        for s0, p, d in THEME:
            q = rep * THEME_LEN + s0
            if q > pg[-1]:
                break
            t = float(np.interp(q, pg, tg))
            B.add(mus, bell(p, "lead"), t, 0.28, rng.uniform(-0.25, 0.25))
        for bar in range(8):
            q0 = rep * THEME_LEN + bar * 8
            root, ch = CHORD[HARM[bar]]
            for e in range(4):
                q = q0 + e * 2
                if q > pg[-1]:
                    break
                t = float(np.interp(q, pg, tg))
                if e % 2 == 0:
                    B.add(mus, bell(root if e == 0 else root + 7, "bass"), t, 0.17, 0.0)
                else:
                    for j, p in enumerate(ch):
                        B.add(mus, bell(p, "inner"), t, 0.055, -0.3 + 0.3 * j)
    n_stop = int(t_stop * sr)
    nf = int(0.25 * sr)
    gate = np.ones(mus.shape[1])
    gate[n_stop:n_stop + nf] = np.linspace(1, 0, nf)
    gate[n_stop + nf:] = 0
    mus *= gate[None]

    def lowpass(y, f):
        b, a = sig.butter(2, f / (sr / 2))
        return sig.lfilter(b, a, y)

    def bandpass(y, f0, f1):
        b, a = sig.butter(2, [f0 / (sr / 2), f1 / (sr / 2)], btype="band")
        return sig.lfilter(b, a, y)

    def pan_of(x):
        return float(np.clip(x / 14.0, -0.7, 0.7))

    # black balls: one whistle per volley, then a thud and a crack for each ball
    volleys = {}
    for b in st.balls:
        volleys.setdefault(round(b["t_hit"], 1), []).append(b)
    tf = st.t_fall_ball
    for th, group in volleys.items():
        n = int(tf * sr)
        tt = np.arange(n) / sr
        f = 1900 * np.exp(-tt / tf * 1.1) + 380
        y = np.sin(2 * np.pi * np.cumsum(f) / sr) * np.sin(np.pi * np.clip(tt / tf, 0, 1)) ** 0.6
        y *= np.linspace(0.3, 1.0, n)
        x = np.mean([b["x"] for b in group])
        t0 = th - tf
        if t0 < 0:
            y = y[int(-t0 * sr):]
            t0 = 0.0
        B.add(fx, y, t0, 0.045 * min(2.0, 1 + 0.15 * len(group)), pan_of(x))
    for b in st.balls:
        th = b["t_hit"]
        n = int(0.55 * sr)
        tt = np.arange(n) / sr
        f = 70 * np.exp(-tt * 5) + 38
        thud = np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-tt * 9)
        thud += 0.6 * lowpass(rng.standard_normal(n), 300) * np.exp(-tt * 18)
        crack = bandpass(rng.standard_normal(n), 1800, 6500) * np.exp(-tt * 34)
        crack[:int(0.004 * sr)] *= np.linspace(0, 1, int(0.004 * sr))
        g = 1.0 / math.sqrt(max(1, len(volleys[round(th, 1)])))
        B.add(fx, thud, th, 0.62 * g, pan_of(b["x"]))
        B.add(fx, crack, th, 0.20 * g, pan_of(b["x"]))
        for j in range(3):
            y, gg = B.impact_sound("floor", rng.uniform(8, 18), rng)
            B.add(fx, y, th + rng.uniform(0.08, 0.32), gg * 0.6 * g, pan_of(b["x"]) + rng.uniform(-0.1, 0.1))
    # a marble falls: a whoop down and a low bell; then the chute pop, the landing clack and its chime
    for i, (t0, _, c) in st.falls.items():
        n = int(0.55 * sr)
        tt = np.arange(n) / sr
        f = 820 * np.exp(-tt * 4.2) + 120
        y = np.sin(2 * np.pi * np.cumsum(f) / sr) * np.sin(np.pi * np.clip(tt / 0.55, 0, 1)) ** 0.7
        x = st.x_at(i, t0)
        B.add(fx, y, t0, 0.20, pan_of(x))
        B.add(fx, bell(40, "bass"), t0 + 0.05, 0.22, 0.0)
        tp = t0 + 0.72
        n = int(0.09 * sr)
        tt = np.arange(n) / sr
        pop = np.sin(2 * np.pi * np.cumsum(380 + 900 * tt / 0.09) / sr) * np.exp(-tt * 40)
        B.add(fx, pop, tp, 0.22, pan_of(S.pad_x(i)))
        tl = st.land[i]
        y, gg = B.impact_sound("ball", 9.0, rng)
        B.add(fx, y, tl, 0.9, pan_of(S.pad_x(i)))
        B.add(fx, bell(PAD_NOTES[i], "spark"), tl + 0.01, 0.20, pan_of(S.pad_x(i)))
        B.add(fx, bell(PAD_NOTES[i] - 12, "inner"), tl + 0.01, 0.10, pan_of(S.pad_x(i)))
    # the studio changes colour: a soft whoosh
    for r in range(1, len(S.VOLLEYS)):
        t0 = r * S.ROUND_LEN
        if t0 > st.t_win:
            break
        n = int(0.7 * sr)
        tt = np.arange(n) / sr
        nz = rng.standard_normal(n)
        y = bandpass(nz, 400, 3000) * np.sin(np.pi * tt / 0.7) ** 2
        B.add(fx, y, t0 - 0.25, 0.10, 0.0)
    # the treadmill: a low rumble and a soft tick as each row of tiles goes under the apron
    ns = mus.shape[1]
    ts = np.arange(ns) / sr
    speed = np.array([max(0.0, (st.s(t + 0.01) - st.s(t)) / 0.01) for t in np.arange(0, total + 3, 0.05)])
    sp = np.interp(ts, np.arange(len(speed)) * 0.05, speed) / S.V_SCROLL
    rum = lowpass(lowpass(rng.standard_normal(ns), 160), 160)
    rum = rum / np.abs(rum).max()
    fx[0] += 0.05 * rum * sp
    fx[1] += 0.05 * rum * sp
    t, k = 0.0, 0
    while t < min(total, st.t_win + 1.0):
        y = B.knock(1400 + 120 * (k % 2), 0.006, 0.2, 0.04)
        B.add(fx, y, t, 0.025 * float(np.interp(t, ts[::480], sp[::480])), 0.0)
        t += S.T / S.V_SCROLL
        k += 1
    # the win: a run up, a chord, a sparkle
    tw = st.t_win
    for j, p in enumerate([67, 71, 74, 79, 83, 86, 91]):
        B.add(fx, bell(p, "lead"), tw + 0.06 * j, 0.20, -0.45 + j * 0.15)
    for p in (55, 59, 62, 67, 71):
        B.add(fx, bell(p, "inner"), tw + 0.5, 0.16, 0.0)
    B.add(fx, bell(43, "bass"), tw + 0.5, 0.22, 0.0)
    for j, p in enumerate([91, 95, 98, 103]):
        B.add(fx, bell(p, "spark"), tw + 0.9 + 0.08 * j, 0.08, -0.4 + j * 0.25)
    # the pads flash in a chase: a soft bell for each
    for k in range(8):
        if k in st.land:
            tk = tw + 0.3 + k / 7.0
            B.add(fx, bell(PAD_NOTES[k], "spark"), tk, 0.05, pan_of(S.pad_x(k)))
    B.write_wav(wav, B.master(mus + fx, total))
