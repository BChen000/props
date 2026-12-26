"""Soundtrack of a rule episode: every landing plays the next note of the song, as in ../marble-stairs-song/music.py
(lowest marble = melody, then bass, chord tones and sparkles), plus the sounds of the rule: thumps and scrapes when
steps drop, a run up when they come back, octaves and weight by marble size.
"""
import os
import sys

import numpy as np
import scipy.signal as sig

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "marble-raytrace-kit"))
import bells as B

# ===================================================================== SETTINGS
VOICE_LEVEL = 0.30
GAINS = [1.0, 0.55, 0.30, 0.26, 0.22, 0.17, 0.15, 0.13]
MAX_VOICES = 9          # a beat with more landings than this plays only so many
FINALE = {
    "C": ([(36, 0.55), (48, 0.60), (55, 0.40), (60, 0.42), (64, 0.36), (67, 0.34), (72, 0.40), (76, 0.30), (79, 0.26),
           (84, 0.20)], [72, 76, 79, 84, 88, 91, 96, 100]),
    "Em": ([(28, 0.50), (40, 0.62), (47, 0.42), (52, 0.46), (59, 0.36), (64, 0.40), (67, 0.32), (71, 0.30), (76, 0.28)],
           [64, 67, 71, 76, 79, 83, 88, 91]),
    "Am": ([(33, 0.50), (45, 0.62), (52, 0.42), (57, 0.46), (60, 0.38), (64, 0.40), (69, 0.40), (72, 0.30), (76, 0.28)],
           [69, 72, 76, 81, 84, 88, 93, 96]),
}
VOICING = {
    "C": dict(bass=48, inner=[64, 67, 60], sp=[84, 88, 91]),
    "F": dict(bass=41, inner=[69, 60, 65], sp=[89, 93, 84]),
    "G": dict(bass=43, inner=[59, 62, 67], sp=[86, 91, 83]),
    "G7": dict(bass=43, inner=[59, 65, 67], sp=[86, 89, 91]),
    "Am": dict(bass=45, inner=[60, 64, 69], sp=[84, 88, 93]),
    "Dm": dict(bass=50, inner=[62, 65, 69], sp=[86, 89, 93]),
    "D7": dict(bass=50, inner=[60, 66, 69], sp=[86, 90, 93]),
    "Em": dict(bass=40, inner=[59, 64, 67], sp=[88, 91, 83]),
    "B7": dict(bass=47, inner=[57, 63, 66], sp=[87, 90, 93]),
    "D": dict(bass=50, inner=[57, 62, 66], sp=[86, 90, 93]),
    "E7": dict(bass=40, inner=[59, 62, 68], sp=[83, 86, 92]),
    "A7": dict(bass=45, inner=[61, 64, 67], sp=[85, 88, 91]),
}
PAD_S = 0.5
# ================================================================= END SETTINGS


def _lp(x, f, order=2):
    return sig.lfilter(*sig.butter(order, f / (B.SR / 2)), x)


def thump(size, rng):
    """Something heavy lands: a falling low tone, a woody knock phones can play, and dust. size 0..1."""
    n = int((0.35 + 0.45 * size) * B.SR)
    t = np.arange(n) / B.SR
    f0 = 150 - 80 * size
    f = f0 * (0.55 + 0.45 * np.exp(-t / 0.05))
    y = np.sin(2 * np.pi * np.cumsum(f) / B.SR) * np.exp(-t / (0.09 + 0.16 * size))
    y += 0.5 * np.sin(2 * np.pi * 2.6 * np.cumsum(f) / B.SR) * np.exp(-t / 0.05)
    y += 0.55 * _lp(rng.standard_normal(n), 900) * np.exp(-t / (0.03 + 0.05 * size))
    y[:60] *= np.linspace(0, 1, 60)
    return y * np.minimum(1, (n - np.arange(n)) / 2000)


