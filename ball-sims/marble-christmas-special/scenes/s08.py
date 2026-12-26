from common import *
# A bare tree in a cosy living room: marbles bounce off toy drums and hang themselves on it as ornaments. O Christmas Tree; the last one is the star.
from scipy.spatial.transform import Rotation as _R
Ro_ = lambda M: _R.from_matrix(M).as_rotvec(); Rv = lambda v: _R.from_rotvec(v).as_matrix()
NAME = '08 Marbles Decorate the Tree'; g = np.random.default_rng(14); E8 = .285; T0 = 1.3; TF = 3 * E8; DUR = 32.0; F = int(DUR * FPS); t = np.arange(F) / FPS; TB = (0, .55, 0); H, RT = 4.55, 1.72
def melody():
    src = open(REPO + '/marble-stair-designs/songs.py').read(); i = src.index('def _christmas_tree'); ns = dict(G4=67, B4=71, C5=72, D5=74, E5=76, F5=77, G5=79, A5=81); exec(src[i:src.index('\ndef ', i + 9)], ns); return ns['_christmas_tree']()
mel, cho = melody(); ons = [(i, n) for i, n in enumerate(mel) if n > 0]; PH = [0, 24, 48, 72, 96]; NP = [1, 2, 3, 4]
DR = np.array([(-.86, -2.35, .50), (0, -2.62, .44), (.86, -2.35, .50)]); DW = .37
S3 = lambda a, b: (lambda x: x * x * (3 - 2 * x))(np.clip((t - a) / (b - a), 0, 1))
def plan(tips, dirs):
    """Which drum, when, and where on the tree each marble goes."""
    face = -dirs[:, 1] > -.12; P = tips[face] + dirs[face] * .03; ex = []
    for _ in range(4000):
        f = g.random() ** 1.25 * .93; a = -math.pi / 2 + g.uniform(-1.45, 1.45); z0 = H * .12; R = (RT * (1 - f) ** .86 + .05 * RT) * .93; ex.append((TB[0] + R * math.cos(a), TB[1] + R * math.sin(a), z0 + (H - z0) * f ** .92 * .97 - (.34 - .62 * f) * R * .8))
    C = np.concatenate([P, np.array(ex)]); C = C[C[:, 2] > .55]; w = np.r_[np.full(int((P[:, 2] > .55).sum()), 1.35), np.ones(len(C))][:len(C)]; hz = (C[:, 2] - .5) / (H - .6); d = np.full(len(C), 9.0); ev = []; zones = [(.0, .42), (.22, .74), (.0, 1.0), (.0, 1.0)]; j = 0
    for i, n in ons:
        p = max(k for k in range(4) if i >= PH[k]); lo, hi = zones[p]; ok = (hz >= lo) & (hz <= hi)
        for q in range(NP[p]):
            k = int(np.argmax(np.where(ok, d * w, -1))); d = np.minimum(d, np.linalg.norm(C - C[k], axis=1)); x = C[k]; b = 1 if NP[p] == 1 else (0, 2)[q] if NP[p] == 2 else (0, 1, 2)[q] if NP[p] == 3 else (0, 1, 1, 2)[q]
            if NP[p] == 1: b = 1
            ev.append([T0 + i * E8, b, x, q, n, p]); j += 1
    return ev
