"""The song and the marbles of the Marble Bell Cannon. Every note is a marble: the cannon fires it so that it reaches
the top of its flight inside its bell exactly on the note, where the bell catches it (the marble is gone from sight
inside the bell). Notes that would leave the muzzle too close together are strummed a hair apart.

build(outdir) -> (timeline dict, pos (frames, n, 3), vis (frames, n)), and writes timeline.json and marbles.npz.
"""
import json
import math
import os

import numpy as np

import scene as S

# ===================================================================== SETTINGS
FPS = S.FPS
BPM = 160                      # quarter notes; 3/4, so a bar is 1.125 s
T0 = 1.2                       # first note
OUTRO = 3.2
MIN_GAP = 0.075                # marbles leave the muzzle at least this far apart
STRUM = 0.045                  # how far a clashing note is pushed later
INSIDE_S = 0.034               # a caught marble stays drawn this long (it's inside the bell's walls by then)
APEX_IN = 2.2                  # the arc would peak this far above the bell's mouth
ENTER = 0.5                    # the note: the marble's centre passes this far above the mouth
BULGES = (0.0, 2.6, -2.6, 4.4)  # depths a flight may swing out to, tried in turn so marbles never touch
G_, A_, BB, C5, D5, EB, F5, G5 = 67, 69, 70, 72, 74, 75, 77, 79


def carol_of_the_bells():
    """Carol of the Bells (Shchedryk, Mykola Leontovych, 1914; the melody is public domain): its four-note bell
    motif in G minor, layered up: the motif alone, with its echo a third above, with a falling high line, then all
    three, and a final chord. [(beat, midi)] with beats counted in quarter notes from the first note, and the bass
    as [(beat, midi, beats)]."""
    motif = [(0.0, BB), (1.0, A_), (1.5, BB), (2.0, G_)]
    upper = [(0.0, D5), (1.0, C5), (1.5, D5), (2.0, BB)]
    high = [G5, F5, EB, D5]
    notes, bass = [], []
    for bar in range(16):
        b0 = 3.0 * bar
        notes += [(b0 + b, p) for b, p in motif]
        if 4 <= bar < 8 or bar >= 12:
            notes += [(b0 + b, p) for b, p in upper]
        if bar >= 8:
            notes.append((b0, high[bar % 4]))
        bass.append((b0, [43, 41, 39, 38][bar % 4] if bar >= 4 else 43, 3.0))
    b0 = 48.0
    notes += [(b0, G_), (b0, BB), (b0, D5), (b0, G5)]
    bass.append((b0, 43, 6.0))
    return sorted(notes), bass
# ================================================================= END SETTINGS


def beat_t(b):
    return T0 + b * 60.0 / BPM


def up_path(k, bulge=0.0):
    """Muzzle -> into bell k: the arc would peak APEX_IN above the bell's mouth, inside the bell, but the note (and
    the end of the marble's flight) is the moment its centre passes ENTER above the mouth, still going up fast, so
    two marbles for the same bell can follow close behind each other. Returns (duration, position at tau).
    bulge swings the flight out of the bells' plane and back, so crossing arcs never touch."""
    p0 = S.MUZZLE + np.array([0.0, -0.6, 0.0])
    mo = S.bell_mouth(k)
    y_ap = mo[1] + APEX_IN
    vy0 = math.sqrt(2 * S.G * (y_ap - p0[1]))
    t_ap = vy0 / S.G
    y_in = mo[1] + ENTER
    t_in = (vy0 - math.sqrt(vy0 * vy0 - 2 * S.G * (y_in - p0[1]))) / S.G
    vx = (mo[0] - p0[0]) / t_in

    def at(tau):
        return np.array([p0[0] + vx * tau, p0[1] + vy0 * tau - 0.5 * S.G * tau * tau,
                         bulge * math.sin(math.pi * min(1.0, tau / t_in))])

    return t_in, at


def build(outdir):
    notes, bass = carol_of_the_bells()
    hits = []
    for b, p in notes:
        k = S.PITCHES.index(p)
        t_up, _ = up_path(k)
        hits.append(dict(t=beat_t(b), bell=k, midi=p, t_up=t_up))
    # strum notes whose marbles would leave the muzzle too close together
    for _ in range(50):
        hits.sort(key=lambda h: h["t"] - h["t_up"])
        moved = False
        for a, b in zip(hits[:-1], hits[1:]):
            la, lb = a["t"] - a["t_up"], b["t"] - b["t_up"]
            if lb - la < MIN_GAP:
                b["t"] += max(STRUM, MIN_GAP - (lb - la))
                moved = True
        if not moved:
            break
    hits.sort(key=lambda h: h["t"])
    n = len(hits)
    placed = []
    worst = 9.0
    for h in sorted(hits, key=lambda h: h["t"] - h["t_up"]):
        best = None
        for bz in BULGES:
            t_up, up = up_path(h["bell"], bz)
            t_l = h["t"] - t_up
            fr = np.arange(int(math.ceil(t_l * FPS)), int(math.floor((h["t"] + INSIDE_S) * FPS)) + 1)
            P = np.array([up(min(f / FPS, h["t"]) - t_l) for f in fr])
            dmin = 9.0
            for fo, Po in placed:
                common, ia, ib = np.intersect1d(fr, fo, return_indices=True)
                if len(common):
                    dmin = min(dmin, float(np.sqrt(((P[ia] - Po[ib]) ** 2).sum(-1)).min()))
            if best is None or dmin > best[0] + 1e-9:
                best = (dmin, bz, up, t_l, fr, P)
            if dmin >= 2.05:
                break
        worst = min(worst, best[0])
        h["bulge"], h["up"], h["t_launch"], h["t_gone"] = best[1], best[2], best[3], h["t"] + INSIDE_S
        placed.append((best[4], best[5]))
    t_end = max(h["t_gone"] for h in hits) + OUTRO
    n_frames = int(math.ceil(t_end * FPS))
    pos = np.zeros((n_frames, n, 3))
    vis = np.zeros((n_frames, n), bool)
    for f in range(n_frames):
        t = f / FPS
        for i, h in enumerate(hits):
            if h["t_launch"] <= t < h["t_gone"]:
                vis[f, i] = True
                pos[f, i] = h["up"](t - h["t_launch"])
    tl = dict(fps=FPS, n_frames=n_frames, n=n, bpm=BPM,
              colors=[list(S.BELL_SRGB[h["bell"]]) for h in hits],
              hits=[dict(t=h["t"], bell=h["bell"], midi=h["midi"], launch=h["t_launch"], bulge=h["bulge"]) for h in hits],
              bass=[dict(t=beat_t(b), midi=p, dur=d * 60.0 / BPM) for b, p, d in bass],
              t_final=beat_t(48.0), t_end=t_end, closest=worst)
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
    print(f"{tl['n_frames']} frames ({tl['n_frames'] / FPS:.2f} s), {tl['n']} notes; closest {tl['closest']:.2f}")
    import collections
    print("bulges", collections.Counter(h["bulge"] for h in tl["hits"]))
    shifted = sum(1 for h in tl["hits"] if abs((h["t"] - T0) * BPM / 60 * 2 - round((h["t"] - T0) * BPM / 60 * 2)) > 1e-6)
    print(f"strummed notes: {shifted}")
    print(f"most marbles visible at once: {vis.sum(1).max()}")
    bad = overlaps(pos, vis)
    print(f"{len(bad)} frames with touching marbles" + (f", first {bad[:6]}" if bad else ""))
