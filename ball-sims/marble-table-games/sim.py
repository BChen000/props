"""Physics and game logic of the marble table games: marbles roll on a flat felt table with rolling resistance and
drag, bounce off the rails, wooden blocks and each other (soft spheres), and drop into pockets. Between shots the game
decides the next shot: in curling every colour rolls in once from the front edge, aimed at the button with some
error; in pool a white cue marble breaks a rack and then keeps aiming at the easiest pot until one coloured marble is
left; in golf every colour putts once from the tee until one drops in the hole.

    python3 sim.py [seed]           -> build/sim_seed<seed>.npz and a one-line summary
    python3 sim.py --search 1-300   ranks seeds for a good game (see score())
"""
import math
import os
import sys

import numba as nb
import numpy as np

import settings as C

HZ = 4000
REC = 16                       # record every 16 steps: 250 Hz
REC_HZ = HZ / REC
KB = 6.0e5                     # contact stiffness
EV_MAX = 40000
# event kinds
EV_CLACK, EV_RAIL, EV_POCKET = 0, 1, 2


@nb.njit(cache=True)
def advance(x, z, vx, vz, st, t0, dur, P, pockets, bumpers, stop_early):
    """Advances the table by up to dur seconds (stopping early once everything in play is slower than V_STOP, when
    stop_early). st: 0 waiting off the table, 1 rolling, 2 dropped into a pocket, 3 gone. bumpers: (n, 4) wooden
    blocks x0, z0, x1, z1 that marbles bounce off like the rails. Returns the recorded positions and states at
    REC_HZ, the events (t, kind, speed, x, z, marble, other) and the end time."""
    R, crr, gam, cb, rail_e, X0, X1, Z0, Z1, open_front, pr, v_stop, v_pocket = (
        P[0], P[1], P[2], P[3], P[4], P[5], P[6], P[7], P[8], P[9], P[10], P[11], P[12])
    dt = 1.0 / 4000.0
    nsteps = int(dur / dt)
    N = len(x)
    nrec = nsteps // 16 + 2
    RX = np.zeros((nrec, N), np.float32)
    RZ = np.zeros((nrec, N), np.float32)
    RS = np.zeros((nrec, N), np.int8)
    ev = np.zeros((40000, 7), np.float64)
    nev = 0
    ax = np.zeros(N)
    az = np.zeros(N)
    touching = np.zeros((N, N), np.bool_)
    fi = 0
    it = 0
    t = t0
    for it in range(nsteps):
        t = t0 + it * dt
        if it % 16 == 0 and fi < nrec:
            for i in range(N):
                RX[fi, i] = x[i]; RZ[fi, i] = z[i]; RS[fi, i] = st[i]
            fi += 1
        for i in range(N):
            ax[i] = 0.0; az[i] = 0.0
        for i in range(N):
            if st[i] != 1:
                continue
            for j in range(i + 1, N):
                if st[j] != 1:
                    continue
                dx = x[j] - x[i]; dz = z[j] - z[i]
                d2 = dx * dx + dz * dz
                if d2 < 4.0 * R * R:
                    d = math.sqrt(d2) + 1e-12
                    nx = dx / d; nz = dz / d
                    vn = (vx[j] - vx[i]) * nx + (vz[j] - vz[i]) * nz
                    f = KB * (2.0 * R - d) - cb * vn
                    if f < 0.0:
                        f = 0.0
                    ax[i] -= f * nx; az[i] -= f * nz
                    ax[j] += f * nx; az[j] += f * nz
                    if not touching[i, j]:
                        touching[i, j] = True
                        if vn < -1.0 and nev < 40000:
                            ev[nev, 0] = t; ev[nev, 1] = 0; ev[nev, 2] = -vn; ev[nev, 3] = 0.5 * (x[i] + x[j])
                            ev[nev, 4] = 0.5 * (z[i] + z[j]); ev[nev, 5] = i; ev[nev, 6] = j; nev += 1
                elif touching[i, j] and d2 > 4.0 * R * R * 1.002:
                    touching[i, j] = False
        vmax = 0.0
        for i in range(N):
            if st[i] != 1:
                continue
            sp = math.sqrt(vx[i] * vx[i] + vz[i] * vz[i])
            fx = ax[i]; fz = az[i]
            if sp > 1e-9:
                dec = crr
                if dec * dt > sp:
                    dec = sp / dt
                fx -= dec * vx[i] / sp; fz -= dec * vz[i] / sp
            fx -= gam * vx[i]; fz -= gam * vz[i]
            vx[i] += fx * dt; vz[i] += fz * dt
            x[i] += vx[i] * dt; z[i] += vz[i] * dt
            # pockets first: a marble over a pocket's mouth drops in before the rail can stop it (unless it is too
            # fast: then it skips over, like a putt that is hit too hard)
            for k in range(pockets.shape[0]):
                ddx = x[i] - pockets[k, 0]; ddz = z[i] - pockets[k, 1]
                if ddx * ddx + ddz * ddz < pr * pr and sp < v_pocket:
                    st[i] = 2
                    if nev < 40000:
                        ev[nev, 0] = t; ev[nev, 1] = 2; ev[nev, 2] = sp; ev[nev, 3] = x[i]; ev[nev, 4] = z[i]
                        ev[nev, 5] = i; ev[nev, 6] = k; nev += 1
                    vx[i] = 0.0; vz[i] = 0.0
                    break
            if st[i] != 1:
                continue
            hit = 0.0
            if x[i] - R < X0:
                x[i] = X0 + R
                if vx[i] < 0:
                    hit = -vx[i]; vx[i] = -rail_e * vx[i]
            elif x[i] + R > X1:
                x[i] = X1 - R
                if vx[i] > 0:
                    hit = vx[i]; vx[i] = -rail_e * vx[i]
            if z[i] - R < Z0:
                z[i] = Z0 + R
                if vz[i] < 0:
                    hit = max(hit, -vz[i]); vz[i] = -rail_e * vz[i]
            elif z[i] + R > Z1:
                if open_front > 0.5:
                    if z[i] - R > Z1:
                        st[i] = 3
                else:
                    z[i] = Z1 - R
                    if vz[i] > 0:
                        hit = max(hit, vz[i]); vz[i] = -rail_e * vz[i]
            for k in range(bumpers.shape[0]):
                cx = min(max(x[i], bumpers[k, 0]), bumpers[k, 2])
                cz = min(max(z[i], bumpers[k, 1]), bumpers[k, 3])
                ddx = x[i] - cx; ddz = z[i] - cz
                d2 = ddx * ddx + ddz * ddz
                if d2 < R * R:
                    d = math.sqrt(d2)
                    if d < 1e-9:
                        nx = 0.0; nz = 1.0
                    else:
                        nx = ddx / d; nz = ddz / d
                    x[i] = cx + nx * R; z[i] = cz + nz * R
                    vn = vx[i] * nx + vz[i] * nz
                    if vn < 0:
                        if -vn > hit:
                            hit = -vn
                        vx[i] -= (1.0 + rail_e) * vn * nx; vz[i] -= (1.0 + rail_e) * vn * nz
            if hit > 1.5 and nev < 40000:
                ev[nev, 0] = t; ev[nev, 1] = 1; ev[nev, 2] = hit; ev[nev, 3] = x[i]; ev[nev, 4] = z[i]
                ev[nev, 5] = i; ev[nev, 6] = -1; nev += 1
            sp = math.sqrt(vx[i] * vx[i] + vz[i] * vz[i])
            if sp > vmax:
                vmax = sp
        if stop_early and it > 600 and vmax < v_stop:
            break
    if fi < nrec:
        for i in range(N):
            RX[fi, i] = x[i]; RZ[fi, i] = z[i]; RS[fi, i] = st[i]
        fi += 1
    return RX[:fi], RZ[:fi], RS[:fi], ev[:nev], t0 + (it + 1) * dt


