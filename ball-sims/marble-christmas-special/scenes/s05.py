from common import *
# How many marbles fit in a snow globe? 1, then 10, then 100, then a flood. Dance of the Sugar Plum Fairy.
NAME = '05 Snow Globe'; DUR = 33.0; F = int(DUR * FPS); R = .10; RG = 1.30; RI = 1.24; CZ = 1.95; ZN = .98; NECK = .50; g = np.random.default_rng(12)
FL = -.74                       # snow level inside, from the globe's centre
def build_sim():
    s = Sim(F + 1); s.prim('inball', (0, 0, CZ), (RI, ZN, NECK), None, 3, mu=.25, e=.4, roll=.3); s.prim('disc', (0, 0, CZ + FL - .3), (1.3, .3), None, 5, mu=.5, e=.15, roll=3); s.prim('box', (0, 0, -.5), (6, 6, .5), None, 1, e=.35, roll=.6); s.prim('disc', (0, 0, .25), (1.12, .27), None, 1); s.prim('ball', (0, 0, CZ), (RG * .985,), None, 3) if False else None
    s.prim('cone', (.34, .20, CZ + FL), (.38, .925, .95), None, 5, mu=.4, e=.15, roll=1); s.prim('box', (-.42, .12, CZ + FL + .17), (.22, .24, .17), rotz(-.45), 1); s.prim('box', (-.42, .12, CZ + FL + .40), (.17, .20, .12), rotz(-.45), 5); s.prim('ball', (.02, -.42, CZ + FL + .10), (.13,), None, 5); s.prim('ball', (.02, -.42, CZ + FL + .28), (.095,), None, 5); s.prim('ball', (.02, -.42, CZ + FL + .42), (.07,), None, 5)
    # the red funnel over the opening
    for k in range(24): a = k * 2 * math.pi / 24; s.prim('box', (.47 * math.cos(a), .47 * math.sin(a), CZ + 1.42), (.03, .075, .22), rotz(a), 6, e=.3); s.prim('box', (.70 * math.cos(a), .70 * math.sin(a), CZ + 1.86), (.03, .13, .31), rotz(a) @ roty(.78), 6, e=.3); s.prim('box', (.96 * math.cos(a), .96 * math.sin(a), CZ + 2.24), (.03, .14, .06), rotz(a), 6, e=.2)
    z0 = CZ + 3.0; T = [(.75, 1), (4.3, 10), (9.0, 100), (16.2, 1000)]; n = 0; tm = []
    hexa = [(0, 0)] + [(.235 * math.cos(a), .235 * math.sin(a)) for a in np.arange(6) * math.pi / 3]
    for t0, N in T:
        for i in range(N):
            if N == 1: x, y, t = .10, -.05, t0
            elif N == 10: x, y = g.uniform(-.2, .2), g.uniform(-.2, .2); t = t0 + i * .14
            elif N == 100: q = hexa[i % 7]; x, y, t = q[0] + g.uniform(-.012, .012), q[1] + g.uniform(-.012, .012), t0 + (i // 7) * .26
            else: q = hexa[i % 7]; x, y, t = q[0] + g.uniform(-.008, .008), q[1] + g.uniform(-.008, .008), t0 + (i // 7) * .0735
            s.add((x, y, z0), R, t, (0, 0, -2.6), zdie=-3); tm.append(t)
    return s.run(110, evmin=.45), np.array(tm)
if __name__ == '__main__':
    mode = sys.argv[1]; (p, q, ev), tm = build_sim(); p, q = p[:F], q[:F]; M = p.shape[1]; inside = np.linalg.norm(p[-1] - (0, 0, CZ), axis=1) < RG; print('inside', int(inside.sum()), 'of', M, 'top', round(float(p[-1][inside][:, 2].max() - CZ), 2), 'spilled', int((p[-1][:, 2] < .6).sum()), 'last pour', tm.max())
    if mode in ('build', 'pv', 'render'):
        m = Mesh(); std_mats(m, 3.0); papers(m); m.mat('oak', lin('#7a4522'), .05, tex=5, p=(.34, 2.6), c2=lin('#4a2612'), rough=.25); m.mat('turned', lin('#6a2f16'), .06, rough=.12); m.mat('globe', (.985, .992, 1.0), 0, glass=1); m.mat('room', (.030, .012, .010), 0); m.mat('candle', lin('#fff4dc'), .04, emis=(.35, .20, .07)); m.mat('flame', (1, 1, 1), 0, emis=(9, 4.2, 1.0)); m.mat('cin', lin('#7a3d1c'), .02)
        bl.start(F, exposure=.12, bloom=.5); m.quad((-7 - EX / 2, -4.5, 0), (14 + EX, 0, 0), (0, 8.5, 0), 'oak', .10); m.quad((-14 - EX, 9, -4), (28 + 2 * EX, 0, 0), (0, 0, 16), 'room', 1.0)
        m.begin(); m.sphere((0, 0, CZ), RG, 'globe', 96); m.end()
        m.lathe([(1.10, .0), (1.24, .02), (1.27, .10), (1.20, .20), (1.05, .26), (1.02, .40), (1.07, .54), (1.13, .60), (1.12, .72), (.98, .80), (.9, .86)], 'turned', 84); m.lathe([(1.055, .405), (1.09, .43), (1.09, .49), (1.075, .52)], 'goldm', 84)
        for k in range(20): a = k * 2 * math.pi / 20; m.sphere((1.265 * math.cos(a), 1.265 * math.sin(a), .10), .055, ['redm', 'goldm', 'greenm', 'goldm'][k % 4], 14)
        m.lathe([(1.025, -.04), (.95, -.02), (.5, -.005), (0, 0)], 'snow', 64, (0, 0, CZ + FL)); m.lathe([(0, -.5), (.9, -.45), (1.03, -.05)], 'snow', 48, (0, 0, CZ + FL))
        tree(m, (.34, .20, CZ + FL - .02), 1.0, .37, 3, .8, .35, lights=46, orn=26, bulb_r=.014, orn_r=.03, power=.012, reach=.8)
        st0, bb = m.st, m.bulbs; mm = Mesh(); mm.mats, mm.mnames = m.mats, m.mnames; cabin(mm, (0, 0, 0), 3.0, 2.6, 1.7, 0, chimney=True); A = .155; Rc = rotz(-math.pi / 2 - .45)
        for V, N, uv, vc, T, mt, gl in mm.st: m.st.append((V * A @ Rc.T + (-.42, .12, CZ + FL - .01), N @ Rc.T, uv, vc, T, mt, gl))
        for b in mm.bulbs: x = Rc @ np.array(b[:3]) * A + (-.42, .12, CZ + FL); m.bulbs.append([*x, .5, *(np.array(b[4:7]) * A * A * 1.6), 0])
        snowman(m, (.02, -.42, CZ + FL - .01), .30, -math.pi / 2)
        # brass collar and red funnel
        m.lathe([(.50, -.05), (.545, .0), (.545, .08), (.50, .10)], 'goldm', 56, (0, 0, CZ + 1.19)); m.lathe([(.48, .08), (.485, .30), (.64, .66), (.92, .98), (.95, 1.0), (.93, .97), (.62, .62), (.455, .30), (.45, .08)], 'red', 56, (0, 0, CZ + 1.19)); m.lathe([(.94, .97), (.97, 1.0), (.94, 1.03)], 'goldm', 56, (0, 0, CZ + 1.19))
        # table dressing: fir sprigs, ornaments, candles, cinnamon, presents
        for sx in (-1, 1):
            for k in range(26):
                a = g.uniform(0, 2 * math.pi); c = np.array([sx * (1.75 + g.uniform(-.25, .75)), g.uniform(-.55, .9), .10]); d = np.array([math.cos(a), math.sin(a), g.uniform(0, .35)]); L = g.uniform(.45, .8)
                for j in range(15):
                    u = (j + 1) / 15; b0 = c + d * L * u
                    for sg in (-1, 1): e = b0 + (rotz(sg * .75) @ d) * .20 * (1.1 - .6 * u) + (0, 0, .03); m.tube([b0, e], [.014, .002], 'vcmatte', 4, vc=np.array(lin('#1d6a34')) * g.uniform(.6, 1.5), cap=False)
                m.tube([c, c + d * L], [.016, .008], 'bark', 5, cap=False)
            for k, (x, y, r) in enumerate(((1.62, -.75, .23), (2.15, -.35, .17), (2.0, -1.05, .15), (1.7, .55, .2))): m.sphere((sx * x, y, r), r, ['redm', 'goldm', 'greenm', 'silverm'][(k + (sx > 0)) % 4], 40); m.lathe([(r * .2, 0), (r * .2, r * .2), (0, r * .22)], 'goldm', 14, (sx * x, y, r * 1.96))
            for x, y, h in ((2.45, .55, 1.15), (2.05, 1.05, 1.6), (2.75, 1.3, .85)):
                m.lathe([(0, 0), (.24, 0), (.26, .05), (0, .05)], 'goldm', 28, (sx * x, y, .0)); m.lathe([(.15, .04), (.15, h - .02), (.13, h), (.06, h - .03), (0, h - .035)], 'candle', 28, (sx * x, y, 0)); m.lathe([(0, 0), (.032, .05), (.036, .09), (.018, .17), (0, .24)], 'flame', 14, (sx * x, y, h)); m.bulbs.append([sx * x, y - .02, h + .14, 7, 1.0, .52, .18, 0]); m.sprites.append([sx * x, y, h + .12, .42, .32, .16, .05, 0])
        for x, y in ((-.95, -1.55), (.7, -1.75)):
            for k in range(3): m.tube([(x + .10 * k - .1, y - .30, .05 + (.085 if k == 1 else 0)), (x + .10 * k + .12, y + .32, .05 + (.085 if k == 1 else 0))], .047, 'cin', 12)
        gift(m, (-2.55, 1.9, 0), (.9, .8, .7), *PAPERS[1], R=rotz(.4)); gift(m, (2.4, 2.2, 0), (1.0, .8, .8), *PAPERS[0], R=rotz(-.3)); gift(m, (1.5, 2.6, 0), (.7, .7, 1.2), *PAPERS[4], R=rotz(.2))
        cl = [(1, .22, .12), (.15, .85, .25), (1, .66, .18), (1, .82, .5), (.35, .5, 1)]          # out-of-focus tree and window lights behind
        for k in range(150):
            f = 1 - math.sqrt(g.random()); z = -.6 + 7.4 * f; w = 2.7 * (1 - f) + .1; x = -2.5 + g.uniform(-w, w); c = np.array(cl[int(g.integers(5))]) * g.uniform(.16, .42); m.sprites.append([x, 7.5 + g.uniform(-.8, .8), z, g.uniform(.20, .32), *c, 3])
        for k in range(46 if not WIDE else 130): x = 1.2 + k * .115; c = np.array(cl[k % 4]) * .30; m.sprites.append([x, 7.8, 4.6 - .9 * math.sin((x - 1.2) / 5.2 * math.pi * 2) ** 2, .19, *c, 3])
        for k in range(26): c = np.array((1, .45, .12)) * g.uniform(.10, .30); m.sprites.append([3.2 + g.normal(0, .8), 7.2, .2 + abs(g.normal(0, .8)), g.uniform(.25, .5), *c, 3])
        m.bulbs.append([0, -4.5, 5.5, 40, 5.2, 3.9, 2.9, 0]); m.bulbs.append([-3.5, -3.0, 3.0, 40, 2.0, 1.2, .7, 0])
        parts = bl.finish_mesh(m); t = np.arange(F) / FPS; pass
        bl.world((.006, .003, .004), (.035, .015, .012), 0, strength=1.0); bl.light('SUN', (-3.2, -4.6, 6.2), (0, 0, 1.2), 2.1, (1, .86, .70), .16); bl.st['meta']['skymode'] = 0
        sty = [STYLES[int(k)] for k in g.integers(0, 12, M)]; sty[0] = ('metal', 'red', 'red'); bl.marbles('m05', p, R, [MCOL[s[1]] for s in sty], [s[0] for s in sty], [MCOL[s[2]] for s in sty], q)
        # snow swirling inside the globe
        n = 420; h = np.random.default_rng(5); r0 = 1.14 * h.random(n) ** .4; th = h.uniform(0, 6.28, n); z0 = h.uniform(-1, 1, n); w0 = h.uniform(.10, .32, n); vz = h.uniform(.10, .24, n); po, pd = [0], []
        for f in range(F):
            z = 1.1 - ((z0 + 1.1 + vz * t[f]) % 1.85); rr = np.sqrt(np.maximum(0, 1.16 ** 2 - z * z)) * np.minimum(1, r0 / 1.14); a = th + w0 * t[f] + .3 * np.sin(t[f] * .7 + th * 3); X = np.c_[rr * np.cos(a), rr * np.sin(a), z + CZ, np.full(n, .012), np.full((n, 3), .95), np.ones(n)]; pd.append(X); po.append(po[-1] + n)
        bl.st['poff.i32'] = np.array(po, np.int32); bl.st['pdat.f32'] = np.concatenate(pd).astype(np.float32); S3 = lambda a, b: (lambda x: x * x * (3 - 2 * x))(np.clip((t - a) / (b - a), 0, 1))
        az = np.radians(-90 - 13 + 26 * t / DUR); d = 8.4 - 1.5 * S3(1, 9) + .9 * S3(15, 20); lz = 2.30 - .30 * S3(1, 9) + .30 * S3(15, 20); bl.camera(np.c_[d * np.cos(az), d * np.sin(az), 3.15 + 0 * t], np.c_[0 * t, 0 * t, lz], 41, F=F); bl.save('', '05')
        if mode == 'pv': bl.preview(BUILD + '/tmp/s05.png', [int(x) for x in sys.argv[2].split(',')])
        if mode == 'render': finish('05')
    if mode == 'audio':
        a = aud.Track(DUR, 5); U = .158; ph = [(0, 79), (1, 76), (2, 79), (4, 78), (6, 75), (8, 76), (10, 74), (11, 74), (12, 74), (14, 73), (15, 73), (16, 73), (18, 72), (19, 72), (20, 72), (22, 71), (24, 72), (26, 71)]; tail = [(28, 76), (28.5, 74), (29, 72), (29.5, 71), (30, 70), (30.5, 71)]
        cho = [(0, 'Em', 40), (4, 'B7', 35), (8, 'Em', 40), (12, 'Em', 38), (16, 'A', 37), (20, 'Am', 45), (24, 'B7', 35), (28, 'Em', 40)]; T0 = .9
        for r in range(6):
            t0 = T0 + r * 32 * U; k = r / 5
            for b, n in ph + (tail if r < 5 else []): a.note(t0 + b * U, n + 12, (.30 + .10 * k) * (.6 if b >= 28 else 1)); a.note(t0 + b * U, n + 24, .05 + .05 * k, 'spark', .3)
            for b, c, bs in cho:
                a.note(t0 + b * U, bs, .20 + .14 * k, 'bass'); a.note(t0 + (b + 2) * U, 52 + aud.CH[c][1] % 12, .07 + .05 * k, 'inner', -.3)
                if r >= 2: [a.note(t0 + (b + j) * U, 64 + aud.CH[c][j % 3] % 12 + 12 * (j == 3), .05 + .02 * k, 'inner', .4) for j in range(4)]
                if r >= 3: a.pad(t0 + b * U, 4 * U, c, .016 + .01 * k); a.sleigh(t0 + b * U, .02 + .02 * k); a.sleigh(t0 + (b + 2) * U, .012 + .012 * k)
        te = T0 + 6 * 32 * U - 2 * U
        for x in (52, 64, 71, 76, 83, 88, 95): a.note(te, x, .20, 'lead' if x > 80 else 'inner')
        for e_ in ev:
            i = int(e_[1]); w = 1.6 if i == 0 else 1.2 if i < 11 else .85 if i < 111 else .40; a.knock(e_[0], e_[2], 3 if e_[3] == 3 else e_[3], w, float(np.clip(e_[4] / 1.5, -1, 1)))
        a.write(f'{OUT}/audio/05.wav')
