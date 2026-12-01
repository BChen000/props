"""Renders the worlds with ../../shared/lowpoly-gl: a preview sheet of nine, or one full-size still.

  python3 world_demo.py                                    preview.png: 3 x 3 worlds, each a 9:16 shot with a person for scale
  python3 world_demo.py still snow night snow              out/snow_night_snow.png at 1080x1920
  python3 world_demo.py still meadow golden - village      a feature without weather ('-')
  OUT=path.png python3 world_demo.py                       the sheet somewhere else
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402
import world  # noqa: E402  (puts ../conspiracy-kit, ../lowpoly-sets and ../../shared/lowpoly-gl on sys.path)
import meshkit as mk  # noqa: E402
import post  # noqa: E402
import sets as LS  # noqa: E402
import kit_vehicles as KV  # noqa: E402
from glr import Renderer  # noqa: E402

# ------------------------------------------------------------------ settings
SHEET = [  # (biome, time, weather, features, seconds into the shot; None = at the first lightning flash)
    ('forest', 'day', None, (), 0.0),
    ('snow', 'night', 'snow', (), 2.0),
    ('desert', 'dusk', 'dust', (), 1.0),
    ('meadow', 'golden', None, ('village',), 0.0),
    ('lunar', 'space', None, (), 0.0),
    ('ocean', 'storm', 'rain+lightning', (), None),
    ('ocean', 'day', None, (), 0.0),
    ('meadow', 'night', None, ('skyline',), 0.0),
    ('forest', 'overcast', 'fog', (), 0.0),
]
TILE = (240, 426)
SCALE = 2                     # render each tile at twice its size, then shrink
OUT = os.environ.get('OUT', os.path.join(HERE, 'preview.png'))
FREIGHTER = {'hull': (0.12, 0.10, 0.09), 'bridge': (0.80, 0.78, 0.72), 'funnel': (0.70, 0.25, 0.12), 'cranes': (0.55, 0.45, 0.20),
             'cargo': (0.45, 0.18, 0.12)}


def scale_props(W, tag):
    """A person in the clearing (land) or a freighter offshore (sea), so each world has a sense of size; the village
    gets a crowd."""
    if 'village' in W.features:
        W.crowd('crowd', 18, center=(-1.5, 9.0), radius=4.5, palette='medieval', arms_up=0.3, face=(2.0, -9.0))
        return []
    if W.biome == 'ocean':
        for k, m in KV.freighter(70).items():
            mk.add(f'{tag}_ship_{k}', m.moved(W.at(-25, 150, -2.0)), FREIGHTER[k])
        return [n for n in mk.PARTS if n.startswith(tag + '_ship_')]
    p, c = LS.person(3)
    mk.add(tag + '_person', p.moved(W.at(0.6, 2.0)), c)
    return [tag + '_person']


def shot(W):
    if W.biome == 'ocean':
        return dict(eye=tuple(W.at(0, -40, 9)), target=tuple(W.at(0, 60, 4)), fov=50), W.at(-25, 150, 5)
    if 'skyline' in W.features:
        return dict(eye=tuple(W.at(3.5, -9, 2.6)), target=tuple(W.at(0, 30, 9)), fov=52), W.at(0, 2, 1)
    return dict(eye=tuple(W.at(4.5, -9.5, 2.4)), target=tuple(W.at(0, 8, 2.2)), fov=50), W.at(0, 2, 1)


def render(specs, size):
    mk.PARTS.clear()
    worlds = []
    for i, (biome, time, weather, feats, gt) in enumerate(specs):
        W = world.World(biome, time, origin=(4000.0 * i, 0.0, 0.0), seed=3 + i, weather=weather, features=feats, prefix=f'w{i}')
        W.build()
        worlds.append((W, scale_props(W, f'p{i}'), gt))
    R = Renderer(*size)
    R.add_meshes(dict(mk.PARTS))
    out = []
    for W, props, gt in worlds:
        if gt is None:
            gt = float(W.flashes()[0]) + 0.04
        cam, focus = shot(W)
        f = W.frame(cam, [(n, np.eye(4), dict(spec=0.3)) for n in props], focus=focus, gt=gt, R=R)
        img = R.render(f['items'], f['cam'], f['lights'], f['env'], f['adds'])
        out.append((W, Image.fromarray(post.finish(img, f['post']))))
    return out


def sheet():
    tiles = render(SHEET, (TILE[0] * SCALE, TILE[1] * SCALE))
    cols = 3
    img = Image.new('RGB', (TILE[0] * cols, TILE[1] * math.ceil(len(tiles) / cols)))
    d = ImageDraw.Draw(img)
    for i, (W, t) in enumerate(tiles):
        x, y = (i % cols) * TILE[0], (i // cols) * TILE[1]
        img.paste(t.resize(TILE, Image.LANCZOS), (x, y))
        label = ', '.join([W.biome, W.time] + sorted(W.weather) + list(W.features))
        d.text((x + 9, y + 8), label, fill=(0, 0, 0))
        d.text((x + 8, y + 7), label, fill=(240, 240, 240))
    img.save(OUT)
    print('->', OUT, img.size)


def still(biome, time, weather=None, features=''):
    weather = None if weather in (None, '-') else weather
    feats = tuple(f for f in (features or '').split('+') if f)
    (W, im), = render([(biome, time, weather, feats, None if weather and 'lightning' in weather else 0.0)], (1080, 1920))
    os.makedirs(os.path.join(HERE, 'out'), exist_ok=True)
    p = os.path.join(HERE, 'out', '_'.join([biome, time] + ([weather.replace('+', '-')] if weather else []) + list(feats)) + '.png')
    im.save(p)
    print('->', p)


if __name__ == '__main__':
    a = sys.argv[1:]
    if a and a[0] == 'still':
        still(*a[1:])
    else:
        sheet()
