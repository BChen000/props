"""Choreography for any staircase design: when each marble enters, its hops (one tile per beat, along whatever path
the design lays its tiles on), and the catcher at the bottom.

On the stairs the motion is exact: a parabola per beat between the design's landing points, so every landing is on
the beat; the horizontal motion is a straight line between landing points. Before tile 0 the design's feeder()
places the marble (a chute, then a fall onto tile 0). After the last tile the marble hops toward exit_land()
(nudged a little per marble so they spread) and is handed to a small rigid-body sim of the catcher (dt 1/1200 s):
floor, walls (a ring around a pole, or a box), marble-marble collisions and rolling friction. The sim logs impacts,
which become clack sounds.

build(D, song, outdir) writes outdir/timeline.json (hits, impacts, downbeats, flashes, finale) and
outdir/marbles.npz (pos, vis).
"""
import json
import math
import os

import numpy as np

# ===================================================================== SETTINGS (shipped values)
T0_BEATS = 2            # first marble lands on tile 0 after 2 beats
TAIL_BEATS = 6.0        # video keeps running this long after the finale chord
HANDOFF = 0.80          # a marble leaves the kinematic path 0.8 beat after its last tile hit
E_FLOOR, E_WALL, E_BALL = 0.30, 0.45, 0.62
A_ROLL = 2.4            # rolling deceleration on the catcher floor
SIM_DT = 1.0 / 1200.0
EXIT_JITTER = 1.6       # max sideways nudge of the last hop, so marbles spread out in the catcher
SEED = 11
# ================================================================= END SETTINGS


def entries(offsets, T):
    """(round, entry beat) per marble: rounds follow each other with no gap (round r+1's first marble lands on
    tile 0 one beat after round r's last marble left the last tile)."""
    out = []
    b = 0
    for r, offs in enumerate(offsets):
        for o in offs:
            out.append((r, b + o))
        b = b + offs[-1] + T
    return out


def beats_needed(song, T):
    return sum(offs[-1] + T for offs in song["offsets"])


def beat_time(D, b):
    return (T0_BEATS + b) * D.TAU


def lateral(D, ent):
    """Marbles that enter on the same beat ride side by side in a row: each gets an offset along the design's LAT
    direction, LAT_STEP apart, centred on the path (designs without LAT: no offset, one marble per beat)."""
    out = [np.zeros(3) for _ in ent]
    lat = getattr(D, "LAT", None)
    if lat is None:
        return out
    rows = {}
    for m, (_, b) in enumerate(ent):
        rows.setdefault(b, []).append(m)
    for ms in rows.values():
        n = len(ms)
        for j, m in enumerate(ms):
            out[m] = np.asarray(lat, float) * ((j - (n - 1) / 2) * D.LAT_STEP)
    return out


