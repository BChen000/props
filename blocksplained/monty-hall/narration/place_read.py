"""Places GJ's ElevenLabs read and times every script word on it.
  python ../../shared/narration-check/check.py phrases el.wav --timeline tl.json --out narration/phrases.json   (once per read)
  python narration/fix_el_endings.py el.wav el_fixed.wav <phrase numbers>        (statement endings that rose)
  python narration/place_read.py el_fixed.wav       -> out/vo.wav (-16 LUFS), words.json, caps.json, timing.json
The script's words (script.LINES) are matched to the phrases' recognised words (numbers spelled out), so each word gets its
phrase; inside a phrase, word times are spread by vowel groups over the voiced span. OFF: where the read starts (0.25 s)."""
import difflib, json, os, re, subprocess, sys, numpy as np, soundfile as sf, pyloudnorm as pyln
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE); sys.path.insert(0, ROOT)
import capwords
OFF = float(os.environ.get('OFF', '0.25')); TAIL = float(os.environ.get('TAIL', '1.4'))
NUM = {'1': 'one', '2': 'two', '3': 'three', '50': 'fifty', '50-50': 'fifty-fifty', '100': 'hundred', '98': 'ninety-eight',
       'ninety': 'ninety-eight', 'blockrates': 'blockruh-teez', 'socrates': 'blockruh-teez', 'monte': 'monty', 'cant': "can't"}
SAME = {}


def norm(w):
    w = w.lower().strip('.,!?:;"')
    return SAME.get(NUM.get(w, w), NUM.get(w, w))


P = json.load(open(os.path.join(HERE, 'phrases.json')))
P = [p for p in P if 'BLANK' not in p['txt']]
wt, wp = [], []
for i, p in enumerate(P):
    for w in p['txt'].split():
        wt.append(norm(w)); wp.append(i)
SW = capwords.script_words()
sk = [w['key'] for w in SW]
ph = [None] * len(SW)
for a, b, n in difflib.SequenceMatcher(None, sk, wt, autojunk=False).get_matching_blocks():
    for k in range(n):
        ph[a + k] = wp[b + k]
for i in range(len(ph)):   # words not recognised as such take the phrase of the word before (or after)
    if ph[i] is None:
        ph[i] = ph[i - 1] if i and ph[i - 1] is not None else next(x for x in ph[i:] if x is not None)
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', sys.argv[1], '-ac', '1', '-ar', '48000', '-f', 'f32le', '-'], capture_output=True, check=True).stdout
a, sr = np.frombuffer(raw, np.float32).copy(), 48000
n10 = int(0.01 * sr); env = 20 * np.log10(np.sqrt((a[:len(a) // n10 * n10].reshape(-1, n10) ** 2).mean(1)) + 1e-9); thr = env.max() - 38


def tight(s, e):
    i0, i1 = int(s * 100), min(int(e * 100) + 8, len(env)); idx = np.nonzero(env[i0:i1] > thr)[0]
    return ((i0 + idx[0]) / 100, (i0 + idx[-1] + 1) / 100) if len(idx) else (s, e)


vg = lambda w: max(1, len(re.findall(r'[aeiouy]+', w.lower().strip('.,:!?'))))
words = []
for pi, p in enumerate(P):
    idx = [i for i in range(len(SW)) if ph[i] == pi]
    if not idx:
        continue
    s, e = tight(p['s'], p['e']); wts = np.array([vg(SW[i]['w']) + 0.35 for i in idx]); ed = np.concatenate([[0], np.cumsum(wts)]) / wts.sum()
    for k, i in enumerate(idx):
        w = dict(SW[i]); w['s'] = round(OFF + s + (e - s) * ed[k], 3); w['e'] = round(OFF + s + (e - s) * ed[k + 1], 3); words.append(w)
assert len(words) == len(SW), (len(words), len(SW))
dur = round(OFF + len(a) / sr + TAIL, 2)
track = np.zeros(int(dur * sr), np.float32); i0 = int(OFF * sr); track[i0:i0 + len(a)] = a
m = pyln.Meter(sr); track = track * 10 ** ((-16 - m.integrated_loudness(track)) / 20)
lim = 10 ** (-1.5 / 20)
if np.abs(track).max() > lim: track = np.tanh(track / lim) * lim
os.makedirs(os.path.join(ROOT, 'out'), exist_ok=True); sf.write(os.path.join(ROOT, 'out', 'vo.wav'), track, sr, subtype='FLOAT')
chunks = capwords.write(words)
json.dump({'dur': dur, 'voice': 'elevenlabs'}, open(os.path.join(ROOT, 'timing.json'), 'w'))
print(len(words), 'words in', len(P), 'phrases,', len(chunks), 'captions; video', dur, 's')
