from common import *
NAME = '01 Present Staircase'; T = 60 / 150; T0 = 1.1; R = .15
mel, chs = aud.joy(); NB = len(mel); offs = [[0], [0, 4], [0, 2, 4, 6], list(range(0, 19))]
starts, b = [], 0
for o in offs:
    starts += [b + q for q in o]; b += o[-1] + 8
assert b <= NB + 1, (b, NB)
DUR = T0 + NB * T + 2.6; F = int(round(DUR * FPS)); m = Mesh(); std_mats(m, 3.0); papers(m, .75); m.mat('brick', lin('#8a3a2a'), 0, tex=6, p=(.2, .07, .012), c2=lin('#c9bfb5')); g = np.random.default_rng(5)
fn = lambda P: .16 * np.sin(P[..., 0] * .5 + 1) * np.cos(P[..., 1] * .45) + .05 * np.sin(P[..., 0] * 1.7) * np.sin(P[..., 1] * 1.3 + 2) + .02 * np.maximum(0, P[..., 1] - 5) ** 1.5 - .02
hills(m, -13 - EX, 13 + EX, -9, 26 + EX, fn, .22)
c0 = np.array([-.10, .9]); RR = 1.55; th = np.radians(np.linspace(150, -62, 8)); pts = []
for k in range(8):
    x, y = c0 + RR * np.array([math.cos(th[k]), math.sin(th[k])]); z = 4.55 - .47 * k; pts.append(np.array([x, y, z])); zz = -.1; j = 0; top = .62
    while zz < z - top - .02:       # presents stacked under the step
        h = min(z - top - zz, g.uniform(.75, 1.15)); h = z - top - zz if z - top - zz - h < .45 else h; p, r = PAPERS[(k * 3 + j * 2 + 1) % 7]; w = .92 + .05 * min(3, j) * 0 + g.uniform(-.03, .06)
        gift(m, (x + g.uniform(-.02, .02), y + g.uniform(-.02, .02), zz), (w, w, h), p, r, rotz(th[k] + g.uniform(-.10, .10)), .3, bow=False); zz += h; j += 1
steps = []
for k in range(8):
    steps.append(m.begin()); p, r = PAPERS[k % 7]; gift(m, pts[k] - (0, 0, .62 + .035), (.94, .94, .62), p + '_h', r, rotz(th[k]), .3, bow=False); mound(m, pts[k] - (0, 0, .04), .44, .44, .045, rotz(th[k]), k, power=5); m.end()
# the open present that catches them
bx = np.array([-.72, -1.72]); hw, hh, tk = .72, .82, .035; Rb = rotz(.18)
for sx, sy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
    c = Rb @ np.array([sx * hw, sy * hw, 0]); m.box((bx[0] + c[0], bx[1] + c[1], hh / 2), (tk if sx else hw + tk, hw + tk if sx else tk, hh / 2), 'p_red', .2, Rb)
    c = Rb @ np.array([sx * (hw + .035), sy * (hw + .035), 0]); m.box((bx[0] + c[0], bx[1] + c[1], hh / 2), (.012 if sx else .10, .10 if sx else .012, hh / 2 + .004), 'goldm', .2, Rb)
m.box((bx[0], bx[1], .10), (hw, hw, .10), 'gold', .2, Rb)
Rl = rotz(.5) @ rotx(.05); lc = np.array([1.22, -2.55, .10])
for h_, mt_ in (((.62, .62, .07), 'p_red'), ((.08, .632, .077), 'goldm'), ((.632, .08, .078), 'goldm')): m.box(lc, h_, mt_, .2, Rl, bevel=.012 if mt_ == 'p_red' else 0)
# candy-cane chute above the first step
e = pts[0] + (0, 0, 1.55); m.tube([e + (-1.6, 1.6, .75), e + (-.8, .8, .62), e + (-.35, .35, .48), e + (-.08, .08, .22), e], .27, 'candy', 24, cap=False, uvs=(1, .9)); m.tube([e + (0, 0, -.015), e + (0, 0, .03)], .295, 'goldm', 24, cap=False)
m.tube([e + (-1.55, 1.55, .5), e + (-1.55, 1.55, -7)], .07, 'candy', 14, uvs=(1, .8))
for x, y, h, r, sn in [(-3.3, 1.6, 4.4, 1.5, 1), (3.35, 2.2, 4.9, 1.6, 2)]: tree(m, (x, y, -.1), h, r, sn, 1.0, .38, lights=90, orn=34, bulb_r=.036, orn_r=.09, star=True)
for k in range(46):
    x, y = g.uniform(-12, 12), g.uniform(4.0, 23); s = g.uniform(3.0, 6.0); tree(m, (x, y, float(fn(np.array([x, y, 0.]))) - .1), s, s * .31, 20 + k, .42, .85, star=False, needles=y < 12)
