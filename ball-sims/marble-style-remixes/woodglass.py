"""Glass in wood: a clear glass marble runs down an endless track carved in beech, one bend for every note of Ode to Joy. A coloured
chime plate waits on the outside of each bend; when the marble leans on it, it rings, lights up and the glass takes on its colour."""
from remix import *
from scipy.spatial import cKDTree
from scipy.interpolate import PchipInterpolator
from scipy.optimize import brentq, lsq_linear
from scipy.spatial.transform import Rotation as Ro
import sound as snd
from sound import mtof

NAME, OUT = "woodglass", "Glass_Marble_In_Wood"
Q = 0.375                                                   # a quarter note
A_ = [(76, 1), (76, 1), (77, 1), (79, 1), (79, 1), (77, 1), (76, 1), (74, 1), (72, 1), (72, 1), (74, 1), (76, 1)]
SONG = A_ + [(76, 1.5), (74, 0.5), (74, 2)] + A_ + [(74, 1.5), (72, 0.5), (72, 2)]      # Beethoven, the first two lines
N = len(SONG)
DUR = np.array([d for _, d in SONG]) * Q
T0 = np.concatenate([[0], np.cumsum(DUR)[:-1]])
T = float(DUR.sum())
F = int(round(T * FPS))
R, RHO, DEP = 0.50, 0.68, 0.50                              # marble radius, groove radius, groove depth
RE = math.sqrt(RHO ** 2 - (RHO - DEP) ** 2)                 # half width of the groove at the surface
V, SIDE = 13.0, 1.72                                        # metres of groove a second, how far a bend swings out
WP = SIDE + RE + 0.62                                       # half width of the plank
COL = {72: "#a34bff", 74: "#1f86ff", 76: "#12c99a", 77: "#ffb400", 79: "#ff3f63"}
DS = 0.02


def centre_line():
    """The groove's middle line as a bend per note: the heading swings smoothly between +a and -a, and each a is chosen so every bend swings out equally far."""
    # arc length of the half wave round note i, crossing to crossing: as close as bends allow to an even speed from note to note
    M = np.zeros((2 * N, N))
    for i in range(N):
        M[i, i] = M[i, (i + 1) % N] = 0.5 / DUR[i] * Q
        M[N + i, i] = 0.22
    L = lsq_linear(M, np.concatenate([np.full(N, V * Q), 0.22 * V * (DUR + np.roll(DUR, 1)) / 2]), (0.72 * V * Q, 2.6 * V * Q)).x
    u = (np.arange(4000) + 0.5) / 4000

    def swing(a, l):
        return l * np.mean(np.sin(a * np.cos(math.pi * u))[:2000]) / 2

    ang = []
    for l in L:
        top = 1.74
        ang.append(top if swing(top, l) < SIDE else brentq(lambda a: swing(a, l) - SIDE, 0.05, top))
    ang = np.array(ang)
    cr_ = (ang + np.roll(ang, 1)) / 2                       # heading at the crossing before note i
    sg = np.where(np.arange(N) % 2 == 0, 1.0, -1.0)
    n = [max(20, int(round(l / DS))) for l in L]
    tot = sum(n)

    def heading(bias):
        out = []
        for i in range(N):
            a, b = sg[i] * cr_[i] + bias, -sg[i] * cr_[(i + 1) % N] + bias
            s = (np.arange(n[i]) + 0.5) / n[i]
            out.append((a + b) / 2 + (a - b) / 2 * np.cos(math.pi * s))
        return np.concatenate(out)
    h = np.concatenate([np.full(n[i], L[i] / n[i]) for i in range(N)])
    bias = brentq(lambda b: (np.sin(heading(b)) * h).sum(), -0.4, 0.4)      # no sideways drift from loop to loop
    th = heading(bias)
    x = np.concatenate([[0], np.cumsum(np.sin(th) * h)])
    y = np.concatenate([[0], np.cumsum(np.cos(th) * h)])
    s = np.concatenate([[0], np.cumsum(h)])
    edge = np.concatenate([[0], np.cumsum(n)])
    apex = []
    for i in range(N):                                       # the far point of the bend: where the heading is straight ahead
        t_ = th[edge[i]:edge[i + 1]]
        j = int(np.argmin(np.abs(t_)))
        apex.append(s[edge[i] + j])
    x = x - (x.max() + x.min()) / 2
    return s, x, y, th, np.array(apex), sg


