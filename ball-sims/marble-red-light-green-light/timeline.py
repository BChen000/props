"""Choreography of Marble Red Light, Green Light. Six marbles, one per lane. While the light is green they roll
toward the finish; when it turns red they have to stop. A marble still rolling once the others have frozen is
caught: it flashes red and rolls all the way back to its start pad. The first marble over the finish line wins.

The script is fixed (who is caught in which round), and the motion follows from it: each marble speeds up when the
light turns green, cruises at its own speed, and brakes after its own reaction time when it turns red. Caught
marbles react late, so they are visibly still rolling.
build(outdir) -> (timeline dict, pos (frames, 6, 3), vis (frames, 6)), and writes timeline.json and marbles.npz.
"""
import json
import math
import os

import numpy as np

import scene as S

FPS = S.FPS
HZ = 240
ACC = 16.0                   # speed-up on green (radii / s^2)
DEC = 30.0                   # braking on red
GRACE = 0.30                 # a marble still rolling this long after red is caught
Y = S.FELT_Y + S.R
S_FIN = S.Z_START - S.Z_FIN1 + 0.4      # distance from the start pad to the finish line (marble centre over it)
T_INTRO = 1.5                # red at the start: everyone waits
RESET_V = 34.0               # caught marbles roll back to the start at up to this speed

# rounds: green time, red time, how far each marble gets this round (radii), and who is caught. Speeds follow.
YELLOW_SLOW, RUSH = 0.30, 1.30   # episode 3: on yellow the careful marbles crawl, the rushers speed up
if S.EP3:
    # episode 3: a yellow light between green and red. Everyone slows to a crawl on yellow except the rushers, who
    # speed up to beat the red and can't stop in time. Round 2 has no yellow at all (a surprise red). Purple, who
    # always slows down, wins.
    #            PINK  BLUE  LIME  ORANGE PURPLE TEAL
    ROUNDS = [
        dict(green=1.5, yellow=1.0, red=2.3, adv=[7.0, 7.5, 7.0, 7.5, 6.5, 7.0], rush=[3], caught=[3]),
        dict(green=1.3, yellow=0.0, red=2.0, adv=[6.0, 6.5, 6.5, 7.5, 6.0, 7.0], rush=[], caught=[5]),
        dict(green=1.4, yellow=1.1, red=2.6, adv=[7.5, 7.0, 7.5, 8.5, 6.5, 6.5], rush=[0, 2], caught=[0, 2]),
        dict(green=1.5, yellow=1.0, red=3.0, adv=[6.0, 7.5, 6.0, 8.5, 7.0, 6.5], rush=[1], caught=[1]),
        dict(green=9.0, yellow=0.0, red=0.0, v=[5.6, 5.8, 5.9, 6.4, 6.2, 5.6]),
    ]
    REACT = [0.07, 0.05, 0.09, 0.06, 0.05, 0.10]
    GO_DELAY = [0.10, 0.06, 0.13, 0.08, 0.11, 0.15]
elif S.EP2:
    # episode 2: a five-lamp countdown at the start, In the Hall of the Mountain King faster every green (bpm), and
    # Pink, caught in round 1 and sent home, comes back to win
    T_INTRO = 3.0
    #            RED  ORANGE YELLOW GREEN TEAL  BLUE PURPLE PINK
    ROUNDS = [
        dict(green=1.7, red=2.3, bpm=112, adv=[8.0, 8.5, 7.5, 8.0, 7.0, 9.0, 7.5, 9.5], caught=[7]),
        dict(green=1.2, red=2.0, bpm=124, adv=[5.5, 5.0, 5.5, 5.0, 5.5, 6.0, 5.0, 7.5], caught=[]),
        dict(green=1.5, red=2.5, bpm=138, adv=[7.0, 8.5, 7.0, 7.5, 8.5, 7.5, 7.0, 9.0], caught=[1, 4]),
        dict(green=0.9, red=2.6, bpm=152, adv=[4.5, 5.0, 4.5, 4.5, 5.0, 5.5, 4.5, 6.0], caught=[5]),
        dict(green=1.6, red=2.8, bpm=168, adv=[7.0, 8.0, 9.5, 7.0, 8.0, 8.0, 7.0, 9.0], caught=[2]),
        dict(green=9.0, red=0.0, bpm=192, v=[5.5, 5.6, 5.6, 5.6, 5.6, 5.8, 5.4, 7.6]),
    ]
    REACT = [0.06, 0.05, 0.09, 0.05, 0.10, 0.08, 0.07, 0.06]
    GO_DELAY = [0.10, 0.05, 0.14, 0.08, 0.12, 0.16, 0.09, 0.11]