class Kin:
    def __init__(self, D, ent, jit, lat=None):
        self.D, self.ent, self.jit = D, ent, jit
        self.lat = lat if lat is not None else [np.zeros(3) for _ in ent]

    def __call__(self, m, t):
        p, v = self._path(m, t)
        return p + self.lat[m], v

    def _path(self, m, t):
        D = self.D
        t0 = beat_time(D, self.ent[m][1])
        if t < t0:
            p, v = D.feeder(t0 - t)
            return np.asarray(p, float), np.asarray(v, float)
        k = min(int((t - t0) // D.TAU), D.T - 1)
        dt = t - (t0 + k * D.TAU)
        a = D.land(k)
        b = D.land(k + 1) if k + 1 < D.T else D.exit_land() + self.jit[m]
        # a hop takes one beat; the last one may take longer (EXIT_BEATS), for a long drop into the catcher
        dur = D.TAU * (getattr(D, "EXIT_BEATS", 1.0) if k + 1 == D.T else 1.0)
        vy = (b[1] - a[1] + 0.5 * D.G * dur ** 2) / dur
        s = dt / dur
        p = np.array([a[0] + (b[0] - a[0]) * s, a[1] + vy * dt - 0.5 * D.G * dt * dt, a[2] + (b[2] - a[2]) * s])
        v = np.array([(b[0] - a[0]) / dur, vy - D.G * dt, (b[2] - a[2]) / dur])
        return p, v


def simulate(D, ent, n_frames, kin):
    nm = len(ent)
    R = D.R
    C = D.CATCHER
    fy = C["floor"] + R
    G = D.G
    handoff = np.array([beat_time(D, b + D.T - 1) + HANDOFF * getattr(D, "EXIT_BEATS", 1.0) * D.TAU for (_, b) in ent])
    pos = np.zeros((nm, 3))
    vel = np.zeros((nm, 3))
    active = np.zeros(nm, bool)
    frames = np.zeros((n_frames, nm, 3), np.float32)
    vis = np.zeros((n_frames, nm), bool)
    impacts = []
    last_imp = {}

    def imp(t, kind, spd, p, key):
        if spd < 1.2:
            return
        if key in last_imp and t - last_imp[key] < 0.06:
            return
        last_imp[key] = t
        impacts.append(dict(t=round(t, 5), kind=kind, speed=round(float(spd), 3), x=round(float(p[0]), 3),
                            y=round(float(p[1]), 3), z=round(float(p[2]), 3)))

    def walls(P, V, t, ids):
        low = P[:, 1] < C["top"] + 0.9 * R
        if C["kind"] == "ring":
            cx, cz = C["centre"]
            dx, dz = P[:, 0] - cx, P[:, 2] - cz
            r = np.maximum(np.hypot(dx, dz), 1e-9)
            nx, nz = dx / r, dz / r
            for i in np.where(low & (r > C["r_out"] - R))[0]:
                P[i, 0], P[i, 2] = cx + nx[i] * (C["r_out"] - R), cz + nz[i] * (C["r_out"] - R)
                vn = V[i, 0] * nx[i] + V[i, 2] * nz[i]
                if vn > 0:
                    imp(t, "wall", vn, P[i], ("w", ids[i]))
                    V[i, 0] -= (1 + E_WALL) * vn * nx[i]
                    V[i, 2] -= (1 + E_WALL) * vn * nz[i]
            for i in (np.where(r < C["r_in"] + R)[0] if C["r_in"] > 0 else []):
                P[i, 0], P[i, 2] = cx + nx[i] * (C["r_in"] + R), cz + nz[i] * (C["r_in"] + R)
                vn = V[i, 0] * nx[i] + V[i, 2] * nz[i]
                if vn < 0:
                    imp(t, "wall", -vn, P[i], ("p", ids[i]))
                    V[i, 0] -= (1 + E_WALL) * vn * nx[i]
                    V[i, 2] -= (1 + E_WALL) * vn * nz[i]
        else:
            (x0, x1), (z0, z1) = C["x"], C["z"]
            for ax, lo_, hi_ in ((0, x0, x1), (2, z0, z1)):
                for i in np.where(low & (P[:, ax] < lo_ + R))[0]:
                    P[i, ax] = lo_ + R
                    if V[i, ax] < 0:
                        imp(t, "wall", -V[i, ax], P[i], ("w", ids[i], ax))
                        V[i, ax] = -E_WALL * V[i, ax]
                for i in np.where(low & (P[:, ax] > hi_ - R))[0]:
                    P[i, ax] = hi_ - R
                    if V[i, ax] > 0:
                        imp(t, "wall", V[i, ax], P[i], ("w", ids[i], ax))
                        V[i, ax] = -E_WALL * V[i, ax]

    t = 0.0
    for f in range(n_frames):
        tf = f / D.FPS
        while t < tf - 1e-9:
            t += SIM_DT
            for m in np.where(~active & (handoff <= t))[0]:
                pos[m], vel[m] = kin(m, t)
                active[m] = True
            idx = np.where(active)[0]
            if len(idx) == 0:
                continue
            P, V = pos[idx], vel[idx]
            V[:, 1] -= G * SIM_DT
            P += V * SIM_DT
            for i in np.where(P[:, 1] < fy)[0]:
                P[i, 1] = fy
                if V[i, 1] < 0:
                    s = -V[i, 1]
                    imp(t, "floor", s, P[i], ("f", idx[i]))
                    V[i, 1] = E_FLOOR * s if s > 1.0 else 0.0
            onf = (P[:, 1] <= fy + 1e-3) & (np.abs(V[:, 1]) < 0.5)
            if onf.any() and "slope" in C:
                V[onf, 0] += C["slope"][0] * SIM_DT
                V[onf, 2] += C["slope"][1] * SIM_DT
            if onf.any():
                vh = np.hypot(V[onf, 0], V[onf, 2])
                nv = np.maximum(0.0, vh - A_ROLL * SIM_DT) * (1 - 0.15 * SIM_DT)
                sc = np.where(vh > 1e-9, nv / np.maximum(vh, 1e-12), 0.0)
                sc = np.where((vh < 0.04) & ("slope" not in C), 0.0, sc)
                V[onf, 0] *= sc
                V[onf, 2] *= sc
            walls(P, V, t, idx)
            if len(idx) > 1:
                for _ in range(3):
                    d = P[:, None, :] - P[None, :, :]
                    dist = np.sqrt((d ** 2).sum(-1))
                    ii, jj = np.where(np.triu(dist < 2 * R - 1e-6, 1))
                    if len(ii) == 0:
                        break
                    for a, b in zip(ii, jj):
                        dv = P[a] - P[b]
                        dd = np.linalg.norm(dv)
                        if dd < 1e-9:
                            dv, dd = np.array([1e-3, 0, 0]), 1e-3
                        n = dv / dd
                        pen = 2 * R - dd
                        P[a] += n * pen * 0.5
                        P[b] -= n * pen * 0.5
                        rv = np.dot(V[a] - V[b], n)
                        if rv < 0:
                            imp(t, "ball", -rv, 0.5 * (P[a] + P[b]), ("b", min(idx[a], idx[b]), max(idx[a], idx[b])))
                            j = -(1 + E_BALL) * rv * 0.5
                            V[a] += j * n
                            V[b] -= j * n
                    low = P[:, 1] < fy
                    P[low, 1] = fy
                    V[low & (V[:, 1] < 0), 1] = 0.0
                walls(P, V, t, idx)
            pos[idx], vel[idx] = P, V
        for m in range(nm):
            if active[m]:
                frames[f, m] = pos[m]
                vis[f, m] = True
            else:
                p, _ = kin(m, tf)
                frames[f, m] = p
                vis[f, m] = not D.hidden(p)
    return frames, vis, impacts


def build(D, song, outdir):
    offsets = song["offsets"]
    ent = entries(offsets, D.T)
    nm = len(ent)
    rng = np.random.default_rng(SEED)
    jit = []
    jr = getattr(D, "EXIT_JITTER", EXIT_JITTER)
    for m in range(nm):
        a = rng.uniform(0, 2 * math.pi)
        r = jr * math.sqrt(rng.uniform(0, 1))
        jit.append(np.array([r * math.cos(a), 0.0, r * math.sin(a)]))
    kin = Kin(D, ent, jit, lateral(D, ent))
    shift = song.get("marble_shift", 0)
    colors, seen, row_of = [], {}, {}
    by_row = getattr(D, "LAT", None) is not None
    for (r, b) in ent:                  # each round's marbles take the colours of the gradient it paints
        names = getattr(D, "ROUND_PALETTES", None)
        pal = D.PALETTES[names[min(r, len(names) - 1)]]["marbles"] if names else list(D.MARBLE_SRGB)
        if by_row:                      # a row shares one colour
            if (r, b) not in row_of:
                row_of[(r, b)] = seen.get(r, 0)
                seen[r] = row_of[(r, b)] + 1
            i = row_of[(r, b)]
        else:
            i = seen.get(r, 0)
            seen[r] = i + 1
        colors.append(pal[(i + shift) % len(pal)])
    last_beat = ent[-1][1] + D.T
    finale_t = beat_time(D, last_beat)
    n_frames = int(math.ceil((finale_t + TAIL_BEATS * D.TAU) * D.FPS))
    frames, vis, impacts = simulate(D, ent, n_frames, kin)
    hits = []
    for m, (r, b) in enumerate(ent):
        for kk in range(D.T):
            hits.append(dict(t=beat_time(D, b + kk), beat=b + kk, tile=kk, marble=m, round=r))
    hits.sort(key=lambda h: (h["t"], -h["tile"]))
    bar, pick = song.get("bar", 4), song.get("pickup", 0)
    downbeats = [beat_time(D, b) for b in range(pick, last_beat, bar)]
    flashes = [beat_time(D, b) for b in song.get("flash_beats", []) if b < last_beat]
    data = dict(fps=D.FPS, n_frames=n_frames, tau=D.TAU, t0=beat_time(D, 0), entries=ent, hits=hits,
                impacts=impacts, finale_t=finale_t, finale_beat=last_beat, last_beat=last_beat, colors=colors,
                downbeats=downbeats, flashes=flashes, titles=[])
    os.makedirs(outdir, exist_ok=True)
    np.savez_compressed(os.path.join(outdir, "marbles.npz"), pos=frames, vis=vis)
    with open(os.path.join(outdir, "timeline.json"), "w") as f:
        json.dump(data, f)
    return data, frames, vis
