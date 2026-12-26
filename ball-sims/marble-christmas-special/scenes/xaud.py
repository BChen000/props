"""Bells, bass, sleigh bells, marble knocks and mastering for the Christmas videos."""
import os, subprocess, sys
import numpy as np, scipy.signal as sig
from paths import *
sys.path.insert(0, REPO + '/marble-raytrace-kit')
import bells as B
SR = 48000
CH = {'C': (0, 4, 7), 'F': (5, 9, 12), 'G': (7, 11, 14), 'G7': (7, 11, 17), 'Am': (9, 12, 16), 'Dm': (2, 5, 9), 'E7': (4, 8, 14), 'D7': (2, 6, 12), 'Em': (4, 7, 11), 'D': (2, 6, 9), 'A': (9, 13, 16), 'A7': (9, 13, 19), 'B7': (11, 15, 21), 'Gm': (7, 10, 14), 'Eb': (3, 7, 10), 'Bb': (10, 14, 17), 'E': (4, 8, 11), 'Bm': (11, 14, 18), 'Cm': (0, 3, 7)}


class Track:
    def __init__(s, dur, seed=7):
        s.dur = dur; s.b = np.zeros((2, int((dur + 4) * SR))); s.fx = np.zeros_like(s.b); s.r = B.reset_rng(seed); s.g = np.random.default_rng(seed); s.c = {}

    def note(s, t, m, gain=.5, kind='lead', pan=0.0):
        k = (round(m, 2), kind)
        if k not in s.c: s.c[k] = B.bell(B.mtof(m), kind=kind)
        B.add(s.b, s.c[k], t, gain, pan)

    def chord(s, t, name, gain=.12, base=60, bass=.30, tr=0):
        q = CH[name]; s.note(t, base - 24 + tr + q[0] % 12, bass, 'bass')
        for i, x in enumerate(q): s.note(t + .012 * i, base + tr + x, gain, 'inner', (-.35, .35, 0)[i])

    def sleigh(s, t, gain=.05):
        if 'sl' not in s.c:
            n = int(.22 * SR); q = np.arange(n) / SR; y = np.zeros(n)
            for f in s.g.uniform(5200, 11500, 26): y += np.sin(2 * np.pi * f * q + s.g.uniform(0, 6)) * np.exp(-q / s.g.uniform(.02, .075)) * s.g.uniform(.3, 1)
            y += sig.lfilter(*sig.butter(2, 6000 / (SR / 2), 'high'), s.g.standard_normal(n)) * np.exp(-q / .018) * 2.0; s.c['sl'] = y / np.abs(y).max()
        B.add(s.b, s.c['sl'], t, gain, .25)

    def pad(s, t, d, name, gain=.03, base=48, tr=0):
        n = int((d + .6) * SR); q = np.arange(n) / SR; e = np.minimum(1, q / .35) * np.minimum(1, np.maximum(0, (d + .6 - q) / .6)); y = np.zeros((2, n))
        for x in CH[name]:
            for o, a in ((0, 1), (12, .5)):
                for dt, ch in ((-.06, 0), (.06, 1)): f = B.mtof(base + tr + x + o + dt); y[ch] += a * (np.sin(2 * np.pi * f * q) + .25 * np.sin(4 * np.pi * f * q))
        i = int(t * SR); n = min(n, s.b.shape[1] - i)
        if n > 0: s.b[:, i:i + n] += (y * e)[:, :n] * gain

    def knock(s, t, speed, mat, gain=1.0, pan=0.0):
        f = {1: (620, 1050, .016, .45), 2: (1900, 3000, .05, .3), 3: (2400, 3600, .03, .35), 4: (330, 480, .012, .3), 5: (150, 240, .02, .9), 6: (800, 1300, .012, .4), 7: (2700, 4200, .0045, .55), 9: (150, 260, .02, .9)}.get(int(mat), (600, 900, .015, .4))
        k = ('k', int(mat), int(s.g.integers(8)))
        if k not in s.c: s.c[k] = B.knock(s.g.uniform(*f[:2]), f[2], f[3], .22 if mat in (2, 3) else .10)
        B.add(s.fx, s.c[k], t, gain * min(1, speed / 4) ** 1.3 * {7: .10, 2: .10, 3: .13, 5: .35, 9: .35}.get(int(mat), .22), pan)

    def whoosh(s, t, d=.7, gain=.1, f0=300, f1=2400):
        n = int(d * SR); q = np.linspace(0, 1, n); x = s.g.standard_normal(n); lp = np.zeros(n); a = 1 - np.exp(-2 * np.pi * (f0 + (f1 - f0) * np.sin(np.pi * q)) / SR); y = 0.0
        x = sig.lfilter(*sig.butter(1, [f0 / (SR / 2), min(.95, 2 * f1 / (SR / 2))], 'band'), x); B.add(s.fx, x * np.sin(np.pi * q) ** 2, t, gain, 0)

    def write(s, path, lufs=-13.0, wet=.34, fxgain=1.0):
        s.b += s.fx * fxgain; y = B.master(s.b, s.dur); B.write_wav(path + '.tmp.wav', y)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', path + '.tmp.wav', '-af', f'loudnorm=I={lufs}:TP=-1.2:LRA=11', '-ar', '48000', path], check=True); os.remove(path + '.tmp.wav')


def joy():
    sys.path.insert(0, REPO + '/marble-stairs-song'); import importlib.util as u
    q = u.spec_from_file_location('stairsongs', REPO + '/marble-stairs-song/songs.py'); m = u.module_from_spec(q); q.loader.exec_module(m); return m._joy()
