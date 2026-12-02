import numpy as np, sys
import track as T, sim
from analyze import race, crest_stats

def final_lap_leader(r, laps):
    ev = r["ev"]; lp = ev[ev[:, 1] == 2]
    first = [e for e in lp if int(e[3]) == laps - 1]
    first.sort(key=lambda e: e[0])
    return int(first[0][2]), first

def run_twist(seed, rng_seed, laps=16, f=0.5, kw=8.0, at=8.0, verbose=True):
    r, kd, cr = race(seed=seed, laps=laps, rng_seed=rng_seed)
    lead, first = final_lap_leader(r, laps)
    gap = first[1][0] - first[0][0]
    kick = (laps - 1, T.SEC_START["lastchance"] + at, kw, f, lead)
    r2, _, _ = race(seed=seed, laps=laps, rng_seed=rng_seed, kick=kick, tend=30 + laps * 22 + 40)
    fin = r2["fin_t"]
    order = np.argsort(np.where(fin < 0, 1e9, fin))
    if verbose:
        print("leader", lead, "gap at last lap line", round(gap, 2))
        print("natural order", list(np.argsort(r["fin_t"])))
        print("twist order  ", list(order), "unfinished", [i for i in range(16) if fin[i] < 0])
        print("finish times", np.round(np.sort(fin[fin > 0]) - fin[fin > 0].min(), 2))
    return r, r2, lead, gap

if __name__ == "__main__":
    run_twist(int(sys.argv[1]), int(sys.argv[2]), f=float(sys.argv[3]) if len(sys.argv) > 3 else 0.5)
