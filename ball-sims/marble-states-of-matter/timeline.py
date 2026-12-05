"""The particle sim as a timeline for the renderer: marble positions in the world, the heater's power, the
thermometer's reading and the moments the marbles melt, boil, condense and freeze.

    python3 timeline.py      -> build/<res>/timeline.json and marbles.npz (runs sim.py's simulation)
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import scene as S
import sim

# ===================================================================== SETTINGS
FPS = S.FPS
# the heater: (t, power) keyframes, power 0..1 heats (orange), 0..-1 cools (ice blue); linear in between
HEATER = [(0.0, 0.0), (1.8, 0.0), (2.2, 0.55), (10.2, 0.55), (10.5, 1.0), (17.6, 1.0), (17.85, -1.0), (23.4, -1.0),
          (23.7, -0.55), (26.0, -0.55), (26.3, -1.0), (27.0, -1.0), (28.0, 0.0), (99.0, 0.0)]
SWITCHES = (1.8, 10.2, 17.6, 27.0)   # the heater clicks: on, turned up, over to cooling, off
T_SMOOTH = 0.35                # the thermometer follows the marbles' temperature with this lag (s)
ORDER_R = 2.33                 # neighbours closer than this count towards the crystal order
# ================================================================= END SETTINGS


def heater(t):
    return float(np.interp(t, [k[0] for k in HEATER], [k[1] for k in HEATER]))


def order(x):
    """Share of marbles with 6 close neighbours (a perfect slab of 57 scores 0.53)."""
    d = np.sqrt(((x[:, None] - x[None]) ** 2).sum(-1))
    np.fill_diagonal(d, 99)
    return float(((d < ORDER_R).sum(1) >= 6).mean())


def build(build_dir, log=print):
    os.makedirs(build_dir, exist_ok=True)
    P, Tm, ev, row = sim.simulate(verbose=False)
    nf, n = P.shape[:2]
    pos = np.zeros((nf, n, 3))
    pos[..., 0] = P[..., 0]
    pos[..., 1] = S.Y0 + P[..., 1]
    vis = np.ones((nf, n), bool)
    # the thermometer: the marbles' temperature, smoothed
    a = 1 - math.exp(-1.0 / (FPS * T_SMOOTH))
    Ts = np.zeros(nf)
    acc = Tm[0]
    for f in range(nf):
        acc += a * (Tm[f] - acc)
        Ts[f] = acc
    ordv = np.array([order(P[f]) for f in range(nf)])
    hy = np.array([P[f, :, 1].mean() for f in range(nf)])
    t = np.arange(nf) / FPS
    # the moments: melted (order gone), boiling (the mean height leaves the puddle), condensed, frozen
    melt = float(t[np.argmax(ordv < 0.05)])
    boil = float(t[np.argmax((hy > 9.0) & (t > melt))])
    hot = int(np.argmax(hy))
    cond = float(t[hot + np.argmax(hy[hot:] < 8.0)])
    i0 = int(round(cond * FPS))
    later = ordv[i0:] > 0.45
    froze = float(t[i0 + np.argmax(later)]) if later.any() else float(t[-1])
    colors = [S.COLORS[k] for k in row]
    events = [dict(t=round(float(e[0]), 4), i=int(e[1]), j=int(e[2]), v=round(float(e[3]), 2)) for e in ev
              if e[3] > 1.5]
    tl = dict(fps=FPS, n_frames=int(nf), n=int(n), colors=colors, rows=[int(k) for k in row],
              T=[round(float(v), 2) for v in Ts], T_raw=[round(float(v), 2) for v in Tm],
              order=[round(float(v), 3) for v in ordv], heater=[round(heater(f / FPS), 4) for f in range(nf)],
              melt=melt, boil=boil, condense=cond, freeze=froze, contacts=events)
    with open(os.path.join(build_dir, "timeline.json"), "w") as fh:
        json.dump(tl, fh)
    np.savez_compressed(os.path.join(build_dir, "marbles.npz"), pos=pos.astype(np.float32), vis=vis)
    d = np.sqrt(((P[:, :, None] - P[:, None]) ** 2).sum(-1))
    d[:, np.arange(n), np.arange(n)] = 99
    log(f"{nf} frames ({nf / FPS:.2f} s), {n} marbles; melted {melt:.2f} s, boiling {boil:.2f} s, "
        f"condensed {cond:.2f} s, frozen {froze:.2f} s; {len(events)} contacts; closest pair {d.min():.3f} "
        f"(touching at 2), {int((d.min(axis=(1, 2)) < 1.97).sum())} frames under 1.97")
    return tl, pos, vis


if __name__ == "__main__":
    build(os.environ.get("BUILD_DIR", os.path.join(HERE, "build", f"{S.W}x{S.H}")))