def scrape(dur, rng):
    """Stone sliding down: band noise that swells and falls in pitch."""
    n = int(dur * B.SR)
    u = np.arange(n) / n
    nz = rng.standard_normal(n)
    lo = sig.lfilter(*sig.butter(2, [180 / (B.SR / 2), 700 / (B.SR / 2)], btype="band"), nz)
    hi = sig.lfilter(*sig.butter(2, [700 / (B.SR / 2), 2200 / (B.SR / 2)], btype="band"), nz)
    y = (lo * u + 0.5 * hi * (1 - u)) * np.sin(np.pi * np.clip(u * 1.08, 0, 1)) ** 0.8
    return y * (1 + 0.5 * np.sin(2 * np.pi * 31 * u * dur))


def whoop(dur, rng):
    """A step shooting up: a soft rising tone."""
    n = int(dur * B.SR)
    u = np.arange(n) / n
    f = 170 * 2 ** (1.6 * u)
    return np.sin(2 * np.pi * np.cumsum(f) / B.SR) * np.sin(np.pi * u) ** 1.2 * 0.6


def sleigh(rng):
    """One shake of sleigh bells: nine small high jingles within 50 ms."""
    t = np.arange(int(0.25 * B.SR)) / B.SR
    y = np.zeros_like(t)
    for _ in range(9):
        d = rng.uniform(0, 0.05)
        y += np.where(t >= d, np.sin(2 * np.pi * rng.uniform(5200, 9800) * (t - d)) * np.exp(
            -np.maximum(t - d, 0) / rng.uniform(0.03, 0.09)), 0) * rng.uniform(0.3, 1)
    return y * 0.12


def powder(size, rng):
    """Snow bursting off a step: a short soft hiss."""
    n = int((0.10 + 0.22 * size) * B.SR)
    u = np.arange(n) / n
    y = sig.lfilter(*sig.butter(2, [1400 / (B.SR / 2), 7000 / (B.SR / 2)], btype="band"), rng.standard_normal(n))
    return y * np.minimum(1, u / 0.06) * (1 - u) ** 2.2 * (0.35 + 0.65 * size)


def pan(x, lo=0.0, hi=21.0):
    return float(np.clip(-0.42 + 0.77 * (x - lo) / (hi - lo), -0.6, 0.6))


