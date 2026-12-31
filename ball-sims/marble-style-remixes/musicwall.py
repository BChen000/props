"""Music wall: one rainbow marble bounces along a bright wall. White pads wait in its way; every pad it hits plays the next note,
takes on that note's colour and leaves a coloured spot on the wall. The path repeats one loop to the right, so frame F is frame 0."""
from remix import *
from scipy.spatial.transform import Rotation as Ro
import sound as snd
from sound import mtof

NAME, OUT = "musicwall", "Marble_Music_Wall"
U = 0.1875                                                  # an eighth note at 160 beats a minute: 64 of them are the 12 s loop
R, YM = 0.33, -0.62                                         # marble radius, its distance in front of the wall (the wall is y = 0)
TH, G = 0.075, 15.0                                         # half thickness of a pad, gravity
# Offenbach's Can-can, the sixteen bars everybody knows. Each note: pitch, length, step to the NEXT hit in x and z, and what carries it there
SONG = [(74, 4, (2.35, -0.10), "fly"),
        (76, 1, (0.82, -0.10), ""), (79, 1, (0.82, -0.18), ""), (78, 1, (0.82, -0.24), ""), (76, 1, (0.92, -0.18), ""),
        (81, 2, (1.30, 0.10), ""), (81, 2, (1.30, -0.30), ""),
        (81, 1, (0.82, -0.14), ""), (83, 1, (0.82, -0.18), ""), (78, 1, (0.82, -0.14), ""), (79, 1, (0.92, -0.18), ""),
        (76, 2, (1.35, 0.05), ""), (76, 2, (1.50, -0.55), "")]
W_ = 1.42                                                   # the shaft: the marble zigzags down between two columns
SONG += [(n, 1, ((W_ if i % 2 else -W_), -0.62), "shaft") for i, n in enumerate((76, 79, 78, 76, 74, 86, 85, 83, 81, 79, 78))]
SONG += [(76, 1, (1.10, -0.60), "")]
SONG += [(74, 4, (3.05, -1.05), "rail"),
         (76, 1, (0.82, 0.16), ""), (79, 1, (0.82, 0.20), ""), (78, 1, (0.82, 0.10), ""), (76, 1, (0.92, -0.02), ""),
         (81, 2, (1.30, -0.15), ""), (81, 2, (1.30, -0.15), ""),
         (81, 1, (0.82, -0.05), ""), (83, 1, (0.82, -0.16), ""), (78, 1, (0.82, -0.26), ""), (79, 1, (0.92, -0.32), ""),
         (76, 2, (1.35, 0.10), ""), (76, 2, (1.62, -0.72), "")]
SONG += [(n, 1, (0.80, 1.36 if i % 2 == 0 else -1.44) if i < 7 else (1.30, -1.62), "tunnel") for i, n in enumerate((76, 79, 78, 76, 74, 81, 76, 78))]   # then between a floor and a ceiling
SONG += [(74, 4, (3.1, -1.10), "rail")]
N = len(SONG)
DUR = np.array([s[1] for s in SONG]) * U
T0 = np.concatenate([[0], np.cumsum(DUR)[:-1]])
T = float(DUR.sum())
F = int(round(T * FPS))
STEP = np.array([s[2] for s in SONG], float)
P0 = np.concatenate([[[0, 0]], np.cumsum(STEP, 0)[:-1]])
D = STEP.sum(0)                                             # how far the whole path moves in one loop
KIND = [s[3] for s in SONG]
COL = {74: "#9dff2a", 76: "#ffd91f", 78: "#ff8a1a", 79: "#22ee96", 81: "#19d3ff", 83: "#4f74ff", 85: "#ff6fd8", 86: "#f4f7ff"}


