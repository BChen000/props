"""The sound of the scene: the game's own sounds at the times index.html lists (out/cues.json), a synthesized sub-bass
thump under the slam and each summon, set to -14 LUFS and soft-limited under -1 dBFS (it lands near -15 LUFS).
  node render.mjs info && python mix.py   -> out/mix.wav"""
import json, os, subprocess, numpy as np, soundfile as sf, pyloudnorm as pyln

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 48000
CUES = json.load(open(os.path.join(HERE, 'out', 'cues.json')))
DUR = float(os.environ.get('DUR', '6.4'))
N = int(SR * DUR)


def load(n):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(HERE, 'snd', n + '.ogg'), '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True).stdout
    return np.frombuffer(raw, np.float32)


S = {}
buf = np.zeros(N + SR * 13, np.float32)
for c in CUES:
    x = S.setdefault(c['n'], load(c['n']))
    r = c.get('r', 1)
    if r != 1:
        x = np.interp(np.arange(0, len(x) - 1, r), np.arange(len(x)), x).astype(np.float32)
    i = int(c['t'] * SR)
    buf[i:i + len(x)] += x * c['v']


def thump(t, f0, f1, dur, v):
    n = int(dur * SR); tt = np.arange(n) / SR
    f = f1 + (f0 - f1) * np.exp(-tt * 9)
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 5.5) * v
    i = int(t * SR); buf[i:i + n] += y.astype(np.float32)


ix = {c['n']: c['t'] for c in CUES}
thump(ix['slam'], 95, 38, 1.4, 0.9)
for c in CUES:
    if c['n'] in ('wither', 'gust2'):
        thump(c['t'], 80, 34, 1.1, 0.55)
out = buf[:N]
fade = int(0.35 * SR); out[-fade:] *= np.linspace(1, 0, fade)
meter = pyln.Meter(SR)
out = pyln.normalize.loudness(out.astype(np.float64), meter.integrated_loudness(out.astype(np.float64)), -14.0)
peak = np.max(np.abs(out)); lim = 10 ** (-1 / 20)
if peak > lim:  # soft-knee limiter on the loudest moments
    out = np.tanh(out / lim) * lim
sf.write(os.path.join(HERE, 'out', 'mix.wav'), np.stack([out, out], 1).astype(np.float32), SR)
print('mix: %.2f s, %.1f LUFS, peak %.2f dBFS' % (len(out) / SR, meter.integrated_loudness(out), 20 * np.log10(np.max(np.abs(out)) + 1e-9)))
