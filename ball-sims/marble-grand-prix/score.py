"""The Marble Pop Grand Prix score (original). Reads build/plan.json and the race, writes build/music.wav and stems.

Cues: lofi intro in the marble girl's room (88 BPM, F major) -> drop into the main theme at the hero shot (128.8 BPM,
Royal Road IVmaj7-V7-iii7-vi7 in F) -> tour groove -> 'meet the marbles' bounce with a bell per marble -> D-minor
tension under the start lights -> race (32-bar song forms with breakdowns and builds; drop as Golden Nugget takes
the lead; build into the final lap at bar 160 and a key change to G) -> suspense on the kerb strike, tape stop at the
stall, heartbeat while it rolls back -> victory hit when Ocean Wave wins -> 'waiting for Bubblegum' -> rescue ->
dreamy slow-motion replay (D minor, ends on D7) -> podium anthem in G -> lofi outro back in her room.
"""
import json
import math
import sys

import numpy as np
import soundfile as sf
from pedalboard import Pedalboard, Compressor, Limiter

import synth as S
from synth import SR, nsamp
from timing import Race

# ------------------------------------------------------------------ harmony
CH = {
    "Bbmaj9": (34, [62, 65, 69, 72]), "C9": (36, [64, 67, 70, 74]), "Am7": (33, [64, 67, 69, 72]),
    "Dm9": (38, [65, 69, 72, 76]), "Gm9": (31, [65, 69, 70, 74]), "Csus": (36, [65, 67, 70, 72]),
    "Fmaj9": (41, [64, 67, 69, 72]), "Dm": (38, [62, 65, 69]), "Bb": (34, [62, 65, 70]), "Gm": (31, [62, 67, 70]),
    "A": (33, [61, 64, 69]), "A7": (33, [61, 64, 67, 69]), "A7sus": (33, [62, 64, 67, 69]),
    "D7sus": (38, [62, 67, 69, 72]), "D7": (38, [62, 66, 69, 72]), "Gmaj9": (43, [66, 69, 71, 74]),
    "Cmaj9": (36, [64, 67, 71, 74]), "Em9": (40, [66, 67, 71, 74]),
}
ROYAL = ["Bbmaj9", "C9", "Am7", "Dm9"]
CLIMB = ["Gm9", "Am7", "Bbmaj9", "Csus"]
BREAK = ["Dm9", "Bbmaj9", "Gm9", "Csus"]
# hook: (bar, step16, dur16, midi) over ROYAL x2
HOOK = [(0, 0, 2, 69), (0, 2, 2, 72), (0, 4, 2, 74), (0, 6, 4, 77), (0, 10, 2, 74), (0, 12, 4, 72),
        (1, 0, 2, 72), (1, 2, 2, 74), (1, 4, 2, 76), (1, 6, 4, 79), (1, 10, 2, 77), (1, 12, 4, 76),
        (2, 0, 2, 76), (2, 2, 2, 77), (2, 4, 2, 79), (2, 6, 4, 81), (2, 10, 2, 79), (2, 12, 4, 77),
        (3, 0, 3, 77), (3, 3, 3, 74), (3, 6, 2, 72), (3, 8, 8, 74),
        (4, 0, 2, 69), (4, 2, 2, 72), (4, 4, 2, 74), (4, 6, 4, 77), (4, 10, 2, 81), (4, 12, 4, 79),
        (5, 0, 2, 79), (5, 2, 2, 77), (5, 4, 2, 76), (5, 6, 4, 79), (5, 10, 2, 84), (5, 12, 4, 82),
        (6, 0, 3, 81), (6, 3, 3, 79), (6, 6, 2, 76), (6, 8, 2, 79), (6, 10, 2, 81), (6, 12, 4, 84),
        (7, 0, 4, 86), (7, 4, 2, 81), (7, 6, 2, 77), (7, 8, 8, 74)]
CLIMB_MEL = [(0, 0, 4, 70), (0, 4, 4, 74), (0, 8, 8, 77), (1, 0, 4, 72), (1, 4, 4, 76), (1, 8, 8, 79),
             (2, 0, 4, 74), (2, 4, 4, 77), (2, 8, 8, 81), (3, 0, 8, 79), (3, 8, 4, 77), (3, 12, 4, 76),
             (4, 0, 4, 70), (4, 4, 4, 74), (4, 8, 8, 77), (5, 0, 4, 72), (5, 4, 4, 76), (5, 8, 8, 79),
             (6, 0, 4, 74), (6, 4, 4, 77), (6, 8, 8, 81), (7, 0, 4, 79), (7, 4, 4, 81), (7, 8, 8, 84)]
FUNK = [(0, 3, 0), (3, 1, 12), (4, 2, 0), (6, 1, 12), (7, 1, 0), (8, 2, 0), (10, 2, 12), (12, 1, 7), (13, 1, 0),
        (14, 2, 12)]
DISCO = [(2 * k, 2, 0 if k % 2 == 0 else 12) for k in range(8)]
PULSE8 = [(2 * k, 2, 0) for k in range(8)]


def tr(notes, semis):
    return [(b, s, d, m + semis) for (b, s, d, m) in notes]


class Grid:
    def __init__(self, t0, bar, swing=0.0):
        self.t0, self.bar, self.sw = t0, bar, swing

    def t(self, bar, step=0.0):
        st = self.bar / 16
        x = self.t0 + bar * self.bar + step * st
        if self.sw and int(round(step)) % 2 == 1 and abs(step - round(step)) < 1e-6:
            x += self.sw * st
        return x



ROUTE = dict(kick=("drums", -6.3, 0.0), snare=("drums", -1.1, 0.10), clap=("drums", 8.7, 0.12),
             hats=("drums", 4.4, 0.0), perc=("drums", 1.5, 0.05), cym=("drums", 5.9, 0.0),
             bass=("bass", -3.4, 0.0), keys=("keys", -1.2, 0.2), pad=("pads", 0.3, 0.22),
             strings=("pads", 0.3, 0.28), brass=("pads", 3.9, 0.12), lead=("lead", -1.1, 0.16),
             pluck=("pluck", 3.7, 0.18), bells=("bells", -1.7, 0.3), fx=("fx", -1.8, 0.12),
             lo_keys=("lofi", -1.5, 0.18), lo_bass=("lofi", -10.3, 0.0), lo_bells=("lofi", -2.7, 0.32),
             lo_kick=("lofi_drums", -5.7, 0.0), lo_snare=("lofi_drums", -1.3, 0.08), lo_hats=("lofi_drums", 9.0, 0.0),
             vinyl=("lofi_drums", -0.2, 0.0))


