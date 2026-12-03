import numpy as np, sys, json
from multiprocessing import Pool
import track as T, sim
from analyze import race

LAPS = 16

def score(args):
    seed, rs = args
    r, kd, cr = race(seed=seed, laps=LAPS, rng_seed=rs)
    ev = r["ev"]; lp = ev[ev[:, 1] == 2]
    lead = {}
    second = {}
    times = {}
    for e in sorted(lp, key=lambda e: e[0]):
        L = int(e[3]); times.setdefault(L, []).append((e[0], int(e[2])))
    leaders = [times[L][0][1] for L in sorted(times)]
    gaps = [times[L][1][0] - times[L][0][0] if len(times[L]) > 1 else 0 for L in sorted(times)]
    changes = sum(1 for a, b in zip(leaders[:-1], leaders[1:]) if a != b)
    early_changes = sum(1 for a, b in zip(leaders[:11], leaders[1:12]) if a != b)
    final_leader = leaders[-2]
    dom = 0
    for x in reversed(leaders[:-1]):
        if x == final_leader: dom += 1
        else: break
    # position swaps in the top 5 (by race distance)
    s = r["s"]; lapn = r["lap"]
    dist = lapn * T.LENGTH + np.where(s > T.FINISH_S, s - T.LENGTH, s)
    swaps = 0
    prev = None
    for f in range(0, len(s), 15):
        o = list(np.argsort(-dist[f])[:5])
        if prev is not None:
            swaps += sum(1 for a, b in zip(o, prev) if a != b)
        prev = o
    distinct = len(set(leaders[:-1]))
    early_distinct = len(set(leaders[:10]))
    sc = (min(early_changes, 6) * 1.5 + min(early_distinct, 4) * 2 + min(dom, 6) * 1.2 + min(gaps[-2], 4.0) * 2.0
          + swaps * 0.01 - (4 if leaders[0] == final_leader else 0) - 30 * int((r['fin_t'] < 0).sum()))
    return dict(unfinished=int((r['fin_t'] < 0).sum()), seed=seed, rs=rs, leaders=leaders, changes=changes, early=early_changes, dom=dom,
                gap_last=round(gaps[-2], 2), swaps=swaps, distinct=distinct, score=round(sc, 2))

if __name__ == "__main__":
    n0, n1 = int(sys.argv[1]), int(sys.argv[2])
    jobs = [(seed, rs) for rs in range(n0, n1) for seed in (1,)]
    with Pool(2) as p:
        res = p.map(score, jobs)
    res.sort(key=lambda d: -d["score"])
    for d in res[:12]:
        print(d)
    json.dump(res, open(f"search_{n0}_{n1}.json", "w"))
