"""The draft voice, so the picture can be built and timed before GJ's ElevenLabs read: the ballhead-toon narrator
(../../stickman-stories/ballhead-toon/voice.py, Kokoro am_michael + am_fenrir) with strict_endings.py (statements end
low), each line of script.LINES after the last with its pause. Writes out/vo.wav, words.json and caps.json.
  python narration/narrate.py            (START: where the first line begins, 0.25 s)"""
import os, sys, json
import numpy as np, soundfile as sf
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, '..', '..', 'stickman-stories', 'ballhead-toon'))
import voice, strict_endings as vopatch, script, capwords

VOICE = os.environ.get('VOICE', 'am_michael:0.5+am_fenrir:0.5'); SPD = float(os.environ.get('SPD', '1.0'))
START = float(os.environ.get('START', '0.25'))
SR = voice.SR; OUT = os.path.join(ROOT, 'out'); os.makedirs(OUT, exist_ok=True)
SW = capwords.script_words(); k = 0; t = START; track = np.zeros(int(120 * SR), np.float32); words = []
for li, (text, cols, pause) in enumerate(script.LINES):
    say = text.replace('Blockruh-teez', 'Blockrates')
    for k_, v_ in getattr(script, 'SAY', {}).items(): say = say.replace(k_, v_)
    a, ws = voice.say_timed(vopatch.spoken_text(say), VOICE, SPD, vopatch.P)
    n = len(text.split())
    if len(ws) != n:
        raise SystemExit(f'word count mismatch in line {li}: {[w[0] for w in ws]}')
    i0 = int(t * SR); track[i0:i0 + len(a)] += a
    for (_, s, e) in ws:
        w = dict(SW[k]); w['s'] = round(t + s, 3); w['e'] = round(t + e, 3); words.append(w); k += 1
    print(f'{li:2d} {t:6.2f}-{t + len(a) / SR:6.2f} {text}')
    t += len(a) / SR + pause
end = t + 1.4
full = track[:int(end * SR)]
pol = voice.polish_vo(full, f0=voice.median_f0(full, SR), **voice.POLISH)
sf.write(os.path.join(OUT, 'vo.wav'), pol, voice.OUT_SR, subtype='FLOAT')
capwords.write(words)
json.dump({'dur': round(end, 2), 'voice': 'draft'}, open(os.path.join(ROOT, 'timing.json'), 'w'))
print('draft read ends', round(t, 2), 's; video', round(end, 2), 's')
