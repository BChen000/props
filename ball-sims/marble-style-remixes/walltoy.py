"""Wall toy: one marble that never gets off. A candy-stripe screw lifts it, it hops down four chime bars, two paddle wheels
hand it on, a drum throws it into a slide, and the slide feeds the screw again. Nine seconds, then frame F is frame 0."""
from remix import *
import sound as snd
from sound import mtof
from scipy.spatial.transform import Rotation as Ro

NAME, OUT = "walltoy", "Marble_Wall_Toy"
T = 9.0
F = int(T * FPS)
R, G, Y = 0.17, 11.0, -0.38                                 # marble radius, gravity of the toy world, distance from the board
SX, SPIN, PITCH = -1.62, 2.0, 0.9                           # the screw: x, turns a second, climb a turn
PH = math.radians(-32)                                      # where on the screw the marble rides (toward us, a little right)
RS = 0.28
MX, MY = SX + RS * math.cos(PH), Y + RS * math.sin(PH)
ZB, TS = 0.66, 3.0
ZT = ZB + SPIN * PITCH * TS
CH = [(3.75, -0.42, 5.52), (4.25, 0.23, 5.04), (4.75, 0.88, 4.56), (5.25, 1.50, 4.08)]     # time, x, z of the marble on each bar
WA, WB = (0.98, 3.12), (0.08, 2.37)                         # paddle wheels
LAND, PR, OUTR = math.radians(108), 0.27, 0.52
DR = (-0.70, 1.27)                                          # drum
SC, SR_ = (1.06, 1.29), 0.50                                # centre and radius of the slide's bend (marble centre line)
TA, TB, TD, TL = 5.75, 6.50, 7.25, 8.00
RIDE = {TA: 0.50, TB: 0.42}                                 # how long each wheel holds the marble


def on_wheel(c, u):
    """Marble in the pocket of a wheel while it turns and lets go; u 0..1. Returns the point and how far the wheel has turned."""
    turn = math.radians(66) * (0.45 * u + 0.55 * u * u)
    r = PR + (OUTR - PR) * ss(0.45, 1.0, u)
    a = LAND + turn
    return np.array([c[0] + r * math.cos(a), c[1] + r * math.sin(a)]), turn


def arc(p, q, t0, t1, t):
    d = t1 - t0
    s = (t - t0) / d
    return np.array([p[0] + (q[0] - p[0]) * s, p[1] + (q[1] - p[1]) * s + 0.5 * G * d * d * s * (1 - s)])


BEND0 = math.radians(25)
LB = SR_ * (BEND0 + math.pi / 2)
ZR = SC[1] - SR_
LR = math.hypot(SC[0] - MX, ZR - ZB)


def slide(s):
    """Point at arc length s along the slide, and the direction out of it (away from the marble's side of the rails)."""
    if s < LB:
        a = BEND0 - s / SR_
        return np.array([SC[0] + SR_ * math.cos(a), SC[1] + SR_ * math.sin(a)]), np.array([math.cos(a), math.sin(a)])
    u = (s - LB) / LR
    # the straight part, with a gentle sag so it meets the bend smoothly
    x = SC[0] + (MX - SC[0]) * u
    z = ZR + (ZB - ZR) * u
    n = np.array([-(ZB - ZR), MX - SC[0]]) / LR
    return np.array([x, z]), n if n[1] < 0 else -n


CP = [np.array([MX, ZT]), np.array([-0.76, ZT - 0.17])]     # chute at the top


