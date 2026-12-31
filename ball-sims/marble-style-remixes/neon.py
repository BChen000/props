"""Neon wall: a glowing marble hops along dark blocks pinned to a round wall at dusk. Every block hides a sign that switches on.
Forty-eight blocks make one turn, a turn takes one loop and drops by DROP, so frame F is frame 0 again one storey lower."""
from remix import *
from scipy.spatial.transform import Rotation as Ro
import sound as snd
from sound import mtof

NAME, OUT = "neon", "Marble_Neon_Wall"
T, N = 12.0, 48
F = int(T * FPS)
DT = T / N
# Spanish Romance (anonymous, 19th century), E minor: the sixteen bars of its first part, one beat a landing
MEL = [71, 71, 71, 71, 69, 67, 67, 66, 64, 64, 67, 71, 76, 76, 76, 76, 74, 72, 72, 71, 69, 69, 71, 72, 71, 72, 71, 75, 72, 71, 71, 69, 67, 67, 66, 64,
       66, 66, 66, 66, 67, 66, 64, 64, 64, 64, 67, 71]
CH = [(40, (59, 55))] * 4 + [(40, (59, 55)), (40, (59, 55)), (45, (60, 57)), (45, (60, 57)), (47, (57, 54)), (47, (57, 54)), (40, (59, 55)), (40, (59, 55)), (47, (57, 51)), (47, (57, 51)), (40, (59, 55)), (40, (59, 55))]
R0, R1, RM, RW = 9.35, 11.55, 10.05, 12.5                   # front and back of a block, the marble's track, the wall
HW, HH, RB = 0.50, 0.40, 0.44                               # half width and height of a block, marble radius
DROP, RISE, DA = 5.7, 0.085, 2 * math.pi / N
NEON = ["#ffb000", "#ff2f7e", "#18dcff", "#7dff2e", "#9a4dff", "#ff5a1c", "#2f7bff", "#ff4fe0"]
SIGN = {64: (2, "moon"), 66: (6, "drop"), 67: (4, "star"), 69: (3, "clover"), 71: (0, "heart"), 72: (5, "bolt"), 74: (7, "gem"), 75: (1, "note"), 76: (1, "crown")}
ROOM = 3.9                                                  # camera radius


def top(k):
    """Centre of a block's top where the marble lands, and the block's angle."""
    k = np.asarray(k)
    a = -DA * k
    z = -DROP * k / N + (np.array(MEL)[k % N] - 69) * RISE
    return np.stack([RM * np.cos(a), RM * np.sin(a), z], -1), a


def marble(t):
    t = np.atleast_1d(np.asarray(t, float))
    k = np.floor(t / DT + 1e-9).astype(int)
    s = t / DT - k
    p, q = top(k)[0], top(k + 1)[0]
    a = -DA * (k + s)
    z = p[:, 2] * (1 - s) + q[:, 2] * s + 4 * 0.62 * s * (1 - s) + RB
    return np.stack([RM * np.cos(a), RM * np.sin(a), z], -1)