else:
    #            RED   BLUE  GREEN YELLOW PURPLE ORANGE
    ROUNDS = [
        dict(green=1.5, red=2.4, adv=[8.5, 10.5, 8.0, 7.5, 8.0, 7.0], caught=[1]),
        dict(green=1.1, red=1.8, adv=[6.0, 5.5, 6.0, 5.5, 5.5, 5.5], caught=[]),
        dict(green=1.6, red=2.6, adv=[9.0, 8.0, 8.0, 7.5, 9.5, 9.5], caught=[4, 5]),
        dict(green=1.3, red=2.8, adv=[9.5, 6.5, 7.0, 6.5, 6.5, 6.0], caught=[0]),
        dict(green=1.5, red=3.0, adv=[7.0, 7.0, 9.5, 7.0, 7.0, 6.5], caught=[2]),
        dict(green=9.0, red=0.0, v=[6.0, 6.6, 6.0, 6.2, 6.2, 6.0]),
    ]
    REACT = [0.06, 0.05, 0.09, 0.05, 0.10, 0.08]     # how quickly each marble stops on red
    GO_DELAY = [0.10, 0.05, 0.14, 0.08, 0.12, 0.16]
LATE = 0.42                  # reaction time of a caught marble
WIN_HOLD = 3.8               # seconds after the win


def solve_speed(adv, k):
    """Top speed that covers adv radii in a green: cruise time k (green + reaction - start delay), less what the
    speed-up loses and plus what the braking adds."""
    a = 1 / (2 * ACC) - 1 / (2 * DEC)
    return (k - math.sqrt(k * k - 4 * a * adv)) / (2 * a)


