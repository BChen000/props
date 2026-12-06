import sys, os, json, re
import numpy as np, soundfile as sf
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', '..', '..', 'stickman-stories', 'ballhead-toon'))
import voice
import strict_endings as vopatch

OUT = os.environ.get('OUT', os.path.join(HERE, '..', 'out', 'narration'))
os.makedirs(OUT, exist_ok=True)
VOICE = os.environ.get('VOICE', 'am_michael:0.5+am_fenrir:0.5')
SPD = float(os.environ.get('SPD', '1.0'))
G, R, Y, B, O, P = '#55ff55', '#ff5555', '#ffdd33', '#55aaff', '#ffaa00', '#ff77cc'
L = [
    (0.3, "Sussy Steve is stuck!", {'sussy': P, 'steve': P, 'stuck': R}),
    (2.0, "He tried to squeeze through a fence, and now he can't move.", {'fence': O, 'move': R}),
    (6.0, "The sign says: solve Two Sum to get out.", {'two': Y, 'sum': Y, 'out': G}),
    (9.0, "Find two numbers in the list that add up to nine.", {'two': Y, 'numbers': Y, 'nine': G}),
    (12.8, "Steve's first guess: the two smallest. Four plus two is six. Wrong!", {'smallest': O, 'six': R, 'wrong': R}),
    (18.4, "Next, check every pair. It works, but with a million numbers, it's way too slow.", {'every': O, 'pair': O, 'million': Y, 'slow': R}),
    (24.6, "Then Blockrates walks over.", {'blockrates': G}),
    (26.6, "Hint one: for each number, what partner do you need?", {'partner': O, 'need': O}),
    (30.2, "Nine minus four is five. So four needs a five.", {'five': Y}),
    (33.6, "Hint two: what if you remember every number you've seen?", {'remember': B, 'seen': B}),
    (37.4, "Steve gets it. A hash map!", {'hash': B, 'map': B}),
    (40.0, "Four needs five. Not seen yet, so store the four.", {'store': B}),
    (43.6, "Eleven, store it. Two needs seven. Store it.", {'store': B}),
    (47.0, "Seven needs two. And two is already in the map!", {'already': G, 'map': G}),
    (50.6, "One pass through the list. The fence lets him go.", {'one': G, 'pass': G, 'go': G}),
    (54.0, "Think before you squeeze in.", {'think': Y}),
]
SPEEDS = {int(k): float(v) for k, v in json.loads(os.environ.get('SPEEDS', '{}')).items()}
DISPLAY = {'steves': "Steve's"}
SAY = {}

SR = voice.SR
def sayfix(t):
    for k, v in SAY.items(): t = t.replace(k, v)
    return t
track = np.zeros(int(60 * SR), np.float32)
caps_words, report, prev_end = [], [], 0.0
for li, (t0, text, colors) in enumerate(L):
    a, words = voice.say_timed(sayfix(vopatch.spoken_text(text)), VOICE, SPEEDS.get(li, SPD), vopatch.P)
    cw = voice.plain(text).split()
    start = max(t0, prev_end + 0.22)
    dur = len(a) / SR
    nxt = L[li + 1][0] if li + 1 < len(L) else 56.5
    report.append(f'{li:2d} at {start:6.2f} len {dur:4.2f} ends {start + dur:6.2f} next {nxt:6.2f} {"OVER" if start + dur > nxt - 0.15 else ""} {"SHIFT" if start - t0 > 0.05 else ""} words {len(words)}/{len(cw)}  {text}')
    i0 = int(start * SR)
    track[i0:i0 + len(a)] += a
    prev_end = start + dur
    if len(words) != len(cw):
        raise SystemExit(f'word count mismatch in line {li}: {[w[0] for w in words]} vs {cw}')
    for w, (_, s, e) in zip(cw, words):
        key = re.sub(r'[^a-z]', '', w.lower())
        core = re.sub(r'[^A-Za-z\']', '', w)
        disp = w.replace(core, DISPLAY[key]) if key in DISPLAY else w
        caps_words.append(dict(w=disp, c=colors.get(key, '#ffffff'), s=round(start + s, 3), e=round(start + e, 3), line=li))

# caption chunks: up to 3 words / 14 characters, broken at punctuation and at pauses over 0.3 s
chunks = []
for w in caps_words:
    c = chunks[-1] if chunks else None
    if (c is None or c['line'] != w['line'] or len(c['words']) >= 3 or
            sum(len(x['w']) + 1 for x in c['words']) + len(w['w']) > 16 or
            re.search(r'[,.!?]$', c['words'][-1]['w']) or w['s'] - c['words'][-1]['e'] > 0.3):
        chunks.append(dict(line=w['line'], words=[w]))
    else:
        c['words'].append(w)
FW = set('the a an of for to with and is at how then so now can his more some two way same one there are than it even back he just many they where whole fair will too'.split())
for _ in range(3):
    for i in range(len(chunks) - 1):
        c, n = chunks[i], chunks[i + 1]
        lw = c['words'][-1]['w']
        if (len(c['words']) >= 2 and lw.lower() in FW and n['line'] == c['line'] and len(n['words']) < 3
                and sum(len(x['w']) + 1 for x in n['words']) + len(lw) <= 16):
            n['words'].insert(0, c['words'].pop())
for i, c in enumerate(chunks):
    c['t0'] = round(c['words'][0]['s'] - 0.04, 3)
    last = c['words'][-1]['e']
    nx = chunks[i + 1]['words'][0]['s'] - 0.04 if i + 1 < len(chunks) else 99
    c['t1'] = round(min(nx, last + 0.45), 3)
json.dump([dict(t0=c['t0'], t1=c['t1'], words=[dict(t=w['w'], c=w['c']) for w in c['words']]) for c in chunks],
          open(os.path.join(OUT, 'caps.json'), 'w'), indent=0)
json.dump(caps_words, open(os.path.join(OUT, 'words.json'), 'w'), indent=0)

full = track[:int(56.5 * SR)]
sf.write(os.path.join(OUT, 'vo_raw.wav'), full, SR, subtype='FLOAT')
pol = voice.polish_vo(full, f0=voice.median_f0(full, SR), **voice.POLISH)
sf.write(os.path.join(OUT, 'vo.wav'), pol, voice.OUT_SR, subtype='FLOAT')
print('\n'.join(report))
print('\n'.join(f'worst rise left {w:.2f} st | {t}' for t, w in vopatch.LOG))
print(len(chunks), 'caption chunks')
for c in chunks:
    print(f"{c['t0']:6.2f}-{c['t1']:6.2f}  " + ' '.join(w['w'] for w in c['words']))
