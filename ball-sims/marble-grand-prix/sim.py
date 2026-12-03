"""Race physics for the Marble Pop Grand Prix on the Pop Valley Circuit.

Each marble lives on the unrolled track: arc length s, lateral offset d (toward LAT), centre-of-mass speeds u (along
the track) and w (sideways), and rolling speeds Wu, Ww (spin x radius). Gravity, centrifugal force, drag and rolling
resistance act on the centre of mass; road friction turns slip into spin, so a rolling marble accelerates at 5/7 g
sin(slope) and a struck marble skids before it rolls (the Newton's-cradle effect at the summit). Marbles collide as
discs in the local (s, d) plane; walls bounce and rub. The Pop Tube lifts one marble at a time from the end of the
lap to the start.
"""
import math
import numpy as np
from numba import njit

import track as T

G = 200.0            # gravity in track units / s^2 (about 2.5x slow motion of a real 16 mm marble)
MU_ROAD = 0.35       # road friction (slip -> spin)
C_RR = 0.0105        # rolling resistance (x g)
K_DRAG = 0.0080      # speed^2 loss (vibration, air), varies per marble
E_MM = 0.92          # marble-marble restitution
E_WALL = 0.45        # wall restitution
MU_WALL = 0.10       # wall friction on impact
MU_PRESS = 0.13      # rubbing friction while pressed into a wall
DT = 1.0 / 1200.0
FPS = 30
SUB = int(round(1.0 / DT / FPS))

LIFT_PICK = 0.34     # s between tube pickups
LIFT_V = 30.0        # tube speed (units/s)
LIFT_H = T.LIFT_TOP - T.LIFT_BOT
EXIT_U = 7.0         # speed when a marble leaves the tube top

ST_GRID, ST_TRACK, ST_QUEUE, ST_LIFT, ST_DONE = 0, 1, 2, 3, 4


def track_arrays():
    n = T.N
    dmax = np.full(n, T.D_MAX)
    s = T.S
    end = T.LENGTH
    taper = np.clip((end - 4.0 - s) / 10.0, 0, 1)
    dmax = T.D_MAX * taper
    return (T.KAPPA.astype(np.float64), T.TAN[:, 1].astype(np.float64), T.LAT[:, 1].astype(np.float64),
            dmax.astype(np.float64))


@njit(cache=True)
def _interp(arr, s, ds, n):
    f = s / ds
    if f < 0:
        f = 0.0
    if f > n - 1.000001:
        f = n - 1.000001
    i = int(f)
    w = f - i
    return arr[i] * (1 - w) + arr[i + 1] * w


