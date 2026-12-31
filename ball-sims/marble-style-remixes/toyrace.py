"""Toy race: six marbles race down a white plastic marble run through a sunny room. Every note of The Entertainer lights up the next stretch of track
just ahead of the leader. The run leaves through an arch into the same room again, one storey lower, so frame F is frame 0."""
from remix import *
from scipy.ndimage import gaussian_filter1d
from scipy.spatial.transform import Rotation as Ro
import sound as snd
from sound import mtof
import toyrace_sim as sim
from toyrace_sim import C, D, DISH, HW, R, SL, TAG, TW, ZD

NAME, OUT, SEED = "toyrace", "Marble_Toy_Race_Never_Ends", int(os.environ.get("SEED", 52))
T, F = sim.T, int(sim.T * FPS)
U = 0.1875
# Joplin, The Entertainer: the first eight bars and their upbeat, in sixteenths
_e = [(74, 1), (75, 1), (76, 1), (84, 2), (76, 1), (84, 2), (76, 1), (84, 6)]
SONG = _e + [(84, 1), (86, 1), (87, 1), (88, 1), (84, 1), (86, 1), (88, 2), (83, 1), (86, 2), (84, 6)] \
    + _e + [(81, 1), (79, 1), (78, 1), (81, 1), (84, 1), (88, 2), (86, 1), (84, 1), (81, 1), (86, 7)]
N = len(SONG)
DUR = np.array([d for _, d in SONG]) * U
T0 = np.concatenate([[0], np.cumsum(DUR)[:-1]])
assert abs(DUR.sum() - T) < 1e-9
RAIN = ["#ff2f55", "#ff7a14", "#ffc61a", "#5fd02c", "#12c4a8", "#1f9dff", "#6a5cff", "#d44bff"]
BALL = ["#8a4dff", "#ff2a3c", "#ffc814", "#1f8fff", "#38c93a", "#ff5fa8"]
CELL = 0.05


def sweep3(m, C3, S3, U3, prof, mat, s=None, vc=None, caps=False):
    """Sweeps a profile of (across, up) along a line in space with its own frame; uv = (distance along, across)."""
    prof = np.asarray(prof, float)
    V = C3[:, None] + S3[:, None] * prof[None, :, :1] + U3[:, None] * prof[None, :, 1:2]
    a, b = V.shape[:2]
    uv = None if s is None else np.stack([np.broadcast_to(s[:, None], (a, b)), np.broadcast_to(prof[None, :, 0], (a, b))], -1).reshape(-1, 2)
    i = np.arange(a * b).reshape(a, b)
    Tq = np.concatenate([np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:]], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 3)])
    m.add(V, None, Tq, mat, uv, vc)
    if caps:
        for k, sg in ((0, 1), (a - 1, -1)):
            q = np.concatenate([[V[k].mean(0)], V[k]])
            t = np.array([(0, 1 + j, 2 + j) for j in range(b - 1)])
            m.add(q, None, t[:, ::sg], mat, None if s is None else np.tile([s[k], 0], (len(q), 1)), vc)


def trough_profile():
    """Closed outline, counter-clockwise seen from behind: the floor and walls inside, rounded lips, and the shell outside."""
    q = np.linspace(-HW, HW, 23)
    inner = np.c_[q, sim.floor_z(q)]
    h0 = sim.floor_z(HW)
    a = np.linspace(0, 1, 6)[1:]
    wall = np.c_[HW + 0.20 * a ** 0.6, h0 + 0.72 * a]
    lip = np.array([(HW + 0.20 + 0.075 - 0.075 * math.cos(t), h0 + 0.72 + 0.075 * math.sin(t)) for t in np.linspace(0, math.pi, 7)[1:]])
    outw = np.array([(HW + 0.35, h0 + 0.40), (HW + 0.29, h0 + 0.10), (HW + 0.10, h0 - 0.16), (HW - 0.35, -0.02), (HW - 0.9, -0.14)])
    right = np.concatenate([inner, wall, lip, outw])
    left = np.concatenate([outw[::-1], lip[::-1], wall[::-1]]) * (-1, 1)
    p = np.concatenate([right, left, inner[:1]])
    return p[::-1]