def marble(t):
    """x, z, y of the marble's centre."""
    t = t % T
    y = Y
    if t < TS:
        return np.array([MX, ZB + SPIN * PITCH * t]), MY + (Y - MY) * ss(TS - 0.25, TS, t)
    if t < 3.5:
        u = (t - TS) / 0.5
        s = 0.72 * u + 0.28 * u * u
        return CP[0] + (CP[1] - CP[0]) * s, Y
    if t < CH[0][0]:
        return arc(CP[1], CH[0][1:], 3.5, CH[0][0], t), Y
    for a, b in zip(CH[:-1], CH[1:]):
        if t < b[0]:
            return arc(a[1:], b[1:], a[0], b[0], t), Y
    pa = on_wheel(WA, 0)[0]
    if t < TA:
        return arc(CH[3][1:], pa, CH[3][0], TA, t), Y
    if t < TA + RIDE[TA]:
        return on_wheel(WA, (t - TA) / RIDE[TA])[0], Y
    ea, pb = on_wheel(WA, 1)[0], on_wheel(WB, 0)[0]
    if t < TB:
        return arc(ea, pb, TA + RIDE[TA], TB, t), Y
    if t < TB + RIDE[TB]:
        return on_wheel(WB, (t - TB) / RIDE[TB])[0], Y
    eb = on_wheel(WB, 1)[0]
    if t < TD:
        return arc(eb, DR, TB + RIDE[TB], TD, t), Y
    if t < TL:
        return arc(DR, slide(0)[0], TD, TL, t), Y
    u = t - TL
    L = LB + LR
    v0 = 4.7
    acc = 2 * (L - v0)                                       # one second on the slide
    return slide(v0 * u + 0.5 * acc * u * u)[0], Y + (MY - Y) * ss(0.70, 1.0, u)


def wheel_turn(t, t0):
    """The wheel swings past a third of a turn and settles; its three paddles look the same again."""
    u = (t % T) - t0
    if u < 0:
        return 0.0
    if u < RIDE[t0]:
        return on_wheel((0, 0), u / RIDE[t0])[1]
    a0, v0 = math.radians(66), math.radians(66) * 1.55 / RIDE[t0]
    d, w, k = u - RIDE[t0], 9.0, 2.6
    A = a0 - math.radians(120)
    return math.radians(120) + math.exp(-k * d) * (A * math.cos(w * d) + (v0 + k * A) / w * math.sin(w * d)) * (1 - ss(1.6, 2.2, d))


def rails(m, pts, outs, mat, gap=0.085, r=0.034):
    """Two wires under (or outside) a marble's path."""
    k = math.sqrt((R + r) ** 2 - gap ** 2)
    P = np.array([[p[0] + o[0] * k, 0, p[1] + o[1] * k] for p, o in zip(pts, outs)])
    for s in (-1, 1):
        m.tube(P + (0, Y + s * gap, 0), r, mat, 12)
    return P


def bracket(m, p, mat, r=0.04):
    m.tube([(p[0], Y + 0.12, p[2] - 0.05), (p[0], 0.02, p[2] - 0.05)], r, mat, 10)
    m.lathe([(0.075, 0.0), (0.075, 0.03), (0, 0.03)], mat, 16, (p[0], 0.0, p[2] - 0.05), rotx(math.pi / 2), smooth=False)


def rounded(w, h, r, n=8):
    q = []
    for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            q.append((sx * (w - r) + r * math.cos(a), sy * (h - r) + r * math.sin(a)))
    return np.array(q)


