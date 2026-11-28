"""Builds this episode from scratch with ../shorts-studio: voice, captions, music, picture -> out/<NAME>.mp4.

  python build.py               -> out/<NAME>.mp4 (1080x1920, 30 fps, H.264 + AAC 192k, -14 LUFS); work files in out/work/
  python build.py --stills      -> out/work/stills.png: the middle frame of every shot (needs only the voice)
  python build.py --only 3,7    -> re-render shots 3 and 7 (0-based, story order), keep the others, re-join
  python build.py --cast        -> first redraw the sprites in cast.txt into assets/sprites/ (needs Chrome)
  python build.py --overlays    -> first redraw overlays.py into assets/overlays/ (needs Chrome)
  python build.py --preview     -> redraw preview.png: every shot's middle frame, then the cast
The voice is reused from out/work/aud/ while the narration lines don't change. STUDIO_OUT moves out/.
"""
import argparse
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'shorts-studio'))
import compose  # noqa: E402
import make_video  # noqa: E402
import render_sprites  # noqa: E402
import studio  # noqa: E402
import voice  # noqa: E402

# --------------------------------------------------------------------------- settings
NAME = 'the_wax_museum'                                             # -> out/the_wax_museum.mp4
SET = os.path.join(HERE, '..', 'wax-museum-set', 'assets')          # the rooms
MOOD = 'sinister'                                                   # music: sinister, tense or wholesome
OUT = os.environ.get('STUDIO_OUT', os.path.join(HERE, 'out'))
SPRITES, OVERLAYS = os.path.join(HERE, 'assets', 'sprites'), os.path.join(HERE, 'assets', 'overlays')


def preview(work):
    """preview.png (720 wide): the middle frame of every shot, 6 to a row, then the cast with sprite names."""
    from PIL import Image
    story, layout = studio.load_module(os.path.join(HERE, 'story.py')), studio.load_module(os.path.join(HERE, 'layout.py')).L
    shots = voice.speak(story, os.path.join(work, 'aud'))
    top = compose.stills(story.TITLE, layout, shots, studio.set_dir(SET), SPRITES, OVERLAYS, cols=6, cell_w=120)
    cast = [line[0] for line in render_sprites.parse(os.path.join(HERE, 'cast.txt'))]
    bottom = studio.contact_sheet([(n, os.path.join(SPRITES, n + '.png')) for n in cast], 7, 720 // 7, label_h=22)
    sheet = Image.new('RGB', (720, top.height + bottom.height), studio.SHEET_BG)
    sheet.paste(top, (0, 0))
    sheet.paste(bottom, (0, top.height))
    p = os.path.join(HERE, 'preview.png')
    sheet.save(p, optimize=True)
    print('wrote', p, sheet.size)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--stills', action='store_true')
    ap.add_argument('--only')
    ap.add_argument('--cast', action='store_true')
    ap.add_argument('--overlays', action='store_true')
    ap.add_argument('--preview', action='store_true')
    a = ap.parse_args()
    if a.cast:
        render_sprites.render(os.path.join(HERE, 'cast.txt'), SPRITES)
    if a.overlays:
        subprocess.run([sys.executable, os.path.join(HERE, 'overlays.py'), OVERLAYS], check=True)
    work = os.path.join(OUT, 'work')
    if a.preview:
        preview(work)
        return
    make_video.make(os.path.join(HERE, 'story.py'), os.path.join(HERE, 'layout.py'), SET, os.path.join(OUT, NAME + '.mp4'),
                    sprites=SPRITES, overlays=OVERLAYS, mood=MOOD, work=work,
                    only=[int(x) for x in a.only.split(',')] if a.only else None, stills=a.stills)


if __name__ == '__main__':
    main()
