"""Choreography for staircase Shorts with a rule: every marble has its own list of landings, its own size, and the
song can change speed.

An episode (episodes/<name>.py) returns a plan: marbles = [Marble(...)], each with
    lands   [(beat, (x, y, z), element)]: the marble's centre when it touches down, and the glowing element it hits
            (a step index, a name from the episode's extra glows, or None); optional 4th item: the hop's apex
            above the higher end (default HOP_APEX, or leap_apex() for a leap over a gap)
    entry   "chute" (the shipped feeder) or "sky" (falls from above the frame)
    end     "tray" (hops off the last step into the rigid-body sim) or "rest" (stays where it landed)
    r       radius
Between two landings the marble flies an exact parabola that takes a whole number of beats, up or down.

Everything moves in beat time (u seconds at the song's constant S.TAU); clock() maps beats to video time, so an
episode can speed the whole world up round by round and the physics stays exact.
"""
import json
import math
import os
from dataclasses import dataclass, field

import numba as nb
import numpy as np

import scene as S

# ===================================================================== SETTINGS
T0_BEATS = 2            # the first marble lands after 2 beats
HANDOFF = 0.80          # a marble leaves its path 0.8 beat after its last step
SKY_FALL = 1.15         # s (beat time) a marble from the sky falls before it lands
E_FLOOR, E_WALL, E_BALL = 0.30, 0.45, 0.62
A_ROLL = 2.4            # rolling deceleration in the tray
SIM_DT = 1.0 / 1200.0
SUB = 4                 # positions stored per frame (for trails)
# ================================================================= END SETTINGS


@dataclass
class Marble:
    lands: list
    entry: str = "chute"
    end: str = "tray"
    r: float = 1.0
    rnd: int = 0
    color: tuple = (246, 246, 246)
    vz: float = 0.0                     # drift across the steps, units a second of beat time
    exit: tuple = None                  # (point, beats): jump off the last step to this point instead of one step on


def step_center(k, r=1.0, z=0.0):
    """Where a marble of radius r sits on step k: on the tread, or for a big one on the edges of the steps around it."""
    x, y = S.tile_top(k)
    if r <= 1.7:
        return (x, y + r, z)
    ox = min(0.9, 0.45 * (r - 1.7))     # big marbles land a little forward
    best = y + r
    for j in range(-1, S.T + 1):        # lowest centre height at which the ball clears every step
        tx, ty = S.tile_top(j)
        if not 0 <= j < S.T:
            continue
        d = max(0.0, abs(x + ox - tx) - S.TILE_HX)
        if d < r:
            best = max(best, ty + math.sqrt(r * r - d * d))
    return (x + ox, best, z)


def tray_walls(boxes, high=9.0, near=3.3):
    """The five tray boxes (floor, near, far, back and front wall) with taller walls, for the simulation only: a pile
    that fills the tray can't spill over the rim."""
    out = [dict(b, mx=list(b["mx"])) for b in boxes]
    for b, y in zip(out[1:], (near, high, high, high)):
        b["mx"][1] = y
    return out


def leap_apex(n):
    """How high a leap over n steps goes above its start."""
    return S.HOP_APEX + (0.0 if n <= 2 else 0.2 * (n - 2) if n <= 3 else 0.35 * (n - 1) + 0.4)


def hop(p0, p1, T, a):
    """Gravity and launch velocity of a hop p0 -> p1 in time T whose top is a above the higher end."""
    h = abs(p1[1] - p0[1])
    g = ((math.sqrt(2 * a) + math.sqrt(2 * a + 2 * h)) / T) ** 2
    up = math.sqrt(2 * g * a) if p1[1] <= p0[1] else math.sqrt(2 * g * (a + h))
    return g, np.array([(p1[0] - p0[0]) / T, up, (p1[2] - p0[2]) / T])


def bu(b):
    return (T0_BEATS + b) * S.TAU


