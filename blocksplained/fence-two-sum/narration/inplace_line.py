"""Places the extra piston line of GJ's read (PISTON in place_sp.py) into out/vo_el.wav at its own place in the read
(place_elevenlabs.py leaves it out), adds its captions, writes insert.json (the window index.html fills with the piston
shot) and rebuilds warp.json from the line starts and ends.
  python narration/inplace_line.py el/el2_fixed.wav "If he can't solve it, he gets the piston." piston"""
import json, os, re, sys, numpy as np, soundfile as sf, pyloudnorm as pyln
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..'); OUT = os.path.join(ROOT, 'out')
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(ROOT, '..', '..', 'stickman-stories', 'ballhead-toon'))
import voice, strict_endings as vopatch
from place_sp import PISTON, SP
src, text, red = sys.argv[1], sys.argv[2], set(sys.argv[3].split(','))
OFF = 0.3  # place_elevenlabs.py puts every line 0.3 s after where it sits in the read
a, sr = sf.read(src, dtype='float32'); a = a if a.ndim == 1 else a.mean(1)
vo, _ = sf.read(os.path.join(OUT, 'vo_el.wav'), dtype='float32')
s0, s1 = PISTON[0][0], PISTON[-1][1]; seg = a[int(s0 * sr):int(s1 * sr)].copy(); f = int(0.01 * sr); seg[:f] *= np.linspace(0, 1, f); seg[-f:] *= np.linspace(1, 0, f)
# match the placed track's loudness: compare the same line-2 stretch in both
ref = a[int(SP[2][0][0] * sr):int(SP[2][-1][1] * sr)]; got = vo[int((SP[2][0][0] + OFF) * sr):int((SP[2][-1][1] + OFF) * sr)]
seg *= np.sqrt((got ** 2).mean() / ((ref ** 2).mean() + 1e-12))
i = int((s0 + OFF) * sr); vo[i:i + len(seg)] += seg[:len(vo) - i]
sf.write(os.path.join(OUT, 'vo_el.wav'), vo, sr, subtype='FLOAT')
# captions: offline voice word times stretched onto the read's spans
_, words = voice.say_timed(vopatch.spoken_text(text), 'am_michael:0.5+am_fenrir:0.5', 1.0, vopatch.P)
cw = voice.plain(text).split(); n0 = 5  # "If he can't solve it," | "he gets the piston."
caps = json.load(open(os.path.join(ROOT, 'caps.json'))); new = []
for (ss, se), rng_ in zip(PISTON, [range(0, n0), range(n0, len(cw))]):
    ws = [words[k] for k in rng_]; ks, ke = ws[0][1], ws[-1][2]; m = lambda t: ss + (t - ks) / (ke - ks) * (se - ss) + OFF
    ids = list(rng_)
    for k in range(0, len(ids), 2):
        g = ids[k:k + 2]; new.append(dict(t0=round(m(words[g[0]][1]) - 0.04, 3), t1=round(m(words[g[-1]][2]) + 0.3, 3),
                                          words=[dict(t=cw[j], c='#ff5555' if re.sub(r'[^a-z]', '', cw[j].lower()) in red else '#ffffff') for j in g]))
for k in range(len(new) - 1): new[k]['t1'] = min(new[k]['t1'], new[k + 1]['t0'] - 0.01)
W0, W1 = round(SP[2][-1][1] + OFF + 0.15, 3), round(SP[3][0][0] + OFF - 0.12, 3); new[-1]['t1'] = W1 - 0.02
caps = sorted([c for c in caps if not (W0 <= c['t0'] < W1)] + new, key=lambda c: c['t0'])
json.dump(caps, open(os.path.join(ROOT, 'caps.json'), 'w')); json.dump([W0, W1], open(os.path.join(ROOT, 'insert.json'), 'w'))
old = json.load(open(os.path.join(OUT, 'narration', 'words.json'))); W = json.load(open(os.path.join(OUT, 'words_el.json')))
def span(ws, li): x = [w for w in ws if w['line'] == li]; return x[0]['s'], x[-1]['e']
WP = [[0, 0]]
for li in sorted({w['line'] for w in old}):
    (ns, ne), (os_, oe) = span(W, li), span(old, li); WP += [[ns, os_], [ne, oe]]
WP.append([round(WP[-1][0] + 1.25, 2), 56.5]); json.dump(WP, open(os.path.join(ROOT, 'warp.json'), 'w'))
print('piston window', W0, W1, 'video end', WP[-1][0])