def sign(m, kind, g, col):
    """The hidden sign, drawn in the x (sideways) y (up) plane, about 0.5 tall, and pushed out 0.03 toward the room."""
    k = dict(glow=g, vc=col)
    z = (0.0, 0.035)
    c = lambda n, r=1.0, o=0.0: np.array([(r * math.cos(o + 2 * math.pi * i / n), r * math.sin(o + 2 * math.pi * i / n)) for i in range(n)])
    P = []
    if kind == "heart":
        t = np.linspace(0, 2 * math.pi, 41)[:-1]
        P = [np.stack([16 * np.sin(t) ** 3, 13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t) + 2], -1)[::-1] * 0.0155]
    elif kind == "star":
        P = [np.array([((0.29 if i % 2 == 0 else 0.125) * math.cos(math.pi / 2 + i * math.pi / 5), (0.29 if i % 2 == 0 else 0.125) * math.sin(math.pi / 2 + i * math.pi / 5)) for i in range(10)])]
    elif kind == "drop":
        t = np.linspace(-0.5, 0.5, 33) * 2 * math.pi
        P = [np.stack([0.21 * np.sin(t) * np.cos(t / 2) ** 0.9 * 1.05, -0.24 * np.cos(t) + 0.02], -1)]
    elif kind == "clover":
        P = [c(18, 0.125) + 0.135 * np.array([math.cos(q), math.sin(q)]) for q in np.radians([90, 180, 270, 0])] + [c(12, 0.09)]
    elif kind == "gem":
        P = [np.array([(0.0, -0.26), (0.28, 0.06), (0.16, 0.22), (-0.16, 0.22), (-0.28, 0.06)])]
    elif kind == "bolt":
        P = [np.array([(0.07, 0.29), (-0.17, -0.05), (0.02, -0.05), (0.06, 0.0)]), np.array([(-0.07, -0.29), (0.17, 0.05), (-0.02, 0.05), (-0.06, 0.0)])]
    elif kind == "note":
        P = [c(20, 1.0) * (0.115, 0.085) + (-0.10, -0.19), np.array([(-0.03, -0.19), (0.015, -0.19), (0.015, 0.26), (-0.03, 0.26)]), np.array([(-0.03, 0.26), (0.015, 0.16), (0.19, 0.04), (0.17, 0.14), (0.05, 0.27)])]
    elif kind == "crown":
        P = [np.array([(-0.27, -0.20), (0.27, -0.20), (0.27, -0.10), (-0.27, -0.10)])] + [np.array([(x - 0.10, -0.08), (x + 0.10, -0.08), (x * 1.18, 0.24 if x == 0 else 0.17)]) for x in (-0.17, 0, 0.17)]
    if kind == "moon":
        t = np.linspace(math.radians(50), math.radians(310), 27)
        A = np.stack([0.27 * np.cos(t), 0.27 * np.sin(t)], -1)
        t2 = np.linspace(math.radians(73), math.radians(287), 27)
        B_ = np.stack([0.10 + 0.232 * np.cos(t2), 0.217 * np.sin(t2)], -1)
        strip(m, A, B_, *z, "neon", **k)
    for O in P:
        if (O[:, 0] * np.roll(O[:, 1], -1) - O[:, 1] * np.roll(O[:, 0], -1)).sum() < 0:
            O = O[::-1]
        m.prism(O, *z, "neon", **k)


def build():
    m = Mesh()
    m.mat("body", lin("#15141d"), 0.05, rough=0.35)
    m.mat("neon", (0.030, 0.030, 0.036), 0.05, emis=(1, 1, 1))
    m.mat("steel", (0.62, 0.62, 0.66), 0.5, metal=1)
    m.mat("wall", (0.60, 0.585, 0.66), 0.0)
    # the room: a round wall whose tint drifts from rose to blue on the way round
    zs = np.linspace(13, -23, 210)
    a = np.linspace(0, 2 * math.pi, 560)
    P = np.stack([RW * np.cos(a)[None] * np.ones((len(zs), 1)), RW * np.sin(a)[None] * np.ones((len(zs), 1)), zs[:, None] * np.ones((1, len(a)))], -1)
    q = (0.5 + 0.5 * np.cos(a - 0.6))[None, :, None] * np.ones((len(zs), 1, 1))
    vc = np.array([0.80, 0.88, 1.16]) * (1 - q) + np.array([1.16, 0.90, 0.94]) * q
    i = np.arange(len(zs) * len(a)).reshape(len(zs), len(a))
    Tq = np.concatenate([np.stack([i[:-1, :-1], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:]], -1).reshape(-1, 3)])
    N_ = np.stack([-np.cos(a)[None] * np.ones((len(zs), 1)), -np.sin(a)[None] * np.ones((len(zs), 1)), np.zeros((len(zs), len(a)))], -1)
    m.add(P, N_, Tq, "wall", vc=vc.reshape(-1, 3))
    ks = list(range(-int(1.45 * N), int(2.55 * N)))
    for k in ks:
        p, an = top(k)
        R = np.stack([[math.cos(an), math.sin(an), 0], [-math.sin(an), math.cos(an), 0], [0, 0, 1]], 1)   # x out to the wall, y sideways, z up
        ci, kind = SIGN[MEL[k % N]]
        col = lin(NEON[ci])
        c = np.array([(R0 + R1) / 2 * math.cos(an), (R0 + R1) / 2 * math.sin(an), p[2] - HH])
        L = (R1 - R0) / 2
        g = len(m.dyn)
        m.begin()
        m.box(c, (L, HW, HH), "body", 0.5, R=R, bevel=0.07)
        e = 0.022
        for sy in (-1, 1):
            for sz in (-1, 1):
                q0, q1 = c + R @ np.array([-L, sy * HW, sz * HH]), c + R @ np.array([L, sy * HW, sz * HH])
                m.tube([q0, q1], e, "neon", 8, vc=col, cap=True, glow=-2)
        for sx in (-1, 1):
            for s in (-1, 1):
                m.tube([c + R @ np.array([sx * L, -HW, s * HH]), c + R @ np.array([sx * L, HW, s * HH])], e, "neon", 8, vc=col, glow=-2)
                m.tube([c + R @ np.array([sx * L, s * HW, -HH]), c + R @ np.array([sx * L, s * HW, HH])], e, "neon", 8, vc=col, glow=-2)
        n0 = len(m.cur)
        s2 = Mesh()                                          # the sign, turned to face the room
        s2.mats, s2.mnames = m.mats, m.mnames
        sign(s2, kind, -2, col)
        Rs = np.stack([[math.sin(an), -math.cos(an), 0], [0, 0, 1], [-math.cos(an), -math.sin(an), 0]], 1)
        for V, Nn, uv, vc_, T_, mt, gl in s2.st:
            V = V * (1.12, 1.12, 1)
            m.cur.append((V @ Rs.T + c - np.array([math.cos(an), math.sin(an), 0]) * (L - 0.005), Nn @ Rs.T, uv, vc_, T_, mt, gl))
        m.end()
        for sy in (-0.24, 0.24):                             # two steel pins hold it to the wall
            b0, b1 = c + R @ np.array([L - 0.05, sy, 0]), c + R @ np.array([RW - (R0 + R1) / 2, sy, 0])
            m.tube([b0, b1], 0.032, "steel", 8, cap=False)
            m.sphere(b1, 0.075, "steel", 10)
    return m, ks