def hit(k):
    return P0[k % N] + D * (k // N)


def seg(k):
    """Speeds at which the marble leaves pad k and reaches pad k + 1."""
    i = k % N
    d = DUR[i]
    v = (hit(k + 1) - hit(k)) / d
    if KIND[i] == "rail":                                   # hop off the pad onto a rail, roll down it, leave it flying
        return v * (0.8, 0) + (0, 2.3), v * (1.15, 0) + (0, -3.0)
    g = {"shaft": 4.5, "tunnel": 3.0}.get(KIND[i], 24.0 if DUR[i] < 0.2 else G)
    return v + (0, g * d / 2), v - (0, g * d / 2)


def path(k, s):
    i = k % N
    p, q, d = hit(k), hit(k + 1), DUR[i]
    if KIND[i] == "rail":                                   # a cubic between the two hits: up a touch, along, and down onto the next pad
        a, b = seg(k)
        h = s * s * (3 - 2 * s)
        return p + (q - p) * h + a * d * s * (1 - s) ** 2 - b * d * s * s * (1 - s)
    g = {"shaft": 4.5, "tunnel": 3.0}.get(KIND[i], 24.0 if DUR[i] < 0.2 else G)
    return p + (q - p) * s + np.array([0, 1.0]) * 0.5 * g * d * d * s * (1 - s)


def marble(t):
    t = np.atleast_1d(np.asarray(t, float))
    n = np.floor(t / T + 1e-9).astype(int)
    u = t - n * T
    i = np.clip(np.searchsorted(T0, u + 1e-9, side="right") - 1, 0, N - 1)
    return np.array([path(int(i_ + N * n_), max(0.0, u_ - T0[i_]) / DUR[i_]) for i_, n_, u_ in zip(i, n, u)])


def normal(k):
    return norm(seg(k)[0] - seg(k - 1)[1])


def pad(m, k):
    """A white enamel puck with a gold rim, facing the way the marble bounces; its middle is where the marble hits."""
    n2 = normal(k)
    n, e = np.array([n2[0], 0, n2[1]]), np.array([n2[1], 0, -n2[0]])
    Rm = np.stack([e, [0, 1, 0], n], 1)
    if np.linalg.det(Rm) < 0:
        Rm = np.stack([-e, [0, 1, 0], n], 1)
    h = hit(k)
    c = np.array([h[0], YM, h[1]]) - n * (R + TH)
    A, B_, ex = 0.37, 0.36, 2.0 / 3.2
    t = np.linspace(0, 2 * math.pi, 41)
    out = np.stack([A * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** ex, B_ * np.sign(np.sin(t)) * np.abs(np.sin(t)) ** ex], -1)
    prof = [(0.0, 1.0), (0.45, 1.0), (0.80, 0.98), (0.90, 0.86), (0.965, 0.55), (0.985, 0.25)]
    low = [(0.985, 0.0), (0.97, -0.55), (0.88, -0.95), (0.0, -1.0)]
    m.begin()
    for q, u0 in ((prof, 0.0), (low, 1.0)):
        V = np.array([np.c_[out * r, np.full(len(t), z * TH)] for r, z in q])
        i = np.arange(len(q) * len(t)).reshape(len(q), len(t))
        Tq = np.concatenate([np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:]], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 3)])
        uv = np.array([np.c_[np.full(len(t), (r if u0 == 0 else 1.0 + (1 - r)) * 0.37), np.zeros(len(t))] for r, _ in q])
        m.add(V, None, Tq, "pad", uv.reshape(-1, 2), lin(COL[SONG[k % N][0]]), -2, R=Rm, t=c)
    m.tube(np.c_[out * 0.99, np.full(len(t), 0.10 * TH)] @ Rm.T + c, 0.021, "gold", 8, closed=True, cap=False)
    m.tube([c + (0, B_ * 0.9, 0) - n * 0.02, c + (0, -YM, 0) - n * 0.02], 0.036, "gold", 10, cap=False)
    m.end()
    m.lathe([(0.115, 0.0), (0.115, 0.022), (0.095, 0.036), (0, 0.036)], "gold", 24, (c[0] - n[0] * 0.02, 0.0, c[2] - n[2] * 0.02), rotx(math.pi / 2), smooth=False)
    return n