@njit(cache=True)
def run(kap, ty, ly, dmax, ds, length, finish_s, s0, d0, kdrag, crr, n_laps, t_go, t_end, seed, bump_rate,
        bump_amp, kick_lap, kick_at, kick_w, kick_f, kick_who, solo, lift_pick, lift_v, lift_h, exit_u, frames_cap, st0, release, hop_rate, hop_end, aim_s0, aim_s1, rec_sub):
    np.random.seed(seed)
    nm = len(s0)
    n = len(kap)
    s = s0.copy()
    d = d0.copy()
    u = np.zeros(nm)
    w = np.zeros(nm)
    Wu = np.zeros(nm)
    Ww = np.zeros(nm)
    st = st0.copy()
    lap = np.zeros(nm, np.int64)
    lift_t = np.zeros(nm)
    lift_q = np.zeros(nm)        # time it joined the pickup line
    fin_t = np.full(nm, -1.0)
    kicked = np.zeros(nm, np.int64)
    next_pick = 0.0
    ftot = frames_cap
    rec_s = np.zeros((ftot, nm))
    rec_d = np.zeros((ftot, nm))
    rec_u = np.zeros((ftot, nm))
    rec_w = np.zeros((ftot, nm))
    rec_Wu = np.zeros((ftot, nm))
    rec_Ww = np.zeros((ftot, nm))
    rec_st = np.zeros((ftot, nm), np.int64)
    rec_lap = np.zeros((ftot, nm), np.int64)
    rec_h = np.zeros((ftot, nm))
    ev = np.zeros((200000, 6))   # t, kind (0 marble hit, 1 wall hit, 2 lap line, 3 kick, 4 finish), i, j, mag, s
    nev = 0
    ex_u = np.zeros(nm)
    t = 0.0
    step = 0
    frame = 0
    sub = rec_sub
    n_done = 0
    while frame < ftot:
        if step % sub == 0:
            for i in range(nm):
                rec_s[frame, i] = s[i]
                rec_d[frame, i] = d[i]
                rec_u[frame, i] = u[i]
                rec_w[frame, i] = w[i]
                rec_Wu[frame, i] = Wu[i]
                rec_Ww[frame, i] = Ww[i]
                rec_st[frame, i] = st[i]
                rec_lap[frame, i] = lap[i]
                rec_h[frame, i] = lift_t[i]
            frame += 1
            if t > t_end:
                break
        dt = dt_const()
        for i in range(nm):
            if st[i] == 5 and release[i] >= 0 and t >= release[i]:
                st[i] = 1
                s[i] = 0.3
                d[i] = 0.0
                u[i] = exit_u
                Wu[i] = exit_u
        if t >= t_go:
            for i in range(nm):
                if st[i] == 0:
                    st[i] = 1
                    u[i] = 0.0
                    Wu[i] = 0.0
        # tube: pick up the first marble waiting at the gate
        for i in range(nm):
            if st[i] == 2 and t >= next_pick:
                # only the marble nearest the gate
                best = -1
                bs = -1.0
                for j in range(nm):
                    if st[j] == 2 and s[j] > bs:
                        bs = s[j]
                        best = j
                if best == i:
                    st[i] = 3
                    lift_t[i] = 0.0
                    next_pick = t + lift_pick
        for i in range(nm):
            if st[i] == 3:
                lift_t[i] += lift_v * dt
                if lift_t[i] >= lift_h:
                    if fin_t[i] >= 0 or solo:
                        st[i] = 4
                        lift_t[i] = lift_h
                    else:
                        blocked = False
                        for j in range(nm):
                            if j != i and st[j] == 1 and s[j] < 3.2:
                                blocked = True
                        if not blocked:
                            st[i] = 1
                            s[i] = 0.3
                            d[i] = 0.0
                            u[i] = exit_u
                            Wu[i] = exit_u
                            w[i] = 0.0
                            Ww[i] = 0.0
                        else:
                            lift_t[i] = lift_h
        # forces on marbles on the track
        for i in range(nm):
            if st[i] != 1 and st[i] != 2:
                continue
            k = _interp(kap, s[i], ds, n)
            sy = _interp(ty, s[i], ds, n)
            lyy = _interp(ly, s[i], ds, n)
            dm = _interp(dmax, s[i], ds, n)
            den = 1.0 - k * d[i]
            if den < 0.3:
                den = 0.3
            kd = k / den
            au = -G_() * sy - kdrag[i] * u[i] * abs(u[i]) - crr[i] * G_() * np.sign(u[i]) + kd * u[i] * w[i]
            aw = -G_() * lyy - kd * u[i] * u[i] - kdrag[i] * 2.0 * w[i] * abs(w[i])
            if abs(u[i]) < 0.05 and abs(-G_() * sy) < crr[i] * G_():
                au = -u[i] / dt * 0.5
            # race control steers the pace marble onto the line of a stuck marble near the summit
            if i == 16 and s[i] > aim_s0:
                best = -1
                bd = 1e9
                for j in range(16):
                    if (st[j] == 1) and s[j] > s[i] and s[j] - s[i] < 45.0 and abs(u[j]) < 14.0 and s[j] < aim_s1:
                        if s[j] - s[i] < bd:
                            bd = s[j] - s[i]
                            best = j
                if best >= 0:
                    aw += (d[best] - d[i]) * 9.0 - w[i] * 4.0
            # funnel into single file before the tube
            if dm < 2.0:
                aw += -d[i] * 30.0 - w[i] * 6.0
            u[i] += au * dt
            w[i] += aw * dt
            # random seams / bumps
            if i < 16 and bump_rate > 0 and np.random.random() < bump_rate * dt:
                w[i] += np.random.normal() * bump_amp
                u[i] += np.random.normal() * bump_amp * 0.5
            # seam hops: a marble clips a track joint, hops and loses speed
            if i < 16 and hop_rate > 0 and st[i] == 1 and np.random.random() < hop_rate * dt and u[i] > 12.0 and nev < 199999 \
                    and s[i] < hop_end:
                fr = 0.76 + 0.2 * np.random.random()
                u[i] *= fr
                Wu[i] *= fr
                w[i] += (np.random.random() - 0.5) * 6.0
                ev[nev, 0] = t
                ev[nev, 1] = 5
                ev[nev, 2] = i
                ev[nev, 3] = -1
                ev[nev, 4] = fr
                ev[nev, 5] = s[i]
                nev += 1
            # road friction: slip -> spin
            for comp in range(2):
                if comp == 0:
                    sl = u[i] - Wu[i]
                else:
                    sl = w[i] - Ww[i]
                cap = MU_ROAD_() * G_() * dt
                dlt = sl / 3.5
                if abs(dlt) > cap:
                    dlt = cap * np.sign(sl)
                if comp == 0:
                    u[i] -= dlt
                    Wu[i] += 2.5 * dlt
                else:
                    w[i] -= dlt
                    Ww[i] += 2.5 * dlt
            # scripted kerb strike (the final-lap twist)
            if kick_who == i and kicked[i] == 0 and lap[i] == kick_lap and kick_at <= s[i] < kick_at + 6.0:
                kicked[i] = 1
                w[i] += kick_w
                u[i] *= kick_f
                Wu[i] *= kick_f
                ev[nev, 0] = t
                ev[nev, 1] = 3
                ev[nev, 2] = i
                ev[nev, 3] = -1
                ev[nev, 4] = kick_w
                ev[nev, 5] = s[i]
                nev += 1
            # walls
            if d[i] > dm and w[i] > 0 or d[i] < -dm and w[i] < 0:
                sgn = 1.0 if d[i] > 0 else -1.0
                vin = abs(w[i])
                if vin > 0.6:
                    du = MU_WALL * (1 + E_WALL) * vin
                    if du > abs(u[i]):
                        du = abs(u[i])
                    u[i] -= du * np.sign(u[i])
                    if nev < 199999 and vin > 2.0:
                        ev[nev, 0] = t
                        ev[nev, 1] = 1
                        ev[nev, 2] = i
                        ev[nev, 3] = -1
                        ev[nev, 4] = vin
                        ev[nev, 5] = s[i]
                        nev += 1
                    w[i] = -E_WALL * w[i]
                else:
                    w[i] = 0.0
                    press = (kd * u[i] * u[i] + G_() * lyy) * sgn
                    if press > 0:
                        du = MU_PRESS * press * dt
                        if du > abs(u[i]):
                            du = abs(u[i])
                        u[i] -= du * np.sign(u[i])
                d[i] = dm * sgn if abs(d[i]) > dm else d[i]
        # marble-marble collisions (discs in the local plane)
        for i in range(nm):
            if st[i] != 1 and st[i] != 2:
                continue
            for j in range(i + 1, nm):
                if st[j] != 1 and st[j] != 2:
                    continue
                dsv = s[j] - s[i]
                if abs(dsv) > 2.6:
                    continue
                k = _interp(kap, 0.5 * (s[i] + s[j]), ds, n)
                fac = 1.0 - k * 0.5 * (d[i] + d[j])
                if fac < 0.3:
                    fac = 0.3
                dx = dsv * fac
                dy = d[j] - d[i]
                dist = math.sqrt(dx * dx + dy * dy)
                if dist < 2.0 and dist > 1e-6:
                    nx = dx / dist
                    ny = dy / dist
                    rv = (u[j] - u[i]) * nx + (w[j] - w[i]) * ny
                    if rv < 0:
                        imp = -(1 + E_MM) * rv * 0.5
                        u[i] -= imp * nx
                        w[i] -= imp * ny
                        u[j] += imp * nx
                        w[j] += imp * ny
                        if nev < 199999 and imp > 0.4:
                            ev[nev, 0] = t
                            ev[nev, 1] = 0
                            ev[nev, 2] = i
                            ev[nev, 3] = j
                            ev[nev, 4] = imp
                            ev[nev, 5] = s[i]
                            nev += 1
                    ov = 2.0 - dist
                    s[i] -= nx * ov * 0.5 / fac
                    d[i] -= ny * ov * 0.5
                    s[j] += nx * ov * 0.5 / fac
                    d[j] += ny * ov * 0.5
        # integrate positions
        for i in range(nm):
            if st[i] != 1 and st[i] != 2:
                continue
            k = _interp(kap, s[i], ds, n)
            den = 1.0 - k * d[i]
            if den < 0.3:
                den = 0.3
            s_old = s[i]
            s[i] += u[i] / den * dt
            d[i] += w[i] * dt
            if s[i] < 0.0:
                s[i] = 0.0
                u[i] = 0.0
            # lap line
            if s_old < finish_s and s[i] >= finish_s and st[i] == 1:
                lap[i] += 1
                ev[nev, 0] = t
                ev[nev, 1] = 2
                ev[nev, 2] = i
                ev[nev, 3] = lap[i]
                ev[nev, 4] = u[i]
                ev[nev, 5] = s[i]
                nev += 1
                if lap[i] >= n_laps and fin_t[i] < 0:
                    fin_t[i] = t
                    ev[nev, 0] = t
                    ev[nev, 1] = 4
                    ev[nev, 2] = i
                    ev[nev, 3] = n_done
                    ev[nev, 4] = u[i]
                    ev[nev, 5] = s[i]
                    nev += 1
                    n_done += 1
            elif s_old >= finish_s and s[i] < finish_s and st[i] == 1:
                lap[i] -= 1
            # the tube gate
            gate = length - 1.2
            if s[i] >= gate:
                s[i] = gate
                if st[i] == 1:
                    st[i] = 2
                u[i] = 0.0
                Wu[i] = 0.0
                w[i] = 0.0
                Ww[i] = 0.0
            if st[i] == 2 and s[i] < gate - 0.05:
                pass
        t += dt
        step += 1
    return (rec_s[:frame], rec_d[:frame], rec_u[:frame], rec_w[:frame], rec_Wu[:frame], rec_Ww[:frame],
            rec_st[:frame], rec_lap[:frame], rec_h[:frame], ev[:nev], fin_t)


