from common import *
# Twin stairs: a red and a green staircase coming down two gingerbread rooftops, meeting in one sleigh. Up on the Housetop.
NAME = '03 Gingerbread Rooftops'; BPM = 160; T = 60 / BPM; T0 = 1.0; R = .16; N = 9
D, E, G, A, C = 74, 76, 79, 81, 72
# Up on the Housetop (Benjamin Hanby, 1864, public domain), the verse in C: (beat, note)
V = [(0, G), (1, G), (1.5, A), (2, G), (3, E), (4, C), (5, E), (6, G), (8, A), (9, A), (10, G), (11, E), (12, D), (13, G), (14, E),
     (16, G), (17, G), (17.5, A), (18, G), (19, E), (20, C), (21, E), (22, G), (24, A), (25, A), (26, G), (27, E), (28, D), (29, G), (30, C)]
CHV = ['C'] * 8 + ['F'] * 2 + ['C'] * 2 + ['G'] * 2 + ['C'] * 2 + ['C'] * 8 + ['F'] * 2 + ['C'] * 2 + ['G7'] * 2 + ['C'] * 2
NB = 72; L = [(0, 'r'), (4, 'g'), (8, 'r'), (12, 'g')] + [(16 + 2 * i, 'rg'[i % 2]) for i in range(8)] + [(32 + i, 'rg'[i % 2]) for i in range(16)] + [(48 + i, c) for i in range(16) for c in 'rg']
starts = [q for q, _ in L]; side = [c for _, c in L]; M = len(L); assert max(starts) + N <= NB
DUR = T0 + NB * T + 2.6; F = int(round(DUR * FPS)); m = Mesh(); std_mats(m, 3.0); papers(m); g = np.random.default_rng(4)
m.mat('ginger', lin('#b06a2c'), .03, tex=16, rough=.7); m.mat('icing', lin('#fbf7f0'), .05, rough=.28); m.mat('stepr', lin('#d8101f'), .06, rough=.16, hit=1.1); m.mat('stepg', lin('#0b8f36'), .06, rough=.16, hit=1.1)
m.mat('cocoa', lin('#4a2413'), .06, rough=.12); m.mat('mallow', lin('#fff8ee'), .03, rough=.6); m.mat('mug', lin('#c80f1e'), .06, tex=8, p=(.42,), c2=WHITE, rough=.15); m.mat('sugar', (1, 1, 1), .04, rough=.45)
m.mat('lolly_r', lin('#d3121f'), .06, tex=13, p=(5, 1.5, .62), c2=WHITE, rough=.15); m.mat('lolly_g', lin('#0b8f36'), .06, tex=13, p=(5, 1.5, .62), c2=WHITE, rough=.15); m.mat('wafer', lin('#a85f26'), .02, tex=15, p=(.20,), c2=lin('#8f4d1b'), rough=.6)
GUM = [lin(c) for c in ('#e3202e', '#12a33f', '#ffc12e', '#fbf7f0', '#ff6f9f', '#35b6d6')]
fn = lambda P: .10 * np.sin(P[..., 0] * .6 + 1) * np.cos(P[..., 1] * .5) + .03 * np.sin(P[..., 0] * 1.9) * np.sin(P[..., 1] * 1.5) + .02 * np.maximum(0, P[..., 1] - 6) ** 1.4 - .06
m.quad((-13 - EX, -9, 0), (26 + 2 * EX, 0, 0), (0, 32 + EX, 0), 'icing', .25, fn=fn)
A0, A1 = np.array([1.52, 3.35, 5.35]), np.array([.98, -1.15, 1.72]); PT = {}
def gumdrop(c, r, col): m.lathe([(r, 0), (r * 1.02, r * .25), (r * .86, r * .85), (r * .55, r * 1.25), (0, r * 1.38)], 'sugar', 16, c, vc=col)
def drip(a, b, n, r, mat='icing'):      # a scalloped icing edge
    for i in range(n):
        q = np.asarray(a) + (np.asarray(b) - np.asarray(a)) * (i + .5) / n; m.sphere(q, r, mat, 12, sc=(1.15, 1.0, 1.0 + .7 * ((i * 7) % 3) / 2))
