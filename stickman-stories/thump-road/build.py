"""Builds The Thump-Thump Road from scratch: narration -> word captions -> sound -> Blender plates -> 2D people over
them -> one mp4 (1080x1920, 30 fps, AAC 192k).

  python build.py                 -> out/<name>.mp4, plus out/narration.wav, timeline.json (with captions), mix.wav
  python build.py --stills        -> out/stills.png, one frame per scene (needs only the narration; no encoding)
  python build.py --frames 2,31.5 -> out/frame_2.00.png, out/frame_31.50.png at full size
  python build.py --only 4,9      -> re-render scenes 4 and 9 (0-based, in screen order), keep the rest, re-join
  python build.py --audio-only    -> narration, captions and mix, no picture
  python build.py --thumb         -> out/thumb.png only
story.py sets VOICE = (kokoro voice or blend, speed), MUSIC_DB, EVENTS (sound effects by shot) and THUMB_T (the frame
used for out/thumb.png; THUMB_CAPTION = True keeps its caption). The narration is ../ballhead-toon/voice.py with its delivery controls on.
The backgrounds are Blender plates (blend_sets.py, rendered when missing: about 2.5-3 min each on 2 cores); the
picture is hybrid.render: each plate pushed in and panned, the kit's 2D people drawn over it from the same camera.
Captions are chunked like the reference (../ballhead-toon/words.py); the sound is ../ballhead-toon/sound.py.
"""
import argparse
import importlib.util
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
os.environ.setdefault('CUTOUTS', '1')         # people are 2D drawings over the Blender plates
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'ballhead-kit'))
sys.path.insert(0, os.path.join(HERE, '..', 'ballhead-toon'))
import ballhead_kit as bk  # noqa: E402
import episode3d  # noqa: E402
import sound  # noqa: E402  (../ballhead-toon/sound.py)
import sfx  # noqa: E402  (this episode's own effects, added to the kit's)
import voice  # noqa: E402
import look  # noqa: E402,F401  (this episode's look: cut-outs, sans captions)
import words  # noqa: E402
import hybrid  # noqa: E402
import shots  # noqa: E402
import subprocess  # noqa: E402

OUT = os.environ.get('THUMP_OUT', os.path.join(HERE, 'out'))


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, name + '.py'))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def thumb_time(story, tl):
    """THUMB_T is (scene, seconds into it), so the frame stays put when the narration changes, or a plain time."""
    t = story.THUMB_T
    if isinstance(t, (tuple, list)):
        return [sp['start'] for sp in bk.scene_spans(tl) if sp['scene'] == t[0]][0] + t[1]
    return float(t)


def thumb(story, tl, scenes):
    from PIL import Image
    tt = thumb_time(story, tl)
    if getattr(story, 'THUMB_CAM', None):
        name = [sp['scene'] for sp in bk.scene_spans(tl) if sp['start'] <= tt < sp['end']][0]
        scenes = dict(scenes)
        scenes[name] = dict(scenes[name], cam=lambda t, x, v=tuple(story.THUMB_CAM): v)
    path = os.path.join(OUT, 'thumb.png')
    Image.fromarray(hybrid.render(tl, scenes, None, frames_at=[tt], captions=getattr(story, 'THUMB_CAPTION', False))[0]).save(path)
    return path


def cut_times(tl):
    """Every camera cut (scene starts and the cuts inside scenes), for a whoosh each: found by stepping through the
    scenes at 15 fps and watching each shot's 'cut' clock restart. Cached in out/cuts.json."""
    path = os.path.join(OUT, 'cuts.json')
    key = [round(ln['start'], 3) for ln in tl['lines']]
    if os.path.exists(path):
        c = json.load(open(path))
        if c.get('key') == key:
            return c['cuts']
    scenes = load('scenes').SCENES
    lib = episode3d.lib_for(270, 480)
    cuts = []
    for sp in bk.scene_spans(tl)[0:]:
        x = episode3d.X(sp, tl)
        st = episode3d.get_set(lib, sp['scene'], scenes[sp['scene']])
        if sp['start'] > 0:
            cuts.append(sp['start'])
        prev = None
        for f in range(int((sp['end'] - sp['start']) * 15)):
            lt = f / 15
            c = scenes[sp['scene']]['draw'](lib, lt, x, st).get('cut', lt)
            if prev is not None and c < prev - 1e-6:
                cuts.append(round(sp['start'] + lt - c, 3))
            prev = c
            lib._limb_n = 0
    json.dump(dict(key=key, cuts=cuts), open(path, 'w'))
    return cuts


