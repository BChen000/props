"""The Galton board's motion: every marble drops onto the top peg and, at each of the ROWS rows, a fair coin
decides left or right, so it hops half a bin to that side onto the next peg; after the last row it drops into its
bin and settles on the pile, two marbles to a layer. The coin flips are real (numpy, seeded), so the bins come out
binomial; the hops are exact parabolas timed by HOP_T, so nothing can tangle.

Writes the same record the renderer reads: positions at REC_HZ, which marbles are out, the event log (peg hits,
landings, knocks) and each marble's bin.

  python3 sim.py                 # the shipped seed
  python3 sim.py --search 1-200  # seeds ranked by how closely their piles follow the binomial bell
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import settings as C
import scene as S

CONTACT = C.PEG_HALF * math.sqrt(2.0) + 1.0       # marble centre above a peg's top corner when it touches it


def peg_index(r, j):
    return r * (r + 1) // 2 + j


def spawns(seed):
    t = [C.T_FIRST]
    tt = C.T_FLOOD
    while len(t) < C.N:
        t.append(tt)
        u = min(1.0, (tt - C.T_FLOOD) / C.RAMP_S)
        tt += 1.0 / (2.0 + (C.RATE - 2.0) * u)
    return np.array(t)


def flips(seed):
    rng = np.random.default_rng(seed)
    return rng.integers(0, 2, (C.N, C.ROWS))


def _hop(p0, p1, T, apex):
    """A parabola from p0 to p1 taking T seconds that rises `apex` above p0: returns (g, vx, vy)."""
    dy = p1[1] - p0[1]
    a = math.sqrt(2 * apex)
    u = (a * T + math.sqrt(a * a * T * T - 2 * T * T * dy)) / (T * T)
    g = u * u
    return g, (p1[0] - p0[0]) / T, math.sqrt(2 * g * apex)


def plan(seed):
    """Per marble, a list of (t0, t1, p0, p1, g, vx, vy) arcs, the events, and its bin."""
    st = spawns(seed)
    fl = flips(seed)
    rng = np.random.default_rng(seed + 1000)
    pile = [0] * C.BINS
    order = np.argsort(st, kind="stable")
    arcs, ev, in_bin = [[] for _ in range(C.N)], [], np.zeros(C.N, np.int64)
    land_t = np.zeros(C.N)
    for i in order:
        slow = (i == 0)
        hop_t = C.HOP_T_FIRST if slow else C.HOP_T
        t = st[i]
        j = 0
        side = 1 if fl[i, 0] else -1
        p = np.array([side * C.TOUCH_X * 0.4, S.MOUTH_Y - 0.25])
        q = np.array([side * C.TOUCH_X, S.ROW_Y[0] + CONTACT])
        dt = math.sqrt(2 * (p[1] - q[1]) / C.DROP_G)
        arcs[i].append((t, t + dt, p, q, C.DROP_G, (q[0] - p[0]) / dt, 0.0))
        t += dt
        ev.append((t, 0, peg_index(0, 0), i, 14.0, q[0]))
        for r in range(C.ROWS):
            right = fl[i, r]
            px = (j - r / 2) * C.DX
            if r + 1 < C.ROWS:
                j2 = j + right
                nside = 1 if fl[i, r + 1] else -1
                nx = (j2 - (r + 1) / 2) * C.DX + nside * C.TOUCH_X
                p1 = np.array([nx, S.ROW_Y[r + 1] + CONTACT])
                g, vx, vy = _hop(q, p1, hop_t, C.HOP_APEX)
                arcs[i].append((t, t + hop_t, q, p1, g, vx, vy))
                t += hop_t
                ev.append((t, 0, peg_index(r + 1, j2), i, 10.0 + rng.uniform(0, 4), p1[0]))
                q, j = p1, j2
            else:
                b = j + right
                k = pile[b]
                pile[b] += 1
                bx = S.BIN_X[b] + (-1 if k % 2 == 0 else 1) * C.SLOT_DX + rng.uniform(-0.07, 0.07)
                by = C.BIN_FLOOR_Y + 1.0 + (k // 2) * C.LAYER_DY + (0.35 if k % 2 else 0.0)
                p1 = np.array([bx, by])
                T = hop_t * math.sqrt(max(1.0, (q[1] - by) / C.DY))
                g, vx, vy = _hop(q, p1, T, C.HOP_APEX * 0.6)
                arcs[i].append((t, t + T, q, p1, g, vx, vy))
                t += T
                ev.append((t, 1, b, i, 18.0, bx))
                for n, hb in enumerate(C.SETTLE_BOUNCES):
                    T2 = 2 * math.sqrt(2 * hb / C.DROP_G)
                    arcs[i].append((t, t + T2, p1, p1, C.DROP_G, 0.0, math.sqrt(2 * C.DROP_G * hb)))
                    t += T2
                    ev.append((t, 2, 1 if k > 1 else 0, i, 6.0 / (n + 1), bx))
                in_bin[i] = b
                land_t[i] = t
    ev.sort(key=lambda e: e[0])
    return st, arcs, np.array(ev, np.float64), in_bin, land_t


def run(seed=None, save=True):
    seed = C.SEED if seed is None else seed
    st, arcs, ev, in_bin, land_t = plan(seed)
    t_end = float(land_t.max()) + 1.0
    nrec = int(t_end * C.REC_HZ) + 1
    rec = np.zeros((nrec, C.N, 2), np.float32)
    act = np.zeros((nrec, C.N), np.int8)
    tt = np.arange(nrec) / C.REC_HZ
    for i in range(C.N):
        last = arcs[i][-1][3]
        for (t0, t1, p0, p1, g, vx, vy) in arcs[i]:
            m = (tt >= t0) & (tt < t1)
            d = tt[m] - t0
            rec[m, i, 0] = p0[0] + vx * d
            rec[m, i, 1] = p0[1] + vy * d - 0.5 * g * d * d
        m = tt >= arcs[i][-1][1]
        rec[m, i] = last
        act[tt >= st[i], i] = 1
    counts = np.bincount(in_bin, minlength=C.BINS)
    if save:
        os.makedirs(C.BUILD, exist_ok=True)
        np.savez_compressed(sim_path(seed), rec=rec, act=act, ev=ev, in_bin=in_bin, t_end=t_end, rec_hz=C.REC_HZ,
                            spawn_t=st)
    return rec, act, ev, in_bin, t_end, counts


def sim_path(seed=None):
    return os.path.join(C.BUILD, "galton_seed%d.npz" % (C.SEED if seed is None else seed))


def bell_error(counts):
    """How far the piles are from the binomial bell for this many marbles (sum of |count - expected|)."""
    n = C.ROWS
    exp = np.array([math.comb(n, k) for k in range(n + 1)], float) / 2 ** n * counts.sum()
    return float(np.abs(counts - exp).sum())


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--search":
        a, _, b = sys.argv[2].partition("-")
        rows = []
        for seed in range(int(a), int(b or a) + 1):
            fl = flips(seed)
            bins = fl.sum(1)
            counts = np.bincount(bins, minlength=C.BINS)
            rows.append((bell_error(counts), seed, counts.tolist(), int(bins[0])))
        rows.sort()
        print("  seed  error  counts                            first marble's bin")
        for e, s, c, f in rows[:15]:
            print("  %4d  %5.1f  %-32s  %d" % (s, e, c, f + 1))
    else:
        rec, act, ev, in_bin, t_end, counts = run()
        print("seed", C.SEED, "counts", counts.tolist(), "error %.1f" % bell_error(counts), "ends %.2f s" % t_end,
              "events", len(ev))