class Mix:
    def __init__(self, total):
        self.n = nsamp(total + 3.0)
        self.st = {}
        self.kicks = {}
        self.mutes = []
        self.cue = []

    def stem(self, name):
        if name not in self.st:
            self.st[name] = np.zeros((2, self.n), np.float32)
        return self.st[name]

    def add(self, name, sig, t, gain=1.0, pan=0.0):
        if sig.ndim == 1:
            sig = S.pan2(sig, pan)
        i0 = nsamp(t) if t >= 0 else -nsamp(-t)
        if i0 < 0:
            sig = sig[:, -i0:]
            i0 = 0
        m = min(sig.shape[1], self.n - i0)
        if m > 0:
            bus, gdb, snd = ROUTE[name]
            x = (sig[:, :m] * gain * 10 ** (gdb / 20)).astype(np.float32)
            self.stem(bus)[:, i0:i0 + m] += x
            if snd > 0:
                self.stem("send")[:, i0:i0 + m] += x * snd


# ------------------------------------------------------------------ drum kit
class Kit:
    def __init__(self):
        self.kick = S.kick()
        self.kick_l = S.kick("lofi")
        self.snare = S.snare()
        self.snare_l = S.snare("lofi")
        self.clap = S.clap()
        self.ch = [S.hat() for _ in range(4)]
        self.ch_l = [S.hat(kind="lofi") for _ in range(3)]
        self.oh = S.hat(True)
        self.shk = [S.shaker() for _ in range(3)]
        self.ride = S.ride()
        self.crash = S.crash()
        self.toms = [S.tom(f) for f in (196, 147, 110)]
        self.rim = S.rim()


K = None
HAT_ACC = [0.75, 0.3, 0.55, 0.3, 0.7, 0.3, 0.55, 0.35, 0.75, 0.3, 0.55, 0.3, 0.7, 0.3, 0.6, 0.4]


def drums(M, g, b0, nb, style, fill=True, crash0=True, vel=1.0, lofi=False, sc_name="main"):
    kicks = M.kicks.setdefault(sc_name, [])
    rng = S.rng()
    for b in range(b0, b0 + nb):
        last = fill and (b - b0) % 8 == 7
        if style in ("full", "groove", "final", "climb"):
            for s in (0, 4, 8, 12):
                M.add("kick", K.kick, g.t(b, s), 0.95 * vel)
                kicks.append(g.t(b, s))
            for s in (4, 12):
                M.add("clap", K.clap, g.t(b, s) + 0.002, 0.55 * vel)
                M.add("snare", K.snare, g.t(b, s), 0.5 * vel)
            for s in range(16):
                if style == "groove" and s % 2 == 0:
                    continue
                a = HAT_ACC[s] * (0.9 + 0.2 * rng.random())
                M.add("hats", K.ch[rng.integers(4)], g.t(b, s), 0.32 * a * vel, pan=0.25)
            if style in ("full", "final"):
                for s in (2, 6, 10, 14):
                    M.add("hats", K.oh, g.t(b, s), 0.22 * vel, pan=0.2)
            if style == "groove":
                M.add("hats", K.oh, g.t(b, 14), 0.2 * vel, pan=0.2)
            for s in range(16):
                M.add("perc", K.shk[rng.integers(3)], g.t(b, s) + 0.003 * rng.random(),
                      (0.16 if s % 2 else 0.1) * vel, pan=-0.35)
            if style in ("final", "climb"):
                for s in (0, 4, 8, 12):
                    M.add("hats", K.ride, g.t(b, s), 0.16 * vel, pan=0.3)
            if last:
                drum_fill(M, g, b, vel)
        elif style == "bounce":
            for s in (0, 8, 10):
                M.add("kick", K.kick, g.t(b, s), 0.85 * vel * (0.7 if s == 10 else 1))
                kicks.append(g.t(b, s))
            for s in (4, 12):
                M.add("clap", K.clap, g.t(b, s), 0.5 * vel)
            for s in range(0, 16, 2):
                M.add("hats", K.ch[rng.integers(4)], g.t(b, s + 1 if s % 4 == 2 else s), 0.22 * vel, pan=0.25)
            for s in range(16):
                M.add("perc", K.shk[rng.integers(3)], g.t(b, s), (0.14 if s % 2 else 0.08) * vel, pan=-0.35)
            if (b - b0) % 4 == 3:
                M.add("perc", K.rim, g.t(b, 14), 0.25 * vel, pan=0.4)
        elif style == "lofi":
            for s in (0, 7, 10):
                M.add("kick", K.kick_l, g.t(b, s), (0.8 if s == 0 else 0.55) * vel)
                kicks.append(g.t(b, s))
            for s in (4, 12):
                M.add("snare", K.snare_l, g.t(b, s) + 0.018, 0.5 * vel)
            for s in range(0, 16, 2):
                M.add("hats", K.ch_l[rng.integers(3)], g.t(b, s) + (0.012 if s % 4 == 2 else 0.0),
                      (0.2 if s % 4 == 0 else 0.13) * vel, pan=0.2)
        elif style == "break":
            for s in range(0, 16, 2):
                M.add("perc", K.shk[rng.integers(3)], g.t(b, s), 0.09 * vel, pan=-0.3)
        if crash0 and b == b0:
            M.add("cym", K.crash, g.t(b, 0), 0.4 * vel)