def params():
    zeta = 0.0265 if C.BALL_E >= 0.9 else 0.08          # damping ratio for a restitution of about BALL_E
    cb = 2.0 * zeta * math.sqrt(KB * 0.5)
    return np.array([C.R, C.CRR, C.GAM, cb, C.RAIL_E, C.X0, C.X1, C.Z0, C.Z1, 1.0 if C.OPEN_FRONT else 0.0,
                     C.POCKET_R, C.V_STOP, C.POCKET_MAX_V], np.float64)


def bumpers():
    return np.array(C.BUMPERS, np.float64).reshape(-1, 4)


def stop_distance(v0):
    a, g = C.CRR, C.GAM
    if g < 1e-9:
        return v0 * v0 / (2 * a)
    return v0 / g - a / (g * g) * math.log(1 + g * v0 / a)


def speed_for(dist):
    lo, hi = 0.0, 200.0
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if stop_distance(mid) < dist:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


class Recorder:
    def __init__(self, n):
        self.n = n
        self.RX, self.RZ, self.RS, self.ev = [], [], [], []
        self.shots = []          # (t, marble, aim x, aim z, speed)
        self.marks = []          # (t, kind, data): game-level cues (settled, respawn ...)

    def add(self, RX, RZ, RS, ev):
        if self.RX:              # each chunk starts with the state the last one ended on
            RX, RZ, RS = RX[1:], RZ[1:], RS[1:]
        self.RX.append(RX); self.RZ.append(RZ); self.RS.append(RS); self.ev.append(ev)

    def result(self, seed):
        return dict(RX=np.concatenate(self.RX), RZ=np.concatenate(self.RZ), RS=np.concatenate(self.RS),
                    ev=np.concatenate(self.ev) if self.ev else np.zeros((0, 7)), hz=REC_HZ, seed=seed,
                    shots=np.array(self.shots, np.float64).reshape(-1, 5),
                    marks=np.array([(t, k, d) for t, k, d in self.marks], np.float64).reshape(-1, 3))


