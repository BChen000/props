"""We Three Kings on a snowed-in staircase: every step is buried in snow and it keeps snowing. The first marble knocks
the snow off step by step and the rainbow comes out; after that every landing still kicks up a little powder.

John Henry Hopkins Jr.'s carol (1857), 6/8, the verse in A minor and the star of wonder in C: 93 beats (eighth notes)
at 192 bpm, with sleigh bells.
"""
FILE = "Marbles_Knock_the_Snow_off_the_Rainbow_Staircase"
BPM = 192
LOOK = (4.0, 0.62, 1.5)
ENV = dict(MARBLE_TRAY_L=11.5, MARBLE_TRAY_HZ=6.2, CAM_TARGET="16.4,9.8,-0.4", CAM_DIST=105, CAM_AZ=62, CAM_EL=25)

# beats at which the marbles of each round land on the top step; a round lasts 8 beats after its last one
ROUNDS = [[0], [0, 4], [0, 2, 4, 6], list(range(8)), list(range(16)), list(range(14))]
FINALE_BEAT = 93
SNOW_H = 0.45                           # a step's cap of snow
SNOW_LIN = [0.80, 0.83, 0.88]
COLORS = [(250, 250, 250), (226, 34, 44), (24, 150, 70), (255, 196, 48), (60, 150, 255), (250, 250, 250), (190, 80, 230)]

G4, A4, B4, C5, D5, E5, F5, G5 = 67, 69, 71, 72, 74, 76, 77, 79


def n(m, d):
    return [m] + [-m] * (d - 1)


_kings = n(E5, 2) + [D5] + n(C5, 2) + [A4] + [B4, C5, B4] + n(A4, 3)                    # we three kings of Orient are
_star = n(C5, 2) + [C5] + n(C5, 2) + [G4] + n(C5, 2) + [A4] + n(C5, 3)                  # star of wonder, star of night
MELODY = (_kings * 2 + n(C5, 2) + [C5] + n(D5, 2) + [D5] + n(E5, 2) + [E5, G5, F5, E5]  # field and fountain
          + [D5, E5, D5] + n(C5, 2) + [B4] + n(A4, 3) + n(B4, 2) + [D5]                 # following yonder star, oh
          + _star * 2 + n(C5, 2) + [C5] + n(D5, 2) + [E5] + n(F5, 2) + [E5] + n(D5, 2) + [E5]
          + n(C5, 2) + [C5] + n(C5, 2) + [G4] + n(C5, 2) + [A4])
CHORDS = sum([[c] * 3 for c in ("Am Am E7 Am Am Am E7 Am Am G C C Dm E7 Am G7 C C F C C C F C Am G F G C C F").split()], [])


def snow_box(S, mn, mx, oid=95):
    return dict(mn=list(mn), mx=list(mx), alb=SNOW_LIN, gloss=0.15, rough=0.6, oid=oid, rot=0.0, piv=[0.0, 0.0, 0.0])


def cap(S, k):
    """The snow that hides step k: all the way round it, so nobody sees the colour before the first marble lands."""
    x, y = S.tile_top(k)
    return snow_box(S, (x - S.TILE_HX - 0.07, y - S.TILE_TH - 0.04, -S.TILE_HZ - 0.07),
                    (x + S.TILE_HX + 0.07, y + SNOW_H, S.TILE_HZ + 0.07))


def trees(S):
    """Three pines of stacked blocks with snow on every tier."""
    import look
    green, trunk = [float(v) for v in look.srgb2lin((30, 98, 66))], [float(v) for v in look.srgb2lin((92, 62, 44))]
    out = []
    for x, z, s in ((-11.0, -19.0, 1.35), (9.0, -24.0, 1.0), (30.0, -17.5, 0.8)):
        z3 = [0.0, 0.0, 0.0]
        out.append(dict(mn=[x - 0.6 * s, 0.0, z - 0.6 * s], mx=[x + 0.6 * s, 2.2 * s, z + 0.6 * s], alb=trunk, gloss=0.2,
                        rough=0.6, oid=90, rot=0.0, piv=z3))
        y = 1.8 * s
        for w, h in ((4.4, 2.6), (3.4, 2.4), (2.4, 2.2), (1.3, 1.9)):
            w, h = w * s, h * s
            out.append(dict(mn=[x - w, y, z - w], mx=[x + w, y + h, z + w], alb=green, gloss=0.2, rough=0.6, oid=91,
                            rot=0.0, piv=z3))
            out.append(snow_box(S, (x - w - 0.12, y + h, z - w - 0.12), (x + w + 0.12, y + h + 0.5 * s, z + w + 0.12), 92))
            y += h + 0.5 * s
    return out


