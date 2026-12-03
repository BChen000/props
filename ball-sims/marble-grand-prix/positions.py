"""Turns the race simulation into per-frame marble centres, visibility and orientation (150 fps).

build/race.npz: pos (F,17,3), vis (F,17), quat (F,17,4: local->world), plus the raw sim arrays and events.
"""
import math
import os

import numpy as np

import track as T
import sim
import final_race as F
import marbles as MB

REC_FPS = 150
HOP_T = 0.2


def hop_curve(ev, nf, nm):
    h = np.zeros((nf, nm), np.float32)
    for e in ev:
        kind = int(e[1])
        if kind not in (3, 5):
            continue
        i = int(e[2])
        t0 = e[0]
        amp = 1.5 if kind == 3 else 0.5 + 3.0 * (1 - e[4])
        dur = 0.32 if kind == 3 else HOP_T
        f0 = int(t0 * REC_FPS)
        f1 = min(nf, int((t0 + dur) * REC_FPS) + 1)
        for f in range(f0, f1):
            tau = f / REC_FPS - t0
            if 0 <= tau <= dur:
                h[f, i] = max(h[f, i], amp * math.sin(math.pi * tau / dur))
    return h


def build(r, out):
    s, d, st, Wu, Ww, lift = r["s"], r["d"], r["st"], r["Wu"], r["Ww"], r["h"]
    nf, nm = s.shape
    hop = hop_curve(r["ev"], nf, nm)
    s0g, d0g = sim.grid_slots(16)
    pos = np.zeros((nf, nm, 3), np.float32)
    vis = np.zeros((nf, nm), bool)
    on = (st == 1) | (st == 2) | (st == 0)
    ss = np.where(st == 0, 0, s)
    for i in range(nm):
        m = on[:, i]
        if m.any():
            pos[m, i] = T.point(s[m, i], d[m, i], T.R + hop[m, i])
        tub = st[:, i] == 3
        if tub.any():
            pos[tub, i, 0] = T.LIFT_XZ[0]
            pos[tub, i, 2] = T.LIFT_XZ[1]
            pos[tub, i, 1] = T.LIFT_BOT + T.R + lift[tub, i]
        vis[:, i] = on[:, i] | tub
    # orientation: integrate the rolling spin
    quat = np.zeros((nf, nm, 4), np.float32)
    rng = np.random.default_rng(4)
    q = np.zeros((nm, 4))
    for i in range(nm):
        a = rng.normal(size=3)
        q[i] = MB.qaxis(a, rng.uniform(0, 2 * math.pi))
    dt = 1.0 / REC_FPS
    tube_axis = rng.normal(size=(nm, 3))
    for f in range(nf):
        quat[f] = q
        sf = s[f]
        tan = T.interp(T.TAN, sf)
        lat = T.interp(T.LAT, sf)
        up = T.interp(T.UP, sf)
        v = Wu[f][:, None] * tan + Ww[f][:, None] * lat
        om = np.cross(up, v) / T.R
        for i in range(nm):
            if st[f, i] in (1, 2):
                w = om[i]
            elif st[f, i] == 3:
                w = tube_axis[i] * 2.0
            else:
                continue
            ang = np.linalg.norm(w) * dt
            if ang > 1e-9:
                q[i] = MB.qmul(MB.qaxis(w, ang), q[i])
                q[i] /= np.linalg.norm(q[i])
    np.savez_compressed(out, pos=pos, vis=vis, quat=quat, s=s.astype(np.float32), d=d.astype(np.float32),
                        u=r["u"].astype(np.float32), st=st.astype(np.int8), lap=r["lap"].astype(np.int16),
                        lift=lift.astype(np.float32), ev=r["ev"], fin_t=r["fin_t"], hop=hop)
    return pos, vis, quat


def race_run():
    r0 = F.run()
    te = F.last_exit_all(r0)
    return F.run(release=te + 3.0, rec_fps=REC_FPS), te + 3.0


def tour_run():
    """The pace marble alone: one recon lap from the tube top (the track tour)."""
    kd, cr = F.params()
    st0 = np.full(17, 5, np.int64)
    rel = np.full(17, -1.0)
    rel[16] = 0.5
    return sim.simulate(list(range(16)) + [-1], kd, cr, 1, seed=7, t_end=34.0, st0=st0, release=rel,
                        rec_fps=REC_FPS, bump_rate=0.0, hop_rate=0.0)


if __name__ == "__main__":
    import time
    os.makedirs("build", exist_ok=True)
    t = time.time()
    r, rel = race_run()
    print("race sim", round(time.time() - t, 1), "pace release", round(rel, 2))
    build(r, "build/race.npz")
    print("race positions", round(time.time() - t, 1))
    tr = tour_run()
    build(tr, "build/tour.npz")
    ev = tr["ev"]
    print("tour: lap line at", ev[ev[:, 1] == 2][:, 0] if len(ev) else None, "frames", len(tr["s"]))
    print("done", round(time.time() - t, 1))
