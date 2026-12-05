"""The final mix: voice (-16 LUFS) + a note-block soundtrack in A minor (desert banjo groove over Am-G-F-E at 100 BPM,
-28 LUFS, ducked 6 dB under the voice) + the game's sound effects at out/cues.json times (-23 LUFS, ducked 4 dB),
limited at -1 dBFS.
  VO=out/narration/vo.wav python mix.py   -> out/mix.wav
The music follows the story: groove in the village, drums out and xylophone sparkle in the cave, double-time hats in
the bread rush, a dead stop for the price hike, bells at sunset."""
import json, os, subprocess, numpy as np, soundfile as sf, pyloudnorm as pyln
from scipy.ndimage import uniform_filter1d, minimum_filter1d

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 48000; DUR = 44.0; N = int(SR * DUR)
BPM = 100; BEAT = 60 / BPM; BAR = 4 * BEAT
# chords as note offsets from F# (the note-block sample pitch): Am, G, F, E
PROG = [(3, [3, 6, 10]), (1, [1, 5, 8]), (-1, [-1, 3, 6]), (-2, [-2, 2, 5])]
SECTIONS = [  # (start, end, mode)
    (0.0, 2.15, 'hook'), (2.15, 4.4, 'title'), (4.4, 10.05, 'groove'), (10.05, 16.15, 'cave'), (16.15, 22.6, 'groove'),
    (22.6, 25.2, 'groove'), (25.2, 27.9, 'rush'), (27.9, 29.0, 'stop'), (29.0, 31.0, 'groove'), (31.0, 36.2, 'bells'),
    (36.2, 44.0, 'outro')]


def load(n):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(HERE, 'snd', n + '.ogg'), '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'],
                         capture_output=True).stdout
    return np.frombuffer(raw, np.float32)


S = {}


def put(buf, n, t, r=1.0, v=1.0):
    x = S.setdefault(n, load(n))
    if r != 1.0:
        x = np.interp(np.arange(0, len(x) - 1, r), np.arange(len(x)), x).astype(np.float32)
    i = int(t * SR)
    if 0 <= i < len(buf):
        buf[i:i + len(x)] += x[:len(buf) - i] * v


rt = lambda n: 2 ** (n / 12)
sfx = np.zeros(N + SR, np.float32); mus = np.zeros(N + SR, np.float32)
for c in json.load(open(os.path.join(HERE, 'out', 'cues.json'))):
    if c['v'] > 0:
        put(sfx, c['n'], c['t'], c.get('r', 1), c['v'])


def mode_at(t):
    for a, b, m in SECTIONS:
        if a <= t < b:
            return m
    return 'outro'


rng = np.random.default_rng(4)
PENTA = [3, 6, 8, 10, 13, 15]  # A minor pentatonic above F#
step = BEAT / 2
t = 0.0; k = 0
while t < DUR:
    m = mode_at(t); bar = int(t / BAR); root, ch = PROG[bar % 4]; e = k % 8  # eighth within the bar
    if m in ('groove', 'rush', 'bells'):
        if e in (0, 4): put(mus, 'bd', t, 1, 0.55)
        if e in (2, 6): put(mus, 'snare', t, 1, 0.35)
        put(mus, 'hat', t, 1.0 if e % 2 == 0 else 1.15, 0.16 if e % 2 else 0.22)
        if m == 'rush': put(mus, 'hat', t + step / 2, 1.2, 0.14)
        if e in (0, 3, 4): put(mus, 'bass', t, rt(root), 0.55)
        arp = [ch[0], ch[1], ch[2], ch[1], ch[0], ch[2] - 12, ch[0], ch[1]]
        inst = 'nbell' if m == 'bells' else 'banjo'
        if m != 'bells' or e % 2 == 0:
            put(mus, inst, t, rt(arp[e] - (12 if inst == 'nbell' else 0)), 0.26 if inst == 'banjo' else 0.2)
        if m == 'rush': put(mus, 'banjo', t + step / 2, rt(arp[(e + 3) % 8]), 0.16)
    elif m == 'cave':
        if e == 0: put(mus, 'bass', t, rt(root - 12), 0.6)
        if rng.random() < 0.45: put(mus, 'xylo', t + rng.random() * 0.05, rt(int(rng.choice(PENTA)) - 12 + 12 * int(rng.random() < 0.3)), 0.14)
        if e == 4 and t > 11.3: put(mus, 'chime', t, rt(ch[1] - 12), 0.12)
    elif m == 'hook':
        put(mus, 'hat', t, 1.0, 0.1)
    elif m == 'title':
        put(mus, 'hat', t, 1.0, 0.16)
        if e in (0, 4): put(mus, 'bd', t, 1, 0.5)
        if e % 2 == 0: put(mus, 'bass', t, rt(3), 0.4)
    elif m == 'outro':
        if e == 0:
            for j, n in enumerate(ch): put(mus, 'nbell', t + j * 0.05, rt(n - 12), 0.18)
            put(mus, 'bass', t, rt(root), 0.45)
        if e in (2, 6): put(mus, 'harp', t, rt(ch[e // 2 % 3]), 0.14)
    t += step; k += 1
for tt, n in [(0.25, 3), (0.74, 6), (1.2, 10), (1.62, 15)]:
    put(mus, 'bass', tt, rt(n - 12), 0.6)
for j, n in enumerate([3, 6, 10, 15]):  # final chord under "inflation"
    put(mus, 'nbell', 39.8 + j * 0.06, rt(n - 12), 0.22); put(mus, 'harp', 39.8 + j * 0.06, rt(n), 0.12)

sfx, mus = sfx[:N], mus[:N]
vo, _ = sf.read(os.environ.get('VO', os.path.join(HERE, 'out', 'narration', 'vo.wav')), dtype='float32'); vo = vo[:N]
if len(vo) < N: vo = np.pad(vo, (0, N - len(vo)))
m = pyln.Meter(SR)
to_lufs = lambda x, target: x * 10 ** ((target - m.integrated_loudness(x)) / 20)
mus = to_lufs(mus, -28.0); sfx = to_lufs(sfx, -23.0)
env = np.sqrt(np.maximum(uniform_filter1d(vo.astype(np.float64) ** 2, int(0.05 * SR)), 0)); act = np.clip((20 * np.log10(env + 1e-9) + 45) / 12, 0, 1)
act = uniform_filter1d(act, int(0.25 * SR))
duck_m = 10 ** (-6 * act / 20); duck_s = 10 ** (-4 * act / 20)
fade = np.ones(N); fade[:int(0.3 * SR)] = np.linspace(0, 1, int(0.3 * SR)); fade[int(42.6 * SR):] = np.linspace(1, 0, N - int(42.6 * SR))
mix = (vo + mus * duck_m + sfx * duck_s) * fade
pk = np.abs(mix).max(); lim = 10 ** (-1 / 20)
if pk > lim:
    g = minimum_filter1d(np.minimum(1, lim / (np.abs(mix) + 1e-9)), int(0.01 * SR))
    mix = mix * uniform_filter1d(g, int(0.005 * SR))
mix = np.clip(mix, -lim, lim)
print('mix LUFS', round(m.integrated_loudness(mix), 2), 'peak', round(20 * np.log10(np.abs(mix).max()), 2))
sf.write(os.environ.get('MIXOUT', os.path.join(HERE, 'out', 'mix.wav')), mix.astype(np.float32), SR, subtype='FLOAT')
