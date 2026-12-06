"""The final mix: voice (-16 LUFS) + a note-block winter soundtrack in D major (flute and harp over D-A-Bm-G at 92 BPM,
-28 LUFS, ducked 6 dB under the voice) + the game's sound effects at out/cues.json times (-23 LUFS, ducked 4 dB),
limited at -1 dBFS.
  VO=out/narration/vo.wav python mix.py   -> out/mix.wav
The music follows the story: ice chimes in the snowy hook, a harp/guitar groove for the town at work, a rising bell
line through the years of growth, bass and hats for the three engines of growth, a dead stop and a low bass for the
price-doubling trap, and the full chord again at the end."""
import json, os, subprocess, numpy as np, soundfile as sf, pyloudnorm as pyln
from scipy.ndimage import uniform_filter1d, minimum_filter1d

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 48000; DUR = float(json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'warp.json')))[-1][0]); N = int(SR * DUR)
BPM = 104; BEAT = 60 / BPM; BAR = 4 * BEAT
# chords as note offsets from F# (the note-block sample pitch): D, A, Bm, G
PROG = [(-4, [-4, 0, 3]), (3, [3, 7, 10]), (5, [5, 8, 12]), (1, [1, 5, 8])]
SECTIONS = [  # (start, end, mode)
    (0.0, 1.4, 'stop'), (1.4, 6.0, 'hook'), (6.0, 12.8, 'gui'), (12.8, 17.25, 'groove'), (17.25, 18.4, 'stop'), (18.4, 23.5, 'drive'),
    (23.5, 24.6, 'stop'), (24.6, 33.6, 'bells'), (33.6, 37.4, 'groove'), (37.4, 40.0, 'title'), (40.0, 50.6, 'drive'), (50.6, 56.5, 'outro')]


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
WA = json.load(open(os.path.join(HERE, 'warp.json')))
def fw(t):  # animation (old) time -> video time
    for i in range(1, len(WA)):
        if t <= WA[i][1]:
            (a0, b0), (a1, b1) = WA[i - 1], WA[i]; return a0 + (a1 - a0) * (t - b0) / max(1e-6, b1 - b0)
    return WA[-1][0]
SECTIONS = [(fw(a), fw(b), m_) for a, b, m_ in SECTIONS]
for c in json.load(open(os.path.join(HERE, 'out', 'cues.json'))):
    if c['v'] > 0:
        put(sfx, c['n'], fw(c['t']), c.get('r', 1), c['v'])


INS = os.path.join(HERE, 'insert.json')
if os.path.exists(INS):  # the extra piston shot spliced into the read: its sounds in video time
    i0, i1 = json.load(open(INS)); d = i1 - i0
    for f, n, r, v in [(0.5, 'bassn', 0.5, 0.45), (0.52, 'piston', 0.9, 0.7), (0.56, 'gj_shout3', 1.0, 0.55), (0.74, 'pistonin', 1.0, 0.5), (0.8, 'piston', 1.1, 0.35)]:
        put(sfx, n, i0 + f * d, r, v)


def mode_at(t):
    for a, b, m in SECTIONS:
        if a <= t < b:
            return m
    return 'outro'


