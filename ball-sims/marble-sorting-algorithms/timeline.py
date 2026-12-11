"""The whole long-form as one timeline: 16 marbles rain into the rack, then for each algorithm a title card, a
shuffle back to the same starting order (so the runs are a fair race), the sort itself step by step, and a check
sweep up the finished rainbow. Every step takes the same time in every algorithm, so a sort that needs more steps
really does take longer.

build(outdir) -> (timeline dict, pos (frames, n, 3), vis (frames, n)); writes timeline.json and marbles.npz.
"""
import json
import math
import os
import random

import numpy as np

import scene as S
import algos

# ===================================================================== SETTINGS
FPS = S.FPS
SEED = int(os.environ.get("SEED", "3"))      # the starting order every algorithm sorts (algos.py ranks seeds 1-5)
ONLY = [k for k in os.environ.get("ONLY", "").split(",") if k]   # render just these algorithms (drafts)
T_RAIN, RAIN_GAP = 0.4, 0.11                 # marbles drop into the rack one by one
T_CARD = 3.2                                 # a title card on screen
CARD_FADE = 0.35
T_SHUFFLE = 1.9
T_CMP = 0.20                                 # one comparison: both marbles bob
T_SWAP, T_SWAP_PER = 0.30, 0.012             # a swap, longer for cups further apart
T_DOWN, T_UP, T_LOOK, T_LIFT = 0.34, 0.55, 0.16, 0.14
BOB, LIFT = 0.75, 1.5                        # how high a compared marble bobs; the pivot's lift
SWEEP_GAP, T_AFTER = 0.06, 1.3               # the check sweep up the sorted row, and the hold after it
T_OUTRO = 4.0
# ================================================================= END SETTINGS


