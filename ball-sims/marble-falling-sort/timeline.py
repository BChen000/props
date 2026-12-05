"""Choreography of the falling-marbles sort. The rack fills one row at a time: the fountain throws marbles to the
outermost columns first and works inward, left and right in turn (0, 7, 1, 6, 2, 5, 3, 4): once for the outer slots
of a row and once for the inner ones, faster and faster. Every marble in a row has the same flight time, so marbles leave the nozzle in the order
they land. A thrown marble rises, drifts over to its column while it's above the dividers, and drops straight in
with two small hops. Once the rack is full, the upper shelf glows and vanishes and the block drops onto the lower
shelf; then that one goes too and the block lands on the bottom.

build(outdir) -> (timeline dict, pos (frames, n, 3), vis (frames, n)), and writes timeline.json and marbles.npz.
"""
import json
import math
import os

import numpy as np

import scene as S

# ===================================================================== SETTINGS
FPS = S.FPS
T_FIRST = 1.0                  # first landing (s)
IV0, IV1 = 0.24, 0.085         # time between landings at the start and at the end, shrinking geometrically
APEX = 7.0                     # how high above the nozzle every throw goes
Z_FLY = 2.3                    # depth step between flight layers: a throw that would touch another flies in front
LAYERS = (0.0, Z_FLY, 2 * Z_FLY)
LEAD = 0.12                    # a thrown marble rises straight out of the mouth this long before it drifts
HOPS = [(0.42, 0.13), (0.12, 0.07)]        # (height, duration) of the hops after a marble lands
DROP_HOPS = [(0.60, 0.17), (0.18, 0.09)]   # the same for the whole block landing on a shelf or the bottom
SETTLE = 0.95                  # last landing -> the upper shelf vanishes
HOLD = 1.35                    # time on the lower shelf before it vanishes too
GLOW_LEAD = 0.45               # a shelf glows this long before it vanishes
END_HOLD = 3.4
# ================================================================= END SETTINGS

