"""Soundtrack: narration (with the tail for the ending), the storytime-music organ in E minor, effects, -14 LUFS.

  python3 make_audio.py        -> build/mix.wav (and build/timeline.json, build/narration_paused.wav)
"""
import paths  # noqa: F401  (../conspiracy-kit on sys.path)
import make_video as mv
import kit_sfx

# ------------------------------------------------------------------ settings
PRESET = 'e-minor'                # Em C Am B | Em C D B, root-3rd-5th-3rd
MUSIC_DB = -4.0


def events():
    """(scene, line in that scene, offset s from the line's start, effect, gain[, length s or 'scene'])"""
    last = mv.EP.timeline()['lines'][-1]
    d = last['end'] - last['start']          # he starts to dance after "It can't happen again."
    return [('street', 2, 0.0, 'creak', 0.3, 1.0), ('street', 5, -0.1, 'tick', 0.35, 1.8),
            ('square', 1, -0.1, 'crowd', 0.35, 'scene'),
            ('doctors', 0, -0.05, 'page', 0.4), ('doctors', 1, -0.05, 'click', 0.4),
            ('stage', 0, -0.1, 'tune', 0.45, 'scene'),
            ('collapse', 0, -0.1, 'heartbeat', 0.35, 'scene'), ('collapse', 1, 0.4, 'boom', 0.3),
            ('theory', 0, -0.05, 'click', 0.4), ('theory', 1, -0.05, 'click', 0.4),
            ('truth', 0, -0.05, 'page', 0.35),
            ('shrine', 0, -0.1, 'wind', 0.3, 'scene'), ('shrine', 2, 0.1, 'bell', 0.45, 4.0),
            ('end', 2, d + 0.25, 'tune', 0.55, 4.6)]


if __name__ == '__main__':
    kit_sfx.mix_episode(mv.EP, PRESET, MUSIC_DB, events())
