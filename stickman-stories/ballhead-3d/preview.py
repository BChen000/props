"""Redraws preview.png: 16 of the faces on 3D heads, a line-up of characters copied from the reference casts, and
four of the sets. Usage: python preview.py  (about 1 min on 2 cores)."""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import geo
import people
import props3d as P
import sets3d
import stage
from geo import T

HERE = os.path.dirname(os.path.abspath(__file__))

CAST = [   # the reference Shorts' recurring types, in our own colours
    (dict(outfit='vest', top='#24907E', bottom='#4A3426', trim='#C8343A', hat='flatcap', hat_col='#3C5A9A',
          hat_trim='#EEF2F6', hair='short', hair_col='#7A5232', seed=1), 'smug', ('down', 'hip')),
    (dict(outfit='waistcoat', top='#B8902E', bottom='#2A2A30', hat='bowler', hat_col='#2A2A2E', hair='sides',
          hair_col='#9A9AA0', face=dict(mustache='walrus'), build='slim', seed=2), 'angry', ('hip', 'hip')),
    (dict(outfit='shirt_tie', top='#6AA8E8', bottom='#2A3448', trim='#1E2A44', hair='part', hair_col='#1E1E24',
          seed=3), 'wide', ('down', 'down')),
    (dict(outfit='uniform', top='#9AA0A8', bottom='#5A6068', hat='police', hat_col='#2A3040',
          face=dict(aviators=True, mustache='walrus', mustache_col='#4A4448'), build='big', seed=4), 'bored',
     ('down', 'down')),
    (dict(outfit='prisoner', top='#F08A2A', bottom='#F08A2A', hair='short', hair_col='#8A5A34', tuft=True,
          seed=5), 'grin', ('down', 'wave')),
    (dict(outfit='armor', top='#2E3A6A', bottom='#B83A3A', hat='helmet', hat_col='#B8BEC6',
          face=dict(beard=True), seed=6), 'determined', ('hip', 'down')),
    (dict(outfit='robe', top='#3A5AB8', trim='#E8B23A', hair='bun', hair_col='#2A1E18', bun=True, seed=7), 'smile',
     ('down', 'down')),
    (dict(outfit='suit', top='#1E2A4A', bottom='#1E2A4A', trim='#C8343A', hair='sides', hair_col='#8A8A90',
          seed=8), 'joy', ('down', 'down')),
]
FACES = ['neutral', 'bored', 'smug', 'suspicious', 'angry', 'sad', 'grin', 'worried', 'happy', 'joy', 'shock',
         'mad', 'nervous', 'laughcry', 'cool', 'starry']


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
        L = dict(CAST[i % 3][0]) if i % 4 == 3 else dict(outfit='tee', top='#3C7AD8', hair='short', seed=i)
        p = people.Person(L)
        fx = ('sweat',) if ex == 'nervous' else ()
        items, a = p.pose(lib, t=0.3, expr=ex, look=(0.12, 0.05), fx=fx, blink=False)
        items.append((ground, np.eye(4), dict(tint=(0.55, 0.75, 0.95), edges=0.0)))
        hz = a['head'][2]
        cam = dict(eye=(0.3, -1.25, hz + 0.1), target=(0.0, 0.0, hz - 0.06), fov=34)
        env = dict(stage.LIGHT['sunny'])
        env['sky'] = 'sky:clear'
        fr = stage.shoot(lib, items, cam, env)
        x, y = (i % 4) * 270, (i // 4) * 260
        sheet.paste(Image.fromarray(fr), (x, y))
        d.text((x + 135, y + 244), ex, fill='#FFFFFF', font=font, anchor='mm', stroke_width=3,
               stroke_fill='#000000')
    # line-up
    lib2 = stage.Lib(w=1080, h=640)
    gt = lib2.tex('sidewalk', base='#D8D2C6', tiles=2)
    g2 = lib2.mesh('pv_ground2', lambda: geo.plane(30, 30))
    items = [(g2, np.eye(4), dict(tex=gt, wsc=0.6, tint=(1, 1, 1), edges=0.0))]
    n = len(CAST)
    for i, (L, ex, arms) in enumerate(CAST):
        x = (i - (n - 1) / 2) * 0.62
        it, _ = people.Person(L).pose(lib2, at=(x, 0.0), yaw=-x * 0.12, t=0.4 + i, expr=ex, arms=arms,
                                      look=(-x * 0.1, 0.05), blink=False)
        items += it
    items += P.lemon(lib2, T(-1.9, -0.9, 0.05)) + P.coins(lib2, T(-1.5, -0.95, 0.0), n=6, spread=0.12)
    items += P.crate(lib2, T(1.9, -0.6, 0), w=0.45, d=0.32, h=0.28, lemons=12)
    cam = dict(eye=(0.0, -6.0, 1.1), target=(0.0, 0.0, 0.72), fov=27)
    env = dict(stage.LIGHT['sunny'])
    sheet.paste(Image.fromarray(stage.shoot(lib2, items, cam, env, post=dict(dof=1.0, focus=6.0))), (0, 1040))
    # sets
    lib3 = stage.Lib(w=270, h=240)
    shots = [(sets3d.maple_street, dict(eye=(3.5, -4.5, 1.8), target=(0.0, 6.0, 1.0), fov=50), {}),
             (lambda lb: sets3d.grocery(lb), dict(eye=(1.8, -1.0, 1.6), target=(0.0, 4.0, 0.9), fov=55), {}),
             (sets3d.railroad, dict(eye=(-0.9, -2.0, 1.2), target=(0.6, 12.0, 0.6), fov=55), {}),
             (sets3d.office, dict(eye=(3.5, -1.8, 1.8), target=(0.0, 3.0, 0.8), fov=55), {})]
    for i, (fn, cam, _) in enumerate(shots):
        st, info = fn(lib3)
        fr = stage.shoot(lib3, st, cam, dict(stage.LIGHT[info['light']]))
        sheet.paste(Image.fromarray(fr), (i * 270, 1680))
    sheet.resize((720, 1280), Image.LANCZOS).save(out, optimize=True)
    print('wrote', out)


if __name__ == '__main__':
    main()
