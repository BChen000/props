"""Take Me Out to the Ball Game on the rainbow staircase: white marbles that take the colour of every step they touch.
They all leave the last step purple, so the tray fills up with purple marbles, and on the last chord a rainbow runs
through them.

Albert Von Tilzer's chorus (1908) in C: 90 beats (quarter notes) at 176 bpm.
"""
FILE = "Marbles_Change_Color_Take_Me_Out_to_the_Ball_Game"
BPM = 176
LOOK = (136.0, 0.75, 1.12)
ENV = dict(MARBLE_TRAY_L=11.5, MARBLE_TRAY_HZ=5.8, CAM_TARGET="16.6,11.0,0.0", CAM_DIST=111, CAM_AZ=57, CAM_EL=25)

WHITE = (250, 250, 250)
# beats at which the marbles of each round land on the top step; a round lasts 8 beats after its last one
ROUNDS = [[0], [0, 4], [0, 2, 4, 6], list(range(8)), list(range(16)), list(range(11))]
FINALE_BEAT = 90

C5, D5, E5, F5, Fs5, G5, Gs5, A5, B5, C6, D6 = 72, 74, 76, 77, 78, 79, 80, 81, 83, 84, 86


def n(m, d):
    return [m] + [-m] * (d - 1)


_take = n(C5, 2) + [C6, A5, G5, E5]
MELODY = (_take + n(G5, 3) + n(D5, 3) + _take + n(G5, 6)                                      # ball game ... the crowd
          + [A5, Gs5, A5, E5, F5, G5] + n(A5, 2) + [F5] + n(D5, 3)                            # peanuts and Cracker Jack
          + n(A5, 2) + [A5, A5, B5, C6, D6, B5, A5, G5, F5, D5]                               # if I never get back
          + _take + n(G5, 3) + n(D5, 2) + [E5] + n(C5, 2) + [D5, E5, F5, G5] + n(A5, 4) + [A5, B5]    # root, root, root
          + n(C6, 3) + n(C6, 3) + [C6, B5, A5, G5, Fs5, G5] + n(A5, 3) + n(B5, 3))           # one, two, three strikes
CHORDS = sum([[c] * 3 for c in ("C C G7 G7 C C G G A7 A7 Dm Dm D7 D7 G7 G7 C C G7 G7 C C F F C D7 C A7 D7 G7").split()], [])


def plan(S, engine):
    import colorsys
    from engine import Clock, Marble
    clock = Clock([S.TAU] * FINALE_BEAT)
    marbles, paint, b = [], [], 0
    for r, offs in enumerate(ROUNDS):
        for o in offs:
            lands = [(b + o + k, engine.step_center(k), k) for k in range(S.T)]
            i = len(marbles)
            x0, x1 = S.TRAY_IN_X                            # hop off into the tray: the far end first
            to = (x1 - 1.5 - (x1 - x0 - 4.0) * min(1.0, i / 30), S.TRAY_FLOOR + S.R, 4.4 * (2 * ((i * 0.618) % 1) - 1))
            marbles.append(Marble(lands, rnd=r, color=WHITE, exit=(to, 1.4)))
            paint.append([(clock.t_of(b + o + k), S.TILE_SRGB[k]) for k in range(S.T)])
        b += offs[-1] + S.T
    assert b == FINALE_BEAT and len(MELODY) == len(CHORDS) == FINALE_BEAT, (b, len(MELODY), len(CHORDS))
    x0, x1 = S.TRAY_IN_X
    for i, (m, p) in enumerate(zip(marbles, paint)):        # the rainbow at the end, from the stairs to the far wall
        u = min(1.0, max(0.0, (m.exit[0][0] - x0) / (x1 - x0)))
        for w, t0 in enumerate((0.04, 0.95)):
            rgb = colorsys.hsv_to_rgb((0.86 * u + 0.5 * w + 0.07 * ((i * 0.618) % 1)) % 1.0, 0.80, 0.97)
            p.append((clock.t_of(FINALE_BEAT) + t0 + 0.55 * u, tuple(255 * c for c in rgb)))
    st = S.boxes()
    song = dict(melody=MELODY, chords=CHORDS, finale="C")
    return dict(marbles=marbles, clock=clock, finale_beat=FINALE_BEAT, tail_s=3.0, song=song, paint=paint,
                boxes=st[14:16] + engine.tray_walls(st[16:21]),
                glow=lambda h: (1.0, 0.20) if h["beat"] < 34 else (0.45, 0.24),
                thumb_frame=lambda tl: int(round(clock.t_of(60.42) * S.FPS)))
