"""Choreography of Marble Musical Chairs. While the music plays the marbles circle the felt ring; when it stops,
each one dashes for a lit cup, the one left without a cup bounces off a taken cup and rolls out through the gap to
the bench, a cup goes dark, and the rest climb out for the next round. Six marbles, five rounds, one winner.
build(outdir) writes timeline.json and marbles.npz (pos, vis).
"""
import itertools
import json
import math
import os

import numpy as np

import scene as S

TEAM = [("RED", (243, 48, 39)), ("BLUE", (48, 115, 249)), ("GREEN", (56, 221, 69)), ("YELLOW", (253, 221, 39)),
        ("PURPLE", (149, 48, 237)), ("ORANGE", (249, 134, 25))]
PLAY_S = [3.1, 2.4, 2.8, 2.2, 2.6]
OMEGA = 0.95
Y_TRACK = S.TABLE_Y + 0.05 + S.R
Y_SEAT = S.TABLE_Y + S.CUP_FLOOR + S.R
Y_BENCH = S.BENCH_Y + 0.05 + S.R
V_DASH, V_OUT = 15.0, 15.0
START = 0.6
REMOVE = [2, 4, 0, 3]          # which cup goes dark after rounds 1-4 (the last one, cup 1, stays lit)
SEED = 4


def wrap(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


def track_pt(th):
    return np.array([S.TRACK_R * math.cos(th), Y_TRACK, S.TRACK_R * math.sin(th)])


def seat_pt(k):
    p = S.cup_pos(k)
    return np.array([p[0], Y_SEAT, p[2]])


def bezier(p0, p1, p2, p3, u):
    a = (1 - u) ** 3
    b = 3 * (1 - u) ** 2 * u
    c = 3 * (1 - u) * u * u
    d = u ** 3
    return a * p0 + b * p1 + c * p2 + d * p3


def hop_y(u, y0, y1, peak):
    if u < 0.62:
        return y0
    v = (u - 0.62) / 0.38
    return y0 + (y1 - y0) * v + 4 * (peak - max(y0, y1) * 0 - (y0 + (y1 - y0) * 0.5)) * v * (1 - v)


class Path:
    """A list of (t0, t1, fn(u) -> position) segments for one marble."""

    def __init__(self):
        self.segs = []

    def add(self, t0, t1, fn):
        self.segs.append((t0, t1, fn))

    def at(self, t):
        for t0, t1, fn in reversed(self.segs):
            if t0 <= t <= t1:
                return fn((t - t0) / max(t1 - t0, 1e-9))
        if t < self.segs[0][0]:
            return self.segs[0][2](0.0)
        return self.segs[-1][2](1.0)


def polyline(points, t0, speed):
    pts = [np.asarray(p, float) for p in points]
    lens = [np.linalg.norm(b - a) for a, b in zip(pts[:-1], pts[1:])]
    total = sum(lens)
    dur = total / speed

    def fn(u):
        d = u * total
        for (a, b), L in zip(zip(pts[:-1], pts[1:]), lens):
            if d <= L or L == lens[-1]:
                return a + (b - a) * min(1.0, d / max(L, 1e-9))
            d -= L
        return pts[-1]
    return t0, t0 + dur, fn


def build(outdir):
    rng = np.random.default_rng(SEED)
    n = len(TEAM)
    paths = [Path() for _ in range(n)]
    alive = list(range(n))
    lit = list(range(S.N_CUPS))
    t = START
    cup_hold = {k: [[0.0, None]] for k in range(S.N_CUPS)}
    events = dict(stops=[], lands=[], bounces=[], outs=[], removes=[], plays=[], benches=[])
    base = math.radians(90.0)
    seated = {}
    bench_n = 0
    for rnd in range(len(PLAY_S)):
        # positions at the start of the round: on the ring, evenly spaced
        m = len(alive)
        starts = {}
        for j, i in enumerate(alive):
            starts[i] = base + 2 * math.pi * j / m if rnd == 0 else S.cup_angle(seated[i])
        if rnd > 0:
            for i in alive:
                k = seated[i]
                p0 = seat_pt(k)
                th = starts[i]
                p3 = track_pt(th)
                out = np.array([math.cos(th), 0, math.sin(th)])
                f = (lambda p0=p0, p3=p3: lambda u: np.array([p0[0] + (p3[0] - p0[0]) * (u * u * (3 - 2 * u)),
                                                              p0[1] + (p3[1] - p0[1]) * u + 3.2 * u * (1 - u) * (u < 0.6),
                                                              p0[2] + (p3[2] - p0[2]) * (u * u * (3 - 2 * u))]))()
                paths[i].add(t, t + 0.8, f)
            t += 0.8
        t_play = t
        T = PLAY_S[rnd]
        events["plays"].append((t_play, t_play + T))

        def circ(i, t_play=t_play, th0=None):
            th0 = starts[i]

            def fn(u, T=T, th0=th0):
                tt = u * T
                ang = th0 + OMEGA * (tt - 0.25 * (1 - math.exp(-tt / 0.25)))
                return track_pt(ang)
            return fn
        for i in alive:
            paths[i].add(t_play, t_play + T, circ(i))
        t_stop = t_play + T
        events["stops"].append(t_stop)
        ang = {i: starts[i] + OMEGA * (T - 0.25 * (1 - math.exp(-T / 0.25))) for i in alive}
        # who gets which cup: the cheapest matching of marbles to lit cups, with a little luck
        best = None
        for out_i in alive:
            rest = [i for i in alive if i != out_i]
            for perm in itertools.permutations(lit, len(rest)):
                cost = sum(abs(wrap(S.cup_angle(k) - ang[i])) for i, k in zip(rest, perm))
                cost += rng.uniform(0, 0.25)
                if best is None or cost < best[0]:
                    best = (cost, out_i, dict(zip(rest, perm)))
        _, out_i, assign = best
        arrive = {}
        for i, k in assign.items():
            p0 = track_pt(ang[i])
            tang = np.array([-math.sin(ang[i]), 0, math.cos(ang[i])])
            p3 = seat_pt(k)
            rad = np.array([math.cos(S.cup_angle(k)), 0, math.sin(S.cup_angle(k))])
            p1 = p0 + tang * 3.0
            p2 = p3 + rad * 3.6
            L = np.linalg.norm(p3 - p0) + 2.0
            dur = 0.45 + L / V_DASH

            def fn(u, p0=p0, p1=p1, p2=p2, p3=p3):
                q = bezier(p0, p1, p2, p3, u)
                y = Y_TRACK if u < 0.6 else Y_TRACK + (p3[1] - Y_TRACK) * ((u - 0.6) / 0.4) + 6.4 * ((u - 0.6) / 0.4) * (1 - (u - 0.6) / 0.4)
                return np.array([q[0], y, q[2]])
            paths[i].add(t_stop, t_stop + dur, fn)
            paths[i].add(t_stop + dur, t_stop + dur + 20.0, lambda u, p3=p3: p3)
            arrive[i] = t_stop + dur
            seated[i] = k
            events["lands"].append((t_stop + dur, k, i))
        # the one left out goes for the nearest cup, finds it taken, bounces off and rolls to the bench
        k_t = min(lit, key=lambda k: abs(wrap(S.cup_angle(k) - ang[out_i])))
        owner = [i for i, k in assign.items() if k == k_t][0]
        phi = S.cup_angle(k_t)
        a_out = ang[out_i]
        dphi = wrap(phi - a_out)
        rad = np.array([math.cos(phi), 0, math.sin(phi)])
        p_ring = track_pt(a_out + dphi)
        p3 = seat_pt(k_t) + rad * 3.05
        p3[1] = Y_TRACK
        t_ring = max(0.25, abs(dphi) * S.TRACK_R / V_DASH)
        t_in = 0.22
        t_hit = max(arrive[owner] + 0.18, t_stop + t_ring + t_in)
        t_ring = t_hit - t_in - t_stop
        paths[out_i].add(t_stop, t_stop + t_ring,
                         lambda u, a=a_out, d=dphi: track_pt(a + d * (u * u * (3 - 2 * u))))
        paths[out_i].add(t_stop + t_ring, t_hit, lambda u, a=p_ring, b=p3: a + (b - a) * u)
        events["bounces"].append((t_hit, out_i))
        pb = p3 + rad * 2.0
        paths[out_i].add(t_hit, t_hit + 0.32, lambda u, a=p3, b=pb: a + (b - a) * (1 - (1 - u) ** 2) +
                         np.array([0, 1.1 * 4 * u * (1 - u), 0]))
        # out along the ring to the front gap, down the ramp, along the bench
        th_b = math.atan2(pb[2], pb[0])
        d = wrap(math.radians(90) - th_b)
        steps = max(2, int(abs(d) / 0.15))
        ring = [track_pt(th_b + d * s / steps) for s in range(steps + 1)]
        slot_x = [-10.0, 10.0, -6.4, 6.4, -2.8][bench_n]
        bench_n += 1
        zb = (S.BENCH_Z0 + S.BENCH_Z1) / 2
        pts = [pb] + ring + [np.array([0.0, Y_TRACK, S.RIM_R1 + 0.6]), np.array([0.0, Y_BENCH + 0.3, S.BENCH_Z0 + 0.4]),
                             np.array([0.0, Y_BENCH, zb]), np.array([slot_x, Y_BENCH, zb])]
        a0, a1, fn = polyline(pts, t_hit + 0.32, V_OUT)
        paths[out_i].add(a0, a1, fn)
        paths[out_i].add(a1, a1 + 60.0, lambda u, p=pts[-1]: p)
        events["outs"].append((a0 + (a1 - a0) * 0.6, out_i))
        events["benches"].append((a1, out_i, slot_x))
        alive = [i for i in alive if i != out_i]
        t = max(a0 + (a1 - a0) * 0.55, max(arrive.values()) + 0.4)
        if rnd < len(PLAY_S) - 1:
            k_rm = REMOVE[rnd]
            lit = [k for k in lit if k != k_rm]
            cup_hold[k_rm][-1][1] = t
            events["removes"].append((t, k_rm))
            t += 0.35
    t_win = max(arrive.values()) + 0.3
    winner = alive[0]
    t_end = max(t_win + 3.2, events["benches"][-1][0] + 1.0)
    for k in cup_hold:
        if cup_hold[k][-1][1] is None:
            cup_hold[k][-1][1] = t_end
    nf = int(math.ceil(t_end * S.FPS))
    pos = np.zeros((nf, n, 3), np.float32)
    vis = np.ones((nf, n), bool)
    for f in range(nf):
        tt = f / S.FPS
        for i in range(n):
            pos[f, i] = paths[i].at(tt)
    tl = dict(fps=S.FPS, n_frames=nf, t_win=t_win, winner=winner, colors=[list(c) for _, c in TEAM],
              names=[nm for nm, _ in TEAM], cup_hold={str(k): v for k, v in cup_hold.items()}, **events)
    os.makedirs(outdir, exist_ok=True)
    json.dump(tl, open(os.path.join(outdir, "timeline.json"), "w"))
    np.savez_compressed(os.path.join(outdir, "marbles.npz"), pos=pos, vis=vis)
    return tl, pos, vis


if __name__ == "__main__":
    tl, pos, vis = build(os.path.join(os.path.dirname(os.path.abspath(__file__)), "build", "tl_test"))
    print(tl["n_frames"], "frames", tl["n_frames"] / S.FPS, "s; winner", tl["names"][tl["winner"]], "at", round(tl["t_win"], 2))
    print("outs", [(round(t, 2), tl["names"][i]) for t, i in tl["outs"]])
    print("plays", [(round(a, 2), round(b, 2)) for a, b in tl["plays"]])