def build():
    m = Mesh()
    P = lambda n, h, s=0.05, **k: m.mat(n, lin(h), s, **k)
    P("room", "#ff9d85", 0.0)
    P("board", "#fbfaf6", 0.03, rough=0.5)
    P("edge", "#ffd21f", 0.05)
    P("teal", "#0fb5ae", 0.06)
    P("navy", "#27348b", 0.06)
    P("pink", "#ff4f8b", 0.06)
    P("yellow", "#ffc21a", 0.06)
    P("violet", "#8a5bff", 0.06)
    P("orange", "#ff7a2a", 0.06)
    m.mat("candy", lin("#ff3d6e"), 0.06, tex=0)
    m.mat("white", lin("#fffaf2"), 0.06)
    m.mat("metal", (0.80, 0.80, 0.84), 0.6, metal=1)
    for i, h in enumerate(("#ff4f8b", "#ff9a1f", "#ffd21f", "#19c3a6")):
        m.mat(f"bar{i}", lin(h), 0.08, hit=1.0)
    # a room with a rounded corner behind the board
    a = np.linspace(0, math.pi / 2, 14)
    prof = [(-9.0, 0.0)] + [(1.3 + 1.2 * math.sin(q) - 1.2, 1.2 - 1.2 * math.cos(q)) for q in a] + [(1.3, 16.0)]
    prof = np.array(prof)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))])
    si = np.linspace(0, s[-1], 190)
    yy, zz = np.interp(si, s, prof[:, 0]), np.interp(si, s, prof[:, 1])
    xs = np.linspace(-9, 9, 150)
    V = np.stack([np.broadcast_to(xs[:, None], (150, 190)), np.broadcast_to(yy, (150, 190)), np.broadcast_to(zz, (150, 190))], -1)
    d = norm(np.gradient(np.stack([yy, zz], -1), axis=0))
    N = np.stack([np.zeros((150, 190)), np.broadcast_to(-d[:, 1], (150, 190)), np.broadcast_to(d[:, 0], (150, 190))], -1)
    i = np.arange(150 * 190).reshape(150, 190)
    m.add(V, N, np.concatenate([np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:]], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 3)]), "room")
    # the board on two feet
    BW, B0, B1 = 2.14, 0.22, 6.75
    m.box((0, 0.10, (B0 + B1) / 2), (BW, 0.10, (B1 - B0) / 2), "board", 0.035, bevel=0.05, faces="yxXzZY")
    for x in (-1.5, 1.5):
        m.box((x, 0.10, 0.11), (0.20, 0.55, 0.11), "navy", 0.08, bevel=0.05)
    # the screw's frame: a cap, a cup and two guide wires that keep the marble on the thread
    z0, z1 = ZB - 0.36, ZT + 0.30
    for z, h in ((z0 - 0.09, 0.09), (z1 + 0.06, 0.09)):
        m.lathe([(0, -h), (0.36, -h), (0.40, -h + 0.04), (0.40, h - 0.04), (0.36, h), (0, h)], "navy", 32, (SX, Y, z), smooth=False)
        m.box((SX, (Y + 0.02) / 2, z), (0.13, -Y / 2, h * 0.8), "navy", 0.08)
    for da in (-40, 44):
        a_ = PH + math.radians(da)
        g = np.array([SX + 0.50 * math.cos(a_), Y + 0.50 * math.sin(a_)])
        hi = ZT + 0.30 if da < 0 else ZT - 0.42              # the right-hand wire stops short so the marble can leave
        lo = z0 if da < 0 else ZB + 0.42
        m.tube([(g[0], g[1], lo), (g[0], g[1], hi)], 0.026, "metal", 10)
        if da > 0:
            for z in (lo + 0.02, hi - 0.02):
                m.tube([(g[0], g[1], z), (g[0] + 0.05, 0.02, z)], 0.026, "metal", 10)
    # chute, slide
    n = norm(np.array([CP[0][1] - CP[1][1], CP[1][0] - CP[0][0]]) * (-1, -1))
    d = norm(CP[1] - CP[0])
    pts = [CP[0] + d * u for u in np.linspace(0.05, np.linalg.norm(CP[1] - CP[0]) + 0.05, 8)]
    q = rails(m, pts, [n] * 8, "teal")
    bracket(m, q[2], "teal")
    bracket(m, q[6], "teal")
    ss_ = np.linspace(-0.10, LB + LR - 0.12, 70)
    sl = []
    for v in ss_:
        if v < 0:
            p, o = slide(0)
            sl.append((p + np.array([-o[1], o[0]]) * -v, o))
        else:
            sl.append(slide(v))
    q = rails(m, [p for p, _ in sl], [o for _, o in sl], "teal")
    for j in (4, 16, 30, 46, 60):
        o = sl[j][1]
        bracket(m, q[j] + np.array([o[0], 0, o[1]]) * 0.05 + (0, 0, 0.05), "teal")
    # chime bars on pegs; the last one leans back so the marble turns round
    tilt = [math.radians(v) for v in (3, 4, 4, -13)]
    for i_, ((_, x, z), tl) in enumerate(zip(CH, tilt)):
        g = m.glow()
        nn = np.array([math.sin(tl), math.cos(tl)])
        c = np.array([x, z]) - nn * (R + 0.05)
        Rm = roty(tl)
        m.box((c[0], Y, c[1]), (0.29, 0.17, 0.05), f"bar{i_}", 0.03, R=Rm, bevel=0.035, glow=g)
        for s_ in (-1, 1):
            e = np.array([c[0], Y, c[1]]) + Rm @ np.array([s_ * 0.19, 0, 0.052])
            m.sphere(e + (0, -0.09, 0), 0.026, "metal", 10, sc=(1, 1, 0.5))
        m.tube([(c[0], Y, c[1] - 0.10), (c[0], 0.02, c[1] - 0.10)], 0.055, "navy", 12)
        m.tube([(c[0], Y, c[1] - 0.12), (c[0], Y, c[1] - 0.03)], 0.055, "navy", 12)
    # wheels: hub pegs stay, paddles turn
    dyn = {}
    for nm, c, mat in (("A", WA, "violet"), ("B", WB, "orange")):
        m.tube([(c[0], Y - 0.20, c[1]), (c[0], 0.02, c[1])], 0.045, "metal", 14)
        m.lathe([(0.13, 0.0), (0.09, 0.05), (0, 0.05)], "navy", 20, (c[0], 0.0, c[1]), rotx(math.pi / 2), smooth=False)
        dyn[nm] = m.begin()
        a0 = LAND + math.pi / 3
        m.lathe([(0.10, -0.19), (0.13, -0.16), (0.13, 0.16), (0.10, 0.19), (0.045, 0.19)], mat, 26, (c[0], Y, c[1]), rotx(math.pi / 2), smooth=False)
        m.lathe([(0.045, -0.20), (0.10, -0.20), (0.10, -0.19)], "white", 26, (c[0], Y, c[1]), rotx(math.pi / 2), smooth=False)
        for j in range(3):
            a_ = a0 + j * 2 * math.pi / 3
            Rm = roty(-a_)
            m.box(np.array([c[0], Y, c[1]]) + Rm @ np.array([0.33, 0, 0]), (0.25, 0.165, 0.032), mat, 0.05, R=Rm, bevel=0.028)
            m.sphere(np.array([c[0], Y, c[1]]) + Rm @ np.array([0.58, 0, 0]), 0.062, "white", 14, sc=(1, 2.6, 1), R=Rm)
        m.end()
    # the drum: a pink shell, its skin moves
    x, z = DR[0], DR[1] - R
    m.lathe([(0.30, -0.27), (0.36, -0.24), (0.37, -0.03), (0.345, -0.012), (0.33, -0.03)], "pink", 40, (x, Y, z), smooth=False)
    m.lathe([(0.372, -0.05), (0.39, -0.035), (0.372, -0.012), (0.35, -0.004)], "yellow", 40, (x, Y, z))
    m.lathe([(0.372, -0.235), (0.39, -0.215), (0.372, -0.195)], "yellow", 40, (x, Y, z))
    for j in range(8):
        a_ = j * math.pi / 4
        m.tube([(x + 0.375 * math.cos(a_), Y + 0.375 * math.sin(a_), z - 0.22), (x + 0.375 * math.cos(a_ + 0.39), Y + 0.375 * math.sin(a_ + 0.39), z - 0.04)], 0.012, "white", 6, cap=False)
        m.tube([(x + 0.375 * math.cos(a_ + 0.785), Y + 0.375 * math.sin(a_ + 0.785), z - 0.22), (x + 0.375 * math.cos(a_ + 0.39), Y + 0.375 * math.sin(a_ + 0.39), z - 0.04)], 0.012, "white", 6, cap=False)
    m.tube([(x, Y + 0.2, z - 0.20), (x, 0.02, z - 0.20)], 0.06, "navy", 12)
    dyn["skin"] = m.begin()
    m.disc((x, Y, z), 0.35, "white", 40, seg=0.03)
    m.end()
    # the screw itself
    dyn["screw"] = m.begin()
    n_ = int((z1 - z0) / PITCH * 40)
    th = np.linspace(0, 2 * math.pi * (z1 - z0) / PITCH, n_ + 1)
    rad = np.array([0.075, 0.20, 0.30, 0.385, 0.405])
    zc = z0 + PITCH * th / (2 * math.pi)
    for top in (1, -1):
        V = np.stack([rad[None] * np.cos(th)[:, None], rad[None] * np.sin(th)[:, None], zc[:, None] + top * 0.030 * np.array([1, 1, 1, 0.9, 0.35])[None]], -1)
        i = np.arange(V.shape[0] * 5).reshape(-1, 5)
        T_ = np.concatenate([np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:]], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 3)])
        if top > 0:
            T_ = T_[:, ::-1]
        # soft pink and white blocks along the thread, so you can see it turn
        c = np.where((np.floor(th / (math.pi / 3)).astype(int) % 2 == 0)[:, None, None], lin("#ff3d6e"), lin("#fffaf2")) * np.ones((1, 5, 1))
        m.mat("thread", (1, 1, 1), 0.06)
        nr = np.stack([PITCH / (2 * math.pi) * np.sin(th)[:, None] * np.ones(5), -PITCH / (2 * math.pi) * np.cos(th)[:, None] * np.ones(5), rad[None] * np.ones((len(th), 1))], -1) * top
        m.add(V, nr, T_, "thread", vc=c.reshape(-1, 3), t=(SX, Y, 0))
    m.tube([(SX, Y, z0), (SX, Y, z1)], 0.085, "white", 20)
    m.end()
    return m, dyn


