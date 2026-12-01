"""The chosen race: seed/params, the twist kick and the pace marble rescue. Saves build/race.npz."""
import numpy as np, os, json
import track as T, sim

LAPS = 16
RS = 483
SEED = 1
KICK = dict(f=0.5, kw=7.0, at=3.0)
PACE = 16                       # marble index of the Pop pace marble

def params():
    rng = np.random.default_rng(RS)
    kd = sim.K_DRAG * (1 + 0.02 * rng.standard_normal(16))
    cr = sim.C_RR * (1 + 0.04 * rng.standard_normal(16))
    return np.append(kd, sim.K_DRAG * 0.99), np.append(cr, sim.C_RR)

def run(release=-1.0, tend=None, kick=True, lead=3, rec_fps=30):
    kd, cr = params()
    st0 = np.zeros(17, np.int64); st0[PACE] = 5
    rel = np.full(17, -1.0); rel[PACE] = release
    order = list(range(16))
    k = (LAPS - 1, T.SEC_START["lastchance"] + KICK["at"], KICK["kw"], KICK["f"], lead) if kick else None
    return sim.simulate(order + [-1], kd, cr, LAPS, seed=SEED, t_end=tend or 60 + LAPS * 24 + 60, kick=k,
                        st0=st0, release=rel, rec_fps=rec_fps)

if __name__ == "__main__":
    r = run()
    fin = r["fin_t"][:16]
    print("finish order", list(np.argsort(np.where(fin > 0, fin, 1e9))), "unfinished", [i for i in range(16) if fin[i] < 0])
    ev = r["ev"]; tk = ev[ev[:, 1] == 3][0, 0]
    print("kick at", round(tk, 2), "first finish", round(np.min(fin[fin > 0]), 2), "last finish", round(np.max(fin), 2))
    s = r["s"]; u = r["u"]; lo = T.SUMMIT_S0
    f0 = int(tk * 30)
    for ff in range(f0, f0 + 30 * 13, 9):
        row = []
        for m in range(16):
            if lo - 25 < s[ff, m] < T.LENGTH - 2 and r["st"][ff, m] == 1:
                row.append(f"{m:2d}:{s[ff, m] - lo:5.1f}/{u[ff, m]:5.1f}")
        print(f"t={ff / 30:6.1f} " + " ".join(row))

def last_exit_time(r, m=15):
    st, s, lap = r["st"], r["s"], r["lap"]
    for f in range(1, len(s)):
        if lap[f, m] == LAPS - 1 and st[f, m] == 1 and st[f - 1, m] == 3:
            return f / 30.0
    return None

def last_exit_all(r):
    return max(last_exit_time(r, m) or 0 for m in range(16))