def spans():
    """The stretches of a lap that have a trough: up to the dish, and from under its hole on."""
    on = np.where(TAG == 4)[0]
    drop = np.where(TAG == 5)[0]
    a = sim.SG[on[0]] + 0.9
    b = sim.SG[drop[0]] + 0.62 * (sim.SG[drop[-1]] - sim.SG[drop[0]])
    return b - SL, a


def cells(lead):
    """When every bit of track lights up, and in what colour: at each note a burst runs from the leader's place to where it will be at the next note."""
    s0, s1 = -1.35 * SL, 2.3 * SL
    n = int((s1 - s0) / CELL)
    x = s0 + (np.arange(n) + 0.5) * CELL
    out = np.zeros((n, 4), np.float32)
    ahead = 1.2
    st = np.array([lead(t) for t in T0]) + ahead
    k = np.arange(-2 * N, 3 * N)
    S = st[k % N] + SL * (k // N)
    i = np.clip(np.searchsorted(S, x, side="right") - 1, 0, len(k) - 1)
    out[:, 0] = T0[k[i] % N] + T * (k[i] // N) + (x - S[i]) / 42.0
    lo = [RAIN.index(c) for c in RAIN]
    order = {n_: j for j, n_ in enumerate(sorted({p for p, _ in SONG}))}
    col = np.array([lin(RAIN[lo[order[SONG[j][0]] * 3 % 8]]) for j in range(N)])
    for j in range(1, N):                                    # neighbours never share a colour
        if np.allclose(col[j], col[j - 1]):
            col[j] = lin(RAIN[(order[SONG[j][0]] * 3 + 4) % 8])
    out[:, 1:] = col[k[i] % N]
    return out, s0


def track(m, lap):
    o = D * lap
    a, b = spans()
    prof = trough_profile()
    s = np.arange(a, b + 0.01, 0.16) + SL * lap
    sweep3(m, sim.look(C, s, D), sim.look(sim.SIDE, s), sim.look(sim.UP, s), prof, "track", s, caps=True)
    # the dish, cut along the marbles' spiral so its colours follow them round
    on = np.where(TAG == 4)[0]
    r0, nr, tu = DISH[2] - 0.75, 26, 1.80
    q_ = lambda u: r0 + (0.62 - r0) * np.clip(u, 0, 1) ** 1.12
    # distance along by angle, since the spiral is faster on the outside
    ang = np.unwrap(np.arctan2(C[on, 1] - DISH[1], C[on, 0] - DISH[0]))
    dist = lambda u: np.interp(2 * math.pi * tu * u, ang - round(ang[0] / (2 * math.pi)) * 2 * math.pi, sim.SG[on]) + SL * lap

    def zd(q):
        return sim.dish_z(np.minimum(q, r0 + 0.25), ZD) + 0.22 * np.maximum(q - r0 - 0.25, 0) ** 2 * 2.2
    e = 1 / tu
    mid_in, mid_out = lambda u: (q_(u) + q_(u + e)) / 2, lambda u: (q_(u) + q_(u - e)) / 2 + 0.012
    rim, hole = lambda u: np.full(len(u), DISH[2]), lambda u: np.full(len(u), DISH[3] * 0.62)
    for u0, u1, fi, fo in ((0, 1 - e, mid_in, rim), (1 - e, e, hole, rim), (e, 1, hole, mid_out)):      # each angle of the dish is covered exactly once
        uu = np.linspace(u0, u1, max(12, int((u1 - u0) * 420)))
        sa = dist(uu)
        w = np.linspace(0, 1, nr)
        Q = fi(uu)[:, None] * (1 - w) + fo(uu)[:, None] * w
        A = 2 * math.pi * tu * uu[:, None]
        for dz, flip in ((0.0, False), (-0.15, True)):
            V = np.stack([DISH[0] + Q * np.cos(A), DISH[1] + Q * np.sin(A), zd(Q) + dz], -1) + o
            g = (zd(Q + 0.01) - zd(Q - 0.01)) / 0.02
            Nn = np.stack([-g * np.cos(A), -g * np.sin(A), np.ones_like(g)], -1) * (-1 if flip else 1)
            i = np.arange(V.shape[0] * nr).reshape(-1, nr)
            Tq = np.concatenate([np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:]], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 3)])
            uv = np.stack([np.broadcast_to(sa[:, None], Q.shape), Q], -1)
            m.add(V, Nn, Tq if flip else Tq[:, ::-1], "track", uv.reshape(-1, 2))
    a_ = np.linspace(math.radians(-8), math.radians(318), 90)      # the rim, open where the ramp comes in
    m.tube(np.c_[DISH[0] + DISH[2] * np.cos(a_), DISH[1] + DISH[2] * np.sin(a_), np.full(90, zd(DISH[2]))] + o, 0.17, "trim", 12, vc=lin("#ffc61a"))
    a_ = np.linspace(0, 2 * math.pi, 50)
    h = DISH[3] * 0.62
    m.tube(np.c_[DISH[0] + h * np.cos(a_), DISH[1] + h * np.sin(a_), np.full(50, zd(h) - 0.05)] + o, 0.10, "trim", 10, vc=lin("#ff2f55"), closed=True, cap=False)


