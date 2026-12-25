from common import *
from scipy.interpolate import CubicSpline
from scipy.spatial import cKDTree
# Marbles in Santa hats skate a giant glowing snowflake into a frozen lake. The First Noel, in 3/4 like a skaters' waltz.
NAME = '07 Ice Skating Snowflake'; R = .17; DUR = 32.5; F = int(DUR * FPS); E8 = .27; T0 = .8; g = np.random.default_rng(3); RL = 4.35; EX = 3.7
cp = lambda z: np.stack([z.real, z.imag], -1); rot2 = lambda p, a: p @ np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]])
GOLDL, REDL, ICEL, GRNL = (1.0, .55, .10), (1.0, .06, .07), (.55, .85, 1.0), (.08, .95, .28)
def spline(P, n=600):
    P = np.asarray(P, float); d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; q = CubicSpline(d, P)(np.linspace(0, d[-1], n * 4)); s = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; return np.stack([np.interp(np.linspace(0, s[-1], n), s, q[:, i]) for i in (0, 1)], 1)
def even(q, n=900):
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; return np.stack([np.interp(np.linspace(0, s[-1], n), s, q[:, i]) for i in (0, 1)], 1)
u = np.linspace(0, 2 * math.pi, 1500); A = even(cp(.60 * np.exp(1j * u) + .36 * np.exp(-5j * u))); A = rot2(A, math.pi / 2)
def Bp(k): v = np.linspace(0, 2 * math.pi / 3, 700) + k * 2 * math.pi / 3; return rot2(even(cp(1.34 * np.exp(1j * v) + .36 * np.exp(-5j * v))), math.pi / 2)
def arm():      # up one side of the arm, round the tip and back down the other, with a loop for every branch
    s = [(1.18, .055), (1.60, .065)]
    for x, L in ((1.80, .62), (2.32, .72), (2.84, .46)):
        c, d = math.cos(math.radians(56)), math.sin(math.radians(56)); s += [(x, .075), (x + L * c * .55 - .02, .07 + L * d * .5), (x + L * c + .02, .06 + L * d - .02), (x + L * c + .065, .04 + L * d - .075), (x + L * c * .62 + .10, .05 + L * d * .42), (x + .17, .085)]
    s += [(3.30, .06), (EX - .16, .075), (EX, 0.0)]; m_ = [(x, -y) for x, y in s[::-1][1:]]; return spline(s + m_, 1400)
AR = arm()
def leaf(): return spline([(1.50, 0), (1.85, .20), (2.30, .27), (2.72, .13), (2.86, 0), (2.72, -.13), (2.30, -.27), (1.85, -.20), (1.52, 0)], 900)
def scallop(): a = np.linspace(-1, 1, 500) * math.radians(23); r = 3.36 - .34 * np.cos(a / math.radians(23) * math.pi / 2) ** 2 + .0; return np.stack([r * np.cos(a), r * np.sin(a)], 1)
rim = lambda k: 3.98 * np.array([math.cos(math.radians(90 + 15 + 30 * k)), math.sin(math.radians(90 + 15 + 30 * k))])
S1, S2, S3, S4, SE = T0 + .3, T0 + 28 * E8, T0 + 52 * E8, T0 + 78 * E8, T0 + 100 * E8
jobs = {k: [] for k in range(12)}; jobs[0].append((S1, S2 - .8, A, GOLDL))
for j, k in enumerate((0, 4, 8)): jobs[k].append((S2, S3 - 1.0, Bp(j), REDL))
for j, k in enumerate((0, 2, 4, 6, 8, 10)): jobs[k].append((S3, S4 - .9, rot2(AR, math.radians(90 + 60 * j)), ICEL))
for j in range(6):
    jobs[2 * j].append((S4, SE - .9, rot2(leaf(), math.radians(120 + 60 * j)), GRNL)); jobs[2 * j + 1].append((S4, SE - .9, rot2(scallop(), math.radians(120 + 60 * j)), GOLDL))
