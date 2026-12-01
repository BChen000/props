"""Broadcast director: camera coverage of the track, who to follow, which camera to cut to, and the virtual camera
(pan / zoom inside the 2880x1620 canvas) for every output frame.

A shot: dict(cam, v0, v1 (output frames), sim0, rate (sim seconds per output second), focus fn, kind)
"""
import json
import math
import os

import numpy as np

import track as T
import scene
from timing import Race, REC, T_GO, LAPS

OUT_W, OUT_H = 1920, 1080
GW, GH = scene.GW, scene.GH
ZMIN, ZMAX = 1.0, 2.0
S_STEP = 1.0
WIDE_CAMS = {"wide_front", "top_down", "room_wide", "wide_left", "wide_left_t", "wide_back"}
CLOSE_SET = set(scene.CLOSE_CAMS) | {"grid_front", "rainbow_headon", "lastchance", "summit_side", "finish_headon"}


def gbuf_Z(cam):
    return np.fromfile(f"build/g/{cam}_Z.f32", np.float32).reshape(GH, GW)


def coverage(cam):
    """Per track sample (every S_STEP): visibility fraction (3 lateral probes), canvas x, y, marble radius px."""
    path = f"build/cov_{cam}.npz"
    if os.path.exists(path):
        z = np.load(path)
        return {k: z[k] for k in z.files}
    Z = gbuf_Z(cam)
    pos, fwd, right, up = scene.look_at(*scene.CAMS[cam][:2])
    fov = math.radians(scene.CAMS[cam][2])
    th = math.tan(fov / 2)
    foc = (GH / 2) / th
    ss = np.arange(0, T.LENGTH, S_STEP)
    vis = np.zeros(len(ss))
    xs = np.zeros(len(ss))
    ys = np.zeros(len(ss))
    rad = np.zeros(len(ss))
    for k, d in enumerate((-2.0, 0.0, 2.0)):
        p = T.point(ss, np.full(len(ss), d), np.full(len(ss), 1.0))
        dv = p - pos
        zc = dv @ fwd
        nx = (dv @ right) / (zc * th * (GW / GH))
        ny = (dv @ up) / (zc * th)
        x = (nx + 1) * 0.5 * GW
        y = (1 - ny) * 0.5 * GH
        inside = (zc > 1) & (x > GW * 0.04) & (x < GW * 0.96) & (y > GH * 0.05) & (y < GH * 0.95)
        xi = np.clip(x.astype(int), 0, GW - 1)
        yi = np.clip(y.astype(int), 0, GH - 1)
        dist = np.linalg.norm(dv, axis=1)
        zg = np.minimum.reduce([Z[np.clip(yi + oy, 0, GH - 1), np.clip(xi + ox, 0, GW - 1)]
                                for oy in (-2, 0, 2) for ox in (-2, 0, 2)])
        ok = inside & (zg > dist - 1.3)
        vis += ok / 3.0
        if d == 0.0:
            xs, ys = x, y
            rad = np.where(zc > 1, foc / np.maximum(zc, 1e-3), 0)
    # the tube column
    hs = np.arange(0, T.LIFT_TOP - T.LIFT_BOT + 1, 1.0)
    tp = np.stack([np.full(len(hs), T.LIFT_XZ[0]), T.LIFT_BOT + 1 + hs, np.full(len(hs), T.LIFT_XZ[1])], 1)
    dv = tp - pos
    zc = dv @ fwd
    nx = (dv @ right) / (zc * th * (GW / GH))
    ny = (dv @ up) / (zc * th)
    tx = (nx + 1) * 0.5 * GW
    ty = (1 - ny) * 0.5 * GH
    tin = (zc > 1) & (tx > GW * 0.04) & (tx < GW * 0.96) & (ty > GH * 0.05) & (ty < GH * 0.95)
    out = dict(vis=vis, x=xs, y=ys, rad=rad, tube_vis=tin.astype(float), tube_x=tx, tube_y=ty,
               tube_rad=np.where(zc > 1, foc / np.maximum(zc, 1e-3), 0))
    np.savez(path, **out)
    return out


def available_cams():
    return [c for c in scene.CAMS if os.path.exists(f"build/g/{c}_I.u8")]


