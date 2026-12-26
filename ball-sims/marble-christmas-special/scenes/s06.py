from common import *
# Every door has double the marbles: 1, 2, 4 ... 1,024, and the big last door has 2,048 gold ones. The Twelve Days of Christmas.
NAME = '06 Advent House'; T = .4; T0 = 1.0; DUR = 30.5; F = int(DUR * FPS); R = .08; g = np.random.default_rng(21)
BT = [0, 4, 8, 12, 16, 20, 24, 28, 32, 38, 44, 52]; CX = (-1.16, 0, 1.16); RZ = (4.62, 3.56, 2.50, .98); HW, HH = .335, .37; BW, BH = .66, 1.62; W, Hh, TH = 1.96, 5.22, .55
cells = [(1, 1), (0, 2), (2, 0), (0, 0), (2, 2), (1, 0), (0, 3), (2, 1), (1, 2), (0, 1), (2, 3)]        # (column, row) in opening order
doors = [(CX[c], RZ[r], HW, HH) for c, r in cells] + [(0, BH / 2 + .02, BW, BH / 2)]
STY = [('metal', 'gold', 'gold'), ('metal', 'red', 'red'), ('mint', 'white', 'red'), ('plastic', 'green', 'green'), ('stripe', 'white', 'green'), ('plastic', 'red', 'red'), ('dots', 'green', 'white'), ('plastic', 'white', 'white'), ('mint', 'white', 'green'), ('dots', 'red', 'white'), None, ('metal', 'gold', 'gold')]
def walls(fn):          # the facade as solid blocks around the openings
    xs = [-W] + sum([[c - HW, c + HW] for c in CX], []) + [W]; zt = Hh
    for r, z in enumerate(RZ[:3]):
        fn(-W, W, z + HH, zt)
        for i in range(0, 8, 2): fn(xs[i], xs[i + 1], z - HH, z + HH)
        zt = z - HH
    top = BH + .02; fn(-W, W, top, zt); z = RZ[3]; a, b = -BW, BW
    for sx in (-1, 1):
        x0, x1 = (-W, -BW) if sx < 0 else (BW, W); c = CX[0] if sx < 0 else CX[2]; fn(x0, x1, z + HH, top); fn(x0, c - HW, z - HH, z + HH); fn(c + HW, x1, z - HH, z + HH); fn(x0, x1, 0, z - HH)
