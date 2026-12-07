"""Places GJ's ElevenLabs read on the video and writes the captions.
  python narration/fix_el_endings.py el.wav el_fixed.wav 8,15,30,32,33,34,35,42   # statement endings that rose (phrase numbers)
  python narration/place_read.py el_fixed.wav        -> out/vo_el.wav (48 kHz, -16 LUFS) + caps.json + out/words.json
The read goes in whole, starting at OFF (after the summon). phrases.json holds its phrases (narration-check `phrases`, one
per pause); PHRASES below holds the script's words for each, with caption colours. Each word's time inside a phrase is
spread by its vowel groups, and captions are 1-3 words (max 16 characters), broken at punctuation."""
import json, os, re, subprocess, sys, numpy as np, soundfile as sf, pyloudnorm as pyln
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); OUTD = os.path.join(ROOT, 'out'); os.makedirs(OUTD, exist_ok=True)
OFF = float(os.environ.get('OFF', '5.2'))     # where the read starts: the summon plays before it
DUR = float(os.environ.get('DUR', '67.0'))
PK, RD, GD, GN, AQ, GR = '#ff77cc', '#ff5555', '#ffaa00', '#55ff55', '#55ffff', '#aaaaaa'
BB = '#ff4fb0'
PHRASES = [
    'The Block|' + RD + ' Buster|' + RD + ' is coming for Sussy|' + PK + ' Steve.',
    'If he finds him...',
    'Steve|' + PK + ' gets|' + GN + ' the piston.|' + GD,
    'Busted|' + RD + ' down.|' + RD,
    'Sussy|' + PK + ' Steve|' + PK + ' is stuck.|' + RD,
    'Again.|' + RD,
    'Wedged in a washing|' + AQ + ' machine,|' + AQ + ' in the middle of a maze.|' + GD,
    'One lever|' + GD + ' in this maze shuts the machine off.|' + RD,
    'But the Block|' + RD + ' Buster|' + RD + ' is already on his way.|' + RD,
    'Steve|' + PK + ' picks a path|' + GN + ' and runs it all the way to the end.|' + RD,
    'Dead|' + RD + ' end.|' + RD,
    'He tries the next one.',
    'Dead|' + RD + ' end again.|' + RD,
    'And the hoofbeats|' + RD + ' are getting closer.|' + RD,
    'Then Blockrates|' + GN + ' walks over.',
    'Don\'t go deep.|' + RD,
    'Go wide.|' + GN,
    'Check every block one|' + AQ + ' step away first.|' + AQ,
    'Then every block two|' + AQ + ' steps away.',
    'Put each new block at the back|' + GD + ' of a line.|' + GD,
    'Always take the next one|' + AQ + ' from the front.|' + GD,
    'Steve|' + PK + ' gets|' + GN + ' it.|' + GN,
    'Step|' + AQ + ' one.',
    'Every neighbor|' + GN + ' lights up.',
    'Step|' + AQ + ' two.',
    'The ring|' + GN + ' grows.|' + GN,
    'Step|' + AQ + ' three.|' + AQ,
    'Four.|' + AQ,
    'The wave|' + AQ + ' fills the maze, one|' + AQ + ' layer|' + AQ + ' at a time.',
    'There.|' + GN,
    'The lever.|' + GD,
    'And the trail back|' + GD + ' is the shortest|' + GN + ' path|' + GN + ' there is.',
    'Click.|' + GN,
    'The machine stops.|' + GN,
    'Steve|' + PK + ' pops free|' + GN + ' and dives into the hideout.|' + AQ,
    'No piston|' + GD + ' today.|' + GN,
    'Safe.|' + GN,
    'For now.|' + RD,
]
P = json.load(open(os.path.join(HERE, 'phrases.json'))); assert len(P) == len(PHRASES), (len(P), len(PHRASES))
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', sys.argv[1], '-ac', '1', '-ar', '48000', '-f', 'f32le', '-'], capture_output=True, check=True).stdout
a, sr = np.frombuffer(raw, np.float32).copy(), 48000
n10 = int(0.01 * sr); env = 20 * np.log10(np.sqrt((a[:len(a) // n10 * n10].reshape(-1, n10) ** 2).mean(1)) + 1e-9); thr = env.max() - 38
def tight(s, e):  # the voiced part of a phrase
    i0, i1 = int(s * 100), min(int(e * 100) + 8, len(env)); idx = np.nonzero(env[i0:i1] > thr)[0]
    return ((i0 + idx[0]) / 100, (i0 + idx[-1] + 1) / 100) if len(idx) else (s, e)
vg = lambda w: max(1, len(re.findall(r'[aeiouy]+', w.lower().strip('.,:!?'))))
words = []
for li, (p, txt) in enumerate(zip(P, PHRASES)):
    s, e = tight(p['s'], p['e']); ws = [(x.split('|') + ['#ffffff'])[:2] for x in txt.split(' ')]
    wt = np.array([vg(w) + 0.35 for w, _ in ws]); edges = np.concatenate([[0], np.cumsum(wt)]) / wt.sum()
    for k, (w, c) in enumerate(ws):
        words.append(dict(w=w, c=c, line=li, s=round(OFF + s + (e - s) * edges[k], 3), e=round(OFF + s + (e - s) * edges[k + 1], 3)))
track = np.zeros(int(DUR * sr), np.float32); i0 = int(OFF * sr); track[i0:i0 + len(a)] = a[:len(track) - i0]
m = pyln.Meter(sr); track = track * 10 ** ((-16 - m.integrated_loudness(track)) / 20)
pk = np.abs(track).max(); lim = 10 ** (-1.5 / 20)
if pk > lim: track = np.tanh(track / lim) * lim
sf.write(os.path.join(OUTD, 'vo_el.wav'), track, sr, subtype='FLOAT')
chunks = []
for w in words:
    c = chunks[-1] if chunks else None
    if (c is None or c['line'] != w['line'] or len(c['words']) >= 3 or sum(len(x['w']) + 1 for x in c['words']) + len(w['w']) > 16
            or re.search(r'[,.!?:]$', c['words'][-1]['w']) or w['s'] - c['words'][-1]['e'] > 0.3):
        chunks.append(dict(line=w['line'], words=[w]))
    else: c['words'].append(w)
FW = set('the a an of for to with and is at by his he it as just where what you this one'.split())
for _ in range(3):  # don't end a caption on a little word when the next caption has room for it
    for i in range(len(chunks) - 1):
        c, n = chunks[i], chunks[i + 1]; lw = c['words'][-1]['w']
        if len(c['words']) >= 2 and lw.lower() in FW and n['line'] == c['line'] and len(n['words']) < 3 and sum(len(x['w']) + 1 for x in n['words']) + len(lw) <= 16:
            n['words'].insert(0, c['words'].pop())
for i, c in enumerate(chunks):
    c['t0'] = round(c['words'][0]['s'] - 0.04, 3); last = c['words'][-1]['e']
    nx = chunks[i + 1]['words'][0]['s'] - 0.04 if i + 1 < len(chunks) else 99; c['t1'] = round(min(nx, last + 0.45), 3)
json.dump([dict(t0=c['t0'], t1=c['t1'], words=[dict(t=w['w'], c=w['c']) for w in c['words']]) for c in chunks], open(os.path.join(ROOT, 'caps.json'), 'w'))
json.dump(words, open(os.path.join(OUTD, 'words.json'), 'w'))
print(len(words), 'words,', len(chunks), 'captions; read', round(len(a) / sr, 2), 's from', OFF, '->', round(OFF + len(a) / sr, 2))