objs = {'r': [], 'g': []}
for sd, sx in (('r', -1), ('g', 1)):
    P = A0 + (A1 - A0) * np.linspace(0, 1, N)[:, None]; P = P * (sx, 1, 1); PT[sd] = [p for p in P]; d = P[-1] - P[0]; dn = d / np.linalg.norm(d); sl = np.linalg.norm(d) + 1.5; c = (P[0] + P[-1]) / 2; ra = math.atan2(P[0][2] - P[-1][2], P[0][1] - P[-1][1])
    yaw = math.atan2(d[0], -d[1]); Rr = rotz(yaw) @ rotx(ra); up = Rr[:, 2]; W = 1.02
    rc = c - np.array([0, 0, .60]); m.box(rc, (W + .14, sl / 2, .11), 'ginger', .3, Rr, bevel=.05); m.box(rc + up * .12, (W + .06, sl / 2 - .06, .035), 'wafer', .3, Rr)
    for ex_ in (-1, 1):
        a = rc + Rr @ np.array([ex_ * (W + .10), -sl / 2, .10]); b = rc + Rr @ np.array([ex_ * (W + .10), sl / 2, .10]); drip(a, b, 26, .115)
        for i in range(8): gumdrop(rc + Rr @ np.array([ex_ * (W - .10), -sl / 2 + .4 + i * (sl - .8) / 7, .15]), .125, GUM[(i * 2 + (ex_ > 0) + (sx > 0)) % 6])
    drip(rc + Rr @ np.array([-W - .1, -sl / 2, .05]), rc + Rr @ np.array([W + .1, -sl / 2, .05]), 11, .125)
    # house body under the roof, front wall, door and windows
    fy, fz = P[-1][1] - .25, P[-1][2] - .95; bx = P[-1][0] + sx * .05; Rw = rotz(yaw)
    for q in range(9):
        t = q / 8; pz = P[-1] + (P[0] - P[-1]) * t; h = pz[2] - .85
        m.box((pz[0], pz[1] + .02, h / 2), (W - .02, .32, h / 2), 'ginger', .4, Rw)
    fr = P[-1] + Rw @ np.array([0, -.35, 0]); fr[2] = 0
    m.box(fr + (0, 0, .40) + Rw @ np.array([0, -.03, 0]), (.22, .05, .40), 'red' if sx > 0 else 'green', .3, Rw, bevel=.04); m.sphere(fr + Rw @ np.array([.13, -.10, .40]), .035, 'goldm', 10); drip(fr + Rw @ np.array([-.26, -.03, .84]), fr + Rw @ np.array([.26, -.03, .84]), 5, .06)
    for wx in (-.62, .62):
        m.box(fr + Rw @ np.array([wx, -.01, .50]), (.20, .025, .20), 'warmwin', .3, Rw)
        for a_, b_ in (((-.2, -.2), (.2, -.2)), ((-.2, .2), (.2, .2)), ((-.2, -.2), (-.2, .2)), ((.2, -.2), (.2, .2)), ((0, -.2), (0, .2)), ((-.2, 0), (.2, 0))): m.tube([fr + Rw @ np.array([wx + a_[0], -.05, .5 + a_[1]]), fr + Rw @ np.array([wx + b_[0], -.05, .5 + b_[1]])], .028, 'icing', 8)
    for wx in (-W + .02, W - .02): m.tube([fr + Rw @ np.array([wx, -.06, -.05]), fr + Rw @ np.array([wx, -.06, .92])], .085, 'candy' if sx < 0 else 'candyg', 14, uvs=(1, .8))
    top = P[0] + np.array([0, .55, .15]); m.box(top + (sx * .45, .1, -.1), (.30, .30, .85), 'ginger', .3, Rw); drip(top + (sx * .45 - .33, -.22, .72), top + (sx * .45 + .33, -.22, .72), 5, .11); mound(m, top + (sx * .45, .1, .74), .38, .38, .22, Rw, 3, mat='icing')
    for k in range(N):
        objs[sd].append(m.begin()); ol = []
        for a in np.linspace(0, 2 * math.pi, 33)[:-1]: q = (abs(math.cos(a)) ** 3.2 + abs(math.sin(a)) ** 3.2) ** (-1 / 3.2); ol.append((.68 * q * math.cos(a), .285 * q * math.sin(a)))
        m.prism(np.array(ol), -.22, -.0, 'stepr' if sd == 'r' else 'stepg', P[k], Rw, bevel=.09); m.prism(np.array(ol) * 1.03, -.30, -.17, 'icing', P[k], Rw, bevel=.12)
        for q in (-.52, .52): m.sphere(P[k] + Rw @ np.array([q, 0, -.0]), .05, 'icing', 10)
        m.end(); m.tube([P[k] - (0, -.10, .25), P[k] - (0, -.10, .62)], .09, 'icing', 10, cap=False)
