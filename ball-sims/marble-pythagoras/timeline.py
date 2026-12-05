"""Choreography of Pythagoras with marbles. First the small trays fill (3 x 3 red, 4 x 4 blue, each marble dropping
into its cell), the big tray lights up empty, then every marble hops into it: the red ones into the 3 x 3 corner by
the red tray, then the blue ones into the cells around them, until the big tray is exactly full. Last, the three
rims pulse in turn: red, blue, then gold.

build(outdir) -> (timeline dict, pos (frames, n, 3), vis (frames, n)), and writes timeline.json and marbles.npz.
"""
import json
import math
import os

import numpy as np

import scene as S

# ===================================================================== SETTINGS
FPS = S.FPS
T_DROP = 0.7                   # first marble drops in
DROP_H = 9.0                   # from this high above its cell
DROP_IV = (0.15, 0.10)         # time between drops into the red tray and into the blue tray
PAUSE = 1.0                    # trays full -> first hop (the big tray lights up)
HOP_IV0, HOP_IV1 = 0.36, 0.19  # time between hops, at the start and at the end
HOP_T0, HOP_TK = 0.46, 0.022   # hop duration: base + per unit of distance
HOP_H0, HOP_HK = 2.6, 0.20     # hop height: base + per unit of distance
HOPS_AFTER = [(0.32, 0.12), (0.09, 0.07)]     # (height, duration) of the bounces after a landing
FINALE = 4.2                   # last landing -> end
# ================================================================= END SETTINGS


def bounce(tau, hops):
    for h, d in hops:
        if tau < d:
            u = tau / d
            return 4 * h * u * (1 - u)
        tau -= d
    return 0.0


def plan():
    """Source cells, target cells and colours, in hop order."""
    a = [(i, j) for j in range(S.A) for i in range(S.A)]
    b = [(i, j) for j in range(S.B) for i in range(S.B)]
    c = S.C_
    red_t = [(i, j) for j in range(3) for i in range(c - 1, c - 4, -1)]               # the corner by the red tray
    blue_t = [(i, j) for j in range(c) for i in range(c) if not (i >= c - 3 and j < 3)]
    # nearest first: hop the marble closest to its target first, so arcs don't cross
    red_s = sorted(a, key=lambda ij: np.linalg.norm(S.cell("a", *ij) - S.cell("c", c - 2, 1)))
    blue_s = sorted(b, key=lambda ij: np.linalg.norm(S.cell("b", *ij) - S.cell("c", 0, 2)))
    red_t = sorted(red_t, key=lambda ij: np.linalg.norm(S.cell("c", *ij) - S.cell("a", 1, 1)))
    blue_t = sorted(blue_t, key=lambda ij: np.linalg.norm(S.cell("c", *ij) - S.cell("b", 1, 1)))
    return [("a", s, t, S.RED) for s, t in zip(red_s, red_t)] + [("b", s, t, S.BLUE) for s, t in zip(blue_s, blue_t)]


def build(outdir):
    hops = plan()
    n = len(hops)
    # drops into the small trays, in cell order
    drops = {}
    t = T_DROP
    for nm, iv in (("a", DROP_IV[0]), ("b", DROP_IV[1])):
        size = S.A if nm == "a" else S.B
        for j in range(size):
            for i in range(size):
                drops[(nm, i, j)] = t
                t += iv
    t_fall = math.sqrt(2 * DROP_H / S.G)
    t_full = t - DROP_IV[1] + t_fall + 0.25
    t_hop0 = t_full + PAUSE
    r = (HOP_IV1 / HOP_IV0) ** (1 / max(1, n - 2))
    marbles = []
    th = t_hop0
    for k, (nm, s, tgt, col) in enumerate(hops):
        p0 = S.cell(nm, *s)
        p1 = S.cell("c", *tgt)
        d = float(np.linalg.norm(p1 - p0))
        dur = HOP_T0 + HOP_TK * d
        marbles.append(dict(k=k, tray=nm, src=s, tgt=tgt, color=col, p0=p0, p1=p1, t_drop=drops[(nm, *s)],
                            t_hop=th, dur=dur, h=HOP_H0 + HOP_HK * d + (0.9 if k % 2 else 0.0)))
        th += HOP_IV0 * r ** k
    t_last = max(m["t_hop"] + m["dur"] for m in marbles)
    t_end = t_last + FINALE
    n_frames = int(math.ceil(t_end * FPS))
    pos = np.zeros((n_frames, n, 3))
    vis = np.zeros((n_frames, n), bool)
    for f in range(n_frames):
        t = f / FPS
        for m in marbles:
            if t < m["t_drop"]:
                continue
            vis[f, m["k"]] = True
            if t < m["t_drop"] + t_fall:
                tau = t - m["t_drop"]
                pos[f, m["k"]] = m["p0"] + np.array([0.0, DROP_H - 0.5 * S.G * tau * tau, 0.0])
            elif t < m["t_hop"]:
                pos[f, m["k"]] = m["p0"] + np.array([0.0, bounce(t - m["t_drop"] - t_fall, HOPS_AFTER), 0.0])
            elif t < m["t_hop"] + m["dur"]:
                u = (t - m["t_hop"]) / m["dur"]
                p = m["p0"] + (m["p1"] - m["p0"]) * (1 - (1 - u) ** 1.7)     # over first, then down onto its cell
                p[1] = m["p0"][1] + 4 * m["h"] * u * (1 - u)
                pos[f, m["k"]] = p
            else:
                pos[f, m["k"]] = m["p1"] + np.array([0.0, bounce(t - m["t_hop"] - m["dur"], HOPS_AFTER), 0.0])
    tl = dict(fps=FPS, n_frames=n_frames, n=n, colors=[list(m["color"]) for m in marbles],
              drops=[dict(t=m["t_drop"] + t_fall, tray=m["tray"]) for m in marbles],
              hops=[dict(t=m["t_hop"], land=m["t_hop"] + m["dur"], tray=m["tray"]) for m in marbles],
              t_full=t_full, t_hop0=t_hop0, t_last=t_last, t_end=t_end)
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
    print(f"{tl['n_frames']} frames ({tl['n_frames'] / FPS:.2f} s), {tl['n']} marbles; small trays full at "
          f"{tl['t_full']:.2f} s, first hop {tl['t_hop0']:.2f} s, last lands {tl['t_last']:.2f} s")
    bad = overlaps(pos, vis)
    print(f"{len(bad)} frames with touching marbles" + (f", first {bad[:6]}" if bad else ""))