def run_curling(seed):
    rng = np.random.default_rng(seed)
    n = len(C.MARBLES)
    order = list(C.SHOT_ORDER) if C.SHOT_ORDER else list(range(n))
    x = np.zeros(n); z = np.full(n, C.ENTRY_Z + 20.0); vx = np.zeros(n); vz = np.zeros(n)
    st = np.zeros(n, np.int64)
    P = params()
    pockets = np.zeros((0, 2))
    BUMP = bumpers()
    rec = Recorder(n)
    t = 0.0
    RX, RZ, RS, ev, t = advance(x, z, vx, vz, st, t, C.FIRST_SHOT, P, pockets, BUMP, False)
    rec.add(RX, RZ, RS, ev)
    tx, tz = C.TARGET
    for k, i in enumerate(order):
        ex = rng.uniform(-C.ENTRY_X, C.ENTRY_X)
        ax_ = tx + rng.normal(0, C.AIM_SIGMA)
        az_ = tz + rng.normal(0, C.DIST_SIGMA)
        d = math.hypot(ax_ - ex, az_ - C.ENTRY_Z)
        v = speed_for(d)
        x[i], z[i] = ex, C.ENTRY_Z
        vx[i], vz[i] = (ax_ - ex) / d * v, (az_ - C.ENTRY_Z) / d * v
        st[i] = 1
        rec.shots.append((t, i, ax_, az_, v))
        RX, RZ, RS, ev, t = advance(x, z, vx, vz, st, t, 12.0, P, pockets, BUMP, True)
        rec.add(RX, RZ, RS, ev)
        rec.marks.append((t, 0, i))                                 # settled after this shot
        if k < len(order) - 1:
            RX, RZ, RS, ev, t = advance(x, z, vx, vz, st, t, C.GAP_AFTER_STOP, P, pockets, BUMP, False)
            rec.add(RX, RZ, RS, ev)
    RX, RZ, RS, ev, t = advance(x, z, vx, vz, st, t, 0.6, P, pockets, BUMP, False)
    rec.add(RX, RZ, RS, ev)
    out = rec.result(seed)
    out["order"] = np.array(order)
    return out


def dist_to_target(xs, zs):
    return np.hypot(xs - C.TARGET[0], zs - C.TARGET[1])


