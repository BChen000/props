"""The toy race's track and the race on it. The track is one line in space: out of an archway, S-bends, once round a tower, a wavy ramp, a dish
the marbles circle and drop through, and a chute into the next archway, one room further and 28 lower. Six marbles run it as discs in
(distance along, distance across) with a gentle pull toward a changing place in the pack, and settle into a race that repeats every lap."""
import math
import numpy as np
from scipy.ndimage import gaussian_filter1d

T, FPS, M, R = 12.0, 30, 6, 0.5
D = np.array([0.0, 100.0, -28.0])                           # one room to the next
HW = 1.62                                                   # inside half width of the trough
TOWER = (5.0, 5.2, 4.7)                                     # the loop round the pole: radius, how far it moves right, how far it drops
DISH = (0.0, 75.5, 4.9, 1.15)                               # x, y, rim radius, hole radius
DS = 0.05


def _build():
    P, tag = [np.array([0.0, 0.0, 40.0])], [0]

    def add(q, k):
        P.append(np.asarray(q, float))
        tag.append(k)
    # out of the arch
    for u in np.linspace(0, 1, 60)[1:]:
        add((0, 13.0 * u, 40 - 1.6 * u), 0)
    # S-bends: the heading swings from side to side
    x, y, z = P[-1]
    n, L = 700, 41.0
    for i in range(n):
        u = (i + 0.5) / n
        a = -math.radians(66) * math.sin(2 * math.pi * 1.5 * u) * min(1, 8 * u, 8 * (1 - u))
        x += math.sin(a) * L / n
        y += math.cos(a) * L / n
        z -= 5.0 / n
        add((x, y, z), 1)
    # once round the pole, to the left, coming out beside the way in
    r = TOWER[0]
    cx, cy = x - r, y + 2.0
    for u in np.linspace(0, 1, 12)[1:]:
        add((x, y + 2.0 * u, z - 0.25 * u), 1)
    z -= 0.25
    for u in np.linspace(0, 1, 400)[1:]:
        a = 2 * math.pi * u
        k = u - math.sin(a) / (2 * math.pi)
        add((cx + TOWER[1] * k + r * math.cos(a), cy + r * math.sin(a), z - TOWER[2] * u), 2)
    z -= TOWER[2]
    cx, cy = cx + 1.35, cy + 0.2
    # a wavy ramp across to the dish
    x0, y0 = P[-1][0], P[-1][1]
    ex, ey = DISH[0] + DISH[2] - 0.75, DISH[1]
    for u in np.linspace(0, 1, 260)[1:]:
        h = u * u * (3 - 2 * u)
        add((x0 + (ex - x0) * h, y0 + (ey - y0) * u, z - 7.2 * u + 0.42 * math.sin(2 * math.pi * 3 * u) * math.sin(math.pi * u) ** 0.5), 3)
    z -= 7.2
    # round the dish and down its hole
    r0 = DISH[2] - 0.75
    zd = z
    for u in np.linspace(0, 1, 620)[1:]:
        a = 2 * math.pi * 1.80 * u
        q = r0 + (0.62 - r0) * u ** 1.12
        add((DISH[0] + q * math.cos(a), DISH[1] + q * math.sin(a), dish_z(q, zd)), 4)
    x, y, z = P[-1]
    for u in np.linspace(0, 1, 60)[1:]:                      # the drop onto the chute below
        add((x * (1 - u), y + 3.2 * u, z - 2.7 * u ** 1.15), 5)
    x, y, z = P[-1]
    zend, yend = 40 + D[2], D[1]
    for u in np.linspace(0, 1, 260)[1:]:
        add((2.3 * math.sin(2 * math.pi * u) * math.sin(math.pi * u), y + (yend - y) * u, z + (zend - z) * u), 6)
    return np.array(P), np.array(tag), (cx, cy), zd


def dish_z(q, zd):
    """Height of the dish at radius q; zd is its height where the marbles come on."""
    r0 = DISH[2] - 0.75
    k = np.clip((np.asarray(q, float) - 0.6) / (r0 - 0.6), 0, 1.6)
    return zd - 2.1 * (1 - k ** 1.35)


