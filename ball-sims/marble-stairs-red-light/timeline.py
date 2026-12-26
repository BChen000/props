"""Choreography of red light, green light on the stairs. On green every beat of the song is a hop: each marble goes 0, 1
or 2 steps down (HOPS). On red everybody has to stay on their step. A marble that hops once more is caught: its step
flashes red and throws it all the way back to its pad. The first one on the checkered landing wins.

build(outdir) -> (timeline dict, pos (frames, 6, 3), vis), and writes timeline.json and marbles.npz.
"""
import json
import math
import os

import numpy as np

import scene as S

# ===================================================================== SETTINGS (shipped values)
FPS = S.FPS
BEAT = 0.32                  # s, one hop
APEX = 1.55                  # a hop's top above the higher end
T_INTRO = 1.7                # red at the start: everyone waits
LAG = 0.10                   # s of green (or red) before (after) the first (last) landing's beat
CAUGHT_AFTER = 0.30          # the extra hop starts this long after the light turns red
BACK_S, BACK_APEX = 0.95, 5.5    # the flight back to the pad
WIN_HOLD = 3.6
#   per green: hops of PINK ORANGE YELLOW GREEN BLUE PURPLE, one digit per beat; the red's length; who hops once more
ROUNDS = [
    dict(hops=("110111", "111101", "101101", "111110", "121111", "110110"), red=2.45, caught=[4]),
    dict(hops=("1010", "1110", "1010", "0100", "0110", "1010"), red=2.2, caught=[1]),
    dict(hops=("110110", "101101", "111010", "111111", "111111", "111110"), red=2.5, caught=[3, 5]),
    dict(hops=("010", "101", "010", "110", "110", "111"), red=2.5, caught=[0]),
    dict(hops=("1111", "1010", "0010", "1111", "0100", "1111"), red=2.8, caught=[2]),
    dict(hops=("1101", "2111", "1111", "1110", "0111", "1111"), red=0.0, caught=[]),
]
# ================================================================= END SETTINGS


def arc(p0, p1, u, T, apex):
    """Position at fraction u of a jump p0 -> p1 that lasts T, `apex` above the higher end."""
    h = p1[1] - p0[1]
    top = max(0.0, h) + apex
    g = ((math.sqrt(2 * top) + math.sqrt(2 * (top - h))) / T) ** 2
    t = u * T
    p = p0 + (p1 - p0) * u
    p[1] = p0[1] + math.sqrt(2 * g * top) * t - 0.5 * g * t * t
    return p


def build(outdir):
    n = len(S.TEAM)
    level = [0] * n
    moves = []                                      # (t0, t1, marble, from, to, apex)
    hits, greens, reds, caught, resets, go, stops = [], [], [(0.0, T_INTRO)], [], [], [], []
    t, beat, t_win, winner = T_INTRO, 0, None, None
    for r, rd in enumerate(ROUNDS):
        g0 = t
        go.append(g0)
        nb = len(rd["hops"][0])
        for b in range(nb):
            a = g0 + LAG + b * BEAT
            for i in range(n):
                k = int(rd["hops"][i][b])
                if k:
                    moves.append((a, a + BEAT, i, level[i], level[i] + k, APEX + 0.7 * (k - 1)))
                    level[i] += k
                    hits.append(dict(t=a + BEAT, beat=beat, marble=i, level=level[i]))
                    if level[i] >= S.D and winner is None:
                        winner, t_win = i, a + BEAT
            beat += 1
        g1 = g0 + LAG + nb * BEAT + LAG
        greens.append((g0, g1))
        if not rd["red"]:
            break
        stops.append(g1)
        r1 = g1 + rd["red"]
        reds.append((g1, r1))
        for j, i in enumerate(rd["caught"]):
            a = g1 + CAUGHT_AFTER + 0.12 * j
            moves.append((a, a + BEAT, i, level[i], level[i] + 1, APEX))
            level[i] += 1
            assert level[i] < S.D, "a caught marble reached the finish"
            tc = a + BEAT
            caught.append((tc, i, level[i]))
            tb = tc + 0.34
            moves.append((tb, tb + BACK_S, i, level[i], 0, BACK_APEX))
            resets.append((tb, tb + BACK_S, i, level[i]))
            level[i] = 0
            assert tb + BACK_S < r1 - 0.1, f"round {r}: marble {i} isn't back before the green"
        t = r1
    assert winner is not None and sum(v >= S.D for v in level) == 1, level
    for j in range(5):                              # the winner jumps for joy on the finish
        a = t_win + 0.45 + 0.62 * j
        moves.append((a, a + 0.5, winner, S.D, S.D, 2.6))
    t_end = t_win + WIN_HOLD
    nf = int(t_end * FPS)
    pos = np.zeros((nf, n, 3))
    lv = [0] * n
    for i in range(n):
        mv = sorted(m for m in moves if m[2] == i)
        for f in range(nf):
            tt = f / FPS
            p = S.spot(i, 0)
            for (a, b, _, k0, k1, ap) in mv:
                if tt >= b:
                    p = S.spot(i, k1)
                elif tt >= a:
                    p = arc(S.spot(i, k0), S.spot(i, k1), (tt - a) / (b - a), b - a, ap)
                    break
                else:
                    break
            pos[f, i] = p
    vis = np.ones((nf, n), bool)
    hits.sort(key=lambda h: (h["t"], -h["level"]))
    tl = dict(fps=FPS, n_frames=nf, colors=[c for _, c in S.TEAM], names=[nm for nm, _ in S.TEAM], greens=greens, reds=reds,
              go=go, stops=stops, caught=caught, resets=resets, t_win=t_win, winner=winner, hits=hits, beats=beat,
              joy=[t_win + 0.45 + 0.62 * j + 0.5 for j in range(5)])
    os.makedirs(outdir, exist_ok=True)
    json.dump(tl, open(os.path.join(outdir, "timeline.json"), "w"))
    np.savez_compressed(os.path.join(outdir, "marbles.npz"), pos=pos.astype(np.float32), vis=vis)
    return tl, pos, vis


if __name__ == "__main__":
    tl, pos, _ = build(os.path.join(S.HERE, "build", "check"))
    print(f"{tl['n_frames']} frames ({tl['n_frames'] / FPS:.2f} s), {tl['beats']} beats; winner {tl['names'][tl['winner']]} at {tl['t_win']:.2f} s")
    for g0, g1 in tl["greens"]:
        f = min(int(g1 * FPS), tl["n_frames"] - 1)
        print(f"  green {g0:5.2f}-{g1:5.2f}: " + " ".join(f"{nm[:3]} {(S.Y_TOP + S.R - pos[f, i, 1]) / S.DY:4.1f}" for i, nm in enumerate(tl["names"])))
    for tc, i, k in tl["caught"]:
        print(f"  caught {tl['names'][i]} at {tc:.2f} s on step {k}")
