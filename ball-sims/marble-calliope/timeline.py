"""The song and the marbles of the Marble Calliope. Each whistle keeps its own marble in the cup on its crown. On
every note of the song, steam pops that marble straight up and it falls back into the cup; the flight lasts about
as long as the note (long notes throw it high, quick ones only bounce it) and always ends before the whistle's next
note. At the end a run climbs all eight whistles and the last chord throws every marble up at once.

build(outdir) -> (timeline dict, pos (frames, 8, 3), vis (frames, 8)), and writes timeline.json and marbles.npz.
"""
import json
import math
import os

import numpy as np

import scene as S

# ===================================================================== SETTINGS
FPS = S.FPS
BPM = 192                      # a quick waltz: one beat = a quarter note, three to the bar
T0 = 0.55                      # time of the first note
MAX_FLIGHT = 0.86              # s: the highest pop (about 8 marble radii)
MIN_FLIGHT = 0.20
FILL = 0.92                    # a pop lasts this share of its note
FINALE_FLIGHT = 1.05           # the last chord throws every marble this long
OUTRO = 2.6                    # after the finale's marbles land

G4, A4, B4, C5, D5, E5, F5, G5 = 67, 69, 71, 72, 74, 76, 77, 79


def daisy_bell():
    """Daisy Bell (Harry Dacre, 1892, public domain), the first half of the chorus twice in C, the second time
    ending on the tonic, then a run up the eight whistles: notes [(beat, midi, beats)], chords [(beat, name, beats)]
    and the finale's beat."""
    half = [(0, G5, 3), (3, E5, 3), (6, C5, 3), (9, G4, 3),                    # Dai-sy, Dai-sy,
            (12, A4, 1), (13, B4, 1), (14, C5, 1), (15, A4, 2), (17, C5, 1),    # give me your an-swer
            (18, G4, 6),                                                        # do!
            (24, D5, 3), (27, G5, 3), (30, E5, 3), (33, C5, 3),                # I'm half cra-zy
            (36, A4, 1), (37, B4, 1), (38, C5, 1), (39, D5, 2), (41, E5, 1)]   # all for the love of
    notes = half + [(42, D5, 6)]                                                # you!
    notes += [(48 + b, p, d) for b, p, d in half] + [(90, C5, 6)]               # ... you! (home)
    run = [(96 + 0.5 * i, p, 0.5) for i, p in enumerate(S.PITCHES)]
    notes += run
    bars1 = ["C", "C", "C", "C", "F", "C", "G7", "G7", "G", "G", "C", "C", "D7", "D7", "G", "G"]
    bars2 = bars1[:12] + ["F", "G7", "C", "C"]
    chords = [(3 * i, c, 3) for i, c in enumerate(bars1 + bars2)] + [(96, "C", 4)]
    return notes, chords, 100.0
# ================================================================= END SETTINGS


def beat_t(b):
    return T0 + b * 60.0 / BPM


def build(outdir):
    notes, chords, fin_beat = daisy_bell()
    spb = 60.0 / BPM
    t_fin = beat_t(fin_beat)
    events = []                 # (whistle, t, dur_note, flight)
    by_k = {}
    for b, p, d in notes:
        k = S.PITCHES.index(p)
        by_k.setdefault(k, []).append((beat_t(b), d * spb))
    for k, lst in by_k.items():
        lst.sort()
        for i, (t, dn) in enumerate(lst):
            nxt = lst[i + 1][0] if i + 1 < len(lst) else t_fin + 0.035 * k
            fl = min(MAX_FLIGHT, FILL * dn, 0.9 * (nxt - t))
            fl = max(MIN_FLIGHT, fl)
            assert t + fl <= nxt - 0.02, f"whistle {k}: a pop at {t:.2f} would not be back before {nxt:.2f}"
            events.append((k, t, dn, fl))
    finale = []
    for k in range(S.NP):
        tk = t_fin + 0.035 * k
        finale.append((k, tk, 2.0, FINALE_FLIGHT))
    t_end = t_fin + FINALE_FLIGHT + 0.035 * S.NP + OUTRO
    n_frames = int(math.ceil(t_end * FPS))
    pos = np.zeros((n_frames, S.NP, 3))
    for k in range(S.NP):
        pos[:, k] = S.rest(k)
    ft = np.arange(n_frames) / FPS
    for k, t, dn, fl in events + finale:
        v0 = S.G * fl / 2
        u = ft - t
        on = (u >= 0) & (u <= fl)
        pos[on, k, 1] += v0 * u[on] - 0.5 * S.G * u[on] ** 2
    vis = np.ones((n_frames, S.NP), bool)
    tl = dict(fps=FPS, n_frames=n_frames, bpm=BPM, colors=[list(c) for c in S.MARBLE_SRGB],
              notes=[dict(t=t, whistle=k, midi=S.PITCHES[k], dur=dn, flight=fl, land=t + fl)
                     for k, t, dn, fl in sorted(events, key=lambda e: e[1])],
              finale=[dict(t=t, whistle=k, flight=fl, land=t + fl) for k, t, dn, fl in finale],
              chords=[dict(t=beat_t(b), name=nm, dur=d * spb) for b, nm, d in chords],
              t_final=t_fin, t_end=t_end)
    os.makedirs(outdir, exist_ok=True)
    json.dump(tl, open(os.path.join(outdir, "timeline.json"), "w"))
    np.savez_compressed(os.path.join(outdir, "marbles.npz"), pos=pos.astype(np.float32), vis=vis)
    return tl, pos, vis


if __name__ == "__main__":
    tl, pos, vis = build(os.path.join(os.path.dirname(os.path.abspath(__file__)), "build", "timeline_check"))
    hs = [S.G * n["flight"] ** 2 / 8 for n in tl["notes"]]
    print(f"{tl['n_frames']} frames ({tl['n_frames'] / FPS:.2f} s), {len(tl['notes'])} notes; pops "
          f"{min(hs):.1f}-{max(hs):.1f} high; finale at {tl['t_final']:.2f} s")
