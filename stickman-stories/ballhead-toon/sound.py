"""sound: the music bed and the mix of the toon ball-head Shorts.

The bed copies the reference's: low, bassy and mostly under 300 Hz, about 18 dB under the voice. A D-minor adventure
groove at 96 BPM (Dm-Bb-F-C): a soft kick, a plucked bass in eighths, a quiet minor pizzicato arpeggio, light claps
and a low pad, ducked under the narration. The mix puts a soft whoosh on every cut (pass cuts=) and plays effects:
its own slap, buzz (bees), horn, lock, thud, rip, puff, wind, yell, boing, plus pop, cash, ding and the storytime-music
ones (boom, click, clink, whoosh...). Everything is synthesized; there are no samples.

  mix(narration_wav, tl, out_wav, events=(), music_db=-18.0, cuts=()) -> out_wav (48 kHz stereo, -14 LUFS)
    events: (scene, line index in that scene or -1 for the scene's start, offset s, kind, gain)
  python sound.py --bed 20 out.wav    -> 20 s of the bed alone, to audition it
  python sound.py --fx buzz out.wav   -> one effect
"""
import os
import subprocess
import sys
import zlib

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'kids-songs', 'storytime-music'))
import music as stm  # noqa: E402

# ---------------------------------------------------------------- settings
SR = 48000
BPM = 96
PROG = [(38, (62, 65, 69)), (34, (58, 62, 65)), (41, (60, 65, 69)), (36, (60, 64, 67))]   # Dm Bb F C: bass, triad
ARP = (0, 1, 2, 1, 3, 2, 1, 2)          # eighth-note pattern over the triad (3 = root an octave up)
LEVELS = dict(pluck=0.08, bass=0.7, kick=0.5, clap=0.1, pad=0.14)
DUCK = 0.5                              # the bed drops by this fraction while the narrator speaks
CUT_WHOOSH = 0.12                       # whoosh gain at each cut
VOICE_GAIN, PEAK = 0.92, 0.89
LOUDNORM = 'loudnorm=I=-14:TP=-1.5:LRA=11'


def mtof(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def pluck(f, d=0.6, decay=0.24):
    t = np.arange(int(d * SR)) / SR
    x = np.sin(2 * np.pi * f * t) * np.exp(-t / decay)
    x += 0.35 * np.sin(2 * np.pi * 4 * f * t) * np.exp(-t / 0.04)
    x += 0.12 * np.sin(2 * np.pi * 10 * f * t) * np.exp(-t / 0.012)
    a = int(0.003 * SR)
    x[:a] *= np.linspace(0, 1, a)
    return x


def bass(f, d=0.45):
    t = np.arange(int(d * SR)) / SR
    x = (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t)) * np.exp(-t / 0.22)
    a = int(0.006 * SR)
    x[:a] *= np.linspace(0, 1, a)
    return x


def snap(rng):
    n = int(0.12 * SR)
    t = np.arange(n) / SR
    return stm.bp(rng.standard_normal(n), 1500, 4200) * np.exp(-t / 0.025) + 0.2 * np.sin(2 * np.pi * 1900 * t) * np.exp(-t / 0.01)


def shaker(rng):
    n = int(0.06 * SR)
    t = np.arange(n) / SR
    return stm.hp(rng.standard_normal(n), 6000) * np.exp(-t / 0.018)


def _add(buf, t0, x, pan=0.0):
    s0 = int(t0 * SR)
    if s0 >= len(buf):
        return
    e = min(len(buf), s0 + len(x))
    buf[s0:e, 0] += x[:e - s0] * (1 - max(0, pan))
    buf[s0:e, 1] += x[:e - s0] * (1 + min(0, pan))


def kick(d=0.35):
    t = np.arange(int(d * SR)) / SR
    f = 42 + 70 * np.exp(-t / 0.03)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.16)


def pbass(f, d=0.32):
    t = np.arange(int(d * SR)) / SR
    x = sum(np.sin(2 * np.pi * f * k * t) / k ** 1.4 for k in range(1, 7))
    x = stm.lp(x, 520) * np.exp(-t / 0.18)
    a = int(0.004 * SR)
    x[:a] *= np.linspace(0, 1, a)
    return x


def pad(f, d):
    t = np.arange(int(d * SR)) / SR
    x = sum(np.sin(2 * np.pi * f * k * t + k) / k ** 2 for k in (1, 2, 3)) + 0.5 * np.sin(2 * np.pi * f * 1.5 * t)
    env = np.minimum(1, t / 0.4) * np.minimum(1, (d - t) / 0.4)
    return stm.lp(x, 700) * env


def clap(rng):
    n = int(0.15 * SR)
    t = np.arange(n) / SR
    return stm.bp(rng.standard_normal(n), 900, 3000) * np.exp(-t / 0.05)


