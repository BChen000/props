import numpy as np, sys
import track as T, sim

def race(seed=1, laps=16, kick=None, tend=None, order=None, rng_seed=3):
    rng = np.random.default_rng(rng_seed)
    nm = 16
    kd = sim.K_DRAG * (1 + 0.02 * rng.standard_normal(nm))
    cr = sim.C_RR * (1 + 0.04 * rng.standard_normal(nm))
    order = order if order is not None else list(range(nm))
    return sim.simulate(order, kd, cr, laps, seed=seed, t_end=tend or 60 + laps * 24, kick=kick), kd, cr

def crest_stats(r):
    s, u, st = r["s"], r["u"], r["st"]
    dip_s = T.SUMMIT_S0 + 12.0
    crest_s = T.FINISH_S
    out = []
    for m in range(s.shape[1]):
        sm = s[:, m]
        for f in range(1, len(sm)):
            if sm[f-1] < dip_s <= sm[f] and st[f, m] == 1:
                out.append(("dip", m, u[f, m]))
            if sm[f-1] < crest_s <= sm[f] and st[f, m] == 1:
                out.append(("crest", m, u[f, m]))
    dip = np.array([o[2] for o in out if o[0] == "dip"]); cr = np.array([o[2] for o in out if o[0] == "crest"])
    return dip, cr

if __name__ == "__main__":
    r, kd, cr = race(seed=int(sys.argv[1]) if len(sys.argv) > 1 else 1)
    dip, crest = crest_stats(r)
    print("dip speed pct", np.percentile(dip, [0, 5, 50, 95]).round(1), "crest", np.percentile(crest, [0, 5, 50, 95]).round(1))
    print("finish", np.round(r["fin_t"], 1))
    ev = r["ev"]
    lp = ev[ev[:, 1] == 2]
    leaders = [int(e[2]) for e in lp if True]
    # leader at each lap line
    first = {}
    for e in lp:
        first.setdefault(int(e[3]), int(e[2]))
    print("lap leaders", [first[k] for k in sorted(first)])
    # race order at each lap of leader
    hits = ev[ev[:, 1] == 0]; walls = ev[ev[:, 1] == 1]
    print("marble hits", len(hits), "wall hits", len(walls))
