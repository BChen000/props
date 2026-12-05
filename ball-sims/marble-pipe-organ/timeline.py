"""The song and the marbles of the Marble Pipe Organ. Every melody note is a marble: it pops out of the top of its
pipe on the note, rises in an arc, drifts over the jar while it's above the rim, and drops straight down onto the
pile inside. The pile is built ahead of time (each marble settles on the ones before it), so marbles land in the
order they were played and the jar fills from the bottom.

build(outdir) -> (timeline dict, pos (frames, n, 3), vis (frames, n)), and writes timeline.json and marbles.npz.
"""
import json
import math
import os

import numpy as np

import scene as S

# ===================================================================== SETTINGS
FPS = S.FPS
BPM = 126
T_PICKUP = 1.1                 # time of the first (pickup) note
OUTRO = 3.4                    # after the last marble lands
APEX_UP = 2.4                  # throws peak this far above the jar's rim (plus LAYER_DY per layer)
LAYER_DY = 2.0
LEAD = 0.10                    # a marble rises straight out of its pipe this long before it drifts
HOPS = []                      # marbles settle straight onto the pile (a hop would push into the next one)
PILE_SEED = 4

A = [1.5, 0.5, 1.0, 1.0]       # the song's main rhythm: dotted quarter, eighth, quarter, quarter
F4, G4, A4, C4, D4, C5, D5, F5 = 65, 67, 69, 60, 62, 72, 74, 77


def auld_lang_syne():
    """Auld Lang Syne (traditional Scottish air, public domain), verse and chorus in F major, as
    [(beat, midi, beats)] with beat 0 the pickup note, and the chords as [(beat, name, beats)]."""
    bars = [([F4, F4, F4, A4], A), ([G4, F4, G4, A4], A), ([F4, F4, A4, C5], A), ([D5, D5], [3, 1]),
            ([C5, A4, A4, F4], A), ([G4, F4, G4, A4], A), ([F4, D4, D4, C4], A), ([F4, D5], [3, 1]),
            ([C5, A4, A4, F4], A), ([G4, F4, G4, D5], A), ([C5, A4, A4, C5], A), ([D5, F5], [3, 1]),
            ([C5, A4, A4, F4], A), ([G4, F4, G4, A4], A), ([F4, D4, D4, C4], A), ([F4], [4])]
    notes = [(0.0, C4, 1.0)]
    b = 1.0
    for pitches, rhythm in bars:
        for p, d in zip(pitches, rhythm):
            notes.append((b, p, d))
            b += d
    names = ["F", "C7", "F", "Bb", "F", "C7", "DmC7", "F"] * 2
    chords = []
    for i, nm in enumerate(names):
        b0 = 1.0 + 4 * i
        if nm == "DmC7":
            chords += [(b0, "Dm", 2.0), (b0 + 2, "C7", 2.0)]
        else:
            chords.append((b0, nm, 4.0))
    return notes, chords
# ================================================================= END SETTINGS


def beat_t(b):
    return T_PICKUP + b * 60.0 / BPM


def pile(n, seed=PILE_SEED):
    """Rest positions of n marbles dropped one by one into the jar: each candidate spot is the lowest of a few
    random tries, so the pile rises evenly."""
    rng = np.random.default_rng(seed)
    jx, jy, jz = S.JAR
    rmax = S.JAR_R - 0.35 - S.R - 0.06
    floor = jy + 0.35 + S.R
    placed = []
    prev_a = 0.0
    for _ in range(n):
        best = None
        for _try in range(14):
            a = prev_a + math.pi + rng.uniform(-0.5 * math.pi, 0.5 * math.pi)    # across the jar from the last one
            rr = rmax * math.sqrt(rng.uniform(0, 1))
            x, z = jx + rr * math.cos(a), jz + rr * math.sin(a)
            y = floor
            for q in placed:
                d = math.hypot(x - q[0], z - q[2])
                if d < 2 * S.R:
                    y = max(y, q[1] + math.sqrt(4 * S.R * S.R - d * d) + 0.002)
            if best is None or y < best[1]:
                best = (x, y, z, a)
        placed.append(best[:3])
        prev_a = best[3]
    return np.array(placed)