class Path:
    def __init__(self, m):
        self.m = m
        self.ls = [(l[0], np.array(l[1], float), l[2], (l[3] if len(l) > 3 else None)) for l in m.lands]
        self.segs = []
        for (b0, p0, _, ap), (b1, p1, _, _) in zip(self.ls[:-1], self.ls[1:]):
            T = (b1 - b0) * S.TAU
            g, v = hop(p0, p1, T, S.HOP_APEX if ap is None else ap)
            self.segs.append((bu(b0), bu(b1), p0, v, g))
        self.u0, self.u1 = bu(self.ls[0][0]), bu(self.ls[-1][0])
        self.handoff = self.u1 + HANDOFF * S.TAU if m.end == "tray" else math.inf
        p = self.ls[-1][1] + np.array([0.0, 0.0, m.vz * (self.u1 - self.u0)])
        self.off = np.array([S.VX, S.V_UP, m.vz])
        if m.exit:
            q, T = np.array(m.exit[0], float), m.exit[1] * S.TAU
            self.off = (q - p) / T + np.array([0.0, 0.5 * S.G * T, 0.0])
            self.handoff = self.u1 + 0.6 * T
        self.p1 = p

    def at(self, u):
        """Centre, velocity, visible."""
        m = self.m
        p0 = self.ls[0][1]
        if u < self.u0:
            if m.entry == "sky":
                dt = self.u0 - u
                f = min(dt, SKY_FALL)
                return (np.array([p0[0], p0[1] + S.G * SKY_FALL * f - 0.5 * S.G * f * f, p0[2]]),
                        np.array([0.0, -S.G * (SKY_FALL - f), 0.0]), dt < SKY_FALL + 0.05)
            th = S.CHUTE_THETA
            t_exit = self.u0 - S.CH_TF
            if u < t_exit:
                p = S.CH_EXIT - (t_exit - u) * S.VX / math.cos(th) * S.CH_U
                return np.array([p[0], p[1], 0.0]), np.array([S.VX, -S.VX * math.tan(th), 0.0]), p[0] > -60
            dt = u - t_exit
            return (np.array([S.CH_EXIT[0] + S.VX * dt,
                              S.CH_EXIT[1] - S.VX * math.tan(th) * dt - 0.5 * S.G * dt * dt, 0.0]),
                    np.array([S.VX, -S.VX * math.tan(th) - S.G * dt, 0.0]), True)
        z = m.vz * (u - self.u0)
        for (a, b, p, v, g) in self.segs:
            if u < b:
                dt = u - a
                return (np.array([p[0] + v[0] * dt, p[1] + v[1] * dt - 0.5 * g * dt * dt, p[2] + v[2] * dt + z]),
                        np.array([v[0], v[1] - g * dt, v[2] + m.vz]), True)
        p = self.ls[-1][1]
        if m.end == "rest":
            return np.array([p[0], p[1], p[2] + m.vz * (self.u1 - self.u0)]), np.zeros(3), True
        dt = u - self.u1                                    # the hop off the last step
        g = np.array([0.0, S.G, 0.0])
        return self.p1 + self.off * dt - 0.5 * g * dt * dt, self.off - g * dt, True


class Clock:
    """Beats -> video seconds. taus: seconds per beat for beats 0, 1, 2, ...; before and after, the first and last."""

    def __init__(self, taus, tail=None, lead=None):
        lead = taus[0] if lead is None else lead
        tail = taus[-1] if tail is None else tail
        b = np.arange(-T0_BEATS, len(taus) + 41, dtype=float)
        step = [lead] * T0_BEATS + list(taus) + [tail] * 40
        self.b, self.t = b, np.concatenate([[0.0], np.cumsum(step)])

    def t_of(self, b):
        return float(np.interp(b, self.b, self.t))

    def u_of_t(self, t):
        return (np.interp(t, self.t, self.b) + T0_BEATS) * S.TAU

    def t_of_u(self, u):
        return float(np.interp(u / S.TAU - T0_BEATS, self.b, self.t))


