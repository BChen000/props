"""Synthesized sounds for the three videos, and a mixer whose output loops: everything is played three times and the third pass is kept."""
import os
import sys
import numpy as np
import scipy.signal as sig

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "marble-raytrace-kit"))
import bells as B  # noqa: E402

SR = B.SR
_r = np.random.default_rng(5)
mtof = B.mtof


def partials(f, dur, parts, att=0.002):
    t = np.arange(int(dur * SR)) / SR
    y = np.zeros(len(t))
    for ratio, amp, tau in parts:
        if f * ratio < SR * 0.45:
            y += amp * np.sin(2 * np.pi * f * ratio * t) * np.exp(-t / tau)
    n = max(2, int(att * SR))
    y[:n] *= 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, n))
    k = min(len(y) // 3, int(0.03 * SR))
    y[-k:] *= np.linspace(1, 0, k)
    return y


def noise(lo, hi, tau, dur):
    n = int(dur * SR)
    return sig.lfilter(*sig.butter(2, [lo / (SR / 2), hi / (SR / 2)], btype="band"), _r.standard_normal(n)) * np.exp(-np.arange(n) / SR / tau)


def add_tick(y, lo, hi, amp, tau=0.003):
    n = min(len(y), int(0.02 * SR))
    y[:n] += amp * noise(lo, hi, tau, n / SR)[:n]
    return y


def kalimba(f):
    k = 0.55 * (440 / f) ** 0.4
    return add_tick(partials(f, 5 * k, [(1, 1, k), (2.0, 0.12, k * 0.5), (5.4, 0.16, 0.05), (8.9, 0.06, 0.03)]), 1500, 6000, 0.12)


def pizz(f, tau=0.24):
    k = tau * (220 / f) ** 0.35
    return add_tick(partials(f, 7 * k, [(n, np.sin(np.pi * n * 0.22) / n ** 1.25, k / (0.7 + 0.3 * n)) for n in range(1, 14)]), 500, 3500, 0.2)


def harp(f):
    k = 0.9 * (261.6 / f) ** 0.4
    return add_tick(partials(f, min(3.0, 4 * k), [(n, 1 / n ** 1.7 * (1 if n % 5 else 0.3), k / (1 + 0.5 * n)) for n in range(1, 10)]), 800, 4000, 0.05)


def chime(f, tau=1.3):
    """A thick metal bar with a wooden tap."""
    return add_tick(partials(f, 3.2, [(1, 1, tau), (2.756, 0.34, tau * 0.4), (5.404, 0.14, tau * 0.18), (8.93, 0.05, tau * 0.08)]), 700, 3500, 0.10)


def wood(f, tau=0.05, amp=0.5):
    return add_tick(partials(f, 0.25, [(1, 1, tau), (2.6, 0.4, tau * 0.6), (4.1, 0.2, tau * 0.4)], 0.001), 900, 5000, amp, 0.004)


def pad(fs, dur, bright=1100):
    t = np.arange(int(dur * SR)) / SR
    y = np.zeros(len(t))
    for f in fs:
        for det in (0.9972, 1.0, 1.0031):
            ph = _r.uniform(0, 6.28)
            for n in range(1, 9):
                y += np.sin(2 * np.pi * f * det * n * t + ph * n) / n ** 1.25
    y = sig.lfilter(*sig.butter(2, bright / (SR / 2)), y) / len(fs) / 3
    a, r = int(0.42 * SR), int(0.75 * SR)
    env = np.ones(len(t))
    env[:a] = 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, a))
    env[-r:] = 0.5 + 0.5 * np.cos(np.linspace(0, np.pi, r))
    return y * env


def on_phase(t, f):
    """Move a note by under half a wave so every note of this pitch starts on the same phase: a repeat can't cancel the ring of the last one."""
    return t + ((-f * t + 0.5) % 1.0 - 0.5) / f


def choke(y, gap, fade=0.018):
    """Let a note ring until its bar is struck again, `gap` seconds later."""
    n, m = int(gap * SR), int(fade * SR)
    if len(y) <= n:
        return y
    y = np.array(y[:n + m // 3])
    y[-m:] *= np.cos(np.linspace(0, np.pi / 2, len(y[-m:]))) ** 2
    return y


def loop_mix(events, T, wet=0.35, path=None, low=35):
    """events: (time, sound, gain, pan)."""
    n = int(round(T * SR))
    buf = np.zeros((2, 3 * n + SR * 6))
    for t, y, g, p in events:
        for k in range(3):
            B.add(buf, y, t % T + k * T, g, p)
    ir = B.reverb_ir()
    w = np.stack([sig.fftconvolve(buf[c], ir[c])[:buf.shape[1]] for c in range(2)])
    mix = sig.lfilter(*sig.butter(2, low / (SR / 2), btype="high"), buf * 0.82 + w * wet, axis=1)[:, 2 * n:3 * n]
    mix = mix / np.abs(mix).max() * 0.89
    mix = np.tanh(mix * 1.12) / np.tanh(1.12)
    out = (mix.T * 32767 * 0.97).astype(np.int16)
    if path:
        B.write_wav(path, out)
    return out
