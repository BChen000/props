"""Soundtrack: narration (with the tail for the pull-out), the storytime-music organ in C-sharp minor, effects, -14 LUFS.

  python3 make_audio.py        -> build/mix.wav (and build/timeline.json, build/narration_paused.wav)
"""
import paths  # noqa: F401  (../conspiracy-kit on sys.path)
import make_video as mv
import kit_sfx

# ------------------------------------------------------------------ settings
PRESET = 'cs-minor'               # C#m A F#m G# | C#m A B G#, root-3rd-5th-3rd
MUSIC_DB = -4.0
# (scene, line in that scene, offset s from the line's start, effect, gain[, length s or 'scene'])
EVENTS = [('map', 0, -0.1, 'page', 0.45),
          ('f19', 0, -0.2, 'roar', 0.35, 'scene'),
          ('compass', 1, -0.2, 'glitch', 0.3),
          ('storm', 0, -0.1, 'rumble', 0.5, 'scene'),
          ('storm', 0, 0.9, 'blast', 0.35, 2.0),
          ('rescue', 0, -0.1, 'roar', 0.3, 'scene'),
          ('count', 0, -0.05, 'boom', 0.55),
          ('theories', 0, -0.05, 'click', 0.4), ('theories', 1, -0.05, 'click', 0.4), ('theories', 2, -0.05, 'click', 0.4),
          ('truth', 0, -0.1, 'wind', 0.35, 'scene'),
          ('lost', 1, 2.3, 'splash_big', 0.5),
          ('fire', 2, -0.6, 'blast', 0.7, 3.5),
          ('cg', 0, -0.1, 'page', 0.45),
          ('end', 1, 0.2, 'blast', 0.6, 2.0),
          ('end', 1, 0.6, 'wind', 0.7, 3.5),
          ('end', 1, 1.0, 'rumble', 0.5, 2.5)]

if __name__ == '__main__':
    kit_sfx.mix_episode(mv.EP, PRESET, MUSIC_DB, EVENTS)
