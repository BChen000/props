"""Soundtrack: narration (with the tail for the ending), the storytime-music organ in G minor, effects, -14 LUFS.

  python3 make_audio.py        -> build/mix.wav (and build/timeline.json, build/narration_paused.wav)
"""
import paths  # noqa: F401  (../conspiracy-kit on sys.path)
import make_video as mv
import kit_sfx

# ------------------------------------------------------------------ settings
PRESET = 'g-minor'                # Gm Eb Cm D | Gm Eb F D, root-3rd-5th-3rd
MUSIC_DB = -4.0


def events():
    """(scene, line in that scene, offset s from the line's start, effect, gain[, length s or 'scene'])"""
    last = mv.EP.timeline()['lines'][-1]
    d = last['end'] - last['start']          # the calendar flips 0.35 s after "It really is 2026."
    return [('claim', 0, -0.05, 'page', 0.4),
            ('throne', 0, -0.1, 'drone', 0.3, 'scene'), ('throne', 2, 0.1, 'bell', 0.35, 3.0),
            ('statue', 1, 0.05, 'blast', 0.5, 2.0), ('statue', 1, 0.05, 'rip', 0.35),
            ('monk', 0, -0.1, 'pen', 0.4, 'scene'),
            ('proof', 0, -0.05, 'click', 0.4), ('proof', 1, -0.05, 'click', 0.35), ('proof', 2, -0.05, 'click', 0.35),
            ('sky', 0, -0.1, 'wind', 0.25, 'scene'), ('sky', 1, 0.0, 'swish', 0.35),
            ('sky', 2, -0.1, 'swish', 0.3), ('sky', 2, 0.65, 'swish', 0.3), ('sky', 2, 1.4, 'swish', 0.3),
            ('tang', 0, -0.1, 'wind', 0.2, 'scene'), ('tang', 2, -0.05, 'page', 0.35),
            ('rings', 0, -0.1, 'wind', 0.25, 'scene'),
            ('end', 1, d + 0.35, 'page', 0.6), ('end', 1, d + 0.6, 'bell', 0.55, 3.5), ('end', 1, d + 0.6, 'wind', 0.3, 2.5)]


if __name__ == '__main__':
    kit_sfx.mix_episode(mv.EP, PRESET, MUSIC_DB, events())
