"""Lays the game's own sound effects on the fight's timeline (build/events.json from build_scene.py) and writes build/audio.wav."""
import json, os, glob, random, subprocess

# ------------------------------------------------------------------ settings (shipped values)
HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.environ.get('BUILD', os.path.join(HERE, 'build'))
FPS = 30
MASTER = 1.0
random.seed(5)
ALIAS = {'mob_blaze_shoot': 'mob_blaze_breathe1'}     # not in every asset index

ev = json.load(open(os.path.join(BUILD, 'events.json')))
SND = os.path.join(BUILD, 'snd')
def find(name):
    name = ALIAS.get(name, name)
    p = os.path.join(SND, name + '.ogg')
    if os.path.exists(p):
        return p
    hits = sorted(glob.glob(os.path.join(SND, name.rstrip('0123456789') + '*.ogg')))
    return random.choice(hits) if hits else None
L = []
for f, name, vol in ev['events']:
    p = find(name)
    if p: L.append((p, (f - 1) / FPS, vol * MASTER))
    else: print('missing sound', name)
cmd = ['ffmpeg', '-v', 'error', '-y']; fc = []
for i, (p, t, v) in enumerate(L):
    cmd += ['-i', p]
    fc.append(f'[{i}:a]aresample=44100,aformat=channel_layouts=stereo,volume={v:.2f},adelay={int(t * 1000)}:all=1[a{i}]')
fc.append(''.join(f'[a{i}]' for i in range(len(L))) + f'amix=inputs={len(L)}:normalize=0,alimiter=limit=0.95,apad,atrim=0:{ev["END"] / FPS:.3f}[o]')
cmd += ['-filter_complex', ';'.join(fc), '-map', '[o]', os.path.join(BUILD, 'audio.wav')]
subprocess.run(cmd, check=True)
print(len(L), 'sounds ->', os.path.join(BUILD, 'audio.wav'))
