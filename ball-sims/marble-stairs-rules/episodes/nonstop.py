"""Jesu, Joy of Man's Desiring on the rainbow staircase, and the marbles never stop: down the front of the steps, a
bounce off the white step at the bottom, back UP the back of the steps, a bounce off the white step at the top, and
round again. More marbles drop in every lap until all 18 places are full, and then they all jump together.

A lap is 18 beats, two bars of Bach's triplets. 95 beats (eighth notes) at 200 bpm.
"""
FILE = "Marble_Stairs_Never_Stop_Jesu_Joy"
BPM = 200
LOOK = (70.0, 0.85, 1.05)
ENV = dict(CAM_TARGET="11.6,12.4,0.3", CAM_DIST=99)             # no tray or chute to fit in, so a little closer

LANE = 2.06                             # down at +LANE and up at -LANE: wide enough to pass each other at the turns
LAP = 18
# beats on which a marble first lands on the top white step
ENTER = [0, 18 + 9, 36 + 3, 36 + 12, 36 + 15, 54 + 1, 54 + 4, 54 + 6, 54 + 7, 54 + 10, 54 + 11, 54 + 13, 54 + 14,
         54 + 16, 54 + 17, 72 + 2, 72 + 5, 72 + 8]
END = 92                                # everybody's last landing before the big jump
FINALE_BEAT = 95

C5, D5, E5, F5, G5, A5, B5, C6, D6, E6, F6, G6 = 72, 74, 76, 77, 79, 81, 83, 84, 86, 88, 89, 91
G4, A4, B4, Fs5 = 67, 69, 71, 78
# in C (Bach wrote it in G); one note per beat, the pickup rest left out
_1 = [C5, D5, E5, G5, F5, F5, A5, G5, G5, C6, B5, C6, G5, E5, C5, D5, E5,
      F5, G5, A5, G5, F5, E5, D5, E5, C5, B4, C5, D5, G4, B4, D5, F5, E5, D5]
_2 = [E5, C5, D5, E5, G5, F5, F5, A5, G5, G5, C6, B5, C6, G5, E5, C5, D5, E5,
      A4, G5, F5, E5, D5, C5, G4, C5, B4]
MELODY = _1 + _2 + [C5] + _1[:17] + _2[18:] + [C5, E5, G5]
# a chord per triplet, after the bass line
_c1 = ["C"] * 5 + ["Am"] * 3 + ["C"] * 3 + ["Am"] * 6 + ["Dm"] * 3 + ["C"] * 3 + ["F"] * 3 + ["G"] * 3 + ["G7"] * 3 + ["G"] * 3
_c2 = (["C"] * 3 + ["Am"] * 3 + ["F"] * 3 + ["C"] * 3 + ["Am"] * 3 + ["G"] * 3 + ["F"] * 3 + ["D7"] * 3 + ["G7"] * 3)
CHORDS = _c1 + _c2 + ["C"] + _c1[:17] + _c2[18:] + ["C"] * 3


def pads(S):
    """The two white steps: one more step above the stairs and one below."""
    top = (-S.DX, S.Y0 + S.DY)
    return [("top", 60, *top), ("bottom", 61, S.T * S.DX, S.Y0 - S.T * S.DY)]


def boxes(S, base):
    import numpy as np
    out = list(base[:2 * S.T])
    white = [0.80, 0.80, 0.82]
    z3 = [0.0, 0.0, 0.0]
    for name, oid, x, y in pads(S):
        out.append(dict(mn=[x - S.TILE_HX, y - min(S.TILE_TH, y), -S.TILE_HZ], mx=[x + S.TILE_HX, y, S.TILE_HZ], alb=white,
                        gloss=1.0, rough=0.22, oid=oid, rot=0.0, piv=z3))
        if y > 2:
            out.append(dict(mn=[x - S.PIL_H, 0.0, -S.PIL_H], mx=[x + S.PIL_H, y - S.TILE_TH + 0.02, S.PIL_H],
                            alb=[float(v) for v in S.DARK_LIN], gloss=0.5, rough=0.45, oid=62, rot=0.0, piv=z3))
    return out


def plan(S, engine):
    import numpy as np
    from engine import Clock, Marble
    from timeline import MARBLE_SRGB
    clock = Clock([S.TAU] * FINALE_BEAT)
    (_, _, tx, ty), (_, _, bx, by) = pads(S)

    def place(i):
        """The i-th landing of a lap: top, steps 0-7 going down, bottom, steps 7-0 going up."""
        i %= LAP
        if i == 0:
            return (tx, ty + 1, 0.0), "top"
        if i <= 8:
            x, y = S.tile_top(i - 1)
            return (x, y + 1, LANE), i - 1
        if i == 9:
            return (bx, by + 1, 0.0), "bottom"
        x, y = S.tile_top(17 - i)
        return (x, y + 1, -LANE), 17 - i

    marbles = []
    for n, b0 in enumerate(ENTER):
        lands = [(b, *place(b - b0)) for b in range(b0, END + 1)]
        p, el = place(END - b0)
        lands[-1] = (END, p, el, 7.5)                       # the big jump: up and down on the spot
        lands.append((FINALE_BEAT, p, el, 0.9))
        lands += [(FINALE_BEAT + 1.15, p, None, 0.22), (FINALE_BEAT + 1.75, p, None)]
        marbles.append(Marble(lands, entry="sky", end="rest", rnd=n, color=MARBLE_SRGB[(n * 4) % 19]))
    full = ENTER[-1]
    glow_boxes = [(nm, oid, np.array([0.75, 0.75, 0.78]), (x, y, S.TILE_HX, S.TILE_HZ)) for nm, oid, x, y in pads(S)]

    def glow(h):                                            # many landings on one step: a steady light, not a flicker
        k = min(1.0, h["beat"] / full)
        return (1.0 - 0.84 * k if h["beat"] < FINALE_BEAT else 0.6, 0.20 + 0.10 * k)

    song = dict(melody=MELODY + [C6], chords=CHORDS + ["C"], finale="C",
                thumps=[(clock.t_of(FINALE_BEAT), 0.8, 0.35, 0.0)])
    return dict(marbles=marbles, clock=clock, finale_beat=FINALE_BEAT, tail_s=2.3, boxes=[], song=song, glow=glow,
                glow_boxes=glow_boxes, shakes=[(clock.t_of(FINALE_BEAT), 8.0)],
                thumb_frame=lambda tl: int(round(clock.t_of(86.45) * S.FPS)))
