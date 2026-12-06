"""The story of Chords with Marbles, as a script of drops, hops and bounces for three marbles (red = root,
yellow = third, blue = fifth):

1. Red drops onto C.
2. Yellow drops onto C# and hops up one key at a time to E: 4 steps. C and E ring together.
3. Blue drops onto F and hops to G: 3 more steps. C E G: a major chord (warm light).
4. Yellow hops down one key to E flat: now 3 steps then 4. C Eb G: a minor chord (cool light). Then back up to E.
5. The shape moves: F A C, G B D, back to C E G (I IV V I) ...
6. The song: C, G, A minor, F as broken chords (each marble bounces on its key in turn), then a last C E G with a
   jump.

Marbles move on timed paths (drops with a bounce, parabolic hops, in-place bounces). Every landing is a note.
build(outdir) -> (timeline dict, pos (frames, 3, 3), vis (frames, 3)), and writes timeline.json and marbles.npz.
"""
import json
import math
import os

import numpy as np

import scene as S

# ===================================================================== SETTINGS
FPS = S.FPS
DROP_H = 22.0                  # marbles drop in from this far above their key
STEP_T = 0.34                  # s, one hop to the next key (the counting hops)
SHIFT_T = 0.42                 # s, a hop of the whole chord to its next shape
HOP_APEX = 2.2
BOUNCE_T = 0.26                # s, a bounce in place (broken chords)
BOUNCE_H = 1.6
OUTRO = 2.8


def script():
    """[(t, marble, action, arg)]: action 'drop' (arg key), 'hop' (arg key), 'bounce' (arg None), 'jump' (arg key,
    a high hop for the finale). Also the chord moments [(t, name, quality)] for the light and the sound."""
    ev, chords = [], []
    t = 0.25
    ev.append((t, 0, "drop", 60))                                          # 1. red on C
    t = 1.45
    ev.append((t, 1, "drop", 61))                                          # 2. yellow on C#, then 4 steps
    t_land = t + math.sqrt(2 * DROP_H / S.G)
    for i, k in enumerate((62, 63, 64)):
        ev.append((t_land + 0.12 + i * STEP_T, 1, "hop", k))
    t = t_land + 0.12 + 3 * STEP_T + 0.45
    ev.append((t, 2, "drop", 65))                                          # 3. blue on F, then 3 steps
    t_land = t + math.sqrt(2 * DROP_H / S.G)
    for i, k in enumerate((66, 67)):
        ev.append((t_land + 0.12 + i * STEP_T, 2, "hop", k))
    t_major = t_land + 0.12 + 2 * STEP_T
    chords.append((t_major, "C", "major"))
    t = t_major + 1.9
    ev.append((t, 1, "hop", 63))                                           # 4. minor
    chords.append((t + STEP_T, "Cm", "minor"))
    t += STEP_T + 1.9
    ev.append((t, 1, "hop", 64))                                           # ... and back to major
    chords.append((t + STEP_T, "C", "major"))
    t += STEP_T + 1.5
    for shape, name in (((65, 69, 72), "F"), ((67, 71, 74), "G")):        # 5. I IV V (and I: the song's first)
        for mi, k in enumerate(shape):
            ev.append((t + 0.03 * mi, mi, "hop", k))
        chords.append((t + SHIFT_T + 0.06, name, "major"))
        t += SHIFT_T + 1.05
    song = [((60, 64, 67), "C", "major"), ((67, 71, 74), "G", "major"), ((69, 72, 76), "Am", "minor"),
            ((65, 69, 72), "F", "major")]
    for si, (shape, name, q) in enumerate(song):                           # 6. the song, as broken chords
        for mi, k in enumerate(shape):
            ev.append((t + 0.03 * mi, mi, "hop", k))
        t += SHIFT_T + 0.05
        chords.append((t, name, q))
        for j, mi in enumerate((0, 1, 2, 1, 0, 1, 2, 1)):
            ev.append((t + 0.06 + j * 0.25, mi, "bounce", None))
        t += 0.06 + 8 * 0.25
    for mi, k in enumerate((60, 64, 67)):                                  # the last C, with a jump
        ev.append((t + 0.04 * mi, mi, "jump", k))
    chords.append((t + 0.75, "C", "final"))
    return ev, chords