def throw(p0, slot, layer):
    """Flight from the pipe top p0 into the jar at slot: returns (duration, position at tau)."""
    rim = S.JAR[1] + S.JAR_H + 0.25
    y_ap = rim + APEX_UP + LAYER_DY * layer
    vy0 = math.sqrt(2 * S.G * (y_ap - p0[1]))
    t_ap = vy0 / S.G
    t_x = t_ap + 0.85 * math.sqrt(2 * (y_ap - (rim + 1.5)) / S.G)
    dur = t_ap + math.sqrt(2 * (y_ap - slot[1]) / S.G)

    def at(tau):
        u = min(1.0, max(0.0, (tau - LEAD) / (t_x - LEAD)))
        e = 1 - (1 - u) ** 2
        x = p0[0] + (slot[0] - p0[0]) * e
        z = p0[2] + (slot[2] - p0[2]) * e
        y = p0[1] + vy0 * tau - 0.5 * S.G * tau * tau
        return np.array([x, max(y, slot[1]), z])

    return dur, at


def hop(tau, hops):
    for h, d in hops:
        if tau < d:
            u = tau / d
            return 4 * h * u * (1 - u)
        tau -= d
    return 0.0


def build(outdir):
    notes, chords = auld_lang_syne()
    n = len(notes)
    slots = pile(n)
    marbles = []
    for i, (b, p, d) in enumerate(notes):
        k = S.PITCHES.index(p)
        p0 = S.pipe_top(k) + np.array([0.0, -0.6, 0.0])
        marbles.append(dict(i=i, pipe=k, t_launch=beat_t(b), dur_note=d * 60.0 / BPM, p0=p0, slot=slots[i]))
    # depth of field for the arcs: each throw gets the lowest apex layer at which it never touches an earlier one
    placed = []
    worst = 9.0
    for m in marbles:
        best = None
        for layer in range(4):
            dur, at = throw(m["p0"], m["slot"], layer)
            f0 = int(math.ceil(m["t_launch"] * FPS))
            f1 = int(math.floor((m["t_launch"] + dur) * FPS)) + 1
            fr = np.arange(f0, f1)
            P = np.array([at(f / FPS - m["t_launch"]) for f in fr])
            dmin = 9.0
            for fo, Po in placed:
                common, ia, ib = np.intersect1d(fr, fo, return_indices=True)
                if len(common):
                    dmin = min(dmin, float(np.sqrt(((P[ia] - Po[ib]) ** 2).sum(-1)).min()))
            if best is None or dmin > best[0] + 1e-9:
                best = (dmin, layer, dur, at, fr, P)
            if dmin >= 2.05:
                break
        worst = min(worst, best[0])
        m["layer"], m["dur"], m["at"] = best[1], best[2], best[3]
        m["t_land"] = m["t_launch"] + best[2]
        rest = np.arange(best[4][-1] + 1, best[4][-1] + 2000)
        placed.append((np.concatenate([best[4], rest]), np.concatenate([best[5], np.repeat(m["slot"][None], len(rest), 0)])))
    t_last = max(m["t_land"] for m in marbles)
    t_end = max(t_last, beat_t(notes[-1][0] + notes[-1][2])) + OUTRO
    n_frames = int(math.ceil(t_end * FPS))
    pos = np.zeros((n_frames, n, 3))
    vis = np.zeros((n_frames, n), bool)
    for f in range(n_frames):
        t = f / FPS
        for m in marbles:
            if t < m["t_launch"]:
                continue
            vis[f, m["i"]] = True
            if t < m["t_land"]:
                pos[f, m["i"]] = m["at"](t - m["t_launch"])
            else:
                pos[f, m["i"]] = m["slot"] + np.array([0.0, hop(t - m["t_land"], HOPS), 0.0])
    tl = dict(fps=FPS, n_frames=n_frames, n=n, bpm=BPM,
              colors=[list(S.PIPE_SRGB[m["pipe"]]) for m in marbles],
              notes=[dict(t=m["t_launch"], pipe=m["pipe"], midi=S.PITCHES[m["pipe"]], dur=m["dur_note"],
                          land=m["t_land"], layer=m["layer"]) for m in marbles],
              chords=[dict(t=beat_t(b), name=nm, dur=d * 60.0 / BPM) for b, nm, d in chords],
              t_last_land=t_last, t_end=t_end, t_final=beat_t(notes[-1][0]), closest_flight=worst)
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
    print(f"{tl['n_frames']} frames ({tl['n_frames'] / FPS:.2f} s), {tl['n']} notes/marbles; last lands at "
          f"{tl['t_last_land']:.2f} s; closest flight {tl['closest_flight']:.2f}")
    import collections
    print("apex layers", collections.Counter(nt["layer"] for nt in tl["notes"]))
    top = max(pos[-1, :, 1]) - S.JAR[1]
    print(f"pile height {top:.1f} of {S.JAR_H}")
    bad = overlaps(pos, vis)
    print(f"{len(bad)} frames with touching marbles" + (f", first {bad[:5]}" if bad else ""))