def build(outdir):
    n = len(S.TEAM)
    dt = 1.0 / HZ
    s = np.zeros(n)          # distance from the start pad
    v = np.zeros(n)
    t = 0.0
    log_s, log_t = [s.copy()], [0.0]
    greens, reds, caught, resets, go_ev, stop_ev = [], [], [], [], [], []
    yellows, slow_ev = [], []
    t_win, winner = None, None
    reds.append((0.0, T_INTRO))

    def step(target_v, accel, until, mode, extra=None):
        nonlocal t, s, v, t_win, winner
        while t < until - 1e-9:
            for i in range(n):
                tv = target_v(i, t)
                if v[i] < tv:
                    v[i] = min(tv, v[i] + accel * dt)
                else:
                    v[i] = max(tv, v[i] - DEC * dt)
            s += v * dt
            t += dt
            if extra is not None:
                extra()
            if mode == "final" and winner is None:
                over = np.nonzero(s >= S_FIN)[0]
                if len(over):
                    winner = int(over[np.argmax(s[over])])
                    t_win = t
                    return
            log_s.append(s.copy())
            log_t.append(t)

    t = T_INTRO
    for r, rd in enumerate(ROUNDS):
        g0 = t
        final = rd["red"] == 0.0
        go_ev.append(g0)
        g1 = g0 + rd["green"]
        if "v" in rd:
            speeds = rd["v"]
            react = [0.0] * n
        else:
            react = [LATE if i in rd["caught"] else REACT[i] for i in range(n)]
            speeds = [solve_speed(rd["adv"][i], rd["green"] + react[i] - GO_DELAY[i]) for i in range(n)]

        def tv_green(i, tt, g0=g0, speeds=speeds):
            return speeds[i] if tt >= g0 + GO_DELAY[i] else 0.0

        step(tv_green, ACC, g1, "final" if final else "green")
        if final:
            break
        greens.append((g0, g1))
        yl = rd.get("yellow", 0.0)
        if yl > 0:
            # yellow: the careful ones brake to a crawl after their reaction time, the rushers speed up
            rush = rd.get("rush", [])
            slow_ev.append(g1)

            def tv_yellow(i, tt, g1=g1, speeds=speeds, rush=rush):
                if i in rush:
                    return speeds[i] * RUSH
                return speeds[i] if tt < g1 + REACT[i] else speeds[i] * YELLOW_SLOW

            step(tv_yellow, ACC, g1 + yl, "yellow")
            yellows.append((g1, g1 + yl))
            speeds = [speeds[i] * (RUSH if i in rush else YELLOW_SLOW) for i in range(n)]
            g1 = g1 + yl
        stop_ev.append(g1)
        reacts = react
        r1 = g1 + rd["red"]

        def tv_red(i, tt, g1=g1, reacts=reacts, speeds=speeds):
            return speeds[i] if tt < g1 + reacts[i] else 0.0

        step(tv_red, ACC, g1 + 0.9, "red")
        moving_after = list(rd["caught"])
        for i in moving_after:
            stop_t = g1 + LATE + speeds[i] / DEC
            assert stop_t > g1 + GRACE
            tc = g1 + LATE + speeds[i] / DEC + 0.05
            caught.append((tc, i))
        # caught marbles roll back to their pads
        back = {i: (g1 + 0.95, float(s[i])) for i in moving_after}
        for i, (tb, s0) in back.items():
            dur = max(0.9, s0 / RESET_V * 1.6)
            resets.append((tb, tb + dur, i, s0))
        while t < r1 - 1e-9:
            for i, (tb, s0) in back.items():
                dur = max(0.9, s0 / RESET_V * 1.6)
                u = min(1.0, max(0.0, (t - tb) / dur))
                e = u * u * (3 - 2 * u)
                s[i] = s0 * (1 - e)
            v[:] = 0.0
            t += dt
            log_s.append(s.copy())
            log_t.append(t)
        for i, (tb, s0) in back.items():
            if not (tb + max(0.9, s0 / RESET_V * 1.6) <= r1 - 0.1): print("WARN", f"round {r}: marble {i} not back before green (from {s0:.1f}, needs red {0.95 + max(0.9, s0 / RESET_V * 1.6) + 0.1:.2f})")
        reds.append((g1, r1))

    assert winner is not None, "nobody finished"
    g_last = go_ev[-1]
    greens.append((g_last, t_win))
    # after the win: the others brake, the winner rolls on and stops before the bumper
    t_end = t_win + WIN_HOLD
    s_stop = S.Z_START - (S.Z_BUMPER + 2.4)
    while t < t_end:
        for i in range(n):
            if i == winner:
                room = s_stop - s[i]
                v[i] = max(0.0, min(v[i], math.sqrt(max(0.0, 2 * 9.0 * room))))
            else:
                v[i] = max(0.0, v[i] - DEC * 0.6 * dt)
        s += v * dt
        t += dt
        log_s.append(s.copy())
        log_t.append(t)

    log_s = np.array(log_s)
    log_t = np.array(log_t)
    n_frames = int(math.floor(t_end * FPS))
    ft = np.arange(n_frames) / FPS
    ss = np.stack([np.interp(ft, log_t, log_s[:, i]) for i in range(n)], 1)
    pos = np.zeros((n_frames, n, 3))
    for i in range(n):
        pos[:, i, 0] = S.lane_x(i)
        pos[:, i, 1] = Y
        pos[:, i, 2] = S.Z_START - ss[:, i]
    vis = np.ones((n_frames, n), bool)
    others = [i for i in range(n) if i != winner]
    assert ss[:, others].max() < S_FIN, "a loser crossed the line"
    tl = dict(fps=FPS, n_frames=n_frames, colors=[c for _, c in S.TEAM], names=[nm for nm, _ in S.TEAM],
              greens=greens, reds=reds, go=go_ev, stops=stop_ev, caught=caught, resets=resets, t_win=t_win,
              winner=winner, s_fin=S_FIN)
    if S.EP3:
        tl["yellows"] = yellows
        tl["slows"] = slow_ev
    if S.EP2:
        tl["bpm"] = [rd["bpm"] for rd in ROUNDS[:len(greens)]]
        tl["t_intro"] = T_INTRO
    os.makedirs(outdir, exist_ok=True)
    json.dump(tl, open(os.path.join(outdir, "timeline.json"), "w"))
    np.savez_compressed(os.path.join(outdir, "marbles.npz"), pos=pos.astype(np.float32), vis=vis)
    return tl, pos, vis


if __name__ == "__main__":
    tl, pos, vis = build(os.path.join(os.path.dirname(os.path.abspath(__file__)), "build", "timeline_check"))
    print(f"{tl['n_frames']} frames ({tl['n_frames'] / FPS:.2f} s); winner {tl['names'][tl['winner']]} at "
          f"{tl['t_win']:.2f} s; finish at {S_FIN:.1f}")
    for tc, i in tl["caught"]:
        f = int(tc * FPS)
        print(f"  caught {tl['names'][i]:7s} at {tc:5.2f} s, {S.Z_START - pos[f, i, 2]:5.1f} along")
    for g0, g1 in tl["greens"] + tl.get("yellows", []):
        f = min(int(g1 * FPS), tl["n_frames"] - 1)
        prog = S.Z_START - pos[f, :, 2]
        print(f"  green {g0:5.2f}-{g1:5.2f}: " + " ".join(f"{tl['names'][i][:3]} {prog[i]:4.1f}"
                                                         for i in range(len(tl['names']))))
