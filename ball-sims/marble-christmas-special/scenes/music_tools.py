"""Carols from the other props, reverb and loudness for the two long videos."""
import numpy as np, scipy.signal as sig, importlib.util as u, subprocess, sys
import xaud as aud
from paths import *
from xaud import B, SR, CH
def L(p): q = u.spec_from_file_location('x', p); m = u.module_from_spec(q); q.loader.exec_module(m); return m
A = L(REPO + '/marble-stairs-song/songs.py'); D = L(REPO + '/marble-stair-designs/songs.py')
def lev(a, b, target):
    import re
    o = subprocess.run(['ffmpeg', '-hide_banner', '-i', a, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr; I = float(re.findall(r'I:\s+(-?[\d.]+) LUFS', o)[-1]); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', a, '-af', f'volume={target - I:.2f}dB,alimiter=limit=0.86:attack=4:release=60:level=false', '-ar', '48000', b], check=True); print('loudness', I, '->', target)
def irs(sec, rt, seed):
    g = np.random.default_rng(seed); n = int(sec * SR); q = np.arange(n) / SR; o = []
    for c in range(2): z = g.standard_normal(n); lo = sig.lfilter(*sig.butter(1, 2200 / (SR / 2)), z); o.append((lo * 10 ** (-3 * q / rt) + (z - lo) * 10 ** (-3 * q / (rt * .4))) * np.minimum(1, q / .012)); o[-1] /= np.sqrt((o[-1] ** 2).sum())
    return o