def curling_story(sim):
    """After every shot settles: the leader (closest to the button among marbles on the table) and each marble's
    distance. Returns a list of (t, shot marble, leader, distances)."""
    hz = sim["hz"]
    out = []
    for t, _, i in sim["marks"]:
        f = min(len(sim["RX"]) - 1, int(round(t * hz)))
        on = sim["RS"][f] == 1
        d = np.where(on, dist_to_target(sim["RX"][f], sim["RZ"][f]), np.inf)
        out.append((t, int(i), int(np.argmin(d)), d))
    return out


def score_curling(sim):
    """Higher is better: several lead changes, the last two shots matter (the last shot takes the lead or knocks
    something), knock-outs of a leader, a close finish, the winner near the button, no marble leaving the table."""
    story = curling_story(sim)
    n = len(story)
    leaders = [s[2] for s in story]
    changes = sum(1 for a, b in zip(leaders[:-1], leaders[1:]) if a != b)
    d_end = np.sort(story[-1][3][np.isfinite(story[-1][3])])
    s = 3.0 * min(changes, 5)
    if leaders[-1] != leaders[-2]:
        s += 6.0                                     # the last shot changes the winner
    if leaders[-2] != leaders[-3]:
        s += 2.5
    knocks = 0
    for k in range(1, n):
        prev_leader = leaders[k - 1]
        if story[k][3][prev_leader] > story[k - 1][3][prev_leader] + 2.5:
            knocks += 1
    s += 2.0 * min(knocks, 3)
    margin = d_end[1] - d_end[0] if len(d_end) > 1 else 9
    s -= 2.0 * max(0.0, margin - 1.6)
    s -= 2.0 * max(0.0, d_end[0] - 3.0)
    gone = int((sim["RS"][-1] == 3).sum())
    s -= 5.0 * gone
    if leaders[-1] == story[0][1]:
        s -= 2.0                                     # the first shooter winning is less fun
    return s, (f"leaders {[C.MARBLES[l][0][:3] for l in leaders]} changes {changes} knocks {knocks} "
               f"margin {margin:.2f} best {d_end[0]:.2f} gone {gone}")


# ------------------------------------------------------------------------------------------------------- pool
def rack(rng):
    """The coloured marbles in a diamond-ish triangle (rows 1-2-3-2) at the foot spot, shuffled; plus the cue."""
    fx, fz = C.FOOT_SPOT
    d = 2.0 * C.R + 0.02 + 2.5 * C.RACK_JITTER
    rh = d * math.sqrt(3) / 2
    spots = []
    for row, cnt in enumerate(C.RACK_ROWS):
        for c in range(cnt):
            spots.append((fx + (c - (cnt - 1) / 2) * d, fz - row * rh))
    spots = np.array(spots)[:len(C.MARBLES)]
    spots = spots + rng.normal(0, C.RACK_JITTER, spots.shape)      # a hand-made rack is never perfectly tight
    perm = rng.permutation(len(spots))
    return spots[perm]


def clear_path(a, b, xs, zs, live, skip, width):
    ab = b - a
    L = np.hypot(*ab)
    if L < 1e-9:
        return True
    u = ab / L
    for j in np.nonzero(live)[0]:
        if j in skip:
            continue
        p = np.array([xs[j], zs[j]]) - a
        s = p @ u
        if 0 < s < L and abs(p[0] * u[1] - p[1] * u[0]) < width:
            return False
    return True