if __name__ == '__main__':
    mode = sys.argv[1]; m = Mesh(); std_mats(m, 3.0); papers(m)
    m.mat('floor', lin('#8a4f28'), .06, tex=5, p=(.30, 2.4), c2=lin('#5c3016'), rough=.28); m.mat('wall', lin('#17663f'), 0, tex=8, p=(.62,), c2=lin('#2f8a5a')); m.mat('cream', lin('#efe4cf'), .03); m.mat('ceil', lin('#d8ccb8'), 0)
    m.mat('brick', lin('#a3402c'), .0, tex=6, p=(.30, .10), c2=lin('#d9c8b4')); m.mat('rug', lin('#a80f1e'), 0, tex=9, p=(.42,), c2=lin('#0b5a27')); m.mat('fringe', lin('#f2e8d2'), 0); m.mat('skin', lin('#f6efe0'), .03, hit=1.6); m.mat('drumr', lin('#c40d1f'), .07); m.mat('knitr', lin('#c40d1f'), 0, tex=14, p=(.05,), c2=lin('#8d0915')); m.mat('fluff', lin('#fbfaf6'), 0)
    m.mat('soot', (.010, .008, .007), 0); m.mat('night', (.01, .02, .06), .05, emis=(.020, .055, .16)); m.mat('ember', (.3, .1, .02), 0, emis=(5, 1.5, .25)); m.mat('flame', (1, .6, .2), 0, emis=(5, 1.9, .35)); m.mat('mantle', lin('#5a2c14'), .05, tex=5, p=(.5, 3.0), c2=lin('#3c1c0c'), rough=.3); m.mat('candle', lin('#fff4dc'), .04, emis=(.35, .20, .07))
    bl.start(F, exposure=.10, bloom=.5); tips, dirs = tree(m, TB, H, RT, 21, 1.35, 0.0, star=False, tint=(1.15, 1.25, 1.1)); ev = plan(tips, dirs); N = len(ev); print('marbles', N, 'last', ev[-1][0])
    TL = [T0 + 23 * E8 + .35, T0 + 47 * E8 + .35, T0 + 71 * E8 + .35]; TS0 = T0 + 93 * E8; TS = TS0 + 1.05        # string lights by thirds, then the star
    if mode in ('build', 'pv', 'render'):
        # string lights: three groups, bottom to top
        Lp = []
        for k in range(330):
            f = 1 - math.sqrt(1 - (k + .5) / 330 * .95); z0 = H * .12; R = (RT * (1 - f) ** .86) * 1.0 + .07; a = 2 * math.pi * 10.5 * f + 1.0; Lp.append((TB[0] + R * math.cos(a), TB[1] + R * math.sin(a), z0 + (H - z0) * f * .98 - (.30 - .5 * f) * R * .8)); gr = 1 if z0 + (H - z0) * f < 1.75 else 2 if z0 + (H - z0) * f < 2.95 else 3
            m.bulb(Lp[-1], XLIGHTS[k % 4],   .028, .036, 1.3, gr, emis=5.5)
        m.begin(); star5(m, (0, 0, 0), .46, 'star', .3); m.end()
        # room
        m.quad((-7, -7, 0), (14, 0, 0), (0, 10.4, 0), 'floor', .12); m.quad((-7, 3.0, 0), (14, 0, 0), (0, 0, 7), 'wall', .12); m.quad((-7, 3.0, 6.6), (14, 0, 0), (0, -10, 0), 'ceil', .4); WX = 6.4 if WIDE else 4.0; m.quad((-WX, 3.0, 0), (0, -9, 0), (0, 0, 7), 'wall', .2, flip=True); m.quad((WX, 3.0, 0), (0, -9, 0), (0, 0, 7), 'wall', .2)
        for z, h, d in ((.55, .55, .05), (.10, .10, .08), (1.12, .035, .09), (6.42, .12, .12)): m.box((0, 2.98, z), (WX, d, h), 'cream', .15)
        for k in range(-4 if WIDE else 0, 16 if WIDE else 12): m.box((-3.6 + k * .66, 2.92, .62), (.25, .025, .34), 'cream', .1, bevel=.012)
        m.disc((0, -.7, .012), 2.75, 'rug', 96, seg=.12, uvs=1.0); m.lathe([(2.95, 0), (2.93, .02), (2.72, .022)], 'fringe', 96, (0, -.7, 0))
        # tree stand
        m.lathe([(.55, 0), (.58, .04), (.40, .30), (.36, .34), (0, .34)], 'redm', 48, (TB[0], TB[1], 0)); m.lathe([(.585, .03), (.60, .055), (.57, .085)], 'goldm', 48, (TB[0], TB[1], 0))
        # fireplace
        fx = -2.05; m.box((fx - .82, 2.55, 1.05), (.26, .45, 1.05), 'brick', .08); m.box((fx + .82, 2.55, 1.05), (.26, .45, 1.05), 'brick', .08); m.box((fx, 2.55, 1.86), (.58, .45, .24), 'brick', .08); m.box((fx, 2.75, 4.4), (.80, .28, 2.3), 'brick', .1); m.box((fx, 2.96, .8), (.60, .03, .85), 'soot', .1); m.box((fx, 2.5, 2.17), (1.22, .56, .075), 'mantle', .1, bevel=.015); m.box((fx, 2.0, .04), (1.2, .30, .04), 'brick', .1)
        for k, (x, r) in enumerate(((-.24, .3), (.2, -.25), (0, .1))): m.tube([(fx + x - .28, 2.48 + .1 * r, .16 + .10 * (k == 2)), (fx + x + .28, 2.48 - .1 * r, .16 + .10 * (k == 2))], .065, 'bark', 10)
        for k in range(7): x = fx + g.uniform(-.34, .34); m.lathe([(0, 0), (.055, .06), (.06, .13), (.028, .27 + .1 * (k % 3)), (0, .40 + .12 * (k % 3))], 'flame', 12, (x, 2.45 + g.uniform(-.05, .1), .18))
        for k in range(30): m.sphere((fx + g.uniform(-.4, .4), 2.4 + g.uniform(-.05, .2), .10 + g.uniform(0, .05)), .035, 'ember', 6)
        m.bulbs.append([fx, 2.15, .55, 9, 1.5, .60, .14, 0]); m.sprites.append([fx, 2.35, .45, .70, .26, .10, .02, 0])
        garland(m, [(fx - 1.2, 1.96, 2.24), (fx, 1.94, 2.24), (fx + 1.2, 1.96, 2.24)], .17, 13, .02, bulb_r=.034, power=.05)
        for k in range(120):
            u = g.random(); x = fx - 1.18 + 2.36 * u; z = 2.22 - .17 * abs(math.sin(u * 2 * math.pi)) + g.normal(0, .02); a = g.uniform(0, 6.28); m.tube([(x, 1.97, z), (x + .11 * math.cos(a), 1.93 + g.uniform(-.05, .03), z + .11 * math.sin(a))], [.018, .002], 'vcmatte', 4, vc=np.array(lin('#1f7036')) * g.uniform(.6, 1.5), cap=False)
        so = [(-.09, .62), (.09, .62), (.09, .22), (.13, .15), (.27, .12), (.31, .05), (.27, -.02), (.02, -.03), (-.07, .04), (-.09, .16)]
        for k, x in enumerate((-.72, 0, .72)):
            Rm = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float); mt = ['knitr', 'greenm', 'knitr'][k] if k != 1 else 'p_mint'; m.prism(so, -.05, .05, mt, (fx + x, 1.90, 1.42), Rm, bevel=.02); m.box((fx + x, 1.90, 2.00), (.115, .075, .065), 'fluff', .05, bevel=.03)
        for k, (x, h) in enumerate(((-.95, .42), (-.70, .30), (.98, .36))): m.lathe([(.05, 0), (.05, h - .01), (.02, h - .012), (0, h - .015)], 'candle', 16, (fx + x, 2.5, 2.245)); m.lathe([(0, 0), (.018, .03), (.012, .08), (0, .13)], 'flame', 10, (fx + x, 2.5, 2.245 + h)); m.bulbs.append([fx + x, 2.35, 2.35 + h, 3, .30, .15, .05, 0]); m.sprites.append([fx + x, 2.45, 2.31 + h, .20, .35, .17, .05, 0])
        snowman(m, (fx + .2, 2.4, 2.24), .34, -math.pi / 2)
        # window on a snowy night
        for wx in ((2.0,) if not WIDE else (2.0, 4.75, -4.75)):
            m.box((wx, 2.965, 2.75), (.86, .03, 1.28), 'night', .2); fr = [((wx - .90, 2.93, 2.75), (.07, .09, 1.36)), ((wx + .90, 2.93, 2.75), (.07, .09, 1.36)), ((wx, 2.93, 4.08), (1.0, .09, .08)), ((wx, 2.88, 1.44), (1.06, .17, .07)), ((wx, 2.93, 2.75), (.03, .05, 1.28)), ((wx, 2.93, 3.2), (.86, .05, .03)), ((wx, 2.93, 2.3), (.86, .05, .03))]
            for c, h in fr: m.box(c, h, 'cream', .1, bevel=.008)
            for x, w in ((wx - .45, .40), (wx + .45, .40)):
                for z in (1.52, 2.33, 3.23): mound(m, (x, 2.90, z), w, .05, .10, None, int(z * 10), 'snowcap', 14)
            for sx in (-1, 1):
                q = np.linspace(0, 1, 40); 
                for k in range(7): x = wx + sx * (.96 + .075 * k); m.tube([(x + .03 * math.sin(9 * u + k) * u, 2.80 + .035 * (k % 2), 4.35 - 3.0 * u) for u in q[::3]], .055, 'knitr', 10)
            m.tube([(wx - 1.7, 2.78, 4.40), (wx + 1.7, 2.78, 4.40)], .035, 'goldm', 12); wreath(m, (wx, 2.80, 3.22), .34, -math.pi / 2)
        wx = 2.0
        if WIDE:            # more room at the sides
            garland(m, [(x, 2.86, 6.1) for x in np.linspace(-6.2, 6.2, 9)], .45, 14, .018, bulb_r=.045, power=.06, reach=1.8)
            for j, (x, y, a_, h_) in enumerate(((-3.7, 1.6, .9, 1.2), (-4.6, 1.9, 1.1, .8), (-5.5, 1.5, .9, 1.5), (-4.0, .5, .6, .5), (3.7, 1.9, 1.0, .9), (4.7, 1.7, .9, 1.4), (5.6, 1.5, 1.0, .8), (4.3, .7, .6, .5), (-5.0, .6, .7, .6), (5.3, .5, .7, .7))): gift(m, (x, y, 0), (a_, a_ * .9, h_), *PAPERS[(j * 2 + 1) % 7], R=rotz(.35 * math.sin(j * 2.3)))
            for x, f_ in ((-5.6, 0), (5.6, math.pi)): snowman(m, (x, -.7, 0), 1.0, f_ + (-.7 if x < 0 else .7)); candy_cane(m, (x * .82, -1.5, 0), 1.5, .07, f_)
        # presents, toys, drums
        for j, (x, y, sx, sz, r) in enumerate(((-1.35, -.35, .62, .50, .3), (-1.62, .45, .75, .80, -.2), (1.35, -.25, .58, .62, -.35), (1.72, .5, .8, .6, .15), (1.55, .5, .5, .45, .5), (-1.9, -1.25, .46, .40, .7), (1.92, -1.2, .5, .36, -.5), (-.75, -.95, .38, .30, .2), (.72, -.98, .36, .34, -.4), (-2.6, .2, .7, 1.0, .1), (2.75, .7, .75, .9, -.2))): gift(m, (x, y, .02 + (.6 if j == 4 else 0)), (sx, sx * .9, sz), *PAPERS[(j * 3 + 1) % 7], R=rotz(r))
        for x, y, f in ((-2.45, -1.0, .3), (2.45, -.6, math.pi - .3)): candy_cane(m, (x, y, 0), 1.35, .06, f)
        drums = []
        for b, (x, y, z) in enumerate(DR):
            m.lathe([(DW, .02), (DW, z - .03)], 'drumr', 56, (x, y, .02)); drums.append(m.begin()); m.lathe([(DW * .99, -.012), (DW * .7, .002), (0, .004)], 'skin', 56, (x, y, z)); m.lathe([(DW + .005, -.085), (DW + .035, -.07), (DW + .035, .0), (DW + .012, .022), (DW - .03, .022), (DW - .035, .0)], 'goldm', 56, (x, y, z)); m.end(); m.lathe([(DW + .005, 0), (DW + .035, .015), (DW + .035, .085), (DW + .005, .10)], 'goldm', 56, (x, y, .01))
            for k in range(16): a0, a1 = k * math.pi / 8, (k + .5) * math.pi / 8; m.tube([(x + (DW + .014) * math.cos(a0), y + (DW + .014) * math.sin(a0), .10), (x + (DW + .014) * math.cos(a1), y + (DW + .014) * math.sin(a1), z - .06)], .011, 'fluff', 6, cap=False); m.tube([(x + (DW + .014) * math.cos(a1), y + (DW + .014) * math.sin(a1), z - .06), (x + (DW + .014) * math.cos(a1 + math.pi / 16), y + (DW + .014) * math.sin(a1 + math.pi / 16), .10)], .011, 'fluff', 6, cap=False)
        # ornament caps
        caps = []
        for j_, e in enumerate(ev): caps.append(m.begin()); cc = e[2] + (0, 0, (.115, .125, .10, .11)[j_ % 4] * .955); m.lathe([(.040, 0), (.040, .040), (.030, .048), (0, .050)], 'goldm', 12, cc); m.tube([tuple(cc + (.018 * math.cos(a), 0, .066 + .018 * math.sin(a))) for a in np.linspace(0, 2 * math.pi, 11)], .006, 'goldm', 5, cap=False, closed=True); m.end()
        m.bulbs.append([0, -5.5, 5.2, 40, 5.8, 4.5, 3.2, 0]); m.bulbs.append([2.6, -3.5, 4.5, 30, 1.8, 1.3, .85, 0]); m.bulbs.append([0, -1.5, 6.2, 14, 1.6, 1.15, .75, 0])
        parts = bl.finish_mesh(m); bl.st['meta'].update(groups=4); star, dr, cp = parts[0], parts[1:4], parts[4:]
        bl.world((.004, .004, .008), (.02, .015, .012), 0, strength=1.0); bl.st['meta']['skymode'] = 0; bl.light('SUN', (-2.6, -5.2, 5.4), (0, 0, 1.4), 1.7, (1, .87, .72), .15)
        gn = np.ones((F, 4), np.float32)
        for k in range(3):
            u = t - TL[k]; on = np.clip(u / .12, 0, 1); fl = np.where((u > 0) & (u < .5), .55 + .45 * np.sign(np.sin(u * 40)), 1); gn[:, k + 1] = .03 + on * fl * (1 + .10 * np.sin(5 * t + 2 * k)) * .97
        gn[:, 1:] *= (1 + .9 * np.exp(-np.maximum(t - TS, 0) / .5) * (t >= TS))[:, None]; bl.st['gains.f32'] = gn
        # marbles: side entry -> drum -> tree
        sty = [('metal', 'red', 'red'), ('metal', 'gold', 'gold'), ('mint', 'white', 'red'), ('metal', 'silver', 'silver'), ('dots', 'red', 'white'), ('metal', 'red', 'red'), ('stripe', 'white', 'green'), ('band', 'gold', 'white'), ('metal', 'blue', 'blue'), ('dots', 'white', 'red'), ('metal', 'green', 'green'), ('metal', 'gold', 'gold')]
        MM = N + 1; pos = np.full((F, MM, 3), np.nan, np.float32); rot = np.zeros((F, MM, 3, 3), np.float32); rot[:] = np.eye(3); rad = np.array([(.115, .125, .10, .11)[j % 4] for j in range(N)] + [.17]); land = []; hits = [[], [], []]; pd = [[] for _ in range(F)]
        for j in range(MM):
            last = j == N
            if last: th, b, x, q, n, p = TS0, 1, np.array([TB[0], TB[1], H * 1.03 + .20]), 0, 72, 3; Tf = TS - TS0
            else: (th, b, x, q, n, p), Tf = ev[j], TF
            r = rad[j]; jx = (.0 if NP[p] < 4 or b != 1 or last else (-.15 if q == 1 else .15)); D = DR[b] + (jx, 0, r); sd = -1 if b == 0 or (b == 1 and (j % 2 == 0)) else 1; E = np.array([sd * 2.1 + g.uniform(-.1, .1), -2.9 + g.uniform(-.2, .3), 2.5 + g.uniform(-.2, .3)]); Te = .62; hits[b].append(th); R0 = rotz(g.uniform(0, 6)) @ rotx(g.uniform(0, 3))
            k = (t >= th - Te) & (t < th); u = t[k] - th + Te; P = E + (D - E) * (u / Te)[:, None]; v0 = 1.0; G = 2 * (E[2] - D[2] + v0 * Te) / Te ** 2; P[:, 2] = E[2] + v0 * u - .5 * G * u * u; pos[k, j] = P; ax = hop.roll_axis(D - E); rot[k, j] = hop.rodr(ax, u * 7) @ R0; R1 = hop.rodr(ax, Te * 7) @ R0
            k = (t >= th) & (t < th + Tf); u = t[k] - th; pos[k, j], _ = hop.arc(D, x, .30 if not last else .55, Tf, u); al = np.clip(u / Tf, 0, 1); rv = Ro_(R1); rot[k, j] = np.array([rotz(0) @ Rv(rv * (1 - a) * 1.0) for a in al]) if k.any() else 0
            tl = th + Tf; k = t >= tl; u = t[k] - tl
            if last: land.append((tl, x, (1, .72, .25), 1)); continue
            dirx = np.array([x[0] - TB[0], x[1] - TB[1], 0]); dirx /= np.linalg.norm(dirx) + 1e-6; w = np.exp(-u / .45) * np.sin(13 * u) * .055; pos[k, j] = x + dirx * w[:, None]; pos[k, j, 2] -= .02 * np.exp(-u / .3) * np.sin(16 * u); rot[k, j] = np.eye(3)
            c = pos[:, j] - x; c[~k] = (0, 0, -60); bl.animate(cp[j], loc=c); land.append((tl, x, MCOL[sty[(j * 5) % 12][1]], 0))
        s_ = [sty[(j * 5) % 12] for j in range(N)] + [('metal', 'gold', 'gold')]; bl.marbles('m08', pos, rad, [MCOL[a[1]] for a in s_], [a[0] for a in s_], [MCOL[a[2]] for a in s_], rot)
        u = t - TS; sc = np.where(u >= 0, 1 + .55 * np.exp(-np.maximum(u, 0) / .16) * np.cos(np.maximum(u, 0) * 18) - .55 * np.exp(-np.maximum(u, 0) / .05), 1); loc = np.tile([TB[0], TB[1], H * 1.03 + .22], (F, 1)).astype(float); loc[u < 0] = (0, 0, -60); bl.animate(star, glow=1.0, loc=loc, scale=np.maximum(sc, .2), rot=np.stack([rotz(.6 * math.exp(-max(x, 0) / .5) * math.sin(9 * x)) for x in u]))
        for b in range(3): dz = -hop.pulses(F, FPS, hits[b], .07, .035); bl.animate(dr[b], loc=np.c_[0 * t, 0 * t, dz], glow=hop.pulses(F, FPS, hits[b], .16, 1.0))
        h2 = np.random.default_rng(3); fl = h2.random((60, 5)); sn = h2.random((170, 4))
        for f in range(F):
            q = t[f]; R = pd[f]
            for k in range(60): a = (q * (.7 + .8 * fl[k, 0]) + fl[k, 1]) % 1; R.append((fx + (fl[k, 2] - .5) * .75 * (1 - .5 * a) + .04 * math.sin(6 * q + k), 2.38, .15 + a * .75, .10 * (1 - a) + .02, *(np.array((1.0, .38, .07)) * .55 * math.sin(math.pi * min(1, a * 1.15 + .02)) * (fl[k, 3] + .3)), 2))
            for k, wx in ((k, w_) for w_ in ((2.0,) if not WIDE else (2.0, 4.75, -4.75)) for k in range(170)): a = (sn[k, 0] - q * (.10 + .10 * sn[k, 1])) % 1; R.append((wx - .8 + 1.6 * ((sn[k, 2] + .05 * math.sin(q + k)) % 1), 2.91, 1.55 + 2.45 * a, .010 + .012 * sn[k, 3], .75, .82, .95, 1))
            for tl, x, c, big in land:
                a = q - tl
                if 0 <= a < .35 and not big: R.append((*(x + (0, -.14, 0)), .30 * (1 + a), *(np.array(c) * .8 * (1 - a / .35) ** 2), 2))
                if 0 <= a < .5 and not big:
                    h3 = np.random.default_rng(int(tl * 1000) % 99991)
                    for _ in range(4): v = h3.normal(0, .55, 3) + (0, -.5, .3); R.append((*(x + v * a - (0, 0, 1.2 * a * a)), .035, *(np.array((1, .8, .45)) * 1.5 * (1 - a / .5)), 2))
                if big and a >= 0:
                    h3 = np.random.default_rng(5)
                    if a < 2.2:
                        for _ in range(130): v = h3.normal(0, 1, 3); v = v / np.linalg.norm(v) * h3.uniform(.8, 3.2); e = 1 - math.exp(-a * 1.8); R.append((*(x + v * e / 1.8 * 1.2 - (0, .1, .55 * a * a)), .05, *(np.array((1, .75, .35)) * 2.0 * (1 - a / 2.2)), 2))
                    R.append((*(x + (0, -.1, 0)), .95 + .6 * math.exp(-a / .3), *(np.array((1, .62, .22)) * (.34 + .8 * math.exp(-a / .3))), 2))
        po = np.r_[0, np.cumsum([len(x) for x in pd])]; bl.st['poff.i32'] = po.astype(np.int32); bl.st['pdat.f32'] = np.array([y for x in pd for y in x], np.float32)
        q = .55 * S3(3, 15) + .45 * S3(TS0 - 5, TS); d = 7.6 + 1.35 * q; az = np.radians(-90 - 11 + 22 * S3(-6, DUR + 3)); L = np.c_[0 * t, -.3 + 0 * t, 1.80 + .74 * q]; cz = 2.55 + .55 * q
        bl.camera(np.c_[d * np.cos(az), d * np.sin(az), cz], L, 47 + 0 * t, F=F); bl.save('', '08')
        if mode == 'pv': bl.preview(BUILD + '/tmp/s08.png', [int(x) for x in sys.argv[2].split(',')])
        if mode == 'render': finish('08')
    if mode == 'audio':
        a = aud.Track(DUR, 8)
        for i, n in ons:
            q = T0 + i * E8; p = max(k for k in range(4) if i >= PH[k]); a.note(q, n, .36 + .03 * p)
            if p >= 1: a.note(q, n + 12, .06 + .03 * p, 'spark', .3)
            if p >= 3: a.note(q, n - 12, .10, 'inner', -.3)
        for s in range(1, 96, 3):
            q = T0 + s * E8; c = cho[s]; p = max(k for k in range(4) if s >= PH[k]); a.note(q, 36 + aud.CH[c][0] % 12 + (12 if aud.CH[c][0] % 12 < 5 else 0), .24 + .03 * p, 'bass')
            for j in (1, 2):
                if s + j < 96: [a.note(q + j * E8 + .01 * k, 60 + x, .06 + .015 * p, 'inner', (-.35, .35, 0)[k]) for k, x in enumerate(aud.CH[cho[s + j]])]
            if p >= 1: a.pad(q, 3 * E8, c, .014 + .006 * p)
            if p >= 2: [a.sleigh(q + j * E8, .035 if j == 0 else .02) for j in range(3)]
        for tl in TL: [a.note(tl + .045 * k, x, .10, 'spark', -.5 + k * .1) for k, x in enumerate((72, 76, 79, 84, 88, 91, 96, 100))]
        a.whoosh(TS0 + .1, .95, .10, 300, 3000)
        for k, x in enumerate((48, 60, 64, 67, 72, 76, 79, 84, 88, 91, 96)): a.note(TS + .02 * k, x, .26 if k == 7 else .15, 'bass' if x < 60 else 'lead' if x > 80 else 'inner')
        for k in range(5): a.sleigh(TS + k * .14, .05 - .008 * k)
        for e in ev: a.knock(e[0], 3.2, 5, .55, (e[1] - 1) * .5); a.knock(e[0] + TF, 1.6, 3, .8, float(np.clip(e[2][0] / 1.6, -1, 1)))
        a.write(f'{OUT}/audio/08.wav')