def build(outdir):
    ev, chords = script()
    ev.sort(key=lambda e: e[0])
    t_end = max(e[0] for e in ev) + 0.9 + OUTRO
    n_frames = int(math.ceil(t_end * FPS))
    ft = np.arange(n_frames) / FPS
    pos = np.zeros((n_frames, 3, 3))
    vis = np.zeros((n_frames, 3), bool)
    notes = []                   # (t, marble, midi, kind)
    rests = [[] for _ in range(3)]   # per marble: (t_from, t_to, key) while it stands on a key
    for mi in range(3):
        mine = [e for e in ev if e[1] == mi]
        key, t_free = None, None
        segs = []                # (t0, t1, fn(t) -> pos)
        for t, _, act, arg in mine:
            if act == "drop":
                p1 = S.rest(arg)
                tf = math.sqrt(2 * DROP_H / S.G)
                segs.append((t, t + tf, lambda u, p1=p1, tf=tf: p1 + np.array([0, DROP_H - 0.5 * S.G * u * u, 0])))
                vb = 0.22 * S.G * tf          # one small bounce after landing
                tb = 2 * vb / S.G
                segs.append((t + tf, t + tf + tb, lambda u, p1=p1, vb=vb: p1 + np.array([0, vb * u - 0.5 * S.G * u * u, 0])))
                notes.append((t + tf, mi, arg, "land"))
                key, t_free = arg, t + tf + tb
            elif act in ("hop", "jump"):
                p0, p1 = S.rest(key), S.rest(arg)
                dur = (SHIFT_T if act == "hop" and abs(arg - key) > 2 else STEP_T) if act == "hop" else 0.75
                apex = HOP_APEX if act == "hop" else 9.0
                g = 8 * apex / dur ** 2
                vy = (p1[1] - p0[1] + 0.5 * g * dur * dur) / dur
                rests[mi].append((t_free, t, key))
                segs.append((t, t + dur, lambda u, p0=p0, p1=p1, dur=dur, g=g, vy=vy:
                             np.array([p0[0] + (p1[0] - p0[0]) * u / dur, p0[1] + vy * u - 0.5 * g * u * u,
                                       p0[2] + (p1[2] - p0[2]) * u / dur])))
                notes.append((t + dur, mi, arg, "hop" if act == "hop" else "jump"))
                key, t_free = arg, t + dur
            elif act == "bounce":
                p1 = S.rest(key)
                g = 8 * BOUNCE_H / BOUNCE_T ** 2
                v = g * BOUNCE_T / 2
                segs.append((t, t + BOUNCE_T, lambda u, p1=p1, g=g, v=v: p1 + np.array([0, v * u - 0.5 * g * u * u, 0])))
                notes.append((t + BOUNCE_T, mi, key, "bounce"))
        rests[mi].append((t_free, t_end + 1, key))
        first = mine[0][0]
        for f in range(n_frames):
            t = ft[f]
            if t < first:
                continue
            vis[f, mi] = True
            p = None
            for a, b, fn in segs:
                if a <= t < b:
                    p = fn(t - a)
                    break
            if p is None:
                k = max((s for s in segs if s[1] <= t), key=lambda s: s[1], default=None)
                p = S.rest(rest_key_at(rests[mi], t)) if k is not None else None
            pos[f, mi] = p if p is not None else S.rest(60) + np.array([0, 50, 0])
    tl = dict(fps=FPS, n_frames=n_frames, colors=[list(c) for c in S.MARBLE_SRGB],
              notes=[dict(t=t, marble=mi, midi=k, kind=kind) for t, mi, k, kind in sorted(notes)],
              rests=[[list(r) for r in rr] for rr in rests],
              chords=[dict(t=t, name=n, quality=q) for t, n, q in chords], t_end=t_end)
    os.makedirs(outdir, exist_ok=True)
    json.dump(tl, open(os.path.join(outdir, "timeline.json"), "w"))
    np.savez_compressed(os.path.join(outdir, "marbles.npz"), pos=pos.astype(np.float32), vis=vis)
    return tl, pos, vis


def rest_key_at(rr, t):
    for a, b, k in rr:
        if a is not None and a <= t < b:
            return k
    return rr[-1][2]


def overlaps(pos, vis):
    bad = 0
    for f in range(len(pos)):
        idx = np.nonzero(vis[f])[0]
        p = pos[f, idx]
        if len(idx) > 1:
            d = np.sqrt(((p[:, None] - p[None]) ** 2).sum(-1)) + np.eye(len(idx)) * 9
            bad += int(d.min() < 1.96)
    return bad


if __name__ == "__main__":
    tl, pos, vis = build(os.path.join(os.path.dirname(os.path.abspath(__file__)), "build", "timeline_check"))
    print(f"{tl['n_frames']} frames ({tl['n_frames'] / FPS:.2f} s), {len(tl['notes'])} notes, "
          f"{overlaps(pos, vis)} frames with touching marbles")
    for c in tl["chords"]:
        print(f"  {c['t']:6.2f} s  {c['name']:3s} {c['quality']}")
