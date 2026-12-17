"""Oh Where, Oh Where Has My Little Dog Gone on the rainbow staircase: every marble looks for the step of its own
colour. It hops down past the others until it finds it, bounces to its place and stays. The last eight drop in one a
beat, purple first and red last, so they all find their step on the same beat: the final note.

Septimus Winner's song (1864) with its last line sung three times: 62 beats (quarter notes of the waltz) at 138 bpm.
"""
FILE = "Marbles_Find_Their_Own_Color_Little_Dog_Gone"
BPM = 138
LOOK = (14.0, 0.9, 1.06)
ENV = dict(CAM_TARGET="11.2,11.4,-0.1", CAM_DIST=91, CAM_AZ=58, CAM_EL=25)

SLOT = 2.45                             # a step's places: at the back, in front, and last the middle
ALONE = [4, 1, 6, 2, 7, 0, 5, 3]        # one after the other: which step each is looking for
TWO_APART = [5, 7, 2, 6, 1, 4, 0, 3]    # a new one every two beats
B0, C0, FINALE_BEAT = 36, 54, 61        # beats on which the second and the third eight begin; the last note

G4, B4, C5, D5, E5, F5, G5, A5 = 67, 71, 72, 74, 76, 77, 79, 81


def n(m, d):
    return [m] + [-m] * (d - 1)


_where = n(G5, 2) + [E5] + [C5, B4, C5] + [D5, D5, B4] + n(G4, 2) + [G5]        # oh where has my little dog gone? Oh
_last = n(A5, 2) + [G5] + [F5, E5, D5] + n(C5, 2) + [G5]                        # where, oh where can he be? Oh
MELODY = ([E5] + _where + n(A5, 2) + [G5] + [F5, E5, D5] + n(G5, 3) + n(G5, 2) + [E5] + _where + _last + _last
          + _last[:7])
CHORDS = (["C"] + ["C"] * 6 + ["G7"] * 6 + ["F"] * 3 + ["G7"] * 3 + ["C"] * 6 + ["C"] * 6 + ["G7"] * 6
          + (["F"] * 3 + ["G7"] * 3 + ["C"] * 3) * 3)[:FINALE_BEAT + 1]
SPARK = {"C": (84, 88, 91), "F": (84, 89, 93), "G7": (83, 86, 91)}
SCALE = [72, 74, 76, 77, 79, 81, 83, 84]


def boxes(S, base):
    return list(base[:2 * S.T])                             # nobody leaves: no tray, no chute


def plan(S, engine):
    from engine import Clock, Marble
    clock = Clock([S.TAU] * FINALE_BEAT)
    searches = []                                           # (first landing, step it's looking for, its place there)
    b = 0
    for k in ALONE:
        searches.append((b, k, -SLOT))
        b += k + 1
    assert b == B0, b
    searches += [(B0 + 2 * i, k, SLOT) for i, k in enumerate(TWO_APART)]
    searches += [(C0 + i, S.T - 1 - i, 0.0) for i in range(S.T)]
    assert len(MELODY) == len(CHORDS) == FINALE_BEAT + 1, (len(MELODY), len(CHORDS))

    marbles, home, notes, glow_events = [], {}, [], []
    for i, (b0, k, z) in enumerate(searches):
        at = lambda j, zz: (S.tile_top(j)[0], S.tile_top(j)[1] + S.R, zz)
        lands = [(b0 + j, at(j, 0.0), j) for j in range(k)]
        p, b1 = at(k, z), b0 + k
        lands.append((b1, p, k, 0.42))                      # home: a small happy bounce
        lands.append((b1 + 0.62, p, None, 0.0))
        up = FINALE_BEAT + 1.25 + 0.25 * (S.T - 1 - k)      # at the end a wave of jumps runs up the stairs
        lands += [(up, p, None, 3.0 if z else 3.8), (up + 1.5, p, None, 0.25), (up + 2.0, p, None)]
        marbles.append(Marble(lands, entry="sky", end="rest", rnd=0 if b0 < B0 else 1 if b0 < C0 else 2,
                              color=S.TILE_SRGB[k]))
        home[(i, b1)] = True
        if b1 < FINALE_BEAT:
            for j, m in enumerate(SPARK[CHORDS[b1]]):
                notes.append((clock.t_of(b1) + 0.07 + 0.065 * j, m, 0.26, 0.2 - 0.05 * j))
    for k in range(S.T):
        t = clock.t_of(FINALE_BEAT + 2.75 + 0.25 * (S.T - 1 - k))
        notes += [(t, SCALE[S.T - 1 - k], 0.62, 0.3 - 0.08 * (S.T - 1 - k)), (t, SCALE[S.T - 1 - k] + 12, 0.22, 0.0)]
        glow_events.append((k, t, 1.1, 0.40))

    def glow(h):
        if h["beat"] == FINALE_BEAT:                        # the last chord lights every step by itself
            return 0.30, 0.5
        return (1.35, 0.42) if (h["marble"], h["beat"]) in home else (0.60, 0.18)

    song = dict(melody=MELODY, chords=CHORDS, finale="C", notes=notes)
    return dict(marbles=marbles, clock=clock, finale_beat=FINALE_BEAT, tail_s=3.2, boxes=[], song=song, glow=glow,
                glow_events=glow_events, thumb_frame=lambda tl: int(round(clock.t_of(58.45) * S.FPS)))