CX = (-1.16 - .14, 0, 1.16 + .14); W = 2.06; doors = [(CX[c], RZ[r], HW, HH) for c, r in cells] + [(0, BH / 2 + .02, BW, BH / 2)]; FX, FY = 2.75, -4.3
def build_sim():
    s = Sim(F + 1); s.prim('box', (0, -2, -.5), (9, 9, .5), None, 5, mu=.45, e=.2, roll=.8); walls(lambda a, b, c, d: s.prim('box', ((a + b) / 2, TH / 2, (c + d) / 2), ((b - a) / 2, TH / 2, (d - c) / 2), None, 1, e=.35)); s.prim('box', (0, TH + .05, 3), (W, .05, 3), None, 1)
    for sx in (-1, 1): s.prim('box', (sx * (FX + .05), -1.9, .18), (.05, 2.5, .18), None, 1); s.prim('box', (sx * (W + FX) / 2, .25, .4), ((FX - W) / 2 + .05, .25, .4), None, 1)
    s.prim('box', (0, FY - .05, .18), (FX + .1, .05, .18), None, 1); who = []; pk = 0
    for k, (x, z, hw, hh) in enumerate(doors):
        N = 2 ** k; t0 = T0 + BT[k] * T + .16; big = k == 11; nx, nz = int((2 * hw - .02) // .172), int((2 * hh - .04) // .172); per = nx * nz; v0 = 3.4 if big else 2.5; dtl = .176 / v0
        for i in range(N):
            j, q = divmod(i, per); perm = q if N >= per else [per // 2, per // 2 + 1, 0, per - 1, 3, 7, 5, 2, 9, 4, 6, 8, 1, 10, 11][q % 15] % per; a, b = perm % nx, perm // nx; ox = (a - (nx - 1) / 2) * .172; oz = -hh + .09 + b * .172
            s.add((x + ox + g.uniform(-.003, .003), .42, z + oz), R, t0 + j * dtl + (i * .05 if N < 12 else 0), (g.uniform(-.25, .25), -v0 * g.uniform(.97, 1.0), .5 if N < 100 else 0), zdie=-3); who.append(k)
    return s.run(100, evmin=.5), np.array(who)
if __name__ == '__main__':
    mode = sys.argv[1]; (p, q, ev), who = build_sim(); p, q = p[:F], q[:F]; M = p.shape[1]; last = p[-1]; print('marbles', M, 'in yard', int(((np.abs(last[:, 0]) < FX) & (last[:, 1] > FY) & (last[:, 1] < .5)).sum()), 'depth', round(float(np.nanquantile(last[:, 2], .95)), 2))
    if mode in ('build', 'pv', 'render'):
        m = Mesh(); std_mats(m, 3.0); papers(m); m.mat('board', lin('#14532f'), .04, tex=5, p=(.17, 2.4), c2=lin('#0c3a20'), rough=.5); m.mat('trim', lin('#f6f1e6'), .04); m.mat('doorr', lin('#c4121f'), .06, rough=.18); m.mat('doorg', lin('#f0b429'), .06, rough=.2); m.mat('inner', lin('#5a2c12'), 0, tex=5, p=(.12, 1.0), c2=lin('#3a1a0a')); m.mat('lit', (1, .8, .5), 0, emis=(.80, .40, .13), gather=1); m.mat('fence', lin('#f6f1e6'), .04)
        bl.start(F, exposure=.10, bloom=.26); fn = lambda P: .05 * np.maximum(0, P[..., 1] - 2) ** 1.2 * (.6 + .4 * np.sin(P[..., 0])) + .02 * np.sin(P[..., 0] * 1.7) * np.sin(P[..., 1] * 1.3) - .015; m.quad((-13 - EX, -11, 0), (26 + 2 * EX, 0, 0), (0, 32 + EX, 0), 'snow', .2, fn=fn)
        walls(lambda a, b, c, d: m.box(((a + b) / 2, TH / 2, (c + d) / 2), ((b - a) / 2, TH / 2, (d - c) / 2), 'board', .16, faces='yxXZz', mats={'x': 'inner', 'X': 'inner', 'Z': 'inner', 'z': 'inner'})); m.box((0, 1.7, Hh / 2), (W, 1.15, Hh / 2), 'board', .4, faces='xXY')
        ap = 7.05
        m.add([(-W - .0, 0, Hh), (W + .0, 0, Hh), (0, 0, ap - .12)], None, [(0, 1, 2)], 'board', [(-W, Hh), (W, Hh), (0, ap)])
        for sx in (-1, 1):
            e = np.array([sx * (W + .42), 0, Hh - .38]) - np.array([0, 0, ap]); L = np.linalg.norm(e); n_ = np.array([-e[2] * sx, 0, abs(e[0])]) / L * np.array([1, 1, 1]); n_ = np.array([abs(e[2]) * sx, 0, abs(e[0])]) / L; Rr = np.stack([e / L, np.array([0, 1., 0]) * sx, n_], 1)
            if np.linalg.det(Rr) < 0: Rr[:, 1] *= -1
            c = np.array([0, 1.25, ap]) + e / 2; m.box(c, (L / 2, 1.75, .06), 'trim', .3, Rr); m.box(c + n_ * .19, (L / 2 + .05, 1.80, .13), 'snow', .2, Rr, bevel=.10)
            for i in range(15): q0 = np.array([0, -.58, ap]) + e * (i + .5) / 15; m.bulb(q0 + (0, 0, -.12), XLIGHTS[i % 4], .055, .22, 2.4)
            for i in range(9): q0 = np.array([0, -.52, ap + .02]) + e * (i + .5) / 9; h = .14 + .13 * ((i * 5) % 4) / 3; m.tube([q0 - (0, 0, .02), q0 - (0, 0, h * 1.6)], [.035, .003], 'silverm', 7, cap=False)
        for k, (x, z, hw, hh) in enumerate(doors):
            m.box((x, TH + .0, z), (hw, .03, hh), 'lit', .2, faces='y'); tr = .055
            for s_ in (-1, 1): m.box((x + s_ * (hw + tr), -.03, z), (tr, .05, hh + 2 * tr), 'trim', .2, bevel=.012); m.box((x, -.03, z + s_ * (hh + tr)), (hw, .05, tr), 'trim', .2, bevel=.012)
            if k < 11: mound(m, (x, -.10, z + hh + .10), hw + .10, .10, .09, None, k)
            for i in range(5 if k < 11 else 0): m.bulbs.append([x, -.6, z, 2.4, .10, .05, .02, 0]) if i == 0 else None
        star5(m, (0, -.35, ap + .55), .52, 'star'); m.mat('star', lin('#ffd24a'), .05, emis=(1.5, .95, .22)); m.bulbs.append([0, -1.6, ap + .2, 6, .35, .22, .08, 0]); wreath(m, (0, -.10, 5.95), .42, -math.pi / 2, lights=14)
        m.box((1.25, 1.5, 6.5), (.30, .30, .95), 'red', .3); mound(m, (1.25, 1.5, 7.43), .38, .38, .18, None, 2)
        # picket fence of white boards and candy canes
        def picket(x, y, a): m.box((x, y, .19), (.085, .025, .19), 'fence', .2, rotz(a), bevel=.02); m.lathe([(.10, 0), (.0, .10)], 'fence', 4, (x, y, .38), rotz(a + math.pi / 4))
        for x in np.arange(-FX, FX + .01, .245): picket(x, FY - .06, 0)
        for y in np.arange(FY + .2, .3, .245): picket(-FX - .06, y, math.pi / 2); picket(FX + .06, y, math.pi / 2)
        for z in (.12, .28): m.box((0, FY - .10, z), (FX + .1, .02, .035), 'fence', .3); [m.box((s_ * (FX + .10), FY / 2 + .1, z), (.02, -FY / 2 + .1, .035), 'fence', .3) for s_ in (-1, 1)]
        for sx in (-1, 1): candy_cane(m, (sx * (FX + .16), FY - .16, 0), 1.75, .085, 0 if sx < 0 else math.pi, hook=.3); snowman(m, (sx * 3.75, -3.0, 0), .95, -math.pi / 2 - sx * .35); tree(m, (sx * 3.9, -.2, 0), 4.6, 1.35, 5 + sx, 1.0, .4, lights=110, orn=46, bulb_r=.045, orn_r=.10, power=.16)
        for k in range(40):
            x, y = g.uniform(-12, 12), g.uniform(3.2, 18)
            if abs(x) < 3.1 and y < 5: continue
            s_ = g.uniform(3, 6); tree(m, (x, y, float(fn(np.array([x, y, 0.]))) - .1), s_, s_ * .31, 60 + k, .42, .85, star=False, needles=y < 9)
        for i, (x, y, s_) in enumerate(((-3.3, -4.9, .7), (3.35, -4.9, .6), (-2.5, -5.2, .45), (2.6, -5.3, .5), (3.9, -4.3, .8), (-4.1, -4.4, .85))): gift(m, (x, y, 0), (s_, s_, s_ * .85), *PAPERS[i % 7], R=rotz(i * .7), snowtop=.06)
        t = np.arange(F) / FPS; hinge = []
        for k, (x, z, hw, hh) in enumerate(doors):
            to = T0 + BT[k] * T; wings = [(-1, x - hw, hw * 2)] if k < 11 else [(-1, x - hw, hw), (1, x + hw, hw)]
            for sg, hx, w_ in wings:
                m.begin(); mt = 'doorr' if k % 2 == 0 else 'doorg'; mt = 'doorr' if k == 11 else mt; cx = -sg * w_ / 2; m.box((cx, -.03, 0), (w_ / 2 - .006, .03, hh - .006), mt, .12, bevel=.014)
                for a_ in (-1, 1): m.box((cx, -.066, a_ * hh * .48), (w_ / 2 - .09, .010, hh * .34), 'trim', .12, bevel=.008); m.box((cx, -.074, a_ * hh * .48), (w_ / 2 - .12, .010, hh * .34 - .03), mt, .12)
                m.sphere((-sg * (w_ - .07), -.10, 0), .042 if k < 11 else .06, 'goldm', 14)
                if k == 11: wreath(m, (cx, -.10, .30), .22, -math.pi / 2)
                else: star5(m, (cx, -.09, hh * .48), .10, 'goldm', .3); m.sphere((cx, -.09, -hh * .48), .075, 'greenm' if mt == 'doorg' else 'goldm', 14)
                m.end(); u = np.clip((t - to) / .30, 0, 1); an = (1 - (1 - u) ** 3) * 2.05 + .13 * np.sin(np.clip((t - to - .3) / .5, 0, 1) * 2 * math.pi) * np.exp(-np.maximum(0, t - to - .3) * 5) * (t > to); sh = .035 * np.sin(np.clip((t - to + .5) / .5, 0, 1) * 6 * math.pi) * (t < to) * (t > to - .5); hinge.append((np.array([hx, -.0, z]), sg * an + sh))
        parts = bl.finish_mesh(m)
        for o, (c, an) in zip(parts, hinge): bl.animate(o, loc=np.repeat(c[None], F, 0), rot=hop.rodr(np.array([0, 0, 1.]), an))
        bl.world((.004, .010, .050), (.030, .070, .17), 1.2, strength=1.05); bl.light('SUN', (-3.8, -7.5, 8), (0, 0, 2.5), 2.5, (.86, .90, 1), .10); bl.light('AREA', (3, -9, 4), (0, 0, 2.5), 90, (1, .78, .5), 3)
        mixs = [STYLES[int(k)] for k in g.integers(0, 12, M)]; sty = [STY[w] or mixs[i] for i, w in enumerate(who)]; bl.marbles('m06', p, R, [MCOL[s_[1]] if w < 11 else lin('#ffd98a') for s_, w in zip(sty, who)], [s_[0] for s_ in sty], [MCOL[s_[2]] for s_ in sty], q); bl.snowfall((0, 0, 3), (12, 12, 12), 2300, .013)
        u = t / DUR; e_ = np.clip((t - (T0 + 51 * T)) / 2.0, 0, 1); e_ = e_ * e_ * (3 - 2 * e_); shk = .035 * np.exp(-np.maximum(0, t - T0 - 52 * T) * 1.6) * (t > T0 + 52 * T); bl.camera(np.c_[-1.5 + 3.0 * u + shk * np.sin(t * 47), -13.6 + 1.0 * u, 6.3 + 1.2 * e_], np.c_[shk * np.sin(t * 39 + 1), 0 * t, 2.95 - .45 * e_], 41.5 + 1.5 * e_, F=F); bl.save('', '06')
        if mode == 'pv': bl.preview(BUILD + '/tmp/s06.png', [int(x) for x in sys.argv[2].split(',')])
        if mode == 'render': finish('06')
    if mode == 'audio':
        import importlib.util as iu; sys.path.insert(0, REPO + '/marble-stair-designs'); src = open(REPO + '/marble-stair-designs/songs.py').read(); i = src.index('def _twelve_days'); ns = dict(G4=67, C5=72, D5=74, E5=76, F5=77, G5=79, A5=81, B5=83, C6=84); exec(src[i:src.index('SONGS = {')], ns); mel, chs = ns['_twelve_days']()
        a = aud.Track(DUR, 6)
        for b, n in enumerate(mel):
            t = T0 + b * T; k = min(1, b / 50)
            if n > 0: a.note(t, n + 12 if n < 70 else n, .44); a.note(t, n + 12, .08, 'spark', .3)
            elif n < 0: a.note(t, -n + 12, .08, 'spark', -.3)
            if b % 2 == 0: a.note(t, 36 + aud.CH[chs[b]][0] % 12, .20 + .12 * k, 'bass')
            if b >= 8: [a.note(t + (T / 2 if j == 1 else 0), 60 + x, .05 + .03 * k, 'inner', (-.4, .4, 0)[j]) for j, x in enumerate(aud.CH[chs[b]])]
            a.sleigh(t, .018 + .02 * k); a.sleigh(t + T / 2, .010 + .014 * k) if b >= 24 else None
        for k in range(12):
            t = T0 + BT[k] * T; a.knock(t, 5, 1, 1.4); a.whoosh(t, .35 + .03 * k, .05 + .012 * k)
            for i in range(min(k + 1, 8)): a.note(t + .035 * i, 84 + [0, 4, 7, 12, 16, 19, 24, 28][i], .06, 'spark', (-1) ** i * .4)
        te = T0 + 52 * T
        for x in (36, 48, 60, 64, 67, 72, 76, 84, 91): a.note(te, x, .22, 'bass' if x < 50 else 'inner')
        w = np.bincount(np.clip((ev[:, 0] * 20).astype(int), 0, 20 * 40), minlength=801)
        for e_ in ev:
            c = w[min(800, int(e_[0] * 20))]; a.knock(e_[0], e_[2], e_[3], 1.2 / (1 + c / 7) ** .55, float(np.clip(e_[4] / 3, -1, 1))) if g.random() < min(1, 60 / (c + 1)) else None
        a.write(f'{OUT}/audio/06.wav')
