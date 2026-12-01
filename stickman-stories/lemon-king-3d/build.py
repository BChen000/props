"""Builds this 3D ball-head episode from scratch: narration -> word captions -> sound -> 3D picture -> one mp4
(1080x1920, 30 fps, AAC 192k).

  python build.py                 -> out/<name>.mp4, plus out/narration.wav, timeline.json (with captions), mix.wav
  python build.py --stills        -> out/stills.png, one frame per scene (needs only the narration; no encoding)
  python build.py --frames 2,31.5 -> out/frame_2.00.png, out/frame_31.50.png at full size
  python build.py --only 4,9      -> re-render scenes 4 and 9 (0-based, in screen order), keep the rest, re-join
  python build.py --audio-only    -> narration, captions and mix, no picture
  python build.py --thumb         -> out/thumb.png only
story.py sets VOICE = (kokoro voice, speed), MUSIC_DB, EVENTS and THUMB_T (the frame used, with no captions, for
out/thumb.png). Lines are spoken one by one with short gaps (this format runs quicker than Story Time), cached in
out/lines/. The picture comes from ../ballhead-3d (episode3d.render); RES=540x960 renders stills and drafts at half
size. Narration, captions and sound are ../ballhead-kit's, unchanged.
"""
import argparse
import importlib.util
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'kids-songs', 'storytime-narrator'))
sys.path.insert(0, os.path.join(HERE, '..', 'ballhead-kit'))
sys.path.insert(0, os.path.join(HERE, '..', 'ballhead-3d'))
import narrate  # noqa: E402
import ballhead_kit as bk  # noqa: E402
import sound  # noqa: E402
import episode3d  # noqa: E402

OUT = os.environ.get('BALLHEAD_OUT', os.path.join(HERE, 'out'))
GAPS = dict(LEAD_IN=0.12, GAP_LAST=1.3, GAP_ELLIPSIS=0.3, GAP_SHORT_SENTENCE=0.24, GAP_SENTENCE=0.18, GAP_CLAUSE=0.06)


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, name + '.py'))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def thumb(story, tl, scenes):
    from PIL import Image
    if getattr(story, 'THUMB_CAM', None):
        name = [sp['scene'] for sp in bk.scene_spans(tl) if sp['start'] <= story.THUMB_T < sp['end']][0]
        scenes = dict(scenes)
        scenes[name] = dict(scenes[name], cam=lambda t, x, v=tuple(story.THUMB_CAM): v)
    path = os.path.join(OUT, 'thumb.png')
    Image.fromarray(episode3d.render(tl, scenes, None, frames_at=[story.THUMB_T], captions=False)[0]).save(path)
    return path


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    for f in ('--stills', '--audio-only', '--thumb'):
        ap.add_argument(f, action='store_true')
    ap.add_argument('--frames', default=None)
    ap.add_argument('--only', default=None)
    a = ap.parse_args()
    t0 = time.time()
    story = load('story')
    os.makedirs(OUT, exist_ok=True)
    narrate.VOICE, narrate.SPEED = getattr(story, 'VOICE', (narrate.VOICE, narrate.SPEED))
    for k, v in GAPS.items():
        setattr(narrate, k, v)
    tl = narrate.narrate(story.STORY, OUT)
    with open(os.path.join(OUT, 'script.txt'), 'w') as fh:      # what was spoken, for shared/narration-check
        fh.write('\n'.join(narrate.spoken(ln) for ln in story.STORY['lines']) + '\n')
    bk.chunk_captions(tl, os.path.join(OUT, 'narration.wav'))
    json.dump(tl, open(os.path.join(OUT, 'timeline.json'), 'w'), indent=1)
    if a.stills or a.frames or a.thumb:
        scenes = load('scenes').SCENES
        if a.thumb:
            print('wrote', thumb(story, tl, scenes))
        if a.stills:
            title = [story.TITLE, f'{tl["duration"]:.1f} s, {len(bk.scene_spans(tl))} scenes, {len(tl["captions"])} '
                     'captions', '3D ball-head format', 'one frame from the middle of each scene']
            from storytime_kit import contact_sheet
            import storytime_kit
            storytime_kit.render, keep = episode3d.render, storytime_kit.render
            try:
                print('wrote', contact_sheet(tl, scenes, os.path.join(OUT, 'stills.png'), title=title))
            finally:
                storytime_kit.render = keep
        if a.frames:
            from PIL import Image
            ts = [float(v) for v in a.frames.split(',')]
            for t, f in zip(ts, episode3d.render(tl, scenes, None, frames_at=ts)):
                p = os.path.join(OUT, f'frame_{t:.2f}.png')
                Image.fromarray(f).save(p)
                print('wrote', p)
        return
    mix = sound.mix(os.path.join(OUT, 'narration.wav'), tl, os.path.join(OUT, 'mix.wav'), events=story.EVENTS,
                    music_db=getattr(story, 'MUSIC_DB', -15.0))
    if a.audio_only:
        return
    scenes = load('scenes').SCENES
    only = [int(k) for k in a.only.split(',')] if a.only else None
    episode3d.render(tl, scenes, os.path.join(OUT, 'scenes'), only=only)
    mp4 = bk.concat_and_mux(os.path.join(OUT, 'scenes'), mix, os.path.join(OUT, story.STORY['name'] + '.mp4'))
    if getattr(story, 'THUMB_T', None) is not None:
        thumb(story, tl, scenes)
    print('DONE', mp4, f'{tl["duration"]:.2f} s video in {time.time() - t0:.0f} s')


if __name__ == '__main__':
    main()
