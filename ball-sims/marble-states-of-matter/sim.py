"""Solid, liquid, gas: a 2D particle model of marbles standing in for molecules, in a thin glass tank that a heater
warms and then cools from below.

Each marble is a hard ball (a stiff contact spring, so two marbles overlap by at most ~2% of a diameter) with a
short-range pull towards its neighbours, like molecules: a smooth well, deepest at a centre distance of R0, that
fades to nothing by R0 + PULL_W. Gravity pulls everything down. A thermostat (velocity rescaling towards the
target temperature, plus a little random noise) stands in for the heater; the target follows SCHEDULE. Cold, the
marbles sit in a hexagonal crystal and jiggle in place; warmer, the crystal falls apart into a sloshing puddle;
hot, they fly apart and fill the tank; cooled down, they rain back into a puddle and freeze into a crystal again.

    python3 sim.py            -> build/sim.npz (positions per frame, temperature, collisions), a summary per second
    python3 sim.py --preview  -> also build/sim_preview.mp4: a fast flat preview of the sim, 360x640

Units: marble radius = 1, seconds; mass 1; temperature in units of speed^2 (mean kinetic energy per marble).
"""
import math
import os
import sys

import numpy as np
from numba import njit

HERE = os.path.dirname(os.path.abspath(__file__))

# ===================================================================== SETTINGS
ROWS = 6                        # the crystal: rows of 10 and 9 marbles, one colour per row
ROW_LONG = 10
R0 = 2.08                       # centre distance where the pull is deepest (a 0.08 gap: the crystal can jiggle)
W_IN = 0.40                     # the well's inner wall: from R0 down to R0 - W_IN (stiffness of the jiggle)
W_OUT = 1.00                    # the pull fades to nothing at R0 + W_OUT
EPS = float(os.environ.get("SIM_EPS", "120"))              # depth of the pull between two marbles
EPS_FLOOR = float(os.environ.get("SIM_EPS_FLOOR", "350"))  # the floor pulls too: the puddle spreads out on it
EPS_WALL = float(os.environ.get("SIM_EPS_WALL", "120"))    # and the side walls, a little, like water
TANK_W = 20.85                  # inside width (a row of 10 at R0 fits with a hair to spare)
TANK_H = 32.0                   # inside height
G = float(os.environ.get("SIM_G", "25"))                   # gravity
K_CORE = 1.5e6                  # contact stiffness, marble on marble and marble on the tank
FPS = 30
SUB = 360                       # integration steps per frame
TAU = 0.30                      # thermostat time (s)
GAMMA = 0.25                    # random kicks (1/s), so the crystal doesn't move in lockstep
SEED = int(os.environ.get("SIM_SEED", "9"))
# the heater: target temperature keyframes (t, T); linear in between
SCHEDULE = [(0.0, 9.0), (1.8, 9.0), (6.8, 76.0), (10.2, 76.0), (13.6, 505.0), (17.6, 505.0), (21.0, 76.0),
            (22.2, 54.0), (23.4, 31.0), (26.0, 25.0), (27.0, 3.6), (29.5, 1.8)]
DURATION = 29.5
# ================================================================= END SETTINGS


T_SCALE = float(os.environ.get("SIM_T_SCALE", "1"))   # scales every temperature in SCHEDULE


def target_T(t):
    ts = [k[0] for k in SCHEDULE]
    Ts = [k[1] * T_SCALE for k in SCHEDULE]
    return float(np.interp(t, ts, Ts))


def crystal():
    """Rows of ROW_LONG and ROW_LONG - 1 marbles, packed at R0, resting on the floor; row 0 at the bottom."""
    pos, row = [], []
    dy = R0 * math.sqrt(3) / 2
    for k in range(ROWS):
        n = ROW_LONG if k % 2 == 0 else ROW_LONG - 1
        x0 = -(n - 1) * R0 / 2
        for i in range(n):
            pos.append((x0 + i * R0, 1.0 + k * dy))
            row.append(k)
    return np.array(pos, np.float64), np.array(row)


