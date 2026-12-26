from common import *
import course as c
from course import P, Y, Z, at, frame, height, SMO, YF
# The marble ski run, one scene per stretch. python3 ski.py ZONE pv f1,f2,...  |  python3 ski.py ZONE render
SEED = 1; pos, quat, evs = c.run(seed=SEED); NM = pos.shape[1]; yv = pos[:, :, 1]; FF, fin = c.rank(pos); WIN = int(np.argmin(fin)); TEND = float(fin.min()) / 30; R = c.R
def gs(v, s): n = int(3 * s * 30); k = np.exp(-.5 * (np.arange(-n, n + 1) / (s * 30)) ** 2); k /= k.sum(); return np.convolve(np.pad(v, n, 'edge'), k, 'valid')
srt = np.sort(yv, 1)[:, ::-1]; FOC = gs(srt[:, :5].mean(1), .7); LEAD = gs(srt[:, 0], .5)
CUT = [0] + [int(np.argmax(FOC >= z)) for z in Z[1:-1]] + [int(fin.min()) + 30 * 13]; DURS = [(b - a) / 30 for a, b in zip(CUT[:-1], CUT[1:])]
RACER = [('metal', 'blue', 'blue'), ('metal', 'gold', 'gold'), ('metal', 'silver', 'silver'), ('metal', 'green', 'green'), ('metal', 'purple', 'purple'), ('plastic', 'pink', 'pink'), ('mint', 'white', 'red'), ('metal', 'red', 'red')]; MCOL['purple'] = lin('#8a2be2')
HAT = ['#1f6fe0', '#ffb51f', '#c9d2dc', '#0c9a3b', '#7a24d0', '#ff5fa2', '#f3efe6', '#d10f1c']
SKY = {1: ((.05, .10, .30), (.86, .42, .30), .2, 0, (-6, 3, 4.2), 3.3, (1, .74, .52), -.30), 2: ((.05, .09, .30), (.86, .36, .32), .3, 0, (-6, 3, 3.8), 3.2, (1, .70, .50), -.28), 3: ((.045, .07, .28), (.80, .30, .36), .4, 0, (-6, 2, 3.6), 3.0, (1, .68, .54), -.25), 4: ((.04, .05, .24), (.66, .24, .38), .6, 0, (-6, 2, 3.8), 2.6, (1, .68, .62), -.18),
       5: ((.03, .035, .18), (.42, .18, .38), .8, 0, (-5, 2, 4), 2.1, (.95, .72, .82), -.05), 6: ((.014, .022, .11), (.16, .12, .34), 1.1, 0, (-5, 2, 5), 1.5, (.78, .74, 1), .12), 7: ((.006, .014, .070), (.050, .080, .22), 1.3, 0, (-4, 3, 6), 1.35, (.68, .78, 1), .20), 8: ((.004, .010, .055), (.030, .060, .17), 1.3, 0, (-4, 3, 6), 1.2, (.66, .78, 1), .26),
       9: ((.003, .010, .045), (.018, .060, .13), 1.5, (.06, .55, .30), (-4, 3, 7), 1.25, (.62, .80, 1), .28), 10: ((.004, .012, .05), (.02, .05, .13), 1.3, 0, (-2, 4, 7), 1.0, (.62, .80, 1), .42), 11: ((.003, .008, .045), (.016, .040, .12), 1.4, (.03, .30, .20), (-4, 3, 6), 1.05, (.64, .78, 1), .30), 12: ((.004, .010, .055), (.030, .060, .17), 1.5, (.07, .50, .26), (-4, -5, 7), 1.5, (.72, .82, 1), .22)}
def TW(k, y): return max(0, int(np.argmax(FOC >= y)) - CUT[k - 1]) / 30          # seconds into stretch k when the pack reaches y
SH = {2: [(.34, 'chase', 5.9, 2.5, 2.6), (.30, 'front', 7.0, 1.7, .5), (.36, 'fly', 6.4, 4.8, 3.0)],
      3: [(.36, 'chase', 6.2, 3.1, 2.6), (.26, 'side', None, -1, -.7, 2.3, 52), (.38, 'fly', 6.6, 5.2, 2.6)],
      4: [(TW(4, c.JUMPS[1][0] - 11), 'chase', 5.9, 2.5, 2.8), (TW(4, c.JUMPS[1][0] + 17) - TW(4, c.JUMPS[1][0] - 11), 'side', c.JUMPS[1][0] + 10, 1, 2.0, 2.3, 54), (TW(4, c.JUMPS[2][0] - 10) - TW(4, c.JUMPS[1][0] + 17), 'chase', 6.2, 2.7, 2.8), (TW(4, c.JUMPS[2][0] + 20) - TW(4, c.JUMPS[2][0] - 10), 'side', c.JUMPS[2][0] + 17, -1, 2.0, 2.3, 52), (DURS[3] - TW(4, c.JUMPS[2][0] + 20), 'chase', 6.2, 2.8, 2.8)],
      5: [(.36, 'chase', 6.2, 3.0, 2.8), (.28, 'front', 7.0, 2.0, -.5), (.36, 'fly', 6.6, 5.0, 2.8)],
      6: [(.5, 'chase', 6.2, 2.1, 3.4, 0, 56), (.2, 'side', None, 1, 2.2, 2.7, 46), (.3, 'chase', 5.6, 1.9, 3, 0, 58)],
      7: [(.36, 'chase', 6.4, 3.2, 2.8), (.26, 'side', None, 1, -.6, 2.2, 52), (.38, 'fly', 6.8, 5.6, 2.4)],
      8: [(.38, 'chase', 6.2, 2.2, 3.2, 0, 54), (.24, 'front', 6.6, 1.5, .4), (.38, 'fly', 6.4, 4.4, 2.8)],
      9: [(.40, 'fly', 8.4, 4.2, 4, 52), (.22, 'side', None, 1, -1.2, 1.2, 50), (.38, 'chase', 7.0, 2.4, 3.5, 0, 52)],
      10: [(.14, 'side', 1484, 1, -.9, 2.0, 56), (.86, 'chase', 5.8, 1.9, 3.2, 0, 61, 5.2, 1.65)],
      11: [(.36, 'chase', 7.0, 3.7, 3), (.26, 'front', 7.0, 2.0, .5), (.38, 'fly', 7.6, 6.2, 2.8)]}
