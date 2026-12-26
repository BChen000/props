"""Marbles come down the stairs, more every round, until the tray is full. Then time stops and the whole video runs
backwards at double speed: every marble jumps out of the tray, climbs the stairs and disappears up the chute, and the last
frame is the first one, so it loops.

Beethoven's Fuer Elise (1810), one note per beat, 72 beats at 240 bpm; the way back is the same soundtrack, reversed.
"""
FILE = "Marble_Staircase_Rewinds_Fur_Elise"
BPM = 240
LOOK = (-104.0, 0.85, 1.0)
ENV = dict(MARBLE_TRAY_L=12.0, MARBLE_TRAY_HZ=6.4, CAM_TARGET="15.8,9.0,0.4", CAM_DIST=118, CAM_AZ=122, CAM_EL=46)

ROUNDS = [([0], 8), ([0, 4], 12), ([0, 2, 4, 6], 14), (list(range(8)), 15), (list(range(16)), 23)]
FINALE_BEAT = 72
C4, E4, GS4, A4, B4, C5, D5, DS5, E5 = 60, 64, 68, 69, 71, 72, 74, 75, 76
_b1 = [E5, DS5, E5, B4, D5, C5]
_b2 = [A4, -A4, -A4, C4, E4, A4]
_b3 = [B4, -B4, -B4, E4, GS4, B4]
_b7 = [B4, -B4, -B4, E4, C5, B4]
MELODY = ([E5, DS5] + _b1 + _b2 + _b3 + [C5, -C5, -C5, E4, E5, DS5] + _b1 + _b2 + _b7 + [A4, -A4, -A4, -A4, E5, DS5]
          + _b1 + _b2 + _b7 + [A4, -A4, -A4, -A4])
_c = ["Am"] * 6 + ["Am"] * 6 + ["E7"] * 6
CHORDS = ["Am"] * 2 + _c + ["Am"] * 6 + _c + ["Am"] * 6 + _c + ["Am"] * 4


def plan(S, engine):
    from engine import Clock, Marble
    from timeline import MARBLE_SRGB
    clock = Clock([S.TAU] * FINALE_BEAT)
    marbles, b = [], 0
    for r, (offs, length) in enumerate(ROUNDS):
        for o in offs:
            i = len(marbles)
            lands = [(b + o + k, (S.tile_top(k)[0], S.tile_top(k)[1] + S.R, 0.0), k) for k in range(S.T)]
            x0, x1 = S.TRAY_IN_X
            to = (x1 - 1.6 - (x1 - x0 - 4.4) * min(1.0, i / 30), S.TRAY_FLOOR + S.R, 4.8 * (2 * ((i * 0.618) % 1) - 1))
            marbles.append(Marble(lands, rnd=r, color=MARBLE_SRGB[(i * 5 + 3) % 19], exit=(to, 1.5)))
        b += length
    assert b == FINALE_BEAT == len(MELODY) == len(CHORDS), (b, len(MELODY), len(CHORDS))
    st = S.boxes()
    return dict(marbles=marbles, clock=clock, finale_beat=FINALE_BEAT, tail_s=1.5, rewind=2, boxes=st[14:16] + engine.tray_walls(st[16:21]),
                song=dict(melody=MELODY, chords=CHORDS, finale="Am"),
                glow=lambda h: (1.0, 0.18) if h["beat"] < 34 else (0.42, 0.26),
                thumb_frame=lambda tl: int(round(clock.t_of(64.4) * S.FPS)))
