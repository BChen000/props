"""The glass-fill soundtrack: a clack for every impact the sim logged (marble on marble, marble on the glass wall,
marble on the glass floor), pitched by marble size and loud by impact speed; a soft rush while each pour runs; a
whoosh for every slide to the next glass; a chime as each glass fills, one step higher each glass; and a quiet
music-box arpeggio underneath. Synthesized with numpy (../marble-raytrace-kit/bells.py for the bells and reverb).
"""
import os
import sys

import numpy as np
import scipy.signal as sig

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "marble-raytrace-kit"))
import bells as B

# ===================================================================== SETTINGS (shipped values)
SR = B.SR
MAX_EVENTS = 9000            # per glass: more impacts than this are thinned, louder, so the rush stays even
CLACK_LEVEL = 0.10
WALL_LEVEL = 0.07
RUSH_LEVEL = 0.05
WHOOSH_LEVEL = 0.10
CHIME_NOTES = [72, 74, 76, 79, 81, 84]          # one per glass, climbing
ARP = [(60, 64, 67, 72), (57, 60, 64, 69), (53, 57, 60, 65), (55, 59, 62, 67)]   # C, Am, F, G
ARP_STEP = 0.42
ARP_LEVEL = 0.05
# ================================================================= END SETTINGS


def clack(freq, decay, rng, dur=0.07):
    n = int(dur * SR)
    t = np.arange(n) / SR
    y = np.zeros(n)
    for k, (m, a) in enumerate(((1.0, 1.0), (2.76, 0.5), (5.4, 0.25))):
        y += a * np.sin(2 * np.pi * freq * m * (1 + 0.01 * rng.standard_normal()) * t) * np.exp(-t / (decay / (1 + k)))
    y += 0.3 * rng.standard_normal(n) * np.exp(-t / 0.002)
    return y


def build(sims, starts, total_s, out_wav):
    rng = np.random.default_rng(7)
    buf = np.zeros((2, int((total_s + 1.0) * SR)))
    for g, s in enumerate(sims):
        ev = np.fromfile(s["ev"], np.float32).reshape(-1, 6)
        if len(ev) == 0:
            continue
        keep = 1.0
        if len(ev) > MAX_EVENTS:
            idx = rng.choice(len(ev), MAX_EVENTS, replace=False)
            keep = len(ev) / MAX_EVENTS
            ev = ev[idx]
        size = s["r"]
        f0 = 2600 * (0.07 / size) ** 0.35          # smaller marbles click higher
        bank = [clack(f0 * rng.uniform(0.85, 1.2), 0.012 + 0.03 * size, rng) for _ in range(12)]
        glass = [clack(f0 * 1.9 * rng.uniform(0.9, 1.1), 0.05, rng, 0.18) for _ in range(6)]
        vol = (size / 0.25) ** 0.8 * keep ** 0.45
        for t, sp, kind, x, y, z in ev:
            tt = starts[g] + float(t)
            gain = min(1.0, float(sp) / 20.0) ** 1.3 * vol
            if kind == 0:
                B.add(buf, bank[rng.integers(12)], tt, gain * CLACK_LEVEL, float(x) * 0.3)
            else:
                B.add(buf, glass[rng.integers(6)], tt, gain * WALL_LEVEL, float(x) * 0.3)
        # rush: noise shaped by the event rate
        a, b = starts[g], starts[g] + s["nf"] / 30.0
        n0, n1 = int(a * SR), min(buf.shape[1], int(b * SR))
        rate, _ = np.histogram(ev[:, 0] + a, bins=max(1, int((b - a) * 20)), range=(a, b))
        env = np.interp(np.arange(n1 - n0) / SR + a, np.linspace(a, b, len(rate)), rate / max(1, rate.max()))
        noise = sig.lfilter(*sig.butter(2, [2500 / (SR / 2), 9000 / (SR / 2)], btype="band"), rng.standard_normal(n1 - n0))
        buf[:, n0:n1] += RUSH_LEVEL * min(1.0, size * 8) * env * noise
        # chime when the glass is full
        B.add(buf, B.bell(B.mtof(CHIME_NOTES[g % len(CHIME_NOTES)]), kind="lead"), b, 0.22, 0.0)
        B.add(buf, B.bell(B.mtof(CHIME_NOTES[g % len(CHIME_NOTES)] + 12), kind="spark"), b + 0.06, 0.10, 0.1)
        # whoosh for the slide to the next glass
        wn = int(1.1 * SR)
        w = sig.lfilter(*sig.butter(2, [300 / (SR / 2), 2500 / (SR / 2)], btype="band"), rng.standard_normal(wn))
        w *= np.sin(np.linspace(0, np.pi, wn)) ** 2
        B.add(buf, w, b + 0.5, WHOOSH_LEVEL, 0.0)
    # quiet music-box arpeggio
    cache = {}
    t, i = 0.2, 0
    while t < total_s - 0.3:
        ch = ARP[(i // 8) % len(ARP)]
        m = ch[i % 4] + (12 if (i // 4) % 2 else 0) + 12
        if m not in cache:
            cache[m] = B.bell(B.mtof(m), kind="spark")
        B.add(buf, cache[m], t, ARP_LEVEL, 0.25 * np.sin(i))
        t += ARP_STEP
        i += 1
    B.write_wav(out_wav, B.master(buf, total_s))
