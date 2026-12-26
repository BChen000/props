"""The invisible staircase: the first marble leaves the chute and bounces on nothing. Every step shows itself only when it's
hit, lights up and fades away again (they float, with no pillars), so the stairs are there just where the marbles are. With more marbles more of the
staircase holds, until the last round keeps all of it lit.

Bizet's Habanera (Carmen, 1875), moved to A minor: its melody creeps down the scale the way the marbles come down the
stairs. 72 beats (eighth notes) at 176 bpm.
"""
import numpy as np

FILE = "Invisible_Marble_Staircase_Habanera"
BPM = 176
LOOK = (28.0, 1.15, 0.62)
ENV = dict(MARBLE_TRAY_L=11.5, MARBLE_TRAY_HZ=6.0, CAM_TARGET="19.9,10.6,0.2", CAM_DIST=116, CAM_AZ=57, CAM_EL=15)

ROUNDS = [([0], 8), ([0, 4], 12), ([0, 3, 6], 14), ([0, 2, 4, 6, 8], 16), (list(range(15)), 22)]
FINALE_BEAT = 72
A4, B4, C5, D5, DS5, E5, F5, FS5, G5, GS5, A5, C6 = 69, 71, 72, 74, 75, 76, 77, 78, 79, 80, 81, 84


def n(m, d=2):
    return [m] + [-m] * (d - 1)


_down = n(A5) + n(GS5) + [G5, G5] + n(FS5) + n(F5) + n(E5) + [E5, E5] + n(DS5) + n(D5) + n(C5)
MELODY = (_down + [D5, C5, B4, C5] + n(D5) + n(C5) + n(B4, 3) + [0]
          + _down + [B4, C5, B4, C5] + n(D5) + n(B4) + n(A4, 3) + [0] + n(E5, 3) + n(A5, 3) + n(C6, 2))
CHORDS = ["Am"] * 20 + ["E7"] * 12 + ["Am"] * 20 + ["E7"] * 8 + ["Am"] * 12
HOLD, FADE = 0.10, 0.34                 # s a step stays after a hit, and how fast it fades


def boxes(S, base):
    """Floating steps: the classic set without the pillars."""
    return [b for i, b in enumerate(base) if not (i < 2 * S.T and i % 2)]


def bare(S, base):
    """The set without its steps."""
    return list(base[2 * S.T:])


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
            to = (x1 - 1.6 - (x1 - x0 - 4.4) * min(1.0, i / 24), S.TRAY_FLOOR + S.R, 4.4 * (2 * ((i * 0.618) % 1) - 1))
            marbles.append(Marble(lands, rnd=r, color=MARBLE_SRGB[(i * 3) % 19], exit=(to, 1.4)))
        b += length
    assert b == FINALE_BEAT == len(MELODY) == len(CHORDS), (b, len(MELODY), len(CHORDS))
    hits = [sorted({clock.t_of(l[0]) for m in marbles for l in m.lands if l[2] == k}) for k in range(S.T)]
    ft, last = clock.t_of(FINALE_BEAT), clock.t_of(50)

    def shown(t):
        """How much of every step can be seen at time t."""
        v = np.zeros(S.T)
        for k in range(S.T):
            for h in hits[k]:
                d = t - h
                if -0.02 <= d < 3:
                    hold = HOLD if h < last else 0.45       # the last round keeps the stairs lit
                    v[k] = max(v[k], min(1.0, (d + 0.02) / 0.04) * (1.0 if d < hold else np.exp(-(d - hold) / FADE)))
            if t > ft + 0.035 + (S.T - 1 - k) * 0.045:
                v[k] = 1.0
        return v
    st = S.boxes()
    return dict(marbles=marbles, clock=clock, finale_beat=FINALE_BEAT, tail_s=2.8, shown=shown,
                boxes=[st[7]] + engine.tray_walls(st[8:13]), song=dict(melody=MELODY, chords=CHORDS, finale="Am"),
                glow=lambda h: (1.0, 0.24) if h["beat"] < 50 else (0.5, 0.24),
                thumb_frame=lambda tl: int(round(clock.t_of(47.12) * S.FPS)))