def main():
    m, dyn = build()
    cr.start(F, exposure=-0.20, bloom=0.16)
    cr.finish_mesh(m)
    t = np.arange(F) / FPS
    P = [marble(x) for x in t]
    pos = np.array([[p[0], y, p[1]] for p, y in P])
    # rolling: the spin follows the sideways speed, with the leftover put into the ride up the screw so whole turns fit the loop
    dx = np.diff(np.append(pos[:, 0], pos[0, 0])) / R
    tot = dx.sum()
    lift = (t < TS)
    want = 2 * math.pi * round((tot + 2 * math.pi * 3) / (2 * math.pi))
    dx = dx + np.where(lift, (want - tot) / lift.sum(), 0)
    ang = np.concatenate([[0], np.cumsum(dx)[:-1]])
    rot = Ro.from_rotvec(np.outer(ang, [0, 1, 0])).as_matrix() @ Ro.from_euler("xyz", [1.1, 0.35, 0.2]).as_matrix()
    cr.marbles("ball", pos[:, None], [R], [lin("#1f5bff")], ["mint"], [lin("#ffffff")], rot[:, None])
    w = -2 * math.pi * SPIN * t                              # the thread that carries the marble passes PH at ZB when t = 0
    z0 = ZB - 0.36
    off = PH - 2 * math.pi * ((ZB - R - 0.045) - z0) / PITCH
    A = Ro.from_rotvec(np.outer(w + off, [0, 0, 1])).as_matrix()
    c = np.array([SX, Y, 0])
    cr.animate(dyn["screw"], rot=A, loc=c - A @ c)
    for nm, c, t0 in (("A", WA, TA), ("B", WB, TB)):
        a = np.array([wheel_turn(x, t0) for x in t])
        A = Ro.from_rotvec(np.outer(-a, [0, 1, 0])).as_matrix()
        c = np.array([c[0], Y, c[1]])
        cr.animate(dyn[nm], rot=A, loc=c - A @ c)
    u = t - TD
    dip = np.where(u > -0.02, -0.055 * np.exp(-np.maximum(u, 0) / 0.09) * np.cos(np.maximum(u, 0) * 48), 0)
    cr.animate(dyn["skin"], loc=np.c_[0 * t, 0 * t, dip])
    for i, (tc, _, _) in enumerate(CH):
        cr.st["glow"][:, i] = np.where(t >= tc, np.exp(-np.maximum(t - tc, 0) / 0.22), 0) * 1.1
    cr.world((1.0, 0.99, 1.0), (0.78, 0.68, 0.66), 0.0, strength=0.40)
    cr.light("SUN", (-4.5, -7.0, 8.5), (0, 0, 0), 2.1, (1.0, 0.93, 0.82), 0.075)
    cr.st["extra"] = dict(bake=(64, 256, 3), dynkey=14, aathr=0.05)
    a = 2 * math.pi * t / T
    cam = np.c_[1.75 + 0.35 * np.sin(a), -10.6 + 0 * a, 3.95 + 0.10 * np.cos(a)]
    cr.camera(cam, np.c_[0.02 + 0 * a, 0 * a, 3.42 + 0 * a], 42.5, F=F)
    run(NAME, OUT, audio)


