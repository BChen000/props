"""Lays the game's own sound effects on the animation's timeline and writes build/audio.wav.
Uses build/events.json (footsteps, block placements, debris landings) written by build_scene.py."""
import json, os, random, subprocess

# ------------------------------------------------------------------ settings (shipped values)
HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.environ.get('BUILD', os.path.join(HERE, 'build'))
FPS = 30
SEED = 5
VOL = dict(step_far=0.4, step_near=0.55, place=0.95, fuse=1.0, explode=1.6, pop=1.0, levelup=0.55)

random.seed(SEED)
ev = json.load(open(os.path.join(BUILD, 'events.json'))); EXP = ev['EXP']; S6 = ev['S6']
L = []
def add(name, f, vol, extra=''):
    L.append((os.path.join(BUILD, 'snd', name + '.ogg'), (f - 1) / FPS, vol, extra))
for f in ev['steps']:
    add(f'step_grass{random.randint(1, 6)}', f, VOL['step_near'] if f < 71 else VOL['step_far'])
for f in (132, 136, 140): add(f'step_grass{random.randint(1, 6)}', f, 0.6)
add('step_grass2', 158, 1.0); add('step_grass5', 159, 0.8)
add('random_fuse', ev['FUSE'], VOL['fuse'], f',atrim=0:{(EXP - ev["FUSE"]) / FPS + 0.05:.3f}')
for i, f in enumerate(ev['place']): add(f'dig_stone{i % 4 + 1}', f, VOL['place'])
add('random_explode1', EXP, VOL['explode']); add('random_explode3', EXP + 1, 1.0)
add('random_explode4', EXP + 3, 0.6, ',asetrate=44100*0.7,aresample=44100')
add('damage_hit2', EXP + 2, 0.9); add('step_grass3', EXP + 15, 1.0); add('dig_grass2', EXP + 15, 0.8); add('step_grass1', EXP + 21, 0.6)
add('dig_stone2', EXP + 7, 0.8); add('dig_stone4', EXP + 11, 0.5)
lands = sorted(set((f, round(v)) for f, v in ev['lands'] if f > EXP + 6))
random.shuffle(lands)
for f, v in sorted(lands[:22]):
    add(random.choice(['dig_stone1', 'dig_stone2', 'dig_stone3', 'dig_stone4', 'dig_grass1', 'dig_grass3']), f, min(0.6, 0.12 + v * 0.04))
for i in range(6): add(f'dig_stone{i % 4 + 1}', EXP + 14 + i * 2, 0.45)
add('dig_stone3', S6 + 24, 0.4); add('step_grass4', S6 + 71, 0.6)
add('random_pop', S6 + 75, VOL['pop']); add('random_levelup', S6 + 77, VOL['levelup'])
cmd = ['ffmpeg', '-v', 'error', '-y']; fc = []
for i, (p, t, v, ex) in enumerate(L):
    cmd += ['-i', p]
    fc.append(f'[{i}:a]aresample=44100,aformat=channel_layouts=stereo{ex},volume={v:.2f},adelay={int(t * 1000)}:all=1[a{i}]')
fc.append(''.join(f'[a{i}]' for i in range(len(L))) + f'amix=inputs={len(L)}:normalize=0,alimiter=limit=0.95,apad,atrim=0:{ev["END"] / FPS:.3f}[o]')
cmd += ['-filter_complex', ';'.join(fc), '-map', '[o]', os.path.join(BUILD, 'audio.wav')]
subprocess.run(cmd, check=True)
print(len(L), 'sounds ->', os.path.join(BUILD, 'audio.wav'))