@njit(cache=True)
def dt_const():
    return 1.0 / 1200.0


@njit(cache=True)
def G_():
    return 200.0


@njit(cache=True)
def MU_ROAD_():
    return 0.35


GATE_S = None


def grid_slots(n):
    """Two columns packed behind the start gate at the foot of the grid, pole position at the front left."""
    front = T.GRID_S0 + 27.0
    s0 = np.array([front - 2.02 * (k // 2) - (0.0 if k % 2 == 0 else 0.0) for k in range(n)])
    d0 = np.array([(1.05 if k % 2 == 0 else -1.05) for k in range(n)])
    return s0, d0


def simulate(order, kdrag, crr, n_laps, seed, t_go=1.0, t_end=600.0, bump_rate=2.0, bump_amp=1.6,
             kick=None, solo=False, frames_cap=None, st0=None, release=None, hop_rate=0.05, rec_fps=30):
    """order: marble index per grid slot. Returns a dict of per-frame arrays indexed by marble id."""
    kap, ty, ly, dmax = track_arrays()
    nm = len(kdrag)
    s0g, d0g = grid_slots(len(order))
    s0 = np.zeros(nm)
    d0 = np.zeros(nm)
    for slot, m in enumerate(order):
        if m < 0:
            continue
        s0[m] = s0g[slot]
        d0[m] = d0g[slot]
    kl, ka, kw, kf, kwho = (-1, 0.0, 0.0, 1.0, -1) if kick is None else kick
    cap = frames_cap or int(t_end * rec_fps) + 10
    rec_sub = int(round(1200 / rec_fps))
    out = run(kap, ty, ly, dmax, T.DS, T.LENGTH, T.FINISH_S, s0, d0, np.asarray(kdrag, float),
              np.asarray(crr, float), n_laps, t_go, t_end, seed, bump_rate, bump_amp, kl, ka, kw, kf, kwho, solo,
              LIFT_PICK, LIFT_V, LIFT_H, EXIT_U, cap,
              np.zeros(nm, np.int64) if st0 is None else np.asarray(st0, np.int64),
              np.full(nm, -1.0) if release is None else np.asarray(release, float), hop_rate,
              T.SEC_START["lastchance"] - 15.0, T.SEC_START["lastchance"] - 30.0, T.FINISH_S, rec_sub)
    keys = ["s", "d", "u", "w", "Wu", "Ww", "st", "lap", "h", "ev", "fin_t"]
    return dict(zip(keys, out))


if __name__ == "__main__":
    import time
    rng = np.random.default_rng(3)
    nm = 16
    kd = K_DRAG * (1 + 0.05 * rng.standard_normal(nm))
    cr = C_RR * (1 + 0.08 * rng.standard_normal(nm))
    t0 = time.time()
    r = simulate(list(range(nm)), kd, cr, 3, seed=1, t_end=120)
    print("sim", time.time() - t0, "frames", len(r["s"]))
    ev = r["ev"]
    laps = ev[ev[:, 1] == 2]
    for e in laps[:40]:
        print(f"t={e[0]:6.2f} marble {int(e[2]):2d} lap {int(e[3])} speed {e[4]:5.1f}")
    print("finish", np.round(r["fin_t"], 2))
    sp = r["u"][r["st"] == 1]
    print("speed pct", np.percentile(sp, [5, 25, 50, 75, 95]).round(1))
    # speed profile vs s for marble 0, lap 2
    s = r["s"][:, 0]
    u = r["u"][:, 0]
    for sec, s0 in T.SEC_START.items():
        sel = (np.abs(s - s0) < 2) & (r["lap"][:, 0] == 1)
        if sel.any():
            print(f"{sec:11s} u={u[sel].mean():5.1f}")