mc = np.array([0., -2.75]); MR, MH = .98, 1.12
m.lathe([(0, .02), (MR - .06, .02), (MR, .08), (MR, MH), (MR - .035, MH + .03), (MR - .07, MH), (MR - .07, .12), (0, .12)], 'mug', 56, (*mc, 0), uvs=(6.16, 1), smooth=False)
m.tube([mc.tolist() + [0] + np.array([MR * .95, 0, .92]), mc.tolist() + [0] + np.array([MR + .30, 0, .92]), mc.tolist() + [0] + np.array([MR + .44, 0, .72]), mc.tolist() + [0] + np.array([MR + .44, 0, .45]), mc.tolist() + [0] + np.array([MR + .28, 0, .26]), mc.tolist() + [0] + np.array([MR * .95, 0, .24])] if False else [np.array([mc[0] + a, mc[1], b]) for a, b in ((MR * .95, .92), (MR + .30, .92), (MR + .44, .72), (MR + .44, .45), (MR + .28, .26), (MR * .95, .24))], .085, 'mug', 14)
m.disc((*mc, .30), MR - .07, 'cocoa', 48); mal = []
for i in range(7): a = i * 2.4; q = (mc[0] + .55 * math.cos(a) * (i % 3 + 1) / 3, mc[1] + .55 * math.sin(a) * (i % 3 + 1) / 3, .33); mal.append(q); m.lathe([(0, 0), (.09, 0), (.115, .03), (.115, .15), (.09, .18), (0, .18)], 'mallow', 20, q, R=rotx(.3 * math.sin(i)) @ roty(.25 * math.cos(i * 2)))
for x, y, s, mt in ((-2.15, -2.3, 1.0, 'lolly_r'), (2.2, -2.0, 1.15, 'lolly_g'), (-2.75, -.6, 1.35, 'lolly_g'), (2.85, -.2, 1.4, 'lolly_r'), (0, 2.6, 1.1, 'lolly_r')):
    Rl = rotx(math.pi / 2) @ rotz(.4 * x); m.tube([(x, y, -.1), (x, y, 1.05 * s)], .045 * s, 'icing', 10); m.sphere((x, y, 1.05 * s + .55 * s), .58 * s, mt, 32, sc=(1, .22, 1)); 
    o = np.array([x, y - .135 * s, 1.60 * s]); m.disc(o, .50 * s, mt, 48, R=rotx(math.pi / 2)[:, :] , uvs=1.0)
for k in range(34):        # gumdrop fir trees with icing
    a = g.uniform(-9, 9); y = g.uniform(3.5, 17)
    if abs(a) < 3.1 and y < 6.5: continue
    h = g.uniform(1.8, 4.2); z = float(fn(np.array([a, y, 0.]))); col = [lin('#17803a'), lin('#1fa050'), lin('#ff8fb0'), lin('#4cc3c9')][k % 4]
    for j in range(4): rr = h * .30 * (1 - j * .21); m.lathe([(rr, 0), (rr * .97, .07 * h), (rr * .45, .26 * h), (rr * .1, .30 * h)], 'sugar', 26, (a, y, z + h * (.10 + .21 * j)), vc=col); m.lathe([(rr * 1.03, .01 * h), (rr * 1.05, .045 * h), (rr * .93, .085 * h)], 'icing', 26, (a, y, z + h * (.10 + .21 * j)))
    m.tube([(a, y, z - .1), (a, y, z + h * .15)], .07 * h, 'ginger', 12); m.sphere((a, y, z + h * .94), .06 * h, 'icing', 12)
for i, (x, y) in enumerate([(-1.75, -3.4), (1.5, -3.75), (-1.3, -3.95), (1.95, -3.1), (-2.5, -3.0), (2.6, -3.5)]): gumdrop((x, y, -.03), .20 + .05 * (i % 3), GUM[i % 6])
garland(m, [(-2.7, 3.2, 6.6), (0, 3.6, 7.3), (2.7, 3.2, 6.6)], .5, 13, bulb_r=.07); garland(m, [(-1.05, -1.75, 1.35), (1.05, -1.75, 1.35)], .22, 9, bulb_r=.05)
# ---- marbles
X = {}; pos = np.full((F, M, 3), np.nan, np.float32); rot = np.zeros((F, M, 3, 3), np.float32); ex = [None] * M; sm = Sim(F + 1)
for sd in 'rg':
    ii = [i for i in range(M) if side[i] == sd]; e = PT[sd][0] + (0, .25, 1.6); p, r, x = hop.path_marbles(PT[sd], [T0 + starts[i] * T for i in ii], T, F, FPS, R, .30, e, seed=ord(sd)); pos[:, ii], rot[:, ii] = p, r
    for j, i in enumerate(ii): ex[i] = x[j]
sm.prim('disc', (*mc, .22), (MR, .08), None, 5, e=.12, roll=1.5); sm.prim('box', (0, 0, -.55), (8, 8, .5), None, 5, e=.1, roll=2)
for k in range(36): a = k * 2 * math.pi / 36; sm.prim('box', (mc[0] + (MR - .03) * math.cos(a), mc[1] + (MR - .03) * math.sin(a), MH / 2), (.035, .10, MH / 2), rotz(a), 3, e=.35)
for q in mal: sm.prim('ball', (q[0], q[1], q[2] + .09), (.11,), None, 5, e=.1)
for i, (te, p, _) in enumerate(ex):
    tg = np.array([mc[0] + g.uniform(-.35, .35), mc[1] + g.uniform(-.3, .4), .7]); vz = 2.6; tt = (vz + math.sqrt(vz * vz + 2 * 9.81 * (p[2] - tg[2]))) / 9.81; sm.add(p, R, te + (.02 if side[i] == 'g' else 0), ((tg[0] - p[0]) / tt, (tg[1] - p[1]) / tt, vz), w=(6, 2, 0))