@nb.njit(cache=True)
def _sim(us, hand, P0, V0, rad, boxes, g, dt, e_floor, e_wall, e_ball, a_roll, maximp, blast_u, blast_m, blast_up):
    """Rigid spheres after they leave the stairs: floor, boxes, each other. Returns positions at the times us and the
    impacts (time, kind 0 floor / 1 wall / 2 ball, speed, x, z, marble). At blast_u marble blast_m lands like a bomb:
    everybody else in the tray flies up and away from it, small ones highest."""
    n = len(hand)
    pos, vel = P0.copy(), V0.copy()
    act = np.zeros(n, nb.boolean)
    out = np.zeros((len(us), n, 3))
    on = np.zeros((len(us), n), nb.boolean)
    imp = np.zeros((maximp, 6))
    last = np.full((n, 3), -1.0)
    ni = 0
    u = us[0]
    mass = rad ** 3
    for f in range(len(us)):
        while u < us[f] - 1e-9:
            u += dt
            anya = False
            for m in range(n):
                if not act[m] and u >= hand[m]:
                    act[m] = True
                anya = anya or act[m]
            if not anya:
                continue
            if blast_m >= 0 and u >= blast_u:
                for m in range(n):
                    if act[m] and m != blast_m:
                        dx, dz = pos[m, 0] - pos[blast_m, 0], pos[m, 2] - pos[blast_m, 2]
                        d = math.sqrt(dx * dx + dz * dz) + 1e-6
                        if d > 16.0:
                            continue
                        k = (1.1 / (rad[m] + 0.3)) ** 0.55 * (0.82 + 0.36 * ((m * 7) % 5) / 4.0)
                        vel[m, 1] += blast_up * k
                        vel[m, 0] += 0.30 * blast_up * k * dx / d
                        vel[m, 2] += 0.30 * blast_up * k * dz / d
                blast_m = -1
            for m in range(n):
                if act[m]:
                    vel[m, 1] -= g * dt
                    pos[m] += vel[m] * dt
            for it in range(4):
                for m in range(n):
                    if not act[m]:
                        continue
                    r = rad[m]
                    up = False
                    for b in range(-1, len(boxes)):
                        if b < 0:
                            d = pos[m, 1]
                            if d >= r:
                                continue
                            nx, ny, nz, pen = 0.0, 1.0, 0.0, r - d
                        else:
                            q = boxes[b]
                            cx = min(max(pos[m, 0], q[0]), q[3])
                            cy = min(max(pos[m, 1], q[1]), q[4])
                            cz = min(max(pos[m, 2], q[2]), q[5])
                            dx, dy, dz = pos[m, 0] - cx, pos[m, 1] - cy, pos[m, 2] - cz
                            d2 = dx * dx + dy * dy + dz * dz
                            if d2 >= r * r:
                                continue
                            if d2 > 1e-12:
                                d = math.sqrt(d2)
                                nx, ny, nz, pen = dx / d, dy / d, dz / d, r - d
                            else:
                                nx, ny, nz, pen = 0.0, 1.0, 0.0, q[4] - pos[m, 1] + r
                        pos[m, 0] += nx * pen
                        pos[m, 1] += ny * pen
                        pos[m, 2] += nz * pen
                        vn = vel[m, 0] * nx + vel[m, 1] * ny + vel[m, 2] * nz
                        k = 0 if ny > 0.6 else 1
                        if vn < 0:
                            e = (e_floor if k == 0 else e_wall) if -vn > 1.0 else 0.0
                            if -vn > 1.2 and u - last[m, k] > 0.06 and ni < maximp:
                                imp[ni] = np.array([u, float(k), -vn, pos[m, 0], pos[m, 2], float(m)])
                                ni += 1
                                last[m, k] = u
                            j = -(1 + e) * vn
                            vel[m, 0] += j * nx
                            vel[m, 1] += j * ny
                            vel[m, 2] += j * nz
                        if k == 0:
                            up = True
                    if up and it == 0 and abs(vel[m, 1]) < 0.5:
                        vh = math.sqrt(vel[m, 0] ** 2 + vel[m, 2] ** 2)
                        if vh > 1e-9:
                            nv = max(0.0, vh - a_roll * dt) * (1 - 0.15 * dt)
                            if vh < 0.04:
                                nv = 0.0
                            vel[m, 0] *= nv / vh
                            vel[m, 2] *= nv / vh
                for a in range(n):
                    if not act[a]:
                        continue
                    for b in range(a + 1, n):
                        if not act[b]:
                            continue
                        rr = rad[a] + rad[b]
                        dx, dy, dz = pos[a, 0] - pos[b, 0], pos[a, 1] - pos[b, 1], pos[a, 2] - pos[b, 2]
                        d2 = dx * dx + dy * dy + dz * dz
                        if d2 >= rr * rr:
                            continue
                        d = math.sqrt(d2) + 1e-9
                        nx, ny, nz = dx / d, dy / d, dz / d
                        wa, wb = mass[b] / (mass[a] + mass[b]), mass[a] / (mass[a] + mass[b])
                        pen = rr - d
                        pos[a, 0] += nx * pen * wa
                        pos[a, 1] += ny * pen * wa
                        pos[a, 2] += nz * pen * wa
                        pos[b, 0] -= nx * pen * wb
                        pos[b, 1] -= ny * pen * wb
                        pos[b, 2] -= nz * pen * wb
                        rv = (vel[a, 0] - vel[b, 0]) * nx + (vel[a, 1] - vel[b, 1]) * ny + (vel[a, 2] - vel[b, 2]) * nz
                        if rv < 0:
                            e = e_ball if -rv > 1.0 else 0.0
                            if -rv > 1.2 and u - min(last[a, 2], last[b, 2]) > 0.06 and ni < maximp:
                                imp[ni] = np.array([u, 2.0, -rv, pos[a, 0], pos[a, 2], float(a)])
                                ni += 1
                                last[a, 2] = last[b, 2] = u
                            j = -(1 + e) * rv
                            vel[a, 0] += j * wa * nx
                            vel[a, 1] += j * wa * ny
                            vel[a, 2] += j * wa * nz
                            vel[b, 0] -= j * wb * nx
                            vel[b, 1] -= j * wb * ny
                            vel[b, 2] -= j * wb * nz
        for m in range(n):
            if act[m]:
                out[f, m] = pos[m]
                on[f, m] = True
    return out, on, imp[:ni]