@njit
def forces(x, f, epot_out):
    n = x.shape[0]
    hw = TANK_W / 2
    for i in range(n):
        f[i, 0] = 0.0
        f[i, 1] = -G
    ep = 0.0
    for i in range(n):
        for j in range(i + 1, n):
            dx = x[j, 0] - x[i, 0]
            dy = x[j, 1] - x[i, 1]
            r2 = dx * dx + dy * dy
            if r2 > (R0 + W_OUT) ** 2:
                continue
            r = math.sqrt(r2)
            fr = 0.0                                   # force on j along +r (positive = push apart)
            if r < 2.0:
                fr += K_CORE * (2.0 - r)
                ep += 0.5 * K_CORE * (2.0 - r) ** 2
            # the pull: V = -EPS (1 - u^2)^2, u = (R0 - r) / W_IN inside R0 and (r - R0) / W_OUT outside
            if r < R0:
                u = (R0 - r) / W_IN
                if u < 1.0:
                    fr += 4.0 * EPS * u * (1 - u * u) / W_IN
                    ep += -EPS * (1 - u * u) ** 2
            else:
                u = (r - R0) / W_OUT
                if u < 1.0:
                    fr -= 4.0 * EPS * u * (1 - u * u) / W_OUT
                    ep += -EPS * (1 - u * u) ** 2
            fx = fr * dx / r
            fy = fr * dy / r
            f[j, 0] += fx
            f[j, 1] += fy
            f[i, 0] -= fx
            f[i, 1] -= fy
    for i in range(n):
        if x[i, 0] < -hw + 1.0:
            f[i, 0] += K_CORE * (-hw + 1.0 - x[i, 0])
        if x[i, 0] > hw - 1.0:
            f[i, 0] -= K_CORE * (x[i, 0] - hw + 1.0)
        if x[i, 1] < 1.0:
            f[i, 1] += K_CORE * (1.0 - x[i, 1])
        if x[i, 1] > TANK_H - 1.0:
            f[i, 1] -= K_CORE * (x[i, 1] - TANK_H + 1.0)
        ep += G * x[i, 1]
        # the pull of the floor and the side walls: the same well, centred R0 / 2 from the surface
        fy, e = wall_pull(x[i, 1], EPS_FLOOR)
        f[i, 1] += fy
        ep += e
        fx, e = wall_pull(x[i, 0] + hw, EPS_WALL)
        f[i, 0] += fx
        ep += e
        fx, e = wall_pull(hw - x[i, 0], EPS_WALL)
        f[i, 0] -= fx
        ep += e
    epot_out[0] = ep


@njit
def wall_pull(d, eps):
    """Force away from a surface (positive = push off) and energy, for a marble centre d from it."""
    d0 = R0 / 2
    if d < d0:
        u = (d0 - d) / W_IN
        if u < 1.0:
            return 4.0 * eps * u * (1 - u * u) / W_IN, -eps * (1 - u * u) ** 2
        return 0.0, 0.0
    u = (d - d0) / W_OUT
    if u < 1.0:
        return -4.0 * eps * u * (1 - u * u) / W_OUT, -eps * (1 - u * u) ** 2
    return 0.0, 0.0


@njit
def run_frame(x, v, f, T0, dt, nsub, noise, contact, ev_out, n_ev, t0):
    """nsub velocity-Verlet steps with the thermostat. Records contacts as they start: (t, i, j, speed); j = -1 for
    a wall or the floor, -2 for the ceiling."""
    n = x.shape[0]
    hw = TANK_W / 2
    ep = np.zeros(1)
    for s in range(nsub):
        for i in range(n):
            v[i, 0] += 0.5 * dt * f[i, 0]
            v[i, 1] += 0.5 * dt * f[i, 1]
            x[i, 0] += dt * v[i, 0]
            x[i, 1] += dt * v[i, 1]
        forces(x, f, ep)
        for i in range(n):
            v[i, 0] += 0.5 * dt * f[i, 0]
            v[i, 1] += 0.5 * dt * f[i, 1]
        # thermostat: rescale towards T0, plus a little Langevin noise
        ke = 0.0
        for i in range(n):
            ke += 0.5 * (v[i, 0] ** 2 + v[i, 1] ** 2)
        T = ke / n
        lam = math.sqrt(max(0.0, 1.0 + (dt / TAU) * (T0 / max(T, 1e-6) - 1.0)))
        sg = math.sqrt(2.0 * GAMMA * T0 * dt)
        for i in range(n):
            v[i, 0] = v[i, 0] * lam * (1 - GAMMA * dt) + sg * noise[s, i, 0]
            v[i, 1] = v[i, 1] * lam * (1 - GAMMA * dt) + sg * noise[s, i, 1]
        # contacts that start in this step
        for i in range(n):
            for j in range(i + 1, n):
                dx = x[j, 0] - x[i, 0]
                dy = x[j, 1] - x[i, 1]
                r2 = dx * dx + dy * dy
                touching = r2 < 4.0
                if touching and not contact[i, j]:
                    r = math.sqrt(r2)
                    vn = -((v[j, 0] - v[i, 0]) * dx + (v[j, 1] - v[i, 1]) * dy) / r
                    if n_ev[0] < ev_out.shape[0]:
                        k = n_ev[0]
                        ev_out[k, 0] = t0 + s * dt
                        ev_out[k, 1] = i
                        ev_out[k, 2] = j
                        ev_out[k, 3] = vn
                        n_ev[0] += 1
                contact[i, j] = touching
            side = (x[i, 0] < -hw + 1.0) or (x[i, 0] > hw - 1.0)
            floor = x[i, 1] < 1.0
            top = x[i, 1] > TANK_H - 1.0
            w = side or floor or top
            if w and not contact[i, i]:
                if n_ev[0] < ev_out.shape[0]:
                    k = n_ev[0]
                    ev_out[k, 0] = t0 + s * dt
                    ev_out[k, 1] = i
                    ev_out[k, 2] = -2 if top else -1
                    vx = abs(v[i, 0]) if side else 0.0
                    vy = abs(v[i, 1]) if (floor or top) else 0.0
                    ev_out[k, 3] = max(vx, vy)
                    n_ev[0] += 1
            contact[i, i] = w
    return T