S_, X_, Y_, TH_, APEX, SGN = centre_line()
SL, YL = S_[-1], Y_[-1]                                     # one loop: groove length, distance down the track


def at(s):
    """Point and unit tangent of the groove's middle line at arc length s, for any number of loops."""
    s = np.asarray(s, float)
    n = np.floor(s / SL)
    u = s - n * SL
    th = np.interp(u, S_, np.append(TH_, TH_[0]))
    return np.stack([np.interp(u, S_, X_), np.interp(u, S_, Y_) + n * YL], -1), np.stack([np.sin(th), np.cos(th)], -1)


_k = np.arange(-3, N + 4)
ARC = PchipInterpolator(T0[_k % N] + T * (_k // N), APEX[_k % N] + SL * (_k // N))   # when the marble is where: at each far point on its note


def groove_z(d):
    d = np.abs(d)
    return RHO - DEP - np.sqrt(np.maximum(RHO ** 2 - d ** 2, 0))


def sweep(m, P, T2, prof, mat, uvf=None, vc=None, glow=-1, closed=False, caps=False):
    """Sweeps a profile of (sideways offset, height) along a line on the ground."""
    prof = np.asarray(prof, float)
    side = np.stack([T2[:, 1], -T2[:, 0]], -1)               # to the right of travel
    V_ = np.concatenate([(P[:, None] + side[:, None] * prof[None, :, :1]), np.broadcast_to(prof[None, :, 1:2], (len(P), len(prof), 1))], -1)
    if closed:
        V_ = np.concatenate([V_, V_[:, :1]], 1)
    a, b = V_.shape[:2]
    i = np.arange(a * b).reshape(a, b)
    Tq = np.concatenate([np.stack([i[:-1, :-1], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:]], -1).reshape(-1, 3)])
    m.add(V_, None, Tq[:, ::-1], mat, None if uvf is None else uvf(V_.reshape(-1, 3)), vc, glow)
    if caps:
        for k, s in ((0, 1), (a - 1, -1)):
            c = V_[k].mean(0)
            q = np.concatenate([[c], V_[k]])
            t = np.array([(0, 1 + j, 2 + j) for j in range(b - 1)])
            m.add(q, None, t[:, ::s], mat, None, vc, glow)


def grain(P):
    """Wood coordinates: along the plank, and the distance from the heart of the tree, so the rings show as contour lines in the groove."""
    return np.stack([P[:, 1] + 0.10 * P[:, 0], np.hypot(P[:, 0] * 0.55 + 2.2, P[:, 2] + 3.4) + 0.10 * np.sin(2 * math.pi * P[:, 1] / YL)], -1)


def plank(m, y0, y1):
    """The flat top with the groove cut out of it (cut exactly, not in steps), the groove itself, and the sides."""
    c = 0.075
    s = np.arange(np.searchsorted(Y_, 0) * 0 + (y0 / YL - 0.2) * SL, (y1 / YL + 0.2) * SL, 0.02)
    P, _ = at(s)
    keep = (P[:, 1] > y0 - 3) & (P[:, 1] < y1 + 3)
    tree = cKDTree(P[keep])
    fil = 0.045
    e = RE + fil
    V2, T2 = cut_sheet(lambda G: tree.query(G)[0] - e, -WP, WP, y0, y1, c)
    V3 = np.c_[V2, np.zeros(len(V2))]
    m.add(V3, np.tile([0, 0, 1.0], (len(V3), 1)), T2, "wood", grain(V3))
    q = np.linspace(0, math.pi / 2, 5)
    d = np.concatenate([-(e - fil * np.sin(q)), np.linspace(-RE, RE, 25)[1:-1], (e - fil * np.sin(q))[::-1]])
    z = np.concatenate([-fil * (1 - np.cos(q)), groove_z(np.linspace(-RE, RE, 25)[1:-1]), (-fil * (1 - np.cos(q)))[::-1]])
    z = np.minimum(z, 0)
    s2 = np.arange((y0 / YL) * SL, (y1 / YL) * SL, 0.05)
    P2, t2 = at(s2)
    sweep(m, P2, t2, np.c_[d, z], "wood", grain)
    for sx in (-1, 1):                                       # rounded edges and the plank's sides
        a = np.linspace(0, math.pi / 2, 5)
        pr = np.concatenate([np.c_[sx * (WP + 0.10 * np.sin(a)), -0.10 * (1 - np.cos(a))], [[sx * (WP + 0.10), -0.5], [sx * (WP + 0.10), -1.15]]])
        ys = np.arange(y0, y1 + 0.2, 0.4)
        L = np.c_[np.zeros(len(ys)), ys]
        sweep(m, L, np.tile([0, 1.0], (len(ys), 1)), pr if sx > 0 else pr[::-1], "wood", grain)


def main():
    m = Mesh()
    m.mat("wood", lin("#dca86f"), 0.007, tex=20, p=(1.0, YL), c2=lin("#97592a"), rough=0.8)
    m.mat("floor", lin("#dde2e6"), 0.10, tex=10, p=(YL / 19, 0.010), c2=lin("#c9ccd0"), rough=0.3)
    m.mat("chime", (1, 1, 1), 0.07, hit=2.6)
    m.mat("block", (1, 1, 1), 0.05)
    y0, y1 = -14.0, YL + 46.0
    plank(m, y0, y1)
    m.quad((-34, y0 - 14, -9.5), (68, 0, 0), (0, y1 - y0 + 40, 0), "floor", 0.9)
    paint = ["#ff4b4b", "#ffc21f", "#2f8dff", "#22b573", "#ff8a2a", "#8d5bff"]
    nb = 9                                                   # stacks of coloured blocks hold the plank up; nine to a loop
    for j in range(-2, nb + 8):
        y = (j + 0.5) * YL / nb
        if y0 + 2 < y < y1 - 2:
            for h in range(4):
                r = np.random.default_rng(10 * (j % nb) + h)
                m.box((r.uniform(-0.12, 0.12), y, -1.15 - 1.05 - 2.1 * h), (1.55, 1.05, 1.04), "block", 0.35, R=rotz(r.uniform(-0.05, 0.05)), bevel=0.12, vc=lin(paint[(j % nb + 2 * h) % 6]))
    ks = [k for k in range(-2 * N, 3 * N) if y0 + 1 < at(APEX[k % N] + SL * (k // N))[0][1] < y1 - 1]
    glows = []
    for k in ks:
        g = m.glow()
        glows.append((g, k))
        s0 = APEX[k % N] + SL * (k // N)
        w = 0.95 if DUR[k % N] < 0.3 else 1.25
        P, t2 = at(np.linspace(s0 - w, s0 + w, 27))
        sd = SGN[k % N]                                      # which side is the outside of the bend
        lo, hi, zt, b = RE + 0.075, RE + 0.36, 0.30, 0.07
        a = np.linspace(0, math.pi / 2, 5)
        pr = np.concatenate([[[lo, -0.02]], np.c_[lo + b * (1 - np.cos(a)), zt - b + b * np.sin(a)], np.c_[hi - b + b * np.sin(a), zt - b + b * np.cos(a)], [[hi, -0.02], [lo, -0.02]]])
        pr = pr * (sd, 1)
        sweep(m, P, t2, pr if sd > 0 else pr[::-1], "chime", None, lin(COL[SONG[k % N][0]]), g, closed=False, caps=True)
    cr.start(F, exposure=0.0, bloom=0.09)
    cr.finish_mesh(m)
    t = np.arange(F) / FPS
    for g, k in glows:
        a = t - (T0[k % N] + T * (k // N))
        cr.st["glow"][:, g] = np.where(a >= -1e-6, np.exp(-np.maximum(a, 0) / 0.26), 0)
    # the marble: it leans out of the bends, and its glass wears the colour of the last plate it touched
    arc = ARC(t)
    P, t2 = at(arc)
    ds = 0.05
    k_ = (np.arctan2(at(arc + ds)[1][:, 0], at(arc + ds)[1][:, 1]) - np.arctan2(at(arc - ds)[1][:, 0], at(arc - ds)[1][:, 1]))
    k_ = (k_ + math.pi) % (2 * math.pi) - math.pi
    lean = -np.arctan(k_ / (2 * ds) * 1.5) * 0.72             # turning right leans it left, outwards
    side = np.stack([t2[:, 1], -t2[:, 0]], -1)
    pos = np.c_[P + side * ((RHO - R) * np.sin(lean))[:, None], RHO - DEP - (RHO - R) * np.cos(lean)]
    fine = np.arange(F * 8 + 1) / (FPS * 8)
    pf, tf = at(ARC(fine))
    rot = [Ro.from_euler("xyz", [0.4, 0.9, 0.0])]
    turn = np.diff(pf, axis=0)
    axis = np.c_[-turn[:, 1], turn[:, 0], np.zeros(len(turn))] / R * 0.62
    for v in axis:
        rot.append(Ro.from_rotvec(v) * rot[-1])
    err = (rot[0] * rot[-1].inv()).as_rotvec()               # spread the leftover turn over the whole loop
    rot = [Ro.from_rotvec(err * (j / (F * 8))) * rot[j] for j in range(0, F * 8, 8)]
    mats = np.array([q.as_matrix() for q in rot])
    cr.KIND["clear"] = (0, 7, 0.0)
    notes = sorted(COL)
    last = np.searchsorted(T0, t + 1e-6, side="right") - 1
    MP = np.full((F, len(notes), 3), np.nan)
    for f in range(F):
        MP[f, notes.index(SONG[last[f]][0])] = pos[f]
    tint = [np.clip(0.20 + 0.95 * lin(COL[n]), 0, 1) for n in notes]
    cr.marbles("ball", MP, [R] * 5, tint, ["clear"] * 5, [np.clip(lin(COL[n]) * 1.0 + 0.10, 0, 1) for n in notes], np.repeat(mats[:, None], 5, 1))
    pts = [[] for _ in range(F)]
    for k in range(-4, N):                                   # a few bright specks ring off each plate
        r = np.random.default_rng(700 + k % N)
        s0 = APEX[k % N] + SL * (k // N)
        p, tt_ = at(s0)
        o = np.array([tt_[1], -tt_[0]]) * SGN[k % N]
        q0 = np.array([*(p + o * (RE + 0.15)), 0.34])
        c = lin(COL[SONG[k % N][0]])
        t0 = T0[k % N] + T * (k // N)
        for _ in range(8):
            v = np.array([*(o * r.uniform(-0.6, 1.4) + r.uniform(-1.2, 1.2, 2)), r.uniform(1.6, 3.6)])
            sz, life = r.uniform(0.030, 0.055), r.uniform(0.35, 0.6)
            for f in range(max(0, int(math.ceil(t0 * FPS))), min(F, int((t0 + life) * FPS) + 1)):
                a = f / FPS - t0
                if 0 <= a / life < 1:
                    pts[f].append([*(q0 + v * a + np.array([0, 0, -4.5]) * a * a), sz * (1 - a / life) ** 0.5, *(c * 1.5 + 0.2), 4])
    points(pts, F)
    pl = np.zeros((F, 2, 8), np.float32)                     # the plate that just rang colours the wood round it
    for f in range(F):
        for j in range(2):
            k = last[f] - j
            s0 = APEX[k % N] + SL * (k // N)
            p, tt_ = at(s0)
            o = np.array([tt_[1], -tt_[0]]) * SGN[k % N]
            a = t[f] - (T0[k % N] + T * (k // N))
            pl[f, j, :4] = *(p + o * (RE + 0.05)), 0.75, 2.6
            pl[f, j, 4:7] = lin(COL[SONG[k % N][0]]) * 2.4 * math.exp(-a / 0.22)
    cr.st["pl.f32"] = pl.reshape(F, -1)
    cr.world((1.0, 1.0, 1.02), (0.96, 0.96, 0.97), 9.0, strength=0.36)
    cr.st["meta"]["skymode"] = 3
    cr.light("SUN", (-3.6, 4.4, 6.2), (0, 0, 0), 2.1, (1.0, 0.92, 0.80), 0.06)
    cr.st["extra"] = dict(bake=(48, 320, 3), dynkey=8, aathr=0.045, fog=0.006, fogcol=(0.55, 0.56, 0.58), dofmax=0.016)
    fy = np.arange(0, T, 1 / 240)
    yy = at(ARC(fy))[0][:, 1] - fy / T * YL
    w_ = np.fft.fftfreq(len(yy), 1 / 240)
    ys = np.fft.ifft(np.fft.fft(yy) * np.exp(-0.5 * (2 * np.pi * w_ * 0.40) ** 2)).real[::8] + t / T * YL
    a = 2 * math.pi * t / T
    look = np.c_[0.25 * np.sin(a), ys + 2.1, np.full(F, -0.4)]
    cam = np.c_[1.5 * np.sin(a + 0.8), ys - 6.0 + 0.5 * np.sin(2 * a), 9.6 + 0.5 * np.cos(2 * a)]
    cr.camera(cam, look, 47, F=F)
    fw = norm(look - cam)
    cr.st["focus.f32"] = np.c_[np.einsum("ij,ij->i", pos - cam, fw) + 2.2, np.full(F, 1.5), np.full(F, 0.0)].astype(np.float32)
    run(NAME, OUT, audio)


CH = {"C": (48, (60, 64, 67)), "G": (43, (59, 62, 67)), "Am": (45, (60, 64, 69)), "F": (41, (60, 65, 69)), "D7": (50, (60, 66, 69))}
PROG = ["C", "C", "G", "G", "C", "G", "C", "G", "C", "C", "G", "G", "Am", "G", "G", "C"]     # one chord for every two quarters


def audio(path):
    ev = []
    sr = snd.SR
    for i, (n, d) in enumerate(SONG):
        f, t = mtof(n), T0[i]
        gap = min((T0[j] - T0[i]) % T or T for j in range(N) if SONG[j][0] == n)
        t1 = snd.on_phase(t, f)
        px = 0.35 * SGN[i]
        ev += [(t1, snd.choke(snd.chime(f, 1.1), gap), 0.62, px), (t1, snd.choke(snd.kalimba(f), gap), 0.42, px), (t1, snd.choke(snd.harp(f), gap), 0.30, px)]
        ev += [(t, snd.partials(3100, 0.09, [(1, 1, 0.012), (1.52, 0.6, 0.008), (2.3, 0.3, 0.005)], 0.0004), 0.16, px),      # glass tapping the plate
               (t, snd.wood(420, 0.022, 0.6), 0.20, px)]
    # the marble rolling in the groove: wood noise that swells with its speed and rocks from side to side
    k = int(T * sr)
    t = np.arange(k) / sr
    r = np.random.default_rng(8)
    nz = r.standard_normal(k)
    nz = np.concatenate([nz[-sr:], nz])                      # filtered with a run-in from its own end, so it loops
    lo = snd.sig.lfilter(*snd.sig.butter(2, [170 / (sr / 2), 620 / (sr / 2)], btype="band"), nz)[sr:]
    hi = snd.sig.lfilter(*snd.sig.butter(2, [1300 / (sr / 2), 3600 / (sr / 2)], btype="band"), nz)[sr:]
    tc = np.arange(0, T, 1 / 200)
    v = np.gradient(ARC(tc), tc) / V
    v = np.interp(t, tc, v, period=T)
    wob = 0.75 + 0.25 * np.sin(2 * math.pi * np.interp(t, tc, ARC(tc)) / (2 * math.pi * R) * 2)
    roll = (lo * 1.0 + hi * 0.42) * np.clip(v, 0.3, 1.9) ** 1.2 * wob
    ev.append((0.0, roll, 0.34, 0.0))
    for h, c in enumerate(PROG):
        b, tri = CH[c]
        u = 2 * h * Q
        ev.append((u, snd.pizz(mtof(b), 0.36), 0.62, -0.1))
        ev.append((u - 0.06, snd.pad([mtof(q) for q in (b, *tri)], 2 * Q + 0.8, 900), 0.12, 0.0))
        for j in range(4):
            ev.append((u + j * Q / 2, snd.harp(mtof((tri + (tri[0] + 12,))[(0, 1, 2, 1)[j]])), 0.20, (j - 1.5) * 0.3))
    snd.loop_mix(ev, T, 0.34, path)


if __name__ == "__main__":
    if sys.argv[1:2] == ["plan"]:
        print("loop", T, "s,", F, "frames; groove", round(SL, 1), "track", round(YL, 1), "speed", round(SL / T, 1), "swing", X_.min().round(2), X_.max().round(2))
        k = np.gradient(np.unwrap(TH_), S_[1] - S_[0])
        print("headings", np.degrees(np.array([TH_[np.searchsorted(S_, (APEX[i] + APEX[(i + 1) % N] + (SL if i == N - 1 else 0)) / 2) % len(TH_)] for i in range(N)])).round(0))
        print("tightest bend radius", round(1 / np.abs(k).max(), 2), "groove half width", round(RE, 2))
        v = np.diff(ARC(np.arange(0, T, 1 / 60))) * 60
        print("marble speed", v.min().round(1), "to", v.max().round(1))
    else:
        main()
