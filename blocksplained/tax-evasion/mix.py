"""The final mix: GJ's ElevenLabs read (out/vo.wav, -16 LUFS, from narration/place_read.py) + a note-block score in
D minor at the dance's 136 BPM (-27 LUFS, ducked 6 dB under the voice) + the game's sounds at the times index.html lists
(out/cues.json, -21 LUFS, ducked 3 dB) + synthesized sub thumps under the stakes piston, the bars and the last emerald,
limited at -1 dBFS.
  node render.mjs info && python mix.py   -> out/mix.wav
The score follows the story, with its sections placed from words.json, so it follows whichever read is placed: a dance
groove under the hook, a menace for the piston, bells for the trade and the tax, a sneaky pluck for the cheat, chimes under
the cards, a driving beat while Blockrates checks the books, the menace for Al Capone, a ticking pulse for the sunrise, a
dead stop at the bars, the menace for the Block Buster, and the dance groove again for the tax bracket."""
import json, os, subprocess, numpy as np, soundfile as sf, pyloudnorm as pyln
from scipy.ndimage import uniform_filter1d, minimum_filter1d

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 48000; DUR = float(os.environ.get('DUR', json.load(open(os.path.join(HERE, 'timing.json')))['dur'])); N = int(SR * DUR)
BPM = 136; BEAT = 60 / BPM; BAR = 4 * BEAT
# chords as offsets from F# (the note-block sample pitch): Dm, Bb, C, Am
PROG = [(-4, [-4, -1, 3]), (-8, [-8, -4, -1]), (-6, [-6, -2, 1]), (-9, [-9, -6, -2])]
W = json.load(open(os.path.join(HERE, 'words.json')))
L = {}
for w in W:
    L.setdefault(w['line'], w['s'])
word = lambda k, line: next(w['s'] for w in W if w['k'] == k and w['line'] == line)
STUCK, LAST, BRACKET = word('stuck', 15), word('last', 16), word('bracket', 17)
SECTIONS = [(0, L[1], 'dance'), (L[1], L[2], 'menace'), (L[2], L[5], 'bells'), (L[5], L[8], 'sneak'), (L[8], L[10], 'gui'),
            (L[10], L[13], 'drive'), (L[13], L[14], 'menace'), (L[14], L[15], 'tick'), (L[15], STUCK, 'drive'), (STUCK, L[16], 'stop'),
            (L[16], BRACKET - 0.3, 'menace'), (BRACKET - 0.3, DUR, 'dance')]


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


def thump(buf, t, f0, f1, dur, v):
    n = int(dur * SR); tt = np.arange(n) / SR
    f = f1 + (f0 - f1) * np.exp(-tt * 9)
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 5.5) * v
    i = int(t * SR); buf[i:i + n] += y[:max(0, len(buf) - i)].astype(np.float32)


rt = lambda n: 2 ** (n / 12)
sfx = np.zeros(N + SR * 6, np.float32); mus = np.zeros(N + SR * 6, np.float32)
CUES = json.load(open(os.path.join(HERE, 'out', 'cues.json')))
for c in CUES:
    if c['v'] > 0:
        put(sfx, c['n'], c['t'], c.get('r', 1), c['v'])
ix = {}
for c in CUES:
    ix.setdefault(c['n'], []).append(c['t'])
thump(sfx, word('piston', 1), 95, 38, 1.2, 0.8)                # the stakes: the piston fires
thump(sfx, STUCK, 85, 34, 1.0, 0.7)                             # wedged in the bars
thump(sfx, LAST, 100, 34, 1.4, 0.9)                             # the last emerald, the piston stops short


def mode_at(t):
    for a, b, m in SECTIONS:
        if a <= t < b:
            return m
    return 'none'