def plates():
    """Renders any missing Blender plate (blend_sets.py runs in its own process: bpy and the people's OpenGL apart).
    With THUMP_PLATES set (plates rendered elsewhere, e.g. quick drafts) nothing is rendered."""
    missing = [k for k in shots.PLATES if not os.path.exists(os.path.join(hybrid.PLATES, k + '.png'))]
    if missing and os.environ.get('THUMP_PLATES'):
        print('missing plates in', hybrid.PLATES, '(not rendering them):', ', '.join(missing), flush=True)
    elif missing:
        print('rendering plates:', ', '.join(missing), flush=True)
        subprocess.run([sys.executable, os.path.join(HERE, 'blend_sets.py')], check=True,
                       env=dict(os.environ, THUMP_OUT=OUT))


def shot_events(events, tl, cuts):
    """story.EVENTS are (scene, shot, seconds into the shot, kind, gain); the mixer wants seconds into the scene."""
    out = []
    spans = {sp['scene']: sp for sp in bk.scene_spans(tl)}
    for scene, k, off, kind, gain in events:
        sp = spans[scene]
        starts = [0.0] + sorted(c - sp['start'] for c in cuts if sp['start'] + 1e-3 < c < sp['end'] - 1e-3)
        out.append((scene, -1, round(starts[min(k, len(starts) - 1)] + off, 3), kind, gain))
    return out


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
    vname, vspeed = getattr(story, 'VOICE', (voice.VOICE, voice.SPEED))
    tl = voice.narrate(story.STORY, OUT, voice=vname, speed=vspeed, prosody=getattr(story, 'PROSODY', voice.PROSODY))
    with open(os.path.join(OUT, 'script.txt'), 'w') as fh:      # what was spoken, for shared/narration-check
        fh.write('\n'.join(voice.plain(voice.spoken(ln)) for ln in story.STORY['lines']) + '\n')
    with open(os.path.join(OUT, 'pronunciation.txt'), 'w') as fh:   # every heteronym as said: check each one
        for i, w, tag, ph in voice.pronunciation_report(story.STORY):
            fh.write(f'line {i:2d}  {w:12s} {tag:4s} {ph}\n')
            print('heteronym', i, w, tag, ph)
    words.captions(tl, os.path.join(OUT, 'narration.wav'))
    json.dump(tl, open(os.path.join(OUT, 'timeline.json'), 'w'), indent=1)
    if a.stills or a.frames or a.thumb:
        plates()
        scenes = load('scenes').SCENES
        if a.thumb:
            print('wrote', thumb(story, tl, scenes))
        if a.stills:
            title = [story.TITLE, f'{tl["duration"]:.1f} s, {len(bk.scene_spans(tl))} scenes, {len(tl["captions"])} '
                     'captions', 'toon ball-head format', 'one frame from the middle of each scene']
            from storytime_kit import contact_sheet
            import storytime_kit
            storytime_kit.render, keep = hybrid.render, storytime_kit.render
            try:
                print('wrote', contact_sheet(tl, scenes, os.path.join(OUT, 'stills.png'), title=title))
            finally:
                storytime_kit.render = keep
        if a.frames:
            from PIL import Image
            ts = [float(v) for v in a.frames.split(',')]
            for t, f in zip(ts, hybrid.render(tl, scenes, None, frames_at=ts)):
                p = os.path.join(OUT, f'frame_{t:.2f}.png')
                Image.fromarray(f).save(p)
                print('wrote', p)
        return
    cuts = cut_times(tl)
    sfx.install()
    mix = sound.mix(os.path.join(OUT, 'narration.wav'), tl, os.path.join(OUT, 'mix.wav'),
                    events=shot_events(story.EVENTS, tl, cuts), music_db=getattr(story, 'MUSIC_DB', -18.0), cuts=cuts)
    if a.audio_only:
        return
    plates()
    scenes = load('scenes').SCENES
    only = [int(k) for k in a.only.split(',')] if a.only else None
    hybrid.render(tl, scenes, os.path.join(OUT, 'scenes'), only=only)
    mp4 = bk.concat_and_mux(os.path.join(OUT, 'scenes'), mix, os.path.join(OUT, story.STORY['name'] + '.mp4'))
    if getattr(story, 'THUMB_T', None) is not None:
        thumb(story, tl, scenes)
    print('DONE', mp4, f'{tl["duration"]:.2f} s video in {time.time() - t0:.0f} s')


if __name__ == '__main__':
    main()