snowman(m, (2.5, -1.0, 0), .82, -1.75); cabin(m, (3.7, 8.2, .3), 3.4, 3, 2.0, -math.pi / 2 - .3, wall='brick'); cabin(m, (-4.6, 9.5, .3), 3.2, 3, 1.9, -math.pi / 2 + .35)
for x, y, f in ((-2.0, -2.2, 0), (2.0, -2.6, math.pi), (-2.5, -.4, 0)): candy_cane(m, (x, y, -.05), 1.25, .06, f)
garland(m, [(-4.4, .5, 4.3), (-2.4, 3.4, 5.2), (.4, 4.2, 6.1), (2.6, 3.2, 5.4), (4.6, .3, 4.4)], .45, 12, bulb_r=.05)
for x, y, s, p in ((-1.9, -1.2, .42, 1), (2.35, -2.3, .34, 4), (-1.75, -2.9, .30, 6), (2.7, -.2, .5, 3)): gift(m, (x, y, 0), (s, s, s * .85), *PAPERS[p], R=rotz(g.uniform(0, 1.5)), snowtop=.05)
# ---- marbles
st = [T0 + q * T for q in starts]; pos, rot, ex = hop.path_marbles(pts, st, T, F, FPS, R, .34, e + (0, 0, .1)); M = len(st); sm = Sim(F + 1)
for sx, sy in ((1, 0), (-1, 0), (0, 1), (0, -1)): c = Rb @ np.array([sx * hw, sy * hw, 0]); sm.prim('box', (bx[0] + c[0], bx[1] + c[1], hh / 2), (tk if sx else hw + tk, hw + tk if sx else tk, hh / 2), Rb, 6, e=.3)
sm.prim('box', (bx[0], bx[1], .10), (hw, hw, .10), Rb, 6, e=.3); sm.prim('box', (0, 0, -.5), (6, 6, .5), None, 5, e=.1, roll=2)
for i, (te, p, _) in enumerate(ex):
    tgt = np.array([bx[0] + g.uniform(-.25, .25), bx[1] + g.uniform(-.25, .25), .4]); vz = 2.2; tt = (vz + math.sqrt(vz * vz + 2 * 9.81 * (p[2] - tgt[2]))) / 9.81; sm.add(p, R, te, ((tgt[0] - p[0]) / tt, (tgt[1] - p[1]) / tt, vz), w=(6, 2, 0))
sp, sr, ev = sm.run(110)
for i, (te, p, Rl0) in enumerate(ex):
    f0 = int(math.ceil(te * FPS)); pos[f0:, i] = sp[f0:F, i]; rot[f0:, i] = sr[f0:F, i] @ (sr[f0, i].T @ Rl0)
if __name__ == '__main__':
    mode = sys.argv[1]
    if mode in ('build', 'pv', 'render'):
        bl.start(F, samples=20, exposure=-.12, bloom=.42, thr=1.2, sat=1.06, look='AgX - Medium High Contrast'); parts = bl.finish_mesh(m)
        hits = [[T0 + (q + k) * T for q in starts] for k in range(8)]
        for k in range(8): bl.animate(parts[k], loc=np.c_[np.zeros((F, 2)), -.035 * hop.pulses(F, FPS, hits[k], .10)], glow=.06 + hop.pulses(F, FPS, hits[k], .32, 1.5))
        bl.world((.035, .035, .16), (.62, .20, .30), .7, strength=.72); bl.light('SUN', (-4, -6, 7), (0, 0, 1.5), 3.0, (1, .86, .74), .12); bl.light('AREA', (5, -6, 5), (0, 0, 2), 160, (.55, .65, 1), 4, shadow=False); bulb_lights(m, 34, 5, 2.6)
        sty = [STYLES[(i * 5 + 1) % 12] for i in range(M)]; bl.marbles('m01', pos, R, [MCOL[s[1]] for s in sty], [s[0] for s in sty], [MCOL[s[2]] for s in sty], rot, OUT + '/cache')
        bl.snowfall((0, 1, 3.6), (12, 14, 10), 3600, .012); t = np.linspace(0, 1, F); q = t * t * (3 - 2 * t); bl.camera(np.c_[-1.2 + 2.0 * q, -9.6 + .6 * q, 5.0 - .9 * q], np.c_[.02 + 0 * q, 0 * q, 2.92 - .12 * q], 44, F=F); bl.save(f'{OUT}/{NAME}.blend', '01')
        if mode == 'pv': bl.preview(BUILD + '/tmp/s01.png', [int(x) for x in sys.argv[2].split(',')])
        if mode == 'render': finish(bl.st['name'])
    if mode == 'audio':
        a = aud.Track(DUR, 1)
        for b in range(NB):
            t = T0 + b * T; act = sum(1 for q in starts if q <= b < q + 8); n = mel[b]
            if n > 0: a.note(t, n, .50); a.note(t, n + 12, .08, 'spark', .3)
            elif n < 0: a.note(t, -n + 12, .10, 'spark', -.3)
            if act >= 2 and b % 2 == 0: a.chord(t, chs[b], .05 + .012 * min(act, 6), bass=.30)
            if act >= 4: q = aud.CH[chs[b]]; a.note(t + T / 2, 72 + q[(b * 2 + 1) % 3], .11, 'inner', -.4)
            if act >= 1: a.sleigh(t, .030); a.sleigh(t + T / 2, .014) if act >= 4 else None
        a.chord(T0 + NB * T, 'C', .16, bass=.4); a.note(T0 + NB * T, 84, .4); a.note(T0 + NB * T, 96, .15, 'spark')
        for e_ in ev: a.knock(e_[0], e_[2], e_[3], .8)
        a.write(f'{OUT}/audio/01.wav')
    print(NAME, F, 'frames', round(DUR, 1), 's', M, 'marbles', 'in box', int((np.abs(sp[-1][:, :2] - bx).max(1) < .9).sum()))
