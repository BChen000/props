"""Redraws preview.png: 16 of the faces on 3D heads, the cast of Castle Bees (the cheese-and-pirates reference's look),
and four views of the castle sets. Usage: python preview.py  (about 1 min on 2 cores)."""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import geo
import people
import props3d as P
import castle3d
import stage
from geo import T

HERE = os.path.dirname(os.path.abspath(__file__))

CAST = [   # Castle Bees' cast: the hero, the captain, guards, knights and their general
    (dict(hat='cap', hat_col='#F2B233', hair='short', hair_col='#1E1A1C', outfit='open_vest', top='#C8322A',
          sash='#F2C230', spikes=True, label='B', label_size=(0.78, 0.78), label_at=(0, -1.04, 0.76, -0.42),
          bottom='#2F5FB8', seed=1), 'smug', ('hip', 'down')),
    (dict(hat='knight', hat_col='#B9C0C9', hat_trim='#D8402F', hair='none', outfit='captain', top='#24345E',
          build='big', face=dict(mustache='walrus', mustache_col='#C9C4BC'), seed=3), 'angry', ('hip', 'hip')),
    (dict(hat='kettle', hat_col='#9AA3AE', hair='short', hair_col='#C8642A', outfit='tabard', top='#2F5FB8',
          bottom='#6A4A2E', seed=5), 'worried', ('down', 'down')),
    (dict(hat='beanie', hat_col='#5A7A3A', hat_trim='#E8D8A0', hair='short', hair_col='#8A5A34', outfit='tabard',
          top='#2F5FB8', bottom='#6A4A2E', build='round', seed=9), 'happy', ('down', 'wave')),
    (dict(hat='helmet', hat_col='#9AA3AE', hat_trim='#6A6F78', hair='short', hair_col='#3A2A20', outfit='tabard',
          top='#2F5FB8', bottom='#4A4A52', build='slim', face=dict(beard=True, beard_col='#3A2A20'), seed=7), 'shock',
     ('up', 'up')),
    (dict(hat='knight', hat_col='#8E96A2', hat_trim='#7A3FB8', hair='none', outfit='plate', top='#6A3A9E',
          build='coat', face=dict(mustache='handlebar'), seed=11), 'evil', ('hip', 'down')),
    (dict(hat='knight', hat_col='#8E96A2', hat_trim='#7A3FB8', hair='none', outfit='plate', top='#6A3A9E',
          build='coat', face=dict(mustache='stubble', stung=1.0), seed=13), 'cry', ('face', 'down')),
    (dict(hat='general', hat_col='#7A828E', hat_trim='#7A3FB8', hair='none', outfit='plate', top='#4A2A7E',
          build='big', face=dict(mustache='walrus', mustache_col='#2E1A14'), seed=17), 'determined', ('hip', 'hip')),
]
FACES = ['neutral', 'bored', 'smug', 'suspicious', 'angry', 'sad', 'grin', 'worried', 'happy', 'joy', 'shock',
         'evil', 'nervous', 'laughcry', 'cry', 'sleep']


def main(out=os.path.join(HERE, 'preview.png')):
    W, H = 1080, 1920
    sheet = Image.new('RGB', (W, H), '#1E2230')
    fp = os.path.join(HERE, 'fonts', 'Montserrat[wght].ttf')
    font = ImageFont.load_default()
    if os.path.exists(fp):
        font = ImageFont.truetype(fp, 28)
        try:
            font.set_variation_by_axes([800])
        except Exception:
            pass
    d = ImageDraw.Draw(sheet)
    # faces
    lib = stage.Lib(w=270, h=230)
    ground = lib.mesh('pv_ground', lambda: geo.plane(20, 20))
    for i, ex in enumerate(FACES):
        L = dict(CAST[i % 4 + (1 if i % 4 else 0)][0]) if i % 4 == 3 else dict(outfit='open_vest', top='#C8322A',
                                                                                  hair='short', hair_col='#2A2020', seed=i)
        p = people.Person(L)
        fx = ('sweat',) if ex == 'nervous' else ()
        items, a = p.pose(lib, t=0.3, expr=ex, look=(0.12, 0.05), fx=fx, blink=False)
        items.append((ground, np.eye(4), dict(tint=(0.55, 0.75, 0.95), edges=0.0)))
        hz = a['head'][2]
        cam = dict(eye=(0.3, -1.25, hz + 0.1), target=(0.0, 0.0, hz - 0.06), fov=34)
        env = dict(stage.LIGHT['sunny'])
        env['sky'] = 'toon:day'
        fr = stage.shoot(lib, items, cam, env)
        x, y = (i % 4) * 270, (i // 4) * 260
        sheet.paste(Image.fromarray(fr), (x, y))
        d.text((x + 135, y + 244), ex, fill='#FFFFFF', font=font, anchor='mm', stroke_width=3,
               stroke_fill='#000000')
    # line-up
    lib2 = stage.Lib(w=1080, h=640)
    gt = lib2.tex('flagstones', base='#9C8A74', mortar='#4E4238', n=7)
    g2 = lib2.mesh('pv_ground2', lambda: geo.plane(30, 30))
    items = [(g2, np.eye(4), dict(tex=gt, wsc=0.42, tint=(1, 1, 1), edges=0.0))]
    n = len(CAST)
    for i, (L, ex, arms) in enumerate(CAST):
        x = (i - (n - 1) / 2) * 0.66
        it, _ = people.Person(L).pose(lib2, at=(x, 0.0), yaw=-x * 0.12, t=0.4 + i, expr=ex, arms=arms,
                                      look=(-x * 0.1, 0.05), blink=False)
        items += it
    items += castle3d.skep(lib2, T(-2.75, -0.7, 0), s=0.8) + castle3d.crate(lib2, T(2.75, -0.5, 0), w=0.7, d=0.55, h=0.5)
    cam = dict(eye=(0.0, -6.6, 1.3), target=(0.0, 0.0, 0.85), fov=29)
    env = dict(stage.LIGHT['castle_day'])
    sheet.paste(Image.fromarray(stage.shoot(lib2, items, cam, env, post=dict(dof=1.0, focus=6.0))), (0, 1040))
    # sets
    lib3 = stage.Lib(w=270, h=240)
    Z = castle3d.WALL_Z
    cx, cy = castle3d.CELLAR
    shots = [(castle3d.castle, dict(eye=(-6.0, -24.0, 2.0), target=(0.0, 0.0, 5.5), fov=50), 'castle_day'),
             (castle3d.castle, dict(eye=(-3.0, 1.2, Z + 1.6), target=(6.0, -0.6, Z + 0.6), fov=55), 'castle_day'),
             (lambda lb: castle3d.castle(lb, night=True), dict(eye=(3.0, 1.2, Z + 1.7), target=(-6.0, -0.6, Z + 0.6),
                                                                 fov=55), 'castle_night'),
             (castle3d.cellar, dict(eye=(cx + 2.4, cy - 2.6, 1.9), target=(cx - 0.6, cy + 1.2, 1.2), fov=55), 'cellar')]
    for i, (fn, cam, light) in enumerate(shots):
        st, info = fn(lib3)
        lamps = [dict(pos=info['lamp'], col=(2.8, 1.8, 0.85), range=8.5)] if 'lamp' in info else []
        fr = stage.shoot(lib3, st, cam, dict(stage.LIGHT[light]), lamps=lamps)
        sheet.paste(Image.fromarray(fr), (i * 270, 1680))
    sheet.resize((720, 1280), Image.LANCZOS).save(out, optimize=True)
    print('wrote', out)


if __name__ == '__main__':
    main()
