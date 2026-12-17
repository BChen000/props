"""London Bridge Is Falling Down: after every round one step of the rainbow staircase drops into the floor, so the next
marbles leap a bigger gap; at the end two steps are left, and then they all come back.

London Bridge twice (64 beats) at 126 bpm. Each round's last marble hits the step that goes next, and it drops behind
it. Leaps over up to 3 steps take one beat, longer ones two.
"""
FILE = "Marble_Stairs_Steps_Disappear_London_Bridge"
BPM = 126
LOOK = (0.0, 1.0, 1.0)                  # the original blue-gray studio
ENV = dict(MARBLE_TRAY_L=11, MARBLE_TRAY_HZ=6)

DROPS = [4, 2, 6, 1, 5, 3]              # the step that goes after each round
ROUNDS = [[0], [8, 10], [16, 18, 20], [25, 26, 28, 29], [33, 34, 36, 37, 38], [41, 42, 43, 45, 46, 47],
          [50, 51, 52, 53, 54, 55, 56, 57, 58]]           # the beat each marble lands on the top step
FINALE_BEAT = 62

G, A, F, E, D, C = 79, 81, 77, 76, 74, 72
_verse = [G, A, G, F, E, F, G, -G, D, E, F, -F, E, F, G, -G, G, A, G, F, E, F, G, -G, D, -D, G, -G, E, C, -C, -C]
_ch = ["C"] * 8 + ["G"] * 4 + ["C"] * 4 + ["C"] * 8 + ["G"] * 4 + ["C"] * 4


def plan(S, engine):                    # imports wait until make_video.py has set the tempo and the studio colours
    from engine import Clock, Marble, leap_apex, step_center
    from moving_set import land_time
    from timeline import MARBLE_SRGB, VZ
    import music
    clock = Clock([S.TAU] * FINALE_BEAT)
    left = list(range(8))
    marbles, moves, n = [], [], 0
    for r, beats in enumerate(ROUNDS):
        at = [0]
        for a, b in zip(left[:-1], left[1:]):
            at.append(at[-1] + (1 if b - a <= 3 else 2))
        for e in beats:
            lands = []
            for i, k in enumerate(left):
                gap = left[i + 1] - k if i + 1 < len(left) else 1
                lands.append((e + at[i], step_center(k), k, leap_apex(gap)))
            marbles.append(Marble(lands, rnd=r, color=MARBLE_SRGB[n % 19], vz=VZ[n % 19] * 0.9))
            n += 1
        if r < len(DROPS):
            k = DROPS[r]
            b = beats[-1] + at[left.index(k)]
            moves.append(dict(steps=[k], kind="drop", t0=clock.t_of(b) + 0.16))
            left.remove(k)
    up = [6, 5, 4, 3, 2, 1]
    gap = 0.085
    t0 = clock.t_of(FINALE_BEAT) - (len(up) - 1) * gap - 0.42
    moves.append(dict(steps=up, kind="rise", t0=t0, gap=gap))
    song = dict(melody=(_verse + _verse)[:FINALE_BEAT - 1], chords=_ch + _ch, finale="C", thumps=[], scrapes=[],
                whoops=[], notes=[])
    glow, shakes = [], []
    for mv in moves[:-1]:
        x = mv["steps"][0] * S.DX
        t1 = land_time(mv, 0)
        song["scrapes"].append((mv["t0"], t1 - mv["t0"] + 0.05, music.pan(x)))
        song["thumps"].append((t1, 0.85, 0.34, music.pan(x)))
        shakes.append((t1, 5.0))
    for i, k in enumerate(up):
        t1 = land_time(moves[-1], i)
        song["whoops"].append((t1 - 0.42, 0.40, music.pan(k * S.DX)))
        song["notes"].append((t1, [72, 76, 79, 84, 88, 91][i], 0.42, music.pan(k * S.DX)))
        glow.append((k, t1, 0.9, 0.35))
    return dict(marbles=marbles, clock=clock, finale_beat=FINALE_BEAT, tail_s=2.3, boxes=S.boxes()[14:21], moves=moves,
                song=song, glow_events=glow, shakes=shakes,
                thumb_frame=lambda tl: int(round(clock.t_of(48.0 + 8.5) * S.FPS)))
