"""Soundtrack: narration (with the tail for the ending), the storytime-music organ in D minor, effects, -14 LUFS.

  python3 make_audio.py        -> build/mix.wav (and build/timeline.json, build/narration_paused.wav)
"""
import paths  # noqa: F401  (../conspiracy-kit on sys.path)
import make_video as mv
import kit_sfx

# ------------------------------------------------------------------ settings
PRESET = 'd-minor'                # Dm Bb Gm A | Dm Bb C A, root-3rd-5th-3rd
MUSIC_DB = -4.0


def events():
    """(scene, line in that scene, offset s from the line's start, effect, gain[, length s or 'scene'])"""
    last = mv.EP.timeline()['lines'][-1]
    d = last['end'] - last['start']          # the dose kicks in after "Enjoy your coffee."
    ev = [('name', 0, -0.05, 'page', 0.4),
          ('start', 0, -0.1, 'hum', 0.22, 'scene'),
          ('lsd', 0, 0.48, 'drip', 0.5),
          ('drinks', 0, -0.1, 'crowd', 0.22, 'scene'), ('drinks', 1, -0.1, 'click', 0.4),
          ('unis', 0, -0.05, 'page', 0.4),
          ('olson', 0, -0.05, 'page', 0.35), ('olson', 1, -0.1, 'wind', 0.3, 'scene'),
          ('burn', 0, -0.1, 'crackle', 0.45, 'scene'),
          ('senate', 0, -0.1, 'hum', 0.18, 'scene'),
          ('end', 2, d + 0.3, 'drone', 0.5, 3.6), ('end', 2, d + 0.3, 'heartbeat', 0.45, 3.6), ('end', 2, d + 0.6, 'glitch', 0.3),
          ('end', 2, d + 1.6, 'glitch', 0.25)]
    ev += [('found', 0, 0.2 + 0.12 * i, 'click', 0.25) for i in range(7)]
    return ev


if __name__ == '__main__':
    kit_sfx.mix_episode(mv.EP, PRESET, MUSIC_DB, events())
