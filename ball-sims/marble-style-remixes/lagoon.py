"""Lagoon run: five glowing marbles race down a white track over a beach, through bumpers, sliding bars and turnstiles, chased by the
camera. The course, the sea and the sand all repeat every L metres and the pack ends where it began, so twelve seconds loop."""
from remix import *
import lagoon_race as C
import sound as snd
from sound import mtof
from scipy.ndimage import gaussian_filter1d
from scipy.spatial.transform import Rotation as Ro

NAME, OUT = "lagoon", "Marble_Lagoon_Run"
L, T, R = C.L, C.T, C.R
F = int(T * FPS)
ZW, WH, WT = -1.25, 0.46, 0.14                              # still water, wall height and thickness
RAIN = ["#ff2a5f", "#ff7a14", "#ffc917", "#46cf2c", "#12c2c9", "#2f7bff", "#8b45ff", "#ff45b8"]
BALLS = [("#00c8ff", "#0071e0"), ("#ff1f38", "#b8001f"), ("#ffcf00", "#ff8a00"), ("#a02bff", "#5a0fd0"), ("#1fdc4a", "#008f3a")]
STEP = 0.25
NX, NY = int(80 / STEP), int(L / STEP)


def field(scale, seed):
    """Smooth random hills, -1..1 or so, that repeat every L metres in y."""
    a = np.random.default_rng(seed).standard_normal((NX, NY))
    a = gaussian_filter1d(gaussian_filter1d(a, scale / STEP / 2.4, axis=0, mode="wrap"), scale / STEP / 2.4, axis=1, mode="wrap")
    return a / a.std()


HG = 0.42 * field(8.5, 3) + 0.16 * field(3.6, 4) + 0.05 * field(1.3, 5) - 0.16
HG = np.where(HG < 0, HG * 1.9, HG)                         # the sea floor drops away faster than the sand rises


def ground(x, y):
    """Height of the sand over the still water."""
    fx, fy = (np.asarray(x, float) + 40) / STEP, np.mod(np.asarray(y, float), L) / STEP
    ix, iy = np.floor(fx).astype(int), np.floor(fy).astype(int)
    a, b = fx - ix, fy - iy
    g = lambda i, j: HG[np.clip(ix + i, 0, NX - 1), (iy + j) % NY]
    return (g(0, 0) * (1 - a) + g(1, 0) * a) * (1 - b) + (g(0, 1) * (1 - a) + g(1, 1) * a) * b


def sheet(m, P, mat, flip=False, vc=None, uv=None, N=None):
    """A grid of points (a, b, 3) as a surface."""
    a, b = P.shape[:2]
    i = np.arange(a * b).reshape(a, b)
    Tq = np.concatenate([np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:]], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 3)])
    m.add(P, N, Tq[:, ::-1] if flip else Tq, mat, uv, vc)


def capsule(m, p, q, r, mat, vc=None, n=16):
    m.tube([p, (np.asarray(p, float) + q) / 2, q], r, mat, n, vc=vc)


