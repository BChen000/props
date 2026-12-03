"""The edit: which camera each race frame uses, and where it sits.

Shots, as in the reference Short:
  grid    low behind the start line, big marbles in the foreground (countdown and GO)
  pack    high chase over the road side, the wall running corner to corner, the front of the pack in frame
  lead    closer chase on the leader
  side    level with a marble from the open road side, looking across at the wall
  finish  fixed past the line, the arch in frame, as the winner and the rest come home

Each shot's focus (a distance along the track) is smoothed forward and backward, so cuts are the only jumps.
"""
import numpy as np

import settings as C

# y and ty are offsets from the focus marble's lane (on the grid they are absolute)
#            back   y     h    ahead  ty    th   tilt
RIGS = {
    "grid": (8.5, 1.0, 2.3, 7.0, 4.4, 0.9, 0.15),
    "pack": (14.0, -6.5, 5.0, 6.0, 1.5, 0.6, 0.35),
    "lead": (8.5, -4.5, 3.2, 7.0, 1.2, 0.8, 0.25),
    "side": (2.5, -8.0, 2.2, 3.0, 3.0, 0.9, 0.05),
}
CYCLE = [("pack", 6.0), ("lead", 4.5), ("side", 3.0), ("pack", 5.0), ("lead", 5.0)]


def shot_list(t_win, t_end):
    shots = [(0.0, "grid")]
    t, k = 2.4, 0
    while t < t_win - 7.0:
        name, ln = CYCLE[k % len(CYCLE)]
        shots.append((t, name))
        t += ln
        k += 1
    shots.append((t_win - 7.0, "lead"))
    shots.append((t_win - 1.4, "finish"))
    return [(a, (shots[i + 1][0] if i + 1 < len(shots) else t_end + 1), n) for i, (a, n) in enumerate(shots)]


def _smooth(x, sigma):
    if len(x) < 3:
        return x
    r = int(3 * sigma)
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    k /= k.sum()
    return np.convolve(np.pad(x, r, mode="edge"), k, mode="valid")


def plan(track, race):
    """race: dict from build/race.npz. Returns per-frame (pos, target, up, s_cam, shot name)."""
    s = race["s"]
    n = len(s)
    fps = C.FPS
    t_win = float(np.min(race["finish"]))
    shots = shot_list(t_win, n / fps)
    order = np.argsort(-s, axis=1)
    lead_s = s[np.arange(n), order[:, 0]]
    third = s[np.arange(n), order[:, min(2, s.shape[1] - 1)]]
    second = s[np.arange(n), order[:, min(1, s.shape[1] - 1)]]
    yy = race["y"]
    lead_y = yy[np.arange(n), order[:, 0]]
    second_y = yy[np.arange(n), order[:, min(1, s.shape[1] - 1)]]
    hw = C.ROAD_W / 2
    out = [None] * n
    for a, b, name in shots:
        i0, i1 = int(round(a * fps)), min(int(round(b * fps)), n)
        if i1 <= i0:
            continue
        if name == "finish":
            # chase the leader in, then stop short of the line and watch the rest come home under the arch
            f = track.finish
            fs = _smooth(np.minimum(lead_s[i0:i1], f - 3.0), 0.3 * fps)
            for j, i in enumerate(range(i0, i1)):
                cs = min(fs[j] - 10.0, f - 13.0)
                pos = track.point(cs, -2.0, 3.6)
                tgt = track.point(cs + 16.0, 3.0, 2.2)
                _, _, N, U = track.frame(cs)
                out[i] = (pos, tgt, U - N * 0.2, cs, name)
            continue
        if name == "pack":
            fs = (lead_s[i0:i1] + second[i0:i1]) / 2
            fy = (lead_y[i0:i1] + second_y[i0:i1]) / 2
        elif name == "side":
            fs, fy = second[i0:i1], second_y[i0:i1]
        else:
            fs, fy = lead_s[i0:i1], lead_y[i0:i1]
        fs = _smooth(fs, 0.35 * fps)
        fy = _smooth(fy, 0.6 * fps)
        back, y, h, ahead, ty, th, tilt = RIGS[name]
        for j, i in enumerate(range(i0, i1)):
            f = max(fs[j], 0.0)
            if name == "grid":      # holds on the grid, then lets the field pull away and follows
                f = max(float(s[0].max()), float(lead_s[i]) - 6.0)
            if name == "grid":
                py, ly = y, ty
            else:
                py, ly = float(np.clip(fy[j] + y, -hw - 2.0, hw - 1.0)), fy[j] + ty
            pos = track.point(max(f - back, 0.0), py, h)
            tgt = track.point(f + ahead, ly, th)
            _, _, N, U = track.frame(max(f, 0.0))
            out[i] = (pos, tgt, U - N * tilt, f - back, name)
    return out
