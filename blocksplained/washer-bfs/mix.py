"""The final mix: GJ's ElevenLabs read (out/vo_el.wav, -16 LUFS, from narration/place_read.py) + a note-block score in
D minor (-27 LUFS, ducked 6 dB under the voice) + the game's sounds at the times index.html lists (out/cues.json,
-21 LUFS, ducked 3 dB) + synthesized sub thumps under the slam, the flash-forward hit and the last stomp, limited at -1 dBFS.
  node render.mjs info && python mix.py   -> out/mix.wav
The score follows the story: silence under the summon (its own sounds carry it), a low menace when he draws the piston,
an eerie hush in the flash-forward, a struggling groove for the anvils, chimes under the linked-list GUI, a dead stop when
the chain is lost, a gallop rhythm for the hoofbeats, bells when Blockrates walks over, a driving beat for Save, Flip,
Step, a bright chord when the door opens, and the menace again for "For now"."""
import json, os, subprocess, numpy as np, soundfile as sf, pyloudnorm as pyln
from scipy.ndimage import uniform_filter1d, minimum_filter1d

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 48000; DUR = float(os.environ.get('DUR', '67.0')); N = int(SR * DUR)
BPM = 120; BEAT = 60 / BPM; BAR = 4 * BEAT
# chords as offsets from F# (the note-block sample pitch): Dm, Bb, C, Am
PROG = [(-4, [-4, -1, 3]), (-8, [-8, -4, -1]), (-6, [-6, -2, 1]), (-9, [-9, -6, -2])]
SECTIONS = [(0, 5.2, 'none'), (5.2, 8.1, 'menace'), (8.1, 11.9, 'hush'), (11.9, 19.85, 'groove'), (19.85, 22.3, 'gallop'),
            (22.3, 24.85, 'gui'), (24.85, 25.58, 'stop'), (25.58, 26.79, 'gui'), (26.79, 28.0, 'stop'), (28.0, 30.05, 'gallop'),
            (30.05, 32.05, 'bells'), (32.05, 42.3, 'gui'), (42.3, 43.35, 'lift'), (43.35, 53.44, 'drive'), (53.44, 57.4, 'gui'),
            (57.4, 61.0, 'bright'), (61.0, 62.4, 'gallop'), (62.4, 64.71, 'hush'), (64.71, DUR, 'menace')]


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
thump(sfx, ix['slam'][0], 95, 38, 1.4, 0.9)                     # the summon's slam
thump(sfx, ix['wither'][0], 80, 34, 1.1, 0.55)
thump(sfx, 11.79, 100, 34, 1.5, 1.0)                            # the flash-forward hit
thump(sfx, 8.62, 70, 36, 0.8, 0.5)                              # his stomp
thump(sfx, DUR - 0.18, 90, 32, 1.2, 0.9)                        # the last stomp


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
vo, _ = sf.read(os.environ.get('VO', os.path.join(HERE, 'out', 'vo_el.wav')), dtype='float32'); vo = vo[:N]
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
