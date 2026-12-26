from common import *
# Last color left wins: a giant peppermint spins faster and faster over a snowy night until one marble is left. Carol of the Bells speeds up with it.
NAME = '04 Spinning Peppermint'; R = .13; SEED = int(os.environ.get('SEED', 1)); DUR0 = 31.0; WK = float(os.environ.get('WK', 1.6)); RL = float(os.environ.get('RL', 300)); NM = 120
F = int(DUR0 * FPS); g = np.random.default_rng(SEED); RD = 2.15; TEAM = ['red', 'green', 'gold', 'blue']; TEND = float(os.environ.get('TEND', 27.05))
GD = [(1.18 * math.cos(q), 1.18 * math.sin(q), .20) for q in np.radians([20, 92, 164, 236, 308])] + [(0, 0, .26)]     # gumdrops the marbles bounce off
def sim():
    s = Sim(F + 1); t = np.arange(F + 2) / FPS; w = WK * np.interp(t, [0, 1.0, 4, 10, 14, 18, 22, 26, 31, 40], [.0, .0, .60, .78, .92, 1.05, 1.2, 1.4, 1.8, 2.0]); sl = np.clip((t - TEND) / 1.6, 0, 1); sl = 1 - sl * sl * (3 - 2 * sl); w = w * sl; tilt = np.radians(np.interp(t, [0, 3, 8, 16, 24, 32], [0, 0, .9, 1.6, 2.2, 2.6])) * sl; ph = .9 * t + g.uniform(0, 6)
    ax = np.stack([np.cos(ph), np.sin(ph), 0 * ph], 1); Rt = np.stack([hop.rodr(a, np.array([q]))[0] for a, q in zip(ax, tilt)]); ang = np.cumsum(np.r_[0, w[:-1]]) / FPS; Rm = Rt @ np.stack([rotz(a) for a in ang])
    mv = s.mover(np.zeros((F + 2, 3)), Rm); s.prim('disc', (0, 0, -.16), (RD, .16), None, 6, mu=.55, e=.3, roll=RL, mover=mv); pts = []
    for x, y, r in GD: s.prim('ball', (x, y, .0), (r,), None, 5, mu=.2, e=.75, mover=mv)
    sp_ = .292; cand = [np.array([(i + .5 * (j % 2)) * sp_, j * sp_ * .866]) for i in range(-8, 9) for j in range(-9, 10)]
    cand = [p + g.uniform(-.008, .008, 2) for p in cand if np.hypot(*p) < RD - .16 and all(math.hypot(p[0] - x, p[1] - y) > q + R * 1.05 for x, y, q in GD)]; g.shuffle(cand); pts = cand[:NM]
    n = len(pts); col = np.array([i % 4 for i in range(n)]); g.shuffle(col)
    for i in range(n): s.add((pts[i][0], pts[i][1], R + .001), R, 0, v=(g.normal(0, .12), g.normal(0, .12), 0), zdie=-9)
    s.prim('box', (0, 0, -3.6), (9, 9, .5), None, 5, e=.05, roll=6); p, q, ev = s.run(110, wdamp=.3); p[0], q[0] = p[1], q[1]; return p, q, ev, col, w, tilt, Rm, ang
def alive(p, Rm):
    lz = np.einsum('fij,fmi->fmj', Rm[:len(p)], np.nan_to_num(p, nan=-9)); return (np.hypot(lz[..., 0], lz[..., 1]) < RD + .02) & (lz[..., 2] > -.05)

def crown(m, r=.13):
    m.tube([(r * math.cos(a), r * math.sin(a), 0) for a in np.linspace(0, 2 * math.pi, 29)], .022, 'goldm', 10, cap=False, closed=True); m.lathe([(r * .98, 0), (r * 1.06, .07)], 'goldm', 28)
    m.lathe([(r * 1.04, .07), (r * .96, 0)], 'goldm', 28)
    for k in range(6):
        a = k * math.pi / 3; d = np.array([math.cos(a), math.sin(a), 0]); q = np.array([-d[1], d[0], 0]); p = d * r * 1.05
        for s_ in (1, -1): m.add([p - q * .055 + (0, 0, .06), p + q * .055 + (0, 0, .06), p * 1.12 + (0, 0, .19)], None, [(0, 1, 2)[::s_]], 'goldm')
        m.sphere(p * 1.12 + (0, 0, .20), .022, 'redm' if k % 2 else 'greenm', 10); m.sphere(p + (0, 0, .03), .018, 'redm' if k % 2 == 0 else 'greenm', 8)
