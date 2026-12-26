"""The ski run: centreline, snow surface, obstacles and the race. Shared by the physics and the pictures."""
import math, os, struct, subprocess, hashlib, tempfile, numpy as np
import simlib
from paths import *
from simlib import Sim, q2m
FPS = 30; R = .30; DY = .2; YS, YF, YE = 6.0, 2010.0, 2090.0
Y = np.arange(-60, YE + 40, DY); SMO = lambda a, b, y: (lambda x: x * x * (3 - 2 * x))(np.clip((y - a) / (b - a), 0, 1))
Z = [0, 150, 330, 490, 680, 830, 1000, 1160, 1330, 1480, 1660, 1830, 2090]
def keys(k, y=Y): a = np.array(k, float); return np.interp(y, a[:, 0], a[:, 1])
def smooth(v, w): n = int(w / DY) | 1; k = np.hanning(n + 2)[1:-1]; k /= k.sum(); return np.convolve(np.pad(v, n // 2, 'edge'), k, 'valid')
amp = smooth(keys([(-60, 0), (18, 0), (60, 5), (150, 6), (330, 7), (340, 5), (490, 5), (500, 2.5), (680, 2.5), (700, 7), (830, 9), (845, 13), (1000, 13), (1010, 4), (1160, 4), (1180, 6), (1330, 6), (1345, 3), (1480, 3), (1500, 12), (1660, 12), (1680, 7), (1830, 7), (1850, 2), (1900, 0), (2200, 0)]), 26)
om = smooth(keys([(-60, 2 * np.pi / 90), (150, 2 * np.pi / 62), (330, 2 * np.pi / 80), (490, 2 * np.pi / 110), (680, 2 * np.pi / 80), (830, 2 * np.pi / 76), (1000, 2 * np.pi / 90), (1160, 2 * np.pi / 64), (1330, 2 * np.pi / 100), (1480, 2 * np.pi / 70), (1660, 2 * np.pi / 72), (1830, 2 * np.pi / 100), (2200, 2 * np.pi / 100)]), 30)
CX = amp * np.sin(np.cumsum(om) * DY); S1 = np.gradient(CX, DY); K = np.gradient(S1, DY) / (1 + S1 ** 2) ** 1.5
HW = smooth(keys([(-60, 3.0), (20, 3.0), (60, 3.4), (150, 3.4), (330, 3.6), (345, 4.6), (480, 4.6), (495, 3.2), (680, 3.2), (695, 4.4), (820, 4.4), (840, 2.9), (995, 2.9), (1010, 4.0), (1155, 4.0), (1170, 2.6), (1325, 2.6), (1350, 7.5), (1465, 7.5), (1485, 2.5), (1655, 2.5), (1675, 4.3), (1825, 4.3), (1840, 3.2), (2000, 3.2), (2025, 6), (2200, 6)]), 8)
SL = smooth(keys([(-60, .05), (2, .06), (9, .30), (60, .30), (150, .20), (330, .17), (490, .20), (680, .17), (830, .24), (1000, .17), (1160, .16), (1330, .13), (1348, .045), (1465, .045), (1482, .24), (1660, .20), (1830, .22), (1995, .12), (2020, .02), (2200, .0)]), 8)
VT = smooth(keys([(-60, 6), (10, 8), (60, 10), (150, 9), (330, 8.4), (490, 9.6), (680, 8.4), (830, 11), (1000, 8), (1160, 8.6), (1330, 8.4), (1465, 8.4), (1490, 11), (1660, 8.8), (1830, 10.5), (2005, 11), (2020, 7), (2050, 1.0), (2062, 0.05), (2200, 0)]), 6) * 1.24
ZC = -np.cumsum(SL) * DY; JUMPS = [(533, 1.5, 3.2), (580, 1.6, 3.6), (632, 1.8, 4.2), (1868, 2.4, 6.0)]      # y, ramp height, drop
for yj, h, dr in JUMPS: ZC += np.where(Y < yj, h * SMO(yj - 8, yj - .4, Y) ** 1.3, h * 0) - (dr - 0) * (Y >= yj) * 1.0
BK = np.clip(smooth(K, 8) * 5.2, -.30, .30)          # banking in the bends
rngn = np.random.default_rng(77); NP_ = rngn.uniform(0, 6.28, (6, 2))
def at(v, y): return np.interp(y, Y, v)
def rough(x, y): return 1.3 * np.sin(.11 * x + NP_[0, 0]) * np.cos(.09 * y + NP_[0, 1]) + .7 * np.sin(.23 * x + .13 * y + NP_[1, 0]) + .30 * np.sin(.61 * y - .4 * x + NP_[2, 0]) * np.cos(.53 * x)
def frame(y): s = at(S1, y); l = 1 / np.sqrt(1 + s * s); return np.array([s * l, l]), np.array([l, -s * l])
def height(x, y):
    """Height of the snow at (x, y)."""
    cx, s1, hw, zc, bk = at(CX, y), at(S1, y), at(HW, y), at(ZC, y), at(BK, y); l = 1 / np.sqrt(1 + s1 * s1); u = (x - cx) * l; o = np.abs(u) - hw; berm = 1.05 * (lambda q: q * q * (3 - 2 * q))(np.clip((o + .5) / 1.7, 0, 1)); cave = SMO(1484, 1494, y) * (1 - SMO(1646, 1656, y)); lake = SMO(1342, 1352, y) * (1 - SMO(1462, 1470, y)); far = np.maximum(0, o - 1.2)
    z = zc - bk * np.clip(u, -hw - 1, hw + 1) + berm * (1 + 1.6 * cave) * (1 - .55 * lake) + (.10 * far + .012 * far ** 1.6 + rough(x, y) * np.clip(far / 7, 0, 1)) * (1 - .5 * lake)
    mog = SMO(690, 700, y) * (1 - SMO(815, 825, y)); z = z + mog * .26 * np.sin(2 * np.pi * y / 5.2 + 1.1 * np.sin(1.3 * u)) * np.cos(2 * np.pi * u / 4.4) * np.clip(1.2 - np.abs(u) / hw, 0, 1)
    return z + .028 * np.sin(2.1 * x + .7 * y) * np.sin(1.3 * y) * (1 - lake)
def P(y, u, dz=0.0): T, N = frame(y); x = at(CX, y) + u * math.sqrt(1 + at(S1, y) ** 2); return np.array([x, y, float(height(x, y)) + dz])
def obstacles():
    """(kind, world position, params); kinds are drawn by ski.py and turned into solids here."""
    g = np.random.default_rng(5); O = []; A = lambda k, y, u, **q: O.append(dict(k=k, y=y, u=u, p=P(y, u), **q))
    for i, y in enumerate(np.arange(168, 326, 11.5)): c = 1.35 * (-1) ** i; [A('gate', y, c + s * .95, col='red' if i % 2 else 'green', side=s, pair=c) for s in (-1, 1)]; A('gate', y, c - 1.0 * (-1) ** i * 3.2, col='green' if i % 2 else 'red', side=0, pair=None)
    pts = []
    for _ in range(4000):
        y, u, r = g.uniform(347, 480), g.uniform(-4.3, 4.3), g.uniform(.55, .98)
        if all(math.hypot(y - a, u - b) > r + c + 1.55 for a, b, c in pts) and len(pts) < 40: pts.append((y, u, r))
    for i, (y, u, r) in enumerate(sorted(pts)): A('orn', y, u, r=r, col=i % 5)
    for i, (y, u, s, h) in enumerate(((506, -1.5, 1.1, 1.0), (514, 1.4, 1.2, 1.3), (556, 0, 1.2, 1.1), (563, -2.1, .9, .8), (602, 1.7, 1.2, 1.2), (609, -1.2, 1.0, .9), (652, -1.6, 1.2, 1.4), (658, 1.3, 1.1, 1.0), (667, 0, .9, .8))): A('gift', y, u, s=s, h=h, rot=g.uniform(-.4, .4), col=i)
    pts = []
    for _ in range(3000):
        y, u = g.uniform(704, 820), g.uniform(-3.6, 3.6)
        if all(math.hypot(y - a, u - b) > 6.0 for a, b in pts) and len(pts) < 17: pts.append((y, u))
    for i, (y, u) in enumerate(sorted(pts)): A('snowman', y, u, s=g.uniform(.95, 1.25), col=i)
    for i, y in enumerate(np.arange(858, 990, 15.0)): A('mint', y, 1.25 * (-1) ** i, r=.75, col=i % 2)
    for i, y in enumerate((1022, 1046, 1070, 1094, 1118, 1142)): A('spin', y, 0, r=2.75, w=(1.35 + .1 * i) * (-1) ** i, arms=2 + (i % 2), col=i)
    for i, y in enumerate(np.arange(1186, 1322, 17.0)): A('gum', y, .95 * (-1) ** i, r=.55, col=i % 5)
    pts = []
    for _ in range(3000):
        y, u = g.uniform(1362, 1455), g.uniform(-5.8, 5.8)
        if all(math.hypot(y - a, u - b) > 8.0 for a, b in pts) and len(pts) < 12: pts.append((y, u))
    for i, (y, u) in enumerate(sorted(pts)): A('puck', y, u, r=.8, col=i, ph=g.uniform(0, 6.28), am=g.uniform(1.2, 2.2))
    for i, y in enumerate(np.arange(1512, 1645, 19.0)): A('ice', y, .9 * (-1) ** i, r=.42, h=1.5)
    pts = []
    for _ in range(3000):
        y, u = g.uniform(1682, 1822), g.uniform(-3.7, 3.7)
        if all(math.hypot(y - a, (u - b)) > 6.4 for a, b in pts) and len(pts) < 20: pts.append((y, u))
    for i, (y, u) in enumerate(sorted(pts)): A('tree', y, u, h=g.uniform(1.9, 2.6), col=i)
    for i, (y, u) in enumerate(((1905, -1.4), (1918, 1.4), (1931, -1.4), (1944, 1.4), (1957, -1.4), (1970, 1.4))): A('pole', y, u, col=i)
    return O
def spin_angle(o, t): return o['w'] * t + o['col']
def build(DUR, seed, NM=8, TG=4.0):
    F = int(DUR * FPS); s = Sim(F + 1); dx = .25; xs = np.arange(-24, 24 + dx, dx); ys = np.arange(-30, YE + 10, dx); X, YY = np.meshgrid(xs, ys); s.field(height(X, YY), xs[0], ys[0], dx, mu=.45, e=.22, roll=.25); t = np.arange(F + 2) / FPS
    for o in obstacles():
        p, k = o['p'], o['k']
        if k in ('gate', 'pole'): s.capsule(p, p + (0, 0, 1.7), .09, mat=6, e=.45)
        elif k == 'orn': s.prim('ball', p + (0, 0, o['r'] * .86), (o['r'],), None, 3, e=.62)
        elif k == 'gift': s.prim('box', p + (0, 0, o['h'] / 2 - .1), (o['s'] / 2, o['s'] / 2, o['h'] / 2 + .1), np.array([[math.cos(o['rot']), -math.sin(o['rot']), 0], [math.sin(o['rot']), math.cos(o['rot']), 0], [0, 0, 1]]), 1, e=.5)
        elif k == 'snowman': s.prim('ball', p + (0, 0, .38 * o['s']), (.48 * o['s'],), None, 5, e=.35); s.prim('ball', p + (0, 0, 1.0 * o['s']), (.35 * o['s'],), None, 5, e=.35)
        elif k == 'mint': s.prim('disc', p + (0, 0, .5), (o['r'], .55), None, 6, e=.7)
        elif k == 'gum': s.prim('ball', p + (0, 0, .12), (o['r'],), None, 6, e=.6)
        elif k == 'ice': s.prim('cone', p - (0, 0, .1), (o['r'] / math.hypot(o['r'], o['h']), o['h'] / math.hypot(o['r'], o['h']), o['h']), None, 3, e=.5) if False else s.capsule(p, p + (0, 0, o['h']), o['r'] * .8, mat=3, e=.5)
        elif k == 'tree': s.capsule(p, p + (0, 0, 2.0), .42, mat=5, e=.35)
        elif k == 'spin':
            a = spin_angle(o, t); C, S = np.cos(a), np.sin(a); Rm = np.zeros((F + 2, 3, 3)); Rm[:, 0, 0] = C; Rm[:, 0, 1] = -S; Rm[:, 1, 0] = S; Rm[:, 1, 1] = C; Rm[:, 2, 2] = 1; mv = s.mover(np.tile(p + (0, 0, .42), (F + 2, 1)), Rm); s.prim('disc', p + (0, 0, .4), (.42, .5), None, 6)
            for j in range(o['arms']): b = 2 * math.pi * j / o['arms']; d = np.array([math.cos(b), math.sin(b), 0]); n0 = len(s.pr); s.capsule(d * .4, d * o['r'], .13, mat=6, e=.45, mover=mv)
        elif k == 'puck':
            T, N = frame(o['y']); u = o['am'] * np.sin(.9 * t + o['ph']); q = np.array([P(o['y'], o['u'] + v) for v in u[:1]]); Q = np.tile(p + (0, 0, .62), (F + 2, 1)); Q[:, 0] += N[0] * u; Q[:, 1] += N[1] * u; o['path'] = Q; mv = s.mover(Q); s.prim('ball', (0, 0, 0), (o['r'],), None, 3, e=.6, mover=mv)
    g0 = P(YS, 0); g_ = s.mover(np.stack([np.full(F + 2, g0[0]), np.full(F + 2, YS), g0[2] + .4 - 3 * np.clip((t - TG) / .12, 0, 1)], 1)); s.prim('box', (0, 0, 0), (3.6, .06, .55), None, 1, mover=g_)
    g = np.random.default_rng(1000 + seed); order = g.permutation(NM)
    for i in range(NM): k = order[i]; u = (k % 4 - 1.5) * 1.05 + (.25 if k >= 4 else -.25); y = YS - .5 - .95 * (k // 4); p = P(y, u); s.add((p[0], y, p[2] + R + .01), R)
    nt = int((DUR + 2) * 4); f = np.zeros((NM, nt), np.float32); tt = np.arange(nt) / 4
    for i in range(NM): f[i] = np.where(tt < TG, 0, 1 + sum(a * np.sin(2 * np.pi * tt / T_ + g.uniform(0, 6.28)) for a, T_ in ((.055, 31), (.05, 17), (.035, 9))))
    hd = struct.pack('4i8f', len(Y), NM, nt, 0, float(Y[0]), DY, .034, 3.4, 9.0, 4.0, YF, 0); gd = hd + CX.astype(np.float32).tobytes() + HW.astype(np.float32).tobytes() + VT.astype(np.float32).tobytes() + f.tobytes(); return s, gd, F
def run(DUR=258.0, seed=0, sub=70):
    s, gd, F = build(DUR, seed); d = tempfile.mkdtemp(prefix='ski', dir=BUILD + '/tmp'); open(d + '/g', 'wb').write(gd); real = subprocess.run
    def call(a, **k): return real([a[0].replace('/sim', '/sim2') if a[0].endswith('/sim') else a[0], *a[1:], d + '/g'] if a[0].endswith('/sim') else a, **k)
    key = hashlib.sha256(gd + str((DUR, seed, sub)).encode() + open(__file__, 'rb').read() + open(os.path.dirname(os.path.abspath(__file__)) + '/sim2.c', 'rb').read()).hexdigest()[:16]; c = BUILD + f'/simcache/ski_{key}.npz'
    if not os.path.exists(c):
        s.mb[0] = (*s.mb[0][:-1], int(key[:6], 16)); simlib.subprocess.run = call; lo = (-26, -40, float(ZC.min()) - 8, 26, YE + 20, float(ZC.max()) + 12)
        try: p, q, ev = s.run(sub, vdamp=.02, wdamp=.1, mbe=.55, box=lo, evmin=.5)
        finally: simlib.subprocess.run = real
        np.savez(c, p=p[:F], q=q[:F].astype(np.float32), ev=ev)
    z = np.load(c); p, q = z['p'].copy(), z['q'].copy(); k = int(np.argmax(np.isfinite(p[:, 0, 0]))); p[:k], q[:k] = p[k], q[k]; return p, q, z['ev']
def rank(p):
    y = p[:, :, 1]; fin = np.array([np.argmax(y[:, i] >= YF) if (y[:, i] >= YF).any() else 10 ** 6 for i in range(p.shape[1])]); return y, fin
if __name__ == '__main__':
    import sys
    for seed in range(int(sys.argv[1]), int(sys.argv[2])):
        p, q, ev = run(seed=seed); y, fin = rank(p); lead = y.argmax(1); a = int(fin.min()); lc = [(int(np.nonzero(np.diff(lead[:a]))[0][k]), 0) for k in range(int((np.diff(lead[:a]) != 0).sum()))]; o = np.argsort(fin); sp = np.ptp(y[:a:300], axis=1); print(seed, 'finish', [round(float(v) / 30, 2) for v in fin[o][:4]], 'order', o[:4], 'last', round(float(fin.max()) / 30, 1), 'lead changes', len(lc), 'leaders', [int((lead[:a] == i).sum() / 30) for i in range(8)], 'spread', sp.round(0).astype(int)[::3], 'maxoff', round(float(np.nanmax(np.abs(p[:, :, 0] - at(CX, y)) - at(HW, y))), 1), flush=True)
