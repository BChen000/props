"""Soundtrack: narration (with the tail for the flood), the storytime-music organ in F-sharp minor, effects, -14 LUFS.

  python3 make_audio.py        -> build/mix.wav (and build/timeline.json, build/narration_paused.wav)
"""
import paths  # noqa: F401  (../conspiracy-kit on sys.path)
import make_video as mv
import kit_sfx

# ------------------------------------------------------------------ settings
PRESET = 'fs-minor'               # F#m D Bm C# | F#m D E C#, root-3rd-5th-3rd
MUSIC_DB = -4.0
# (scene, line in that scene, offset s from the line's start, effect, gain[, length s or 'scene'])
EVENTS = [('sisters', 0, 0.2, 'horn', 0.32, 2.4),
          ('hawke', 0, 1.95, 'blast', 0.5, 2.0), ('hawke', 0, 2.0, 'creak', 0.5, 1.4), ('hawke', 0, 2.05, 'splash_big', 0.4),
          ('hawke', 1, -0.1, 'page', 0.4),
          ('switch', 1, 0.15, 'swish', 0.5), ('switch', 1, 0.95, 'swish', 0.4),
          ('switch', 2, -0.1, 'click', 0.4), ('switch', 3, -0.1, 'click', 0.4),
          ('ice', 0, -0.2, 'groan', 0.45, 'scene'), ('ice', 0, -0.2, 'wind', 0.25, 'scene'),
          ('book', 0, -0.05, 'page', 0.4),
          ('numbers', 2, -0.1, 'boom', 0.35), ('numbers', 3, -0.1, 'boom', 0.45),
          ('prop', 0, -0.2, 'drone', 0.4, 'scene'), ('prop', 1, -0.05, 'dong', 0.45, 3.0),
          ('money', 0, -0.05, 'page', 0.4),
          ('olympic', 0, 0.3, 'horn', 0.25, 2.4),
          ('end', 1, 1.15, 'groan', 0.7, 3.5), ('end', 1, 1.3, 'splash_big', 0.6, 2.0), ('end', 1, 1.35, 'roar', 0.35, 3.2),
          ('end', 1, 1.4, 'rumble', 0.5, 3.0)]

if __name__ == '__main__':
    kit_sfx.mix_episode(mv.EP, PRESET, MUSIC_DB, EVENTS)