if __name__ == '__main__' and sys.argv[1] == 'search':
    for SEED in range(int(sys.argv[2]), int(sys.argv[3])):
        g = np.random.default_rng(SEED); p, q, ev, col, w, tilt, Rm, ang = sim(); a = alive(p, Rm); n = a.sum(1); c = [[int((a[f] & (col == k)).sum()) for k in range(4)] for f in range(0, F, 90)]; last = [next((f for f in range(F) if n[f] <= k), None) for k in (40, 20, 10, 5, 3, 2, 1, 0)]
        print(SEED, len(col), [None if x is None else round(x / FPS, 1) for x in last], 'win', TEAM[col[a[last[6]]][0]] if last[6] else '-', c[::2], flush=True)
elif __name__ == '__main__':
    mode = sys.argv[1]; p, q, ev, col, w, tilt, Rm, ang = sim(); p, q = p[:F], q[:F]; al = alive(p, Rm); n = al.sum(1); fl = next(f for f in range(F) if n[f] == 1); win = int(np.nonzero(al[fl])[0][0]); print('left', n[-1], 'last fall', fl / FPS, 'winner', TEAM[col[win]], 'marbles', len(col))
    if mode in ('build', 'pv', 'render'):
        m = Mesh(); std_mats(m, 3.0); papers(m); m.mat('mintd', lin('#fafcff'), .055, tex=13, p=(7, .42), c2=lin('#7fc4ee')); m.mat('mints', lin('#fafcff'), .055); m.mat('sugar', (1, 1, 1), .03, rough=.5)
        bl.start(F, exposure=.05, bloom=.42); d = m.begin(); m.disc((0, 0, 0), RD - .05, 'mintd', 96, seg=.12); m.lathe([(RD - .05, 0), (RD - .012, -.02), (RD, -.07), (RD, -.25), (RD - .012, -.30), (RD - .05, -.32), (0, -.32)], 'mints', 96)
        for k in range(28): a = k * 2 * math.pi / 28; m.box(((RD - .004) * math.cos(a), (RD - .004) * math.sin(a), -.16), (.012, .115, .13), 'redm' if k % 2 else 'greenm', .2, rotz(a), bevel=.01)
        for i, (x, y, r) in enumerate(GD): m.lathe([(r, -.01), (r * 1.0, r * .30), (r * .84, r * .72), (r * .5, r * .96), (0, r * 1.03)], 'sugar', 28, (x, y, 0), vc=[lin('#ff6f9f'), lin('#ff8a2a'), lin('#ff6f9f'), lin('#ff8a2a'), lin('#ff6f9f'), lin('#9a5be0')][i])
        m.end(); c = m.begin(); crown(m); m.end()
        zf = -3.1; fn = lambda P: .16 * np.sin(P[..., 0] * .5 + 1) * np.cos(P[..., 1] * .45) * np.clip(np.hypot(P[..., 0], P[..., 1]) / 8 - .3, 0, 1) + .03 * np.maximum(0, np.hypot(P[..., 0], P[..., 1]) - 9) ** 1.5; m.quad((-16 - EX / 2, -12, zf), (32 + EX, 0, 0), (0, 36, 0), 'snow', .22, fn=fn)
        m.tube([(0, 0, -.32), (0, 0, zf - .1)], .30, 'candy', 28, uvs=(1, .55)); m.lathe([(.95, 0), (.9, .12), (.5, .22), (.32, .24)], 'snowcap', 32, (0, 0, zf)); g2 = np.random.default_rng(4)
        for k in range(60):
            a, r = g2.uniform(0, 2 * math.pi), g2.uniform(4.6, 17); x, y = r * math.cos(a), r * math.sin(a) + 2
            if y < -2.5 and abs(x) < 9: continue
            s = g2.uniform(2.2, 4.2); z = float(fn(np.array([x, y, 0.]))) + zf; tree(m, (x, y, z - .1), s, s * .32, 40 + k, .5, .75, star=k % 7 == 0, needles=r < 11, lights=46 if k % 3 == 0 else 0, bulb_r=.045, power=.12, lightsrc=True)
        cabin(m, (-4.2, 5.4, zf), 3, 2.6, 1.8, -math.pi / 2 + .5); cabin(m, (4.6, 6.6, zf), 3, 2.6, 1.8, -math.pi / 2 - .4); snowman(m, (-2.9, 1.6, zf), 1.0, -1.2); snowman(m, (3.2, 2.2, zf), .85, -1.9)
        for i in range(14): a = i * 2 * math.pi / 14 + .2; r = 3.5 + .5 * (i % 3); s = .5 + .16 * (i % 3); gift(m, (r * math.cos(a), r * math.sin(a), zf), (s, s, s * .8), *PAPERS[i % 7], R=rotz(i), snowtop=.05)
        parts = bl.finish_mesh(m); t = np.arange(F) / FPS; bl.animate(parts[0], rot=Rm[:F]); tc = fl / FPS + .9; u = np.clip((t - tc) / .7, 0, 1); drop = (1 - u) ** 2 * 3.2 + .10 * np.sin(np.clip((t - tc - .7) / .35, 0, 1) * math.pi) * (t > tc); wp = np.nan_to_num(p[:, win]); bl.animate(parts[1], loc=np.where((t > tc)[:, None], wp + np.c_[0 * t, 0 * t, R * .80 + drop], np.array([[0, 0, -60.]])), rot=hop.rodr(np.array([0, 0, 1.]), 1.2 * t))
        bl.world((.004, .012, .060), (.030, .080, .19), 1.1, aurora=(.05, .40, .24), strength=1.0); bl.light('SUN', (-4, -3.5, 8), (0, 0, 0), 2.1, (.80, .88, 1), .09)
        C = [MCOL['red'], MCOL['green'], MCOL['gold'], lin('#1b4fd8')]; kd = [('metal' if (i // 4) % 2 else 'plastic') for i in range(len(col))]; bl.marbles('m04', p, R, [C[k] for k in col], kd, None, q); bl.snowfall((0, 0, 1), (10, 10, 10), 1500, .012)
        z = np.clip((t - fl / FPS + 1.2) / 2.2, 0, 1); z = z * z * (3 - 2 * z); wl = wp.copy(); f1 = max(0, fl - 40); wl[:f1] = wl[f1]; k = 61; pad = np.pad(wl, ((k // 2, k // 2), (0, 0)), 'edge'); wl = np.stack([np.convolve(pad[:, i], np.ones(k) / k, 'valid') for i in range(3)], 1)
        az = np.radians(-90 - 10 + 20 * t / t[-1]); d0 = 9.6 - 1.0 * np.clip(t / 24, 0, 1); el = np.radians(57); P0 = np.c_[d0 * np.cos(el) * np.cos(az), d0 * np.cos(el) * np.sin(az), d0 * np.sin(el)]; L0 = np.array([0, .42, -.35]); d1 = 4.2; P1 = wl + np.c_[d1 * np.cos(np.radians(36)) * np.cos(az), d1 * np.cos(np.radians(36)) * np.sin(az), 0 * t + d1 * np.sin(np.radians(36))]
        bl.camera(P0 * (1 - z)[:, None] + P1 * z[:, None], L0 * (1 - z)[:, None] + (wl + (0, 0, .12)) * z[:, None], 46, F=F); g3 = np.random.default_rng(9); po, pd = [0], []
        for f in range(F):         # gold and coloured sparkles rain down on the winner
            a = t[f] - tc - .55
            if a > 0:
                pass
            rows = []
            if a > 0:
                h = np.random.default_rng(77)
                for i in range(170):
                    v = h.normal(0, 1, 3); v = v / np.linalg.norm(v) * h.uniform(1.2, 3.4); v[2] = abs(v[2]) + 1.2; x = wp[f] * 0 + wl[f] + v * (1 - math.exp(-1.6 * a)) / 1.6 + np.array([0, 0, .5 - .55 * a * a * .6]); cc = np.array([(1, .75, .2), (1, .2, .2), (.2, 1, .4), (1, 1, 1)][i % 4]) * 1.5 * max(0, 1 - a / 3.2) * (.6 + .4 * math.sin(20 * a + i)); rows.append((*x, .032, *cc, 2))
            pd += rows; po.append(len(pd))
        bl.st['poff.i32'] = np.array(po, np.int32); bl.st['pdat.f32'] = np.array(pd, np.float32).reshape(-1, 8); bl.save('', '04')
        if mode == 'pv': bl.preview(BUILD + '/tmp/s04.png', [int(x) for x in sys.argv[2].split(',')])
        if mode == 'render': finish('04')
    if mode == 'audio':
        a = aud.Track(DUR0, 4); BB, A_, G_, D5, C5, G5, F5, EB = 70, 69, 67, 74, 72, 79, 77, 75; t = .9; b = 0.0; tb = []
        te = fl / FPS
        while t < te: tb.append(t); t += .25 / ((118 + 128 * max(0, t - 2) / (te - 2)) / 60); b += .25
        T_ = lambda x: tb[int(round(x * 4))] if int(round(x * 4)) < len(tb) else None; nb = int(len(tb) / 12)
        for bar in range(nb + 1):
            b0 = 3.0 * bar; q = bar / max(1, nb); sec = bar % 16 if bar < 16 else 12 + bar % 4
            for o, nn in ((0, BB), (1, A_), (1.5, BB), (2, G_)):
                x = T_(b0 + o)
                if x: a.note(x, nn + 12, .30 + .14 * q); a.note(x, nn, .10, 'inner', -.3)
            if sec >= 4 and sec < 8 or sec >= 12:
                for o, nn in ((0, D5), (1, C5), (1.5, D5), (2, BB)):
                    x = T_(b0 + o)
                    if x: a.note(x, nn + 12, .20, 'lead', .35)
            if sec >= 8:
                x = T_(b0)
                if x: a.note(x, [G5, F5, EB, D5][bar % 4] + 12, .26, 'spark', .2)
            x = T_(b0)
            if x: a.note(x, [43, 41, 39, 38][bar % 4], .34, 'bass'); a.pad(x, 3 * 60 / (118 + 128 * q), 'Gm' if bar % 4 in (0, 1) else 'Eb' if bar % 4 == 2 else 'D', .018 + .014 * q)
            for o in (0, 1, 2) if bar >= 4 else ():
                x = T_(b0 + o)
                if x: a.sleigh(x, .02 + .03 * q)
        gone = [next((f for f in range(F) if not al[f, i]), None) for i in range(len(col))]
        for i, f in enumerate(gone):
            if f and i != win: a.note(f / FPS, [79, 82, 86, 91][col[i]] + (12 if f > 700 else 0), .05 + .16 * (f / fl) ** 4, 'spark', float(np.clip(p[f, i, 0] / 2.5, -1, 1)))
        for x in (55, 62, 67, 71, 74, 79, 83, 86): a.note(te + 1.55, x, .26, 'lead' if x > 78 else 'inner')
        a.note(te + 1.55, 43, .5, 'bass')
        for i, x in enumerate((79, 83, 86, 91, 95, 98)): a.note(te + 1.6 + .07 * i, x, .16, 'spark')
        for e_ in ev:
            if e_[2] > .5: a.knock(e_[0], e_[2], e_[3], 1.0 if e_[3] != 5 else .5, float(np.clip(e_[4] / 2.5, -1, 1)))
        a.write(f'{OUT}/audio/04.wav')
