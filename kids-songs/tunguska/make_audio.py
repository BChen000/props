"""Soundtrack: narration (with the tail for the flash), the storytime-music organ in B-flat minor, effects, -14 LUFS.

  python3 make_audio.py        -> build/mix.wav (and build/timeline.json, build/narration_paused.wav)
"""
import paths  # noqa: F401  (../conspiracy-kit on sys.path)
import make_video as mv
import kit_sfx

# ------------------------------------------------------------------ settings
PRESET = 'bb-minor'               # Bbm Gb Ebm F | Bbm Gb Ab F, root-3rd-5th-3rd
MUSIC_DB = -4.0
# (scene, line in that scene, offset s from the line's start, effect, gain[, length s or 'scene'])
EVENTS = [('sky', 1, -0.3, 'roar', 0.6, 3.2),
          ('blast', 0, 0.05, 'blast', 1.0, 5.0),
          ('blast', 1, 0.5, 'rumble', 0.6, 2.0),
          ('aerial', 0, -0.1, 'wind', 0.3, 'scene'),
          ('glow', 0, -0.1, 'drone', 0.3, 'scene'),
          ('glow', 2, 0.0, 'page', 0.45),
          ('kulik', 0, -0.1, 'wind', 0.25, 'scene'),
          ('theory', 0, -0.05, 'click', 0.4), ('theory', 1, -0.05, 'click', 0.4), ('theory', 2, -0.05, 'click', 0.4),
          ('truth', 0, 0.0, 'roar', 0.4, 2.2),
          ('truth', 1, 0.2, 'blast', 0.7, 4.0),
          ('chel', 2, -0.05, 'clink', 0.5),
          ('end', 2, 1.4, 'roar', 0.7, 2.4),
          ('end', 2, 2.4, 'blast', 0.9, 3.0)]

if __name__ == '__main__':
    kit_sfx.mix_episode(mv.EP, PRESET, MUSIC_DB, EVENTS)
