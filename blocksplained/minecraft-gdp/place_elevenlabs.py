"""Places an ElevenLabs read of the 14 script lines on the video: each line at its beat (TGT), its words timed from
the Kokoro narration's word times (out/narration/words.json, from narration/narrate.py) stretched onto each spoken
span, then writes out/vo_el.wav (48 kHz, -16 LUFS) and caps.json (the captions index.html draws).
  python place_elevenlabs.py elevenlabs.mp3
SP holds the read's speech spans between its pauses: find them for a new read with --pauses, then group them per line."""
import json, os, re, subprocess, sys, numpy as np, soundfile as sf, pyloudnorm as pyln
HERE = os.path.dirname(os.path.abspath(__file__)); OUTD = os.path.join(HERE, 'out'); os.makedirs(OUTD, exist_ok=True)
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', sys.argv[1], '-ac', '1', '-ar', '48000', '-f', 'f32le', '-'], capture_output=True, check=True).stdout
a, sr = np.frombuffer(raw, np.float32).copy(), 48000
if '--pauses' in sys.argv:
    n = int(0.01 * sr); e = 20 * np.log10(np.sqrt((a[:len(a) // n * n].reshape(-1, n) ** 2).mean(1)) + 1e-9); q = e < e.max() - 40; i = 0
    while i < len(q):
        j = i
        while j < len(q) and q[j] == q[i]: j += 1
        if q[i] and j - i >= 15: print(f'pause {i / 100:.2f}-{j / 100:.2f}')
        i = j
    sys.exit()
KW = json.load(open(os.path.join(OUTD, 'narration', 'words.json')))
lines = {}
for w in KW: lines.setdefault(w['line'], []).append(w)
# SP/NW below are from the inflation read: for a new read run --pauses and refill them (one list of spans per line)
# speech spans of the ElevenLabs read (between its pauses), grouped per script line, with word counts per span
SP = [[(0.00, 2.77)], [(3.33, 5.82)], [(6.26, 8.18), (8.35, 9.11)], [(9.65, 11.01), (11.18, 12.63)], [(13.30, 16.20)],
      [(16.70, 17.99), (18.27, 19.11), (19.33, 19.98)], [(20.55, 22.12)], [(22.64, 24.52)], [(24.96, 27.09)], [(27.49, 29.31)],
      [(29.76, 30.35), (30.80, 32.32), (32.51, 34.12)], [(34.35, 35.98)], [(36.57, 38.46), (38.67, 39.74)], [(40.11, 41.50)]]
NW = {2: [3, 3], 3: [5, 4], 5: [5, 4, 2], 10: [2, 4, 3], 12: [5, 3]}
TGT = [0.35, 4.4, 7.3, 10.2, 13.3, 16.6, 20.2, 22.3, 24.9, 27.8, 30.6, 34.0, 36.3, 39.4]
n10 = int(0.01 * sr)
env = 20 * np.log10(np.sqrt((a[:len(a) // n10 * n10].reshape(-1, n10) ** 2).mean(1)) + 1e-9)
thr = env.max() - 38
def tight(s, e):
    i0, i1 = int(s * 100), min(int(e * 100), len(env))
    idx = np.nonzero(env[i0:i1] > thr)[0]
    return (i0 + idx[0]) / 100 - 0.03, (i0 + idx[-1] + 1) / 100 + 0.04
track = np.zeros(int(44.2 * sr), np.float32); words = []; prev = 0.0
for li, spans in enumerate(SP):
    spans = [tight(*s) for s in spans]
    L0, L1 = spans[0][0], spans[-1][1]
    start = max(TGT[li], prev + 0.15); off = start - L0
    seg = a[int(L0 * sr):int(L1 * sr)].copy(); f = int(0.01 * sr); seg[:f] *= np.linspace(0, 1, f); seg[-f:] *= np.linspace(1, 0, f)
    track[int(start * sr):int(start * sr) + len(seg)] += seg[:len(track) - int(start * sr)]
    prev = start + (L1 - L0)
    kw = lines[li]; counts = NW.get(li, [len(kw)]); k = 0
    for (s, e), n in zip(spans, counts):
        g = kw[k:k + n]; k += n
        ks, ke = g[0]['s'], g[-1]['e']
        for w in g:
            m = lambda t: s + (t - ks) / (ke - ks) * (e - s) + off
            words.append(dict(w=w['w'], c=w['c'], line=li, s=round(m(w['s']), 3), e=round(m(w['e']), 3)))
    print(f'{li:2d} at {start:6.2f} ends {prev:6.2f}  next {TGT[li+1] if li < 13 else 44:6.2f}  {" ".join(x["w"] for x in kw)}')
m = pyln.Meter(sr); track = track * 10 ** ((-16 - m.integrated_loudness(track)) / 20)
pk = np.abs(track).max(); lim = 10 ** (-1.5 / 20)
if pk > lim: track = np.tanh(track / lim) * lim
sf.write(os.path.join(OUTD, 'vo_el.wav'), track[:int(44 * sr)], sr, subtype='FLOAT')
chunks = []
for w in words:
    c = chunks[-1] if chunks else None
    if (c is None or c['line'] != w['line'] or len(c['words']) >= 3 or sum(len(x['w']) + 1 for x in c['words']) + len(w['w']) > 16
            or re.search(r'[,.!?]$', c['words'][-1]['w']) or w['s'] - c['words'][-1]['e'] > 0.3):
        chunks.append(dict(line=w['line'], words=[w]))
    else: c['words'].append(w)
FW = set('the a an of for to with and is at how then so now can his more some two way same one there are than it even back he just many they where whole fair will too'.split())
for _ in range(3):
    for i in range(len(chunks) - 1):
        c, n = chunks[i], chunks[i + 1]; lw = c['words'][-1]['w']
        if len(c['words']) >= 2 and lw.lower() in FW and n['line'] == c['line'] and len(n['words']) < 3 and sum(len(x['w']) + 1 for x in n['words']) + len(lw) <= 16:
            n['words'].insert(0, c['words'].pop())
for i, c in enumerate(chunks):
    c['t0'] = round(c['words'][0]['s'] - 0.04, 3); last = c['words'][-1]['e']
    nx = chunks[i + 1]['words'][0]['s'] - 0.04 if i + 1 < len(chunks) else 99; c['t1'] = round(min(nx, last + 0.45), 3)
json.dump([dict(t0=c['t0'], t1=c['t1'], words=[dict(t=w['w'], c=w['c']) for w in c['words']]) for c in chunks], open(os.path.join(HERE, 'caps.json'), 'w'))
json.dump(words, open(os.path.join(OUTD, 'words_el.json'), 'w'))