def pole(m, x, y, z, o, col, r=0.42):
    """A stack of toy tubes from the floor to z."""
    n = max(1, int(round(z / 7.0)))
    h = z / n
    for j in range(n):
        c = lin(RAIN[(col + j) % 8])
        m.tube([np.array([x, y, j * h]) + o, np.array([x, y, (j + 1) * h]) + o], r, "trim", 18, vc=c, cap=False)
        m.tube([np.array([x, y, j * h]) + o, np.array([x, y, j * h + 0.75]) + o], r * 1.35, "trim", 18, vc=c, cap=False)
        m.disc(np.array([x, y, j * h + 0.75]) + o, r * 1.35, "trim", 18, vc=c)
    m.lathe([(0, 0), (1.5, 0), (1.5, 0.25), (1.1, 0.5), (0, 0.5)], "trim", 28, np.array([x, y, 0.0]) + o, vc=lin(RAIN[(col + 5) % 8]), smooth=False)


def supports(m, lap):
    o = D * lap
    P2 = C
    j = 0
    for s in np.arange(5.0, SL - 3, 8.4):
        i = int(s / SL * len(C))
        if TAG[i] in (2, 4, 5):
            continue
        p = sim.look(C, np.array(s), D)
        below = (P2[:, 2] < p[2] - 1.5) & (np.hypot(P2[:, 0] - p[0], P2[:, 1] - p[1]) < 3.0)
        t = np.linspace(s - 0.55, s + 0.55, 8)  # a coloured collar where two pieces join
        lab = sim.floor_z(HW)
        col = lin(RAIN[(3 * j) % 8])
        out_ = np.array([(HW + 0.36, lab + 0.50), (HW + 0.47, lab + 0.46), (HW + 0.44, lab + 0.06), (HW + 0.18, lab - 0.30), (HW - 0.33, -0.17), (HW - 0.9, -0.29)])
        prof = np.concatenate([out_, out_[::-1] * (-1, 1)])
        sweep3(m, sim.look(C, t, D) + o, sim.look(sim.SIDE, t), sim.look(sim.UP, t), prof[::-1], "trim", vc=col)
        if not below.any():
            pole(m, p[0], p[1], p[2] - 0.2, o, 3 * j)
        j += 1
    tz = C[TAG == 2][0][2] + 1.9                              # the tower's middle, and arms that hold the turns
    pole(m, TW[0], TW[1], tz, o, 2, 0.95)
    m.sphere(np.array([TW[0], TW[1], tz + 0.2]) + o, 1.25, "trim", 24, vc=lin("#ff2f55"))
    on = np.where(TAG == 2)[0]
    for q in (0.13, 0.38, 0.62, 0.87):                        # arms that hold the loop
        p = C[on[int(q * len(on))]]
        i = on[int(q * len(on))]
        sd = np.sign((np.array([TW[0], TW[1]]) - p[:2]) @ sim.SIDE[i][:2])
        e = p + sim.SIDE[i] * sd * (HW - 0.3) - sim.UP[i] * 0.42      # touches the trough from below, on the side of the pole
        m.tube([np.array([TW[0], TW[1], e[2] - 0.8]) + o, e + o], 0.26, "trim", 12, vc=lin(RAIN[int(q * 8)]))
    for a in np.radians([60, 180, 300]):                      # the dish stands on three legs
        pole(m, DISH[0] + 4.55 * math.cos(a), DISH[1] + 4.55 * math.sin(a), ZD - 0.28, o, int(a * 3))


