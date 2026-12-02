"""shorts-studio: one command from a story and a layout to a finished Short (1080x1920, 30 fps, H.264 + AAC 192k).

  python make_video.py STORY LAYOUT SET OUT.mp4 [--sprites DIR|CAST.txt] [--overlays DIR|OVERLAYS.py]
                       [--mood sinister|tense|wholesome] [--work DIR] [--only 3,7] [--stills]

- STORY: a .py file with TITLE = (hook, yellow subline) and SHOTS = [(narration, shot_key, picture_note), ...]
- LAYOUT: a .py file with L = {shot_key: dict(bg=room, chars=[(sprite, x, feet_y, height, flip[, rotation])], move=...,
  overlay=..., mirror=..., capy=..., gain=..., dim=...)}
- SET: a folder of rooms, or a set name (escape-room, wax-museum) -> ../<name>-set/assets
- sprites and overlays: folders of PNGs, by default assets/sprites and assets/overlays next to the story. A cast file
  draws new sprites into WORK/sprites, and an overlays script draws into WORK/overlays (both need Chrome).
- WORK defaults to a work/ folder next to OUT. --only re-renders some shots (0-based) and keeps the others;
  --stills writes WORK/stills.png (the middle frame of every shot) instead of a video.

Steps: voice.py (Kokoro take per shot, word timings, captions; reused while the lines don't change) -> music.py ->
compose.py (one mp4 per shot) -> ffmpeg join, then voice + music mixed and loudness-normalized to -14 LUFS.
"""
import argparse
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import compose  # noqa: E402
import music  # noqa: E402
import render_sprites  # noqa: E402
import studio  # noqa: E402
import voice  # noqa: E402

# --------------------------------------------------------------------------- settings
MIX = '[1:a][2:a]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14[a]'   # voice + music, then -14 LUFS
AAC = ['-c:a', 'aac', '-b:a', '192k']


def run(cmd):
    print('+', ' '.join(cmd), flush=True)
    subprocess.run(cmd, check=True)


def assets(story_path, arg, kind, work):
    """--sprites / --overlays: a folder is used as is, a cast file or overlays script draws into WORK/<kind>."""
    if arg is None:
        d = os.path.join(os.path.dirname(os.path.abspath(story_path if story_path.endswith('.py') else story_path + '.py')),
                         'assets', kind)
        return d if os.path.isdir(d) else None
    if os.path.isdir(arg):
        return os.path.abspath(arg)
    out = os.path.join(work, kind)
    if kind == 'sprites':
        render_sprites.render(arg, out)
    else:
        run([sys.executable, os.path.abspath(arg), out])
    return out


def make(story_path, layout_path, set_name, out, sprites=None, overlays=None, mood='sinister', work=None, only=None,
         stills=False):
    t0 = time.time()
    out = os.path.abspath(out)
    work = os.path.abspath(work or os.path.join(os.path.dirname(out), 'work'))
    aud, shots_dir = os.path.join(work, 'aud'), os.path.join(work, 'shots')
    os.makedirs(aud, exist_ok=True)
    story = studio.load_module(story_path)
    layout = studio.load_module(layout_path).L
    set_dir = studio.set_dir(set_name)
    spr = assets(story_path, sprites, 'sprites', work)
    ov = assets(story_path, overlays, 'overlays', work)
    # 1. narration, word timings, captions
    shots = voice.speak(story, aud)
    durs = [s['dur'] for s in shots]
    json.dump(durs, open(os.path.join(aud, 'durs.json'), 'w'))
    if stills:
        p = os.path.join(work, 'stills.png')
        compose.stills(story.TITLE, layout, shots, set_dir, spr, ov).save(p)
        print('wrote', p)
        return p
    # 2. music bed
    music.make(durs, mood, os.path.join(aud, 'music.wav'))
    # 3. every shot (or the ones asked for, plus any that are missing)
    names = [os.path.join(shots_dir, f's{i:02d}.mp4') for i in range(len(shots))]
    todo = sorted(set(only or []) | {i for i, p in enumerate(names) if not os.path.exists(p)}) if only else None
    compose.render(story.TITLE, layout, shots, set_dir, spr, ov, shots_dir, todo)
    # 4. join, mix, mux
    lst = os.path.join(work, 'list.txt')
    open(lst, 'w').write(''.join(f"file '{p}'\n" for p in names))
    vid = os.path.join(work, 'video_only.mp4')
    run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', vid])
    os.makedirs(os.path.dirname(out), exist_ok=True)
    run(['ffmpeg', '-y', '-loglevel', 'error', '-i', vid, '-i', os.path.join(aud, 'voice.wav'), '-i',
         os.path.join(aud, 'music.wav'), '-filter_complex', MIX, '-map', '0:v', '-map', '[a]', '-c:v', 'copy', *AAC,
         '-shortest', out])
    print('done:', out, f'{sum(durs):.2f} s of narration, built in {time.time() - t0:.0f} s', flush=True)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('story')
    ap.add_argument('layout')
    ap.add_argument('set')
    ap.add_argument('out')
    ap.add_argument('--sprites')
    ap.add_argument('--overlays')
    ap.add_argument('--mood', default='sinister', choices=sorted(music.PROGS))
    ap.add_argument('--work')
    ap.add_argument('--only')
    ap.add_argument('--stills', action='store_true')
    a = ap.parse_args(argv)
    make(a.story, a.layout, a.set, a.out, a.sprites, a.overlays, a.mood, a.work,
         [int(x) for x in a.only.split(',')] if a.only else None, a.stills)


if __name__ == '__main__':
    main()