def build(tl, song, out_wav):
    """song: melody (one MIDI note per beat; -n holds n, 0 rests), chords, finale, optional shift(r) -> semitones,
    thumps [(t, size, gain, pan)], scrapes [(t, dur, pan)], whoops [(t, dur, pan)], notes [(t, midi, gain, pan)],
    sleigh [(t, gain)], powder [(t, size, pan)],
    weight(r) -> thump (size, gain) for every landing, second (a note per beat for the second voice, before the bass)."""
    rng = B.reset_rng()
    mel, chords = song["melody"], song["chords"]
    n_frames = tl["n_frames"]
    buf = np.zeros((2, int((n_frames / tl["fps"] + PAD_S) * B.SR)))
    by = {}
    for h in tl["hits"]:
        by.setdefault(h["beat"], []).append(h)
    cache = {}

    def note(m, kind):
        if (m, kind) not in cache:
            cache[(m, kind)] = B.bell(B.mtof(m), kind=kind)
        return cache[(m, kind)]

    shift = song.get("shift")
    second = song.get("second")
    log = []
    for b in sorted(by):
        hs = sorted(by[b], key=lambda h: -h["x"])
        t = hs[0]["t"]
        m0 = mel[b] if b < len(mel) else 0
        ch = VOICING[chords[b] if b < len(chords) else chords[-1]]
        lead_shift = shift(hs[0]["r"]) if shift else 0
        voices = []
        for i, h in enumerate(hs[:MAX_VOICES]):
            vi = i if second is None else max(0, i - 1)         # 0 melody, 1 bass, 2-4 chord tones, then sparkles
            if second is not None and i == 1:
                m, kind, g = second[b], "lead", 0.80
            elif vi == 0:
                if m0 == 0:
                    m, kind, g = ch["sp"][b % 3], "spark", 0.24
                elif m0 < 0:
                    m, kind, g = -m0 + 12, "spark", 0.30
                else:
                    m, kind, g = m0, "lead", 1.0
                m += lead_shift
            elif vi == 1:
                m, kind, g = ch["bass"], "bass", GAINS[1]
            elif vi <= 4:
                m, kind, g = ch["inner"][vi - 2], "inner", GAINS[vi]
            else:
                m, kind, g = ch["sp"][(vi - 5) % 3] + 12 * ((vi - 5) // 3 % 2), "spark", GAINS[min(vi, 7)]
            g *= (1.0 + rng.uniform(-0.06, 0.06)) * VOICE_LEVEL * song.get("level", lambda b: 1.0)(b)
            p = pan(h["x"])
            if m < 58 and kind == "lead":       # a low melody note also rings an octave up, so phones play it
                B.add(buf, note(m, "bass"), t, g * 0.95, p)
                B.add(buf, note(m + 12, "lead"), t, g * 0.62, p)
                B.add(buf, note(m + 24, "inner"), t, g * 0.30, p)
            else:
                B.add(buf, note(m, kind), t, g, p)
            voices.append(m)
        if "weight" in song:
            for h in hs:
                w = song["weight"](h["r"])
                if w:
                    B.add(buf, thump(w[0], rng), h["t"], w[1], pan(h["x"]))
        log.append((b, round(t, 4), len(hs), voices))

    ft = tl["finale_t"]
    chord, arp = FINALE[song.get("finale", "C")]
    for m, g in chord:
        B.add(buf, note(m, "bass" if m < 55 else "lead"), ft, g * VOICE_LEVEL, rng.uniform(-0.3, 0.3))
    for i, m in enumerate(arp):
        B.add(buf, note(m, "spark"), ft + 0.035 + i * 0.045, 0.16 * VOICE_LEVEL, pan(21.0 - 3 * i))
    for t, size, g, p in song.get("thumps", []):
        B.add(buf, thump(size, rng), t, g, p)
    for t, d, p in song.get("scrapes", []):
        B.add(buf, scrape(d, rng), t, 0.16, p)
    for t, d, p in song.get("whoops", []):
        B.add(buf, whoop(d, rng), t, 0.10, p)
    for t, m, g, p in song.get("notes", []):
        B.add(buf, note(m, "lead"), t, g * VOICE_LEVEL, p)
    for t, g in song.get("sleigh", []):
        B.add(buf, sleigh(rng), t, g, 0.25)
    for t, size, p in song.get("powder", []):
        B.add(buf, powder(size, rng), t, 0.30, p)
    for im in tl["impacts"]:
        y, g = B.impact_sound(im["kind"], im["speed"], rng)
        if im["r"] != 1.0:                       # a small marble clicks higher and softer, a big one lower and louder
            y = sig.resample(y, max(8, int(len(y) * min(3.0, im["r"] ** 0.8))))
            g *= min(3.0, im["r"] ** 1.1)
        B.add(buf, y, im["t"], g, 0.25 - 0.04 * np.clip(im["z"], -8, 8))
    B.write_wav(out_wav, B.master(buf, n_frames / tl["fps"]))
    return log


def check(tl, song, log):
    """Every beat of the melody is played by the melody voice with the written note (held notes and rests sparkle)."""
    bad = []
    have = {r[0]: r for r in log}
    radii = {}
    for h in sorted(tl["hits"], key=lambda h: h["x"]):
        radii[h["beat"]] = h["r"]
    for b, m in enumerate(song["melody"]):
        if b not in have:
            bad.append(f"beat {b}: nothing lands")
            continue
        s = song["shift"](radii[b]) if song.get("shift") else 0
        v = have[b][3][0]
        want = m + s if m > 0 else (-m + 12 + s if m < 0 else None)
        if (want is not None and v != want) or (want is None and v - s not in VOICING[song["chords"][b]]["sp"]):
            bad.append(f"beat {b}: wrote {m}, played {v}")
    return bad