X0, X1, H = -30.0, 30.0, 52.0
AW, AZ0, AZC = 7.0, 8.6, 18.4                                # the arch: half width, sill, centre of its round top


def arch(P):
    x, z = np.abs(P[:, 0]), P[:, 1]
    top = np.hypot(x, np.maximum(z - AZC, 0)) - AW
    return np.where(z >= AZC, top, np.maximum(x - AW, AZ0 - z))


def wall(m, o):
    """The wall at the end of a room, with the arch the track leaves through."""
    for y, sg in ((0.0, 1), (1.6, -1)):
        V, Tq = cut_sheet(arch, X0, X1, -28.0 if sg < 0 else 0.0, H if sg > 0 else H - 28, 1.0)
        m.add(np.c_[V[:, 0], np.full(len(V), 100.0 + y), V[:, 1]], np.tile([0, -1.0 * sg, 0], (len(V), 1)), Tq if sg > 0 else Tq[:, ::-1], "wall", V, t=o)
    a = np.linspace(0, math.pi, 40)
    line = np.concatenate([[(AW, AZ0), (AW, (AZ0 + AZC) / 2)], np.c_[AW * np.cos(a), AZC + AW * np.sin(a)], [(-AW, (AZ0 + AZC) / 2), (-AW, AZ0), (0, AZ0), (AW, AZ0)]])
    for i in range(len(line) - 1):
        p, q = line[i], line[i + 1]
        m.quad((p[0], 100.0, p[1]), (0, 1.6, 0), (q[0] - p[0], 0, q[1] - p[1]), "white", 1.0, t=o)
    for y in (99.95, 101.65):
        L = np.concatenate([[(AW + 0.4, AZ0 - 0.4)], [(AW + 0.4, AZC)], np.c_[(AW + 0.4) * np.cos(a), AZC + (AW + 0.4) * np.sin(a)][1:-1], [(-AW - 0.4, AZC)], [(-AW - 0.4, AZ0 - 0.4)], [(AW + 0.4, AZ0 - 0.4)]])
        m.tube(np.c_[L[:, 0], np.full(len(L), y), L[:, 1]] + o, 0.55, "white", 10)


def cushion(m, c, w, h, d, col, R3=None):
    m.sphere(c, 1.0, "cloth", 22, vc=lin(col), sc=(w, d, h), R=R3)


def sofa(m, c, yaw, col, o, L=17.0):
    Rz = rotz(yaw)
    B = lambda p, h, col_=col, b=0.9: m.box(np.array(c) + Rz @ np.array(p, float) + o, h, "cloth", 1.2, R=Rz, bevel=b, vc=lin(col_))
    B((0, 0, 3.0), (L, 7.0, 2.2))
    B((0, 6.4, 8.0), (L, 2.2, 6.5))
    for s in (-1, 1):
        B((s * (L - 1.6), -0.3, 5.6), (2.2, 6.9, 4.6))
        B((s * (L - 3.6) / 2, -0.9, 6.4), ((L - 3.9) / 2, 5.9, 1.7), "#fff0dd", 1.1)
    for x, cl, a in ((-L + 6.5, "#ffb11f", 0.35), (L - 7.0, "#ff5d6c", -0.3), (L - 11.5, "#2fb7b0", 0.15)):
        cushion(m, np.array(c) + Rz @ np.array([x, 3.0, 11.2]) + o, 3.6, 3.5, 1.35, cl, Rz @ rotx(-0.35) @ roty(a))


