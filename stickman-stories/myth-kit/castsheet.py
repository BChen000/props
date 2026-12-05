"""A contact sheet of the myth Shorts' characters in the no-outline look, to check designs before writing scenes.
  python castsheet.py jackal lion tiger ...   -> out/cast.png (one full-body and one close-up frame per character)
  python castsheet.py --suns                  -> out/suns.png (sun heads and the golden crow)
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import myth_look  # noqa: E402,F401
sys.path.insert(0, os.path.join(HERE, '..', 'ballhead-toon'))
import geo  # noqa: E402
import mythcast as MC  # noqa: E402
import stage  # noqa: E402
from geo import T  # noqa: E402

W, H = 360, 640
OUT = os.path.join(HERE, 'out')
TAILS = dict(jackal=('bushy', '#C8965A', '#2A1A14'), jackal_blue=('bushy', '#3A78E8', '#14204A'),
             jackal_king=('bushy', '#3A78E8', '#14204A'), pack1=('bushy', '#B8844C', '#2A1A14'),
             pack2=('bushy', '#A87A4A', '#2A1A14'), lion=('tuft', '#E8A93A', '#B8561E'),
             tiger=('striped', '#F08A2A', '#2A1A14'), elephant=('thin', '#9AA2AC', None),
             dog1=('short', '#B07A48', None), dog2=('short', '#E8E0D0', None), monkey=('curl', '#8A5A34', None),
             deer=('short', '#C88A4E', None))


def env(name='sunny'):
    e = dict(stage.LIGHT[name])
    e.update(stage.LOOK_ENV)
    return e


def ground(lib):
    m = lib.mesh('cs_ground', lambda: geo.plane(40, 40, 1, 1, center=(0, 0, 0)))
    return [(m, np.eye(4), dict(tex=lib.tex('grass'), wsc=0.3, tint=(1, 1, 1), edges=0.0))]


def char_frames(lib, name, yaw=0.35, expr='smile', scale=1.0):
    p = MC.person(name)
    its, an = p.pose(lib, at=(0, 0), yaw=yaw, t=0.4, expr=expr, arms=('hip', 'wave'), scale=scale)
    its = list(its)
    if name in TAILS:
        k, c, tip = TAILS[name]
        its += MC.tail(lib, an, yaw, k, c, 0.4, tip=tip, scale=scale)
    top = an['top'][2]
    full = dict(eye=(1.6 * scale, -4.2 * scale, 1.2 * scale), target=(0, 0, top * 0.5), fov=40.0)
    close = dict(eye=(0.35 * scale, -1.3 * scale, an['head'][2] + 0.05), target=tuple(an['head']), fov=40.0)
    out = []
    for c in (full, close):
        out.append(stage.shoot(lib, ground(lib) + its, c, env(), post=dict(dof=0.0)))
    return out


def sheet(frames, cols, path):
    from PIL import Image
    rows = (len(frames) + cols - 1) // cols
    im = Image.new('RGB', (cols * W, rows * H))
    for k, f in enumerate(frames):
        im.paste(Image.fromarray(f), ((k % cols) * W, (k // cols) * H))
    im.save(path)
    print('wrote', path)


def suns(lib):
    frames = []
    exprs = ['smug_grin', 'laugh', 'shock', 'scared']
    for k, e in enumerate(exprs):
        c = dict(eye=(0.0, -6.0, 0.4), target=(0, 0, 0.0), fov=40.0)
        its = MC.sun_head(lib, (0, 0, 0), 1.0, 0.0, t=0.3 * k, expr=e, seed=k)
        sp = [MC.sun_glow(lib, c, (0, 0.6, 0), 1.0)]
        e_ = env('sunny')
        e_['sky'] = 'toon:day'
        frames.append(stage.shoot(lib, its, c, e_, post=dict(dof=0.0), sprites=sp))
    c = dict(eye=(1.2, -2.2, 0.9), target=(0, 0, 0.45), fov=40.0)
    frames.append(stage.shoot(lib, ground(lib) + MC.crow(lib, np.eye(4), t=0.1), c, env(), post=dict(dof=0.0)))
    c = dict(eye=(2.2, -4.8, 1.6), target=(0, 0, 0.9), fov=40.0)
    frames.append(stage.shoot(lib, ground(lib) + MC.cat(lib, np.eye(4), t=0.1), c, env(), post=dict(dof=0.0)))
    return frames


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    lib = stage.Lib(w=W, h=H)
    if '--suns' in sys.argv:
        sheet(suns(lib), 3, os.path.join(OUT, 'suns.png'))
    names = [a for a in sys.argv[1:] if not a.startswith('--')]
    if names:
        fr = []
        for n in names:
            fr += char_frames(lib, n)
        sheet(fr, 6, os.path.join(OUT, 'cast.png'))