def audio(path):
    ev = []
    for i, (tc, x, _) in enumerate(CH):
        n = (88, 84, 79, 76)[i]
        ev += [(tc, snd.chime(mtof(n)), 0.62, x * 0.3), (tc, snd.wood(900, 0.012, 0.6), 0.16, x * 0.3)]
    for tc, n, x in ((TA, 72, 0.3), (TB, 67, 0.0)):
        ev += [(tc, snd.wood(mtof(n - 12), 0.07, 0.8), 0.55, x), (tc, snd.kalimba(mtof(n)), 0.40, x)]
        for j in range(5):                                   # the paddles rattle to rest
            ev.append((tc + RIDE[tc] + 0.07 + 0.13 * j * (1 + 0.12 * j), snd.wood(620 - 40 * j, 0.012, 0.5), 0.10 * 0.62 ** j, x))
    ev += [(TD, snd.partials(98, 0.9, [(1, 1, 0.20), (1.6, 0.5, 0.12), (2.3, 0.3, 0.08)]), 0.95, -0.2), (TD, snd.noise(120, 900, 0.03, 0.12), 0.55, -0.2), (TD, snd.kalimba(mtof(60)), 0.30, -0.2)]
    ev += [(TL, snd.wood(380, 0.03, 0.7), 0.30, 0.4), (0.0, snd.wood(520, 0.03, 0.7), 0.32, -0.4), (0.0, snd.kalimba(mtof(64)), 0.26, -0.4), (TS, snd.wood(700, 0.02, 0.6), 0.24, -0.4)]
    sr = snd.SR

    def roll(d, f0, f1):                                     # a marble on wires: filtered noise with a slow flutter
        n = int(d * sr)
        x = np.random.default_rng(3).standard_normal(n)
        y = snd.sig.lfilter(*snd.sig.butter(2, [f0 / (sr / 2), f1 / (sr / 2)], btype="band"), x)
        e = np.minimum(1, np.arange(n) / (0.05 * sr)) * np.minimum(1, (n - np.arange(n)) / (0.08 * sr))
        return y * e * (0.7 + 0.3 * np.sin(2 * np.pi * 19 * np.arange(n) / sr))
    ev += [(TL, roll(1.0, 500, 2600), 0.42, 0.1), (TS, roll(0.5, 700, 3000), 0.30, -0.3)]
    for j in range(int(T * SPIN * 3)):                       # the screw's little ratchet, louder while it carries the marble
        tt = j / (SPIN * 3)
        ev.append((tt, snd.wood(1500 + 120 * (j % 3), 0.006, 0.8), 0.085 if tt < TS else 0.035, -0.45))
    for j in range(12):                                      # soft notes climbing with the marble
        ev.append((j * 0.25, snd.kalimba(mtof((60, 64, 67, 72, 64, 67, 72, 76, 67, 72, 76, 79)[j])), 0.15 + 0.012 * j, -0.3))
    for t0, d, fs in ((0, 3.0, (48, 55, 64)), (3.0, 2.75, (45, 57, 64)), (5.75, 1.5, (41, 57, 60)), (7.25, 1.75, (43, 55, 62))):
        ev.append((t0 - 0.08, snd.pad([mtof(f) for f in fs], d + 0.8, 800), 0.13, 0.0))
    snd.loop_mix(ev, T, 0.30, path)


if __name__ == "__main__":
    main()
