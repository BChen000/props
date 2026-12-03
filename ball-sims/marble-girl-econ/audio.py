"""audio: the episode's soundtrack, synthesized with numpy (no samples): a soft lofi bed (FM electric piano chords,
round bass, brushed drums, vinyl crackle) that ducks under her voice, glassy marble clinks from the physics (sim.py's
clacks), a sparkle when the new marbles appear, a finger snap, a little chime when the price goes up.

  python audio.py      -> build/soundtrack.wav (48 kHz stereo, -14 LUFS)
"""
import json
import os

import numpy as np
import soundfile as sf
from scipy.signal import butter, lfilter

HERE = os.path.dirname(os.path.abspath(__file__))
import sys  # noqa: E402
sys.path.insert(0, HERE)
from layout import FPS, T_OFF  # noqa: E402

SR = 48000
BPM = 76.0
RNG = np.random.default_rng(11)


def lp(x, hz, order=2):
    b, a = butter(order, hz / (SR / 2), 'low')
    return lfilter(b, a, x)


def hp(x, hz, order=2):
    b, a = butter(order, hz / (SR / 2), 'high')
    return lfilter(b, a, x)


def bp(x, lo, hi, order=2):
    b, a = butter(order, [lo / (SR / 2), hi / (SR / 2)], 'band')
    return lfilter(b, a, x)