def main():
    m, ks = build()
    cr.start(F, exposure=0.10, bloom=0.52)
    parts = cr.finish_mesh(m)
    t = np.arange(F) / FPS
    for o, k in zip(parts, ks):
        a = t - k * DT
        on = np.clip(a / 0.05, 0, 1) * (0.62 + 1.9 * np.exp(-np.maximum(a, 0) / 0.30))
        dip = np.where(a > 0, -0.09 * np.exp(-np.maximum(a, 0) / 0.10) * np.sin(np.maximum(a, 0) * 26 + 0.5), 0)
        cr.animate(o, loc=np.c_[np.zeros((F, 2)), dip], glow=on * 2.1)
    cr.world((0.17, 0.20, 0.44), (0.40, 0.235, 0.29), 0.0, strength=1.0)
    # marble, its own light, and the light of the signs it has switched on
    M = marble(t)
    warm = np.array([1.0, 0.60, 0.24])
    cr.KIND["ember"] = (0, 1, 0.62)                          # a glowing two-colour swirl, so you can see it roll
    a_ = -DA * t / DT
    ax = np.stack([np.cos(a_), np.sin(a_), 0 * a_], -1)      # it rolls about the axis that points at the wall
    rot = Ro.from_rotvec(ax * (2 * math.pi * 6 * t / T)[:, None]).as_matrix() @ Ro.from_euler("xyz", [0.5, 0.3, 0]).as_matrix()
    cr.marbles("ball", M[:, None], [RB], [np.array([1.0, 0.22, 0.03])], ["ember"], [np.array([1.0, 0.66, 0.20])], rot[:, None])
    NL = 13
    pl = np.zeros((F, NL + 1, 8), np.float32)
    pl[:, 0, :3], pl[:, 0, 3], pl[:, 0, 4:7] = M, 7.5, warm * 2.2
    for f in range(F):
        i = int(np.floor(t[f] / DT + 1e-9))
        for j in range(NL):
            k = i - j
            a = t[f] - k * DT
            p, an = top(k)
            col = lin(NEON[SIGN[MEL[k % N]][0]])
            q = p + np.array([math.cos(an), math.sin(an), 0]) * (R1 + 0.45 - RM) - (0, 0, HH)   # behind the block, so the wall glows and its face stays black
            pl[f, j + 1, :3], pl[f, j + 1, 3] = q, 4.6
            pl[f, j + 1, 4:7] = col / max(0.35, float(col @ (0.3, 0.6, 0.1))) * 0.62 * (0.42 + 1.9 * np.exp(-a / 0.30)) * min(1, a / 0.05) * ss(NL * DT, NL * DT * 0.6, a)
    cr.st["pl.f32"] = pl.reshape(F, -1)
    # sparks from every landing
    rows = [[] for _ in range(F)]
    for f in range(F):
        i = int(np.floor(t[f] / DT + 1e-9))
        for k in range(i - 3, i + 1):
            a = t[f] - k * DT
            r = np.random.default_rng(100 + k % N)
            p, an = top(k)
            col = lin(NEON[SIGN[MEL[k % N]][0]])
            for _ in range(9):
                th, sp, up, sz = r.uniform(0, 6.28), r.uniform(0.6, 2.0), r.uniform(1.0, 3.2), r.uniform(0.6, 1.0)
                if a < 0.75:
                    q = p + (sp * a * math.cos(th), sp * a * math.sin(th), 0.05 + up * a - 3.2 * a * a)
                    rows[f].append([*q, 0.050 * sz * (1 - a / 0.75) ** 0.6, *(col * 5 + 1.5), 0])
        rows[f].append([*M[f], 1.15, *(warm * 0.22), 0])
    points(rows, F)
    # the camera hangs in the middle of the room and swings round the marble, whole swings per loop
    w = 2 * math.pi * t / T
    mz = np.array(MEL, float)
    fine = np.arange(N * 16) / 16
    kz = (mz[fine.astype(int) % N] - 69) * RISE
    k_ = np.fft.fftfreq(len(kz), DT / 16)
    kz = np.fft.ifft(np.fft.fft(kz) * np.exp(-0.5 * (2 * np.pi * k_ * 0.55) ** 2)).real
    zc = -DROP * t / T + np.interp(t, fine * DT, kz, period=T)
    am = -DA * t / DT
    lag = np.radians(17 + 17 * np.sin(w + 0.4) + 5 * np.sin(2 * w + 2.0))
    rc = ROOM + 0.7 * np.sin(w + 2.2)
    pos = np.c_[rc * np.cos(am + lag), rc * np.sin(am + lag), zc + 1.35 + 1.55 * np.sin(2 * w - 0.6)]
    al = am + np.radians(2.5)
    look = np.c_[RM * np.cos(al), RM * np.sin(al), zc - 0.15]
    roll = np.radians(5.0 * np.sin(w + 1.0) + 3.0 * np.sin(2 * w))
    fw = norm(look - pos)
    rt = norm(np.cross(fw, [0, 0, 1.0]))
    cr.st["up"] = np.cross(rt, fw) * np.cos(roll)[:, None] + rt * np.sin(roll)[:, None]
    cr.camera(pos, look, 72, F=F)
    cr.st["extra"] = dict(bake=(16, 160, 3), aathr=0.05)
    run(NAME, OUT, audio)