def shelf(m, y0, o):
    """A tall bookcase on the right-hand wall."""
    w, d = 24.0, 6.0
    for z in (0.6, 9.4, 18.2, 27.0, 35.8):
        m.box(np.array([X1 - d / 2 - 0.05, y0 + w / 2, z]) + o, (d / 2, w / 2, 0.5), "oak", 1.5)
    for y in (y0, y0 + w / 2, y0 + w):
        m.box(np.array([X1 - d / 2 - 0.05, y, 18.2]) + o, (d / 2, 0.5, 18.1), "oak", 1.5)
    r = np.random.default_rng(3)
    cols = ["#ff5a4a", "#ffb11f", "#2f8dff", "#23b77a", "#8a5bff", "#fff4df", "#ff7fb0", "#1fc0c8"]
    for z in (1.1, 9.9, 18.7, 27.5):
        for ya in (y0 + 0.7, y0 + w / 2 + 0.7):
            y = ya
            while y < ya + 8.6:
                t, h = r.uniform(0.7, 1.4), r.uniform(4.8, 7.2)
                if r.random() < 0.88:
                    m.box(np.array([X1 - 2.9, y + t / 2, z + h / 2]) + o, (2.2, t / 2 - 0.04, h / 2), "cloth", 3.0, vc=lin(cols[r.integers(8)]), faces="xyYZ")
                y += t