def build():
    m = Mesh()
    P = lambda n, h, s=0.05, **k: m.mat(n, lin(h), s, **k)
    P("track", "#f7f7f4", 0.03, rough=0.4)
    P("wall", "#ffffff", 0.04)
    m.mat("shore", lin("#e9cf9f"), 0.0, tex=19, p=(T, L))
    P("rock", "#8d8274", 0.0)
    m.mat("paint", (1, 1, 1), 0.06, hit=0.9)
    m.mat("plain", (1, 1, 1), 0.05)
    P("steel", "#dfe3ea", 0.4, metal=1)
    y0, y1 = -16.0, 152.0
    # sand and sea: one sheet, flat where the water covers it
    xs, ys = np.arange(-38, 38.01, 0.30), np.arange(y0, y1 + 0.01, 0.30)
    X, Yy = np.meshgrid(xs, ys, indexing="ij")
    hg = ground(X, Yy)
    sheet(m, np.stack([X, Yy, ZW + np.maximum(hg, 0)], -1), "shore", uv=np.stack([hg, 0 * hg], -1).reshape(-1, 2))
    # track
    ys = np.arange(y0, y1 + 0.01, 0.2)
    c, h = C.cx(ys), C.hw(ys)
    u = np.linspace(-1, 1, 15)
    Yy = np.broadcast_to(ys, (15, len(ys)))
    sheet(m, np.stack([c + u[:, None] * h, Yy, 0 * Yy], -1), "track")
    for s in (-1, 1):
        prof = [(0, 0), (0, WH - 0.03), (0.03, WH), (WT - 0.03, WH), (WT, WH - 0.03), (WT, -0.24), (0, -0.24)]
        for a, b in zip(prof[:-1], prof[1:]):
            q = np.linspace(0, 1, 3 if abs(a[1] - b[1]) > 0.2 else 2)
            off, z = a[0] + (b[0] - a[0]) * q, a[1] + (b[1] - a[1]) * q
            sheet(m, np.stack([c + s * (h + off[:, None]), np.broadcast_to(ys, (len(q), len(ys))), np.broadcast_to(z[:, None], (len(q), len(ys)))], -1), "wall", flip=s > 0)
    lib = dict(bars=[], turns=[])
    glow = [m.glow() for _ in range(len(C.BUMP))]            # one light per bumper and course, shared by all its copies
    for k in range(-1, 3):
        o = k * L
        for i, (x, y, r) in enumerate(C.BUMP):               # bumpers in rainbow rows, tops rounded
            if not y0 < y + o < y1:
                continue
            row = int(round((y - 7.4) / 1.38))
            t = np.linspace(0, math.pi / 2, 13)
            rim = [(r - 0.13 + 0.13 * math.cos(a), 0.30 + 0.13 * math.sin(a)) for a in t]
            for pf in ([(r, 0.0), (r, 0.30)], rim, [(r - 0.13, 0.43), (0.0, 0.43)]):
                m.lathe(pf, "paint", 48, (x, y + o, 0), vc=lin(RAIN[row % 8]), glow=glow[i])
        for i, (y, sd, e0, e1, cyc, ph, r) in enumerate(C.BARS):
            g = m.begin()
            col = lin(RAIN[(i + 1) % 8])
            cc, hh = float(C.cx(y)), float(C.hw(y))
            a = np.array([cc + sd * (hh + 2.6), y + o - 2.6 * 0.42, 0.26])
            b = np.array([cc + sd * hh, y + o, 0.26])
            capsule(m, a, b, r, "plain", col, 18)
            m.sphere(b, r * 1.18, "plain", 18, vc=(1, 1, 1))
            m.end()
            lib["bars"].append((g, i))
            m.box((cc + sd * (hh + WT / 2 + 0.03), y + o - 0.05, 0.27), (0.17, 0.40, 0.31), "plain", 0.1, bevel=0.05, vc=(1, 1, 1))
        for i, (x, y, ln, na, tu, ph, r) in enumerate(C.TURN):
            g = m.begin()
            m.lathe([(0.26, 0.02), (0.26, 0.40), (0.20, 0.48), (0.0, 0.48)], "plain", 26, (x, y + o, 0), vc=(1, 1, 1), smooth=False)
            for j in range(int(na)):
                an = ph + 2 * math.pi * j / na
                d = np.array([math.cos(an), math.sin(an), 0])
                capsule(m, np.array([x, y + o, 0.27]) + d * 0.2, np.array([x, y + o, 0.27]) + d * ln, r, "plain", lin(RAIN[(2 * j + 5 * i) % 8]), 16)
                m.sphere(np.array([x, y + o, 0.27]) + d * ln, r * 1.35, "plain", 14, vc=lin(RAIN[(2 * j + 5 * i) % 8]))
            m.end()
            lib["turns"].append((g, i, x, y + o))
    for y in np.arange(y0 + 1.5, y1, 6.25):                  # posts
        for s in (-1, 1):
            x = float(C.cx(y)) + s * (float(C.hw(y)) * 0.8)
            m.tube([(x, y, -0.2), (x, y, ZW - 0.1)], 0.13, "wall", 14, cap=False)
    # the beach: rocks, umbrellas, towels, balls, boards and starfish, the same every L metres
    g = np.random.default_rng(12)
    clear = lambda x, y, d: all(abs(x - C.cx(y + q)) > C.hw(y + q) + d for q in (-1.5, 0, 1.5))
    spots = []

    def spot(lo, hi, d, gap, xr=13):
        for _ in range(4000):
            x, y = g.uniform(-xr, xr), g.uniform(0, L)
            if lo < ground(x, y) < hi and clear(x, y, d) and all(math.hypot(x - a, (y - b + L / 2) % L - L / 2) > gap + e for a, b, e in spots):
                spots.append((x, y, gap))
                return x, y
        return None
    things = []
    for _ in range(6):
        things.append(("umbrella", spot(0.16, 2, 1.7, 1.5)))
    for _ in range(3):
        things.append(("ball", spot(0.10, 2, 1.0, 0.6)))
    for _ in range(4):
        things.append(("board", spot(0.05, 2, 1.4, 1.0)))
    for _ in range(26):
        things.append(("rock", spot(-0.9, 0.35, 0.9, 0.7, 24)))
    for _ in range(9):
        things.append(("star", spot(0.05, 2, 0.5, 0.3, 9)))
    for i, (kind, p) in enumerate(things):
        if p is None:
            continue
        x, y = p
        z = ZW + max(float(ground(x, y)), 0)
        col = [lin(RAIN[(3 * i + 1) % 8]), np.ones(3)]
        an, sz = g.uniform(0, 6.28), g.uniform(0.7, 1.3)
        lump = g.standard_normal((3, 3)), g.uniform(0, 6.28, 3)
        for k in range(-1, 3):
            if not y0 < y + k * L < y1:
                continue
            o = np.array([x, y + k * L, z])
            if kind == "umbrella":
                tl = rotx(0.16) @ rotz(an)
                m.tube([o + (0, 0, -0.1), o + tl @ (0, 0, 1.55)], 0.035, "wall", 8)
                for j in range(8):
                    q = np.linspace(0, 1, 7)
                    pf = np.stack([1.18 * np.sin(q * 1.25) / math.sin(1.25), 1.55 - 0.42 * (1 - np.cos(q * 1.25)) / (1 - math.cos(1.25))], -1)[::-1]
                    m.lathe(pf, "plain", 5, o, R=tl, vc=col[j % 2], arc=(j * math.pi / 4, (j + 1) * math.pi / 4))
                w = rotz(an * 1.7)
                m.box(o + w @ np.array([1.25, 0.2, 0.03]), (0.42, 0.85, 0.02), "plain", 0.12, R=w, vc=lin(RAIN[(5 * i + 4) % 8]))
                for s_ in (-0.5, 0.5):
                    m.box(o + w @ np.array([1.25, 0.2 + s_, 0.036]), (0.425, 0.07, 0.02), "plain", 0.12, R=w, vc=(1, 1, 1))
            elif kind == "ball":
                for j in range(6):
                    q = np.linspace(-math.pi / 2, math.pi / 2, 15)
                    m.lathe(np.stack([0.33 * np.cos(q), 0.33 * np.sin(q)], -1), "plain", 5, o + (0, 0, 0.31), R=rotx(0.7) @ rotz(an), vc=np.ones(3) if j % 2 else lin(RAIN[(j + 1 + i) % 8]), arc=(j * math.pi / 3, (j + 1) * math.pi / 3))
            elif kind == "board":
                w = rotz(an)
                m.sphere(o + (0, 0, 0.06), 1.0, "plain", 24, vc=col[0], sc=(0.29, 1.15, 0.055), R=w)
                m.sphere(o + (0, 0, 0.068), 1.0, "plain", 20, vc=(1, 1, 1), sc=(0.055, 1.10, 0.055), R=w)
            elif kind == "star":
                w = rotz(an)
                pt = np.array([((0.20 if j % 2 == 0 else 0.085) * math.cos(j * math.pi / 5), (0.20 if j % 2 == 0 else 0.085) * math.sin(j * math.pi / 5)) for j in range(10)])
                m.prism(pt, 0, 0.06, "plain", o, w, vc=lin("#ff7a3a"), bevel=0.3)
            else:
                n0 = len(m.st)
                m.sphere((0, 0, 0), 1.0, "rock", 22)
                V, N_, uv, vc, T_, mt, gl = m.st.pop()
                d = V + 0
                amp = sum(0.13 * np.sin(d @ (lump[0][j] * 1.9) + lump[1][j]) for j in range(3)) + 0.05 * np.sin(d @ np.array([7.0, 3.1, 5.3]) + an) + 0.03 * np.sin(d @ np.array([11.0, 13.1, 9.3]))
                V = V * (1 + amp)[:, None] * np.array([0.62, 0.48, 0.46]) * sz
                wet = np.clip((V[:, 2] + o[2] - ZW) / 0.22, 0, 1)
                V = V @ rotz(an).T
                m.add(V, None, T_, "rock", vc=np.outer(0.5 + 0.5 * wet, [1, 1, 1]) * (0.85 + 0.9 * amp)[:, None], t=o + (0, 0, 0.05 * sz))
    return m, lib, glow


