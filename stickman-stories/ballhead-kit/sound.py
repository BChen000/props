"""sound: the music bed and the mix of the ball-head Shorts.

The bed is a bouncy plucked loop, C-G-Am-F at 112 BPM: marimba-like plucks arpeggiated in eighths, a soft bass,
finger snaps on 2 and 4 and a shaker in sixteenths. It is ducked under the narration. The mix also puts a soft
whoosh on every cut and plays effects from ../../kids-songs/storytime-music (boom, click, clink, whoosh...) plus
three of its own: pop, cash and ding. Everything is synthesized; there are no samples.

  mix(narration_wav, tl, out_wav, events=(), music_db=-15.0) -> out_wav (48 kHz stereo, -14 LUFS)
    events: (scene, line index in that scene, offset s, kind, gain), as in storytime-music.
  python sound.py --bed 20 out.wav    -> 20 s of the bed alone, to audition it
"""
import os
import subprocess
import sys

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'kids-songs', 'storytime-music'))
import music as stm  # noqa: E402

# ---------------------------------------------------------------- settings
SR = 48000
BPM = 112
PROG = [(36, (60, 64, 67)), (31, (59, 62, 67)), (33, (57, 60, 64)), (29, (57, 60, 65))]   # C G Am F: bass, triad
ARP = (0, 1, 2, 1, 3, 2, 1, 2)          # eighth-note pattern over the triad (3 = root an octave up)
LEVELS = dict(pluck=0.24, bass=0.55, snap=0.22, shaker=0.07)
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


def bed(dur, seed=5):
    rng = np.random.default_rng(seed)
    beat = 60.0 / BPM
    bar = 4 * beat
    out = np.zeros((int(dur * SR), 2))
    for b in range(int(dur / bar) + 1):
        root, triad = PROG[b % len(PROG)]
        t0 = b * bar
        for k, idx in enumerate(ARP):
            note = triad[idx] if idx < 3 else triad[0] + 12
            _add(out, t0 + k * beat / 2, pluck(mtof(note + 12)) * LEVELS['pluck'] * (1.0 if k % 2 == 0 else 0.8),
                 -0.25 if k % 2 else 0.25)
        for k in (0, 2, 3.5):
            _add(out, t0 + k * beat, bass(mtof(root + (12 if k == 3.5 else 0))) * LEVELS['bass'])
        for k in (1, 3):
            _add(out, t0 + k * beat, snap(rng) * LEVELS['snap'], 0.1)
        for k in range(16):
            _add(out, t0 + k * beat / 4, shaker(rng) * LEVELS['shaker'] * (1.0 if k % 2 == 0 else 0.6), -0.2)
    return out


def fx(kind):
    if kind == 'pop':
        t = np.arange(int(0.18 * SR)) / SR
        return np.sin(2 * np.pi * (500 + 900 * np.exp(-t / 0.02)) * t) * np.exp(-t / 0.04) * 0.7
    if kind == 'ding':
        t = np.arange(int(1.4 * SR)) / SR
        return sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t / d) for f, a, d in ((1568, 0.5, 0.6), (3136, 0.25, 0.3),
                                                                               (4704, 0.1, 0.15)))
    if kind == 'cash':
        x = np.zeros(int(1.5 * SR))
        c1 = stm.sfx('click') * 0.6
        x[:len(c1)] += c1[:len(x)]
        d = fx('ding')
        s0 = int(0.12 * SR)
        x[s0:s0 + len(d)] += d[:len(x) - s0]
        return x
    return stm.sfx(kind)


def mix(narration_wav, tl, out_wav, events=(), music_db=-15.0, log=print):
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
    for sp in spans[1:]:
        x = fx('whoosh') * CUT_WHOOSH
        s0 = max(0, int((sp['start'] - 0.25) * SR))
        e = min(n, s0 + len(x))
        fxb[s0:e] += x[:e - s0]
    for ev in events:
        scene, li, off, kind, gain = ev[:5]
        sp = [s_ for s_ in spans if s_['scene'] == scene][0]
        x = fx(kind) * gain
        s0 = int((sp['lines'][li]['start'] + off) * SR)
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
    if len(sys.argv) >= 4 and sys.argv[1] == '--bed':
        b = bed(float(sys.argv[2]))
        sf.write(sys.argv[3], (b / np.abs(b).max() * 0.8).astype(np.float32), SR)
        print('wrote', sys.argv[3])
    else:
        print(__doc__)
