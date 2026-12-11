"""A soft background bed for the long-form, synthesized with numpy (no samples): warm pads on C - Am - F - G at 84
bpm, a round sine bass, a quiet brushed shaker and a soft kick, all in C major so the marbles' pentatonic notes sit
on top of it. It keeps the flow going over the cards and the cuts.

  python3 music.py 400 build/final/music.wav     # seconds, output
"""
import sys

import numpy as np
import scipy.signal as sig

# ===================================================================== SETTINGS
SR = 48000
BPM = 84
CHORDS = [("C", [48, 55, 60, 64, 67]), ("Am", [45, 52, 57, 60, 64]), ("F", [41, 53, 57, 60, 65]),
          ("G", [43, 50, 55, 59, 62])]
PAD_GAIN, BASS_GAIN, SHAKER_GAIN, KICK_GAIN = 0.11, 0.16, 0.025, 0.10
FADE_IN, FADE_OUT = 2.0, 3.0
# ================================================================= END SETTINGS


def mtof(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def pad(notes, dur, rng):
    n = int(dur * SR)
    t = np.arange(n) / SR
    y = np.zeros(n)
    for m in notes[1:]:
        for det in (-0.07, 0.0, 0.07):
            f = mtof(m) * 2 ** (det / 12)
            ph = rng.uniform(0, 2 * np.pi)
            y += sig.sawtooth(2 * np.pi * f * t + ph, 0.5) * 0.6 + np.sin(2 * np.pi * f * t + ph) * 0.4
    b, a = sig.butter(2, 1400 / (SR / 2))
    y = sig.lfilter(b, a, y) / (len(notes) * 3)
    env = np.minimum(1, t / 0.6) * np.minimum(1, (dur - t) / 0.5).clip(0, 1)
    return y * env


def bass(m, dur):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = mtof(m - 12)
    y = np.sin(2 * np.pi * f * t) + 0.2 * np.sin(4 * np.pi * f * t)
    return y * np.minimum(1, t / 0.02) * np.exp(-t / 1.6) * np.minimum(1, (dur - t) / 0.1).clip(0, 1)


def kick():
    n = int(0.35 * SR)
    t = np.arange(n) / SR
    f = 50 + 70 * np.exp(-t * 30)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9)


def shaker(rng):
    n = int(0.09 * SR)
    y = rng.standard_normal(n) * np.exp(-np.arange(n) / (0.025 * SR))
    b, a = sig.butter(2, [5000 / (SR / 2), 12000 / (SR / 2)], btype="band")
    return sig.lfilter(b, a, y)


def build(total):
    rng = np.random.default_rng(5)
    beat = 60.0 / BPM
    bar = 4 * beat
    out = np.zeros((2, int((total + 4) * SR)))

    def put(y, t, g, pan=0.0):
        i = int(t * SR)
        j = min(out.shape[1], i + len(y))
        out[0, i:j] += y[:j - i] * g * (1 - pan) / 1.0
        out[1, i:j] += y[:j - i] * g * (1 + pan) / 1.0

    k = kick()
    nb = int(total / bar) + 1
    for b in range(nb):
        name, notes = CHORDS[b % len(CHORDS)]
        t0 = b * bar
        put(pad(notes, bar + 0.4, rng), t0, PAD_GAIN, -0.2 + 0.4 * (b % 2))
        put(bass(notes[0], bar * 0.95), t0, BASS_GAIN)
        put(bass(notes[0], beat * 1.4), t0 + 2.5 * beat, BASS_GAIN * 0.6)
        for q in range(4):
            if q in (0, 2):
                put(k, t0 + q * beat, KICK_GAIN)
            put(shaker(rng), t0 + (q + 0.5) * beat, SHAKER_GAIN, 0.3)
            put(shaker(rng), t0 + (q + 0.75) * beat, SHAKER_GAIN * 0.5, -0.3)
    out = out[:, :int(total * SR)]
    t = np.arange(out.shape[1]) / SR
    env = np.minimum(1, t / FADE_IN) * np.clip((total - t) / FADE_OUT, 0, 1)
    return out * env


def write(path, y):
    from scipy.io import wavfile
    y = np.clip(y, -1, 1)
    wavfile.write(path, SR, (y.T * 32767).astype(np.int16))


if __name__ == "__main__":
    write(sys.argv[2], build(float(sys.argv[1])))