def drum_fill(M, g, b, vel=1.0):
    for k, s in enumerate((12, 13, 14, 15)):
        M.add("snare", K.snare, g.t(b, s), (0.25 + 0.12 * k) * vel)
    for k, s in enumerate((12.0, 13.0, 14.0, 15.0)):
        M.add("perc", K.toms[min(k // 2 + 1, 2)], g.t(b, s) + 0.001, 0.25 * vel, pan=(0.3 - 0.2 * k))


def snare_roll(M, g, b0, nb, v0=0.15, v1=0.75):
    """Accelerating roll: 8ths, then 16ths, then 32nds in the last bar."""
    total = nb * 16
    for b in range(b0, b0 + nb):
        rel = b - b0
        if rel < nb - 2:
            steps = np.arange(0, 16, 4 if rel < nb - 3 else 2)
        elif rel == nb - 2:
            steps = np.arange(0, 16, 1)
        else:
            steps = np.arange(0, 15.5, 0.5)
        for s in steps:
            x = (rel * 16 + s) / total
            if rel == nb - 1 and s >= 12.0:
                continue
            M.add("snare", K.snare, g.t(b, s), v0 + (v1 - v0) * x ** 1.5)


# ------------------------------------------------------------------ pitched parts
def chord_of(name, semis=0):
    bass, v = CH[name]
    return bass + semis, [m + semis for m in v]


def bassline(M, g, b0, prog, pattern, nb, semis=0, vel=0.9, style="funk"):
    for b in range(b0, b0 + nb):
        root, _ = chord_of(prog[(b - b0) % len(prog)], semis)
        for (s, d, iv) in pattern:
            M.add("bass", S.bass_note(root + iv, d * g.bar / 16 * 0.92, vel * (1.0 if s % 4 == 0 else 0.85),
                                      style), g.t(b, s))


def keys(M, g, b0, prog, nb, pattern="offbeat", semis=0, vel=0.6, lofi=False, stem="keys"):
    pats = {"offbeat": [(2, 1.5), (6, 1.5), (10, 1.5), (14, 1.5)],
            "funk": [(0, 2), (3, 1), (6, 2), (10, 2), (13, 1.5)],
            "whole": [(0, 15.5)],
            "lofi": [(0, 7), (7, 1), (10, 5.5)],
            "lofi_slow": [(0, 15)]}
    for b in range(b0, b0 + nb):
        _, voi = chord_of(prog[(b - b0) % len(prog)], semis)
        for (s, d) in pats[pattern]:
            for k, m in enumerate(voi):
                sig = S.ep_note(m, d * g.bar / 16, vel * (0.85 + 0.15 * S.rng().random()), lofi=lofi)
                M.add(stem, sig, g.t(b, s) + 0.004 * k * (2 if lofi else 1), 0.32,
                      pan=(-0.25 + 0.5 * k / max(len(voi) - 1, 1)))


def pad(M, g, b0, prog, nb, semis=0, cut=2200.0, gain=0.5, stem="pad", att=0.25, octave=0, vib=0.0,
        cut_ramp=None):
    for b in range(b0, b0 + nb):
        _, voi = chord_of(prog[(b - b0) % len(prog)], semis)
        dur = g.bar + 0.05
        ce = None
        if cut_ramp is not None:
            n = nsamp(dur + 0.6)
            x0 = (b - b0) / nb
            x1 = (b - b0 + 1) / nb
            ce = np.interp(np.arange(n), [0, nsamp(dur)], [cut_ramp[0] + (cut_ramp[1] - cut_ramp[0]) * x0 ** 2,
                                                           cut_ramp[0] + (cut_ramp[1] - cut_ramp[0]) * x1 ** 2]) / cut
        sig = S.supersaw([m + 12 * octave for m in voi], dur, cut=cut, att=att, rel=0.5, vib=vib, cut_env=ce)
        M.add(stem, sig, g.t(b, 0), gain)


def arps(M, g, b0, prog, nb, semis=0, vel=0.55, up=12):
    for b in range(b0, b0 + nb):
        _, voi = chord_of(prog[(b - b0) % len(prog)], semis)
        seq = voi + [voi[0] + 12]
        order = [0, 1, 2, 3, 4, 3, 2, 1]
        for s in range(16):
            m = seq[order[s % 8] % len(seq)] + up - 12
            M.add("pluck", S.pluck(m, g.bar / 16 * 0.8, vel * (1.0 if s % 4 == 0 else 0.75)), g.t(b, s), 0.5,
                  pan=(0.45 if s % 2 else -0.45))


def brass(M, g, b0, prog, nb, semis=0, gain=0.45, hits=((0, 2), (3, 1))):
    for b in range(b0, b0 + nb):
        _, voi = chord_of(prog[(b - b0) % len(prog)], semis)
        for (s, d) in hits:
            dur = d * g.bar / 16
            n = nsamp(dur + 0.3)
            t = np.arange(n) / SR
            ce = (0.35 + 0.95 * np.minimum(1, t / 0.035) * np.exp(-np.maximum(t - 0.035, 0) / 0.18)) + 0.2
            sig = S.supersaw([m + 12 for m in voi], dur, voices=5, detune=0.12, cut=2800, att=0.012, rel=0.12,
                             cut_env=ce, res=0.1)
            M.add("brass", sig, g.t(b, s), gain)


def lead(M, g, b0, notes, semis=0, gain=1.0, cut=5200.0, stem="lead", vib=0.012, bells=0.0):
    if not notes:
        return
    t0, sig = S.lead_phrase(tr(notes, semis), g.t(b0), g.bar, cut=cut, vib=vib)
    M.add(stem, sig, t0, gain)
    if bells:
        for (b, s, d, m) in notes:
            M.add("bells", S.glock(m + semis + 12, d * g.bar / 16, 0.7), g.t(b0 + b, s), bells, pan=0.15)


def glock_line(M, g, b0, notes, semis=0, gain=0.6, octave=0, vel=0.8):
    for (b, s, d, m) in notes:
        M.add("bells", S.glock(m + semis + 12 * octave, d * g.bar / 16, vel), g.t(b0 + b, s), gain, pan=0.1)


# ------------------------------------------------------------------ the cues
def section(M, g, b0, nb, kind, semis=0, hook_half=0):
    """One race section of nb bars starting at bar b0 on grid g."""
    if kind in ("A", "A2", "FINAL"):
        drums(M, g, b0, nb, "final" if kind == "FINAL" else "full")
        bassline(M, g, b0, ROYAL, FUNK, nb, semis)
        keys(M, g, b0, ROYAL, nb, "offbeat", semis, 0.55)
        pad(M, g, b0, ROYAL, nb, semis, cut=2000, gain=0.32)
        notes = [n for n in HOOK if n[0] < nb]
        lead(M, g, b0, notes, semis, gain=1.0, bells=0.22 if kind != "A" else 0.0)
        if kind in ("A2", "FINAL"):
            brass(M, g, b0, ROYAL, nb, semis, gain=0.4)
        if kind == "FINAL":
            pad(M, g, b0, ROYAL, nb, semis, cut=3200, gain=0.3, stem="strings", att=0.35, octave=1, vib=0.004)
            for b in range(b0 + 4, b0 + nb, 4):
                M.add("cym", K.crash, g.t(b), 0.3)
    elif kind in ("B", "B2"):
        drums(M, g, b0, nb, "groove")
        bassline(M, g, b0, ROYAL, DISCO, nb, semis)
        keys(M, g, b0, ROYAL, nb, "funk", semis, 0.6)
        pad(M, g, b0, ROYAL, nb, semis, cut=1500, gain=0.3)
        arps(M, g, b0, ROYAL, nb, semis, vel=0.5 if kind == "B" else 0.6)
        if kind == "B2":
            glock_line(M, g, b0 + 4, [n for n in HOOK if n[0] < 4], semis, gain=0.35, octave=1, vel=0.6)
    elif kind == "C":
        drums(M, g, b0, nb, "climb")
        bassline(M, g, b0, CLIMB, [(0, 6, 0), (6, 2, 12), (8, 6, 0), (14, 2, 7)], nb, semis)
        keys(M, g, b0, CLIMB, nb, "whole", semis, 0.5)
        pad(M, g, b0, CLIMB, nb, semis, cut=2600, gain=0.34, stem="strings", att=0.3, vib=0.004)
        lead(M, g, b0, [n for n in CLIMB_MEL if n[0] < nb], semis, gain=0.8, cut=3800, bells=0.3)
    elif kind == "D":
        drums(M, g, b0, nb, "break", crash0=False)
        for b in range(b0, b0 + nb):
            root, _ = chord_of(BREAK[(b - b0) % 4], semis)
            M.add("bass", S.bass_note(root, g.bar * 0.98, 0.8, "sub"), g.t(b))
        keys(M, g, b0, BREAK, nb, "whole", semis, 0.42)
        pad(M, g, b0, BREAK, nb, semis, cut=900, gain=0.42, cut_ramp=(700, 2600))
        glock_line(M, g, b0, [n for n in HOOK if n[0] < min(nb, 4) and n[1] % 4 == 0], semis, gain=0.45, octave=1)
    elif kind == "E":
        # build: pulse bass, kicks on the beat in the second half, roll in the last 4 bars, riser, silence on beat 4
        half = nb // 2
        bassline(M, g, b0, CLIMB, PULSE8, nb, semis, vel=0.75)
        pad(M, g, b0, CLIMB, nb, semis, cut=800, gain=0.42, cut_ramp=(500, 7000))
        arps(M, g, b0 + half, CLIMB, nb - half, semis, vel=0.45)
        kk = M.kicks.setdefault("main", [])
        for b in range(b0 + half, b0 + nb - 1):
            for s in (0, 4, 8, 12):
                M.add("kick", K.kick, g.t(b, s), 0.8)
                kk.append(g.t(b, s))
        for s in (0, 4, 8):
            M.add("kick", K.kick, g.t(b0 + nb - 1, s), 0.85)
            kk.append(g.t(b0 + nb - 1, s))
        snare_roll(M, g, b0 + nb - 4, 4)
        r = S.riser(4 * g.bar - g.bar / 4)
        M.add("fx", r, g.t(b0 + nb - 4), 0.5)
        M.mutes.append((g.t(b0 + nb - 1, 12), g.t(b0 + nb)))


def cue_lofi(M, g, nb, prog, melody, drums_from=1, end_ring=False):
    for b in range(nb):
        _, voi = chord_of(prog[b % len(prog)])
        pat = [(0, 7), (7, 1), (10, 5.5)] if not (end_ring and b == nb - 1) else [(0, 16)]
        for (s, d) in pat:
            for k, m in enumerate(voi):
                sig = S.ep_note(m, d * g.bar / 16, 0.62 * (0.85 + 0.15 * S.rng().random()), lofi=True)
                M.add("lo_keys", sig, g.t(b, s) + 0.008 * k, 0.32, pan=(-0.25 + 0.5 * k / max(len(voi) - 1, 1)))
        root, _ = chord_of(prog[b % len(prog)])
        M.add("lo_bass", S.bass_note(root + 12, g.bar * 0.45, 0.75, "lofi"), g.t(b, 0))
        if not (end_ring and b == nb - 1):
            M.add("lo_bass", S.bass_note(root + 12 + (7 if b % 2 else 0), g.bar * 0.3, 0.6, "lofi"), g.t(b, 10))
    kk = M.kicks.setdefault("lofi", [])
    for b in range(drums_from, nb - (1 if end_ring else 0)):
        for s in (0, 7, 10):
            M.add("lo_kick", K.kick_l, g.t(b, s), 0.8 if s == 0 else 0.55)
            kk.append(g.t(b, s))
        for s in (4, 12):
            M.add("lo_snare", K.snare_l, g.t(b, s) + 0.018, 0.5)
        for s in range(0, 16, 2):
            M.add("lo_hats", K.ch_l[S.rng().integers(3)], g.t(b, s) + (0.012 if s % 4 == 2 else 0.0),
                  0.2 if s % 4 == 0 else 0.13, pan=0.2)
    for (b, s, d, m) in melody:
        M.add("lo_bells", S.glock(m, d * g.bar / 16, 0.75), g.t(b, s), 0.55, pan=0.1)
    M.add("vinyl", S.vinyl(nb * g.bar + 1.5), g.t(0) - 0.3, 0.45)


def build(plan_path="build/plan.json"):
    global K
    K = Kit()
    P = json.load(open(plan_path))
    segs = {}
    for s in P["segments"]:
        segs.setdefault(s["kind"], s)
    T = lambda k: (segs[k]["v0"] / 30.0, segs[k]["v1"] / 30.0)
    BAR, LBAR = P["bar"], P["lofi_bar"]
    total = P["total"]
    M = Mix(total)
    race = Race()
    r0, r1 = T("race")
    M.race0 = r0
    vt = lambda sim: r0 + (sim - P["t_go"])
    M.cue = [(0.0, 0.0), (T("tour")[0] + 8 * BAR, -1.5), (T("teams")[0], -2.5),
             (T("grid")[0], -2.0), (T("race")[0], 0.0), (T("replay")[0], -2.5), (T("podium")[0], -0.8),
             (T("girl_out")[0], -1.0)]
    t_cut = T("tour")[0]
    # ---- 2. pre-race: title drop, tour, teams
    g = Grid(t_cut, BAR)
    M.add("fx", S.impact(2.5), t_cut, 0.6)
    section(M, g, 0, 8, "A")
    section(M, g, 8, 7, "B")
    tb0 = 15
    drums(M, g, tb0, 16, "bounce", crash0=True, vel=0.95)
    bassline(M, g, tb0, ROYAL, [(0, 2, 0), (3, 1, 12), (6, 2, 7), (8, 2, 0), (11, 1, 12), (14, 2, 7)], 16,
             style="funk", vel=0.8)
    keys(M, g, tb0, ROYAL, 16, "offbeat", 0, 0.5)
    pad(M, g, tb0, ROYAL, 16, 0, cut=1600, gain=0.26)
    for c, card in enumerate(segs["teams"]["cards"]):
        b = tb0 + c
        _, voi = chord_of(ROYAL[c % 4])
        lift = 12 * (c // 8)
        for k, s in enumerate((0, 1, 2)):
            M.add("bells", S.glock(voi[1 + k] + lift, 0.3, 0.8), g.t(b, s), 0.5, pan=-0.2 + 0.2 * k)
        M.add("fx", S.whoosh(0.35, 1200, 5000), g.t(b) - 0.12, 0.12)
    # ---- 3. grid + lights tension (D minor), lights out = race bar 0
    gb0 = 31
    seq = ["Dm", "Dm", "Bb", "Gm", "A"]
    for b in range(gb0, gb0 + 5):
        root, voi = chord_of(seq[b - gb0])
        M.add("bass", S.bass_note(root, BAR * 0.98, 0.7, "sub"), g.t(b))
        for s in range(0, 16, 2):
            M.add("bass", S.bass_note(root + 12, BAR / 8 * 0.7, 0.45, "funk"), g.t(b, s))
        sig = S.supersaw(voi, BAR + 0.05, cut=700 + 500 * (b - gb0), att=0.3, rel=0.4)
        M.add("strings", sig, g.t(b), 0.5)
        for s in (0, 8):
            M.add("fx", S.heartbeat(), g.t(b, s), 0.55)
    lights = segs["lights"]["lights"]
    for k, ton in enumerate(lights["on"]):
        M.add("fx", S.pan2(beep(440.0, 0.22)), ton, 0.35)
        _, voi = chord_of(["Dm", "Bb", "Gm", "A", "A7"][k])
        M.add("brass", S.supersaw([m + 12 for m in voi], BEATS(BAR, 1.6), voices=5, cut=1500 + 600 * k, att=0.01,
                                  rel=0.2), ton, 0.22 + 0.04 * k)
    snare_roll(M, g, gb0 + 3, 2, 0.1, 0.55)
    M.add("fx", S.riser(BAR * 2.5), lights["out"] - BAR * 2.5, 0.45)
    M.add("fx", S.pan2(beep(880.0, 0.45)), lights["out"], 0.4)
    # ---- 4. race (grid origin = lights out)
    gr = Grid(r0, BAR)
    M.add("fx", S.impact(2.5), r0, 0.65)
    plan_r = [(0, 8, "A"), (8, 8, "B"), (16, 8, "C"), (24, 8, "A2"), (32, 8, "B2"), (40, 5, "D"), (45, 8, "E"),
              (53, 8, "A"), (61, 8, "A2"), (69, 8, "B"), (77, 8, "C"), (85, 8, "A2"), (93, 8, "D"), (101, 8, "E"),
              (109, 8, "A"), (117, 8, "B2"), (125, 8, "C"), (133, 8, "A2"), (141, 8, "B"), (149, 3, "D"),
              (152, 8, "E")]
    prev = None
    for (b0, nb, kind) in plan_r:
        section(M, gr, b0, nb, kind)
        if prev == "E":
            M.add("fx", S.impact(2.2), gr.t(b0), 0.4)
        prev = kind
    t_kerb = vt(318.40)
    t_stall = vt(321.40)
    t_win = vt(325.22)
    fin_bars = int(math.ceil((t_kerb - gr.t(160)) / BAR))
    section(M, gr, 160, fin_bars, "FINAL", semis=2)
    M.add("fx", S.impact(2.5), gr.t(160), 0.5)
    # lap accents: a crash on the beat nearest each leader crossing
    lt = race.lap_times()
    cr = sorted((t_, L, i) for i, l in lt.items() for (L, t_) in l)
    seen = set()
    sec_starts = [gr.t(b0) for (b0, nb, k) in plan_r] + [gr.t(160)]
    for (t_, L, i) in cr:
        if L in seen or L >= 16:
            continue
        seen.add(L)
        tv = vt(t_)
        q = r0 + round((tv - r0) / (BAR / 4)) * (BAR / 4)
        if min(abs(q - s_) for s_ in sec_starts) > BAR / 2:
            M.add("cym", K.crash, q, 0.26)
            M.add("fx", S.whoosh(0.6, 700, 5000), q - 0.3, 0.14)
    # lead change to Golden Nugget: brass hit
    for (te, a, b, p) in race.overtakes(top=1):
        if 50 < te < 300:
            M.add("brass", S.supersaw([62 + 12, 65 + 12, 69 + 12, 72 + 12], 0.35, voices=5, cut=3500, att=0.01,
                                      rel=0.15), vt(te), 0.35)
    # ---- 5. the twist: cut everything after the kerb strike, suspense, tape stop at the stall
    music_stems = ["drums", "bass", "keys", "pads", "pluck", "lead", "bells", "fx", "send"]
    i_k = nsamp(t_kerb)
    for nme in music_stems:
        if nme in M.st:
            a = M.st[nme]
            L = nsamp(0.08)
            a[:, i_k:i_k + L] *= np.linspace(1, 0, L)[None]
            a[:, i_k + L:] = 0
    M.kicks["main"] = [k for k in M.kicks["main"] if k < t_kerb]
    sus = t_stall - t_kerb
    _, voi = chord_of("Em9", 0)
    M.add("strings", S.supersaw([m + 12 for m in voi], sus, cut=2400, att=0.6, rel=0.2, vib=0.006), t_kerb, 0.55)
    M.add("fx", S.riser(sus, 200, 7000), t_kerb, 0.55)
    for k in range(int(sus / (BAR / 8))):
        M.add("perc", K.rim, t_kerb + k * BAR / 8, 0.12 + 0.2 * k / (sus / (BAR / 8)), pan=0.3)
    for k in range(3):
        M.add("fx", S.heartbeat(), t_kerb + 0.2 + k * 0.85, 0.5)
    tape_stop_snapshot(M, t_stall, music_stems)
    # roll back: drone + accelerating heartbeat, reverse cymbal into the win
    roll = t_win - t_stall
    M.add("bass", S.bass_note(38, roll + 0.3, 0.4, "sub"), t_stall + 0.4)
    _, voi = chord_of("Dm")
    M.add("strings", S.supersaw(voi, roll - 0.4, cut=420, att=1.4, rel=0.3), t_stall + 0.4, 0.16)
    tb = t_stall + 0.6
    gap = 0.62
    while tb < t_win - 0.25:
        M.add("fx", S.heartbeat(), tb, 0.8)
        tb += gap
        gap = max(0.36, gap * 0.9)
    M.add("cym", S.reverse_crash(1.8), t_win - 1.8, 0.45)
    # ---- 6. victory (G major), waiting for Bubblegum, rescue
    gv = Grid(t_win, BAR)
    M.add("fx", S.impact(3.0), t_win, 0.75)
    M.add("cym", K.crash, t_win, 0.5)
    drums(M, gv, 0, 3, "final", fill=False)
    bassline(M, gv, 0, ROYAL, FUNK, 3, 2)
    keys(M, gv, 0, ROYAL, 3, "offbeat", 2, 0.55)
    brass(M, gv, 0, ROYAL, 3, 2, gain=0.45)
    pad(M, gv, 0, ROYAL, 3, 2, cut=3200, gain=0.32, stem="strings", octave=1, vib=0.004)
    lead(M, gv, 0, [(b, s, d, m) for (b, s, d, m) in HOOK if b < 3], 2, gain=1.0, bells=0.25)
    t_resc = vt(race.fin_t[10])
    wb0 = 3
    nwait = int(math.floor((t_resc - gv.t(wb0)) / BAR))
    kk = M.kicks.setdefault("main", [])
    for b in range(wb0, wb0 + nwait):
        M.add("kick", K.kick, gv.t(b, 0), 0.6)
        kk.append(gv.t(b, 0))
        M.add("clap", K.clap, gv.t(b, 8), 0.3)
        for s in range(0, 16, 2):
            M.add("perc", K.rim, gv.t(b, s), 0.13 if s % 4 else 0.2, pan=0.35)
        root, voi = chord_of(["Em9", "Cmaj9"][(b - wb0) % 2], 0)
        for s in (0, 4, 8, 12):
            M.add("bass", S.bass_note(root + (0 if s % 8 == 0 else 7), BAR / 16 * 1.2, 0.7, "funk"), gv.t(b, s))
        hi = 74 if (b - wb0) % 2 else 76
        M.add("bells", S.glock(71, 0.4, 0.7), gv.t(b, 6), 0.4)
        M.add("bells", S.glock(hi, 0.6, 0.7), gv.t(b, 14), 0.4)
    t_w_end = gv.t(wb0 + nwait)
    if t_resc - t_w_end > 0.2:
        snare_roll(M, Grid(t_w_end, (t_resc - t_w_end)), 0, 1, 0.12, 0.45)
    # rescue: ta-da and a short celebration to the end of the race
    gz = Grid(t_resc, BAR)
    M.add("cym", K.crash, t_resc, 0.5)
    M.add("brass", S.supersaw([67 + 12, 71 + 12, 74 + 12, 79 + 12], 0.18, voices=5, cut=3600, att=0.005, rel=0.1),
          t_resc - BAR / 8, 0.4)
    M.add("brass", S.supersaw([67 + 12, 71 + 12, 74 + 12, 79 + 12], 0.9, voices=5, cut=3600, att=0.01, rel=0.3),
          t_resc, 0.5)
    nz = max(1, int(round((r1 - t_resc) / BAR)))
    drums(M, gz, 0, nz, "full", fill=False, crash0=False)
    bassline(M, gz, 0, ROYAL, FUNK, nz, 2)
    keys(M, gz, 0, ROYAL, nz, "offbeat", 2, 0.5)
    pad(M, gz, 0, ROYAL, nz, 2, cut=2400, gain=0.3)
    lead(M, gz, 0, [(b - 4, s, d, m) for (b, s, d, m) in HOOK if 4 <= b < 4 + nz], 2, gain=0.95, bells=0.2)
    t_end = gz.t(nz)
    for nme in music_stems:
        if nme in M.st:
            i0 = nsamp(t_end)
            L = nsamp(0.6)
            M.st[nme][:, i0:i0 + L] *= np.linspace(1, 0, L)[None] ** 2
            M.st[nme][:, i0 + L:nsamp(r1 + 0.05)] = 0
    _, voi = chord_of("Gmaj9", 0)
    M.add("brass", S.supersaw([m + 12 for m in voi], 1.4, voices=5, cut=3000, att=0.01, rel=0.8), t_end, 0.45)
    M.add("cym", K.crash, t_end, 0.45)
    M.add("kick", K.kick, t_end, 0.9)
    # ---- 7. replay: dreamy, slow, D minor, ends on D7 into the podium
    p0, p1 = T("replay")
    M.add("fx", rewind(0.8), p0 - 0.35, 0.4)
    prog = [("Dm9", 0.0), ("Bbmaj9", 0.24), ("Gm9", 0.48), ("A7sus", 0.66), ("D7sus", 0.82), ("D7", 0.92)]
    L_ = p1 - p0
    for k, (nm, x) in enumerate(prog):
        a = p0 + x * L_
        b = p0 + (prog[k + 1][1] * L_ if k + 1 < len(prog) else L_)
        root, voi = chord_of(nm)
        M.add("pad", S.supersaw(voi, b - a + 0.3, cut=1400, att=0.8, rel=1.0, vib=0.003), a, 0.5)
        M.add("strings", S.supersaw([m + 12 for m in voi[1:]], b - a + 0.3, cut=2200, att=1.0, rel=1.0, vib=0.006), a,
              0.3)
        M.add("bass", S.bass_note(root, b - a, 0.65, "sub"), a)
        M.add("keys", S.ep_note(voi[0] + 12, 0.6, 0.5), a + 0.05, 0.3)
    slow = Grid(p0 + 0.6, BAR * 2.2)
    glock_line(M, slow, 0, [n for n in HOOK if n[0] < 4], 0, gain=0.38, octave=0, vel=0.6)
    shots = segs["replay"]["shots"]

    def rep_t(sim):
        for sh in shots:
            a = sh["sim0"]
            b = a + (sh["v1"] - sh["v0"]) / 30.0 * sh["rate"]
            if a <= sim < b:
                return sh["v0"] / 30.0 + (sim - a) / sh["rate"]
        return None
    for sim, kind in ((318.40, "boom"), (321.40, "stop"), (325.22, "win")):
        tr_ = rep_t(sim)
        if tr_ is None:
            continue
        if kind == "boom":
            M.add("fx", S.impact(2.0), tr_, 0.45)
        elif kind == "stop":
            M.add("fx", S.heartbeat(), tr_ + 0.1, 0.6)
            M.add("fx", S.heartbeat(), tr_ + 0.9, 0.5)
        else:
            M.add("cym", S.reverse_crash(1.4), tr_ - 1.4, 0.4)
            M.add("fx", S.impact(2.2), tr_, 0.5)
    M.add("fx", S.riser(2.2), p1 - 2.2, 0.4)
    # ---- 8. podium anthem (G major)
    q0, q1 = T("podium")
    gp = Grid(q0, BAR)
    M.add("fx", S.impact(2.5), q0, 0.6)
    drums(M, gp, 0, 7, "final", fill=False)
    bassline(M, gp, 0, ROYAL, FUNK, 7, 2)
    keys(M, gp, 0, ROYAL, 7, "offbeat", 2, 0.55)
    brass(M, gp, 0, ROYAL, 7, 2, gain=0.42)
    pad(M, gp, 0, ROYAL, 7, 2, cut=3200, gain=0.3, stem="strings", octave=1, vib=0.004)
    pod_mel = [n for n in HOOK if n[0] < 6] + [(6, 0, 3, 81), (6, 3, 3, 79), (6, 6, 2, 76), (6, 8, 2, 79),
                                               (6, 10, 2, 81), (6, 12, 4, 84), (7, 0, 16, 84)]
    lead(M, gp, 0, pod_mel, 2, gain=1.0, bells=0.25)
    _, voi = chord_of("Gmaj9", 0)
    root = 43
    M.add("brass", S.supersaw([m + 12 for m in voi], BAR * 0.9, voices=5, cut=3200, att=0.01, rel=1.2), gp.t(7), 0.5)
    M.add("pad", S.supersaw(voi, BAR * 1.2, cut=2600, att=0.05, rel=1.2), gp.t(7), 0.45)
    M.add("bass", S.bass_note(root, BAR * 0.9, 0.9, "sub"), gp.t(7))
    M.add("kick", K.kick, gp.t(7), 0.95)
    M.add("cym", K.crash, gp.t(7), 0.5)
    M.kicks["main"].append(gp.t(7))
    M.add("fx", S.whoosh(0.7, 3000, 400), q1 - 0.45, 0.25)
    # ---- 9. lofi outro (her room)
    go = Grid(T("girl_out")[0], LBAR, swing=0.22)
    out_prog = ["Bbmaj9", "C9", "Am7", "Dm9", "Fmaj9"]
    out_mel = [(0, 0, 4, 69), (0, 4, 4, 72), (0, 8, 4, 74), (0, 12, 4, 77),
               (1, 0, 4, 79), (1, 4, 4, 77), (1, 8, 4, 76), (1, 12, 4, 79),
               (2, 0, 6, 81), (2, 6, 2, 79), (2, 8, 4, 76), (2, 12, 4, 84),
               (3, 0, 6, 86), (3, 6, 2, 81), (3, 8, 8, 77),
               (4, 0, 16, 77)]
    cue_lofi(M, go, 5, out_prog, out_mel, drums_from=0, end_ring=True)
    M.add("bells", S.glock(84, 1.5, 0.6), go.t(4, 0) + 0.02, 0.35)
    M.add("bells", S.glock(88, 1.5, 0.5), go.t(4, 2), 0.25)
    return M, P


def BEATS(bar, k):
    return bar / 4 * k


def beep(f, d):
    n = nsamp(d)
    t = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * t) + 0.25 * np.sin(4 * np.pi * f * t)) * np.minimum(1, t / 0.004) * \
        np.minimum(1, (d - t) / 0.03)


def rewind(d):
    n = nsamp(d)
    t = np.arange(n) / SR
    x = t / d
    fr = 300 * 2 ** (4 * x)
    y = S.saw(fr) * 0.2 + S.svf(S.noise(n), 800 + 7000 * x, 0.4, "bp") * 0.8
    env = np.sin(np.pi * x) ** 1.5
    return np.stack([y * env, np.roll(y, 51) * env])


def tape_stop_snapshot(M, t0, names, dur=0.75):
    for nme in names:
        if nme in M.st:
            a = M.st[nme].astype(np.float64)
            S.tape_stop(a, t0, dur)
            M.st[nme] = a.astype(np.float32)
    return None


# ------------------------------------------------------------------ mixing
TARGET = dict(kick=-12, snare=-18, clap=-20, hats=-24, perc=-27, cym=-24, bass=-14, keys=-18, pad=-20, strings=-20,
              brass=-18, lead=-14, bells=-21, pluck=-20, fx=-18, lo_keys=-17, lo_bass=-20, lo_kick=-19, lo_snare=-23,
              lo_hats=-29, lo_bells=-19, vinyl=-37)
SENDS = dict(snare=0.10, clap=0.12, keys=0.2, pad=0.22, strings=0.28, pluck=0.18, brass=0.12, lead=0.16, bells=0.3,
             fx=0.12, perc=0.05, lo_keys=0.18, lo_bells=0.32, lo_snare=0.08)
DUCK = dict(bass=0.38, pad=0.5, strings=0.35, keys=0.28, pluck=0.3, lead=0.1, brass=0.15, bells=0.1)
LO_DUCK = dict(lo_keys=0.25, lo_bass=0.3, lo_bells=0.08)
DRUMS = ("kick", "snare", "clap", "hats", "perc", "cym")


def active_rms_db(x, win=0.5):
    n = int(win * SR)
    m = x.shape[1] // n
    fr = x[:, :m * n].reshape(2, m, n)
    r = np.sqrt((fr.astype(np.float64) ** 2).mean(axis=(0, 2)))
    act = r > 10 ** (-60 / 20)
    return 20 * np.log10(np.sqrt((r[act] ** 2).mean()) + 1e-12) if act.any() else None


def limiter(x, ceiling=0.89, look=0.004, release=0.08):
    from scipy.ndimage import minimum_filter1d
    pk = np.abs(x).max(axis=0)
    g = np.minimum(1.0, ceiling / np.maximum(pk, 1e-9))
    L = nsamp(look)
    g = minimum_filter1d(g, size=2 * L + 1)
    a = np.exp(-1 / (SR * release))
    g = _smooth_up(g, a)
    g = np.roll(g, 0)
    return x * g[None]


from numba import njit


@njit(cache=True)
def _smooth_up(g, a):
    y = np.empty(g.shape[0])
    v = 1.0
    for i in range(g.shape[0]):
        if g[i] < v:
            v = g[i]
        else:
            v = a * v + (1 - a) * g[i]
        y[i] = v
    return y


BUS_DUCK = dict(bass=0.38, pads=0.45, keys=0.28, pluck=0.3, lead=0.1, bells=0.1)


def master(M, BAR, stems_out=False):
    n = M.n
    hits = sorted(set(round(k, 4) for k in M.kicks.get("main", [])))
    lofi_hits = sorted(set(round(k, 4) for k in M.kicks.get("lofi", [])))
    mute = np.ones(n, np.float32)
    for (a, b) in M.mutes:
        i0, i1 = nsamp(a), nsamp(b)
        L = nsamp(0.012)
        mute[i0:i1] = 0
        mute[i0:i0 + L] = np.linspace(1, 0, L)
        mute[max(i1 - L, i0):i1] = np.linspace(0, 1, i1 - max(i1 - L, i0))
    mus = np.zeros((2, n), np.float32)
    for nme in [k for k in list(M.st.keys()) if k != "send"]:
        a = M.st.pop(nme)
        if nme in BUS_DUCK:
            a *= S.duck_curve(n, hits, BUS_DUCK[nme], release=0.13).astype(np.float32)[None]
        if nme == "lofi":
            a *= S.duck_curve(n, lofi_hits, 0.22, release=0.18).astype(np.float32)[None]
        if nme not in ("fx",):
            a *= mute[None]
        if nme in ("keys", "lofi"):
            a = S.chorus(S.butter(a.astype(np.float64), 60 if nme == "lofi" else 100, "high"), depth=0.0018,
                         base=0.009, rate=0.6).astype(np.float32)
        if nme == "lofi":
            a = S.butter(a.astype(np.float64), 4500, "low").astype(np.float32)
        if nme == "lead":
            a = a + (S.pingpong(a.mean(0).astype(np.float64), BAR / 4 * 0.75, fb=0.32) * 0.55).astype(np.float32)
        if nme == "pluck":
            a = a + (S.pingpong(a.mean(0).astype(np.float64), BAR / 16 * 3, fb=0.4) * 0.6).astype(np.float32)
        if nme in ("pads", "lead", "pluck", "bells"):
            a = S.butter(a.astype(np.float64), 140, "high").astype(np.float32)
        if nme == "bass":
            a = S.butter(a.astype(np.float64), 30, "high").astype(np.float32)
        if nme == "drums":
            r0_ = active_rms_db(a)
            print(f"  drums pre-comp RMS {round(r0_, 1)} dB, peak {20 * np.log10(np.abs(a).max()):.1f} dBFS")
            board = Pedalboard([Compressor(threshold_db=-12, ratio=2.0, attack_ms=10, release_ms=100)])
            a = board(a, SR)
        if stems_out:
            sf.write(f"build/stem_{nme}.wav", a.T.astype(np.float32), SR, subtype="PCM_16")
        r = active_rms_db(a)
        print(f"  {nme:11s} active RMS {r if r is None else round(r, 1)} dB", flush=True)
        mus += a
        del a
    send = M.st.pop("send").astype(np.float64)
    wet = S.convolve(send, S.make_ir(2.3, 0.02, 0.45))
    del send
    wet = S.butter(wet, [180, 9000], "band")
    mus += (wet * 0.9).astype(np.float32)
    del wet
    env = np.zeros(n)
    pts = sorted(M.cue)
    for k, (t0, db) in enumerate(pts):
        i0 = nsamp(t0)
        i1 = nsamp(pts[k + 1][0]) if k + 1 < len(pts) else n
        env[i0:i1] = db
    sm = nsamp(0.05)
    env = np.convolve(env, np.ones(sm) / sm, mode="same")
    mus *= (10 ** (env / 20))[None].astype(np.float32)
    mus = S.butter(mus.astype(np.float64), 25, "high")
    mus = S.shelf(mus, 9000, 1.5, "high")
    r_ = active_rms_db(mus[:, nsamp(M.race0):nsamp(M.race0 + 120)])
    mus *= 10 ** ((-16 - r_) / 20)
    bus = Pedalboard([Compressor(threshold_db=-15, ratio=2.0, attack_ms=15, release_ms=160)])
    mus = bus(mus.astype(np.float32), SR).astype(np.float64)
    mus *= 10 ** (3.0 / 20)
    mus = limiter(mus, 0.89)
    return mus.astype(np.float32)


if __name__ == "__main__":
    M, P = build()
    mus = master(M, P["bar"], stems_out="--stems" in sys.argv)
    sf.write("build/music.wav", mus.T, SR, subtype="FLOAT")
    print("music", mus.shape[1] / SR, "s, peak", float(np.abs(mus).max()))