class Director:
    def __init__(self, race: Race, cams=None):
        self.r = race
        self.z = race.z
        self.cams = cams or available_cams()
        self.cov = {c: coverage(c) for c in self.cams}

    # ------------------------------------------------------------ marble state helpers
    def mstate(self, t, i):
        f = self.r.fi(t)
        return int(self.r.st[f, i]), float(self.r.s[f, i]), float(self.r.lift[f, i])

    def cam_score_at(self, cam, t, i, mode="medium"):
        """0 if marble i is not covered by cam at time t (or not at the scale `mode` wants), else (0, 1]."""
        st, s, lift = self.mstate(t, i)
        cv = self.cov[cam]
        if st in (1, 2, 0):
            k = int(np.clip(s / S_STEP, 0, len(cv["vis"]) - 1))
            v = cv["vis"][k]
            r = cv["rad"][k]
        elif st == 3:
            k = int(np.clip(lift, 0, len(cv["tube_vis"]) - 1))
            v = cv["tube_vis"][k]
            r = cv["tube_rad"][k]
        else:
            return 0.0
        if v < 0.67:
            return 0.0
        r1 = r * (OUT_W / GW)               # marble radius in output px at zoom 1
        if mode == "far":
            return 1.0 if cam in WIDE_CAMS else 0.0
        if mode == "close":
            if r1 * 2.0 < 44.0:
                return 0.0
            return float(np.clip((r1 - 22.0) / 30.0, 0.3, 1.0))
        r_out = r1 * ZMAX
        q = np.clip((r_out - 3.0) / 9.0, 0, 1) * np.clip((60.0 - r_out) / 30.0, 0, 1)
        return float(max(q, 0.05))

    def coverage_run(self, cam, t0, i, rate=1.0, tmax=7.0, fps=10, lead_in=1.2, mode="medium"):
        """(useful length in output seconds, mean quality, seconds before the marble enters the frame).
        The marble may enter up to lead_in seconds after the cut (the camera is pre-positioned)."""
        n = int(tmax * fps)
        k0 = None
        qs = []
        for k in range(n):
            q = self.cam_score_at(cam, t0 + k / fps * rate, i, mode)
            if k0 is None:
                if q > 0:
                    k0 = k
                    qs.append(q)
                elif k / fps > lead_in:
                    break
            else:
                if q <= 0:
                    break
                qs.append(q)
        if k0 is None:
            return 0.0, 0.0, 0.0
        return (k0 + len(qs)) / fps, float(np.mean(qs)), k0 / fps

    # ------------------------------------------------------------ shots
    def plan(self, v_start, sim0, sim1, rate, focus_fn, fps=30, forced=(), min_len=2.2, max_len=5.5,
             wide_every=38.0, avoid=()):
        """Greedy shot list for sim time [sim0, sim1) played at `rate` (sim s per output s).
        focus_fn(t) -> (marble, group list). forced: [(sim_t0, sim_t1, cam)]"""
        shots = []
        t = sim0
        v = v_start
        recent = []
        last_wide = sim0 - wide_every * 0.6
        while t < sim1 - 0.6 * rate / fps:
            fc = [f for f in forced if f[0] <= t + 1e-6 < f[1]]
            if fc:
                f0, f1, cam = fc[0]
                dur_sim = f1 - t
                kind = "forced"
            else:
                m, grp = focus_fn(t)
                best = None
                for cam in self.cams:
                    if cam in avoid:
                        continue
                    if cam in WIDE_CAMS:
                        if t - last_wide < wide_every:
                            continue
                        dur, q, k0 = min(max_len, 4.0), 0.5, 0.0
                    else:
                        dur, q, k0 = self.coverage_run(cam, t, m, rate, tmax=max_len + 0.5)
                    if dur - k0 <= 0.5:
                        continue
                    pen = 0.8 * k0
                    if recent and cam == recent[-1]:
                        pen += 10
                    if cam in recent[-4:]:
                        pen += 1.5
                    score = min(dur, max_len) * 0.6 + q * 2.0 - pen + (1.5 if cam in WIDE_CAMS else 0)
                    if best is None or score > best[0]:
                        best = (score, cam, dur)
                if best is None:
                    cam, dur = "wide_front", 3.0
                else:
                    _, cam, dur = best
                if cam in WIDE_CAMS:
                    last_wide = t
                dur = float(np.clip(dur + 0.25, min_len, max_len))
                dur_sim = dur * rate
                # stop early at the next forced shot; absorb tiny leftovers
                nxt = [f[0] for f in forced if f[0] > t]
                if nxt:
                    dur_sim = min(dur_sim, min(nxt) - t)
                    if min(nxt) - t - dur_sim < 0.7 * rate:
                        dur_sim = min(nxt) - t
                if sim1 - t - dur_sim < 0.7 * rate:
                    dur_sim = sim1 - t
                kind = "auto"
            dur_sim = min(dur_sim, sim1 - t)
            nfr = max(1, int(round(dur_sim / rate * fps)))
            shots.append(dict(cam=cam, v0=v, v1=v + nfr, sim0=t, rate=rate, kind=kind))
            recent.append(cam)
            t += nfr / fps * rate
            v += nfr
        return shots

    # ------------------------------------------------------------ shots with a close / far rhythm
    PATTERN = ("far", "close", "close", "medium", "close", "far", "close", "medium", "close", "close")
    LENS = {"far": (2.8, 3.8), "close": (1.7, 3.0), "medium": (2.2, 3.6)}
    FALLBACK = {"close": ("close", "medium", "far"), "medium": ("medium", "close", "far"), "far": ("far", "medium")}

    def plan_rhythm(self, v_start, sim0, sim1, rate, focus_fn, fps=30, forced=(), avoid=(), lens=None,
                    pattern=None, slot0=0):
        """Like plan(), but every auto shot has a scale (far / close / medium) taken from PATTERN so that close-ups
        and far-away views alternate. Shots carry 'scale' and 'focus' for the virtual camera."""
        lens = lens or self.LENS
        pattern = pattern or self.PATTERN
        shots = []
        t = sim0
        v = v_start
        recent = []
        slot = slot0
        while t < sim1 - 0.6 * rate / fps:
            fc = [f for f in forced if f[0] <= t + 1e-6 < f[1]]
            scale = None
            grp = None
            if fc:
                f0, f1, cam = fc[0]
                dur_sim = f1 - t
                kind = "forced"
            else:
                m, grp = focus_fn(t)
                want = pattern[slot % len(pattern)]
                best = None
                cands = [m] + [g for g in grp if g != m]
                if hasattr(self.r, "order") and len(cands) < 6:
                    for o in self.r.order(t)[:6]:
                        if o not in cands:
                            cands.append(o)
                for cls in self.FALLBACK[want]:
                    lo, hi = lens[cls]
                    for cam in self.cams:
                        if cam in avoid or (cls == "far") != (cam in WIDE_CAMS):
                            continue
                        if cls == "far" and cam in recent[-6:]:
                            continue
                        who = cands if cls == "close" else [m]
                        for wi, mm in enumerate(who):
                            dur, q, k0 = self.coverage_run(cam, t, mm, rate, tmax=hi + 0.6, mode=cls,
                                                           lead_in=0.4 if cls == "far" else 1.0)
                            if dur - k0 < (1.0 if cls == "close" else 1.6):
                                continue
                            pen = 0.9 * k0 + 0.35 * wi
                            if recent and cam == recent[-1]:
                                pen += 10
                            if cam in recent[-4:]:
                                pen += 1.6
                            bonus = 0.8 if (cls == "close" and cam in CLOSE_SET) else 0.0
                            score = min(dur, hi) * 0.6 + q * 2.0 - pen + bonus
                            if best is None or score > best[0]:
                                best = (score, cam, dur, cls, mm)
                    if best is not None:
                        break
                if best is None:
                    fars = [c for c in self.cams if c in WIDE_CAMS and c not in avoid]
                    fars.sort(key=lambda c: max([i for i, r_ in enumerate(recent) if r_ == c], default=-1))
                    cam, dur, scale = fars[0], 3.0, "far"
                    focus_m = m
                else:
                    _, cam, dur, scale, focus_m = best
                if focus_m != m:
                    grp = [focus_m]
                lo, hi = lens[scale]
                dur = float(np.clip(dur + 0.2, lo, hi))
                dur_sim = dur * rate
                nxt = [f[0] for f in forced if f[0] > t]
                if nxt:
                    dur_sim = min(dur_sim, min(nxt) - t)
                    if min(nxt) - t - dur_sim < 0.7 * rate:
                        dur_sim = min(nxt) - t
                if sim1 - t - dur_sim < 0.7 * rate:
                    dur_sim = sim1 - t
                kind = "auto"
                slot += 1
            dur_sim = min(dur_sim, sim1 - t)
            nfr = max(1, int(round(dur_sim / rate * fps)))
            sh = dict(cam=cam, v0=v, v1=v + nfr, sim0=t, rate=rate, kind=kind)
            if scale:
                sh["scale"] = scale
                if scale == "close" and grp:
                    sh["focus"] = [int(grp[0])]
            shots.append(sh)
            recent.append(cam)
            t += nfr / fps * rate
            v += nfr
        return shots



