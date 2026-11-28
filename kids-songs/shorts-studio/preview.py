"""Draws preview.png (720 wide): a frame from each example episode, every character in the cast, the six expressions
and the poses and props. Needs Chrome (for the sprites) and the sibling set and episode folders; no voice.

  python preview.py
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import compose  # noqa: E402
import studio  # noqa: E402
from chars import CHARS, FLASH, PHONE, char  # noqa: E402

KIDS = studio.KIDS
FRAMES = [  # episode, set, shot key, caption, frame time in the shot (s), shot start (s)
    ('the-last-hour', 'escape-room', 'lobby', 'booked an escape room.', 1.5, 0),
    ('the-wax-museum', 'wax-museum', 'turned', 'had turned around.', 2.0, 40),
]
EXPRESSIONS = ['neutral', 'smile', 'fear', 'stern', 'grin', 'blank']
POSES = [('ryan', 'stern', 'point', '', False, 'point'), ('josh', 'fear', 'up', '', False, 'up'),
         ('ryan', 'fear', 'shrug', '', False, 'shrug'), ('kate', 'fear', 'hold', PHONE, False, 'hold + phone'),
         ('leo', 'fear', 'hold', FLASH, False, 'hold + flash'), ('king', 'blank', 'down', '', True, 'wax')]


def main():
    tmp = os.path.join(HERE, 'out', 'preview')
    svgs = {f'c_{k}': char(k) for k in CHARS}
    svgs.update({f'e_{e}': char('josh', e) for e in EXPRESSIONS})
    svgs.update({f'p_{i}': char(k, e, p, prop, wax=w) for i, (k, e, p, prop, w, _) in enumerate(POSES)})
    studio.render_svgs(svgs, tmp, (600, 1000))
    S = lambda n: os.path.join(tmp, n + '.png')  # noqa: E731
    frames = []
    for ep, set_name, key, cap, t, start in FRAMES:
        lay = studio.load_module(os.path.join(KIDS, ep, 'layout.py')).L
        title = studio.load_module(os.path.join(KIDS, ep, 'story.py')).TITLE
        spr, ov = os.path.join(KIDS, ep, 'assets', 'sprites'), os.path.join(KIDS, ep, 'assets', 'overlays')
        L = lay[key]
        ctx = compose.setup(L, studio.set_dir(set_name), spr, ov)
        nf = 180
        im = compose.frame(ctx, L, [[0, cap]], title, spr, round(t * compose.FPS), nf, round(start * compose.FPS))
        frames.append((f'{ep} · {key}', im.convert('RGB')))
    rows = [studio.contact_sheet(frames, 2, 360, label_h=24),
            studio.contact_sheet([(k, S(f'c_{k}')) for k in CHARS], 12, 60, label_h=18),
            studio.contact_sheet([(e, S(f'e_{e}')) for e in EXPRESSIONS], 6, 120, label_h=22),
            studio.contact_sheet([(p[5], S(f'p_{i}')) for i, p in enumerate(POSES)], 6, 120, label_h=22)]
    head = 58
    sheet = Image.new('RGB', (720, head + sum(r.height for r in rows)), studio.SHEET_BG)
    d = ImageDraw.Draw(sheet)
    d.text((14, 8), 'shorts-studio', font=ImageFont.truetype(studio.font_path(), 28), fill=(244, 197, 66))
    d.text((240, 17), '3D rooms + outlined cartoon characters', font=ImageFont.truetype(studio.font_path('DejaVuSans.ttf'), 18),
           fill=studio.SHEET_FG)
    y = head
    for r in rows:
        sheet.paste(r, (0, y))
        y += r.height
    p = os.path.join(HERE, 'preview.png')
    sheet.save(p, optimize=True)
    print('wrote', p, sheet.size)


if __name__ == '__main__':
    main()