def simulate(duration=DURATION, verbose=True):
    rng = np.random.default_rng(SEED)
    x, row = crystal()
    n = len(x)
    v = rng.standard_normal((n, 2)) * math.sqrt(target_T(0.0))
    f = np.zeros_like(x)
    forces(x, f, np.zeros(1))
    contact = np.zeros((n, n), np.bool_)
    nf = int(round(duration * FPS))
    dt = 1.0 / (FPS * SUB)
    P = np.zeros((nf, n, 2))
    Tm = np.zeros(nf)
    evs = []
    ev_buf = np.zeros((20000, 4))
    for fr in range(nf):
        t = fr / FPS
        P[fr] = x
        noise = rng.standard_normal((SUB, n, 2))
        n_ev = np.zeros(1, np.int64)
        T0 = target_T(t + 0.5 / FPS)
        run_frame(x, v, f, T0, dt, SUB, noise, contact, ev_buf, n_ev, t)
        Tm[fr] = 0.5 * (v ** 2).sum(1).mean()
        if n_ev[0]:
            evs.append(ev_buf[:n_ev[0]].copy())
        if verbose and fr % FPS == 0:
            print(f"t={t:5.1f}  T0={T0:6.1f}  T={Tm[fr]:6.1f}  {summary(x)}", flush=True)
    ev = np.concatenate(evs) if evs else np.zeros((0, 4))
    return P, Tm, ev, row


def summary(x):
    """Mean height, the highest marble, the share of marbles with 6 close neighbours, the closest pair."""
    d = np.sqrt(((x[:, None] - x[None]) ** 2).sum(-1))
    np.fill_diagonal(d, 99)
    nb = (d < R0 + 0.25).sum(1)
    return (f"mean y {x[:, 1].mean():5.1f}  top {x[:, 1].max():5.1f}  six-fold {np.mean(nb >= 6):.2f}  "
            f"closest {d.min():.3f}")


def preview(P, Tm, row, out):
    """A flat 360x640 preview of the sim with ffmpeg, to judge the phases before any 3D."""
    import subprocess
    from PIL import Image, ImageDraw
    cols = [(150, 80, 220), (50, 110, 235), (60, 190, 90), (245, 205, 50), (245, 140, 40), (230, 60, 60)]
    W, H = 360, 640
    s = 15.0
    ox, oy = W / 2, H - 70
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for fr in range(len(P)):
        im = Image.new("RGB", (W, H), (40, 44, 60))
        dr = ImageDraw.Draw(im)
        hw = TANK_W / 2
        dr.rectangle([ox - hw * s, oy - TANK_H * s, ox + hw * s, oy], outline=(200, 200, 210), width=2)
        T = Tm[fr]
        h = min(1.0, T / 600.0)
        dr.rectangle([W - 22, oy - 300 * h, W - 12, oy], fill=(230, 60, 50))
        for (px, py), k in zip(P[fr], row):
            dr.ellipse([ox + (px - 1) * s, oy - (py + 1) * s, ox + (px + 1) * s, oy - (py - 1) * s], fill=cols[k])
        p.stdin.write(im.tobytes())
    p.stdin.close()
    p.wait()


def main():
    build = os.environ.get("SIM_OUT_DIR", os.path.join(HERE, "build"))
    os.makedirs(build, exist_ok=True)
    P, Tm, ev, row = simulate(verbose="--quiet" not in sys.argv)
    np.savez_compressed(os.path.join(build, "sim.npz"), pos=P, T=Tm, events=ev, row=row)
    d = np.sqrt(((P[:, :, None] - P[:, None]) ** 2).sum(-1))
    d[:, np.arange(P.shape[1]), np.arange(P.shape[1])] = 99
    print(f"{len(P)} frames, {P.shape[1]} marbles, {len(ev)} contacts; closest pair ever {d.min():.3f}")
    if "--preview" in sys.argv:
        preview(P, Tm, row, os.path.join(build, "sim_preview.mp4"))
        print("preview -> build/sim_preview.mp4")


if __name__ == "__main__":
    main()