sp, sr, ev = sm.run(110)
for i, (te, p, Rl0) in enumerate(ex):
    f0 = int(math.ceil((te + .02) * FPS))
    if f0 < F: pos[f0:, i] = sp[f0:F, i]; rot[f0:, i] = sr[f0:F, i] @ (sr[f0, i].T @ Rl0)
if __name__ == '__main__':
    mode = sys.argv[1]
    if mode in ('build', 'pv', 'render'):
        bl.start(F, samples=20, exposure=-.42, bloom=.25, thr=1.4, sat=1.1, look='AgX - Medium High Contrast'); parts = bl.finish_mesh(m)
        for sd in 'rg':
            for k, o in enumerate(objs[sd]): h = [T0 + (starts[i] + k) * T for i in range(M) if side[i] == sd]; bl.animate(parts[o], loc=np.c_[np.zeros((F, 2)), -.04 * hop.pulses(F, FPS, h, .10)], glow=.02 + hop.pulses(F, FPS, h, .28))
        bl.world((.05, .36, .62), (.50, .86, .95), 0, strength=.72); bl.light('SUN', (-5, -5.5, 7), (0, 0, 1.5), 4.4, (1, .90, .78), .10); bl.light('AREA', (5, -7, 5), (0, 0, 2), 120, (.75, .85, 1), 4, shadow=False)
        sr_ = [('mint', 'white', 'red'), ('plastic', 'red', 'red'), ('metal', 'red', 'red'), ('dots', 'red', 'white'), ('stripe', 'white', 'red')]; sg_ = [('mint', 'white', 'green'), ('plastic', 'green', 'green'), ('metal', 'green', 'green'), ('dots', 'green', 'white'), ('stripe', 'white', 'green')]
        sty = [(sr_ if side[i] == 'r' else sg_)[(i // 2 if i > 3 else i // 2) % 5] for i in range(M)]; bl.marbles('m03', pos, R, [MCOL[s[1]] for s in sty], [s[0] for s in sty], [MCOL[s[2]] for s in sty], rot, OUT + '/cache')
        bl.snowfall((0, 0, 4), (12, 13, 10), 2200, .013, emit=.9); t = np.linspace(0, 1, F); q = t * t * (3 - 2 * t); bl.camera(np.c_[1.3 - 2.6 * q, -10.3 + .4 * q, 6.4 - .7 * q], np.c_[0 * q, 0 * q, 2.70 - .10 * q], 42, F=F); bl.save(f'{OUT}/{NAME}.blend', '03')
        if mode == 'pv': bl.preview(BUILD + '/tmp/s03.png', [int(x) for x in sys.argv[2].split(',')])
        if mode == 'render': finish(bl.st['name'])
    if mode == 'audio':
        a = aud.Track(DUR, 3); vs = [(b + 32 * r, n) for r in range(2) for b, n in V] + [(64 + b - 24, n) for b, n in V if b >= 24]
        for b, n in vs: a.note(T0 + b * T, n, .46, pan=-.15); a.note(T0 + b * T, n + 12, .07, 'spark', .3)
        for b, n in vs:
            if b >= 32: a.note(T0 + b * T, {G: E, A: C + 5, E: C, D: 71, C: 67}[n], .17, 'inner', .4)
        for b in range(NB):
            t = T0 + b * T; c = (CHV * 3)[b if b < 64 else b - 64 + 24]; act = sum(1 for q in starts if q <= b < q + N)
            if b % 2 == 0: a.note(t, 36 + aud.CH[c][0] % 12, .26, 'bass')
            elif b >= 8:
                for x in aud.CH[c]: a.note(t, 60 + x, .05 + .005 * min(act, 8), 'inner', .2)
            a.sleigh(t, .026); a.sleigh(t + T / 2, .014) if b >= 16 else None
        for x in (60, 67, 72, 76, 84): a.note(T0 + NB * T, x, .22, 'lead' if x > 80 else 'inner')
        for e_ in ev: a.knock(e_[0], e_[2], e_[3], .7)
        a.write(f'{OUT}/audio/03.wav')
    print(NAME, F, 'frames', round(DUR, 1), 's', M, 'marbles', 'in mug', int((np.hypot(*(sp[-1][:, :2] - mc).T) < MR).sum()))
