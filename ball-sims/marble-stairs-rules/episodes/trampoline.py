"""One step is a trampoline: the marbles hop down to it and it throws them into the sky, over three steps and down onto the
last one. Every round it throws higher, until they fly out of the top of the picture and rain back down.

The Toreador Song (Bizet, Carmen, 1875) in C, 68 beats (eighth notes) at 176 bpm. Beats when everybody is in the air play
the tune softly.
"""
FILE = "Marble_Staircase_Trampoline_Toreador"
BPM = 176
LOOK = (-24.0, 1.35, 1.12)
ENV = dict(MARBLE_TRAY_L=11.5, MARBLE_TRAY_HZ=6.0, CAM_TARGET="18.8,18.5,0.4", CAM_DIST=131, CAM_AZ=38, CAM_EL=9)

TR, LAST = 4, 7                         # the trampoline, and where it throws the marbles
# offsets of a round's marbles, beats in the air, how high above the trampoline, beats of the round
ROUNDS = [([0], 3, 8.0, 8), ([0, 3], 3, 13.0, 11), ([0, 2, 4], 4, 19.0, 13), ([0, 1, 2, 3, 4, 5], 4, 26.0, 14),
          (list(range(12)), 6, 40.0, 22)]
FINALE_BEAT = 68
G4, A4, C5, D5, E5, F5, G5, A5, C6 = 67, 69, 72, 74, 76, 77, 79, 81, 84


def n(m, d=2):
    return [m] + [-m] * (d - 1)


_a = n(G5) + [A5, G5] + n(E5) + n(E5) + [E5, D5, E5, F5] + n(E5, 4) + n(F5) + [D5, G5] + n(E5, 4)
MELODY = (_a + n(C5) + [A4, D5] + n(G4, 4)) * 2 + n(C6, 4)
CHORDS = (["C"] * 16 + ["G7"] * 4 + ["C"] * 4 + ["F"] * 4 + ["G"] * 4) * 2 + ["C"] * 4


def boxes(S, base):
    """The trampoline: a wide white mat in a dark frame, instead of step 4."""
    out = [dict(b, mn=list(b["mn"]), mx=list(b["mx"])) for b in base]
    x, y = S.tile_top(TR)
    mat = out[2 * TR]
    mat.update(mn=[x - S.TILE_HX, y - 0.30, -S.TILE_HZ - 0.5], mx=[x + S.TILE_HX, y, S.TILE_HZ + 0.5], alb=[0.86, 0.86, 0.88])
    frame = dict(mat, mn=[x - S.TILE_HX - 0.1, y - 0.95, -S.TILE_HZ - 0.95], mx=[x + S.TILE_HX + 0.1, y - 0.30, S.TILE_HZ + 0.95],
                 alb=[0.85, 0.02, 0.10], gloss=1.0, oid=70)
    return out + [frame]


def plan(S, engine):
    from engine import Clock, Marble
    from timeline import MARBLE_SRGB
    clock = Clock([S.TAU] * FINALE_BEAT)
    marbles, whoops, thumps, b, heard = [], [], [], 0, set()
    for r, (offs, air, high, length) in enumerate(ROUNDS):
        for o in offs:
            i = len(marbles)
            at = lambda k: (S.tile_top(k)[0], S.tile_top(k)[1] + S.R, 0.0)
            z = 1.9 * (2 * ((i * 0.618) % 1) - 1) if len(offs) > 3 else 0.0
            lands = [(b + o + k, at(k), k) for k in range(TR)]
            lands.append((b + o + TR, at(TR), TR, high))
            x, y, _ = at(LAST)
            lands.append((b + o + TR + air, (x, y, z), LAST))
            x0, x1 = S.TRAY_IN_X
            to = (x1 - 1.6 - (x1 - x0 - 4.4) * min(1.0, i / 23), S.TRAY_FLOOR + S.R, 4.4 * (2 * ((i * 0.381) % 1) - 1))
            marbles.append(Marble(lands, rnd=r, color=MARBLE_SRGB[(i * 3 + 1) % 19], exit=(to, 1.4)))
            heard |= {l[0] for l in lands}
            t = clock.t_of(b + o + TR)
            whoops.append((t, air * S.TAU * 0.42, 0.1))
            thumps.append((t, 0.25 + 0.1 * r, 0.24, 0.0))
        b += length
    assert b == FINALE_BEAT == len(MELODY) == len(CHORDS), (b, len(MELODY), len(CHORDS))
    quiet = [(clock.t_of(q), m, 0.45, 0.0) for q, m in enumerate(MELODY) if q not in heard and m > 0]
    st = S.boxes()
    return dict(marbles=marbles, clock=clock, finale_beat=FINALE_BEAT, tail_s=2.6, boxes=st[14:16] + engine.tray_walls(st[16:21]),
                song=dict(melody=MELODY, chords=CHORDS, finale="C", whoops=whoops, thumps=thumps, notes=quiet, silent_ok=True),
                elements=[(k, S.OID_TILE0 + k, S.TILE_LIN[k] if k != TR else S.srgb2lin((255, 250, 235)),
                           (*S.tile_top(k), S.TILE_HX, S.TILE_HZ), 0.035 + (S.T - 1 - k) * 0.045) for k in range(S.T)],
                shakes=[(t, 5.0) for t, s, *_ in thumps if s > 0.5],
                glow=lambda h: (1.0, 0.20) if h["beat"] < 46 else (0.5, 0.24),
                thumb_frame=lambda tl: int(round(clock.t_of(40.5) * S.FPS)))
