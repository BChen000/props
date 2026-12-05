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
G, R, Y, B, O = '#55ff55', '#ff5555', '#ffdd33', '#55aaff', '#ffaa00'
L = [
    (0.35, "Why does the same apple cost three emeralds one day, and seven the next?", {'three': G, 'emeralds': G, 'seven': G}),
    (4.9, "Meet Steve. He just wants an apple.", {}),
    (7.5, "Right now, apples cost three emeralds each.", {'three': G, 'emeralds': G}),
    (10.3, "Then a whole crowd shows up wanting apples!", {'crowd': Y}),
    (13.4, "Same apples, more buyers, so the price goes *up*!", {'up': G}),
    (16.6, "Some buyers can't afford it. Not even Steve.", {}),
    (19.4, "Then two more farmers bring a *mountain* of apples!", {'mountain': Y}),
    (22.7, "Now apples outnumber buyers, so the price *drops*.", {'drops': R}),
    (26.0, "It drops a bit too far, then bounces back to four.", {'four': G}),
    (30.1, "Demand is how many apples buyers want.", {'demand': B}),
    (32.5, "Supply is how many apples farmers will sell.", {'supply': O}),
    (34.9, "Where they cross is the fair price!", {'fair': G, 'price': G}),
    (37.4, "At four emeralds, Steve can *finally* get his apple!", {'four': G, 'emeralds': G, 'finally': Y}),
    (40.6, "That's supply and demand!", {'supply': O, 'demand': B}),
]
SPEEDS = {int(k): float(v) for k, v in json.loads(os.environ.get('SPEEDS', '{}')).items()}
DISPLAY = {'three': '3', 'seven': '7', 'four': '4'}

SR = voice.SR
track = np.zeros(int(44 * SR), np.float32)
caps_words, report, prev_end = [], [], 0.0
for li, (t0, text, colors) in enumerate(L):
    a, words = voice.say_timed(vopatch.spoken_text(text), VOICE, SPEEDS.get(li, SPD), vopatch.P)
    cw = voice.plain(text).split()
    start = max(t0, prev_end + 0.22)
    dur = len(a) / SR
    nxt = L[li + 1][0] if li + 1 < len(L) else 43.0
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

full = track[:int(43 * SR)]
sf.write(os.path.join(OUT, 'vo_raw.wav'), full, SR, subtype='FLOAT')
pol = voice.polish_vo(full, f0=voice.median_f0(full, SR), **voice.POLISH)
sf.write(os.path.join(OUT, 'vo.wav'), pol, voice.OUT_SR, subtype='FLOAT')
print('\n'.join(report))
print('\n'.join(f'worst rise left {w:.2f} st | {t}' for t, w in vopatch.LOG))
print(len(chunks), 'caption chunks')
for c in chunks:
    print(f"{c['t0']:6.2f}-{c['t1']:6.2f}  " + ' '.join(w['w'] for w in c['words']))
