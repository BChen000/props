import numpy as np, json, sys, itertools
from multiprocessing import Pool
import track as T, sim
from analyze import race
from twist import final_lap_leader

LAPS = 16

def one(args):
    rs, f, kw, at = args
    r, kd, cr = race(seed=1, laps=LAPS, rng_seed=rs)
    lead, first = final_lap_leader(r, LAPS)
    nat = [int(i) for i in np.argsort(r["fin_t"])]
    kick = (LAPS - 1, T.SEC_START["lastchance"] + at, kw, f, lead)
    r2, _, _ = race(seed=1, laps=LAPS, rng_seed=rs, kick=kick, tend=60 + LAPS * 24 + 60)
    fin = r2["fin_t"]
    done = fin > 0
    order = [int(i) for i in np.argsort(np.where(done, fin, 1e9))]
    unfinished = [i for i in range(16) if fin[i] < 0]
    lead_pos = order.index(lead) + 1 if fin[lead] > 0 else 99
    ft = np.sort(fin[done])
    span = ft[-1] - ft[0] if len(ft) else 0
    tk = r2["ev"][r2["ev"][:, 1] == 3][0, 0]
    return dict(rs=rs, f=f, kw=kw, at=at, lead=lead, nat=nat[:4], winner=order[0], top4=order[:4], lead_pos=lead_pos,
                unfinished=unfinished, span=round(float(span), 1), t_win=round(float(ft[0] - tk), 1) if len(ft) else 0)

if __name__ == "__main__":
    cands = [int(x) for x in sys.argv[1].split(",")]
    jobs = list(itertools.product(cands, [0.3, 0.4, 0.5], [-7.0, -3.0, 3.0, 7.0], [3.0, 8.0]))
    with Pool(2) as p:
        res = p.map(one, jobs)
    good = [d for d in res if d["winner"] != d["lead"] and len(d["unfinished"]) <= 1 and d["lead_pos"] < 99]
    good.sort(key=lambda d: (d["lead_pos"] > 3, d["winner"] != d["nat"][1], not (2.0 <= d["t_win"] <= 7.0), d["span"]))
    for d in good[:25]:
        print(d)
    print(len(good), "good of", len(res))
    json.dump(res, open("twist_search.json", "w"))