def smooth(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


class Plan:
    def __init__(self, start):
        self.n = len(start)
        self.mot = [[] for _ in range(self.n)]       # per marble: (t0, t1, p0, p1, height, z bulge, kind)
        self.rest = {}                               # marble -> current resting position
        self.slot = list(start)                      # main cup -> marble
        self.aux = [None] * self.n
        self.lifted = set()
        self.glow = {}                               # oid -> [(t, amplitude, decay)]
        self.hold = {}                               # oid -> [(t0, t1)]
        self.snd = []                                # (t, kind, value, gain, x)
        self.t = 0.0
        self.range = None

    # ------------------------------------------------------------------ helpers
    def where(self, m):
        return self.rest[m]

    def move(self, m, p1, t0, dur, h, bz=0.0, kind="hop"):
        p0 = self.rest[m]
        self.mot[m].append((t0, t0 + dur, p0.copy(), np.array(p1, float), h, bz, kind))
        self.rest[m] = np.array(p1, float)

    def flash(self, oid, t, a=1.0, dec=0.35):
        self.glow.setdefault(oid, []).append((t, a, dec))

    def note(self, t, kind, v, gain, x):
        self.snd.append((t, kind, int(v), gain, float(x)))

    def main_p(self, k, m=None):
        p = S.main_pos(k)
        if m is not None and m in self.lifted:
            p = p + np.array([0.0, LIFT, 0.0])
        return p

    # ------------------------------------------------------------------ steps
    def rain(self):
        t = T_RAIN
        for k, m in enumerate(self.slot):
            p1 = S.main_pos(k)
            p0 = p1 + np.array([0.0, 13.0, -2.0])
            self.rest[m] = p0
            dur = math.sqrt(2 * 13.0 / S.G) * 0.9
            self.mot[m].append((t - 0.001, t, p0, p0, 0.0, 0.0, "appear"))
            self.move(m, p1, t, dur, 0.0, kind="fall")
            self.move(m, p1, t + dur, 0.22, 0.45)
            self.flash(S.OID_MAIN0 + k, t + dur, 0.8)
            self.note(t + dur, "land", m, 0.5, p1[0])
            t += RAIN_GAP
        self.t = t + 0.9

    def shuffle(self, start, flight=None, stagger=0.04):
        """Every marble flies from the sorted row to its cup in the starting order, at its own height and depth."""
        t0 = self.t
        new = list(start)
        for k, m in enumerate(new):
            src = self.slot.index(m)
            bz = (m - (self.n - 1) / 2) * 3.0               # every marble flies in its own depth lane
            h = 2.6 + 1.2 * abs(math.sin(m * 1.7)) + 1.4 * (m % 2)
            fl = T_SHUFFLE - 0.75 if flight is None else flight
            self.move(m, S.main_pos(k), t0 + stagger * m, fl, h, bz, kind="shuffle")
            self.note(t0 + stagger * m + fl, "land", m, 0.25, S.slot_x(k))
        self.snd.append((t0, "whoosh", 0, 0.5, 0.0))
        self.slot = new
        self.t = t0 + (T_SHUFFLE if flight is None else stagger * self.n + flight + 0.05)

    def op(self, o):
        t = self.t
        kind = o[0]
        if kind == "cmp":
            _, i, j = o
            for c in (i, j):
                m = self.slot[c]
                if m in self.lifted:
                    continue
                self.move(m, self.main_p(c, m), t, T_CMP, BOB)
                self.flash(S.OID_MAIN0 + c, t + 0.05, 0.75, 0.25)
                self.note(t + 0.02, "cmp", m, 0.32, S.slot_x(c))
            self.t = t + T_CMP
        elif kind == "swap":
            _, i, j = o
            a, b = self.slot[i], self.slot[j]
            d = abs(i - j)
            dur = T_SWAP + T_SWAP_PER * d
            h = 1.6 + 0.22 * d
            self.lifted.discard(a)
            self.lifted.discard(b)
            self.move(a, S.main_pos(j), t, dur, h, -1.7)
            self.move(b, S.main_pos(i), t, dur, h * 0.7, 1.7)
            self.slot[i], self.slot[j] = b, a
            for c, m in ((i, b), (j, a)):
                self.flash(S.OID_MAIN0 + c, t + dur, 1.0)
                self.note(t + dur, "swap", m, 0.5, S.slot_x(c))
            self.t = t + dur
        elif kind == "down":
            _, i, k = o
            m = self.slot[i]
            self.move(m, S.aux_pos(k), t, T_DOWN, 1.2, kind="front")
            self.slot[i], self.aux[k] = None, m
            self.flash(S.OID_AUX0 + k, t + T_DOWN, 1.0)
            self.note(t + T_DOWN, "swap", m, 0.45, S.slot_x(k))
            self.t = t + T_DOWN
        elif kind == "up":
            for k, i in o[1]:
                m = self.aux[k]
                self.move(m, S.main_pos(i), t + 0.015 * k, T_UP, 1.8)
                self.aux[k], self.slot[i] = None, m
                self.flash(S.OID_MAIN0 + i, t + 0.015 * k + T_UP, 0.9)
                self.note(t + 0.015 * k + T_UP, "land", m, 0.3, S.slot_x(i))
            self.t = t + T_UP + 0.015 * len(o[1]) + 0.1
        elif kind == "look":
            _, i = o
            m = self.slot[i]
            self.move(m, S.main_pos(i), t, T_LOOK, BOB * 0.8)
            self.flash(S.OID_MAIN0 + i, t + 0.04, 0.7, 0.2)
            self.note(t + 0.02, "cmp", m, 0.3, S.slot_x(i))
            self.t = t + T_LOOK
        elif kind == "lift":
            _, i = o
            m = self.slot[i]
            self.lifted.add(m)
            self.move(m, self.main_p(i, m), t, T_LIFT, 0.2)
            self.note(t + T_LIFT, "pivot", m, 0.35, S.slot_x(i))
            self.t = t + T_LIFT
        elif kind == "drop":
            _, i = o
            m = self.slot[i]
            self.lifted.discard(m)
            self.move(m, S.main_pos(i), t, T_LIFT, 0.0)
            self.t = t + T_LIFT * 0.6
        elif kind == "range":
            if self.range:
                lo, hi, t0 = self.range
                for c in range(lo, hi + 1):
                    self.hold.setdefault(S.OID_MAIN0 + c, []).append((t0, t))
            self.range = (o[1], o[2], t) if o[1] is not None else None
        elif kind == "done":
            self.flash(S.OID_MAIN0 + o[1], t + 0.02, 1.2, 0.9)

    def sweep(self):
        t = self.t + 0.15
        for k in range(self.n):
            m = self.slot[k]
            self.move(m, S.main_pos(k), t + SWEEP_GAP * k, 0.24, 0.9)
            self.flash(S.OID_MAIN0 + k, t + SWEEP_GAP * k, 1.3, 0.7)
            self.note(t + SWEEP_GAP * k, "sweep", m, 0.42, S.slot_x(k))
        self.snd.append((t + SWEEP_GAP * self.n + 0.1, "chord", 0, 0.5, 0.0))
        self.t = t + SWEEP_GAP * self.n + T_AFTER

    def outro(self):
        t = self.t
        for wave in range(2):
            for k in range(self.n):
                m = self.slot[k]
                self.move(m, S.main_pos(k), t + 0.05 * k + wave * 1.1, 0.4, 1.6)
                self.flash(S.OID_MAIN0 + k, t + 0.05 * k + wave * 1.1 + 0.2, 1.0, 0.6)
                self.note(t + 0.05 * k + wave * 1.1 + 0.2, "sweep", m, 0.3, S.slot_x(k))
        self.snd.append((t + 2.4, "chord", 0, 0.6, 0.0))
        self.t = t + T_OUTRO


def build_bogo(outdir, tries=7):
    """The bonus clip: Bogo Sort. The marbles start sorted, a title card, then shuffle after shuffle, each checked
    left to right until the first marble out of order (a low buzz), faster and faster, until one lands sorted."""
    rng = random.Random(SEED + 77)
    P = Plan(list(range(S.N)))
    for k, m in enumerate(P.slot):
        P.rest[m] = S.main_pos(k)
        P.mot[m].append((0.0, 0.001, S.main_pos(k), S.main_pos(k), 0.0, 0.0, "appear"))
    P.t = 0.4
    seg = dict(key="bogo", name="Bogo Sort", big_o="O(n · n!)", card0=P.t, card1=P.t + T_CARD)
    P.snd.append((P.t + 0.15, "card", 0, 0.5, 0.0))
    P.t += T_CARD
    seg["sort0"] = P.t
    for n in range(tries + 1):
        if n < tries:
            order = list(range(S.N))
            while order == sorted(order):
                rng.shuffle(order)
        else:
            order = list(range(S.N))
        P.shuffle(order, flight=max(0.75, 1.15 - 0.06 * n), stagger=max(0.012, 0.03 - 0.003 * n))
        t = P.t + 0.08
        k = 0
        while True:
            P.flash(S.OID_MAIN0 + k, t + 0.07 * k, 1.1, 0.4)
            P.note(t + 0.07 * k, "sweep", order[k], 0.35, S.slot_x(k))
            if k + 1 >= S.N or order[k + 1] < order[k]:
                break
            k += 1
        if k + 1 < S.N:
            P.move(order[k + 1], S.main_pos(k + 1), t + 0.07 * (k + 1), 0.3, 0.5)
            P.snd.append((t + 0.07 * (k + 1), "buzz", order[k + 1], 0.5, S.slot_x(k + 1)))
            P.t = t + 0.07 * (k + 1) + 0.45
        else:
            P.t = t + 0.07 * S.N
    seg["sort1"] = P.t
    seg["steps"] = tries + 1
    P.sweep()
    P.outro()
    return _finish(P, [seg], outdir)


def build_intro(outdir):
    """The opening shot, one take: the finished rainbow, a check sweep up it, then every marble flies off into the
    starting shuffle and the rack waits for Bubble Sort's card."""
    P = Plan(list(range(S.N)))
    for k, m in enumerate(P.slot):
        P.rest[m] = S.main_pos(k)
        P.mot[m].append((0.0, 0.001, S.main_pos(k), S.main_pos(k), 0.0, 0.0, "appear"))
    P.t = 0.5
    P.sweep()
    P.t = 4.0
    P.shuffle(start_order())
    P.t += 2.2
    seg = dict(key="intro", name="Intro", big_o="", card0=0.0, card1=0.0, sort0=4.0, sort1=P.t, steps=0)
    return _finish(P, [seg], outdir)


def start_order():
    a = list(range(S.N))
    random.Random(SEED).shuffle(a)
    return a


def build(outdir):
    start = start_order()
    P = Plan(start)
    P.rain()
    segs = []
    todo = [x for x in algos.ALGOS if not ONLY or x[0] in ONLY]
    for idx, (key, name, big_o, fn) in enumerate(todo):
        seg = dict(key=key, name=name, big_o=big_o, card0=P.t, card1=P.t + T_CARD)
        P.snd.append((P.t + 0.15, "card", 0, 0.5, 0.0))
        P.t += T_CARD
        if P.slot != start:
            P.shuffle(start)
        seg["sort0"] = P.t
        ops, res = fn(start)
        assert res == sorted(start)
        for o in ops:
            P.op(o)
        P.op(("range", None))
        seg["sort1"] = P.t
        seg["steps"] = sum(1 for o in ops if o[0] in ("cmp", "swap", "down", "look"))
        P.sweep()
        segs.append(seg)
    P.outro()
    return _finish(P, segs, outdir)


def _finish(P, segs, outdir):
    t_end = P.t
    n_frames = int(math.ceil(t_end * FPS))
    n = P.n
    pos = np.zeros((n_frames, n, 3), np.float32)
    vis = np.zeros((n_frames, n), bool)
    ft = np.arange(n_frames) / FPS
    for m in range(n):
        mots = P.mot[m]
        first = mots[0][0]
        rest = mots[0][2]
        j = 0
        for f, t in enumerate(ft):
            if t < first:
                continue
            while j < len(mots) and mots[j][1] <= t:
                rest = mots[j][3]
                j += 1
            vis[f, m] = True
            p = rest
            if j < len(mots) and mots[j][0] <= t:
                t0, t1, p0, p1, h, bz, kind = mots[j]
                u = (t - t0) / max(1e-6, t1 - t0)
                if kind == "fall":
                    p = p0 + (p1 - p0) * (u * u)
                else:
                    s = math.sin(math.pi * smooth(u))
                    sh = smooth((u - 0.18) / 0.64)          # sideways only once it's up and out of its cup
                    prog = np.array([sh, smooth(u), sh])
                    if kind == "shuffle":                    # out into its depth lane first, across, then back in
                        sh = smooth((u - 0.36) / 0.28)
                        prog = np.array([sh, smooth(u), sh])
                    if kind == "front":                      # out of the row toward the shelf first, then across
                        prog = np.array([smooth((u - 0.3) / 0.6), smooth(u), smooth(u / 0.45)])
                    p = p0 + (p1 - p0) * prog + np.array([0.0, h * s, bz * s])
            pos[f, m] = p
    tl = dict(fps=FPS, n_frames=n_frames, n=n, seed=SEED, start=start_order(), t_end=t_end,
              colors=[list(S.hue_srgb(v)) for v in range(n)], segments=segs,
              glow={str(k): v for k, v in P.glow.items()}, hold={str(k): v for k, v in P.hold.items()},
              sound=P.snd)
    os.makedirs(outdir, exist_ok=True)
    json.dump(tl, open(os.path.join(outdir, "timeline.json"), "w"))
    np.savez_compressed(os.path.join(outdir, "marbles.npz"), pos=pos, vis=vis)
    return tl, pos, vis


def overlaps(pos, vis, step=2):
    bad = 0
    worst = 9.0
    for f in range(0, len(pos), step):
        idx = np.nonzero(vis[f])[0]
        if len(idx) < 2:
            continue
        p = pos[f, idx]
        d = np.sqrt(((p[:, None] - p[None]) ** 2).sum(-1))
        d[np.arange(len(idx)), np.arange(len(idx))] = 9.0
        worst = min(worst, float(d.min()))
        bad += int(d.min() < 1.9)
    return bad, worst


if __name__ == "__main__" and os.environ.get("BONUS") == "intro":
    tl, pos, vis = build_intro(os.path.join(os.path.dirname(os.path.abspath(__file__)), "build", "timeline_intro"))
    print(f"intro: {tl['n_frames']} frames ({tl['t_end']:.1f} s); touching: {overlaps(pos, vis)}")
elif __name__ == "__main__" and os.environ.get("BONUS") == "bogo":
    tl, pos, vis = build_bogo(os.path.join(os.path.dirname(os.path.abspath(__file__)), "build", "timeline_bogo"))
    print(f"bogo: {tl['n_frames']} frames ({tl['t_end']:.1f} s); touching: {overlaps(pos, vis)}")
elif __name__ == "__main__":
    tl, pos, vis = build(os.path.join(os.path.dirname(os.path.abspath(__file__)), "build", "timeline_check"))
    print(f"{tl['n_frames']} frames ({tl['t_end'] / 60:.0f}:{tl['t_end'] % 60:04.1f}), start {tl['start']}")
    for s in tl["segments"]:
        m, sec = divmod(s["card0"], 60)
        print(f"  {int(m)}:{int(sec):02d}  {s['name']:22s} {s['steps']:4d} steps  {s['sort1'] - s['sort0']:5.1f} s")
    bad, worst = overlaps(pos, vis)
    print(f"sampled frames with touching marbles: {bad}, closest {worst:.2f}")