rng = np.random.default_rng(4)
PENTA = [-4, -2, 0, 3, 5, 8, 10]  # D major pentatonic above F#
step = BEAT / 2
t = 0.0; k = 0
while t < DUR:
    m = mode_at(t); bar = int(t / BAR); root, ch = PROG[bar % 4]; e = k % 8
    arp = [ch[0], ch[1], ch[2], ch[1] + 12, ch[2], ch[1], ch[0] + 12, ch[1]]
    if m in ('groove', 'drive', 'bells'):
        if e in (0, 4): put(mus, 'bd', t, 1, 0.45)
        if e in (2, 6) and m != 'bells': put(mus, 'snare', t, 1, 0.25)
        put(mus, 'hat', t, 1.0 if e % 2 == 0 else 1.15, 0.12 if e % 2 else 0.18)
        if m == 'drive': put(mus, 'hat', t + step / 2, 1.2, 0.1)
        if e in (0, 3, 6): put(mus, 'bass', t, rt(root), 0.5)
        put(mus, 'harp' if m != 'drive' else 'guitar', t, rt(arp[e]), 0.22 if m != 'drive' else 0.16)
        if m == 'bells' and e % 2 == 0: put(mus, 'nbell', t, rt(arp[e]), 0.16)
        if m == 'groove' and e in (0, 5): put(mus, 'flute', t, rt(ch[2]), 0.1)
    elif m == 'gui':
        if e == 0: put(mus, 'bass', t, rt(root - 12), 0.55)
        if e % 2 == 0: put(mus, 'chime', t, rt(arp[e] - 12), 0.12)
    elif m == 'stop':
        if e == 0: put(mus, 'bass', t, rt(-7), 0.6)
        if e == 4: put(mus, 'didg', t, rt(-7), 0.25)
        if rng.random() < 0.3: put(mus, 'xylo', t, rt(int(rng.choice([-1, 0, 3, 6])) - 12), 0.1)
    elif m == 'hook':
        if rng.random() < 0.55: put(mus, 'chime', t + rng.random() * 0.05, rt(int(rng.choice(PENTA)) - 12), 0.14)
        if e == 0: put(mus, 'bass', t, rt(-4 - 12), 0.4)
    elif m == 'title':
        put(mus, 'hat', t, 1.0, 0.14)
        if e in (0, 4): put(mus, 'bd', t, 1, 0.45)
        if e % 2 == 0: put(mus, 'bass', t, rt(-4), 0.4)
    elif m == 'outro':
        if e == 0:
            for j, n in enumerate(ch): put(mus, 'nbell', t + j * 0.05, rt(n), 0.17)
            put(mus, 'bass', t, rt(root), 0.42)
        if e in (2, 6): put(mus, 'harp', t, rt(arp[e]), 0.15)
    t += step; k += 1
for j, n in enumerate([-4, 0, 3, 8]):  # final chord under "GDP"
    put(mus, 'nbell', fw(46.7) + j * 0.06, rt(n), 0.22); put(mus, 'harp', fw(46.7) + j * 0.06, rt(n + 12), 0.12)

sfx, mus = sfx[:N], mus[:N]
vo, _ = sf.read(os.environ.get('VO', os.path.join(HERE, 'out', 'narration', 'vo.wav')), dtype='float32'); vo = vo[:N]
if len(vo) < N: vo = np.pad(vo, (0, N - len(vo)))
m = pyln.Meter(SR)
to_lufs = lambda x, target: x * 10 ** ((target - m.integrated_loudness(x)) / 20)
mus = to_lufs(mus, -28.0); sfx = to_lufs(sfx, -23.0)
env = np.sqrt(np.maximum(uniform_filter1d(vo.astype(np.float64) ** 2, int(0.05 * SR)), 0)); act = np.clip((20 * np.log10(env + 1e-9) + 45) / 12, 0, 1)
act = uniform_filter1d(act, int(0.25 * SR))
duck_m = 10 ** (-6 * act / 20); duck_s = 10 ** (-4 * act / 20)
fade = np.ones(N); fade[:int(0.3 * SR)] = np.linspace(0, 1, int(0.3 * SR)); fade[int(53.3 * SR):] = np.linspace(1, 0, N - int(53.3 * SR))
mix = (vo + mus * duck_m + sfx * duck_s) * fade
pk = np.abs(mix).max(); lim = 10 ** (-1 / 20)
if pk > lim:
    g = minimum_filter1d(np.minimum(1, lim / (np.abs(mix) + 1e-9)), int(0.01 * SR))
    mix = mix * uniform_filter1d(g, int(0.005 * SR))
mix = np.clip(mix, -lim, lim)
print('mix LUFS', round(m.integrated_loudness(mix), 2), 'peak', round(20 * np.log10(np.abs(mix).max()), 2))
sf.write(os.environ.get('MIXOUT', os.path.join(HERE, 'out', 'mix.wav')), mix.astype(np.float32), SR, subtype='FLOAT')