def audio(path):
    ev = []
    for i, n in enumerate(MEL):
        t = i * DT
        f = mtof(n)
        t1 = snd.on_phase(t, f)
        gap = DT * next(k for k in range(1, len(MEL) + 1) if MEL[(i + k) % len(MEL)] == n)
        ev += [(t1, snd.choke(snd.kalimba(f), gap), 0.62, 0.0), (t1, snd.choke(snd.harp(f), gap), 0.55, 0.0), (t1, snd.B.bell(mtof(n + 12), kind="spark"), 0.10, 0.2)]
        ev.append((t, snd.wood(190 + 6 * (n - 64), 0.03, 0.4), 0.13, 0.0))
        ev.append((t, snd.noise(5200, 9800, 0.012, 0.05), 0.045, -0.2))                   # the sign's tube catching
        for h, m_ in enumerate(CH[i // 3][1]):
            ev.append((t + (h + 1) * DT / 3, snd.harp(mtof(m_)), 0.20 - 0.03 * h, 0.35 - 0.7 * h))
        if i % 3 == 0:
            b = CH[i // 3][0]
            ev.append((t, snd.harp(mtof(b)), 0.62, -0.2))
            ev.append((t, snd.pizz(mtof(b), 0.3), 0.36, -0.2))
            if i % 6 == 0:
                ev.append((t - 0.1, snd.pad([mtof(b + 12)] + [mtof(x) for x in CH[i // 3][1]], 6 * DT + 0.9, 900), 0.16, 0.0))
    snd.loop_mix(ev, T, 0.46, path)


if __name__ == "__main__":
    main()
