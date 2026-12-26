import numpy as np, math
from scipy.optimize import brentq
def hop_g(h, a, T):
    """Gravity that carries a marble from z0 up by a and down to z0-h in T seconds."""
    f = lambda g: math.sqrt(2 * g * a) * T - .5 * g * T * T + h
    return brentq(f, 1e-3, 4000) if f(1e-3) > 0 > f(4000) else 2 * (math.sqrt(a) + math.sqrt(a + h)) ** 2 / T ** 2
def arc(p0, p1, a, T, t):
    """Position at t in [0,T] on the hop p0 -> p1; a = apex height above the higher end."""
    h = p0[2] - p1[2]; a0 = a + max(0, -h); g = 2 * (math.sqrt(a0) + math.sqrt(a0 + h)) ** 2 / T ** 2; v = math.sqrt(2 * g * a0); t = np.asarray(t, float); q = (t / T)[..., None]
    p = np.asarray(p0) + (np.asarray(p1) - np.asarray(p0)) * q; p[..., 2] = p0[2] + v * t - .5 * g * t * t; return p, (np.r_[(np.asarray(p1) - np.asarray(p0))[:2] / T, v - g * T], g)
def roll_axis(d):
    d = np.asarray(d, float); a = np.array([-d[1], d[0], 0.]); return a / max(1e-9, np.linalg.norm(a))
def rodr(axis, ang):
    ang = np.asarray(ang, float); K = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]]); return np.eye(3) + np.sin(ang)[..., None, None] * K + (1 - np.cos(ang))[..., None, None] * (K @ K)
def pulses(F, fps, hits, tau=.35, amp=1.0, base=0.0, att=.03):
    t = np.arange(F) / fps; y = np.zeros(F)
    for h in hits: d = t - h; y = np.maximum(y, np.where(d > -att, np.where(d < 0, 1 + d / att, np.exp(-np.maximum(d, 0) / tau)), 0) * amp)
    return base + y
def path_marbles(pts, starts, T, F, fps, r, apex, entry, fly_out=None, seed=0):
    """Marbles that hit pts[k] at starts[i] + k*T. entry = point they fall from. Returns pos (F,M,3) with NaN outside, rot, and exit (t, x, v)."""
    g = np.random.default_rng(seed); n = len(pts); M = len(starts); t = np.arange(F) / fps; pos = np.full((F, M, 3), np.nan, np.float32); rot = np.zeros((F, M, 3, 3), np.float32); rot[:] = np.eye(3); ex = []
    P = [np.asarray(p, float) + (0, 0, r) for p in pts]; Te = math.sqrt(2 * (entry[2] - P[0][2]) / 9.81) if entry[2] > P[0][2] else .4
    for i, s in enumerate(starts):
        R0 = rodr(np.array([0, 0, 1.]), g.uniform(0, 6)) @ rodr(np.array([1., 0, 0]), g.uniform(0, 3)); R = R0.reshape(3, 3)
        m = (t >= s - Te) & (t < s); u = t[m] - (s - Te); q = (u / Te)[:, None]; p = np.asarray(entry) + (P[0] - np.asarray(entry)) * q; p[:, 2] = entry[2] - (entry[2] - P[0][2]) * (u / Te) ** 2; pos[m, i] = p; rot[m, i] = R
        for k in range(n - 1):
            a = s + k * T; m = (t >= a) & (t < a + T); d = P[k + 1] - P[k]; ax = roll_axis(d); w = np.linalg.norm(d[:2]) / r * .55; pos[m, i], (v, gg) = arc(P[k], P[k + 1], apex, T, t[m] - a); rot[m, i] = rodr(ax, (t[m] - a) / T * w) @ R; R = rodr(ax, w) @ R
        ex.append((s + (n - 1) * T, P[-1], R))
    return pos, rot, ex
