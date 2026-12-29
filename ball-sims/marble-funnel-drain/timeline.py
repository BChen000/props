"""Marble Funnel Drain timeline: sim time <-> video time (slow motion), the camera path, marble positions per frame.

The playback speed is eased between the points in settings.SPEED, and the video runs from sim time T0 to T_END.
The camera holds between equal neighbouring keys in settings.KEYS and eases between different ones (log distance,
smootherstep). The coloured marbles are picked from the drain order: 1st place is the last marble into the hole.
"""
import math

import numpy as np

import numba as nb

import settings as S

FPS = S.FPS


def ss5(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * u * (u * (u * 6 - 15) + 10)


def speed(t):
    for k in range(len(S.SPEED) - 1):
        t0, v0 = S.SPEED[k]; t1, v1 = S.SPEED[k + 1]
        if t0 <= t <= t1:
            return v0 + (v1 - v0) * ss5((t - t0) / (t1 - t0))
    return S.SPEED[-1][1]


TG = np.arange(0, S.T_END + 1e-9, 0.0005)
VG = np.array([speed(t) for t in TG])
TAU = np.concatenate([[0.0], np.cumsum(np.diff(TG) / (0.5 * (VG[1:] + VG[:-1])))])
TAU0 = float(np.interp(S.T0, TG, TAU))
TAU = TAU - TAU0
VLEN = float(TAU[-1])
NFR = int(math.floor(VLEN * FPS))


def sim_t(tv):
    return float(np.interp(tv, TAU, TG))


def vid_t(ts):
    return np.interp(ts, TG, TAU)


KEYS = [(t, S.SHOTS[name]) for t, name in S.KEYS]
KV = [float(vid_t(k[0])) for k in KEYS]


FOLLOW = None          # set by Episode for shots with "follow": sim time -> the followed marble's smoothed (x, y, z)


def aimed(shot, tv):
    """A shot with follow=(dx, dy, dz) aims at the followed marble plus that offset; other shots are fixed."""
    if "follow" not in shot or FOLLOW is None:
        return shot
    return dict(shot, T=tuple(p + d for p, d in zip(FOLLOW(sim_t(tv)), shot["follow"])))


def cam_spec(tv):
    for k in range(len(KEYS) - 1):
        if KV[k] <= tv <= KV[k + 1]:
            A = KEYS[k][1]; B = KEYS[k + 1][1]
            if A is B:
                return aimed(A, tv)
            A, B = aimed(A, tv), aimed(B, tv)
            u = ss5((tv - KV[k]) / (KV[k + 1] - KV[k]))
            out = {}
            out['T'] = tuple(a + (b - a) * u for a, b in zip(A['T'], B['T']))
            out['D'] = math.exp(math.log(A['D']) + (math.log(B['D']) - math.log(A['D'])) * u)
            for key in ('yaw', 'elev', 'hf'):
                out[key] = A[key] + (B[key] - A[key]) * u
            ku = u ** 1.6 if B['kd'] > A['kd'] else 1 - (1 - u) ** 1.6
            out['kd'] = A['kd'] + (B['kd'] - A['kd']) * ku
            return out
    return KEYS[0][1] if tv <= KV[0] else KEYS[-1][1]


def camera_moves(max_len=2.5):
    """Video-time windows of the quick camera moves (for whooshes); slow push-ins are left out."""
    out = []
    for k in range(len(KEYS) - 1):
        if KEYS[k][1] is not KEYS[k + 1][1] and KV[k + 1] - KV[k] <= max_len:
            out.append((KV[k], KV[k + 1]))
    return out


@nb.njit(cache=False)
def roll_poses(RX, RY, RS, q0, s0, s1, dep, sig, rh):
    """Every marble's orientation at every recorded moment, as unit quaternions: it rolls without slipping on the
    board, so a step dp turns it by |dp| / R about normal x dp."""
    nr, n = RX.shape
    Q = np.zeros((nr, n, 4), np.float32)
    for b in range(n):
        w, x, y, z = q0[b, 0], q0[b, 1], q0[b, 2], q0[b, 3]
        Q[0, b, 0] = w; Q[0, b, 1] = x; Q[0, b, 2] = y; Q[0, b, 3] = z
        lx = 0.0; ly = 0.0
        for i in range(1, nr):
            if RS[i, b] != 0 and RS[i - 1, b] == RS[i, b]:
                dx = RX[i, b] - RX[i - 1, b]; dy = RY[i, b] - RY[i - 1, b]
                if RS[i, b] == 1:
                    lx = dx; ly = dy
                else:
                    dx = lx; dy = ly                  # falling: keeps its spin
                px = RX[i, b]; py = RY[i, b]
                r = math.sqrt(px * px + py * py) + 1e-9
                rr = max(r, rh)
                s = s0 + s1 * rr + 2.0 * dep * rr / (sig * sig) * math.exp(-(rr / sig) ** 2)
                dz = s * (px * dx + py * dy) / r
                nx = -s * px / r; ny = -s * py / r
                nn = math.sqrt(nx * nx + ny * ny + 1.0)
                nx /= nn; ny /= nn; nz = 1.0 / nn
                vx = ny * dz - nz * dy; vy = nz * dx - nx * dz; vz = nx * dy - ny * dx
                a = math.sqrt(vx * vx + vy * vy + vz * vz)
                if a > 1e-9:
                    h = math.sin(0.5 * a) / a
                    cw = math.cos(0.5 * a); cx = vx * h; cy = vy * h; cz = vz * h
                    w, x, y, z = (cw * w - cx * x - cy * y - cz * z, cw * x + cx * w + cy * z - cz * y,
                                  cw * y - cx * z + cy * w + cz * x, cw * z + cx * y - cy * x + cz * w)
                    m = 1.0 / math.sqrt(w * w + x * x + y * y + z * z)
                    w *= m; x *= m; y *= m; z *= m
            Q[i, b, 0] = w; Q[i, b, 1] = x; Q[i, b, 2] = y; Q[i, b, 3] = z
    return Q


def contacts(ep, step=6):
    """[(sim time, pairs of touching marbles)] every `step` recorded moments."""
    from scipy.spatial import cKDTree
    out = []
    for i in range(0, ep.NREC, step):
        on = np.where(ep.RS[i] == 1)[0]
        if len(on) > 1:
            pr = cKDTree(np.stack([ep.RX[i, on], ep.RY[i, on]], 1)).query_pairs(2.08, output_type="ndarray")
            out.append((i / ep.HZ, on[pr]))
    return out


def spread(con, n, zero, seed, incubate, rate):
    rng = np.random.default_rng(seed)
    sick = np.full(n, np.inf)
    sick[zero] = -1.0
    last = 0.0
    for t, pr in con:
        dt, last = t - last, t
        if not len(pr):
            continue
        a, b = pr[:, 0], pr[:, 1]
        hit = rng.random(len(pr)) < 1 - math.exp(-rate * dt)
        for x, y in ((a, b), (b, a)):
            k = hit & (sick[x] + incubate < t) & np.isinf(sick[y])
            sick[y[k]] = t
    return sick


def hue_turn(c, turn, sat=1.0):
    """A linear colour with its hue turned by `turn` (0-1 round the wheel), at full value."""
    import colorsys
    h, l, s = colorsys.rgb_to_hls(*np.clip(c, 0, 1) ** (1 / 2.2))
    return np.array(colorsys.hls_to_rgb((h + turn) % 1.0, 0.5, sat)) ** 2.2


def rainbow(n, seed):
    """n different glossy colours in linear light: hues spread by the golden angle so no two marbles share a colour
    and neighbours on the board differ, in four tiers of saturation (vivid, pastel, deep, soft) and brightness, shuffled by seed."""
    rng = np.random.default_rng(seed)
    out = np.zeros((n, 3))
    tiers = ((1.0, 1.0), (0.55, 1.0), (1.0, 0.62), (0.8, 0.88))
    for i in range(n):
        h = (i * 0.6180339887) % 1.0
        sat, val = tiers[i % 4]
        k = np.array([5.0, 3.0, 1.0])
        c = val - val * sat * np.clip(np.minimum((k + h * 6) % 6, 4 - (k + h * 6) % 6), 0, 1)
        out[i] = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4) * 0.95
    return out[rng.permutation(n)]


