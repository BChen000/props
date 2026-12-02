"""Soundtrack: narration (with the tail for the ending), the storytime-music organ in B minor, effects, -14 LUFS.

  python3 make_audio.py        -> build/mix.wav (and build/timeline.json, build/narration_paused.wav)
"""
import paths  # noqa: F401  (../conspiracy-kit on sys.path)
import make_video as mv
import kit_sfx

# ------------------------------------------------------------------ settings
PRESET = 'b-minor'                # Bm G Em F# | Bm G A F#, root-3rd-5th-3rd
MUSIC_DB = -4.0
# (scene, line in that scene, offset s from the line's start, effect, gain[, length s or 'scene'])
EVENTS = [('slope', 0, -0.1, 'wind', 0.55, 'scene'),
          ('tent', 0, -0.1, 'wind', 0.45, 'scene'),
          ('tent', 1, -0.1, 'rip', 0.45),
          ('tracks', 0, -0.1, 'wind', 0.5, 'scene'),
          ('cedar', 0, -0.1, 'wind', 0.35, 'scene'),
          ('injury', 0, -0.05, 'boom', 0.6),
          ('rad', 0, 0.0, 'geiger', 0.45, 'scene'),
          ('theory', 0, -0.05, 'click', 0.4), ('theory', 1, -0.05, 'click', 0.4), ('theory', 2, -0.05, 'click', 0.4),
          ('report', 0, -0.1, 'page', 0.5),
          ('report', 1, 0.0, 'gavel', 0.45),
          ('slab', 3, -0.25, 'rumble', 0.7, 2.6),
          ('slab', 3, 0.9, 'boom', 0.55),
          ('frozen', 0, -0.2, 'glitch', 0.25),
          ('end', 1, 1.3, 'rip', 0.8),
          ('end', 1, 1.4, 'wind', 0.8, 4.0)]

if __name__ == '__main__':
    kit_sfx.mix_episode(mv.EP, PRESET, MUSIC_DB, EVENTS)
