"""God Rest Ye Merry, Gentlemen on the rainbow staircase, and every round the marbles are bigger: from the size of a
pea to a giant that stomps down and knocks everybody around in the tray. The bigger the marble, the lower its notes.

No chute (a giant wouldn't fit): the marbles fall from the sky onto the top step. 77 beats (quarter notes) at 152 bpm.
"""
FILE = "Marble_Stairs_Bigger_Every_Round_God_Rest_Ye"
BPM = 152
LOOK = (-35.0, 1.1, 1.05)               # a teal studio, so the hot-pink giant stands out
ENV = dict(MARBLE_TRAY_L=13, MARBLE_TRAY_HZ=7.5, CAM_TARGET="17.0,12.4,-0.9")

# (radius, beats each marble lands on the top step, colour, semitones its notes move)
ROUNDS = [
    (0.55, [0], [(255, 255, 255)], 24),
    (0.80, [8, 10], [(255, 214, 72), (120, 226, 255)], 24),
    (1.10, [18, 20, 22], [(104, 226, 160), (255, 132, 100), (178, 140, 255)], 12),
    (1.50, [30, 32, 34], [(64, 196, 250), (255, 170, 48), (240, 90, 170)], 12),
    (2.00, [42, 44, 46], [(150, 224, 70), (150, 100, 240), (255, 110, 90)], 0),
    (2.70, [54, 58, 61], [(40, 190, 200), (255, 190, 40), (90, 120, 245)], 0),
    (4.20, [69], [(255, 62, 120)], -12),
]
FINALE_BEAT = 78.5
CRASH = 2.5                             # beats the giant is in the air before it slams into the tray

E4, Fs4, G4, A4, B4, C5, D5, E5 = 64, 66, 67, 69, 71, 72, 74, 76
_a = [E4, E4, B4, B4, A4, G4, Fs4, E4, 62, E4, Fs4, G4, A4, B4, -B4, -B4]
_b = [E4] + _a[1:]
_c = [B4, C5, A4, B4, C5, D5, E5, B4, A4, G4, E4, Fs4, G4, A4, -A4, G4]
_d = [A4, B4, -B4, C5, B4, B4, A4, G4, Fs4, E4, -E4, G4, E4, A4, -A4, G4, A4, B4, C5, D5, E5, B4, A4, G4, Fs4, E4, -E4,
      -E4, -E4]
MELODY = _a + _b + _c + _d
_ca = ["Em"] * 9 + ["Em"] * 4 + ["B7"] * 3
_cc = ["B7", "D7", "D7", "D7", "D7", "G", "G", "B7", "B7", "Em", "Em", "A7", "A7", "D7", "D7", "D7"]
_cd = ["D7", "G", "G", "C", "C", "D", "D", "B7", "B7", "Em", "Em", "A7", "A7", "D7", "D7", "D7", "D7", "G", "G", "G",
       "Em", "Am", "Am", "B7", "B7", "Em", "Em", "Em", "Em"]
CHORDS = _ca + _ca + _cc + _cd


def boxes(S, base):
    return base[:2 * S.T + 5]                       # steps, pillars and tray; no chute


def plan(S, engine):
    from engine import Clock, Marble, step_center
    from timeline import VZ
    clock = Clock([S.TAU] * 79)
    marbles, shakes, shift = [], [], {}
    n = 0
    for rnd, (r, beats, cols, st) in enumerate(ROUNDS):
        shift[r] = st
        for i, b in enumerate(beats):
            lands = [(b + k, step_center(k, r), k) for k in range(S.T)]
            vz = 0.0 if len(beats) == 1 else (0.34, -0.34, 0.1)[i]
            marbles.append(Marble(lands, entry="sky", r=r, rnd=rnd, color=cols[i], vz=vz,
                                  exit=None if r < 2.5 else ((28.6, 8.6, 0.0), CRASH) if r > 4 else
                                  ((26.5 + 2.2 * i, 0.6 + r, (-2.5, 2.5, -1.0)[i]), 1.2)))
            n += 1
            if r > 2.5:
                shakes += [(clock.t_of(b + k), 2.2 if r < 4 else 7.0) for k in range(S.T)]
    shakes.append((clock.t_of(76 + CRASH), 16.0))
    song = dict(melody=MELODY, chords=CHORDS, finale="Em", shift=lambda r: shift[r],
                weight=lambda r: None if r < 1.4 else (min(1.0, (r - 1.0) / 3.0), 0.03 + 0.085 * (r - 1.2)),
                thumps=[(clock.t_of(76 + CRASH), 1.0, 0.95, 0.3)])
    return dict(marbles=marbles, blast=(engine.bu(76 + CRASH), len(marbles) - 1, 47.0), clock=clock, finale_beat=FINALE_BEAT, tail_s=2.6, boxes=S.boxes()[14:21], song=song,
                shakes=shakes, glow=lambda h: (min(1.5, 0.75 + 0.22 * h["r"]), 0.20 + 0.04 * h["r"]),
                thumb_frame=lambda tl: int(round(clock.t_of(72.45) * S.FPS)))