def choose_shot(xs, zs, st, rng, cue):
    """The easiest pot for the cue marble: for every coloured marble and pocket, the ghost-ball aim point, a clear
    path for both marbles, a cut angle under MAX_CUT, scored by cut angle and distances. Returns (direction, speed,
    target, pocket) or a safety shot at the nearest marble when nothing is on."""
    R = C.R
    cpos = np.array([xs[cue], zs[cue]])
    live = st == 1
    best = None
    for b in np.nonzero(live)[0]:
        if b == cue:
            continue
        bp = np.array([xs[b], zs[b]])
        for k, pk in enumerate(np.array(C.POCKET_AIM)):
            tp = pk - bp
            dtp = np.hypot(*tp)
            if dtp < 1e-6:
                continue
            u = tp / dtp
            ghost = bp - 2 * R * u
            aim = ghost - cpos
            da = np.hypot(*aim)
            if da < 1e-6:
                continue
            cosc = (aim / da) @ u
            cut = math.degrees(math.acos(np.clip(cosc, -1, 1)))
            if cut > C.MAX_CUT:
                continue
            if not clear_path(cpos, ghost, xs, zs, live, (cue, b), 2 * R - 0.05):
                continue
            if not clear_path(bp, pk, xs, zs, live, (cue, b), 2 * R - 0.05):
                continue
            cost = cut / 25.0 + da / 40.0 + dtp / 30.0
            if best is None or cost < best[0]:
                best = (cost, aim / da, da, dtp, cosc, b, k)
    if best is None:                                 # safety: hit the nearest marble softly
        others = [b for b in np.nonzero(live)[0] if b != cue]
        b = min(others, key=lambda j: np.hypot(xs[j] - cpos[0], zs[j] - cpos[1]))
        aim = np.array([xs[b], zs[b]]) - cpos
        da = np.hypot(*aim)
        ang = rng.normal(0, 4.0)
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        u = aim / da
        u = np.array([u[0] * ca - u[1] * sa, u[0] * sa + u[1] * ca])
        return u, speed_for(da + 14.0), int(b), -1
    _, u, da, dtp, cosc, b, k = best
    err = math.radians(rng.normal(0, C.AIM_ERR_DEG))
    ca, sa = math.cos(err), math.sin(err)
    u = np.array([u[0] * ca - u[1] * sa, u[0] * sa + u[1] * ca])
    # enough speed that the object marble reaches the pocket with some to spare
    need_obj = speed_for(dtp + C.POT_SPARE)
    v_at_contact = need_obj / max(0.25, cosc) / (0.5 * (1 + C.BALL_E))
    v = math.sqrt(v_at_contact ** 2 + 2 * C.CRR * da) * rng.uniform(1.0, 1.12)
    return u, min(v, C.V_MAX), int(b), int(k)


