#!/usr/bin/env python3
"""The game: a treadmill of tiles carries holes toward eight marbles on one line. Black balls drop in volleys
(more every round) and smash holes; the marbles dodge sideways with a lookahead planner that keeps their order and
spacing. Each round one marble (VICTIMS) sees the hole aimed at it too late and falls. Writes build/sim.npz and
build/timeline.json.

  python3 sim.py              run SEED and print the rounds
  python3 sim.py --search 60  try seeds and list the ones where exactly the scripted victims fall, one per round
"""
import argparse
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import settings as S  # noqa: E402

BUILD = os.environ.get("BUILD_DIR", os.path.join(HERE, "build"))
DT = 1 / 120
NAMES = [n for n, _ in S.TEAM]
HALF_FALL = S.T / 2 - S.FALL_MARGIN
HALF_SAFE = HALF_FALL + S.SAFE_MARGIN


class Game:
    def __init__(self, seed):
        self.rng = np.random.default_rng(seed)
        self.x = np.array([S.col_x(c) for c in range(S.NCOL)], float)
        self.vx = np.zeros(S.NCOL)
        self.alive = np.ones(S.NCOL, bool)
        self.fall = {}                      # marble -> (t, k, c)
        self.holes = []                     # (k, c, t_break, aimed_at or -1)
        self.balls = []                     # dict per black ball
        self.vict = [NAMES.index(v) for v in S.VICTIMS]
        self.t_win = None
        self.s_at_win = None
        self.grid = np.arange(S.X_MIN, S.X_MAX + 1e-9, 0.05)
        cc = np.array([S.col_x(c) for c in range(S.NCOL)])
        self.center_cost = S.CENTER_PULL * np.abs(self.grid[:, None] - cc[None]).min(1)
        self.sp_idx = int(math.ceil(S.SPACING / 0.05))
        self.queue = self.schedule()
        self.log = []

    # ---------------------------------------------------------------- treadmill
    def s(self, t):
        if self.t_win is None or t <= self.t_win:
            return S.V_SCROLL * t
        u = min(t - self.t_win, 1.0)
        return self.s_at_win + S.V_SCROLL * (u - 0.5 * u * u)

    def cell_window(self, k):
        """Times while the marble line sits inside row k (with the fall margin)."""
        m = S.FALL_MARGIN
        lo = (S.Z_LINE - (k + 1) * S.T + m) / S.V_SCROLL
        hi = (S.Z_LINE - k * S.T - m) / S.V_SCROLL
        return lo, hi

    # ---------------------------------------------------------------- black balls
    def schedule(self):
        q = []
        for r, vols in enumerate(S.VOLLEYS):
            t0 = r * S.ROUND_LEN
            for vi, (dt_imp, n) in enumerate(vols):
                q.append(dict(t=t0 + dt_imp, n=n, round=r, aimed=(vi == 0), lead=self.rng.uniform(*S.LEAD)))
        return sorted(q, key=lambda e: e["t"])

    def place_volley(self, ev):
        t = ev["t"]
        n_alive = int(self.alive.sum())
        if n_alive <= 1:
            return
        victim = self.vict[ev["round"]] if ev["round"] < len(self.vict) else -1
        base_h, base_b = list(self.holes), list(self.balls)
        end = t + S.LEAD[1] + 0.15 + 2 * 0.86 * 2 + 0.6
        base_fell = set(self.trial(self.t_now, self.steps_now, end))
        best = None
        for attempt in range(S.TRIES):
            self.holes, self.balls = list(base_h), list(base_b)
            self._volley(ev, n_alive, victim)
            new_h = self.holes[len(base_h):]
            aimed = [h for h in new_h if h[3] >= 0]
            if aimed:
                # re-aim at where the victim will be when its row arrives, with the rest of the volley in play
                k = aimed[0][0]
                lo, hi = self.cell_window(k)
                keep_h = [h for h in self.holes if h[3] < 0 or h not in aimed]
                keep_b = [b for b in self.balls if not (b["aim"] >= 0 and b["k"] == k and b["round"] == ev["round"])]
                self.holes, self.balls = keep_h, keep_b
                _, xv = self.trial(self.t_now, self.steps_now, lo + 0.05, watch=(victim, lo))
                th = aimed[0][2]
                for c in self.aim_cols(xv if xv is not None else float(self.x[victim])):
                    if any(h[0] == k and h[1] == c for h in self.holes):
                        continue
                    self.holes.append((k, c, th, victim))
                    self.balls.append(dict(x=S.col_x(c), z=(k + 0.5) * S.T + S.V_SCROLL * th, t_hit=th, k=k, c=c,
                                           round=ev["round"], aim=victim))
                new_h = self.holes[len(base_h):]
            fell = set(self.trial(self.t_now, self.steps_now, end))
            want = base_fell | ({victim} if (ev["aimed"] and victim >= 0) else set())
            if fell == want:
                return
            bad = len(fell ^ want)
            if best is None or bad < best[0]:
                best = (bad, list(self.holes), list(self.balls))
        self.holes, self.balls = best[1], best[2]

    def _volley(self, ev, n_alive, victim):
        t = ev["t"]
        cap = max(1, S.NCOL - n_alive - 1)
        if ev["n"] <= cap and not ev["aimed"]:
            cap = ev["n"]
        rows = int(math.ceil(ev["n"] / cap))
        s = S.V_SCROLL * t
        lead = ev["lead"] + self.rng.uniform(-0.15, 0.15)
        zc = S.Z_LINE - S.V_SCROLL * lead
        k0 = int(round((zc - s) / S.T - 0.5))
        per = [ev["n"] // rows + (1 if j < ev["n"] % rows else 0) for j in range(rows)]
        for j, cnt in enumerate(per):
            k = k0 - 2 * j
            cols = list(range(S.NCOL))
            chosen = []
            if ev["aimed"] and j == 0 and victim >= 0 and self.alive[victim]:
                # where will the victim be when this row arrives? play it out with the rest of the volley
                lo, hi = self.cell_window(k)
                xv = float(self.x[victim])
                for c in self.aim_cols(xv):
                    chosen.append((c, victim))
                    cols.remove(c)
            self.rng.shuffle(cols)
            while len(chosen) < cnt and cols:
                chosen.append((cols.pop(), -1))
            for c, aim in chosen:
                if any(h[0] == k and h[1] == c for h in self.holes):
                    continue
                jit = self.rng.uniform(-0.05, 0.05) if (j or aim < 0) else 0.0
                th = t + jit
                z = (k + 0.5) * S.T + S.V_SCROLL * th
                self.balls.append(dict(x=S.col_x(c), z=z, t_hit=th, k=k, c=c, round=ev["round"], aim=aim))
                self.holes.append((k, c, th, aim))

    def aim_cols(self, xv):
        c = int(np.clip(np.floor((xv + S.LHW) / S.T), 0, S.NCOL - 1))
        out = [c]
        off = xv - S.col_x(c)
        if abs(off) > 1.2:
            c2 = c + (1 if off > 0 else -1)
            if 0 <= c2 < S.NCOL:
                out.append(c2)
        return out

    # ---------------------------------------------------------------- planner
    def danger(self, i, t):
        """Cost of each position: holes arriving soon are walls, later ones only a nudge."""
        d = np.zeros(len(self.grid))
        for k, c, tb, aim in self.holes:
            lo, hi = self.cell_window(k)
            lo = max(lo, tb)
            if hi < t or lo > hi:
                continue
            horizon = S.BLIND if aim == i else S.HORIZON
            if lo > t + horizon:
                continue
            if lo <= t:
                w = 5000.0
            elif lo < t + S.HARD:
                w = 1000.0 * (1 + 2 * (1 - (lo - t) / S.HARD))
            else:
                w = 6.0 * (1 - (lo - t - S.HARD) / max(1e-3, horizon - S.HARD))
            cx = S.col_x(c)
            d = np.maximum(d, w * (np.abs(self.grid - cx) < HALF_SAFE))
        return d

    def plan(self, t):
        idx = np.where(self.alive)[0]
        if len(idx) == 0:
            return {}
        order = idx[np.argsort(self.x[idx])]
        G = len(self.grid)
        costs, backs = [], []
        prev = None
        for i in order:
            vic = self.round_of(t) < len(self.vict) and i == self.vict[self.round_of(t)]
            dg = self.danger(i, t)
            c = (np.abs(self.grid - self.x[i]) + self.center_cost * (S.VICTIM_PULL if vic else 1.0) + dg
                 + self.unreachable(dg >= 1000.0, self.x[i]))
            if prev is not None:
                m = np.minimum.accumulate(prev)
                ar = np.where(prev == m, np.arange(G), 0)
                ar = np.maximum.accumulate(ar)
                sh = np.full(G, np.inf)
                bk = np.zeros(G, int)
                sh[self.sp_idx:] = m[:-self.sp_idx]
                bk[self.sp_idx:] = ar[:-self.sp_idx]
                c = c + sh
                backs.append(bk)
            costs.append(c)
            prev = c
        p = int(np.argmin(costs[-1]))
        tgt = {}
        for j in range(len(order) - 1, -1, -1):
            tgt[order[j]] = self.grid[p]
            if j > 0:
                p = backs[j - 1][p]
        return tgt

    def unreachable(self, hard, x):
        """A marble can't pass through a hole that is about to arrive: only its own stretch of safe floor counts."""
        G = len(self.grid)
        p0 = int(np.clip(round((x - self.grid[0]) / 0.05), 0, G - 1))
        ok = np.zeros(G, bool)
        if not hard[p0]:
            a = p0
            while a > 0 and not hard[a - 1]:
                a -= 1
            b = p0
            while b < G - 1 and not hard[b + 1]:
                b += 1
            ok[a:b + 1] = True
        else:
            a = p0
            while a > 0 and hard[a]:
                a -= 1
            if not hard[a]:
                b = a
                while b > 0 and not hard[b - 1]:
                    b -= 1
                ok[b:a + 1] = True
            a = p0
            while a < G - 1 and hard[a]:
                a += 1
            if not hard[a]:
                b = a
                while b < G - 1 and not hard[b + 1]:
                    b += 1
                ok[a:b + 1] = True
            ok[p0] = True
        return np.where(ok, 0.0, 5000.0)

    def round_of(self, t):
        return int(t // S.ROUND_LEN)

    # ---------------------------------------------------------------- run
    def step(self, t, steps, tgt):
        if steps % 2 == 0:
            tgt = self.plan(t)
        for i in np.where(self.alive)[0]:
            want = tgt.get(i, self.x[i])
            if self.t_win is not None and t > self.t_win + 1.05:
                want = self.home(i, t)
            vd = np.clip((want - self.x[i]) * 9.0, -S.VMAX, S.VMAX)
            self.vx[i] += np.clip(vd - self.vx[i], -S.ACC * DT, S.ACC * DT)
            self.x[i] += self.vx[i] * DT
        idx = np.where(self.alive)[0]
        if len(idx) > 1:
            o = idx[np.argsort(self.x[idx])]
            for _ in range(4):
                for a, b in zip(o[:-1], o[1:]):
                    gap = self.x[b] - self.x[a]
                    if gap < 2 * S.R:
                        push = (2 * S.R - gap) / 2
                        self.x[a] -= push
                        self.x[b] += push
                        va, vb = self.vx[a], self.vx[b]
                        self.vx[a] = self.vx[b] = 0.5 * (va + vb)
                self.x[idx] = np.clip(self.x[idx], S.X_MIN, S.X_MAX)
        s = self.s(t)
        k = int(math.floor((S.Z_LINE - s) / S.T))
        zin = S.Z_LINE - (k * S.T + s)
        if S.FALL_MARGIN <= zin <= S.T - S.FALL_MARGIN:
            open_ = [any(h[0] == k and h[1] == c and h[2] <= t for h in self.holes) for c in range(S.NCOL)]
            if any(open_):
                for i in np.where(self.alive)[0]:
                    c = int(math.floor((self.x[i] + S.LHW) / S.T))
                    if not (0 <= c < S.NCOL) or not open_[c]:
                        continue
                    a = c
                    while a > 0 and open_[a - 1]:
                        a -= 1
                    b = c
                    while b < S.NCOL - 1 and open_[b + 1]:
                        b += 1
                    x0, x1 = a * S.T - S.LHW, (b + 1) * S.T - S.LHW
                    if x0 + S.FALL_MARGIN < self.x[i] < x1 - S.FALL_MARGIN:
                        self.alive[i] = False
                        self.fall[i] = (t, k, c)
                        self.log.append((t, NAMES[i]))
        if self.t_win is None and self.alive.sum() == 1:
            self.t_win = t + 0.35
            self.s_at_win = S.V_SCROLL * self.t_win
        return tgt

    def home(self, i, t):
        """Once the treadmill has stopped: the tile nearest the middle that the winner can roll to without a hole."""
        s = self.s(t)
        k = int(math.floor((S.Z_LINE - s) / S.T))
        open_ = [any(h[0] == k and h[1] == c and h[2] <= t for h in self.holes) for c in range(S.NCOL)]
        c0 = int(np.clip(math.floor((self.x[i] + S.LHW) / S.T), 0, S.NCOL - 1))
        a = c0
        while a > 0 and not open_[a - 1]:
            a -= 1
        b = c0
        while b < S.NCOL - 1 and not open_[b + 1]:
            b += 1
        best = min(range(a, b + 1), key=lambda c: abs(S.col_x(c)))
        return S.col_x(best)

    def trial(self, t, steps, until, watch=None):
        """Plays on from here with no new volleys; returns who falls (and where marble watch[0] is at watch[1])."""
        import copy
        g = copy.deepcopy(self)
        n0 = len(g.log)
        tgt = {}
        seen = None
        while t < until:
            tgt = g.step(t, steps, tgt)
            if watch is not None and seen is None and t >= watch[1]:
                seen = float(g.x[watch[0]])
            t += DT
            steps += 1
        fell = [NAMES.index(n) for _, n in g.log[n0:]]
        return (fell, seen) if watch is not None else fell

    def run(self):
        t, steps = 0.0, 0
        end = len(S.VOLLEYS) * S.ROUND_LEN + 6
        tgt = {}
        qi = 0
        frames_x = []
        self.t_now, self.steps_now = 0.0, 0
        while t < end:
            self.t_now, self.steps_now = t, steps
            while qi < len(self.queue) and self.queue[qi]["t"] <= t + 1e-9:
                if self.t_win is None:
                    self.place_volley(self.queue[qi])
                qi += 1
            tgt = self.step(t, steps, tgt)
            frames_x.append(self.x.copy())
            t += DT
            steps += 1
        self.xs = np.array(frames_x)
        return self

    def report(self):
        out = []
        for t, n in self.log:
            out.append(f"{t:6.2f}s {n}")
        return out

    def score(self):
        """None if the story isn't the scripted one; else how close the falls land to the middle of each round."""
        if len(self.log) != len(self.vict):
            return None
        sc = 0.0
        for r, (t, n) in enumerate(self.log):
            if NAMES.index(n) != self.vict[r]:
                return None
            u = t - r * S.ROUND_LEN
            if not (2.2 <= u <= 4.2):
                return None
            sc += abs(u - 3.1)
        return sc


def save(g):
    os.makedirs(BUILD, exist_ok=True)
    tl = dict(
        fps=S.FPS, seed=S.SEED, t_win=g.t_win, s_at_win=g.s_at_win,
        winner=int(np.where(g.alive)[0][0]) if g.alive.sum() == 1 else -1,
        falls={str(i): list(v) for i, v in g.fall.items()},
        holes=[list(h) for h in g.holes],
        balls=g.balls,
        n_frames=int(round((g.t_win + S.WIN_HOLD) * S.FPS)) if g.t_win else int(30 * S.FPS),
        log=g.log,
    )
    with open(os.path.join(BUILD, "timeline.json"), "w") as f:
        json.dump(tl, f, indent=1)
    np.savez(os.path.join(BUILD, "sim.npz"), xs=g.xs, dt=DT)
    return tl


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--search", type=int, default=0)
    a = ap.parse_args()
    if a.search:
        found = []
        for seed in range(1, a.search + 1):
            g = Game(seed).run()
            sc = g.score()
            print(f"seed {seed:3d}: " + ("ok  %.2f" % sc if sc is not None else "--  " + ", ".join(g.report())[:110]),
                  flush=True)
            if sc is not None:
                found.append((sc, seed))
        print("best:", sorted(found)[:8])
    else:
        g = Game(S.SEED).run()
        print("\n".join(g.report()))
        print("score", g.score(), "win", g.t_win)
        save(g)
