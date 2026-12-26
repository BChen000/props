"""Chopsticks on two rainbow staircases, and every hop is a swap: the marble on the front stairs jumps to the back
stairs while the marble on the back stairs jumps to the front, one flying over the other. Rounds of 1, 2, 4 and 16
pairs, so the last round is two streams of marbles woven through each other all the way down.

Warm marbles start in front and cool ones at the back. The two marbles of a pair play the waltz's two notes: Euphemia
Allen's Chopsticks (1877) is one finger of each hand. Three times 24 beats (quarter notes) at 168 bpm.
"""
FILE = "Two_Marble_Staircases_Swap_Chopsticks"
BPM = 168
LOOK = (-62.0, 0.75, 1.08)
ENV = dict(MARBLE_TILES=12, MARBLE_DX=2.9, MARBLE_DY=1.9, MARBLE_TRAY_L=11.5, MARBLE_TRAY_HZ=6.8,
           CAM_TARGET="20.8,11.2,-0.6", CAM_DIST=113, CAM_AZ=72, CAM_EL=31)

LANE_Z = 3.8                            # the front stairs at +LANE_Z, the back ones at -LANE_Z
HALF_W = 2.5                            # half a step's width
LOW, HIGH = 1.0, 4.1                    # how far a marble rises: front to back it ducks under, back to front it flies over
ROUNDS = [[0], [0, 3], [0, 2, 4, 6], list(range(16))]           # beats at which the pairs of each round drop in
FINALE_BEAT = 72

C4, D4, E4, F4, G4, A4, B4, C5 = 72, 74, 76, 77, 79, 81, 83, 84
HIGH_NOTE = [G4] * 12 + [B4, B4, B4, B4, A4, B4] + [C5, C5, C5, C5, B4, A4]
LOW_NOTE = [F4] * 6 + [E4] * 6 + [D4, D4, D4, D4, E4, D4] + [C4, C4, C4, C4, D4, E4]
CHORDS = ["G7"] * 6 + ["C"] * 6 + ["G7"] * 6 + ["C"] * 4 + ["G7"] * 2

WARM = [(255, 112, 60), (255, 190, 40), (250, 70, 84), (255, 150, 170)]
COOL = [(60, 140, 255), (40, 214, 214), (150, 110, 255), (90, 220, 130)]


def lanes(S):
    """(name, object id, sRGB, x, top y, z) of every step: rainbow down the front, the same rainbow up the back."""
    out = []
    for k in range(S.T):
        x, y = S.tile_top(k)
        out.append((k, S.OID_TILE0 + k, S.TILE_SRGB[k], x, y, LANE_Z))
        out.append((f"b{k}", 60 + k, S.TILE_SRGB[S.T - 1 - k], x, y, -LANE_Z))
    return out


def boxes(S, base):
    import look
    out = []
    z3 = [0.0, 0.0, 0.0]
    for name, oid, col, x, y, z in lanes(S):
        out.append(dict(mn=[x - S.TILE_HX, y - S.TILE_TH, z - HALF_W], mx=[x + S.TILE_HX, y, z + HALF_W],
                        alb=[float(v) for v in look.srgb2lin(col)], gloss=1.0, rough=0.22, oid=oid, rot=0.0, piv=z3))
        out.append(dict(mn=[x - S.PIL_H, 0.0, z - S.PIL_H], mx=[x + S.PIL_H, y - S.TILE_TH + 0.02, z + S.PIL_H],
                        alb=[float(v) for v in S.DARK_LIN], gloss=0.5, rough=0.45, oid=80, rot=0.0, piv=z3))
    return out + list(base[2 * S.T:2 * S.T + 5])


def plan(S, engine):
    import look
    from engine import Clock, Marble
    clock = Clock([S.TAU] * FINALE_BEAT)
    marbles, b = [], 0
    for r, offs in enumerate(ROUNDS):
        for i, o in enumerate(offs):
            for side in (1, -1):
                lands = []
                for k in range(S.T):
                    s = side * (1 if k % 2 == 0 else -1)
                    x, y = S.tile_top(k)
                    lands.append((b + o + k, (x, y + S.R, s * LANE_Z), k if s > 0 else f"b{k}", LOW if s > 0 else HIGH))
                n = len(marbles) // 2               # hop off into the tray: the far end first, then nearer and nearer
                x0, x1 = S.TRAY_IN_X
                to = (x1 - 1.6 - (x1 - x0 - 4.6) * n / 22, S.TRAY_FLOOR + S.R, s * (1.3 + 4.2 * ((n * 0.618) % 1)))
                marbles.append(Marble(lands, entry="sky", rnd=r, color=(WARM if side > 0 else COOL)[(i + r) % 4],
                                      exit=(to, 1.45)))
        b += offs[-1] + S.T
    assert b == FINALE_BEAT, b

    song = dict(melody=HIGH_NOTE * 3, second=LOW_NOTE * 3, chords=CHORDS * 3, finale="C")
    elements = [(name, oid, look.srgb2lin(col), (x, y, S.TILE_HX, HALF_W, z), 0.035 + (S.T - 1 - i // 2) * 0.03)
                for i, (name, oid, col, x, y, z) in enumerate(lanes(S))]
    st = S.boxes()
    return dict(marbles=marbles, clock=clock, finale_beat=FINALE_BEAT, tail_s=2.6, boxes=st[-9:-5] + engine.tray_walls(st[-5:]), song=song,
                elements=elements, glow=lambda h: ((1.0, 0.20) if h["beat"] < 45 else (0.36, 0.26)),
                thumb_frame=lambda tl: int(round(clock.t_of(60.2) * S.FPS)))