def bed(dur, seed=5):
    rng = np.random.default_rng(seed)
    beat = 60.0 / BPM
    bar = 4 * beat
    out = np.zeros((int(dur * SR) + SR, 2))
    for b in range(int(dur / bar) + 1):
        root, triad = PROG[b % len(PROG)]
        t0 = b * bar
        _add(out, t0, pad(mtof(root + 12), bar) * LEVELS['pad'])
        _add(out, t0, pad(mtof(root + 19), bar) * LEVELS['pad'] * 0.6)
        for k, idx in enumerate(ARP):
            note = triad[idx] if idx < 3 else triad[0] + 12
            _add(out, t0 + k * beat / 2, pluck(mtof(note), 0.3, 0.09) * LEVELS['pluck'], -0.3 if k % 2 else 0.3)
        for k in range(8):
            nt = root + (12 if k in (3, 7) else 0) + (7 if k == 5 else 0)
            _add(out, t0 + k * beat / 2, pbass(mtof(nt)) * LEVELS['bass'] * (1.0 if k % 2 == 0 else 0.7))
        for k in (0, 1.5, 2):
            _add(out, t0 + k * beat, kick() * LEVELS['kick'])
        for k in (1, 3):
            _add(out, t0 + k * beat, clap(rng) * LEVELS['clap'], 0.1)
    return out[:int(dur * SR)]


def fx(kind):
    if kind == 'pop':
        t = np.arange(int(0.18 * SR)) / SR
        return np.sin(2 * np.pi * (500 + 900 * np.exp(-t / 0.02)) * t) * np.exp(-t / 0.04) * 0.7
    if kind == 'ding':
        t = np.arange(int(1.4 * SR)) / SR
        return sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t / d) for f, a, d in ((1568, 0.5, 0.6), (3136, 0.25, 0.3),
                                                                               (4704, 0.1, 0.15)))
    rng = np.random.default_rng(zlib.crc32(kind.encode()) % 1000)   # not hash(): Python salts it per run
    if kind == 'slap':                 # a sharp crack with a meaty thump under it
        t = np.arange(int(0.35 * SR)) / SR
        x = stm.bp(rng.standard_normal(len(t)), 1200, 7000) * np.exp(-t / 0.018) * 1.6
        x += np.sin(2 * np.pi * (180 * np.exp(-t / 0.05) + 60) * t) * np.exp(-t / 0.06) * 0.9
        return x
    if kind == 'buzz':                 # a swarm: detuned buzzy saws wobbling, swelling in and out
        d = 1.6
        t = np.arange(int(d * SR)) / SR
        x = np.zeros_like(t)
        for k, f in enumerate((170, 183, 226, 241, 300)):
            ph = 2 * np.pi * np.cumsum(f * (1 + 0.03 * np.sin(2 * np.pi * (5 + k) * t + k))) / SR
            x += ((ph / (2 * np.pi)) % 1.0 - 0.5) * (0.6 if k < 2 else 0.35)
        x = stm.bp(x, 150, 2500) * (0.6 + 0.4 * np.sin(2 * np.pi * 9 * t) ** 2)
        return x * np.minimum(1, t / 0.25) * np.minimum(1, (d - t) / 0.4) * 0.9
    if kind == 'horn':                 # a brass war horn: two saws a fifth apart, vibrato, a slow swell
        d = 1.4
        t = np.arange(int(d * SR)) / SR
        x = np.zeros_like(t)
        for f, a in ((147, 0.7), (220, 0.45), (294, 0.2)):
            ph = 2 * np.pi * np.cumsum(f * (1 + 0.006 * np.sin(2 * np.pi * 5.5 * t))) / SR
            x += ((ph / (2 * np.pi)) % 1.0 - 0.5) * a
        x = stm.lp(x, 1400)
        return x * np.minimum(1, t / 0.12) * np.minimum(1, (d - t) / 0.3) * 0.9
    if kind == 'lock':                 # a padlock snapping shut
        t = np.arange(int(0.5 * SR)) / SR
        x = stm.hp(rng.standard_normal(len(t)), 3000) * np.exp(-t / 0.006) * 1.2
        x += sum(np.sin(2 * np.pi * f * t) * np.exp(-t / dd) * a for f, a, dd in ((2400, 0.3, 0.12), (3900, 0.15, 0.08)))
        return x
    if kind == 'thud':
        t = np.arange(int(0.5 * SR)) / SR
        x = np.sin(2 * np.pi * (45 + 60 * np.exp(-t / 0.04)) * t) * np.exp(-t / 0.15)
        return x + stm.lp(rng.standard_normal(len(t)), 600) * np.exp(-t / 0.03) * 0.5
    if kind == 'rip':                  # cloth torn away
        t = np.arange(int(0.45 * SR)) / SR
        x = stm.bp(rng.standard_normal(len(t)), 1500, 6000) * (rng.random(len(t)) < 0.25)
        return x * np.minimum(1, t / 0.03) * np.exp(-t / 0.2) * 1.4
    if kind == 'puff':
        t = np.arange(int(0.4 * SR)) / SR
        return stm.lp(rng.standard_normal(len(t)), 900) * np.minimum(1, t / 0.02) * np.exp(-t / 0.12) * 1.2
    if kind == 'wind':                 # a blizzard howl
        d = 2.4
        t = np.arange(int(d * SR)) / SR
        x = stm.bp(rng.standard_normal(len(t)), 300, 1400) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.7 * t))
        return x * np.minimum(1, t / 0.5) * np.minimum(1, (d - t) / 0.6) * 0.8
    if kind == 'yell':                 # a crowd shouting
        d = 1.1
        t = np.arange(int(d * SR)) / SR
        x = stm.bp(rng.standard_normal(len(t)), 500, 1800) * (0.7 + 0.3 * np.sin(2 * np.pi * 7 * t))
        x += 0.3 * np.sin(2 * np.pi * 210 * t * (1 + 0.02 * np.sin(2 * np.pi * 6 * t)))
        return x * np.minimum(1, t / 0.08) * np.minimum(1, (d - t) / 0.3) * 0.8
    if kind == 'boing':
        t = np.arange(int(0.5 * SR)) / SR
        f = 220 + 260 * np.exp(-t / 0.08) * np.cos(2 * np.pi * 9 * t) ** 2
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.18) * 0.7
    if kind == 'cash':
        x = np.zeros(int(1.5 * SR))
        c1 = stm.sfx('click') * 0.6
        x[:len(c1)] += c1[:len(x)]
        d = fx('ding')
        s0 = int(0.12 * SR)
        x[s0:s0 + len(d)] += d[:len(x) - s0]
        return x
    return stm.sfx(kind)


