"""Soundtrack: narration (with the tail for the ending), the storytime-music organ in C minor, effects, -14 LUFS.

  python3 make_audio.py        -> build/mix.wav (and build/timeline.json, build/narration_paused.wav)
"""
import paths  # noqa: F401  (../conspiracy-kit on sys.path)
import make_video as mv
import kit_sfx

# ------------------------------------------------------------------ settings
PRESET = 'c-minor'                # Cm Ab Fm G | Cm Ab Fm G, root-3rd-5th-3rd
MUSIC_DB = -4.0
# (scene, line in that scene, offset s from the line's start, effect, gain[, length s or 'scene'])
EVENTS = [('bed', 0, -0.2, 'tick', 0.25, 4.0),
          ('pov', 0, 0.0, 'heartbeat', 0.55, 'scene'),
          ('pov', 3, -0.1, 'drone', 0.4, 4.0),
          ('stat', 0, -0.05, 'boom', 0.55),
          ('crt', 0, -0.3, 'pen', 0.3, 3.0),
          ('crt', 3, -0.1, 'glitch', 0.35),
          ('dream', 0, 0.0, 'drone', 0.35, 'scene'),
          ('names', 0, -0.1, 'page', 0.5),
          ('why', 1, -0.05, 'click', 0.4),
          ('end', 0, 0.0, 'heartbeat', 0.5, 9.0),
          ('end', 2, 0.1, 'drone', 0.55, 7.0),
          ('end', 3, -0.15, 'creak', 0.5)]

if __name__ == '__main__':
    kit_sfx.mix_episode(mv.EP, PRESET, MUSIC_DB, EVENTS)
