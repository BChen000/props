"""The soundtrack, synthesized from scratch with numpy and scipy (no samples, nothing to license):

  music   a 118 BPM synth-pop loop in A minor (Am F C G): kick, clap, hats, plucked bass, 16th-note arpeggio, pad.
          Pad only on the intro, the full groove from GO, an extra riser over the last 6 s, a cut and a hit at the
          winner, then a bright major chord and a soft outro on the podium.
  sfx     3-2-1 beeps and a GO tone, a rolling rumble that follows the pack's speed, a whoosh for every jet stream,
          a shutter click and chime at the finish, pops as the podium blocks rise.
The mix is set to -14 LUFS (pyloudnorm) with a simple peak limiter.

    python3 audio.py      writes build/soundtrack.wav for the current build/race.npz
"""
import os

import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt

import settings as C

SR = 44100
BPM = 118.0
BEAT = 60.0 / BPM
CHORDS = [(57, 60, 64), (53, 57, 60), (48, 52, 55), (55, 59, 62)]   # Am F C G (MIDI)


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def env(n, a=0.005, d=0.2):
    t = np.arange(n) / SR
    return np.minimum(t / max(a, 1e-4), 1.0) * np.exp(-t / d)


def lp(x, f, order=2):
    return sosfilt(butter(order, f, "low", fs=SR, output="sos"), x)


def hp(x, f, order=2):
    return sosfilt(butter(order, f, "high", fs=SR, output="sos"), x)


def bp(x, lo, hi):
    return sosfilt(butter(2, [lo, hi], "band", fs=SR, output="sos"), x)


def add(buf, x, t, g=1.0, pan=0.0):
    i = int(t * SR)
    if i >= len(buf) or i + len(x) <= 0:
        return
    x = x[: len(buf) - i]
    l, r = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
    buf[i:i + len(x), 0] += x * g * l * 1.414
    buf[i:i + len(x), 1] += x * g * r * 1.414


RNG = np.random.default_rng(7)


def kick():
    n = int(0.35 * SR)
    t = np.arange(n) / SR
    f = 45 + 110 * np.exp(-t / 0.03)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.001, 0.16)


def clap():
    n = int(0.25 * SR)
    return bp(RNG.normal(size=n), 900, 3500) * env(n, 0.002, 0.07)


def hat(open_=False):
    n = int((0.18 if open_ else 0.05) * SR)
    return hp(RNG.normal(size=n), 7000) * env(n, 0.001, 0.08 if open_ else 0.018)


def pluck(m, d=0.25, bright=4000):
    n = int(d * 1.5 * SR)
    t = np.arange(n) / SR
    f = hz(m)
    x = (2 * ((t * f) % 1) - 1) + 0.5 * (2 * ((t * f * 1.005) % 1) - 1)
    return lp(x, bright) * env(n, 0.003, d * 0.5)


def pad(ms, d):
    n = int(d * SR)
    t = np.arange(n) / SR
    x = sum(np.sin(2 * np.pi * hz(m) * t * (1 + dt)) for m in ms for dt in (-0.003, 0.003))
    a = np.minimum(t / 0.4, 1) * np.minimum((d - t) / 0.4, 1)
    return lp(x, 1800) * a / (2 * len(ms))


def tone(f, d, a=0.004, dec=0.15):
    n = int(d * SR)
    t = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t)) * env(n, a, dec)


def whoosh(d=0.9):
    n = int(d * SR)
    x = RNG.normal(size=n)
    out = np.zeros(n)
    blk = 512
    for i in range(0, n, blk):
        k = i / n
        f = 400 + 3500 * np.sin(np.pi * k)
        out[i:i + blk] = bp(x[i:i + blk], f * 0.7, min(f * 1.4, SR / 2 - 100))
    return out * np.sin(np.pi * np.arange(n) / n) ** 2


