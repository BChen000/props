"""Soundtrack: narration (with the tail for the ending), the storytime-music organ in A minor, effects, -14 LUFS.

  python3 make_audio.py        -> build/mix.wav (and build/timeline.json, build/narration_paused.wav)
"""
import paths  # noqa: F401  (../conspiracy-kit on sys.path)
import make_video as mv
import kit_sfx

# ------------------------------------------------------------------ settings
PRESET = 'a-minor'                # Am F Dm E | Am F G E, root-3rd-5th-3rd
MUSIC_DB = -4.0


def events():
    """(scene, line in that scene, offset s from the line's start, effect, gain[, length s or 'scene'])"""
    last = mv.EP.timeline()['lines'][-1]
    d = last['end'] - last['start']          # the ending's beats count from the end of "It's just a story."
    return [('ship', 0, -0.1, 'hum', 0.22, 'scene'),
            ('fog', 0, -0.1, 'hum', 0.45, 'scene'), ('fog', 0, 0.0, 'drone', 0.35, 'scene'), ('fog', 2, 0.1, 'zap', 0.6),
            ('fog', 2, 0.15, 'blast', 0.4, 2.0),
            ('norfolk', 0, 0.0, 'wind', 0.2, 'scene'), ('norfolk', 0, 0.2, 'zap', 0.5), ('norfolk', 2, 0.5, 'zap', 0.5),
            ('crew', 0, -0.05, 'click', 0.4), ('crew', 1, -0.05, 'click', 0.4), ('crew', 2, -0.1, 'creak', 0.4, 1.4),
            ('crew', 2, 0.0, 'heartbeat', 0.4, 'scene'),
            ('letters', 0, -0.05, 'page', 0.4), ('letters', 1, -0.05, 'page', 0.3), ('letters', 3, 0.0, 'pen', 0.3, 1.5),
            ('navy', 0, -0.05, 'page', 0.4),
            ('degauss', 0, -0.1, 'hum', 0.3, 'scene'), ('degauss', 2, -0.1, 'splash_big', 0.35), ('degauss', 3, 0.1, 'zap', 0.35),
            ('degauss', 4, 0.2, 'swish', 0.4),
            ('end', 2, d + 0.35, 'hum', 0.5, 1.2), ('end', 2, d + 0.75, 'glitch', 0.5), ('end', 2, d + 1.3, 'zap', 0.6),
            ('end', 2, d + 2.1, 'blast', 0.5, 1.5), ('end', 2, d + 2.1, 'creak', 0.55, 1.4), ('end', 2, d + 2.3, 'heartbeat', 0.4, 2.5)]


if __name__ == '__main__':
    kit_sfx.mix_episode(mv.EP, PRESET, MUSIC_DB, events())
