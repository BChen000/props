"""Race timing from build/race.npz: running order, laps, gaps, lead changes, overtakes and other broadcast events.

Times are sim seconds (the race starts at T_GO). Race distance runs from the start grid through the finish line,
the tube and around again, so the order is right everywhere, including in the tube queue.
"""
import numpy as np

import track as T
import final_race as F

REC = 150
T_GO = 1.0
LAPS = F.LAPS
LAP_LEN = T.LENGTH + (T.LIFT_TOP - T.LIFT_BOT)
NR = 16


class Race:
    def __init__(self, path="build/race.npz"):
        z = np.load(path)
        self.z = z
        self.s = z["s"].astype(np.float64)
        self.st = z["st"]
        self.lap = z["lap"].astype(np.int64)
        self.lift = z["lift"].astype(np.float64)
        self.u = z["u"]
        self.ev = z["ev"]
        self.fin_t = z["fin_t"]
        self.nf = len(self.s)
        self.dist = self._distance()
        self.order_frames = np.argsort(-self._rank_key(), axis=1)

    def _distance(self):
        s, st, lap, lift = self.s, self.st, self.lap, self.lift
        lh = T.LIFT_TOP - T.LIFT_BOT
        x = np.where(s >= T.FINISH_S, s - T.FINISH_S, (T.LENGTH - T.FINISH_S) + lh + s)
        x = np.where(st == 3, (T.LENGTH - T.FINISH_S) + lift, x)
        # before a marble's first crossing it's on lap 0 of the race: shift so the grid sits behind the line
        D = lap * LAP_LEN + x - ((T.LENGTH - T.FINISH_S) + lh)
        return D

    def _rank_key(self):
        key = self.dist.copy()[:, :NR]
        ft = self.fin_t[:NR]
        for i in range(NR):
            if ft[i] > 0:
                fi = int(ft[i] * REC)
                key[fi:, i] = 1e7 - ft[i] * 100.0
        return key

    def fi(self, t):
        return int(np.clip(round(t * REC), 0, self.nf - 1))

    def order(self, t):
        """Marble ids from P1 to P16 at time t."""
        return list(self.order_frames[self.fi(t)])

    def leader_lap(self, t):
        """Lap shown on the tower: the lap the leader is on (1..LAPS)."""
        o = self.order(t)
        L = int(self.lap[self.fi(t), o[0]]) + 1
        return min(L, LAPS)

    def gap(self, t, i):
        """Seconds behind the leader (time since the leader was at marble i's distance)."""
        f = self.fi(t)
        o = self.order_frames[f]
        lead = o[0]
        if self.fin_t[i] > 0 and t >= self.fin_t[i]:
            return self.fin_t[i] - min(self.fin_t[j] for j in range(NR) if self.fin_t[j] > 0)
        Di = self.dist[f, i]
        Dl = self.dist[:f + 1, lead]
        k = np.searchsorted(Dl, Di)
        k = min(k, f)
        return (f - k) / REC

    def lead_changes(self):
        out = []
        prev = None
        for f in range(int(T_GO * REC), self.nf, 15):
            l = self.order_frames[f][0]
            if self.fin_t[l] > 0 and f / REC > self.fin_t[l] + 0.01 and prev is not None:
                break
            if prev is not None and l != prev:
                out.append((f / REC, int(l), int(prev)))
            prev = l
        return out

    def overtakes(self, top=6, min_hold=1.0):
        """(t, passer, passed, new_pos) for position swaps in the top places that hold for min_hold seconds."""
        out = []
        step = 15
        frames = range(int(T_GO * REC) + REC * 3, self.nf, step)
        prev = None
        for f in frames:
            o = list(self.order_frames[f])
            if prev is not None:
                for p in range(top):
                    a = o[p]
                    if prev.index(a) > p:
                        b = prev[p]
                        if o.index(b) > p:
                            hold = min(self.nf - 1, f + int(min_hold * REC))
                            o2 = list(self.order_frames[hold])
                            if o2.index(a) < o2.index(b):
                                out.append((f / REC, int(a), int(b), p + 1))
            prev = o
        # remove duplicates within 2 s for the same pair
        res = []
        for e in out:
            if not any(abs(e[0] - r[0]) < 2.0 and {e[1], e[2]} == {r[1], r[2]} for r in res):
                res.append(e)
        return res

    def lap_times(self):
        """Per marble list of lap completion times (crossings)."""
        ev = self.ev
        lp = ev[ev[:, 1] == 2]
        out = {i: [] for i in range(NR)}
        for e in lp:
            i = int(e[2])
            if i < NR:
                out[i].append((int(e[3]), e[0]))
        return out

    def fastest_laps(self):
        lt = self.lap_times()
        best = None
        events = []
        for i, lst in lt.items():
            lst = sorted(lst)
            for (a, ta), (b, tb) in zip(lst[:-1], lst[1:]):
                if b == a + 1:
                    dt = tb - ta
                    events.append((tb, i, dt, b))
        events.sort()
        rec = []
        for (t, i, dt, b) in events:
            if best is None or dt < best[1]:
                best = (i, dt)
                rec.append((t, i, dt, b))
        return rec

    def finish_order(self):
        ft = self.fin_t[:NR]
        return [int(i) for i in np.argsort(np.where(ft > 0, ft, 1e9))]


if __name__ == "__main__":
    import marbles as MB
    r = Race()
    code = lambda i: MB.TEAMS[i]["code"]
    print("lead changes:", [(round(t, 1), code(a), code(b)) for t, a, b in r.lead_changes()])
    ov = r.overtakes()
    print(len(ov), "overtakes in top 6; first 12:", [(round(t, 1), code(a), code(b), p) for t, a, b, p in ov[:12]])
    print("fastest lap progression:", [(round(t, 1), code(i), round(dt, 2), b) for t, i, dt, b in r.fastest_laps()])
    fo = r.finish_order()
    print("finish:", [code(i) for i in fo])
    for t in (30, 120, 250, 320):
        o = r.order(t)
        print(t, "lap", r.leader_lap(t), [f"{code(i)}+{r.gap(t, i):.1f}" for i in o[:6]])