fin = lambda k: 3.98 * np.array([math.cos(math.radians(90 + 30 * k)), math.sin(math.radians(90 + 30 * k))])
t = np.arange(F) / FPS; xy = np.zeros((F, 12, 2)); ps, pt, pc = [], [], []
ez = lambda q: q + .0 * q
for k in range(12):
    tk, px, pv = 0.0, rim(k), np.zeros(2)
    def glide(t0, t1, p0, v0, p1, v1):
        m = (t >= t0) & (t < t1 + 1e-9); h = max(1e-6, t1 - t0); q = ((t[m] - t0) / h)[:, None]; xy[m, k] = (2 * q ** 3 - 3 * q ** 2 + 1) * p0 + (q ** 3 - 2 * q ** 2 + q) * h * v0 + (-2 * q ** 3 + 3 * q ** 2) * p1 + (q ** 3 - q ** 2) * h * v1
    for a, b, P, c in jobs[k]:
        n = len(P); vel = (P[8] - P[0]) / 8 * n / (b - a); ve = (P[-1] - P[-9]) / 8 * n / (b - a); st = max(tk, a - 1.7); m = (t >= tk) & (t < st); xy[m, k] = px; glide(st, a, px, pv, P[0], vel); m = (t >= a) & (t < b); q = (t[m] - a) / (b - a) * (n - 1); xy[m, k] = np.stack([np.interp(q, np.arange(n), P[:, i]) for i in (0, 1)], 1)
        ps.append(P); pt.append(a + (b - a) * np.arange(n) / (n - 1)); pc.append(np.tile(c, (n, 1))); tk, px, pv = b, P[-1], ve
    m = t >= tk; glide(tk, min(tk + 1.8, DUR), px, pv, fin(k), np.zeros(2)); xy[t >= tk + 1.8, k] = fin(k)