def room(m, lap):
    o = D * lap
    m.quad((X0 - 14, 1.6, 0), (X1 - X0 + 14, 0, 0), (0, 98.4, 0), "floor", 1.4, t=o)
    m.quad((X1, 0, 0), (0, 100, 0), (0, 0, H), "side", 2.0, t=o)
    m.box(np.array([X1 - 0.3, 50, 1.2]) + o, (0.35, 49, 1.2), "white", 3.0)
    for s in (-1, 1):
        m.box(np.array([s * (AW + (X1 - AW) / 2 + 0.2), 99.7, 1.2]) + o, ((X1 - AW) / 2 - 0.2, 0.35, 1.2), "white", 3.0)
    wall(m, o)
    m.disc(np.array([-3.0, 52.0, 0.06]) + o, 23.0, "rug", 90, seg=0.8)
    sofa(m, (-19.0, 34.0, 0), math.radians(90), "#2f7fd6", o)
    sofa(m, (17.5, 80.0, 0), math.radians(-62), "#ff8a3d", o, 9.5)
    shelf(m, 22.0, o)
    # a low table with a bowl and a stack of books
    c = np.array([-14.5, 72.0, 0.0]) + o
    m.lathe([(0, 6.0), (9.0, 6.0), (9.3, 6.4), (9.0, 6.9), (0, 6.9)], "oak", 60, c, smooth=False)
    for a in np.radians([30, 150, 270]):
        m.tube([c + (6.3 * math.cos(a), 6.3 * math.sin(a), 0), c + (4.8 * math.cos(a), 4.8 * math.sin(a), 6.1)], [0.42, 0.6], "oak", 12)
    m.lathe([(0, 0.25), (1.4, 0.25), (3.0, 1.3), (3.5, 2.6), (3.25, 2.6), (2.7, 1.5), (1.2, 0.6), (0, 0.55)], "glaze", 40, c + (2.5, -2.0, 6.7), vc=lin("#19b5ae"))
    for q, (x, y) in enumerate(((2.2, -2.6), (3.6, -1.6), (1.6, -0.9), (2.9, -2.0))):
        m.sphere(c + (x, y, 8.6 + 0.35 * (q == 3)), 1.0, "glaze", 20, vc=lin(("#ff4a3a", "#ffb11f", "#7ccb2c", "#ff7a1f")[q]))
    for q, cl in enumerate(("#8a5bff", "#fff4df", "#ff5d6c")):
        m.box(c + (-3.6, 1.8, 7.35 + 0.8 * q), (2.6 - 0.2 * q, 1.9, 0.38), "cloth", 2.0, R=rotz(0.3 + 0.25 * q), vc=lin(cl))
    # a plant in the corner and one by the sofa
    for px, py, sc in ((23.5, 60.0, 1.0), (-23.0, 90.5, 1.15)):
        p = np.array([px, py, 0.0]) + o
        m.lathe([(0, 0), (2.4 * sc, 0), (3.2 * sc, 5.6 * sc), (3.5 * sc, 6.0 * sc), (3.0 * sc, 6.0 * sc), (2.8 * sc, 5.2 * sc), (0, 5.2 * sc)], "glaze", 36, p, vc=lin("#fff4e6"))
        r = np.random.default_rng(int(py))
        for j in range(17):
            a, e, L = j * 2.4, r.uniform(0.55, 1.25), r.uniform(6.5, 11.5) * sc
            d = np.array([math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)])
            t = np.linspace(0, 1, 9)
            mid = p + (0, 0, 5.4 * sc) + d * L * t[:, None] + np.array([0, 0, -0.42 * L]) * (t ** 2.4)[:, None]
            sd = norm(np.cross(d, [0, 0, 1.0]))
            w = 1.25 * sc * np.sin(np.pi * np.clip(t * 0.93 + 0.05, 0, 1)) ** 0.8
            V = np.concatenate([mid - sd * w[:, None], mid + (0, 0, 0.25), mid + sd * w[:, None]])
            Tq = np.concatenate([[(i, i + 1, i + 10), (i, i + 10, i + 9), (i + 9, i + 10, i + 19), (i + 9, i + 19, i + 18)] for i in range(8)])
            for T_ in (Tq, Tq[:, ::-1]):
                m.add(V, None, T_, "leaf", vc=np.array(lin("#2fae4a")) * r.uniform(0.7, 1.25))
    # toy blocks on the rug
    r = np.random.default_rng(12)
    for j in range(13):
        x, y = r.uniform(-3, 16), r.uniform(36, 66)
        m.box(np.array([x, y, 1.35]) + o, (1.3, 1.3, 1.3), "glaze", 1.3, R=rotz(r.uniform(0, 1.5)), bevel=0.2, vc=lin(RAIN[j % 8]))
    # pictures beside the arch
    for x, z, w, h, cl in ((-18.5, 27.0, 5.0, 6.4, "#ff9db0"), (18.5, 27.0, 5.0, 6.4, "#8fd6ff"), (-18.5, 11.5, 5.0, 4.4, "#ffe08a")):
        m.box(np.array([x, 99.6, z]) + o, (w + 0.5, 0.4, h + 0.5), "oak", 2.0)
        m.quad((x - w, 99.15, z - h), (2 * w, 0, 0), (0, 0, 2 * h), "cloth", 1.5, vc=lin(cl), t=o)
        m.disc(np.array([x + 0.8, 99.1, z + 1.0]) + o, h * 0.42, "cloth", 36, R=rotx(math.pi / 2), vc=lin("#fffaf0"))
    # tall windows on the left: only their frames, the sky does the rest
    for y in (1.6, 26.0, 50.0, 74.0, 98.5):
        m.box(np.array([X0 - 14, y, H / 2]) + o, (0.6, 0.9, H / 2), "white", 4.0)


