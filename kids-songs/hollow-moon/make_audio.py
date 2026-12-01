"""Soundtrack: narration (with the tail for the bell and the hatch), the storytime-music organ in F minor, effects, -14 LUFS.

  python3 make_audio.py        -> build/mix.wav (and build/timeline.json, build/narration_paused.wav)
"""
import paths  # noqa: F401  (../conspiracy-kit on sys.path)
import make_video as mv
import kit_sfx

# ------------------------------------------------------------------ settings
PRESET = 'f-minor'                # Fm Db Bbm C | Fm Db Eb C, root-3rd-5th-3rd
MUSIC_DB = -4.0
# (scene, line in that scene, offset s from the line's start, effect, gain[, length s or 'scene'])
EVENTS = [('lm', 0, 0.0, 'roar', 0.45, 2.6),
          ('lm', 1, 0.2, 'whoosh', 0.4),
          ('crash', 0, -0.05, 'blast', 0.55, 3.0),
          ('seis', 0, -0.2, 'pen', 0.35, 'scene'),
          ('seis', 2, 0.6, 'bell', 0.35, 3.5),
          ('theory', 0, -0.1, 'page', 0.5),
          ('cut', 0, 0.0, 'hum', 0.3, 3.0),
          ('cut', 4, -0.1, 'dong', 0.6, 4.0),
          ('truth', 0, 0.0, 'rumble', 0.3, 4.0),
          ('core', 2, -0.1, 'boom', 0.5),
          ('end', 2, 1.4, 'dong', 1.0, 6.0),
          ('end', 2, 1.5, 'rumble', 0.6, 2.0),
          ('end', 2, 2.9, 'hum', 0.4, 1.6)]

if __name__ == '__main__':
    kit_sfx.mix_episode(mv.EP, PRESET, MUSIC_DB, EVENTS)