class Zone:
    def __init__(s, k):
        s.k, s.n = k, f'L2{k:02d}'; s.a, s.b = CUT[k - 1], CUT[k]; s.F = s.b - s.a; s.t = np.arange(s.F) / 30; s.T = s.t + s.a / 30; s.y0, s.y1 = Z[k - 1], Z[k]; s.g = np.random.default_rng(300 + k); m = s.m = Mesh(); std_mats(m, 3.4); papers(m); sk = SKY[k]
        bl.start(s.F, 1920, 1080, exposure=sk[7], bloom=.30 if k < 6 else .38, thr=1.2); m.mat('ice9', lin('#14486e'), .09, tex=12, p=(.62,), c2=lin('#3a86ae')); m.mat('ginger', lin('#a85a24'), .02, tex=16); m.mat('icing', lin('#fbfaf6'), .04); m.mat('fluff', lin('#fbfaf6'), 0); m.mat('hatm', (1, 1, 1), 0, tex=14, p=(.05,)); m.mat('cave', lin('#8fcdf0'), .05, tex=11, p=(.3,)); m.mat('cry', (.2, .5, .8), .06, emis=(.22, .58, .90), gather=1); m.mat('lamp', (1, .8, .5), .03, emis=(3.4, 1.9, .6), gather=1); m.mat('brick', lin('#a3402c'), 0, tex=6, p=(.30, .10), c2=lin('#d9c8b4'))
        for n, col in (('gr', '#e0202c'), ('gg', '#1fae4a'), ('gy', '#ffc22e'), ('gp', '#ff6fb0'), ('gb', '#3b8cf0')): m.mat(n, lin(col), .07, rough=.12)
        m.mat('swirl', WHITE, .07, tex=13, p=(6, .55), c2=RED); m.mat('swirlg', WHITE, .07, tex=13, p=(6, .55), c2=GREEN); s.dyn = []; s.keep = []; f0 = 0
        for w, kind, *a in SH.get(k, []):          # keep the side cameras' view clear
            n = s.F * w / sum(x[0] for x in SH[k])
            if kind == 'side': s.keep.append((a[0] if a[0] is not None else float(FOC[s.a + int(f0 + n / 2)]), a[1]))
            f0 += n
    def ter(s, lo=34, hi=120, mat='snow', ds=.36):
        ya, yb = s.y0 - lo, min(s.y1 + hi, Y[-1] - 2); ys = np.arange(ya, yb, ds); u = np.r_[-np.geomspace(9.4, 120, 24)[::-1], np.arange(-9, 9.01, .30), np.geomspace(9.4, 120, 24)]; X = at(c.CX, ys)[:, None] + u; YY = np.repeat(ys[:, None], len(u), 1); V = np.stack([X, YY, height(X, YY)], -1); i = np.arange(V.shape[0] * V.shape[1]).reshape(V.shape[:2]); T = np.concatenate([np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:]], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 3)])
        e = 1e-2; gx = (height(X + e, YY) - height(X - e, YY)) / (2 * e); gy = (height(X, YY + e) - height(X, YY - e)) / (2 * e); N = np.stack([-gx, -gy, np.ones_like(gx)], -1); s.ya, s.yb = ya, yb
        if mat != 'snow':        # ice inside the banks of the lake
            uu = np.abs(u) < 7.9; iny = (YY > 1347) & (YY < 1466); q = (iny & uu[None]).ravel(); tq = q[T].all(1); Ro = V.reshape(-1, 3); s.m.add(Ro, N.reshape(-1, 3), T[~tq], 'snow'); s.m.add(Ro, N.reshape(-1, 3), T[tq], mat, np.full((len(Ro), 2), 9.0))
        else: s.m.add(V, N, T, 'snow')
        for a, d, h_, w in [(s.g.uniform(-2.9, -.25), s.g.uniform(230, 420), s.g.uniform(70, 150), s.g.uniform(60, 120)) for _ in range(9)] + [(s.g.uniform(.25, 2.9), s.g.uniform(230, 420), s.g.uniform(70, 150), s.g.uniform(60, 120)) for _ in range(9)]:
            y = s.y1 + d * math.cos(a) * 1.0; x = d * math.sin(a); n = 26; q = np.linspace(0, 2 * math.pi, n, endpoint=False); rr = w * (1 + .22 * s.g.normal(size=n)); z0 = at(c.ZC, min(y, Y[-1])) - 20; ring = [np.stack([x + rr * f * np.cos(q + .1 * j), y + rr * f * np.sin(q + .1 * j), z0 + h_ * (1 - f) ** 1.25 + s.g.normal(0, 3.5, n) * (j > 0)], 1) for j, f in enumerate((1, .72, .46, .22, .03))]; VV = np.concatenate(ring); T = [t for j in range(4) for i in range(n) for t in ((j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n), (j * n + i, (j + 1) * n + (i + 1) % n, (j + 1) * n + i))]; s.m.add(VV, None, T, 'snowcap')
    def trees(s, n=60, lit=.3, near=1.6, far=34, hs=(3.0, 6.2), snow=.8, power=.10, clear=()):
        T = []; k = 0
        while len(T) < n and k < 20000:
            k += 1; y = s.g.uniform(s.y0 - 22, min(s.y1 + 75, c.YE + 25)); sd = s.g.choice((-1, 1)); o = near + (far - near) * s.g.random() ** 1.7; u = sd * (at(c.HW, y) + 1.4 + o)
            if any(math.hypot(y - a, u - b) < 2.6 for a, b, _ in T) or any(abs(y - a) < q and (b == 0 or b * u > 0) and abs(u) < w for a, b, q, w in clear): continue
            if any(abs(y - a) < 9 and b * u > 0 and o < 9 for a, b in s.keep): continue
            T.append((y, u, o))
        for j, (y, u, o) in enumerate(T):
            L = j < n * lit * 1.4 and o < 16; h = s.g.uniform(*hs) * (1 + .012 * o); tree(s.m, P(y, u, -.12), h, h * .34, 500 + j, .40 if o < 12 else .24, snow, star=bool(L and j % 2 == 0), needles=o < 5, lights=int(26 * h) if L else 0, bulb_r=.045, power=power, reach=2.2, orn=int(5 * h) if L else 0, orn_r=.11, trunk=True)
    def side(s, y, sd, o): return sd * (at(c.HW, y) + 1.3 + o)
    def poles(s, step=8.5, h=2.3, a=None, b=None, sag=.45, power=.09):
        """Candy cane lamp posts along both edges, with string lights between them."""
        for sd in (-1, 1):
            pts = []
            for y in np.arange(a or s.y0 - 16, b or min(s.y1 + 50, 2030), step): p = P(y, sd * (at(c.HW, y) + 1.25)); s.m.tube([p - (0, 0, .2), p + (0, 0, h)], .055, 'candy', 10, uvs=(1, .8)); s.m.sphere(p + (0, 0, h + .07), .11, 'goldm', 14); pts.append(p + (0, 0, h - .06))
            garland(s.m, pts, sag, 14, .018, bulb_r=.05, power=power, reach=2.2)
    def crowd(s, n=14):
        for j in range(int(n * 2.4)):
            y = s.g.uniform(s.y0 - 4, s.y1 + 20); sd = s.g.choice((-1, 1)); sd = -sd if any(abs(y - a) < 8 and b == sd for a, b in s.keep) else sd; o = s.g.uniform(.7, 3.4); p = P(y, s.side(y, sd, o), -.06); T, N = frame(y); f = math.atan2(-sd * N[1], -sd * N[0])
            if j % 6 == 0: snowman(s.m, p, s.g.uniform(.8, 1.1), f, scarf=('red', 'green', 'gold')[(j // 6) % 3])
            elif j % 6 == 1: [candy_cane(s.m, p + (q * .35 * N[0], q * .35 * N[1], -.1), 1.9, .085, f + (0 if q > 0 else math.pi), mat='candy' if j % 4 == 1 else 'candyg') for q in (-1, 1)]; s.m.sphere(p + (0, 0, 1.0), .20, 'redm', 18)
            elif j % 6 == 2: h = s.g.uniform(1.6, 2.4); tree(s.m, p, h, h * .36, 700 + j, .45, .5, star=True, lights=60, bulb_r=.034, orn=12, orn_r=.075, power=.05, reach=1.6, needles=False)
            elif j % 6 in (3, 5): a = s.g.uniform(.6, 1.0); gift(s.m, p, (a, a, a * .85), *PAPERS[j % 7], R=rotz(s.g.uniform(0, 3)), snowtop=.06); b = a * .6; gift(s.m, p + (a * .9, .2, 0), (b, b, b), *PAPERS[(j + 3) % 7], R=rotz(s.g.uniform(0, 3)))
            else: r = s.g.uniform(.45, .85); s.m.sphere(p + (0, 0, r * .8), r, ('redm', 'goldm', 'greenm', 'silverm')[j % 4], 40); s.m.lathe([(r * .2, 0), (r * .2, r * .2), (0, r * .22)], 'goldm', 16, p + (0, 0, r * 1.75))
    def obs(s):
        """Draws every obstacle within sight."""
        m = s.m; O = [o for o in c.obstacles() if s.ya + 6 < o['y'] < s.yb]; OM = ['redm', 'goldm', 'greenm', 'silverm', 'redm']; Gm = ['gr', 'gg', 'gy', 'gp', 'gb']
        for o in O:
            p, k, y = o['p'], o['k'], o['y']; T, N = frame(y); f = math.atan2(-T[1], -T[0])
            if k in ('gate', 'pole'):
                m.tube([p - (0, 0, .2), p + (0, 0, 1.75)], .085, 'candy' if o['col'] in ('red', 0, 2, 4) else 'candyg', 12, uvs=(1, .9)); m.sphere(p + (0, 0, 1.80), .13, 'goldm', 14)
                if k == 'gate' and o['side'] == 1: a = np.array([P(y, o['pair'] - .95)[0], y, max(p[2], P(y, o['pair'] - .95)[2]) + 1.05]); b = np.array([p[0], y, max(p[2], P(y, o['pair'] - .95)[2]) + 1.05]); m.quad(a, b - a, (0, 0, .5), o['col'], .2); m.quad(b + (0, .01, 0), a - b, (0, 0, .5), o['col'], .2); star5(m, (a + b) / 2 + (0, -.03, .25), .19, 'white', .1); m.bulbs.append([*((a + b) / 2 + (0, -.8, .8)), 3, .10, .08, .05, 0])
                if k == 'pole': wreath(m, p + (-T[0] * .13, -T[1] * .13, 1.35), .24, f, n=26)
            elif k == 'orn':
                r = o['r']; q = p + (0, 0, r * .86); m.sphere(q, r, OM[o['col']], 56); m.lathe([(r * .2, 0), (r * .2, r * .2), (0, r * .22)], 'goldm', 20, q + (0, 0, r * .96)); m.tube([q + (r * .13 * math.cos(a), 0, r * 1.30 + r * .13 * math.sin(a)) for a in np.linspace(0, 6.283, 15)], r * .035, 'goldm', 6, cap=False, closed=True)
                if o['col'] % 2 == 0: m.tube([q + (1.004 * r * math.cos(a), 1.004 * r * math.sin(a), 0) for a in np.linspace(0, 6.283, 49)], r * .06, 'white', 8, cap=False, closed=True)
            elif k == 'gift': gift(m, p - (0, 0, .1), (o['s'], o['s'], o['h'] + .1), *PAPERS[o['col'] % 7], R=rotz(o['rot']), snowtop=.05)
            elif k == 'snowman': snowman(m, p - (0, 0, .04), o['s'], f, scarf=('red', 'green', 'gold')[o['col'] % 3])
            elif k == 'mint': r = o['r']; m.lathe([(r * .96, -.1), (r, .0), (r, .98), (r * .94, 1.05)], 'candy' if o['col'] else 'candyg', 48, p, uvs=(4, .0)); m.disc(p + (0, 0, 1.05), r * .95, 'swirl' if o['col'] else 'swirlg', 48, seg=.1); m.bulbs.append([*(p + (0, 0, 1.9)), 3.2, .30, .22, .14, 0])
            elif k == 'gum': r = o['r']; m.sphere(p + (0, 0, .12), r, Gm[o['col']], 36, sc=(1, 1, 1.05)); m.bulbs.append([*(p + (0, -.4, 1.2)), 2.6, .10, .08, .05, 0])
            elif k == 'ice': m.lathe([(o['r'] * 1.1, -.2), (o['r'], .2), (o['r'] * .55, 1.0), (.02, o['h'] + .7)][::1], 'cry', 7, p, smooth=False); m.bulbs.append([*(p + (0, 0, 1.2)), 5, .35, .60, .80, 0])
            elif k == 'tree': h = o['h']; tree(m, p - (0, 0, .08), h, h * .36, 900 + o['col'], .6, .55, star=True, lights=70, bulb_r=.034, orn=14, orn_r=.075, power=.05, reach=1.6)
            elif k == 'spin':
                m.lathe([(.50, -.1), (.52, .1), (.44, .5), (.36, .78), (.2, .98), (0, 1.04)], Gm[o['col'] % 5], 40, p); i = m.begin(); q0 = p + (0, 0, .42)
                for j in range(o['arms']): b = 2 * math.pi * j / o['arms']; d = np.array([math.cos(b), math.sin(b), 0]); m.tube([q0 + d * .3, q0 + d * o['r']], .13, 'candy', 14, uvs=(1, .9)); m.sphere(q0 + d * o['r'], .19, 'goldm', 20)
                m.end(); A = np.stack([rotz(v) for v in c.spin_angle(o, s.T)]); s.dyn.append((i, q0 - np.einsum('nij,j->ni', A, q0), A)); m.bulbs.append([*(p + (0, 0, 2.6)), 6, .55, .42, .28, 0])
            elif k == 'puck':
                r = o['r']; q = p + (0, 0, .62); i = m.begin(); m.sphere(q, r, OM[o['col'] % 5], 52); m.lathe([(r * .2, 0), (r * .2, r * .2), (0, r * .22)], 'goldm', 20, q + (0, 0, r * .96)); m.tube([q + (1.004 * r * math.cos(a), 1.004 * r * math.sin(a), 0) for a in np.linspace(0, 6.283, 49)], r * .06, 'white', 8, cap=False, closed=True); m.end(); u = o['am'] * np.sin(.9 * s.T + o['ph']); s.dyn.append((i, np.c_[N[0] * u, N[1] * u, 0 * u], None))
    def hats(s):
        """A bobble hat for every racer, riding on top while the marble rolls under it."""
        m = s.m; s.h0 = P((s.y0 + s.y1) / 2, 0, 1.6); s.hi = []; k = R / .165
        for i in range(NM):
            col = np.array(lin(HAT[i])); s.hi.append(m.begin()); m.tube([s.h0 + k * np.array([.142 * math.cos(q), .142 * math.sin(q), .098]) for q in np.linspace(0, 2 * math.pi, 29)], .032 * k, 'fluff' if i != 6 else 'red', 10, cap=False, closed=True); m.lathe([(.148 * k, .10 * k), (.140 * k, .15 * k), (.108 * k, .20 * k), (.06 * k, .235 * k), (0, .245 * k)], 'hatm', 28, s.h0, vc=col, uvs=(.9, 1)); m.sphere(s.h0 + (0, 0, .272 * k), .050 * k, 'fluff' if i != 6 else 'red', 16); m.end()
    def go(s, shots, spray=1.0, snow=1.0, extra=None, lamp=None):
        m, F = s.m, s.F; s.hats(); parts = bl.finish_mesh(m); sk = SKY[s.k]; bl.world(sk[0], sk[1], sk[2], aurora=sk[3] or None, strength=1.0); bl.light('SUN', sk[4], (0, 0, 0), sk[5], sk[6], .10)
        for i, L, A in s.dyn: bl.animate(parts[i], loc=L, rot=A)
        p, q = pos[s.a:s.b], quat[s.a:s.b]; pp = pos; v = np.gradient(gs3(pos, .12), 1 / 30, axis=0); vv = v[s.a:s.b]; ang = np.zeros((F, NM))
        for i in range(NM):
            h = np.unwrap(np.arctan2(v[:, i, 1], v[:, i, 0])); sp = np.linalg.norm(v[:, i, :2], axis=1); h = np.interp(np.arange(len(h)), np.nonzero(sp > 1.0)[0], h[sp > 1.0]) if (sp > 1).any() else h * 0 + math.pi / 2; h = gs(h, .18); a = h[s.a:s.b]; tr = np.clip(-np.gradient(h)[s.a:s.b] * 30 * .10, -.5, .5); up = np.clip(vv[:, i, 2] * .02, -.25, .3); A = np.stack([rotz(x) @ rotx(-y) @ roty(.10 - z) for x, y, z in zip(a, tr, up)]); bl.animate(parts[s.hi[i]], loc=p[:, i] - np.einsum('nij,j->ni', A, s.h0), rot=A)
        bl.marbles(s.n, p, R, [MCOL[r[1]] for r in RACER], [r[0] for r in RACER], [MCOL[r[2]] for r in RACER], q)
        # snow kicked up behind the marbles, plus falling flakes
        gr = height(p[..., 0], p[..., 1]); on = p[..., 2] - gr < R + .10; acc = np.linalg.norm(np.gradient(vv[..., :2], 1 / 30, axis=0), axis=-1); sp = np.linalg.norm(vv, axis=-1); h2 = np.random.default_rng(s.k); live = []; po, pd = [0], []; lum = np.array(sk[1]) * .55 + np.array(sk[6]) * sk[5] * .16 + .05; lum = lum / max(1, lum.max() / .95); lum = .45 * lum + .55 * lum.max()
        for f in range(F):
            for i in range(NM):
                if on[f, i] and sp[f, i] > 2 and spray:
                    land = f > 2 and not on[f - 2, i]; n = int(min(9, spray * (1.8 + acc[f, i] * .16)) + h2.random()) + (22 if land else 0)
                    for _ in range(n): d = vv[f, i] * -.10 + h2.normal(0, .55 + .5 * land, 3); d[2] = abs(d[2]) * 1.5 + h2.uniform(.3, 1.6 + 1.6 * land); live.append((f, np.r_[p[f, i, :2] + h2.normal(0, .13, 2), gr[f, i] + .03], d, h2.uniform(.012, .038)))
            live = [l for l in live if f - l[0] < 24]; rows = [(*(l[1] + l[2] * ((f - l[0]) / 30) - (0, 0, 3.4 * ((f - l[0]) / 30) ** 2)), l[3] * (1 - ((f - l[0]) / 24) ** 2), *lum, 1) for l in live]
            if extra: rows += extra(f)
            pd += rows; po.append(len(pd))
        bl.st['poff.i32'] = np.array(po, np.int32); bl.st['pdat.f32'] = np.array(pd if pd else np.zeros((1, 8)), np.float32).reshape(-1, 8); bl.snowfall((0, 0, 4), (16, 16, 16), int(1500 * snow) + 1, .016, bright=float(np.clip(lum.mean() * 1.2, .25, .9)))
        if lamp:             # a soft light that travels with the pack, up and behind it
            c_ = s.tgt(np.arange(F)); k = SMO(1488, 1500, c_[:, 1]) * (1 - SMO(1640, 1652, c_[:, 1])); L = np.zeros((F, 2, 8), np.float32); L[:, 0, :3] = c_ + (0, -2.6, 2.3); L[:, 1, :3] = c_ + (0, 1.5, 2.6); L[:, :, 3] = lamp[0]; L[:, :, 4:7] = np.array(lamp[1])[None, None] * k[:, None, None]; bl.st['pl.f32'] = L
        cam, look, fov = np.zeros((F, 3)), np.zeros((F, 3)), np.zeros(F); tot = sum(w for w, *_ in shots); f0 = 0
        for j, (w, kind, *a) in enumerate(shots):
            f1 = F if j == len(shots) - 1 else f0 + int(round(F * w / tot)); f = np.arange(f0, f1); q_ = (f - f0) / max(1, f1 - f0 - 1); cam[f], look[f], fov[f] = getattr(s, 'c_' + kind)(f, q_, *a); f0 = f1
        bl.st['vig'] = .24; bl.camera(cam, look, fov, F=F); bl.save('', s.n)
    def tgt(s, f, dz=.45, w=.5, s_=.35):
        """Where the pack is: a smooth point between the path and the marbles themselves."""
        a = f + s.a; y = FOC; near = np.exp(-.5 * ((yv - FOC[:, None]) / 7) ** 2) + 1e-6; x = np.stack([gs((pos[:, :, k] * near).sum(1) / near.sum(1), s_) for k in range(3)], 1); return x[a] + (0, 0, dz - R)
    def c_chase(s, f, q, D=5.8, h=2.4, ahead=2.8, u=0.0, fov=48, D2=None, h2=None):
        a = f + s.a; D = D + ((D2 or D) - D) * q; h = h + ((h2 or h) - h) * q; y = FOC[a] - D; x = at(gs(c.CX, .35), y) * 1.0 + u; base = gs(np.array([max(height(x_, y_ + d) for d in (-.6, 0, .8, 1.6)) for x_, y_ in zip(x, y)]), .30) if len(f) > 60 else height(x, y); T = s.tgt(f); cam = np.c_[x, y, np.maximum(base + h, T[:, 2] + h * .55)]; cam[:, 0] = cam[:, 0] * .72 + (T[:, 0] - (T[:, 0] - x) * .35) * .28; T = T + np.c_[(at(c.CX, FOC[a] + ahead) - at(c.CX, FOC[a])), 0 * y + ahead, gs(at(c.ZC, FOC + ahead) - at(c.ZC, FOC), .55)[a] * .8]; return cam, T, np.full(len(f), fov)
    def c_front(s, f, q, D=7.5, h=1.7, u=.6, fov=44):
        a = f + s.a; y = LEAD[a] + D; x = at(c.CX, y) + u * at(c.HW, y) * .5; b = height(x, y); b = gs(b, .3) if len(f) > 60 else b; T = s.tgt(f); return np.c_[x, y, np.maximum(b + h, b + .6)], T + np.c_[0 * y, 0 * y + .5, 0 * y], np.full(len(f), fov)
    def c_side(s, f, q, y=None, u=1, o=1.8, h=2.0, fov=46, slide=0.0):
        a = f + s.a; y = FOC[a][len(f) // 2] if y is None else y; yy = y + slide * (q - .5); C = np.array([P(v, s.side(v, u, o), h) for v in yy]); return C, s.tgt(f), np.full(len(f), fov)
    def c_fly(s, f, q, D=9, h=7.5, ahead=4, fov=48, u=0):
        a = f + s.a; y = FOC[a] - D; T = s.tgt(f); x = at(gs(c.CX, .6), y) * .6 + T[:, 0] * .4 + u; return np.c_[x, y, T[:, 2] + h], T + np.c_[at(c.CX, FOC[a] + ahead) - at(c.CX, FOC[a]), 0 * y + ahead, 0 * y - .3 * ahead * .3], np.full(len(f), fov)
    def c_fix(s, f, q, a0, a1, l0, l1, fov=48): e = (q * q * (3 - 2 * q))[:, None]; return np.asarray(a0) + (np.asarray(a1) - np.asarray(a0)) * e, np.asarray(l0) + (np.asarray(l1) - np.asarray(l0)) * e, np.full(len(f), fov)
    def c_win(s, f, q, pw): W = gs3(pw[:, None], .3)[f, 0]; a = np.radians(68 + 40 * q); d = 4.6 - .9 * q; return W + np.c_[d * np.cos(a), d * np.sin(a), 1.35 - .25 * q], W + np.c_[0 * q, 0 * q, .75 - .1 * q], np.full(len(f), 46)
    def c_mix(s, f, q, a0, fov=44, zoom=0): C = np.tile(np.asarray(a0, float), (len(f), 1)); return C, s.tgt(f), fov - zoom * q
def gs3(v, s_): return np.stack([np.stack([gs(v[:, i, k], s_) for k in range(3)], 1) for i in range(v.shape[1])], 1)
def arch(m, y, h=3.6, r=.13, mat='candy', lights=True, over=.9, wr=True):
    a, b = P(y, -(at(c.HW, y) + over)), P(y, at(c.HW, y) + over); q = np.linspace(0, math.pi, 27); z = max(a[2], b[2]); pts = [np.array([(a[0] + b[0]) / 2 - (b[0] - a[0]) / 2 * math.cos(v), y, a[2] + (b[2] - a[2]) * (.5 - .5 * math.cos(v)) - .3 + (h + .3) * math.sin(v) ** .7]) for v in q]; m.tube(pts, r, mat, 14, uvs=(1, .8))
    if lights:
        for i in range(1, 26): m.bulb(pts[i] + (0, -r * 1.2, -.02), XLIGHTS[i % 4], .055, .11, 2.6)
    return pts
def z1():
    s = Zone(1); m = s.m; s.ter(lo=52); s.trees(74, .28, clear=((c.YS, 0, 9, 9),)); s.poles(9, a=22); s.crowd(16); s.obs()
    pts = arch(m, c.YS + .9, 3.7, .17, over=.55); T, N = frame(c.YS); wreath(m, pts[13] + (0, -.25, -.05), .55, -math.pi / 2); wreath(m, pts[13] + (0, .25, -.05), .55, math.pi / 2); p = P(c.YS, 0)      # the start gate
    cabin(m, P(-13, 8.4), 3.4, 3.0, 2.0, -.35); cabin(m, P(-9, -9.2), 3.2, 2.8, 1.9, .25); tree(m, P(-4, 7.6, -.1), 5.2, 1.7, 77, .9, .6, lights=170, orn=34, bulb_r=.05, orn_r=.12, power=.09); tree(m, P(-3, -7.4, -.1), 4.8, 1.6, 78, .9, .6, lights=160, orn=34, bulb_r=.05, orn_r=.12, power=.09); [snowman(m, P(y, u, -.05), sc, math.pi / 2 - .2 * u / abs(u), scarf=q) for y, u, sc, q in ((1.5, 4.9, 1.0, 'red'), (3.8, 5.4, .85, 'green'), (1.8, -4.9, 1.0, 'green'), (4.4, -5.3, .85, 'red'))]
    i = m.begin(); q = p + (0, 0, .4); m.tube([q + (-3.5, 0, -.02), q + (3.5, 0, -.02)], .085, 'candy', 14, uvs=(1, .8)); [m.sphere(q + (x, 0, -.02), .15, 'goldm', 18) for x in (-3.5, 3.5)]; m.end(); dz = -3 * np.clip((s.T - 4.0) / .12, 0, 1); s.dyn.append((i, np.c_[0 * dz, 0 * dz, dz], None))
    g0 = P(c.YS + 6.5, 1.4, 1.55); g1 = P(c.YS + 4.6, .5, 1.0); L = P(c.YS - 1, 0, .55); w = 4.6 / DURS[0]; s.go([(w, 'fix', P(c.YS + 9, 3.2, 2.4), g1, L + (0, 0, .5), L, 46), (.24, 'chase', 5.8, 2.5, 3.4, 0, 50), (.22, 'side', None, 1, 2.3, 3.0, 44), (.30, 'chase', 5.4, 2.1, 2.6)]); return s
def z2(): s = Zone(2); s.ter(); s.trees(64, .28); s.poles(11); s.crowd(12); s.obs(); s.go(SH[2]); return s
def z3(): s = Zone(3); s.ter(); s.trees(64, .28); s.poles(11); s.crowd(8); s.obs(); s.go(SH[3]); return s
def z4():
    s = Zone(4); m = s.m; s.ter(ds=.20); s.trees(60, .28); s.poles(11); s.crowd(10); s.obs()
    for j, (yj, h, dr) in enumerate(c.JUMPS[:3]):          # each kicker is the top of a giant present
        T, N = frame(yj); w = at(c.HW, yj) + 1.5; top = float(at(c.ZC, yj - .3)); bot = float(at(c.ZC, yj + .3)) - .6; mt, rb = PAPERS[(j * 2) % 7]; x = float(at(c.CX, yj)); m.box((x, yj - .42 + .30, (top + bot) / 2 - .10), (w, .36, (top - bot) / 2 - .02), mt, .15, bevel=.03); m.box((x, yj + .25, (top + bot) / 2 - .10), (.34, .012, (top - bot) / 2 - .02), rb, .2); m.box((x, yj + .24, (top + bot) / 2), (w, .012, .26), rb, .2)
        for sx in (-1, 1): p = np.array([x + sx * (w - .3), yj - .2, top + .2]); [ribbon(m, [p + rotz(a) @ np.array([.55 * (.5 - .5 * math.cos(q)), 0, .32 * math.sin(q) + .22]) for q in np.linspace(0, 6.283, 17)], .12, rb, rotz(a) @ np.array([0, 1., 0])) for a in (.6, 2.5, 3.8, 5.7)]
    yj = c.JUMPS[1][0]; s.go(SH[4]); return s
def z5(): s = Zone(5); s.ter(ds=.25); s.trees(62, .32); s.poles(11); s.crowd(8); s.obs(); s.go(SH[5]); return s
def z6():
    s = Zone(6); s.ter(); s.trees(56, .4); s.crowd(8); s.obs(); [arch(s.m, y, 3.7, .15, 'candy' if j % 2 else 'candyg') for j, y in enumerate(np.arange(840, 1040, 7.5))]; s.go(SH[6]); return s
def z7(): s = Zone(7); s.ter(); s.trees(60, .42); s.poles(10); s.crowd(8); s.obs(); s.go(SH[7]); return s
def z8():
    s = Zone(8); m = s.m; s.ter(); s.trees(40, .4, near=9); s.obs(); g = s.g
    for j, y in enumerate(np.arange(1160, 1352, 8.4)):
        for sd in (-1, 1):
            y_ = y + (3.6 if sd > 0 else 0); w = g.uniform(3.0, 4.0); o = 3.4 + g.uniform(0, .7); T, N = frame(y_); f = math.atan2(-sd * N[1], -sd * N[0]); cabin(m, P(y_, s.side(y_, sd, o), -.15), w, 2.8, g.uniform(1.8, 2.6), f, 'ginger', door=('red', 'green')[j % 2], trim='icing')
            q = P(y_ + 4.0, s.side(y_, sd, .15)); m.tube([q - (0, 0, .2), q + (0, 0, 1.9)], .05, 'candy' if j % 2 else 'candyg', 10, uvs=(1, .9)); m.box(q + (0, 0, 2.08), (.13, .13, .18), 'lamp', .3); m.lathe([(.22, 0), (.16, .10), (.03, .2), (0, .21)], 'snowcap', 14, q + (0, 0, 2.26)); m.bulbs.append([*(q + (-sd * .4, 0, 2.0)), 7, .95, .55, .20, 0])
            for u in (.3, .55): z = P(y_ - 1.6 + 3 * u, s.side(y_, sd, .55)); m.sphere(z + (0, 0, .14), .24, ('gr', 'gg', 'gy', 'gp', 'gb')[int(g.integers(5))], 20)
        if j % 2 == 0: a, b = P(y, s.side(y, -1, 1.6), 5.4), P(y + 2, s.side(y, 1, 1.6), 5.4); garland(m, [a, b], .7, 18, .018, bulb_r=.055, power=.11, reach=2.8)
    s.go(SH[8]); return s
def z9():
    s = Zone(9); m = s.m; s.ter(mat='ice9'); s.trees(60, .5, near=2.4); s.crowd(12); s.obs(); [cabin(m, P(y, u, -.2), 3.6, 3.0, 2.0, f) for y, u, f in ((1385, 15, 2.9), (1432, -15.5, .3), (1472, 14, -2.6))]; s.poles(9, power=.12); s.go(SH[9]); return s
def z10():
    s = Zone(10); m = s.m; s.ter(hi=60); s.trees(26, .4); s.obs(); g = s.g; ys = np.arange(1494, 1648, .7); K = 27; q = np.linspace(-.18, math.pi + .18, K); V = []
    nz = g.normal(0, 1, (len(ys), K)); nz = (nz + np.roll(nz, 1, 0) + np.roll(nz, 1, 1)) / 1.7
    for i, y in enumerate(ys): w = at(c.HW, y) + 1.55; o = P(y, 0); k = math.sqrt(1 + at(c.S1, y) ** 2); rr = 1 + .055 * nz[i]; V.append(np.stack([o[0] - w * k * np.cos(q) * rr, np.full(K, y), o[2] + .3 + 4.0 * np.sin(q) * rr], 1))
    V = np.array(V); i = np.arange(len(ys) * K).reshape(len(ys), K); T = np.concatenate([np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:]], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 3)]); m.add(V, None, T, 'cave')
    for j in range(230):     # icicles and glowing crystals
        a, b = int(g.integers(2, len(ys) - 2)), int(g.integers(5, K - 5)); p = V[a, b]; L = g.uniform(.25, .9); m.lathe([(.002, -L), (.05 * L + .02, -L * .35), (.10 * L + .03, .06)], 'cave' if j % 3 else 'cry', 7, p, smooth=False)
    for j, y in enumerate(np.arange(1497, 1646, 5.2)):
        sd = (-1) ** j; p = P(y, sd * (at(c.HW, y) + .55), .15)
        for k in range(4): d = norm(np.array([-sd * g.uniform(.0, .5), g.uniform(-.5, .5), 1.0])); L = g.uniform(.5, 1.25); fr = frame_from(d); m.lathe([(.12, 0), (.14, L * .7), (.01, L)], 'cry', 6, p + (g.uniform(-.2, .2), g.uniform(-.25, .25), 0), fr, smooth=False)
        m.bulbs.append([*(p + (-sd * .5, 0, 1.0)), 7, .55, .90, 1.15, 0])
        if j % 2 == 0: garland(m, [V[min(len(ys) - 1, int((y - 1494) / .7))][5] - (0, 0, .15), V[min(len(ys) - 1, int((y - 1494) / .7))][K // 2] - (0, 0, .15), V[min(len(ys) - 1, int((y - 1494) / .7))][K - 6] - (0, 0, .15)], .18, 10, .014, bulb_r=.045, power=.07, reach=2.2)
    s.go(SH[10], snow=.05, lamp=(8.5, (.34, .34, .35))); return s
def z11(): s = Zone(11); s.ter(); s.trees(70, .7, near=.5, power=.08); s.obs(); s.poles(12); s.go(SH[11]); return s
def z12():
    s = Zone(12); m = s.m; s.ter(hi=60, ds=.25); s.trees(56, .5, near=2.2, clear=((2062, 0, 34, 11),)); s.obs(); s.poles(8, b=2046, power=.11); s.crowd(14); g = s.g; yj, h, dr = c.JUMPS[3]
    T, N = frame(yj); w = at(c.HW, yj) + 1.5; top, bot, x = float(at(c.ZC, yj - .3)), float(at(c.ZC, yj + .3)) - .6, float(at(c.CX, yj)); m.box((x, yj - .12, (top + bot) / 2 - .10), (w, .36, (top - bot) / 2 - .02), 'p_red', .15, bevel=.03); m.box((x, yj + .25, (top + bot) / 2 - .10), (.4, .012, (top - bot) / 2 - .02), 'goldm', .2); m.box((x, yj + .24, (top + bot) / 2), (w, .012, .32), 'goldm', .2)
    q = np.array([x, yj + 6.5, top + 2.0]); wreath(m, q, 3.3, -math.pi / 2, n=74, lights=64, seed=4)           # the giant wreath they fly through
    for sx in (-1, 1): m.tube([q + (sx * 3.5, 0, -8), q + (sx * 3.5, 0, .3)], .15, 'candy', 14, uvs=(1, .8))
    pts = arch(m, YF, 4.6, .26, over=1.0); F_ = P(YF, 0); hw = at(c.HW, YF) + 1.0; m.mat('chk', (.02, .02, .02), .04, tex=15, p=(.36,), c2=WHITE); X0 = float(at(c.CX, YF)); m.box((X0, YF, F_[2] + 3.75), (hw * .80, .07, .54), 'chk', .18); m.box((X0, YF, F_[2] + 4.34), (hw * .82, .10, .06), 'goldm', .3); m.box((X0, YF, F_[2] + 3.18), (hw * .82, .10, .06), 'goldm', .3); star5(m, (X0, YF - .12, F_[2] + 5.0), .55, 'star'); n = 60; m.quad((X0 - hw, YF - .5, F_[2] + .02), (2 * hw, 0, 0), (0, 1.0, 0), 'chk', .15, fn=lambda V: height(V[..., 0], V[..., 1]) + .035 - F_[2] - .02)
    tz = P(2076, 0); tree(m, tz - (0, 0, .2), 13.0, 4.3, 7, 1.5, .5, lights=620, orn=130, bulb_r=.085, orn_r=.24, power=.26, reach=4); [gift(m, P(2069 + 1.2 * math.sin(j * 2.1), (j - 4.5) * 1.15, -.05), (a, a, a * .85), *PAPERS[j % 7], R=rotz(j * .7), snowtop=.05) for j, a in enumerate(g.uniform(.8, 1.5, 10))]
    for sx in (-1, 1):
        for j in range(9): p = P(YF - 3 + 5.0 * j, sx * (at(c.HW, YF - 3 + 5 * j) + 2.3 + .5 * (j % 2)), -.05); snowman(m, p, .9 + .15 * (j % 3), 0 if sx < 0 else math.pi, scarf=('red', 'green', 'gold')[j % 3])
    w0 = pos[int(fin.min()) + 60, WIN]; c0 = P(2045, 0, 3.0); i = m.begin(); m.lathe([(.24, .0), (.26, .02), (.25, .14), (.23, .14), (.22, .02)], 'goldm', 40, c0, smooth=False); [m.lathe([(.055, .12), (.035, .24), (0, .36)], 'goldm', 5, c0 + (.235 * math.cos(a), .235 * math.sin(a), 0)) for a in np.arange(7) * 2 * math.pi / 7]; [m.sphere(c0 + (.255 * math.cos(a), .255 * math.sin(a), .07), .033, ('redm', 'greenm')[k % 2], 12) for k, a in enumerate(np.arange(8) * math.pi / 4)]; [m.sphere(c0 + (.235 * math.cos(a), .235 * math.sin(a), .375), .032, 'goldm', 10) for a in np.arange(7) * 2 * math.pi / 7]; m.end()
    tf = int(fin.min()) - s.a; tc = tf + int(30 * 6.6); pw = pos[s.a:s.b, WIN]; u = np.clip((np.arange(s.F) - tc) / 26, 0, 1); z = 4.0 * (1 - u) ** 2 + .16 * np.abs(np.sin(np.clip((np.arange(s.F) - tc - 26) / 9, 0, 3) * math.pi)) * np.exp(-np.maximum(0, np.arange(s.F) - tc - 26) / 12); L = pw + np.c_[0 * z, 0 * z, z + R * 1.62] - c0; L[np.arange(s.F) < tc] = (0, 0, -900); s.dyn.append((i, L, None)); s.tc = tc
    g2 = np.random.default_rng(9); FW = [(tf + 6 + 27 * k + int(g2.integers(-5, 6)), np.array([X0 + g2.uniform(-15, 15), 2070 + g2.uniform(-4, 14), F_[2] + g2.uniform(12, 19)]) if tf + 6 + 27 * k < tc - 40 else np.array([X0 + g2.uniform(-13, 13), 2000 + g2.uniform(-10, 10), F_[2] + g2.uniform(8, 14)]), np.array([XLIGHTS[k % 3], XLIGHTS[(k + 1) % 4]])[g2.integers(0, 2, 120)], g2.normal(size=(120, 3))) for k in range(14)]
    def extra(f):
        rows = []
        for t0, C, cols, d in FW:
            a = (f - t0) / 30
            if -0.7 < a < 0: rows.append((C[0], C[1], C[2] + a * 14, .16, 1.6, 1.2, .6, 2))
            if 0 <= a < 1.9: d_ = d / np.linalg.norm(d, axis=1, keepdims=True) * (.75 + .25 * np.abs(d[:, :1])); e = (1 - math.exp(-2.2 * a)) * 6.2; b = (1 - a / 1.9) ** 1.2; X = C + d_ * e - (0, 0, 1.3 * a * a); rows += [(*x, .15, *(np.array(q_) * 2.4 * b), 2) for x, q_ in zip(X, cols)]
        if f >= tc + 24:
            a = (f - tc - 24) / 30; h3 = np.random.default_rng(3)
            for _ in range(60): v = h3.normal(0, 1, 3); v[2] = abs(v[2]); z_ = (h3.random() + a * .45) % 1; rows.append((*(pw[f] + v / np.linalg.norm(v) * (.5 + 1.5 * z_)), .05, *(np.array((1, .75, .3)) * 1.6 * math.sin(math.pi * z_) * min(1, a * 2)), 2))
        return rows
    D = s.F; j1 = int(np.argmax(FOC[s.a:s.b] >= yj - 13)); j2 = int(np.argmax(FOC[s.a:s.b] >= yj + 23)); f3 = int(np.argmax(FOC[s.a:s.b] >= YF - 26)); jb = int(np.argmax(FOC[s.a:s.b] >= 2025.5))
    s.go([(j1, 'chase', 6.6, 2.6, 3), (j2 - j1, 'side', yj + 22, 1, 2.4, 3.2, 54), (f3 - j2, 'chase', 6.6, 2.5, 3), (jb - f3, 'mix', P(YF + 5.0, 3.4, 1.5), 46, 6), (tc - 28 - jb, 'fix', P(2022.5, 0, 3.6), P(2031, 0, 2.7), P(2052, 0, 4.4), P(2056, 0, 3.8), 56), (D - tc + 28, 'win', pw)], extra=extra); return s
if __name__ == '__main__':
    k = int(sys.argv[1]); print('zones', [round(d, 1) for d in DURS], 'total', round(sum(DURS), 1), 'winner', WIN, flush=True) if len(sys.argv) < 3 else None
    if len(sys.argv) > 2:
        s = globals()[f'z{k}'](); print(s.n, 'frames', s.F, 'verts', len(np.concatenate([a[0] for a in s.m.st])), flush=True)
        if sys.argv[2] == 'pv': bl.preview(BUILD + f'/tmp/ski{k}.png', [max(1, int(float(x) * s.F)) for x in sys.argv[3].split(',')])
        if sys.argv[2] == 'render': bl.render(f'{OUT}/{s.n}.mp4'); print('DONE', s.n, flush=True)
