"""Splices one extra line into a placed read (out/vo_el.wav + out/words_el.json + caps.json) after a given script line:
the new line is spoken by the offline voice (a placeholder until GJ re-records), everything after it moves later, and
insert.json tells index.html which video window plays the extra shot. warp.json is rebuilt around the window.
  python narration/insert_line.py 2 "If he can't solve it, he gets the piston." piston
  LINE_WAV=el/piston.wav python narration/insert_line.py ...   (GJ's own read of the line instead of the placeholder)"""
import json, os, re, sys, numpy as np, soundfile as sf, librosa
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..'); OUT = os.path.join(ROOT, 'out')
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(ROOT, '..', '..', 'stickman-stories', 'ballhead-toon'))
import voice, strict_endings as vopatch
after, text, red = int(sys.argv[1]), sys.argv[2], set(sys.argv[3].split(',')) if len(sys.argv) > 3 else set()
vo, sr = sf.read(os.path.join(OUT, 'vo_el.wav'), dtype='float32'); W = json.load(open(os.path.join(OUT, 'words_el.json')))
caps = json.load(open(os.path.join(ROOT, 'caps.json')))
P = round(max(w['e'] for w in W if w['line'] == after) + 0.3, 3)
a, words = voice.say_timed(vopatch.spoken_text(text), 'am_michael:0.5+am_fenrir:0.5', 1.0, vopatch.P)
a = librosa.resample(a.astype(np.float32), orig_sr=voice.SR, target_sr=sr)
if os.environ.get('LINE_WAV'):  # GJ's own read of the line: use it, with the offline voice's word times scaled onto it
    g, _ = librosa.load(os.environ['LINE_WAV'], sr=sr, mono=True); g = librosa.effects.trim(g, top_db=40)[0].astype(np.float32)
    k = len(g) / len(a); words = [(w, s_ * k, e * k) for w, s_, e in words]; a = g
a *= np.abs(vo).max() * 0.85 / (np.abs(a).max() + 1e-9)
pre, post = 0.25, 0.6; D = round(pre + len(a) / sr + post, 3)
ins = np.zeros(int(D * sr), np.float32); ins[int(pre * sr):int(pre * sr) + len(a)] = a
i = int(P * sr); vo2 = np.concatenate([vo[:i], ins, vo[i:]])
sf.write(os.path.join(OUT, 'vo_ins.wav'), vo2, sr, subtype='FLOAT')
W2 = [dict(w, s=round(w['s'] + D, 3) if w['s'] >= P else w['s'], e=round(w['e'] + D, 3) if w['s'] >= P else w['e']) for w in W]
json.dump(W2, open(os.path.join(OUT, 'words_ins.json'), 'w'))
C2 = [dict(c, t0=round(c['t0'] + D, 3) if c['t0'] >= P - 0.05 else c['t0'], t1=round(c['t1'] + D, 3) if c['t0'] >= P - 0.05 else min(c['t1'], P)) for c in caps]
cw = voice.plain(text).split(); new = []
for k in range(0, len(cw), 2):
    g = list(zip(cw[k:k + 2], words[k:k + 2]))
    t0 = P + pre + g[0][1][1] - 0.04; t1 = P + pre + g[-1][1][2] + 0.3
    new.append(dict(t0=round(t0, 3), t1=round(t1, 3), words=[dict(t=w, c='#ff5555' if re.sub(r'[^a-z]', '', w.lower()) in red else '#ffffff') for w, _ in g]))
for k in range(len(new) - 1): new[k]['t1'] = min(new[k]['t1'], new[k + 1]['t0'] - 0.01)
C2 = sorted(C2 + new, key=lambda c: c['t0']); json.dump(C2, open(os.path.join(ROOT, 'caps.json'), 'w'))
json.dump([P, round(P + D, 3)], open(os.path.join(ROOT, 'insert.json'), 'w'))
old = json.load(open(os.path.join(OUT, 'narration', 'words.json')))
def span(ws, li): x = [w for w in ws if w['line'] == li]; return x[0]['s'], x[-1]['e']
WP = [[0, 0]]
for li in sorted({w['line'] for w in old}):
    (ns, ne), (os_, oe) = span(W2, li), span(old, li); WP += [[ns, os_], [ne, oe]]
WP.append([round(WP[-1][0] + 1.25, 2), 56.5]); json.dump(WP, open(os.path.join(ROOT, 'warp.json'), 'w'))
print('insert', P, '->', round(P + D, 3), 'D', D, 'video end', WP[-1][0])