def main():
    Q, H, t0 = C.pick()
    m, lib, glow = build()
    cr.start(F, exposure=-0.04, bloom=0.18)
    cr.finish_mesh(m)
    t = np.arange(F) / FPS
    P = Q[:-1:2]                                             # sixty positions a second down to thirty
    tt = t + t0
    for g, i in lib["bars"]:
        y, sd, e0, e1, cyc, ph, r = C.BARS[i]
        e = e0 + e1 * np.sin(2 * math.pi * cyc / T * tt + ph)
        cr.animate(g, loc=np.c_[-sd * e, 0.42 * e, 0 * e])
    for g, i, x, y in lib["turns"]:
        a = 2 * math.pi * C.TURN[i][4] / T * tt
        A = Ro.from_rotvec(np.outer(a, [0, 0, 1])).as_matrix()
        c = np.array([x, y, 0])
        cr.animate(g, rot=A, loc=c - A @ c)
    for i, g in enumerate(glow):
        hs = H[H[:, 2] == i][:, 0]
        cr.st["glow"][:, g] = sum((np.where((t - q) % T < 1.0, np.exp(-((t - q) % T) / 0.12), 0) for q in hs), np.zeros(F)).clip(0, 1.2)
    pos = np.concatenate([P, np.full((F, C.M, 1), R)], -1)
    # rolling, with the odd bit of turn left at the end spread over the loop
    q, rot = [Ro.identity()] * C.M, np.zeros((F, C.M, 3, 3))
    D = np.diff(Q[::2], axis=0)
    for f in range(F + 1):
        if f < F:
            for i in range(C.M):
                rot[f, i] = q[i].as_matrix()
                q[i] = Ro.from_rotvec(np.array([-D[f, i, 1], D[f, i, 0], 0]) / R) * q[i]
    for i in range(C.M):
        fix = q[i].inv().as_rotvec()
        for f in range(F):
            rot[f, i] = Ro.from_rotvec(fix * (f / F)).as_matrix() @ rot[f, i]
    cr.KIND["lamp"] = (0, 3, 0.22)
    cr.marbles("pack", pos, [R] * C.M, [lin(a) for a, _ in BALLS], ["lamp"] * C.M, [lin(b) for _, b in BALLS], rot)
    pl = np.zeros((F, C.M, 8), np.float32)
    pl[:, :, :3], pl[:, :, 3] = pos + (0, 0, 0.12), 2.6
    for i, (a, _) in enumerate(BALLS):
        pl[:, i, 4:7] = lin(a) * 1.25
    cr.st["pl.f32"] = pl.reshape(F, -1)
    cr.world((0.085, 0.30, 0.80), (0.60, 0.79, 0.94), 0.0, strength=0.40)
    cr.light("SUN", (-5.2, -3.4, 7.8), (0, 0, 0), 2.15, (1.0, 0.94, 0.82), 0.03)
    cr.st["meta"].update(skymode=2, fog=0.0045, fogcol=(0.40, 0.60, 0.70))
    cr.st["extra"] = dict(bake=(16, 160, 3), dynkey=10, dynoff=0.03, aathr=0.05)
    # the camera flies behind the pack at the loop's even pace, easing toward where the pack really is
    mean = Q[:-1, :, 1].mean(1) - L * np.arange(len(Q) - 1) / (len(Q) - 1)
    mean = gaussian_filter1d(mean, 0.7 * 60, mode="wrap")[::2]
    yc = L * t / T + mean
    fx = gaussian_filter1d(np.tile(C.CXp, 1), 55, mode="wrap")
    cxs = lambda y: np.interp(np.mod(y, L), np.append(C.Yg, L), np.append(fx, fx[0]))
    w = 2 * math.pi * t / T
    cam = np.c_[cxs(yc - 3) * 0.7 + 0.9 * np.sin(w + 0.8), yc - 6.4, 6.9 + 0.5 * np.sin(w + 2.4)]
    look = np.c_[cxs(yc + 3) * 0.8, yc + 2.9, 0 * t - 0.2]
    cr.camera(cam, look, 60, F=F)
    globals()["HITS"] = H
    run(NAME, OUT, audio)