def standing(S, base):
    """The stairs and the tray (no chute), snow on the tray's rim, and the trees."""
    out = list(base[:2 * S.T + 5])
    for b in base[2 * S.T + 1:2 * S.T + 5]:                 # the four walls
        out.append(snow_box(S, (b["mn"][0] - 0.06, b["mx"][1], b["mn"][2] - 0.06),
                            (b["mx"][0] + 0.06, b["mx"][1] + 0.35, b["mx"][2] + 0.06)))
    return out + trees(S)


def boxes(S, base):
    return standing(S, base) + [cap(S, k) for k in range(S.T)]


def plan(S, engine):
    from engine import Clock, Marble
    clock = Clock([S.TAU] * FINALE_BEAT)
    marbles, b = [], 0
    for r, offs in enumerate(ROUNDS):
        for o in offs:
            i = len(marbles)
            lands = [(b + o + k, (S.tile_top(k)[0], S.tile_top(k)[1] + S.R, 0.0), k) for k in range(S.T)]
            x0, x1 = S.TRAY_IN_X
            to = (x1 - 1.5 - (x1 - x0 - 4.0) * min(1.0, i / 32), S.TRAY_FLOOR + S.R, 4.8 * (2 * ((i * 0.618) % 1) - 1))
            marbles.append(Marble(lands, entry="sky", rnd=r, color=COLORS[(i + 1) % len(COLORS)], exit=(to, 1.4)))
        b += offs[-1] + S.T
    assert b == FINALE_BEAT == len(MELODY) == len(CHORDS), (b, len(MELODY), len(CHORDS))

    base = S._boxes()
    states = [(clock.t_of(k), standing(S, base) + [cap(S, j) for j in range(k + 1, S.T)], [k]) for k in range(S.T)]
    puffs, powder = [], []
    for i, m in enumerate(marbles):
        for (bt, p, k) in m.lands:
            t, x, y = clock.t_of(bt), p[0], p[1] - S.R
            if i == 0:
                puffs.append((t, (x, y + 0.2, 0.0), S.TILE_HX, S.TILE_HZ, 170, 11.0))
                powder.append((t, 1.0, 0.0))
            else:
                puffs.append((t, (x, y, p[2]), 0.5, 0.6, 14 if bt < 50 else 9, 6.0))
    ft = clock.t_of(FINALE_BEAT)
    for k in range(S.T):                                    # and a burst off every step on the last chord
        x, y = S.tile_top(k)
        t = ft + 0.035 + (S.T - 1 - k) * 0.045
        puffs.append((t, (x, y, 0.0), S.TILE_HX, S.TILE_HZ, 60, 9.5))
    powder.append((ft, 1.0, 0.0))
    sleigh = [(clock.t_of(q), 0.17 if q % 3 == 0 else 0.09) for q in range(8, FINALE_BEAT) if q % 3 != 1]
    sleigh += [(ft + 0.1 * j, 0.20 - 0.025 * j) for j in range(6)]
    st = S._boxes()
    return dict(marbles=marbles, clock=clock, finale_beat=FINALE_BEAT, tail_s=2.8, states=states, puffs=puffs,
                boxes=st[14:16] + engine.tray_walls(st[16:21]),
                song=dict(melody=MELODY, chords=CHORDS, finale="C", powder=powder, sleigh=sleigh),
                glow=lambda h: (1.0, 0.20) if h["beat"] < 34 else (0.45, 0.24),
                thumb_frame=lambda tl: int(round(clock.t_of(3.42) * S.FPS)))
