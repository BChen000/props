"""The Ants Go Marching on the rainbow staircase, and every round there are twice as many marbles: 1, 2, 4, 8, 16, 32.
From the second round on they march two by two, so the last round fills every step with a pair.

The tune is When Johnny Comes Marching Home (Patrick Gilmore, 1863), 6/8 in A minor: 91 beats (eighth notes) at 200 bpm.
"""
FILE = "Marbles_Double_Every_Round_Ants_Go_Marching"
BPM = 200
LOOK = (112.0, 0.8, 1.06)
ENV = dict(MARBLE_TRAY_L=13.5, MARBLE_TRAY_HZ=7.2, CAM_TARGET="18.6,8.8,-0.7", CAM_DIST=105, CAM_AZ=66, CAM_EL=28)

LANE = 1.45                             # two marbles side by side
# beats at which the rows of each round drop in, and how long the round lasts
ROUNDS = [([0], 8), ([0], 8), ([0, 6], 14), ([0, 4, 8, 12], 20), ([0, 1, 2, 3, 7, 8, 9, 10], 18), (list(range(16)), 23)]
FINALE_BEAT = 91

E5, G5, A5, B5, C6, D6, E6 = 76, 79, 81, 83, 84, 86, 88


def n(m, d):
    return [m] + [-m] * (d - 1)


MELODY = [E5] + sum([
    [E5, A5, A5] + n(A5, 2) + [B5], n(C6, 2) + [B5] + n(C6, 2) + [A5], n(G5, 5) + [E5], n(G5, 5) + [A5],
    [E5, A5, A5] + n(A5, 2) + [B5], n(C6, 2) + [B5] + n(C6, 2) + [D6], n(E6, 5) + [C6], n(E6, 5) + [C6],
    n(E6, 2) + [E6] + [E6, D6, C6], n(D6, 2) + [D6] + n(D6, 2) + [B5], n(C6, 2) + [C6] + [C6, B5, A5],
    n(B5, 2) + [B5] + [B5, C6, D6], n(E6, 3) + n(D6, 3), n(C6, 3) + n(B5, 2) + [E5], [E5, A5, A5] + n(A5, 2) + [G5]], [])
CHORDS = ["Am"] + sum([[c] * 6 for c in ("Am", "Am", "C", "C", "Am", "Am", "C", "C", "Am", "G", "Am", "Em")], []) + \
    ["Am"] * 3 + ["G"] * 3 + ["Am"] * 3 + ["Em"] * 3 + ["Am"] * 6


def boxes(S, base):
    return list(base[:2 * S.T + 5])                         # no chute: pairs fall in from above


def plan(S, engine):
    from engine import Clock, Marble
    from timeline import MARBLE_SRGB
    clock = Clock([S.TAU] * FINALE_BEAT)
    marbles, b = [], 0
    for r, (rows, length) in enumerate(ROUNDS):
        for o in rows:
            for z in ([0.0] if r == 0 else [LANE, -LANE]):
                lands = [(b + o + k, (S.tile_top(k)[0], S.tile_top(k)[1] + S.R, z), k) for k in range(S.T)]
                i = len(marbles)
                x0, x1 = S.TRAY_IN_X                        # hop off into the tray: the far end first
                u = min(1.0, i / 44)
                to = (x1 - 1.6 - (x1 - x0 - 4.4) * u, S.TRAY_FLOOR + S.R, (z / LANE if z else 0.0) * (0.4 + 5.2 * ((i // 2 * 0.618) % 1)))
                marbles.append(Marble(lands, entry="sky", rnd=r, color=MARBLE_SRGB[(i * 4 + 1) % 19 if i else 0],
                                      exit=(to, 1.5)))
        b += length
    assert b == FINALE_BEAT, b
    song = dict(melody=MELODY, chords=CHORDS, finale="Am")
    st = S.boxes()
    return dict(marbles=marbles, clock=clock, finale_beat=FINALE_BEAT, tail_s=2.6, boxes=st[-7:-5] + engine.tray_walls(st[-5:]), song=song,
                glow=lambda h: (1.0, 0.20) if h["beat"] < 50 else (0.38, 0.26),
                thumb_frame=lambda tl: int(round(clock.t_of(84.45) * S.FPS)))
