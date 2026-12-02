"""Draws character sprites from a cast file with headless Chrome: one transparent 600x1000 PNG per line, feet at (300, 980).

Each line of the cast file is   name kind expression pose [phone|flash] [wax]
- kind: a character in chars.CHARS (kate, ryan, lena, josh, leo, curator, king, queen, hiker, driver, girl, fifth)
- expression: neutral, smile, fear, stern, grin or blank
- pose: down, point, up, hold or shrug ("hold" brings both hands to the chest, for a phone or a flashlight)
- phone / flash: a phone or a lit flashlight in the hands; wax: the waxwork version (paler, glossy)

  python render_sprites.py ../the-last-hour/cast.txt OUT_DIR
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import studio  # noqa: E402
from chars import FLASH, PHONE, char  # noqa: E402

# --------------------------------------------------------------------------- settings
SIZE = (600, 1000)


def parse(path):
    return [line.split() for line in open(path) if line.strip()]


def svgs(cast):
    out = {}
    for name, kind, expr, pose, *rest in cast:
        prop = PHONE if 'phone' in rest else (FLASH if 'flash' in rest else '')
        out[name] = char(kind, expr, pose, prop, wax='wax' in rest)
    return out


def render(cast_path, out_dir):
    paths = studio.render_svgs(svgs(parse(cast_path)), out_dir, SIZE)
    print('drew', len(paths), 'sprites into', out_dir, flush=True)
    return paths


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    render(sys.argv[1], sys.argv[2])
