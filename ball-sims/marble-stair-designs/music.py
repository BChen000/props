"""The soundtrack: every tile hit plays the next note of the song, plus catcher clacks, optional "pop" accents and a
finale chord. Sound design is ../marble-raytrace-kit/bells.py (seeded, so a song always renders the same samples).

At each beat the hits are sorted from the marble furthest down the stairs back up: the first plays the melody note,
the second the chord's bass, the next three chord tones, the rest sparkles (at most MAX_VOICES sound; the rest add
nothing). Each voice gets +-6% random level and is panned where its tile is on screen.
"""
import json
import os
import sys

import numpy as np
import scipy.signal as sig

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "marble-raytrace-kit"))
import bells as B
from songs import VOICING, GAINS

# ===================================================================== SETTINGS (shipped values)
VOICE_LEVEL = 0.30
MAX_VOICES = 8
FINALE = [(36, 0.55), (48, 0.60), (55, 0.40), (60, 0.42), (64, 0.36), (67, 0.34), (72, 0.40), (76, 0.30),
          (79, 0.26), (84, 0.20)]
FINALE_ARP = [72, 76, 79, 84, 88, 91, 96, 100]
POP_LEVEL = 0.22        # the cork "pop" on flash beats
PAD_S = 0.5
# ================================================================= END SETTINGS


def pop_sound():
    """A short cork pop: a falling sine chirp with a noisy click."""
    n = int(0.09 * B.SR)
    t = np.arange(n) / B.SR
    f = 300 + 1500 * np.exp(-t / 0.012)
    y = np.sin(2 * np.pi * np.cumsum(f) / B.SR) * np.exp(-t / 0.022)
    nz = B.rng.standard_normal(n) * np.exp(-t / 0.003)
    y += 0.5 * sig.lfilter(*sig.butter(2, [1500 / (B.SR / 2), 6000 / (B.SR / 2)], btype="band"), nz)
    return y / np.abs(y).max()


def build(tl, song, D, out_wav):
    rng = B.reset_rng()
    melody, chords = song["melody"], song["chords"]
    n_frames = tl["n_frames"]
    dur = n_frames / tl["fps"] + PAD_S
    buf = np.zeros((2, int(dur * B.SR)))
    by_beat = {}
    for h in tl["hits"]:
        by_beat.setdefault(h["beat"], []).append(h)
    cache = {}
    pans = [D.pan(k) for k in range(D.T)]

    def note(m, kind):
        if (m, kind) not in cache:
            cache[(m, kind)] = B.bell(B.mtof(m), kind=kind)
        return cache[(m, kind)]

    log = []
    for b in sorted(by_beat):
        hs = sorted(by_beat[b], key=lambda h: -h["tile"])[:MAX_VOICES]
        t = hs[0]["t"]
        mel = melody[b] if b < len(melody) else 84
        ch = VOICING[chords[b] if b < len(chords) else "C"]
        voices = []
        for vi, h in enumerate(hs):
            if vi == 0:
                if mel == 0:
                    m, kind, g = ch["sp"][b % 3], "spark", 0.24
                elif mel < 0:
                    m, kind, g = -mel + 12, "spark", 0.30
                else:
                    m, kind, g = mel, "lead", 1.0
            elif vi == 1:
                m, kind, g = ch["bass"], "bass", GAINS[1]
            elif vi <= 4:
                m, kind, g = ch["inner"][vi - 2], "inner", GAINS[vi]
            else:
                m, kind, g = ch["sp"][(vi - 5) % 3], "spark", GAINS[min(vi, 7)]
            g *= 1.0 + rng.uniform(-0.06, 0.06)
            B.add(buf, note(m, kind), t, g * VOICE_LEVEL, pans[h["tile"]])
            voices.append(m)
        log.append((b, round(t, 4), len(by_beat[b]), voices))

    if tl.get("flashes"):
        y = pop_sound()
        for t in tl["flashes"]:
            B.add(buf, y, t + 0.004, POP_LEVEL, 0.0)

    ft = tl["finale_t"]
    for m, g in FINALE:
        B.add(buf, note(m, "bass" if m < 55 else "lead"), ft, g * VOICE_LEVEL, rng.uniform(-0.3, 0.3))
    for i, m in enumerate(FINALE_ARP):
        k = min(D.T - 1, int(round(i * (D.T - 1) / (len(FINALE_ARP) - 1))))
        B.add(buf, note(m, "spark"), ft + 0.035 + i * 0.045, 0.16 * VOICE_LEVEL, pans[D.T - 1 - k])

    for im in tl["impacts"]:
        y, g = B.impact_sound(im["kind"], im["speed"], rng)
        x, _, _ = D.project(np.array([im["x"], im.get("y", 1.6), im["z"]]))
        B.add(buf, y, im["t"], g, float(np.clip((x / D.W - 0.5) * 1.2, -0.6, 0.6)))

    B.write_wav(out_wav, B.master(buf, n_frames / tl["fps"]))
    return log