def rainbow_order(n, turns=0.93):
    """Vivid colours in the order the marbles pour in (marble i is the i-th), red first, once round the wheel to pink."""
    out = np.zeros((n, 3))
    for i in range(n):
        h = turns * i / (n - 1)
        k = np.array([5.0, 3.0, 1.0])
        c = 1.0 - 0.94 * np.clip(np.minimum((k + h * 6) % 6, 4 - (k + h * 6) % 6), 0, 1)
        out[i] = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4) * 0.95
    return out


class Episode:
    """The recorded (or simulated) race plus who wears which colour."""

    def __init__(self, path):
        d = np.load(path)
        self.d = d
        self.RX, self.RY, self.RZ, self.RS = d['RX'], d['RY'], d['RZ'], d['RS']
        if getattr(S, "MIRROR", False):
            self.RX = -self.RX
        self.HZ = float(d['rec_hz']); self.NREC = self.RX.shape[0]; self.N = self.RX.shape[1]
        dr = d['drain_t']
        o = np.argsort(dr)
        rest = [int(b) for b in o[:-3] if dr[b] >= 0]
        cand = [b for b in rest if S.FOURTH_OUT_AT - 0.5 < dr[b] < S.FOURTH_OUT_AT + 0.5] or rest
        fourth = min(cand, key=lambda b: abs(dr[b] - S.FOURTH_OUT_AT))
        picks = [int(o[-1]), int(o[-2]), int(o[-3]), fourth]
        for t_out in getattr(S, "MORE_OUT_AT", []):   # 5th, 6th, ... place: the marble draining closest to t_out
            cand = [b for b in rest if b not in picks]
            picks.append(min(cand, key=lambda b: abs(dr[b] - t_out)))
        self.picks = picks[:len(S.PLACES)]
        self.btype = np.zeros(self.N, np.int64)
        self.bcol = np.zeros((self.N, 3), np.float64)
        for k, b in enumerate(self.picks):
            self.btype[b] = k + 1
            self.bcol[b] = S.PALETTE[S.PLACES[k]]
        if getattr(S, "TEAM_COLOURS", False):
            self.colour_teams(dr)
        if getattr(S, "RAINBOW_COLOURS", False):
            self.btype[self.btype == 0] = len(self.picks) + 1
            self.bcol[:] = (rainbow_order(self.N) if getattr(S, "RAINBOW_ORDER", False)
                            else rainbow(self.N, getattr(S, "RAINBOW_SEED", 1)))
        self.halo = None
        if getattr(S, "GOLD_ONE", None):
            self.gold_one(**S.GOLD_ONE)
        self.cats = None
        if getattr(S, "CATS_EYE", False):
            self.cats_eyes()
        if getattr(S, "GLOW_MARBLES", False):
            self.btype[:] = -2
        if getattr(S, "BEACH_BALLS", False):
            self.beach_balls()
        self.sick = None
        if getattr(S, "INFECT", None):
            self.infect(**S.INFECT)

    def beach_balls(self):
        """Beach balls (btype -3) that roll without slipping; the second panel colour is BEACH_SECOND."""
        self.btype[:] = -3
        q = np.random.default_rng(5).normal(size=(self.N, 4))
        q /= np.linalg.norm(q, axis=1, keepdims=True)
        P = S.SIM
        self.Q = roll_poses(self.RX.astype(np.float64), self.RY.astype(np.float64), self.RS, q, P["S0"], P["S1"],
                            P["DEP"], P["SIG"], P["RH"])
        self.cats = (np.tile(np.asarray(S.BEACH_SECOND, float), (self.N, 1)), np.ones(self.N, np.int64))

    def infect(self, zero=0, seed=1, incubate=0.8, rate=1.5, healthy=(0.9, 0.9, 0.88), infected=(0.12, 0.95, 0.05), fade=0.22):
        """An infection: marble `zero` carries it from the start. A marble that touches an infected one (centres within
        2.08 radii) catches it with `rate` chances a second, and passes it on `incubate` seconds later. self.sick is the
        moment each marble turns (inf = never); infected marbles glow."""
        self.sick = spread(contacts(self), self.N, zero, seed, incubate, rate)
        self.sick_fade, self.sick_cols = fade, (None if healthy == "rainbow" else np.asarray(healthy, float), np.asarray(infected, float))
        self.btype[:] = 1
        if healthy == "rainbow":                                 # every healthy marble its own colour, none of them near the infection's green
            c = rainbow(4 * self.N, S.RAINBOW_SEED)
            import colorsys
            h = np.array([colorsys.rgb_to_hsv(*x)[0] for x in np.clip(c, 0, 1)])
            c = c[(h < 0.12) | (h > 0.50)][:self.N]
            c = c * np.maximum(1.0, 0.75 / c.max(1, keepdims=True))       # no dark ones
            c[int(np.argsort(self.d["drain_t"])[-1])] = (1.0, 0.05, 0.38)  # the last one left is hot pink
            self.sick_cols = (c, self.sick_cols[1])

    def coats(self, t):
        """(btype, colours) at sim time t: fixed, except during an infection."""
        if self.sick is None:
            return self.btype, self.bcol
        u = np.clip((t - self.sick) / self.sick_fade, 0, 1)[:, None]
        a, b = self.sick_cols
        return np.where(u[:, 0] > 0.35, -2, 1).astype(np.int64), a * (1 - u) + b * u

    def gold_one(self, place=1, crowd=(0.2, 0.02, 0.6), vary=0.1, halo=(0.25, 1.8)):
        """One gold marble (btype -1), the one that drains in `place` (1 = last), in a crowd of one colour whose
        marbles differ a little in brightness; the camera can follow it."""
        global FOLLOW
        g = int(np.argsort(self.d["drain_t"])[-place])
        rng = np.random.default_rng(S.SIM["seed"])
        self.btype[:] = 1
        self.bcol[:] = np.asarray(crowd) * (1 + vary * rng.uniform(-1, 1, (self.N, 1)))
        self.btype[g], self.bcol[g] = -1, (0.95, 0.46, 0.03)
        self.halo = (g, (1.0, 0.55, 0.08), *halo)
        w = np.hanning(int(0.36 * self.HZ) | 1)
        on = self.RS[:, g] == 1
        a, b = int(np.argmax(on)), len(on) - int(np.argmax(on[::-1])) - 1
        path = np.stack([self.RX[:, g], self.RY[:, g], self.RZ[:, g]], 1).astype(float)
        path[:a], path[b + 1:] = path[a], path[b]
        h = len(w) // 2
        path = np.pad(path, ((h, h), (0, 0)), mode="edge")
        path = np.stack([np.convolve(path[:, i], w / w.sum(), "valid") for i in range(3)], 1)
        ts = np.arange(len(path)) / self.HZ
        FOLLOW = lambda t: [float(np.interp(t, ts, path[:, i])) for i in range(3)]

    def cats_eyes(self):
        """Each marble's blade colours (one colour, or two in turn: a hue across the wheel, a neighbouring hue or
        white), blade count (even: 4, some 6), start pose, and its pose at every recorded moment."""
        rng = np.random.default_rng(S.CATSEYE["seed"])
        c1 = np.array([hue_turn(c, 0.0) for c in self.bcol]) * 0.95
        c2 = c1.copy()
        for b, u in enumerate(rng.random(self.N)):
            if u < 0.30:
                c2[b] = hue_turn(c1[b], rng.uniform(0.4, 0.6)) * 0.95
            elif u < 0.60:
                c2[b] = hue_turn(c1[b], rng.choice([-1, 1]) * rng.uniform(0.10, 0.17)) * 0.95
            elif u < 0.78:
                c2[b] = 0.88
        for c in (c1, c2):                      # glass-rod colours: a little off the pure screen primaries
            c *= np.array([0.95, 0.80, 0.95])
            c += 0.035
        self.bcol[:] = c1
        q = rng.normal(size=(self.N, 4))
        q /= np.linalg.norm(q, axis=1, keepdims=True)
        P = S.SIM
        self.Q = roll_poses(self.RX.astype(np.float64), self.RY.astype(np.float64), self.RS, q, P["S0"], P["S1"],
                            P["DEP"], P["SIG"], P["RH"])
        self.cats = (c2, np.where(rng.random(self.N) < 0.2, 6, 4).astype(np.int64))

    def cats_at(self, t):
        """(orientation matrices, second colours, blade counts) at sim time t, for Renderer.frame(cats=...)."""
        if self.cats is None:
            return None
        fi = t * self.HZ
        i0 = min(int(math.floor(fi)), self.NREC - 1); i1 = min(i0 + 1, self.NREC - 1)
        a = fi - i0
        q0 = self.Q[i0].astype(np.float64); q1 = self.Q[i1].astype(np.float64)
        q1 = np.where((q0 * q1).sum(1, keepdims=True) < 0, -q1, q1)
        q = q0 * (1 - a) + q1 * a
        w, x, y, z = (q / np.linalg.norm(q, axis=1, keepdims=True)).T
        M = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)],
                      [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)],
                      [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])
        return np.ascontiguousarray(np.moveaxis(M, 2, 0)), self.cats[0], self.cats[1]

    def colour_teams(self, dr):
        """Gives every other marble a team colour, equal teams. A colour only goes to marbles that drain before
        that colour's place marble, so the place marble is its team's last one: 4th place's colour is out when
        it drops, and the winner's colour is the last one left."""
        rng = np.random.default_rng(S.TEAM_SEED)
        k = len(self.picks)
        per = self.N // k
        left = set(range(self.N)) - set(self.picks)
        for place in reversed(range(k)):
            pick = self.picks[place]
            cand = sorted(b for b in left if 0 <= dr[b] < dr[pick])
            n = len(left) if place == 0 else min(per - 1, len(cand))
            chosen = [int(b) for b in rng.choice(cand, size=n, replace=False)] if place else sorted(left)
            for b in chosen:
                self.btype[b] = place + 1
                self.bcol[b] = S.PALETTE[S.PLACES[place]]
            left -= set(chosen)

    def places(self):
        dr = self.d['drain_t']
        return [dict(place=k + 1, colour=S.PLACES[k], marble=b, out_sim_s=round(float(dr[b]), 3),
                     out_video_s=round(float(vid_t(dr[b])), 3)) for k, b in enumerate(self.picks)]

    def pos_at(self, t):
        RX, RY, RZ, RS = self.RX, self.RY, self.RZ, self.RS
        fi = t * self.HZ
        i0 = min(int(math.floor(fi)), self.NREC - 1); i1 = min(i0 + 1, self.NREC - 1)
        a = fi - i0
        st = RS[i0].astype(np.int64)
        same = RS[i1] == RS[i0]
        x = RX[i0].astype(np.float64); y = RY[i0].astype(np.float64); z = RZ[i0].astype(np.float64)
        x = np.where(same, x * (1 - a) + RX[i1] * a, x)
        y = np.where(same, y * (1 - a) + RY[i1] * a, y)
        z = np.where(same, z * (1 - a) + RZ[i1] * a, z)
        return x, y, z, st

    def frame_inputs(self, n, rd):
        tv = n / FPS
        t = sim_t(tv)
        spec = cam_spec(tv)
        cam = rd.make_cam(spec['T'], spec['D'], spec['yaw'], spec['elev'], spec['hf'])
        x, y, z, st = self.pos_at(t)
        v = speed(t)
        dlt = v * 0.5 * S.SHUT / FPS
        xp, yp, zp, sp = self.pos_at(max(t - dlt, 0.0))
        xn, yn, zn, sn = self.pos_at(min(t + dlt, S.T_END))
        subs = [None] * self.N
        for b in np.where(st == 1)[0]:
            p0 = rd.project(cam, x[b], y[b], z[b])
            if p0[2] < 1.0:
                continue
            op = np.zeros(2); on = np.zeros(2)
            if sp[b] == 1:
                pp = rd.project(cam, xp[b], yp[b], zp[b]); op = np.array([pp[0] - p0[0], pp[1] - p0[1]])
            if sn[b] == 1:
                pn = rd.project(cam, xn[b], yn[b], zn[b]); on = np.array([pn[0] - p0[0], pn[1] - p0[1]])
            L = np.hypot(*op) + np.hypot(*on)
            rp = cam[12] / p0[2]
            kmax = int(max(8, min(48, 5000.0 / (rp + 1.0))))
            K = int(min(kmax, max(1, math.ceil(L / 0.6))))
            if K == 1:
                continue
            s = np.linspace(-1, 1, K)
            subs[b] = np.where(s[:, None] < 0, -s[:, None] * op[None, :], s[:, None] * on[None, :])
        return cam, x, y, z, st, subs, spec['kd'], spec['D'], t
