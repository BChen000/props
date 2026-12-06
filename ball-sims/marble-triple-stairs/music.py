"""The triple-staircase soundtrack: each lane plays its own line, one note per beat (in a round, the same tune
entering lane by lane).

Per beat and lane, hits are sorted from the lowest marble up: the first plays the lane's line (a bright lead bell in
front, a little softer further back), the second the chord's bass, more the chord's middle tones, so a crowded lane
sounds fuller. A held note (negative) is a soft sparkle an octave up. Lanes are panned apart; +-5% random level per
voice. The finale is a C chord with a sparkle run when the last marble lands. Sound design is in
../marble-raytrace-kit/bells.py (seeded, so the same timeline always renders to the same samples). Made from
../marble-twin-stairs/music.py.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "marble-raytrace-kit"))
import bells as B
from songs import VOICING

# ===================================================================== SETTINGS (shipped values)
SEED = 5                # this soundtrack's own generator (levels, pans, clack pitches); bells.py keeps seed 7
LANE_PAN = {2: -0.40, 1: 0.0, 0: 0.40}
LANE_GAIN = {2: 1.0, 1: 0.82, 0: 0.72}
VOICE_LEVEL = 0.30
FINALE = [(36, 0.50), (48, 0.55), (55, 0.36), (60, 0.40), (64, 0.34), (67, 0.32), (72, 0.38), (76, 0.30),
          (79, 0.26), (84, 0.20)]
FINALE_ARP = [72, 76, 79, 84, 88, 91, 96, 100]
PAD_S = 3.0
# ================================================================= END SETTINGS


def build(tl, song, out_wav):
    B.reset_rng()
    rng = np.random.default_rng(SEED)
    lines, chords = song["lines"], song["chords"]
    n_frames = tl["n_frames"]
    total = n_frames / tl["fps"]
    buf = np.zeros((2, int((total + PAD_S) * B.SR)))
    cache = {}

    def note(m, kind):
        if (m, kind) not in cache:
            cache[(m, kind)] = B.bell(B.mtof(m), kind=kind)
        return cache[(m, kind)]

    by_beat = {}
    for h in tl["hits"]:
        by_beat.setdefault(h["beat"], []).append(h)
    for b in sorted(by_beat):
        hs = by_beat[b]
        t = hs[0]["t"]
        v = VOICING[chords[b] if b < len(chords) else "C"]
        for lane in (2, 1, 0):
            line = lines[lane]
            mel = line[b] if b < len(line) else 84
            lh = sorted([h for h in hs if h["lane"] == lane], key=lambda h: -h["step"])
            for vi, h in enumerate(lh):
                pan = LANE_PAN[lane] + 0.04 * (h["step"] - 7.5) / 7.5
                if vi == 0:
                    if mel < 0:
                        m, kind, g = -mel + 12, "spark", 0.28
                    else:
                        m, kind, g = mel, "lead", 1.0
                    g *= LANE_GAIN[lane]
                elif vi == 1:
                    m, kind, g = v["bass"], "bass", 0.50
                else:
                    m, kind, g = v["mid"][(vi - 2) % 2], "inner", 0.24
                g *= 1.0 + rng.uniform(-0.05, 0.05)
                B.add(buf, note(m, kind), t, g * VOICE_LEVEL, pan)

    ft = tl["finale_t"]
    for m, g in FINALE:
        B.add(buf, note(m, "bass" if m < 55 else "inner"), ft, g * VOICE_LEVEL, rng.uniform(-0.3, 0.3))
    for i, m in enumerate(FINALE_ARP):
        B.add(buf, note(m, "spark"), ft + 0.04 + i * 0.05, 0.15 * VOICE_LEVEL, -0.4 + i * 0.11)

    for im in tl["impacts"]:
        pan = float(np.clip(-im["z"] / 14.0, -0.6, 0.6))
        y, g = B.impact_sound(im["kind"], im["speed"], rng)
        B.add(buf, y, im["t"], g, pan)

    B.write_wav(out_wav, B.master(buf, total))


if __name__ == "__main__":
    from songs import SONGS
    name = sys.argv[1] if len(sys.argv) > 1 else "three-blind-mice"
    d = os.path.join(HERE, "build", name)
    build(json.load(open(os.path.join(d, "timeline.json"))), SONGS[name], os.path.join(d, "music.wav"))