_P, _tag, TW, ZD = _build()
_s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(_P, axis=0), axis=1))])
_n = int(round(_s[-1] / DS))
_g = np.linspace(0, _s[-1], _n + 1)[:-1]
_C = np.stack([np.interp(_g, _s, _P[:, a]) for a in range(3)], -1) - np.outer(np.arange(_n) / _n, D)
_C = gaussian_filter1d(_C, 0.75 / DS, axis=0, mode="wrap")
C = _C + np.outer(np.arange(_n) / _n, D)                    # smooth centre line of one lap, evenly spaced (nearly)
TAG = _tag[np.clip(np.searchsorted(_s, _g), 0, len(_tag) - 1)]
_d = np.roll(C, -1, 0) - C
_d[-1] = C[0] + D - C[-1]
SG = np.concatenate([[0], np.cumsum(np.linalg.norm(_d, axis=1))])
SL = SG[-1]                                                 # length of a lap
SG = SG[:-1]
_per = lambda a: gaussian_filter1d(a, 0.5 / DS, axis=0, mode="wrap")
_t = (np.roll(C, -1, 0) - np.roll(C, 1, 0))
_t[0] = C[1] - (C[-1] - D)
_t[-1] = C[0] + D - C[-2]
TAN = _t / np.linalg.norm(_t, axis=1, keepdims=True)
_h = np.unwrap(np.arctan2(TAN[:, 0], TAN[:, 1]))
_wind = round((_h[-1] - _h[0]) / (2 * math.pi)) * 2 * math.pi
KAP = np.gradient(_h) / np.gradient(SG)                     # turning rate, + to the right
KAP = _per(KAP)
VT = np.select([TAG == k for k in range(7)], [12.5, 12.0, 13.0, 15.5, 11.0, 12.5, 14.0])      # how fast each part is taken
VT = gaussian_filter1d(VT.astype(float), 2.0 / DS, mode="wrap")
DISHW = gaussian_filter1d(((TAG == 4) | (TAG == 5)).astype(float), 0.5 / DS, mode="wrap")      # 1 where there is no trough
_bank = np.clip(gaussian_filter1d(KAP * VT ** 2, 1.2 / DS, mode="wrap") / 60 * 0.42, -0.40, 0.40)
_side = np.cross(TAN, [0, 0, 1.0])
_side /= np.linalg.norm(_side, axis=1, keepdims=True)
_up = np.cross(_side, TAN)
SIDE = _side * np.cos(_bank)[:, None] - _up * np.sin(_bank)[:, None]
UP = _up * np.cos(_bank)[:, None] + _side * np.sin(_bank)[:, None]


def look(A, s, shift=None):
    """Value of a per-lap table at distance s, any lap."""
    s = np.asarray(s, float)
    n = np.floor(s / SL)
    u = (s - n * SL) / SL * len(A)
    i = np.floor(u).astype(int) % len(A)
    f = (u - np.floor(u))
    j = (i + 1) % len(A)
    B = A[j] + (np.where(j == 0, 1, 0)[..., None] * shift if shift is not None else 0)
    f = f[..., None] if A.ndim > 1 else f
    out = A[i] * (1 - f) + B * f
    return out + (n[..., None] * shift if shift is not None else 0)


def floor_z(q):
    """Height of the trough's floor at distance q across."""
    q = np.abs(q)
    return 0.045 * q ** 2 + 0.55 * np.maximum(q - 0.95, 0) ** 2


def place(s, q):
    """Marble centres in space."""
    c, sd, up = look(C, s, D), look(SIDE, s), look(UP, s)
    w = 1 - look(DISHW, s)
    return c + sd * np.asarray(q)[..., None] + up * (R + floor_z(q) * w)[..., None]