def run_pool(seed):
    rng = np.random.default_rng(seed)
    nc = len(C.MARBLES)
    n = nc + 1
    cue = 0
    x = np.zeros(n); z = np.zeros(n); vx = np.zeros(n); vz = np.zeros(n)
    st = np.ones(n, np.int64)
    sp = rack(rng)
    x[1:], z[1:] = sp[:, 0], sp[:, 1]
    x[cue], z[cue] = C.HEAD_SPOT
    P = params()
    pockets = np.array(C.POCKETS, np.float64).reshape(-1, 2)
    BUMP = bumpers()
    rec = Recorder(n)
    t = 0.0
    RX, RZ, RS, ev, t = advance(x, z, vx, vz, st, t, C.FIRST_SHOT, P, pockets, BUMP, False)
    rec.add(RX, RZ, RS, ev)
    # the break: straight at the rack's apex with a little error
    apex = sp[np.argmax(sp[:, 1])]
    u = apex - np.array(C.HEAD_SPOT)
    u /= np.hypot(*u)
    e = math.radians(rng.normal(0, C.BREAK_ERR_DEG))
    u = np.array([u[0] * math.cos(e) - u[1] * math.sin(e), u[0] * math.sin(e) + u[1] * math.cos(e)])
    shots = 0
    v = C.BREAK_V
    while True:
        vx[cue], vz[cue] = u * v
        rec.shots.append((t, cue, u[0], u[1], v))
        shots += 1
        RX, RZ, RS, ev, t = advance(x, z, vx, vz, st, t, 14.0, P, pockets, BUMP, True)
        rec.add(RX, RZ, RS, ev)
        left = int((st[1:] == 1).sum())
        rec.marks.append((t, 0, left))
        if left <= 1 or shots >= C.MAX_SHOTS:
            break
        RX, RZ, RS, ev, t = advance(x, z, vx, vz, st, t, C.GAP_AFTER_STOP, P, pockets, BUMP, False)
        rec.add(RX, RZ, RS, ev)
        if st[cue] != 1:                              # scratch: the cue comes back on the head spot (or near it)
            hx, hz = C.HEAD_SPOT
            for k in range(40):
                cx, cz = hx + (k % 5 - 2) * 2.2, hz + (k // 5) * 2.2
                if all(math.hypot(cx - x[j], cz - z[j]) > 2.2 for j in range(1, n) if st[j] == 1):
                    break
            x[cue], z[cue], vx[cue], vz[cue], st[cue] = cx, cz, 0.0, 0.0, 1
            rec.marks.append((t, 1, cue))
            RX, RZ, RS, ev, t = advance(x, z, vx, vz, st, t, 0.4, P, pockets, BUMP, False)
            rec.add(RX, RZ, RS, ev)
        u, v, _, _ = choose_shot(x, z, st, rng, cue)
    RX, RZ, RS, ev, t = advance(x, z, vx, vz, st, t, 0.6, P, pockets, BUMP, False)
    rec.add(RX, RZ, RS, ev)
    out = rec.result(seed)
    out["shots_taken"] = shots
    return out


def pots(sim):
    """(t, marble, pocket) of every coloured marble that dropped, in order."""
    ev = sim["ev"]
    return [(float(r[0]), int(r[5]), int(r[6])) for r in ev if r[1] == EV_POCKET and int(r[5]) != 0]


def score_pool(sim):
    """Higher is better: the game ends (one marble left) in 8-11 shots, the break pots one or two, no shot pots three,
    a few misses (mostly late, so the end is a duel), the final two need at least two shots, and at most one
    scratch. The game should fit a Short (sim time)."""
    p = pots(sim)
    nc = len(C.MARBLES)
    shots = sim["shots"]
    if len(p) < nc - 1:
        return -1e9, f"only {len(p)} pots in {len(shots)} shots"
    st = shots[:, 0]
    per_shot = np.searchsorted(st, [t for t, _, _ in p]) - 1
    if (per_shot < 0).any():
        return -1e9, "a marble dropped before the break"
    counts = np.bincount(per_shot, minlength=len(shots))
    s = -2.5 * max(0, len(shots) - 11) - 2.0 * max(0, 8 - len(shots))
    s -= 4.0 * max(0, counts.max() - 2)
    s += 2.0 if 1 <= counts[0] <= 2 else -2.0
    misses = int((counts[1:] == 0).sum())
    late_misses = int((counts[len(counts) // 2:] == 0).sum())
    s += 1.0 * min(misses, 4) + 1.0 * min(late_misses, 2)
    last_two = per_shot[-1] - per_shot[-2]
    s += 3.0 if 2 <= last_two <= 3 else (-1.0 if last_two > 3 else 0.0)
    scratches = sum(1 for r in sim["ev"] if r[1] == EV_POCKET and int(r[5]) == 0)
    s -= 2.0 * max(0, scratches - 1)
    dur = sim["marks"][-1][0]
    s -= 0.5 * max(0.0, dur - 24.0)
    return s, f"shots {len(shots)} pots/shot {counts.tolist()} misses {misses} scratches {scratches} game {dur:.1f}s"


# ------------------------------------------------------------------------------------------------------- golf
def run_golf(seed):
    """Every colour putts once from the tee, in turn, aimed at the hole with some error and enough speed to roll a
    little past it; marbles that stop stay on the course in the way of later putts. The first marble to drop wins."""
    rng = np.random.default_rng(seed)
    n = len(C.MARBLES)
    x = np.zeros(n); z = np.full(n, C.Z1 + 30.0); vx = np.zeros(n); vz = np.zeros(n)
    st = np.zeros(n, np.int64)
    P = params()
    pockets = np.array(C.POCKETS, np.float64).reshape(-1, 2)
    BUMP = bumpers()
    hx, hz = C.POCKETS[0]
    rec = Recorder(n)
    t = 0.0
    RX, RZ, RS, ev, t = advance(x, z, vx, vz, st, t, C.FIRST_SHOT, P, pockets, BUMP, False)
    rec.add(RX, RZ, RS, ev)
    for k in range(n):
        i = k
        tx = C.TEE[0] + rng.uniform(-C.TEE_SPREAD, C.TEE_SPREAD)
        tz = C.TEE[1]
        # aim: at the hole, or (when a bumper is in the way) at a bank point picked like a player would
        ang0 = math.atan2(hz - tz, hx - tx)
        aim = ang0 + math.radians(rng.normal(0, C.AIM_ERR_DEG))
        d = math.hypot(hx - tx, hz - tz)
        v = speed_for(d + rng.uniform(*C.PUTT_SPARE))
        x[i], z[i], vx[i], vz[i], st[i] = tx, tz, math.cos(aim) * v, math.sin(aim) * v, 1
        rec.shots.append((t, i, math.cos(aim), math.sin(aim), v))
        RX, RZ, RS, ev, t = advance(x, z, vx, vz, st, t, 14.0, P, pockets, BUMP, True)
        rec.add(RX, RZ, RS, ev)
        holed = any(r[1] == EV_POCKET for r in ev)
        rec.marks.append((t, 0, i))
        if holed:
            break
        RX, RZ, RS, ev, t = advance(x, z, vx, vz, st, t, C.GAP_AFTER_STOP, P, pockets, BUMP, False)
        rec.add(RX, RZ, RS, ev)
    RX, RZ, RS, ev, t = advance(x, z, vx, vz, st, t, 0.6, P, pockets, BUMP, False)
    rec.add(RX, RZ, RS, ev)
    return rec.result(seed)


def near_holes(sim):
    """(t, marble, closest distance) of every pass within NEAR_HOLE of the hole that didn't drop."""
    hx, hz = C.POCKETS[0]
    RX, RZ, RS, hz_ = sim["RX"], sim["RZ"], sim["RS"], sim["hz"]
    d = np.hypot(RX - hx, RZ - hz)
    out = []
    for i in range(RX.shape[1]):
        close = (RS[:, i] == 1) & (d[:, i] < C.NEAR_HOLE)
        k = 0
        while k < len(close):
            if close[k]:
                j = k
                while j < len(close) and close[j]:
                    j += 1
                fell = j < len(close) and RS[j, i] == 2
                if not fell:
                    m = k + int(np.argmin(d[k:j, i]))
                    out.append((m / hz_, i, float(d[m, i])))
                k = j
            else:
                k += 1
    return out


def score_golf(sim):
    """Higher is better: someone holes it late (5th to 8th putt), after several near misses and a few bumper hits."""
    holed = [r for r in sim["ev"] if r[1] == EV_POCKET]
    if not holed:
        return -1e9, "nobody holed it"
    k = len(sim["shots"])
    nm = near_holes(sim)
    rails = int((sim["ev"][:, 1] == EV_RAIL).sum())
    clacks = int((sim["ev"][:, 1] == EV_CLACK).sum())
    s = -3.0 * max(0, 5 - k) - 2.0 * max(0, k - 7)
    s += 1.5 * min(len(nm), 4)
    s += 0.5 * min(clacks, 4)
    s += 0.3 * min(rails, 6)
    return s, f"holed by putt {k} ({C.MARBLES[int(holed[0][5])][0]}), near misses {len(nm)}, clacks {clacks}, knocks {rails}"


def run(seed):
    return {"pool": run_pool, "golf": run_golf}.get(C.GAME, run_curling)(seed)


def score(sim):
    return {"pool": score_pool, "golf": score_golf}.get(C.GAME, score_curling)(sim)


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--search":
        a, b = map(int, sys.argv[2].split("-"))
        res = []
        for sd in range(a, b + 1):
            sim = run(sd)
            sc, info = score(sim)
            res.append((sc, sd, info))
        for sc, sd, info in sorted(res, reverse=True)[:15]:
            print(f"seed {sd:4d}  score {sc:7.1f}  {info}")
    else:
        sd = int(sys.argv[1]) if len(sys.argv) > 1 else (C.SEED or C.SHIPPED_SEED)
        sim = run(sd)
        os.makedirs(C.BUILD, exist_ok=True)
        np.savez_compressed(os.path.join(C.BUILD, f"sim_seed{sd}.npz"), **sim)
        print(score(sim))
