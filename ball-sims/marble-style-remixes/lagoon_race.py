"""The lagoon run's course and its race: builds the obstacles, runs race.c for thousands of loops and picks the twelve seconds
whose end lies closest to their start, then blends the last second so the pack is exactly where it began, one course further on."""
import itertools
import os
import struct
import subprocess
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.environ.get("XMAS_BUILD", os.path.join(HERE, "build"))
L, T, FPS = 50.0, 12.0, 30
R, M = 0.30, 5
NP = 1000
Yg = np.arange(NP) / NP * L


def _smooth(a, s):
    k = np.fft.fftfreq(NP, L / NP)
    return np.fft.ifft(np.fft.fft(a) * np.exp(-0.5 * (2 * np.pi * k * s) ** 2)).real


HWp = _smooth(np.interp(Yg, [0, 3.0, 6.2, 19.2, 21.8, 24.0, 34.0, 36.6, 43.6, 47.0, 50], [0.82, 0.82, 2.55, 2.55, 1.35, 2.25, 2.25, 2.65, 2.65, 0.82, 0.82]), 0.35)
CXp = 1.3 * np.sin(2 * np.pi * Yg / L + 0.3) + 0.55 * np.sin(4 * np.pi * Yg / L + 1.4)
hw = lambda y: np.interp(np.mod(y, L), np.append(Yg, L), np.append(HWp, HWp[0]))
cx = lambda y: np.interp(np.mod(y, L), np.append(Yg, L), np.append(CXp, CXp[0]))

BUMP = []
for r in range(9):
    y = 7.4 + 1.38 * r
    for x in ((-1.46, 0.0, 1.46) if r % 2 == 0 else (-2.62, -0.78, 0.78, 2.62)):   # the outer ones grow out of the walls, so nothing gets trapped
        BUMP.append((float(cx(y)) + x, y, 0.33))
BUMP = np.array(BUMP)
BARS = np.array([(24.3 + 2.1 * i, 1 if i % 2 else -1, 1.70, 0.80, (4, 5, 4, 3, 5)[i], 1.1 * i, 0.20) for i in range(5)], float)   # y, side, reach, swing, cycles, phase, radius
TURN = np.array([(float(cx(38.7)) - 1.25, 38.7, 1.08, 4, 3, 0.2, 0.13), (float(cx(41.7)) + 1.25, 41.7, 1.08, 4, -4, 0.9, 0.13)], float)  # x, y, arm, arms, turns, phase, radius


def simulate(loops=1500, seed=7):
    exe = os.path.join(BUILD, "race")
    os.makedirs(BUILD, exist_ok=True)
    subprocess.run(["gcc", "-O3", "-march=native", "-ffast-math", os.path.join(HERE, "race.c"), "-o", exe, "-lm"], check=True)
    p = os.path.join(BUILD, "race")
    with open(p + ".in", "wb") as f:
        f.write(struct.pack("8i", M, len(BUMP), len(BARS), len(TURN), NP, loops, 10, seed))
        f.write(struct.pack("12d", L, T, R, L / T, 15, 0.8, 2.6, 0.62, 0.70, 1 / 60, 0, 0))
        for a in (CXp, HWp, BUMP, BARS, TURN):
            f.write(np.asarray(a, np.float64).tobytes())
    subprocess.run([exe, p + ".in", p + ".pos", p + ".hits"], check=True)
    P = np.fromfile(p + ".pos", np.float32).reshape(-1, M, 2).astype(np.float64)
    H = np.fromfile(p + ".hits", np.float32).reshape(-1, 5)
    return P, H


def pick(loops=1500, seed=7, blend=1.3):
    """Positions (n+1, M, 2) at 60 a second of a loop that closes, and its hits (time, marble, obstacle, speed, y)."""
    P, H = simulate(loops, seed)
    n, nb = int(T * 60), int(blend * 60)
    m = len(P) - n
    jump = np.abs(np.diff(P, axis=0)).max((1, 2)) > 0.5
    J = np.concatenate([[0], np.cumsum(jump)])
    y = np.mod(P[:, :, 1], L)
    free = ((y > 43.4) | (y < 6.4)).all(1)                   # the whole pack is on the empty stretch
    Fr = np.concatenate([[0], np.cumsum(free)])
    V = np.gradient(P, axis=0) * 60
    d = np.abs(P[n:] - P[:-n] - (0, L)).max((1, 2)) + 0.05 * np.abs(V[n:] - V[:-n]).max((1, 2))
    i = np.arange(m)
    ok = (i > 5 * n) & (Fr[np.minimum(i + n + 1, len(P))] - Fr[np.maximum(i + n - nb, 0)] == nb + 1) & (Fr[i + 1] - Fr[np.maximum(i - nb, 0)] == nb + 1)
    ok &= J[np.minimum(i + n, len(jump))] - J[np.maximum(i - nb, 0)] == 0
    d = np.where(ok, d, 1e9)
    best, seen = None, []
    for i0 in np.argsort(d)[:4000]:
        if d[i0] > 2.2 or any(abs(i0 - q) < n // 2 for q in seen):
            continue
        seen.append(i0)
        Q = P[i0:i0 + n + 1]
        order = np.argmax(Q[:, :, 1], 1)
        lead = int((np.diff(order) != 0).sum())              # how often the lead changes
        spread = (Q[:, :, 1].max(1) - Q[:, :, 1].min(1))
        score = d[i0] * 1.5 - 0.10 * min(lead, 10) + 0.30 * max(0, spread.max() - 7.0)
        if best is None or score < best[0]:
            best = (score, i0, d[i0], lead, spread.max())
        if len(seen) > 60:
            break
    print(len(seen), "candidates")
    _, i0, miss, lead, spread = best
    base = np.floor(P[i0, :, 1].mean() / L) * L
    P = P - (0, base)
    Q = P[i0:i0 + n + 1].copy()
    before = P[i0 - nb:i0 + 1] + (0, L)                      # the seconds that really led up to the start, one course on
    w = np.linspace(0, 1, nb + 1)
    w = (w * w * w * (w * (6 * w - 15) + 10))[:, None, None]
    Q[-nb - 1:] = Q[-nb - 1:] * (1 - w) + before * w
    for _ in range(30):                                      # nudge apart any two marbles the blend pushed together
        for a, b in itertools.combinations(range(M), 2):
            e = Q[-nb - 1:-1, a] - Q[-nb - 1:-1, b]
            q = np.linalg.norm(e, axis=1, keepdims=True)
            push = np.clip(2 * R - q, 0, None) / 2 * e / np.maximum(q, 1e-6)
            Q[-nb - 1:-1, a] += push * 0.5
            Q[-nb - 1:-1, b] -= push * 0.5
    t0 = i0 / 60
    h = H[(H[:, 0] >= t0) & (H[:, 0] < t0 + T)].copy()
    h[:, 0] -= t0
    h[:, 4] -= base
    print(f"start {t0:.2f} s: ends within {miss:.2f} of its start, {lead} lead changes, pack up to {spread:.1f} long, {len(h)} hits, seam {np.abs(Q[-1] - Q[0] - (0, L)).max():.1e}")
    return Q, h, t0


if __name__ == "__main__":
    Q, h, t0 = pick()
    print(Q[0].round(2), Q[::120, :, 1].round(1), t0 % T)