# ---------------------------------------------------------------- virtual camera
def project_many(cam, P):
    pos, fwd, right, up = scene.look_at(*scene.CAMS[cam][:2])
    th = math.tan(math.radians(scene.CAMS[cam][2]) / 2)
    dv = P - pos
    zc = dv @ fwd
    nx = (dv @ right) / (zc * th * (GW / GH))
    ny = (dv @ up) / (zc * th)
    return (nx + 1) * 0.5 * GW, (1 - ny) * 0.5 * GH, zc


def vcam_track(cam, pts_fn, frames, fps=30, zbias=1.0, zmax=ZMAX, smooth=0.45, push=0.0, margin=(220, 200),
               rmax=None, xbias=0.0):
    """Crop rectangles (cx, cy, z) per frame. pts_fn(k) -> (N,3) points of interest with weights (N,)."""
    out = []
    cx = cy = zz = None
    vx = vy = vz = 0.0
    w0 = 2 * math.pi / max(smooth, 1e-3)
    dt = 1.0 / fps
    for k in range(frames):
        P, wts = pts_fn(k)
        if P is None or len(P) == 0:
            tx, ty, tz = GW / 2, GH / 2, 1.0
        else:
            x, y, zc = project_many(cam, P)
            ok = zc > 1
            if not ok.any():
                tx, ty, tz = GW / 2, GH / 2, 1.0
            else:
                x, y, w_ = x[ok], y[ok], wts[ok]
                core = w_ >= 0.5 * w_.max()
                x, y, w_ = x[core], y[core], w_[core]
                tx = float((x * w_).sum() / w_.sum())
                ty = float((y * w_).sum() / w_.sum())
                bw = max(x.max() - x.min(), 40) + margin[0]
                bh = max(y.max() - y.min(), 40) + margin[1]
                tz = min(GW / (bw * 1.9), GH / (bh * 1.9), zmax) * zbias
                if rmax is not None:
                    r1 = float(np.median(rmax(P[ok][core])))
                    if r1 > 1e-3:
                        tz = min(tz, max(ZMIN, rmax.limit / r1))
        tz = float(np.clip(tz + push * k / max(frames - 1, 1), ZMIN, zmax))
        if cx is None:
            cx, cy, zz = tx, ty, tz
        else:
            # critically damped spring
            for (val, vel, tgt, idx) in ((cx, vx, tx, 0), (cy, vy, ty, 1), (zz, vz, tz, 2)):
                a = w0 * w0 * (tgt - val) - 2 * w0 * vel
                vel += a * dt
                val += vel * dt
                if idx == 0:
                    cx, vx = val, vel
                elif idx == 1:
                    cy, vy = val, vel
                else:
                    zz, vz = val, vel
        zc_ = float(np.clip(zz, ZMIN, zmax))
        w, h = GW / zc_, GH / zc_
        ccx = float(np.clip(cx - xbias * w, w / 2, GW - w / 2))
        ccy = float(np.clip(cy - h * 0.04, h / 2, GH - h / 2))
        out.append((ccx, ccy, zc_))
    return out
