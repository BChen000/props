"""The race: each marble rolls down the ribbon under gravity and drag, with its own wandering form, random jet
streams (a push and a ticker line) and marble-on-marble bumps. The road leans toward the wall, so the pack runs
along it in single file, the way the reference Short does.

  python3 sim.py                 race SEED, print the result
  python3 sim.py --search 200    try 200 seeds, list the most exciting (close finish, many lead changes)
Writes build/race.npz: per-frame s, y, speed, orientation (3x3), leader order, jet-stream flags, finish times.
"""
import argparse
import os
import sys

import numpy as np

import settings as C
from track import Track

SUB = 8   # physics steps per video frame


def _rot(axis_angle):
    a = np.linalg.norm(axis_angle)
    if a < 1e-9:
        return np.eye(3)
    k = axis_angle / a
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K


def race(seed, n, track=None, keep=True, t_max=90.0):
    tr = track or Track()
    rng = np.random.default_rng(seed)
    hw = C.ROAD_W / 2
    dt = 1.0 / (C.FPS * SUB)
    # grid: two files along the wall
    s = np.array([12.0 - (i // 2) * 2.7 for i in range(n)])     # grid on the track, the line at 12
    y = np.array([hw - 1.15 - (i % 2) * 2.4 for i in range(n)])
    order0 = rng.permutation(n)                     # who starts where
    s, y = s[np.argsort(order0)], y[np.argsort(order0)]
    v = np.zeros(n)
    vy = np.zeros(n)
    # form: a sum of slow sines per marble
    fq = rng.uniform(0.05, 0.35, (n, 3))
    ph = rng.uniform(0, 2 * np.pi, (n, 3))
    amp = rng.uniform(0.5, 1.0, (n, 3))
    # jet streams: Poisson times per marble
    jets = []
    for i in range(n):
        t = rng.exponential(1 / C.JET_RATE) + 2.0
        while t < t_max:
            jets.append((t, i))
            t += C.JET_LEN + rng.exponential(1 / C.JET_RATE)
    jets.sort()
    m = max([sum(1 for _, i in jets if i == k) for k in range(n)] + [1])
    jt = np.full((n, m), 1e9)
    cnt = [0] * n
    for tj, i in jets:
        jt[i, cnt[i]] = tj
        cnt[i] += 1
    finish = np.full(n, np.nan)
    frames = []
    t = 0.0
    step = 0
    while True:
        jet = ((jt <= t) & (t < jt + C.JET_LEN)).any(1).astype(float)
        form = C.FORM * (amp * np.sin(2 * np.pi * fq * t + ph)).sum(1) / 1.5
        gap = s[None, :] - s[:, None]                       # gap[i, j]: how far j is ahead of i
        draft = ((gap > 1.5) & (gap < 9.0)).any(1)          # tucked in behind someone: less drag
        drag = C.DRAG * np.where(draft, 1 - C.DRAFT, 1.0)
        acc = -C.GRAV * tr.slope_at(np.maximum(s, 0)) - drag * v * np.abs(v) + form + C.JET_PUSH * jet
        done = ~np.isnan(finish)
        acc[done] = -6.0 * np.sign(v[done]) * (np.abs(v[done]) > 0.5) - 0.5 * v[done]   # brake after the line
        v = np.maximum(v + acc * dt, 0.0)
        # sideways: lean toward the wall, plus the bends' centrifugal push (outward = -k*v^2)
        k = tr.curvature(np.maximum(s, 0))
        # passing: a marble closing on one just ahead in its lane swings out toward the open road
        dyy = y[None, :] - y[:, None]
        block = ((gap > 0.5) & (gap < 4.5) & (np.abs(dyy) < 1.9) & (v[:, None] > v[None, :] - 0.3)).any(1)
        ay = C.BANK - 0.55 * k * v * v - 2.5 * vy - C.PASS * block
        vy += ay * dt
        s_old = s.copy()
        s = s + v * dt
        y = y + vy * dt
        lim_hi, lim_lo = hw - 1.0, -hw + 1.0
        hit = y > lim_hi
        y[hit], vy[hit] = lim_hi, np.minimum(vy[hit], 0) * -0.25
        hit = y < lim_lo
        y[hit], vy[hit] = lim_lo, np.maximum(vy[hit], 0) * -0.25
        # marble-on-marble: push apart, swap some speed
        for i in range(n):
            for j in range(i + 1, n):
                ds, dy = s[j] - s[i], y[j] - y[i]
                d = np.hypot(ds, dy)
                if d < 2 * C.R and d > 1e-6:
                    nx, ny = ds / d, dy / d
                    ov = 2 * C.R - d
                    s[i] -= nx * ov / 2; s[j] += nx * ov / 2
                    y[i] -= ny * ov / 2; y[j] += ny * ov / 2
                    rel = (v[j] - v[i]) * nx + (vy[j] - vy[i]) * ny
                    if rel < 0:
                        imp = -0.9 * rel
                        v[i] = max(v[i] - imp * nx / 2, 0.0); v[j] = max(v[j] + imp * nx / 2, 0.0)
                        vy[i] -= imp * ny / 2; vy[j] += imp * ny / 2
        y = np.clip(y, lim_lo, lim_hi)
        cross = np.isnan(finish) & (s_old < tr.finish) & (s >= tr.finish)
        for i in np.where(cross)[0]:
            finish[i] = t + dt * (tr.finish - s_old[i]) / max(s[i] - s_old[i], 1e-9)
        t += dt
        step += 1
        if step % SUB == 0:
            frames.append((s.copy(), y.copy(), v.copy(), vy.copy(), jet.copy()))
        if not np.isnan(finish).any() or (keep and t > np.nanmin(finish, initial=1e9) + C.AFTER_S + 1.0):
            if keep and t < np.nanmin(finish) + C.AFTER_S + 1.0:
                continue
            break
        if t > t_max:
            break
    return dict(finish=finish, frames=frames, jets=jets, track=tr)


def leaders(frames):
    return np.array([np.argsort(-f[0], kind="stable") for f in frames])


def lead_changes(res):
    fr = res["frames"]
    end = int(np.nanmin(np.where(np.isnan(res["finish"]), np.inf, res["finish"])) * C.FPS) if np.isfinite(
        np.nanmin(np.where(np.isnan(res["finish"]), np.inf, res["finish"]))) else len(fr)
    lead = [int(np.argmax(f[0])) for f in fr[int(3 * C.FPS):end]]   # until the winner crosses the line
    return sum(1 for a, b in zip(lead, lead[1:]) if a != b)


def summary(res, names=None):
    f = res["finish"]
    order = np.argsort(f)
    names = names or [f"M{i}" for i in range(len(f))]
    return "  ".join(f"{k + 1}. {names[i]} {f[i]:.2f}" for k, i in enumerate(order))


def orientations(res):
    """Rolling without slipping: integrate each marble's 3x3 orientation frame by frame."""
    tr, fr = res["track"], res["frames"]
    n = len(fr[0][0])
    _, T0, _, U0 = tr.frame(0.0)
    start = np.column_stack([-T0, np.cross(U0, -T0), U0])     # face looking back up the track, upright
    R = [start.copy() for _ in range(n)]
    out = np.zeros((len(fr), n, 3, 3))
    dt = 1.0 / C.FPS
    for k, (s, y, v, vy, _) in enumerate(fr):
        _, T, N, _ = tr.frame(np.maximum(s, 0))
        for i in range(n):
            R[i] = _rot((N[i] * v[i] - T[i] * vy[i]) / C.R * dt) @ R[i]
            out[k, i] = R[i]
    return out


def finish_times(res):
    """Finish times; a marble still short of the line when the sim stops gets an estimate from its speed."""
    f = res["finish"].copy()
    s, v = res["frames"][-1][0], res["frames"][-1][2]
    t_end = len(res["frames"]) / C.FPS
    for i in np.where(np.isnan(f))[0]:
        f[i] = t_end + (res["track"].finish - s[i]) / max(v[i], 8.0)
    return f


def save(res, path):
    res["finish"] = finish_times(res)
    fr = res["frames"]
    np.savez_compressed(path, s=np.array([f[0] for f in fr]), y=np.array([f[1] for f in fr]),
                        v=np.array([f[2] for f in fr]), rot=orientations(res),
                        jet=np.array([f[4] for f in fr]), finish=res["finish"], fps=C.FPS)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--search", type=int, default=0)
    ap.add_argument("--n", type=int, default=0, help="racers (default: number of faces)")
    a = ap.parse_args()
    if a.n:
        n = a.n
    else:
        import faces
        n = len(faces.load(64))
    tr = Track()
    if a.search:
        rows = []
        for sd in range(1, a.search + 1):
            r = race(sd, n, tr, keep=False)
            f = np.sort(r["finish"])
            rows.append((sd, f[1] - f[0], lead_changes(r), f[0]))
        rows.sort(key=lambda x: (x[1] > 0.25, -x[2], x[1]))
        print("seed  gap1-2  lead_changes  winner_time")
        for sd, gap, lc, t0 in rows[:15]:
            print(f"{sd:4d}  {gap:6.2f}  {lc:12d}  {t0:8.2f}")
        return
    r = race(C.SEED, n, tr)
    os.makedirs(C.BUILD, exist_ok=True)
    save(r, os.path.join(C.BUILD, "race.npz"))
    print(f"seed {C.SEED}: {summary(r)}  | lead changes {lead_changes(r)} | {len(r['frames'])} frames")


if __name__ == "__main__":
    sys.exit(main())