def race(seed, laps=14, hz=240):
    """Runs laps until the pack repeats; returns distance and sideways place per frame of the last lap, the knocks, and how far off closing it is."""
    r = np.random.default_rng(seed)
    n = int(T * hz)
    dt = 1 / hz
    inv = np.concatenate([[0], np.cumsum(DS / VT * (SL / len(VT) / DS))])
    inv = inv / inv[-1] * T                                  # when the pack's middle passes each point
    ref = np.interp((np.arange(n)) * dt, inv, np.append(SG, SL))
    vref = np.interp(ref, SG, VT) * (SL / T) / (SL / (np.sum(DS / VT) * (SL / len(VT) / DS)))
    # the place each marble aims for in the pack: three key moments of a shuffled order, blended round the lap
    K = 4
    spots = np.linspace(3.6, -3.6, M)
    keys = np.array([spots[r.permutation(M)] for _ in range(K)])
    ph = np.arange(n) / n * K
    i = ph.astype(int)
    f = ph - i
    f = f * f * (3 - 2 * f)
    aim = keys[i] * (1 - f[:, None]) + keys[(i + 1) % K] * f[:, None]
    wv = np.stack([0.55 * np.sin(2 * np.pi * (r.integers(2, 6) * np.arange(n) / n + r.uniform())) for _ in range(M)], -1)   # where across it likes to roll
    s = ref[0] + aim[0].copy()
    v = np.full(M, vref[0])
    q = r.uniform(-0.6, 0.6, M)
    w = np.zeros(M)
    for lap in range(laps):
        s0, q0, v0 = s.copy() - lap * SL, q.copy(), v.copy()
        S, Qs, hits = np.zeros((n, M)), np.zeros((n, M)), []
        for k in range(n):
            S[k], Qs[k] = s - lap * SL, q
            u = (s % SL) / SL * len(KAP)
            j = u.astype(int)
            want = vref[k] + 2.1 * (ref[k] + lap * SL + aim[k] - s)
            v += (np.clip(want, 0.55 * vref[k], 1.55 * vref[k]) - v) * 2.6 * dt
            lim = np.where(DISHW[j] > 0.5, 0.34, HW - R - 0.02)
            w += (-(q - wv[k] * np.where(DISHW[j] > 0.5, 0.3, 1)) * 16 - 3.2 * w - KAP[j] * v * v * 0.19) * dt
            s = s + v * dt
            q = q + w * dt
            o = np.abs(q) > lim
            if o.any():
                for a in np.where(o)[0]:
                    if w[a] * q[a] > 0:
                        if abs(w[a]) > 1.0:
                            hits.append((k * dt, "wall", abs(w[a]), a))
                        w[a] *= -0.42
                q = np.clip(q, -lim, lim)
            for a in range(M):
                for b in range(a + 1, M):
                    ds, dq = s[b] - s[a], q[b] - q[a]
                    d2 = ds * ds + dq * dq
                    if d2 < 4 * R * R:
                        d = math.sqrt(d2) + 1e-9
                        ns, nq = ds / d, dq / d
                        push = (2 * R - d) / 2
                        s[a] -= ns * push
                        s[b] += ns * push
                        q[a] -= nq * push
                        q[b] += nq * push
                        rel = (v[b] - v[a]) * ns + (w[b] - w[a]) * nq
                        if rel < 0:
                            imp = -(1 + 0.55) * rel / 2
                            v[a] -= imp * ns
                            v[b] += imp * ns
                            w[a] -= imp * nq
                            w[b] += imp * nq
                            if -rel > 0.7:
                                hits.append((k * dt, "ball", -rel, a))
        err = max(np.abs(s - (lap + 1) * SL - s0).max(), np.abs(q - q0).max())
        if lap > 3 and err < 0.03:
            break
    return S, Qs, hits, err, (s - (lap + 1) * SL - s0, q - q0)


if __name__ == "__main__":
    import sys
    print("lap", round(SL, 1), "units, mean speed", round(SL / T, 1), "tightest turn radius", round(1 / np.abs(KAP).max(), 2), "tower at", np.round(TW, 1), "dish height", round(ZD, 1))
    for seed in range(int(sys.argv[1]) if len(sys.argv) > 1 else 12):
        S, Qs, hits, err, _ = race(seed)
        lead = S.argmax(1)
        print(seed, "err %.3f" % err, "lead changes", int((np.diff(lead) != 0).sum()), "leaders", len(set(lead)), "knocks", len(hits), "spread %.1f" % (S.max(1) - S.min(1)).max())
