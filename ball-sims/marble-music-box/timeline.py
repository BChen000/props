"""The song and the marbles of the Marble Music Box. Every note is a marble: it rolls out of the hopper down its
lane, onto the top of the drum, rides round the front in its lane and flicks its comb tooth exactly on the note,
then drops off into the case. The drum turns at one steady speed, so the marbles on it are the song written out,
and the music starts with the drum already loaded.

build(outdir) -> (timeline dict, pos (frames, n, 3), vis (frames, n)), and writes timeline.json and marbles.npz.
"""
import json
import math
import os

import numpy as np

import scene as S

# ===================================================================== SETTINGS
FPS = S.FPS
BPM = 190                      # eighth notes; 3/4, so a bar is 6 beats
T0 = 0.8                       # first note
OUTRO = 3.4
V = 4.4                        # the drum's surface speed at the marbles' centres (units/s): the same in the lanes
DROP_S = 0.75                  # a marble is drawn this long after it lets go of the drum (it's in the case by then)
FINAL_BEAT = 100               # the last chord, when every tooth rings
C5, D5, E5, F5, G5, A5, B5, C6 = 72, 74, 76, 77, 79, 81, 83, 84


def first_noel():
    """The First Noel (English traditional, first printed 1823; public domain), the verse in C, 3/4, one beat per
    eighth note: E. D | C. D E F | G A B | C B A | G A B | C B A | G A B | C G F | E (twice: both halves of the
    verse share the tune). [(beat, midi)] and the bass as [(beat, midi, beats)]."""
    line = [(0, C5), (3, D5), (4, E5), (5, F5), (6, G5), (10, A5), (11, B5), (12, C6), (14, B5), (16, A5),
            (18, G5), (22, A5), (23, B5), (24, C6), (26, B5), (28, A5), (30, G5), (32, A5), (34, B5),
            (36, C6), (38, G5), (40, F5), (42, E5)]
    notes = [(0, E5), (3, D5)]
    for half in range(2):
        b0 = 4 + 48 * half
        notes += [(b0 + b, p) for b, p in line]
        if half == 0:
            notes += [(b0 + 46, E5), (b0 + 47, D5)]
    roots = {"C": 48, "F": 41, "G": 43}
    tones = {"C": [C5, E5, G5, C6], "F": [F5, A5, C6], "G": [D5, G5, B5]}
    bass, chord_at = [], {}
    for half in range(2):
        b0 = 4 + 48 * half
        for bar, name in enumerate(["C", "C", "F", "C", "F", "C", "G", "C"]):
            bass.append((b0 + 6 * bar, roots[name], 6))
            for j in range(6):
                chord_at[b0 + 6 * bar + j] = name
    # the music box's running accompaniment: a chord tone on every eighth where the melody holds, never the pitch
    # of the beat before or after (a marble needs room in its lane)
    melody = dict(notes)
    fills = []
    prev = None
    for b in range(4, FINAL_BEAT):
        if b in melody:
            prev = melody[b]
            continue
        nxt = melody.get(b + 1)
        opts = [p for p in tones[chord_at.get(b, "C")] if p != prev and p != nxt]
        p = opts[(b // 1) % len(opts)]
        fills.append((b, p))
        prev = p
    notes = [(b, p, False) for b, p in notes] + [(b, p, True) for b, p in fills]
    bass.append((FINAL_BEAT, 36, 8))
    return sorted(notes), bass
# ================================================================= END SETTINGS


def beat_t(b):
    return T0 + b * 60.0 / BPM


def build(outdir):
    notes, bass = first_noel()
    om = V / S.RM
    ride = (S.TH_PLUCK - S.TH_IN) / om
    after = (S.TH_OUT - S.TH_PLUCK) / om
    hits = []
    for b, p, fill in notes:
        k = S.PITCHES.index(p)
        t = beat_t(b)
        a, e = S.chute_start(k), S.chute_end(k)
        tc = float(np.linalg.norm(e - a)) / V
        hits.append(dict(t=t, lane=k, midi=p, fill=fill, t_enter=t - ride, t_start=t - ride - tc,
                         t_release=t + after, tc=tc))
    hits.sort(key=lambda h: h["t"])
    n = len(hits)
    t_end = beat_t(FINAL_BEAT) + OUTRO
    n_frames = int(math.ceil(t_end * FPS))
    pos = np.zeros((n_frames, n, 3))
    vis = np.zeros((n_frames, n), bool)
    for i, h in enumerate(hits):
        k = h["lane"]
        a, e = S.chute_start(k), S.chute_end(k)
        th_o = S.TH_OUT
        p_o = S.on_drum(k, th_o)
        v_o = V * np.array([0.0, -math.sin(th_o), math.cos(th_o)])
        for f in range(n_frames):
            t = f / FPS
            if t < h["t_start"] or t >= h["t_release"] + DROP_S:
                continue
            vis[f, i] = True
            if t < h["t_enter"]:
                u = (t - h["t_start"]) / h["tc"]
                pos[f, i] = a + (e - a) * u
            elif t < h["t_release"]:
                pos[f, i] = S.on_drum(k, S.TH_IN + om * (t - h["t_enter"]))
            else:
                d = t - h["t_release"]
                pos[f, i] = p_o + v_o * d - np.array([0.0, 0.5 * S.G * d * d, 0.0])
    tl = dict(fps=FPS, n_frames=n_frames, n=n, bpm=BPM,
              colors=[list(S.TINE_SRGB[h["lane"]]) for h in hits],
              hits=[dict(t=h["t"], lane=h["lane"], midi=h["midi"], fill=h["fill"], start=h["t_start"]) for h in hits],
              bass=[dict(t=beat_t(b), midi=p, dur=d * 60.0 / BPM) for b, p, d in bass],
              t_final=beat_t(FINAL_BEAT), t_end=t_end, beat=60.0 / BPM)
    os.makedirs(outdir, exist_ok=True)
    json.dump(tl, open(os.path.join(outdir, "timeline.json"), "w"))
    np.savez_compressed(os.path.join(outdir, "marbles.npz"), pos=pos.astype(np.float32), vis=vis)
    return tl, pos, vis


def overlaps(pos, vis):
    bad = []
    for f in range(len(pos)):
        idx = np.nonzero(vis[f])[0]
        if len(idx) < 2:
            continue
        p = pos[f, idx]
        d = np.sqrt(((p[:, None] - p[None]) ** 2).sum(-1))
        d[np.arange(len(idx)), np.arange(len(idx))] = 9.0
        if d.min() < 1.96:
            a, b = np.unravel_index(np.argmin(d), d.shape)
            bad.append((f, int(idx[a]), int(idx[b]), round(float(d.min()), 3)))
    return bad


if __name__ == "__main__":
    tl, pos, vis = build(os.path.join(os.path.dirname(os.path.abspath(__file__)), "build", "timeline_check"))
    print(f"{tl['n_frames']} frames ({tl['n_frames'] / FPS:.2f} s), {tl['n']} notes")
    print(f"most marbles visible at once: {vis.sum(1).max()}")
    bad = overlaps(pos, vis)
    print(f"{len(bad)} frames with touching marbles" + (f", first {bad[:6]}" if bad else ""))