def main():
    S, Qs, hits, err, off = sim.race(SEED)
    assert err < 0.05, "this race does not repeat"
    hz = len(S) / T
    k = np.arange(F) * int(hz / FPS)
    lead_ = gaussian_filter1d(np.concatenate([S.max(1) - SL, S.max(1), S.max(1) + SL]), 0.05 * hz)[len(S):2 * len(S)]
    lead = lambda t: float(np.interp(t, np.arange(len(S)) / hz, lead_))
    m = Mesh()
    tex, s0 = cells(lead)
    m.mat("track", lin("#f7f5f0"), 0.06, tex=23, p=(s0, CELL))
    m.mat("trim", (1, 1, 1), 0.06)
    m.mat("white", lin("#fbf7ee"), 0.03, rough=0.5)
    m.mat("wall", lin("#ffd98f"), 0.0)
    m.mat("side", lin("#ffe0a6"), 0.0)
    m.mat("floor", lin("#b9793f"), 0.05, tex=5, p=(2.6, 23.0), c2=lin("#7d4a22"), rough=0.4)
    m.mat("rug", lin("#fff1dc"), 0.0, tex=24, p=(3.8, 23.0), c2=lin("#1fa9a4"))
    m.mat("cloth", (1, 1, 1), 0.0)
    m.mat("glaze", (1, 1, 1), 0.06)
    m.mat("oak", lin("#c98d52"), 0.03, rough=0.6)
    m.mat("leaf", (1, 1, 1), 0.02, rough=0.6)
    for lap in (-1, 0, 1, 2, 3):                             # two rooms more than the camera reaches: the far arches must not open on nothing; one behind, for its shadows
        track(m, lap)
        supports(m, lap)
        room(m, lap)
    cr.start(F, exposure=0.0, bloom=0.20)
    cr.finish_mesh(m)
    cr.st["tex.f32"] = tex
    pos = np.stack([sim.place(S[k, i], Qs[k, i]) for i in range(sim.M)], 1)
    # rolling: each marble turns about the axis across its path; the leftover turn is spread over the lap
    fine = np.arange(F * 4 + 1) * int(hz / FPS / 4)
    rot = np.zeros((F, sim.M, 3, 3))
    for i in range(sim.M):
        s_ = np.append(S[:, i], S[0, i] + SL)[fine]
        q_ = np.append(Qs[:, i], Qs[0, i])[fine]
        p = sim.place(s_, q_)
        up = sim.look(sim.UP, s_[:-1])
        R0 = Ro.from_euler("xyz", [0.5 + i, 0.8 * i, 0.3])
        acc = [R0]
        for v in np.cross(up, np.diff(p, axis=0)) / R:
            acc.append(Ro.from_rotvec(v) * acc[-1])
        e = (R0 * acc[-1].inv()).as_rotvec()
        rot[:, i] = np.array([(Ro.from_rotvec(e * (f / F)) * acc[4 * f]).as_matrix() for f in range(F)])
    cr.marbles("ball", pos, [R] * 6, [lin(c) for c in BALL], ["mint"] * 6, [np.clip(lin(c) * 0.55 + 0.45, 0, 1) for c in BALL], rot)
    cr.world((0.70, 0.84, 1.10), (1.0, 0.97, 0.92), 0.0, strength=0.62)
    cr.light("SUN", (-5.2, -3.4, 7.0), (0, 0, 0), 2.6, (1.0, 0.92, 0.78), 0.05)
    cr.st["extra"] = dict(bake=(8, 160, 2), dynkey=8, aathr=0.05, tex=(len(tex), 4), dofmax=0.013, fog=0.0012, fogcol=(0.75, 0.72, 0.66), dynoff=0.01)
    # a camera carried behind the pack: the smoothed middle of the race, whatever the track does
    t = np.arange(F) / FPS
    mid = np.array([sim.look(C, S[k].mean(1) + 1.0, D)])[0]
    flat = mid - np.outer(t / T, D)
    base = np.stack([gaussian_filter1d(flat[:, j], sg * FPS, mode="wrap") for j, sg in enumerate((0.30, 0.42, 0.55))], -1) + np.outer(t / T, D)
    a = 2 * math.pi * t / T
    sway = np.c_[0.35 * np.sin(3 * a) + 0.18 * np.sin(7 * a + 1), 0.2 * np.sin(5 * a), 0.22 * np.sin(4 * a + 2) + 0.12 * np.sin(9 * a)]
    base[:, 0] *= 0.93
    on = (TAG == 2) | (TAG == 5) | ((TAG == 6) & (C[:, 1] < DISH[1] + 12.5))
    i3 = np.where(TAG == 3)[0][0]
    on[i3:i3 + 120] = True
    hi = gaussian_filter1d(on.astype(float), 50, mode="wrap")
    hi = gaussian_filter1d(sim.look(hi, S[k].mean(1) + 2.0), 0.30 * FPS, mode="wrap")[:, None]      # higher up where the track would hide the pack
    cam = base + np.array([0.0, -11.2, 9.8]) * (1 - hi) + np.array([0.0, -7.6, 15.6]) * hi + sway
    look_ = base + np.array([0.0, 3.4, -0.6]) * (1 - hi) + np.array([0.0, 1.6, 0.0]) * hi + 0.4 * sway
    tr = np.concatenate([C + D * j for j in (-1, 0, 1)])
    print('camera to track, nearest', round(min(np.linalg.norm(tr - c, axis=1).min() for c in cam), 1))
    cr.camera(cam, look_, 54, F=F)
    fw = norm(look_ - cam)
    z = np.einsum("fmj,fj->fm", pos - cam[:, None], fw)
    z = gaussian_filter1d(z.max(1), 5, mode="wrap")
    cr.st["focus.f32"] = np.c_[z + 2.0, np.full(F, 1.5), np.zeros(F)].astype(np.float32)
    cr.st["hits"], cr.st["pos"] = hits, pos
    rt = norm(np.cross(fw, [0, 0, 1.0]))
    up_ = np.cross(rt, fw)
    q = pos - cam[:, None]
    zz = np.einsum("fmj,fj->fm", q, fw)
    ta = math.tan(math.radians(27))
    px, py = np.einsum("fmj,fj->fm", q, rt) / zz / (ta * 9 / 16), np.einsum("fmj,fj->fm", q, up_) / zz / ta
    inside = (np.abs(px) < 1) & (np.abs(py) < 1)
    print("marbles in the picture, share of all frames %.2f; frames with fewer than four:" % inside.mean(), np.where(inside.sum(1) < 4)[0].tolist())
    run(NAME, OUT, audio)