def midi_hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def epiano(f, dur, vel=0.6):
    """An FM electric piano note: a 1:1 pair with a decaying index, plus a soft tine at 14x."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    env = np.exp(-t * 1.6) * (1 - np.exp(-t * 400))
    idx = 1.6 * np.exp(-t * 5.0) * vel + 0.25
    mod = np.sin(2 * np.pi * f * t) * idx
    car = np.sin(2 * np.pi * f * t + mod)
    tine = np.sin(2 * np.pi * f * 14.0 * t) * np.exp(-t * 30) * 0.05 * vel
    return (car * env + tine) * vel


def put(buf, x, t, gain=1.0, pan=0.0):
    i = int(t * SR)
    if i >= buf.shape[0] or i + len(x) <= 0:
        return
    if i < 0:
        x, i = x[-i:], 0
    x = x[:buf.shape[0] - i]
    l, r = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
    buf[i:i + len(x), 0] += x * gain * l * 1.414
    buf[i:i + len(x), 1] += x * gain * r * 1.414


def lofi_bed(dur):
    buf = np.zeros((int(dur * SR) + SR, 2))
    beat = 60.0 / BPM
    # F major: Fmaj7 - Dm9 - Gm7 - C9 (one chord a bar)
    chords = [[53, 57, 60, 64], [50, 57, 60, 64], [55, 58, 62, 65], [48, 55, 58, 64]]
    bass = [41, 38, 43, 36]
    bar = 4 * beat
    nb = int(dur / bar) + 2
    for b in range(nb):
        t0 = b * bar
        ch = chords[b % 4]
        for k, m in enumerate(ch):                          # a soft strum, then an off-beat re-hit
            put(buf, epiano(midi_hz(m + 12), bar * 1.1, 0.45), t0 + 0.012 * k, 0.16, pan=-0.3 + 0.2 * k)
            put(buf, epiano(midi_hz(m + 12), beat * 1.5, 0.30), t0 + 2.5 * beat + 0.01 * k, 0.10, pan=0.3 - 0.2 * k)
        n = int(bar * SR)
        t = np.arange(n) / SR
        f = midi_hz(bass[b % 4])
        bs = np.sin(2 * np.pi * f * t) * np.exp(-t * 0.9) * (1 - np.exp(-t * 60))
        put(buf, bs, t0, 0.32)
        for k in range(8):                                   # drums, swung eighths
            tt = t0 + k * beat / 2 + (0.06 * beat if k % 2 else 0.0)
            if k in (0, 5):
                n = int(0.35 * SR)
                ts = np.arange(n) / SR
                kick = np.sin(2 * np.pi * (48 + 70 * np.exp(-ts * 30)) * ts) * np.exp(-ts * 9)
                put(buf, kick, tt, 0.42)
            if k in (2, 6):
                nz = RNG.standard_normal(int(0.25 * SR)) * np.exp(-np.arange(int(0.25 * SR)) / SR * 18)
                put(buf, bp(nz, 900, 5000), tt, 0.22, pan=0.1)
            nz = RNG.standard_normal(int(0.06 * SR)) * np.exp(-np.arange(int(0.06 * SR)) / SR * 70)
            put(buf, hp(nz, 6000), tt, 0.05 if k % 2 else 0.08, pan=0.35)
    # vinyl: hiss and sparse crackle
    hiss = lp(hp(RNG.standard_normal(buf.shape[0]), 2000), 9000) * 0.004
    crk = np.zeros(buf.shape[0])
    for i in RNG.integers(0, buf.shape[0], int(dur * 6)):
        crk[i] = RNG.uniform(-1, 1) * 0.08
    crk = hp(crk, 1500)
    buf[:, 0] += hiss + crk
    buf[:, 1] += hiss + np.roll(crk, 37)
    buf[:, 0] = lp(buf[:, 0], 7000)
    buf[:, 1] = lp(buf[:, 1], 7000)
    return buf[:int(dur * SR)]


def clink(vel, bright=1.0):
    """Glass marble on glass: a few inharmonic partials, very short."""
    n = int(0.25 * SR)
    t = np.arange(n) / SR
    base = RNG.uniform(2300, 3400) * bright
    x = np.zeros(n)
    for k, (r, a, d) in enumerate(((1.0, 1.0, 38), (2.71, 0.5, 55), (4.95, 0.25, 80), (0.61, 0.35, 25))):
        x += a * np.sin(2 * np.pi * base * r * t + RNG.uniform(0, 6)) * np.exp(-t * d)
    x *= (1 - np.exp(-t * 3000))
    return x * vel


def sparkle(dur=1.0):
    n = int(dur * SR)
    x = np.zeros(n)
    for i, m in enumerate([84, 88, 91, 96, 100, 103, 108]):
        t0 = i * dur / 9
        k = np.arange(n - int(t0 * SR)) / SR
        x[int(t0 * SR):] += np.sin(2 * np.pi * midi_hz(m) * k) * np.exp(-k * 7) * 0.3
    return x


def snap():
    n = int(0.12 * SR)
    t = np.arange(n) / SR
    nz = RNG.standard_normal(n) * np.exp(-t * 90)
    return bp(nz, 1800, 6000) * 1.2 + np.sin(2 * np.pi * 1100 * t) * np.exp(-t * 120) * 0.3


def chime():
    x = np.zeros(int(1.2 * SR))
    for i, m in enumerate([79, 84]):
        t = np.arange(len(x) - int(i * 0.12 * SR)) / SR
        x[int(i * 0.12 * SR):] += np.sin(2 * np.pi * midi_hz(m) * t) * np.exp(-t * 3.5) * (0.5 + 0.5 * np.exp(-t * 20))
    return x


def lufs(x):
    import pyloudnorm as pyln
    return pyln.Meter(SR).integrated_loudness(x)


def main():
    tl = json.load(open(os.path.join(HERE, 'build', 'voice', 'timeline.json')))
    lines = [(l['start'] + T_OFF, l['end'] + T_OFF) for l in tl['lines']]
    dur = tl['duration'] + T_OFF + 0.55
    voice, vsr = sf.read(os.path.join(HERE, 'build', 'voice', 'narration.wav'), dtype='float64')
    assert vsr == SR
    v = np.zeros(int(dur * SR))
    i0 = int(T_OFF * SR)
    v[i0:i0 + len(voice)] = voice[:len(v) - i0]
    music = lofi_bed(dur)
    # duck the bed under the voice
    env = np.zeros(len(v))
    for a, b in lines:
        env[int((a - 0.08) * SR):int((b + 0.15) * SR)] = 1.0
    k = int(0.12 * SR)
    env = np.convolve(env, np.ones(k) / k, 'same')
    duck = 1.0 - 0.45 * env
    music *= duck[:, None]
    sfx = np.zeros((len(v), 2))
    sim = np.load(os.path.join(HERE, 'build', 'sim.npz'))
    for f, vel, g in sim['clacks']:
        t = f / FPS + RNG.uniform(0, 1.0 / FPS)
        put(sfx, clink(0.25 + 0.75 * vel, 1.0 if g == 0 else 1.25), t, 0.22, pan=-0.35 if g == 0 else 0.35)
    from animate_times import POUR_T, SNAP_T, PRICE_T
    put(sfx, sparkle(1.1), POUR_T - 0.35, 0.18)
    put(sfx, snap(), SNAP_T, 0.55, pan=-0.2)
    put(sfx, chime(), PRICE_T, 0.16, pan=0.3)
    vo = np.stack([v, v], 1)
    mix = vo * 1.0 + music * 0.70 + sfx
    # loudness to -14 LUFS with a soft ceiling
    g = 10 ** ((-14.0 - lufs(mix)) / 20)
    mix *= g
    peak = np.max(np.abs(mix))
    if peak > 0.89:
        mix = np.tanh(mix / 0.89) * 0.89
    fade = int(0.4 * SR)
    mix[-fade:] *= np.linspace(1, 0, fade)[:, None]
    out = os.path.join(HERE, 'build', 'soundtrack.wav')
    sf.write(out, mix.astype(np.float32), SR)
    print('wrote', out, f'{len(mix) / SR:.2f}s', f'{lufs(mix):.1f} LUFS')


if __name__ == '__main__':
    main()