rng = np.random.default_rng(4)
step = BEAT / 2; t = 0.0; k = 0
while t < DUR:
    m = mode_at(t); bar = int(t / BAR); root, ch = PROG[bar % 4]; e = k % 8
    arp = [ch[0], ch[1], ch[2], ch[1] + 12, ch[2], ch[1], ch[0] + 12, ch[1]]
    if m == 'menace':
        if e == 0: put(mus, 'bass', t, rt(-4 - 12 + 12), 0.6); put(mus, 'didg', t, rt(-4), 0.3)
        if e in (0, 3, 6): put(mus, 'bd', t, 0.8, 0.5)
        if e == 4: put(mus, 'bassn', t, rt(-3), 0.35)
    elif m == 'dance':
        if e in (0, 4): put(mus, 'bd', t, 1, 0.5)
        if e in (2, 6): put(mus, 'clap1', t, 1, 0.22)
        put(mus, 'hat', t, 1.0 if e % 2 == 0 else 1.15, 0.12 if e % 2 else 0.18)
        if e in (0, 3, 6): put(mus, 'bass', t, rt(root), 0.55)
        if e in (1, 3, 5, 7): put(mus, 'pling', t, rt(arp[e]), 0.12)
    elif m == 'sneak':
        if e in (0, 3): put(mus, 'bassn', t, rt(root + (0 if e == 0 else 7)), 0.4)
        if e in (2, 6): put(mus, 'xylo', t, rt(arp[e] - 12), 0.14)
        if e == 7: put(mus, 'hat', t, 1.3, 0.1)
    elif m == 'tick':
        put(mus, 'hat', t, 1.25, 0.14 if e % 2 == 0 else 0.08)
        if e == 0: put(mus, 'bass', t, rt(-4), 0.55); put(mus, 'didg', t, rt(-4), 0.2)
        if e == 4: put(mus, 'bass', t, rt(-3), 0.45)
    elif m == 'hush':
        if e == 0: put(mus, 'bass', t, rt(-4), 0.35)
        if rng.random() < 0.25: put(mus, 'xylo', t, rt(int(rng.choice([-4, -1, 3, 4])) - 12), 0.09)
    elif m in ('groove', 'drive', 'gallop'):
        if e in (0, 4): put(mus, 'bd', t, 1, 0.45)
        if e in (2, 6): put(mus, 'snare', t, 1, 0.25 if m != 'gallop' else 0.18)
        put(mus, 'hat', t, 1.0 if e % 2 == 0 else 1.15, 0.12 if e % 2 else 0.18)
        if m != 'groove': put(mus, 'hat', t + step / 2, 1.2, 0.1)
        if m == 'gallop' and e % 2 == 0: put(mus, 'bd', t + step * 0.66, 1.1, 0.25)
        if e in (0, 3, 6): put(mus, 'bass', t, rt(root), 0.5)
        put(mus, 'guitar' if m != 'drive' else 'harp', t, rt(arp[e]), 0.16 if m != 'drive' else 0.2)
        if m == 'drive' and e % 2 == 0: put(mus, 'nbell', t, rt(arp[e]), 0.12)
    elif m == 'gui':
        if e == 0: put(mus, 'bass', t, rt(root), 0.5)
        if e % 2 == 0: put(mus, 'chime', t, rt(arp[e] - 12), 0.12)
    elif m == 'stop':
        if e == 0: put(mus, 'bass', t, rt(-7), 0.6)
        if e == 4: put(mus, 'didg', t, rt(-7), 0.25)
    elif m == 'bells':
        if e % 2 == 0: put(mus, 'nbell', t, rt(arp[e]), 0.16)
        if e == 0: put(mus, 'bass', t, rt(root), 0.45)
        if e in (0, 5): put(mus, 'flute', t, rt(ch[2]), 0.1)
    elif m == 'lift':
        put(mus, 'hat', t, 1.0, 0.14)
        if e % 2 == 0: put(mus, 'bass', t, rt(-4), 0.4)
    elif m == 'bright':  # D major for the door
        if e == 0:
            for j, n in enumerate([-4, 0, 3]): put(mus, 'nbell', t + j * 0.05, rt(n), 0.18)
            put(mus, 'bass', t, rt(-4), 0.45)
        if e in (2, 6): put(mus, 'harp', t, rt([0, 3, 8, 3][e // 2 % 4]), 0.15)
    t += step; k += 1

sfx, mus = sfx[:N], mus[:N]
vo, _ = sf.read(os.environ.get('VO', os.path.join(HERE, 'out', 'vo.wav')), dtype='float32'); vo = vo[:N]
if len(vo) < N: vo = np.pad(vo, (0, N - len(vo)))
m = pyln.Meter(SR)
to_lufs = lambda x, target: x * 10 ** ((target - m.integrated_loudness(x)) / 20)
mus = to_lufs(mus, -27.0); sfx = to_lufs(sfx, -21.0)
env = np.sqrt(np.maximum(uniform_filter1d(vo.astype(np.float64) ** 2, int(0.05 * SR)), 0)); act = np.clip((20 * np.log10(env + 1e-9) + 45) / 12, 0, 1)
act = uniform_filter1d(act, int(0.25 * SR))
duck_m = 10 ** (-6 * act / 20); duck_s = 10 ** (-3 * act / 20)
fade = np.ones(N); fade[-int(0.05 * SR):] = np.linspace(1, 0, int(0.05 * SR))
mix = (vo + mus * duck_m + sfx * duck_s) * fade
lim = 10 ** (-1 / 20)
if np.abs(mix).max() > lim:
    g = minimum_filter1d(np.minimum(1, lim / (np.abs(mix) + 1e-9)), int(0.01 * SR))
    mix = mix * uniform_filter1d(g, int(0.005 * SR))
mix = np.clip(mix, -lim, lim)
print('mix LUFS', round(m.integrated_loudness(mix), 2), 'peak', round(20 * np.log10(np.abs(mix).max()), 2))
sf.write(os.environ.get('MIXOUT', os.path.join(HERE, 'out', 'mix.wav')), mix.astype(np.float32), SR, subtype='FLOAT')
