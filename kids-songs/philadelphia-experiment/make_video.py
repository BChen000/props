"""The Philadelphia Experiment Short: narration timeline -> 3D frames (lowpoly-gl) -> captions -> one mp4 per scene -> join + mix.
The engine is ../conspiracy-kit/kit_engine.py; this file holds the episode's timing settings.

  python3 make_video.py narrate                   # the narrator speaks story.py -> build/voice/narration.wav + timeline.json
  python3 make_video.py times                     # scene spans and their lines
  python3 make_video.py stills 1.0 12.5 30        # full-size stills at those times -> build/stills/*.png + sheet
  python3 make_video.py stills scenes [3]         # one (or three) stills per scene
  python3 make_video.py render [scene ...]        # render scene files (all, or only the named scenes / indices)
  python3 make_audio.py                           # narration with the pauses and tail, music, sfx -> build/mix.wav
  python3 make_video.py final                     # join scenes + mix -> build/philadelphia_experiment.mp4 (BT.709, tagged)
  python3 make_video.py preview [video.mp4]       # redraws preview.png from the finished video
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import paths  # noqa: E402,F401  (../conspiracy-kit and the sibling props on sys.path)
import kit_engine as E  # noqa: E402

# ------------------------------------------------------------------ settings
NAME = 'philadelphia_experiment'
REMAP = {}                  # line index -> scene, where a line plays in another shot than story.py says
PAUSES = {}                 # line index -> extra silence (s) before it
TAIL_EXTRA = 3.2             # silence after the last line, for the twist
CUT_DIP = 0.12                # dip from black at each cut, seconds
END_FADE = 0.7

EP = E.Episode(HERE, NAME, remap=REMAP, pauses=PAUSES, tail_extra=TAIL_EXTRA, cut_dip=CUT_DIP, end_fade=END_FADE)
BUILD = EP.build
timeline, narration_with_pause, setup, spans_of, Ctx = EP.timeline, EP.narration_with_pause, EP.setup, EP.spans_of, E.Ctx

if __name__ == '__main__':
    EP.main(sys.argv)
