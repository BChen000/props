"""Speak an episode's narration and time its captions, with no picture and no mix (for writing the scenes):
  python narrate_only.py ../ten-suns [../blue-jackal ...]
writes <episode>/out/narration.wav, timeline.json (with captions), script.txt and pronunciation.txt, as build.py does."""
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'ballhead-kit'))
sys.path.insert(0, os.path.join(HERE, '..', 'ballhead-toon'))
import voice  # noqa: E402
import words  # noqa: E402


def run(ep):
    ep = os.path.abspath(ep)
    spec = importlib.util.spec_from_file_location('story_' + os.path.basename(ep).replace('-', '_'),
                                                  os.path.join(ep, 'story.py'))
    story = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(story)
    out = os.path.join(ep, 'out')
    os.makedirs(out, exist_ok=True)
    vname, vspeed = getattr(story, 'VOICE', (voice.VOICE, voice.SPEED))
    tl = voice.narrate(story.STORY, out, voice=vname, speed=vspeed, prosody=getattr(story, 'PROSODY', voice.PROSODY))
    with open(os.path.join(out, 'script.txt'), 'w') as fh:
        fh.write('\n'.join(voice.plain(voice.spoken(ln)) for ln in story.STORY['lines']) + '\n')
    with open(os.path.join(out, 'pronunciation.txt'), 'w') as fh:
        for i, w, tag, ph in voice.pronunciation_report(story.STORY):
            fh.write(f'line {i:2d}  {w:12s} {tag:4s} {ph}\n')
    words.captions(tl, os.path.join(out, 'narration.wav'))
    json.dump(tl, open(os.path.join(out, 'timeline.json'), 'w'), indent=1)
    print('DONE', ep, f'{tl["duration"]:.2f} s')


if __name__ == '__main__':
    for e in sys.argv[1:]:
        run(e)
