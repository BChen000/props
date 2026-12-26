"""The Sailor's Hornpipe on the rainbow staircase, and every round it goes faster: from an easy 167 steps a minute to
545, with a comet tail behind every marble that grows with the speed. (The hornpipe is the tune orchestras
traditionally race through faster and faster.)

128 beats (eighth notes): 8 rounds of 16 beats, one line of the tune each, every round about a sixth quicker. The
whole world speeds up, gravity included, so the hops keep their shape.
"""
import math

FILE = "Marble_Stairs_Faster_Every_Round_Sailors_Hornpipe"
BPM = 166.6667
LOOK = (18.0, 1.25, 0.34)               # a midnight studio for the tails
ENV = dict(MARBLE_TRAY_L=13, MARBLE_TRAY_HZ=6.5)

ROUND_TAU = [0.36, 0.305, 0.257, 0.217, 0.183, 0.155, 0.131, 0.110]        # seconds per beat in each round
EVERY = [8, 4, 4, 3, 2, 2, 1, 1]        # a marble enters every this many beats
LAST_ENTRY = 120
FINALE_BEAT = 128

C5, D5, E5, F5, Fs5, G5, A5, B5, C6 = 72, 74, 76, 77, 78, 79, 81, 83, 84
G4, A4, B4, E4, C4, D4, F4 = 67, 69, 71, 64, 60, 62, 65
# two pickup beats, then the A strain; two pickup beats, then the B strain
_A = [C5, B4, C5, -C5, C4, -C4, C4, -C4, G4, F4, E4, G4, C5, B4, C5, E5, D5, C5, D5, -D5, D4, -D4, D4, -D4, D5, C5,
      B4, D5, G5, -G5, G5, -G5, A5, B5, C6, B5, A5, G5, A5, G5, F5, E5, F5, E5, D5, C5, C5, B4, A4, G4,
      A4, C5, B4, D5, C5, E5, D5, F5, E5, -E5, C5, -C5, C5, -C5]
_B = [G4, F4, E4, G4, C5, G4, E4, G4, C5, G4, A4, -A4, F4, -F4, F4, -F4, A4, G4, Fs5 - 12, A4, D5, A4, Fs5 - 12, A4, D5,
      A4, B4, -B4, G4, -G4, G4, -G4, D5, E5, F5, -F5, A5, -A5, A5, G5, F5, E5, F5, E5, D5, C5, C5, B4, A4, G4,
      A4, C5, B4, D5, C5, E5, D5, F5, E5, -E5, C5, -C5, C5, -C5]
MELODY = _A + _B
_tail = ["F"] * 4 + ["C"] * 4 + ["F"] * 3 + ["C"] * 3 + ["G"] * 2 + ["F"] * 2 + ["G"] * 2 + ["C"] * 2 + ["G7"] * 2 + ["C"] * 6
_ca = ["C"] * 2 + ["C"] * 16 + ["D7"] * 8 + ["G"] * 8 + _tail
_cb = ["C"] * 2 + ["C"] * 8 + ["F"] * 8 + ["D7"] * 8 + ["G"] * 8 + _tail
CHORDS = _ca + _cb


def plan(S, engine):
    from engine import Clock, Marble, step_center
    from timeline import MARBLE_SRGB, VZ
    taus = [t for t in ROUND_TAU for _ in range(16)]
    clock = Clock(taus, tail=0.20)
    pal = MARBLE_SRGB[1:]
    marbles, b = [], 0
    while b <= LAST_ENTRY:
        rnd = b // 16
        n = len(marbles)
        lands = [(b + k, step_center(k), k) for k in range(S.T)]
        marbles.append(Marble(lands, rnd=rnd, color=pal[(n * 5) % len(pal)], vz=VZ[n % 19] * 1.15))
        step = EVERY[rnd]
        b = min(b + step, (rnd + 1) * 16) if (b + step) // 16 == rnd or EVERY[min(rnd + 1, 7)] else b + step

    def trail_s(t):                                     # no tail at first, then longer and longer
        u = clock.u_of_t(t) / S.TAU - engine.T0_BEATS
        k = min(7.0, max(0.0, u / 16.0))
        return 0.0 if k < 0.9 else 0.07 + 0.030 * k

    def glow(h):
        """Fast rounds hit every step up to 9 times a second: light it steadily instead of flashing it that often."""
        every = EVERY[h["round"]] * ROUND_TAU[h["round"]]
        d = 0.20 if every > 0.5 else 0.28
        return (1.0 if every > 0.5 else 1.0 - math.exp(-every / d), d)

    song = dict(melody=MELODY, chords=CHORDS, finale="C",
                level=lambda b: 1.0 - 0.28 * min(1.0, b / 128.0))
    return dict(marbles=marbles, clock=clock, finale_beat=FINALE_BEAT, tail_s=2.2, boxes=S.boxes()[14:21], song=song,
                trail_s=trail_s, emit=lambda t: 0.22 + 4.0 * max(0.0, trail_s(t) - 0.07), glow=glow,
                shakes=[(clock.t_of(FINALE_BEAT), 6.0)],
                thumb_frame=lambda tl: int(round(clock.t_of(118.5) * S.FPS)))