def build(plan, outdir):
    """plan: dict(marbles, clock, finale_beat, tail_s, boxes (static boxes the marbles can hit), finale_t (optional),
    blast (optional: (u, marble, speed), see _sim)).
    Writes marbles.npz (pos per frame, sub positions, vis, radii) and timeline.json (hits, impacts, finale)."""
    ms, clock = plan["marbles"], plan["clock"]
    finale_t = plan.get("finale_t", clock.t_of(plan["finale_beat"]))
    n_frames = int(math.ceil((finale_t + plan["tail_s"]) * S.FPS))
    ts = np.arange(n_frames * SUB) / (S.FPS * SUB)
    us = clock.u_of_t(ts)
    paths = [Path(m) for m in ms]
    hand = np.array([min(p.handoff, 1e9) for p in paths])
    st = [p.at(p.handoff) if p.handoff < 1e8 else (np.zeros(3), np.zeros(3), False) for p in paths]
    rad = np.array([m.r for m in ms], float)
    bx = np.array([[*b["mn"], *b["mx"]] for b in plan["boxes"] if b["rot"] == 0.0], float).reshape(-1, 6)
    sim, on, imp = _sim(us, hand, np.array([s[0] for s in st]), np.array([s[1] for s in st]), rad, bx, S.G, SIM_DT,
                        E_FLOOR, E_WALL, E_BALL, A_ROLL, 20000, *plan.get("blast", (0.0, -1, 0.0)))
    pos = np.zeros((len(us), len(ms), 3), np.float32)
    vis = np.zeros((len(us), len(ms)), bool)
    for m, p in enumerate(paths):
        for i, u in enumerate(us):
            if on[i, m]:
                pos[i, m], vis[i, m] = sim[i, m], True
            else:
                c, _, v = p.at(u)
                pos[i, m], vis[i, m] = c, v
    hits = []
    for mi, m in enumerate(ms):
        for l in m.lands:
            if l[2] is not None:
                hits.append(dict(t=clock.t_of(l[0]), beat=l[0], el=l[2], marble=mi, round=m.rnd, r=m.r, x=l[1][0]))
    hits.sort(key=lambda h: (h["t"], h["x"]))
    kinds = ("floor", "wall", "ball")
    impacts = [dict(t=round(clock.t_of_u(i[0]), 5), kind=kinds[int(i[1])], speed=round(float(i[2]), 3),
                    x=round(float(i[3]), 3), z=round(float(i[4]), 3), r=float(rad[int(i[5])])) for i in imp]
    data = dict(fps=S.FPS, n_frames=n_frames, hits=hits, impacts=impacts, finale_t=finale_t,
                finale_beat=plan["finale_beat"], colors=[list(m.color) for m in ms], entry=[m.entry for m in ms],
                rounds=[m.rnd for m in ms], radii=[m.r for m in ms], beat_t=[clock.t_of(b) for b in range(
                    int(plan["finale_beat"]) + 1)], extra=plan.get("extra", {}))
    os.makedirs(outdir, exist_ok=True)
    np.savez_compressed(os.path.join(outdir, "marbles.npz"), pos=pos[::SUB], vis=vis[::SUB], sub=pos, subvis=vis)
    json.dump(data, open(os.path.join(outdir, "timeline.json"), "w"))
    return data


def uncovered(tl, n_beats):
    """Beats of the song that no marble plays."""
    have = {h["beat"] for h in tl["hits"]}
    return [b for b in range(n_beats) if b not in have]