def mix(narration_wav, tl, out_wav, events=(), music_db=-18.0, log=print, cuts=()):
    stm.reseed()
    nar, sr = sf.read(narration_wav)
    if nar.ndim > 1:
        nar = nar.mean(axis=1)
    nar = resample_poly(nar, SR // 6000, sr // 6000) if sr != SR else nar
    n = len(nar)
    mus = bed(n / SR + 0.1)[:n]
    env = np.convolve(np.abs(nar), np.ones(int(0.06 * SR)) / int(0.06 * SR), 'same')
    env = np.clip(env / (np.percentile(env, 95) * 0.5 + 1e-9), 0, 1)
    env = np.convolve(env, np.ones(int(0.12 * SR)) / int(0.12 * SR), 'same')
    speech = env > 0.3
    speech_rms = np.sqrt(np.mean((nar[speech] * VOICE_GAIN) ** 2)) if speech.any() else 0.1
    mus *= speech_rms * 10 ** (music_db / 20) / (np.sqrt(np.mean(mus.mean(axis=1) ** 2)) + 1e-9)
    mus *= (1 - DUCK * env)[:, None]
    fxb = np.zeros(n)
    spans = stm.scene_spans(tl)
    for tc in (list(cuts) or [sp['start'] for sp in spans[1:]]):
        x = fx('whoosh') * CUT_WHOOSH
        s0 = max(0, int((tc - 0.25) * SR))
        e = min(n, s0 + len(x))
        fxb[s0:e] += x[:e - s0]
    for ev in events:
        scene, li, off, kind, gain = ev[:5]
        sp = [s_ for s_ in spans if s_['scene'] == scene][0]
        x = fx(kind) * gain
        s0 = int(((sp['start'] if li < 0 else sp['lines'][li]['start']) + off) * SR)
        e = min(n, s0 + len(x))
        if 0 <= s0 < n:
            fxb[s0:e] += x[:e - s0]
    fxs = stm.reverb(fxb, 0.15)
    out = np.stack([nar, nar], 1) * VOICE_GAIN + mus + fxs * 0.9
    out = out / max(np.abs(out).max(), 1e-6) * PEAK
    raw = os.path.splitext(out_wav)[0] + '_raw.wav'
    sf.write(raw, out.astype(np.float32), SR)
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', raw, '-af', LOUDNORM, '-ar', str(SR), out_wav], check=True)
    log(f'mixed {n / SR:.2f} s -> {out_wav}')
    return out_wav


if __name__ == '__main__':
    if len(sys.argv) >= 4 and sys.argv[1] == '--fx':
        x = fx(sys.argv[2])
        sf.write(sys.argv[3], (x / np.abs(x).max() * 0.8).astype(np.float32), SR)
        print('wrote', sys.argv[3])
    elif len(sys.argv) >= 4 and sys.argv[1] == '--bed':
        b = bed(float(sys.argv[2]))
        sf.write(sys.argv[3], (b / np.abs(b).max() * 0.8).astype(np.float32), SR)
        print('wrote', sys.argv[3])
    else:
        print(__doc__)