def rail(m, k):
    s_ = np.linspace(0.20, 0.84, 46)
    P = np.array([path(k, s) for s in s_])
    d = norm(np.gradient(P, axis=0))
    nn = np.stack([d[:, 1], -d[:, 0]], -1)                   # under the marble
    r, gap = 0.034, 0.135
    q = P + nn * math.sqrt((R + r) ** 2 - gap ** 2)
    L = np.c_[q[:, 0], np.full(len(q), YM), q[:, 1]]
    for sg in (-1, 1):
        m.tube(L + (0, sg * gap, 0), r, "gold", 12)
    for j in (4, 23, 42):
        o = np.array([nn[j, 0], 0, nn[j, 1]])
        a = L[j] + o * 0.10
        m.tube([L[j] + (0, -gap, 0) + o * 0.02, a + (0, -gap * 0.6, 0), a + (0, gap * 0.6, 0), L[j] + (0, gap, 0) + o * 0.02], 0.020, "gold", 8)
        m.tube([a, (a[0], 0.0, a[2])], 0.026, "gold", 8, cap=False)
        m.lathe([(0.085, 0.0), (0.085, 0.02), (0, 0.028)], "gold", 18, (a[0], 0.0, a[2]), rotx(math.pi / 2), smooth=False)


def main():
    m = Mesh()
    m.mat("pad", lin("#fbf8f1"), 0.055)
    m.mats[-1][23] = 3.4                                      # how fast the colour spreads over a pad, metres a second
    m.mat("gold", lin("#ffc65a"), 0.85, metal=1)
    g = np.array([(1 - 0.62) / D[0], -0.62 / -D[1]])         # the wall's colours run down it and repeat after one loop
    m.mat("wall", (1, 1, 1), 0.0, tex=21, p=(g[0], g[1]))
    lo, hi = -12.0, 1.0 * D[0] + 14
    # a band of wall along the path is all the camera can see
    nx = int((hi - lo) / 0.30)
    xs = np.linspace(lo, hi, nx + 1)
    zc = np.interp(xs, [q[0] for q in map(hit, range(-N, 2 * N))], np.minimum.accumulate([q[1] for q in map(hit, range(-N, 2 * N))]))
    zc = np.convolve(np.pad(zc, 20, mode="edge"), np.ones(41) / 41, "valid")
    dz = np.linspace(-13, 13, 88)
    V = np.stack([np.broadcast_to(xs[:, None], (nx + 1, 88)), np.zeros((nx + 1, 88)), zc[:, None] + dz[None]], -1)
    i = np.arange((nx + 1) * 88).reshape(nx + 1, 88)
    Tq = np.concatenate([np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:]], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 3)])
    m.add(V, np.broadcast_to([0, -1.0, 0], V.shape), Tq, "wall", V[..., [0, 2]].reshape(-1, 2))
    ks = [k for k in range(-N, 2 * N) if -9 < hit(k)[0] < D[0] + 9]
    ns = [pad(m, k) for k in ks]
    for k in ks:
        if KIND[k % N] == "rail":
            rail(m, k)
    cr.start(F, exposure=-0.05, bloom=0.20)
    parts = cr.finish_mesh(m)
    t = np.arange(F) / FPS
    when = lambda k: T0[k % N] + T * (k // N)
    for o, k, n in zip(parts, ks, ns):
        a = t - when(k)
        x = np.maximum(a, 0)
        dip = np.where(a > 0, -0.085 * np.exp(-x / 0.085) * np.sin(x * 34 + 0.35), 0)
        cr.animate(o, loc=dip[:, None] * n, glow=np.where(a >= -1e-6, x + 1e-3, 0))
    # coloured spots and light rings on the wall
    rows = [[hit(k)[0] - normal(k)[0] * 0.30, hit(k)[1] - normal(k)[1] * 0.30, when(k), *lin(COL[SONG[k % N][0]]), 0.62 if DUR[k % N] < 0.2 else 0.84 if DUR[k % N] < 0.5 else 1.05, 0] for k in range(-N, N)]
    cr.st["tex.f32"] = np.array(rows, np.float32)
    M2 = marble(t)
    M = np.c_[M2[:, 0], np.full(F, YM), M2[:, 1]]
    fine = np.arange(F * 16) / (FPS * 16)
    Q = marble(np.append(fine, T))
    ds = np.linalg.norm(np.diff(Q, axis=0), axis=1)
    ang = np.concatenate([[0], np.cumsum(ds)])[:-1:16] / R * 0.55
    turn = ds.sum() / R * 0.55
    ang *= 2 * math.pi * round(turn / (2 * math.pi)) / turn
    rot = Ro.from_rotvec(np.outer(ang, [0, 1, 0])).as_matrix() @ Ro.from_euler("xyz", [0.75, 0.55, 0.3]).as_matrix()
    cr.KIND["rainbow"] = (0, 6, 0.0)
    cr.marbles("ball", M[:, None], [R], [np.array([1.0, 1.0, 1.0])], ["rainbow"], [np.array([1.0, 1.0, 1.0])], rot[:, None])
    # little sparks jump off every hit
    pts = [[] for _ in range(F)]
    for k in range(-8, N):
        r = np.random.default_rng(300 + k % N)
        c = lin(COL[SONG[k % N][0]])
        h, n = hit(k), normal(k)
        q0 = np.array([h[0] - n[0] * R, YM - 0.05, h[1] - n[1] * R])
        for _ in range(9):
            v = np.array([r.uniform(-1.6, 1.6), r.uniform(-1.9, 0.2), r.uniform(-0.8, 1.8)]) + 1.5 * np.array([n[0], 0, n[1]])
            sz, life = r.uniform(0.030, 0.062), r.uniform(0.35, 0.65)
            for f in range(max(0, int(math.ceil(when(k) * FPS))), min(F, int((when(k) + life) * FPS) + 1)):
                a = f / FPS - when(k)
                u = a / life
                if 0 <= u < 1:
                    p = q0 + v * a + np.array([0, 0, -4.5]) * a * a
                    pts[f].append([*p, sz * (1 - u) ** 0.5, *(c * 1.6 + 0.25), 4])
    points(pts, F)
    cr.world((1.0, 0.97, 0.96), (0.90, 0.80, 0.86), 0.0, strength=0.50)
    cr.light("SUN", (5.2, -6.4, 5.0), (0, 0, 0), 2.6, (1.0, 0.95, 0.88), 0.11)
    cr.st["extra"] = dict(bake=(24, 128, 2), dynkey=10, aathr=0.05, tex=(len(rows), 8))
    # the camera floats along: a smoothed copy of the path, a little ahead of the marble
    X = marble(np.arange(0, T, 1 / 240)) - np.outer(np.arange(0, T, 1 / 240) / T, D)
    w_ = np.fft.fftfreq(len(X), 1 / 240)[:, None]
    lowp = lambda sg: np.fft.ifft(np.fft.fft(X, axis=0) * np.exp(-0.5 * (2 * np.pi * w_ * sg) ** 2), axis=0).real[::8]
    base = lowp(0.42) + np.outer(t / T, D)
    vel = (np.roll(lowp(0.55), -1, 0) - np.roll(lowp(0.55), 1, 0)) * FPS / 2 + D / T
    c = base + vel * 0.17 + (-0.10, -0.30)
    a = 2 * math.pi * t / T
    look = np.c_[c[:, 0], np.full(F, -0.3), c[:, 1]]
    pos = look + np.c_[-2.3 + 1.0 * np.sin(a + 0.6), -11.0 + 0.6 * np.cos(2 * a), 2.7 + 0.6 * np.sin(2 * a)]
    cr.camera(pos, look, 39.5, F=F)
    run(NAME, OUT, audio)


CHORD = {"D": (38, (57, 62, 66)), "A7": (45, (57, 61, 67))}


def audio(path_):
    ev = []
    for i, (n, d, _, kind) in enumerate(SONG):
        f, t = mtof(n), T0[i]
        gap = min((T0[j] - T0[i]) % T or T for j in range(N) if SONG[j][0] == n)
        t1 = snd.on_phase(t, f)
        px = 0.25 * math.sin(i * 1.7)
        ev += [(t1, snd.choke(snd.chime(f, 0.8), gap), 0.50, px), (t1, snd.choke(snd.kalimba(f), gap), 0.62, px), (t1, snd.choke(snd.pizz(f, 0.26), gap), 0.34, px)]
        ev.append((t, snd.wood(1250, 0.008, 0.6), 0.10, px))
        if kind == "rail":                                   # rolling down the wires
            nr = int(0.50 * snd.SR)
            y = snd.sig.lfilter(*snd.sig.butter(2, [900 / (snd.SR / 2), 4200 / (snd.SR / 2)], btype="band"), np.random.default_rng(4).standard_normal(nr))
            y *= np.minimum(1, np.arange(nr) / (0.05 * snd.SR)) * np.minimum(1, (nr - np.arange(nr)) / (0.10 * snd.SR)) * (0.7 + 0.3 * np.sin(2 * np.pi * 23 * np.arange(nr) / snd.SR))
            ev.append((t + 0.14, y, 0.20, 0.1))
            for h, q in enumerate((62, 66, 69, 74)):         # and a harp run that fills the long note
                ev.append((t + (0.5 + 0.5 * h) * 2 * U * 0.8 + 0.10, snd.harp(mtof(q)), 0.26, 0.4 - 0.2 * h))
    prog = ["D", "A7", "D", "D", "A7", "A7", "D", "A7", "D", "A7", "D", "D", "A7", "A7", "D", "D"]
    for b, ch in enumerate(prog):
        t = b * 4 * U
        root, tri = CHORD[ch]
        for k in range(2):
            ev.append((t + 2 * k * U, snd.pizz(mtof(root + (7 if k and ch == "D" else 0) - (5 if k and ch == "A7" else 0)), 0.32), 0.74, -0.15))
            for j, q in enumerate(tri):
                ev.append((t + (2 * k + 1) * U + 0.003 * j, snd.pizz(mtof(q), 0.13), 0.20, (j - 1) * 0.5))
            ev.append((t + (2 * k + 1) * U, snd.noise(6500, 13000, 0.012, 0.05), 0.07, 0.3))
        if b % 2 == 0 or prog[b - 1] != ch:
            ev.append((t - 0.06, snd.pad([mtof(q) for q in tri], 4 * U * (2 if prog[(b + 1) % 16] == ch else 1) + 0.6, 1000), 0.10, 0.0))
    snd.loop_mix(ev, T, 0.30, path_)


def plan():
    import cv2
    print("notes", N, "loop", T, "s", F, "frames; one loop moves", D.round(2))
    S_ = 46
    im = np.full((int((-D[1] + 8) * S_), int((D[0] + 6) * S_), 3), 245, np.uint8)
    xy = lambda p: (int((p[0] + 2.5) * S_), int((3 - p[1]) * S_))
    tt = np.arange(0, T + 0.4, 1 / 480)
    M = marble(tt)
    for a, b in zip(M[:-1], M[1:]):
        cv2.line(im, xy(a), xy(b), (200, 120, 60), 2)
    bad = []
    for k in range(N + 3):
        n = normal(k)
        c = hit(k) - n * (R + TH)
        e = np.array([-n[1], n[0]])
        cv2.line(im, xy(c - e * 0.36), xy(c + e * 0.36), (40, 40, 220), 7)
        cv2.putText(im, str(k), xy(c - n * 0.3), 0, 0.5, (0, 0, 0), 1)
        tk = T0[k % N] + T * (k // N)                        # clearance: the marble against this pad while it isn't its turn
        q = M - c
        a, b = np.abs(q @ e), np.abs(q @ n)
        dist = np.hypot(np.maximum(a - 0.36, 0), np.maximum(b - TH, 0)) - R
        far = np.abs(tt - tk) > 0.02
        if dist[far].min() < -0.015:
            j = np.where(far)[0][dist[far].argmin()]
            bad.append((k, round(float(dist[far].min()), 3), round(float(tt[j] - tk), 2)))
    print("pads the marble would clip (pad, depth, when):", bad)
    cv2.imwrite(os.path.join(BUILD, "plan.png"), im)


if __name__ == "__main__":
    if sys.argv[1:2] == ["plan"]:
        plan()
    else:
        main()