N = S.COLS * 2 * S.ROWS
_ORDER = [c for k in range(S.COLS // 2) for c in (k, S.COLS - 1 - k)]      # 0, 7, 1, 6, 2, 5, 3, 4
SWEEP = _ORDER + _ORDER


def landing_times():
    r = (IV1 / IV0) ** (1 / (N - 2))
    iv = IV0 * r ** np.arange(N - 1)
    return T_FIRST + np.concatenate([[0.0], np.cumsum(iv)])


def hop(tau, hops):
    """Height above the resting point tau seconds after first contact (a few shrinking parabolic hops)."""
    for h, d in hops:
        if tau < d:
            u = tau / d
            return 4 * h * u * (1 - u)
        tau -= d
    return 0.0


def smooth(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def throw(x_s, y_land, zf):
    """Flight of a marble from the nozzle to (x_s, y_land) in the depth layer zf: returns (duration, position at
    tau). It rises straight out of the mouth for LEAD s, drifts over to its column (and out to its layer and back)
    while it's above the dividers, then drops straight in."""
    y_n = S.NOZZLE[1]
    vy0 = math.sqrt(2 * S.G * APEX)
    t_ap = vy0 / S.G
    clear = S.DIV_TOP + 1.6                 # the marble must be over its column before it sinks to here
    t_x = t_ap + 0.85 * math.sqrt(2 * (y_n + APEX - clear) / S.G)
    dur = t_ap + math.sqrt(2 * (y_n + APEX - y_land) / S.G)

    def at(tau):
        u = min(1.0, max(0.0, (tau - LEAD) / (t_x - LEAD)))
        x = x_s * (1 - (1 - u) ** 2)
        y = y_n + vy0 * tau - 0.5 * S.G * tau * tau
        z = zf * smooth(tau / LEAD) * (1 - smooth((tau - LEAD) / (t_x - LEAD)))
        return np.array([x, max(y, y_land), z])

    return dur, at


def place_layers(marbles):
    """Gives every throw the first depth layer (0, Z_FLY, 2 * Z_FLY) where it never touches a marble thrown
    before it, checked frame by frame over its flight."""
    placed = []                             # (frames, positions) of earlier flights
    worst = 9.0
    for m in sorted(marbles, key=lambda m: m["t_launch"]):
        f0 = int(math.ceil(m["t_launch"] * FPS))
        f1 = int(math.floor(m["t_land"] * FPS)) + 1
        fr = np.arange(f0, f1)
        best = None
        for zf in LAYERS:
            dur, at = throw(m["target"][0], m["target"][1], zf)
            P = np.array([at(f / FPS - m["t_launch"]) for f in fr])
            dmin = 9.0
            for fo, Po in placed:
                common, ia, ib = np.intersect1d(fr, fo, return_indices=True)
                if len(common):
                    dmin = min(dmin, float(np.sqrt(((P[ia] - Po[ib]) ** 2).sum(-1)).min()))
            if best is None or dmin > best[0] + 1e-9:
                best = (dmin, zf, at, P)
            if dmin >= 2.06:
                break
        worst = min(worst, best[0])
        m["zf"], m["at"] = best[1], best[2]
        # a resting marble keeps its place: count it as a flight that lasts to the end
        rest = np.arange(f1, f1 + 400)
        placed.append((np.concatenate([fr, rest]), np.concatenate([best[3], np.repeat(m["target"][None], len(rest), 0)])))
    return worst


def build(outdir):
    tl_land = landing_times()
    marbles = []
    for i in range(N):
        row, j = divmod(i, 2 * S.COLS)
        k = SWEEP[j]
        outer = j < S.COLS                     # first pass: the slot away from the pillar; second: the one next to it
        side = (0 if k < S.COLS // 2 else 1) if outer else (1 if k < S.COLS // 2 else 0)
        target = S.slot_pos(k, side, row)
        dur, at = throw(target[0], target[1], 0.0)
        marbles.append(dict(i=i, col=k, side=side, row=row, t_land=float(tl_land[i]), t_launch=float(tl_land[i] - dur),
                            dur=dur, at=at, target=target))
    worst = place_layers(marbles)
    t_last = float(tl_land[-1])
    t_a = t_last + SETTLE
    drop = S.SHELF_A - S.SHELF_B
    t_fall = math.sqrt(2 * drop / S.G)
    t_b = t_a + t_fall + HOLD
    t_end = t_b + t_fall + END_HOLD
    n_frames = int(math.ceil(t_end * FPS))
    rng = np.random.default_rng(5)
    jit_slot = rng.uniform(0.8, 1.2, (S.COLS, 2))          # one hop height per stack, so a stack never squeezes
    jit = np.array([jit_slot[m["col"], m["side"]] for m in marbles])
    pos = np.zeros((n_frames, N, 3), np.float64)
    vis = np.zeros((n_frames, N), bool)
    for f in range(n_frames):
        t = f / FPS
        for m in marbles:
            i = m["i"]
            if t < m["t_launch"]:
                continue
            vis[f, i] = True
            base = m["target"].copy()
            if t < m["t_land"]:
                pos[f, i] = m["at"](t - m["t_launch"])
                continue
            y = base[1] + hop(t - m["t_land"], HOPS)
            # the drops: rigid falls of the whole block, each followed by a hop
            if t >= t_a:
                d1 = 0.5 * S.G * (t - t_a) ** 2
                if d1 < drop:
                    y = base[1] - d1
                else:
                    y = base[1] - drop + jit[i] * hop(t - t_a - t_fall, DROP_HOPS)
            if t >= t_b:
                d2 = 0.5 * S.G * (t - t_b) ** 2
                if d2 < drop:
                    y = base[1] - drop - d2
                else:
                    y = base[1] - 2 * drop + jit[i] * hop(t - t_b - t_fall, DROP_HOPS)
            pos[f, i] = (base[0], y, 0.0)
    tl = dict(fps=FPS, n_frames=n_frames, n=N, cols=S.COLS, rows=S.ROWS,
              colors=[list(S.COLORS[m["col"]]) for m in marbles],
              landings=[dict(t=m["t_land"], col=m["col"], side=m["side"], row=m["row"]) for m in marbles],
              launches=[m["t_launch"] for m in marbles], t_last=t_last, t_a=t_a, t_b=t_b, t_fall=t_fall,
              t_land_a=t_a + t_fall, t_land_b=t_b + t_fall, t_end=t_end, glow_lead=GLOW_LEAD,
              layers=[m["zf"] for m in marbles], closest_flight=worst)
    os.makedirs(outdir, exist_ok=True)
    json.dump(tl, open(os.path.join(outdir, "timeline.json"), "w"))
    np.savez_compressed(os.path.join(outdir, "marbles.npz"), pos=pos.astype(np.float32), vis=vis)
    return tl, pos, vis


def overlaps(pos, vis):
    """Frames where two visible marbles cut into each other (centres closer than 1.98 radii)."""
    bad = []
    for f in range(len(pos)):
        idx = np.nonzero(vis[f])[0]
        if len(idx) < 2:
            continue
        p = pos[f, idx]
        d = np.sqrt(((p[:, None] - p[None]) ** 2).sum(-1))
        d[np.arange(len(idx)), np.arange(len(idx))] = 9.0
        if d.min() < 1.98:
            a, b = np.unravel_index(np.argmin(d), d.shape)
            bad.append((f, int(idx[a]), int(idx[b]), float(d.min())))
    return bad


if __name__ == "__main__":
    tl, pos, vis = build(os.path.join(os.path.dirname(os.path.abspath(__file__)), "build", "timeline_check"))
    print(f"{tl['n_frames']} frames ({tl['n_frames'] / FPS:.2f} s), {tl['n']} marbles; last landing "
          f"{tl['t_last']:.2f} s, upper shelf goes at {tl['t_a']:.2f} s, lower at {tl['t_b']:.2f} s")
    la = sorted(tl["launches"])
    print(f"closest launches {min(np.diff(la)):.3f} s apart; flights {min(m['t'] - l for m, l in zip(tl['landings'], tl['launches'])):.2f}"
          f"-{max(m['t'] - l for m, l in zip(tl['landings'], tl['launches'])):.2f} s")
    bad = overlaps(pos, vis)
    print(f"{len(bad)} frames with touching marbles" + (f", first {bad[:5]}" if bad else ""))