def audio(path):
    """An easy marimba tune of our own in C, and every knock against an obstacle rings a note of the same scale."""
    H = globals()["HITS"]
    B_ = 60 / 160
    ev = []
    tune = [(0, 67), (0.75, 72), (1.5, 76), (2, 79), (3, 76), (3.5, 74), (4, 72), (4.75, 74), (5.5, 76), (6, 74), (7, 71), (7.5, 67),
            (8, 69), (8.75, 72), (9.5, 76), (10, 81), (11, 79), (11.5, 76), (12, 77), (12.75, 76), (13.5, 74), (14, 72), (15, 74), (15.5, 76),
            (16, 79), (16.75, 76), (17.5, 72), (18, 76), (19, 79), (19.5, 84), (20, 83), (20.75, 79), (21.5, 74), (22, 79), (23, 74), (23.5, 71),
            (24, 72), (24.75, 76), (25.5, 81), (26, 79), (27, 76), (27.5, 72), (28, 74), (28.75, 77), (29.5, 76), (30, 74), (31, 71), (31.5, 74)]
    for b, n in tune:
        ev += [(b * B_, snd.kalimba(mtof(n)), 0.44, 0.1), (b * B_, snd.wood(mtof(n), 0.09, 0.4), 0.42, 0.1)]
    chords = [("C", 48, (60, 64, 67)), ("G", 43, (59, 62, 67)), ("Am", 45, (60, 64, 69)), ("F", 41, (60, 65, 69)), ("C", 48, (60, 64, 67)), ("G", 43, (59, 62, 67)), ("Am", 45, (60, 64, 69)), ("G", 43, (59, 62, 65))]
    for bar, (_, r, ch) in enumerate(chords):
        for k in range(4):
            tb = (bar * 4 + k) * B_
            ev.append((tb, snd.pizz(mtof(r if k % 2 == 0 else r + 7), 0.30), 0.74, -0.15))
            for j, n in enumerate(ch):
                ev.append((tb + B_ / 2 + 0.008 * j, snd.pizz(mtof(n), 0.16), 0.17, (j - 1) * 0.5))
            ev.append((tb + B_ / 2, snd.noise(5000, 12000, 0.018, 0.07), 0.07, 0.3))
            if k % 2:
                ev.append((tb, snd.noise(1200, 5200, 0.045, 0.16), 0.13, -0.1))
        ev.append((bar * 4 * B_ - 0.06, snd.pad([mtof(n) for n in ch], 4 * B_ + 0.7, 900), 0.10, 0.0))
    penta = [72, 74, 76, 79, 81, 84, 86, 88]
    last = {}
    for tt, i, ob, sp, y in H[np.argsort(H[:, 0])]:
        if ob == 3000 and sp < 2.0:
            continue
        if tt - last.get((int(i), int(ob)), -1) < 0.09:
            continue
        last[(int(i), int(ob))] = tt
        g = min(1.0, sp / 6.0)
        if 0 <= ob < 1000:
            row = int(round((C.BUMP[int(ob)][1] - 7.4) / 1.38))
            ev.append((tt, snd.chime(mtof(penta[row % 8]), 0.35), 0.17 * g, float(np.clip(C.BUMP[int(ob)][0] / 3, -0.6, 0.6))))
        ev.append((tt, snd.wood(1500 + 260 * i if ob < 0 else 780 + 90 * i, 0.009, 0.8), 0.24 * g, 0.0))
    snd.loop_mix(ev, T, 0.26, path)


if __name__ == "__main__":
    main()