CH = {"C": (48, (60, 64, 67)), "F": (41, (60, 65, 69)), "G7": (43, (59, 65, 67)), "D7": (50, (60, 66, 69)), "Am": (45, (60, 64, 69))}


def audio(path):
    ev = []
    sr = snd.SR
    for i, (n, d) in enumerate(SONG):
        f, t = mtof(n), T0[i]
        gap = min((T0[j] - T0[i]) % T or T for j in range(N) if SONG[j][0] == n)
        t1 = snd.on_phase(t, f)
        ev += [(t1, snd.choke(snd.kalimba(f), gap), 0.66, 0.0), (t1, snd.choke(snd.chime(f, 0.7), gap), 0.40, 0.0), (t1, snd.choke(snd.pizz(f, 0.24), gap), 0.40, 0.0), (t, snd.wood(700, 0.012, 0.5), 0.12, 0.0)]
    u = 2
    for ch in ("C", "C", "C", "C", "C", "G7", "C", "C", "C", "C", "C", "Am", "D7", "Am", "G7", "G7"):     # stride piano: bass, chord, four units at a time
        b, tri = CH[ch]
        ev.append((u * U, snd.pizz(mtof(b), 0.32), 0.72, -0.15))
        ev.append((u * U, snd.wood(mtof(b) * 2, 0.04, 0.3), 0.18, -0.15))
        for j, q in enumerate(tri):
            ev.append(((u + 2) * U + 0.004 * j, snd.pizz(mtof(q), 0.15), 0.22, (j - 1) * 0.45))
        ev.append((u * U - 0.05, snd.pad([mtof(q) for q in tri], 4 * U + 0.5, 900), 0.06, 0.0))
        u += 4
    r = np.random.default_rng(5)
    for t, kind, v, i in cr.st["hits"]:                       # plastic on plastic
        g = min(1.0, v / 5.0)
        ev.append((t, snd.wood(r.uniform(2300, 3000) if kind == "ball" else r.uniform(1200, 1600), 0.007, 0.9), (0.20 if kind == "ball" else 0.12) * g ** 0.7, float(r.uniform(-.4, .4))))
    k = int(T * sr)
    nz = r.standard_normal(k)
    nz = np.concatenate([nz[-sr:], nz])
    roll = snd.sig.lfilter(*snd.sig.butter(2, [420 / (sr / 2), 2300 / (sr / 2)], btype="band"), nz)[sr:]
    tt = np.arange(k) / sr
    roll *= 0.75 + 0.12 * np.sin(2 * np.pi * 31 * tt) + 0.13 * np.sin(2 * np.pi * 11 * tt)
    ev.append((0.0, roll, 0.085, 0.0))
    snd.loop_mix(ev, T, 0.24, path)


if __name__ == "__main__":
    main()