v = np.gradient(xy, 1 / FPS, axis=0); sp = np.linalg.norm(v, axis=2)
if __name__ == '__main__':
    mode = sys.argv[1]; print('max speed', sp.max().round(1), 'reach', np.abs(xy).max().round(2))
    if mode in ('build', 'pv', 'render'):
        n = 1600; X, Y = np.meshgrid(np.linspace(-RL, RL, n), np.linspace(-RL, RL, n)); P = np.concatenate(ps); Q = np.concatenate(pt); C = np.concatenate(pc); d, i = cKDTree(P).query(np.c_[X.ravel(), Y.ravel()], distance_upper_bound=.075, workers=2); ok = np.isfinite(d); tex = np.zeros((n * n, 5), np.float32); tex[:, 0] = 1e6; w = np.clip((.068 - d[ok]) / .034, 0, 1); w = w * w * (3 - 2 * w); core = np.clip((.030 - d[ok]) / .018, 0, 1)[:, None]; tex[ok, 0] = Q[i[ok]]; tex[ok, 1] = w; tex[ok, 2:] = C[i[ok]] * (1 - .10 * core) + .22 * core
        m = Mesh(); std_mats(m, 3.0); papers(m); m.mat('ice', lin('#123a5c'), .09, tex=12, p=(.62,), c2=lin('#2f6f96')); m.mat('hatred', lin('#d10f1c'), .02, rough=.6); m.mat('fluff', lin('#fbfaf6'), 0); m.mat('postw', lin('#3a2414'), .03); m.mat('lamp', (1, .8, .5), .03, emis=(3.4, 1.9, .6), gather=1)
        bl.start(F, exposure=.10, bloom=.42); k = 96; rr = np.linspace(0, RL * 1.02, k); a = np.linspace(0, 2 * math.pi, 193); VV = np.stack([rr[:, None] * np.cos(a), rr[:, None] * np.sin(a), 0 * rr[:, None] * a], -1); ii = np.arange(k * 193).reshape(k, 193); m.add(VV, np.broadcast_to([0, 0, 1.], VV.shape), np.concatenate([np.stack([ii[:-1, :-1], ii[1:, :-1], ii[1:, 1:]], -1).reshape(-1, 3), np.stack([ii[:-1, :-1], ii[1:, 1:], ii[:-1, 1:]], -1).reshape(-1, 3)]), 'ice', (VV[..., :2] / RL).reshape(-1, 2))
        bank = lambda r, th: np.clip((r - RL * .985) / .55, 0, 1) ** .8 * (.34 + .10 * np.sin(5 * th) + .06 * np.sin(11 * th + 1)) + .035 * np.maximum(0, r - 7) ** 1.5 - .02 + .10 * np.sin(r * 1.1 + 3 * th) * np.clip((r - 5) / 3, 0, 1)
        rr = np.r_[np.linspace(RL * .97, RL + .9, 14), np.linspace(RL + 1.1, 24, 60)]; k = len(rr); a = np.linspace(0, 2 * math.pi, 289); VV = np.stack([rr[:, None] * np.cos(a), rr[:, None] * np.sin(a), bank(rr[:, None], a)], -1); ii = np.arange(k * 289).reshape(k, 289); m.add(VV, None, np.concatenate([np.stack([ii[:-1, :-1], ii[1:, :-1], ii[1:, 1:]], -1).reshape(-1, 3), np.stack([ii[:-1, :-1], ii[1:, 1:], ii[:-1, 1:]], -1).reshape(-1, 3)]), 'snow')
        hz = lambda x, y: float(bank(np.hypot(x, y), math.atan2(y, x)))
        for j in range(78):
            a_, r_ = g.uniform(0, 2 * math.pi), g.uniform(5.6, 17) ; x, y = r_ * math.cos(a_), r_ * math.sin(a_)
            if y < -5 and abs(x) < 3.6 and r_ > 7: continue
            s = g.uniform(1.9, 3.6) * (1 + .03 * r_); tree(m, (x, y, hz(x, y) - .1), s, s * .33, 70 + j, .5, .8, star=j % 4 == 0, needles=r_ < 11, lights=60 if j % 4 == 0 else 0, bulb_r=.045, power=.10, orn=14 if j % 4 == 0 else 0, orn_r=.08)
        for j in range(8):
            a_ = math.radians(22 + 45 * j); x, y = 4.95 * math.cos(a_), 4.95 * math.sin(a_); z = hz(x, y); m.tube([(x, y, z - .1), (x, y, z + 1.25)], .05, 'candy', 12, uvs=(1, .9)); m.box((x, y, z + 1.42), (.10, .10, .14), 'lamp', .2); m.lathe([(.18, 0), (.15, .08), (.03, .18), (0, .19)], 'snowcap', 14, (x, y, z + 1.55)); m.bulbs.append([x * .97, y * .97, z + 1.45, 6.5, .85, .47, .16, 0])
        for x, y, f in ((-5.6, 2.4, 0), (5.7, -2.2, math.pi), (5.2, 3.3, math.pi + .5)): snowman(m, (x, y, hz(x, y) - .05), .85, f)
        cabin(m, (-1.5, 7.9, hz(-1.5, 7.9)), 3.2, 2.8, 1.8, -math.pi / 2 + .15); cabin(m, (6.9, 4.8, hz(6.9, 4.8)), 2.8, 2.6, 1.7, math.pi + .5)
        for j, (x, y, s) in enumerate(((-5.2, -1.9, .5), (-5.7, -2.5, .7), (5.0, 1.2, .55), (-4.9, 3.1, .5), (2.2, 5.3, .6), (2.9, 5.0, .45))): gift(m, (x, y, hz(x, y) - .03), (s, s, s * .85), *PAPERS[j % 7], R=rotz(j), snowtop=.05)
        hats = []
        for k in range(12):
            hats.append(m.begin()); m.tube([(.152 * math.cos(q), .152 * math.sin(q), .105) for q in np.linspace(0, 2 * math.pi, 25)], .036, 'fluff', 10, cap=False, closed=True); m.tube([(0, 0, .10), (0, 0, .20), (-.02, 0, .28), (-.07, 0, .345), (-.14, 0, .365)], [.150, .115, .075, .045, .022], 'hatred', 16); m.sphere((-.165, 0, .355), .048, 'fluff', 14); m.end()
        parts = bl.finish_mesh(m); pos = np.concatenate([xy, np.full((F, 12, 1), R + .002)], 2); Rm = np.zeros((F, 12, 3, 3), np.float32)
        for k in range(12):
            h = np.zeros(F); ang = math.atan2(-xy[0, k, 1], -xy[0, k, 0]); Rb = np.eye(3); lean = np.zeros((F, 3, 3))
            for f in range(F):
                if sp[f, k] > .15: tg = math.atan2(v[f, k, 1], v[f, k, 0]); ang += ((tg - ang + math.pi) % (2 * math.pi) - math.pi) * .22
                h[f] = ang; w_ = np.array([-v[f, k, 1], v[f, k, 0], 0]) / R / FPS; q = np.linalg.norm(w_); Rb = hop.rodr(w_ / q, np.array([q]))[0] @ Rb if q > 1e-6 else Rb; Rm[f, k] = Rb
            turn = np.gradient(np.unwrap(h)) * FPS * sp[:, k]; K = np.ones(9) / 9; turn = np.convolve(turn, K, 'same'); tl = np.clip(-turn * .035, -.42, .42); bl.animate(parts[hats[k]], loc=pos[:, k], rot=np.stack([rotz(h[f]) @ rotx(-tl[f]) @ roty(min(.25, .07 * sp[f, k])) for f in range(F)]))
        COLS = ['gold', 'green', 'red', 'white', 'red', 'gold', 'green', 'white', 'red', 'green', 'gold', 'red']; KS = ['metal', 'metal', 'mint', 'dots', 'metal', 'plastic', 'stripe', 'mint', 'metal', 'dots', 'metal', 'stripe']; C2 = {'white': 'red', 'red': 'white', 'green': 'white', 'gold': 'gold'}
        bl.world((.003, .008, .045), (.018, .060, .15), 1.4, aurora=(.05, .45, .26), strength=1.0); bl.light('SUN', (-5, 3.5, 8), (0, 0, 0), 1.25, (.62, .76, 1), .09); bl.marbles('m07', pos, R, [MCOL[c] for c in COLS], KS, [MCOL[C2[c]] for c in COLS], Rm); bl.snowfall((0, 0, 4), (12, 12, 12), 2000, .012)
        bl.st['tex.f32'] = tex; bl.st['meta']['tex'] = (n, n); po, pd = [0], []; h2 = np.random.default_rng(1); spk = []
        for f in range(F):          # sparks off the skates while they draw
            for k in range(12):
                if any(a <= t[f] < b for a, b, _, _ in jobs[k]):
                    c = [c for a, b, _, c in jobs[k] if a <= t[f] < b][0]
                    for _ in range(3): spk.append((t[f], np.r_[xy[f, k], .03], np.r_[h2.normal(0, .35, 2) - v[f, k] * .12, h2.uniform(.4, 1.3)], c))
            spk = [s for s in spk if t[f] - s[0] < .7]; rows = []
            for s in spk: a = t[f] - s[0]; rows.append((*(s[1] + s[2] * a - (0, 0, 2.2 * a * a)), .030, *(np.array(s[3]) * 2.2 * (1 - a / .7) ** 1.5), 2))
            if t[f] > SE + .2:
                a = t[f] - SE - .2
                for j in range(150): z_ = (j * .618 + a * .35) % 1; q = P[(j * 7919) % len(P)]; rows.append((*q, .05 + z_ * 1.3, .05, *(np.array((.8, .9, 1.0)) * 1.5 * math.sin(z_ * math.pi) * min(1, a) * (.5 + .5 * math.sin(9 * a + j))), 2))
            pd += rows; po.append(len(pd))
        bl.st['poff.i32'] = np.array(po, np.int32); bl.st['pdat.f32'] = np.array(pd, np.float32).reshape(-1, 8)
        SS = lambda a, b: (lambda x: x * x * (3 - 2 * x))(np.clip((t - a) / (b - a), 0, 1)); q = .35 * SS(4, 11) + .30 * SS(11, 19) + .35 * SS(SE - 5, SE + .6); el = np.radians(30 + 53 * q); d = 5.6 + 11.0 * q; az = np.radians(-90 - 16 + 16 * SS(0, SE)); L = np.c_[0 * t, -.15 + .15 * q, .1 * (1 - q)]
        bl.camera(L + np.c_[d * np.cos(el) * np.cos(az), d * np.cos(el) * np.sin(az), d * np.sin(el)], L, 46, F=F); bl.save('', '07')
        if mode == 'pv': bl.preview(BUILD + '/tmp/s07.png', [int(x) for x in sys.argv[2].split(',')])
        if mode == 'render': finish('07')
    if mode == 'audio':
        sys.path.insert(0, REPO + '/marble-music-box'); src = open(REPO + '/marble-music-box/timeline.py').read(); ns = dict(C5=72, D5=74, E5=76, F5=77, G5=79, A5=81, B5=83, C6=84, FINAL_BEAT=100); i = src.index('def first_noel'); exec(src[i:src.index('# =====', i)], ns); notes, bass = ns['first_noel']()
        a = aud.Track(DUR, 7)
        for b, n, fill in notes:
            x = T0 + b * E8; k = b / 100
            if fill: a.note(x, n, .06 + .05 * k, 'inner', .4 * (-1) ** int(b))
            else:
                a.note(x, n + 12 if n < 76 else n, .44); a.note(x, n + 12, .07 + .05 * k, 'spark', .3)
                if b >= 52: a.note(x, n - 5 if n in (72, 79, 84) else n - 3, .15, 'inner', -.35)
        for b, n, l in bass:
            a.note(T0 + b * E8, n, .28, 'bass'); c = {48: 'C', 41: 'F', 43: 'G', 36: 'C'}[n]; a.pad(T0 + b * E8, l * E8, c, .018)
            for o in (2, 4): a.note(T0 + (b + o) * E8, 60 + aud.CH[c][1], .08, 'inner', .2); a.note(T0 + (b + o) * E8, 60 + aud.CH[c][2], .07, 'inner', -.2); a.sleigh(T0 + (b + o) * E8, .012)
        for x in (48, 60, 67, 72, 76, 79, 84, 88, 91): a.note(SE, x, .16, 'inner' if x < 84 else 'lead')
        for i, x in enumerate((84, 88, 91, 96, 100, 103, 108)): a.note(SE + .3 + .11 * i, x, .12, 'spark', (-1) ** i * .4)
        for x in (S2, S3, S4): a.whoosh(x - 1.2, 1.2, .06); [a.note(x + .05 * i, y, .07, 'spark') for i, y in enumerate((84, 91, 96))]
        # the hiss of the skates, louder in fast curves
        N = a.fx.shape[1]; s_ = np.interp(np.arange(N) / aud.SR, t, sp[:, :].sum(1) ** .7 * (.7 + .3 * np.sin(2 * math.pi * 1.7 * t))); nz = aud.sig.lfilter(*aud.sig.butter(2, [2400 / 24000, 7800 / 24000], 'band'), a.g.standard_normal((2, N)), axis=1); a.fx += nz * s_ * .012
        a.write(f'{OUT}/audio/07.wav')
