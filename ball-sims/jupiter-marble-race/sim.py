"""The race: each marble's distance and lane over time, jet-stream events and finish times.

Not rigid-body physics: speeds wander smoothly, a jet stream gives a timed boost, a marble right behind another
gets a small slipstream and the back of the pack gets a little catch-up, so the race stays close. Marbles keep
out of each other by changing lanes. `python3 sim.py --search 1-300` ranks seeds by a close photo finish and
lead changes."""
import math
import sys
import numpy as np

import settings as S

DT = 1 / 240


def _wander(rng, n, t):
    """Smooth random signal per marble in [-1, 1] (sum of a few slow sines)."""
    out = np.zeros((n, len(t)))
    for k in range(4):
        f = rng.uniform(0.05, 0.35, n)[:, None]; ph = rng.uniform(0, 2 * math.pi, n)[:, None]
        out += np.sin(2 * math.pi * f * t[None] + ph) / (k + 1)
    return out / 2.08


def run(L, n, seed=S.SEED, t_max=None):
    rng = np.random.default_rng(seed)
    goal = S.LAPS * L
    t_max = t_max or goal / S.BASE_SPEED * 1.35 + 4
    t = np.arange(0, t_max, DT); nt = len(t)
    wander = _wander(rng, n, t)
    lane_w = S.TRACK_W / 2 - S.MARBLE_R - 0.03
    lane_target = _wander(rng, n, t * 0.6) * lane_w * 0.8
    zones = (np.arange(S.LAPS * S.JETS_PER_LAP) + 0.5) / S.JETS_PER_LAP * L + rng.uniform(-0.1, 0.1) * L
    s = -np.arange(n) * 0.02 - rng.permutation(n) * 2.2 * S.MARBLE_R        # grid: staggered start
    lane = np.linspace(-lane_w * 0.7, lane_w * 0.7, n)[rng.permutation(n)]
    boost_left = np.zeros(n); finish = np.full(n, np.nan)
    passed = np.zeros((n, len(zones)), bool)
    S_out = np.zeros((nt, n)); L_out = np.zeros((nt, n)); V_out = np.zeros((nt, n)); events = []
    for k in range(nt):
        lead = s.max()
        v = S.BASE_SPEED * (1 + S.SPEED_JITTER * wander[:, k])
        ramp = np.clip(np.minimum(boost_left, S.JET_TIME - boost_left) / 0.4, 0, 1)
        v *= 1 + S.JET_BOOST * ramp * (boost_left > 0)
        v *= 1 + 0.035 * np.clip(lead - s, 0, 4)                      # catch-up
        for i in range(n):                                             # slipstream
            gap = s - s[i]
            if np.any((gap > 2 * S.MARBLE_R) & (gap < 6 * S.MARBLE_R)):
                v[i] *= 1 + S.DRAFT
        done = ~np.isnan(finish)
        v[done] *= np.clip(1 - (t[k] - finish[done]) * 0.5, 0.15, 1)  # ease off after the line
        s = s + v * DT
        boost_left = np.maximum(boost_left - DT, 0)
        for i in range(n):
            for z in np.nonzero(~passed[i] & (s[i] >= zones))[0]:
                passed[i, z] = True
                if rng.random() < S.JET_CHANCE and boost_left[i] == 0 and np.isnan(finish[i]):
                    boost_left[i] = S.JET_TIME; events.append((t[k], i))
            if np.isnan(finish[i]) and s[i] >= goal:
                finish[i] = t[k] - (s[i] - goal) / v[i]
        # lanes: follow the wander, push apart from neighbours that are level
        want = lane + (lane_target[:, k] - lane) * 0.6 * DT
        for i in range(n):
            for j in range(n):
                if i != j and abs(s[i] - s[j]) < 2.4 * S.MARBLE_R:
                    d = lane[i] - lane[j]
                    if abs(d) < 2.2 * S.MARBLE_R:
                        want[i] += (1 if d >= 0 else -1) * (2.2 * S.MARBLE_R - abs(d)) * 6 * DT
        lane = np.clip(want, -lane_w, lane_w)
        S_out[k], L_out[k], V_out[k] = s, lane, v
        if np.all(done) and t[k] > np.nanmax(finish) + 3:
            nt = k + 1; break
    return dict(t=t[:nt], s=S_out[:nt], lane=L_out[:nt], v=V_out[:nt], finish=finish, events=events, L=L,
                goal=goal, zones=zones)


def order(R):
    return list(np.argsort(R["finish"]))


def score(R):
    f = np.sort(R["finish"]); gap = f[1] - f[0]
    leader = np.argmax(R["s"], axis=1)
    changes = int(np.sum(leader[1:] != leader[:-1]))
    late = int(np.sum(leader[int(len(leader) * 0.75):][1:] != leader[int(len(leader) * 0.75):][:-1]))
    return (gap < S.PHOTO_FINISH_MAX) * 3 + min(changes, 12) * 0.25 + late * 0.6 - gap, gap, changes


if __name__ == "__main__":
    import geo, faces
    tr = geo.Track(S); n = len(faces.racers())
    if "--search" in sys.argv:
        a, b = map(int, sys.argv[sys.argv.index("--search") + 1].split("-"))
        res = []
        for sd in range(a, b + 1):
            R = run(tr.L, n, sd); sc, gap, ch = score(R); res.append((sc, sd, gap, ch))
        for sc, sd, gap, ch in sorted(res, reverse=True)[:10]:
            print(f"SEED={sd:4d}  score {sc:5.2f}  winning gap {gap:.3f} s  lead changes {ch}")
    else:
        R = run(tr.L, n)
        print(f"track {tr.L:.1f} units/lap; finish times", np.round(np.sort(R['finish']), 2),
              "jet streams", len(R["events"]), "score", score(R))