def music(total, t_go, t_win, t_pod):
    buf = np.zeros((int(total * SR) + SR, 2))
    bar = 4 * BEAT
    # intro pad
    t = 0.0
    k = 0
    while t < t_go:
        add(buf, pad(CHORDS[k % 4], bar), t, 0.35)
        t += bar
        k += 1
    # groove from GO to the winner
    t = t_go
    step = BEAT / 4
    i = 0
    while t < t_win:
        beat, sub = divmod(i, 4)
        ch = CHORDS[(i // 16) % 4]
        if sub == 0:
            add(buf, kick(), t, 0.9)
            if beat % 2 == 1:
                add(buf, clap(), t, 0.35)
        if sub == 2:
            add(buf, hat(beat % 2 == 1), t, 0.12, 0.3)
            add(buf, pluck(ch[0] - 24, 0.2, 900), t, 0.38)
        if sub == 0:
            add(buf, pluck(ch[0] - 24, 0.2, 900), t, 0.38)
        arp = [ch[0] + 12, ch[1] + 12, ch[2] + 12, ch[1] + 12][sub]
        add(buf, pluck(arp, 0.16, 5000), t, 0.10, -0.25 if sub % 2 else 0.25)
        if i % 16 == 0:
            add(buf, pad(ch, min(bar, t_win - t + 0.05)), t, 0.22)
        if t > t_win - 6.0:                                   # last stretch: 16th hats and a rising tone
            add(buf, hat(), t, 0.08, -0.3)
        t += step
        i += 1
    n = int(6.0 * SR)
    tt = np.arange(n) / SR
    riser = np.sin(2 * np.pi * np.cumsum(300 + 900 * (tt / 6.0) ** 2) / SR) * (tt / 6.0) ** 2
    add(buf, lp(riser, 3000), t_win - 6.0, 0.12)
    # the hit at the line and the podium chord
    add(buf, kick(), t_win, 1.0)
    add(buf, hp(RNG.normal(size=int(1.2 * SR)), 3000) * env(int(1.2 * SR), 0.001, 0.4), t_win, 0.25)
    for m in (69, 73, 76, 81):                                 # A major
        add(buf, pluck(m, 1.6, 6000), t_pod + 0.1, 0.16)
    t = t_pod + 0.1
    k = 0
    while t < total:
        ch = [(57, 61, 64), (54, 57, 61), (50, 54, 57), (52, 56, 59)][k % 4]   # A F#m D E
        add(buf, pad(ch, min(bar, total - t + 0.01)), t, 0.3)
        for j in range(8):
            add(buf, pluck(ch[j % 3] + 12, 0.3, 3500), t + j * BEAT / 2, 0.07)
        t += bar
        k += 1
    return buf


def build(G=None):
    """G: make_video's state (timeline + race). Returns the wav path."""
    if G is None:
        import make_video
        G = make_video.setup()
    fps = C.FPS
    t_count = G["n_intro"] / fps
    t_go = (G["n_intro"] + G["n_count"]) / fps
    t_win = t_go + G["t_win"]
    t_pod = t_go + G["n_race"] / fps
    total = G["n_total"] / fps
    buf = music(total, t_go, t_win, t_pod)
    # countdown
    for j in range(3):
        add(buf, tone(880, 0.25), t_count + j * C.COUNT_S / 3, 0.35)
    add(buf, tone(1320, 0.7, dec=0.35), t_go, 0.4)
    # rolling rumble: brown-ish noise that follows the pack's speed
    r = G["race"]
    n_r = G["n_race"]
    v = r["v"][:n_r].mean(1)
    n = int(n_r / fps * SR)
    noise = lp(np.cumsum(RNG.normal(size=n)) * 0.02, 260, 2)
    noise -= lp(noise, 20, 1)
    gain = np.interp(np.arange(n) / SR, np.arange(n_r) / fps, np.clip(v / 30.0, 0, 1.3))
    add(buf, noise * gain, t_go, 0.9)
    for k, i in G["events"]:
        if k < n_r:
            add(buf, whoosh(), t_go + k / fps, 0.25, 0.3)
    # finish: shutter + chime; podium pops
    add(buf, hp(RNG.normal(size=int(0.03 * SR)), 2000) * env(int(0.03 * SR), 0.0005, 0.008), t_win, 0.6)
    add(buf, tone(1760, 0.8, dec=0.3), t_win + 0.02, 0.18)
    for j, d in enumerate((0.45, 0.3, 0.15)):
        add(buf, tone(520 + 140 * j, 0.15, dec=0.05), t_pod + 0.15 + d, 0.25)
    buf = buf[: int(total * SR)]
    try:
        import pyloudnorm as pyln
        loud = pyln.Meter(SR).integrated_loudness(buf)
        buf *= 10 ** ((-14.0 - loud) / 20)
    except Exception:
        buf *= 0.2 / max(np.sqrt((buf ** 2).mean()), 1e-9)
    peak = np.abs(buf).max()
    if peak > 0.89:                                           # soft-knee limiter
        buf = np.tanh(buf / 0.89) * 0.89
    path = os.path.join(C.BUILD, "soundtrack.wav")
    sf.write(path, buf.astype(np.float32), SR)
    return path


if __name__ == "__main__":
    print(build())
