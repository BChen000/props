from common import *
# The Christmas Backrooms: nine rooms, each filled by marbles. python3 backrooms.py ROOM pv 30,400,...  |  python3 backrooms.py ROOM render
FPS = 30; H_ = 2.9; YEL, YEL2 = lin('#cdb85a'), lin('#a8923c')
MIX = [('metal', 'red', 'red'), ('metal', 'green', 'green'), ('metal', 'gold', 'gold'), ('mint', 'white', 'red'), ('plastic', 'red', 'red'), ('stripe', 'white', 'green'), ('dots', 'red', 'white'), ('plastic', 'green', 'green'), ('metal', 'silver', 'silver'), ('dots', 'green', 'white'), ('band', 'gold', 'white'), ('mint', 'white', 'green')]
class Room:
    """One scene. Light groups: 0 always on, 1 ceiling lights, 2 Christmas lights, 3 special."""
    def __init__(s, k, dur=28.0, exposure=.1, seed=None):
        s.k = k; s.n = f'L1{k}'; s.dur = dur; s.F = int(dur * FPS); s.t = np.arange(s.F) / FPS; s.g = np.random.default_rng(100 + k if seed is None else seed); m = s.m = Mesh(); std_mats(m, 3.0); papers(m); s.sim = Sim(s.F + 1); bl.start(s.F, 1920, 1080, exposure=exposure, bloom=.34)
        m.mat('yel', YEL, 0, tex=2, p=(.42, 0, .42, .22), c2=YEL2); m.mat('carpet', lin('#a58f4e'), 0, tex=3, p=(34, .55)); m.mat('tiles', lin('#e6e0c8'), 0, tex=4, p=(.62, .62), c2=lin('#8d8668')); m.mat('panel', (.9, .9, .85), 0, emis=(1.7, 1.62, 1.28), group=1); m.mat('frame', lin('#d9d2b8'), .02); m.mat('void', (.004, .004, .004), 0); m.mat('skirt', lin('#b9a552'), .02); m.mat('cream', lin('#efe4cf'), .03); m.mat('fluff', lin('#fbfaf6'), 0)
        s.mbs = []; s.gn = np.ones((s.F, 4), np.float32); s.flick()
    S3 = lambda s, a, b: (lambda x: x * x * (3 - 2 * x))(np.clip((s.t - a) / (b - a), 0, 1))
    def flick(s, on=.75, off=1.25):
        """Tubes stutter on at the start and die at the end; the Christmas lights come on first and go out last."""
        t, D = s.t, s.dur; h = np.random.default_rng(900 + s.k); buzz = 1 + .012 * np.sin(2 * np.pi * 7.3 * t); a = np.ones(s.F)
        seq = [(0, 0), (on, .8), (on + .07, .05), (on + .20, .55), (on + .26, .08), (on + .42, 1.12), (on + .52, 1.0), (D - off - .5, 1), (D - off - .42, .35), (D - off - .34, 1), (D - off - .1, .5), (D - off, 0)]
        for x, y in seq: a[t >= x] = y
        for x in h.uniform(5, D - 4, 2): a[(t >= x) & (t < x + .07)] = .45; a[(t >= x + .13) & (t < x + .17)] = .7
        s.gn[:, 1] = a * buzz; s.gn[:, 2] = np.where((t >= .25) & (t < D - .22), 1, 0) * (1 + .06 * np.sin(3 * t)); s.gn[:, 3] = s.gn[:, 2]; s.gn[:, 0] = np.where(t < D - .22, 1, 0)
    def solid(s, c, h, R=None, mat=4, **k): s.sim.prim('box', c, h, R, mat, **{**dict(mu=.35, e=.35, roll=.35), **k})
    def shell(s, x0, x1, y0, y1, h, wall='yel', floor='carpet', ceil='tiles', seg=.22, fz=True, skirt='skirt', solid=True):
        m = s.m; w = [wall] * 4 if isinstance(wall, str) else wall; dx, dy = x1 - x0, y1 - y0
        if floor: m.quad((x0, y0, 0), (dx, 0, 0), (0, dy, 0), floor, .16)
        if ceil: m.quad((x0, y1, h), (dx, 0, 0), (0, -dy, 0), ceil, .31)
        m.quad((x0, y1, 0), (dx, 0, 0), (0, 0, h), w[0], seg); m.quad((x1, y0, 0), (-dx, 0, 0), (0, 0, h), w[1], seg); m.quad((x0, y0, 0), (0, dy, 0), (0, 0, h), w[2], seg); m.quad((x1, y1, 0), (0, -dy, 0), (0, 0, h), w[3], seg)
        if skirt:
            for c, hh in ((((x0 + x1) / 2, y1 - .012, .05), (dx / 2, .012, .05)), (((x0 + x1) / 2, y0 + .012, .05), (dx / 2, .012, .05)), ((x0 + .012, (y0 + y1) / 2, .05), (.012, dy / 2, .05)), ((x1 - .012, (y0 + y1) / 2, .05), (.012, dy / 2, .05))): m.box(c, hh, skirt, .4)
        if solid:
            if fz: s.solid(((x0 + x1) / 2, (y0 + y1) / 2, -1), (dx / 2 + 2, dy / 2 + 2, 1), mat=5, mu=.45, e=.32, roll=.5)
            for c, hh in ((((x0 + x1) / 2, y1 + 1, h / 2), (dx / 2 + 2, 1, h + 4)), (((x0 + x1) / 2, y0 - 1, h / 2), (dx / 2 + 2, 1, h + 4)), ((x0 - 1, (y0 + y1) / 2, h / 2), (1, dy / 2 + 2, h + 4)), ((x1 + 1, (y0 + y1) / 2, h / 2), (1, dy / 2 + 2, h + 4))): s.solid(c, hh)
    def block(s, x0, x1, y0, y1, h, mat='yel', skirt='skirt'):
        c = ((x0 + x1) / 2, (y0 + y1) / 2, h / 2); hh = ((x1 - x0) / 2, (y1 - y0) / 2, h / 2); s.m.box(c, hh, mat, .22, faces='xXyY'); s.solid(c, hh)
        if skirt: s.m.box((c[0], c[1], .05), (hh[0] + .012, hh[1] + .012, .05), skirt, .3, faces='xXyYZ')
    def panel(s, x, y, h, w=.62, d=1.24, p=1.5, reach=7.5, col=(1, .95, .74), mat='panel'):
        s.m.box((x, y, h - .012), (w / 2, d / 2, .012), mat, .3, faces='xXyYz'); fr = .02
        for c, hh in (((x - w / 2, y, h - .012), (fr, d / 2 + fr, .02)), ((x + w / 2, y, h - .012), (fr, d / 2 + fr, .02)), ((x, y - d / 2, h - .012), (w / 2, fr, .02)), ((x, y + d / 2, h - .012), (w / 2, fr, .02))): s.m.box(c, hh, 'frame', .4, faces='xXyYz')
        for q in (-.3, .3): s.m.bulbs.append([x, y + q * d, h - .30, reach, *(np.array(col) * p / 2), 1])
    def hole(s, x, y, h, w=1.24, d=1.24):
        """A missing ceiling tile: a black shaft going up."""
        s.m.box((x, y, h - .004), (w / 2, d / 2, .004), 'void', .4, faces='z')
        for c, hh in (((x - w / 2, y, h - .01), (.018, d / 2, .016)), ((x + w / 2, y, h - .01), (.018, d / 2, .016)), ((x, y - d / 2, h - .01), (w / 2, .018, .016)), ((x, y + d / 2, h - .01), (w / 2, .018, .016))): s.m.box(c, hh, 'frame', .4, faces='xXyYz')
    def pour(s, x, y, z, r, times, v=(0, 0, -2.5), nx=3, ny=3, jit=.15, ax=((1, 0, 0), (0, 1, 0))):
        """Drops one marble per time, walking a grid so that none overlap."""
        A, B = np.array(ax[0], float), np.array(ax[1], float); gap = 2.12 * r
        for i, q in enumerate(times):
            j = (i * 7) % (nx * ny); a, b = j % nx - (nx - 1) / 2, j // nx - (ny - 1) / 2; p = np.array([x, y, z], float) + A * (a * gap + s.g.uniform(-.05, .05) * r) + B * (b * gap + s.g.uniform(-.05, .05) * r); s.sim.add(tuple(p), r, float(q), tuple(np.array(v, float) + s.g.normal(0, jit, 3)), w=tuple(s.g.normal(0, 4, 3)))
    def times(s, t0, t1, n, ease=1.6): return t0 + (t1 - t0) * (np.arange(n) / n) ** (1 / ease)
    def lit_tree(s, x, y, h, r, seed, snow=.0, lights=150, orn=40, z=0, dens=1.0, group=2, star=True, power=.05, solid=True, **k):
        tree(s.m, (x, y, z), h, r, seed, dens, snow, lights=lights, orn=orn, star=False, group=group, power=power, reach=1.5, bulb_r=.024, orn_r=.055, **k)
        if star:
            if 'star%d' % group not in s.m.mnames: s.m.mat('star%d' % group, lin('#ffd24a'), .05, emis=(3.2, 2.0, .45), group=group)
            star5(s.m, (x, y, z + h * 1.03 + .08 * r), .20 * r, 'star%d' % group); s.m.bulbs.append([x, y, z + h * 1.03 + .3 * r, 3.5, .35, .24, .08, group])
        if solid: L = math.hypot(h, r); s.sim.prim('cone', (x, y, z + .06 * h), (r * .92 / L, h * .92 / L * 1.0, h * .9), None, 5, mu=.5, e=.12, roll=1) if False else s.sim.prim('cone', (x, y, z + .05 * h), (r / L, h / L, h * .9), None, 5, mu=.5, e=.15, roll=.8)
    def door(s, x, y, face, col='red', w=.95, h=2.05, wr=True):
        """A panelled door on a wall; face = angle it looks along."""
        R = rotz(face); T = lambda a, b, c: np.array([x, y, 0.]) + R @ np.array([a, b, c]); m = s.m; m.box(T(.02, 0, h / 2), (.03, w / 2, h / 2), col, .2, R)
        for c, hh in (((.03, -w / 2 - .05, h / 2), (.045, .055, h / 2 + .05)), ((.03, w / 2 + .05, h / 2), (.045, .055, h / 2 + .05)), ((.03, 0, h + .05), (.045, w / 2 + .10, .055))): m.box(T(*c), hh, 'cream', .2, R)
        for b in (-.22, .22):
            for c, q in ((.50, .33), (1.52, .36)): m.box(T(.052, b * w, c), (.008, .16 * w, q), col, .2, R, bevel=.007)
        m.sphere(T(.10, w * .40, 1.0), .04, 'goldm', 12)
        if wr: wreath(m, T(.09, 0, 1.50), .24, face)
    def go(s, cam, look, fov=52, sub=None, hand=1.0, pal=None, fog=0, vdamp=.02, sun=None, evmin=.6, **k):
        """Runs the physics, places everything and writes the scene. Returns what the sound needs."""
        p, q, ev = s.sim.run(sub or 90, evmin=evmin, vdamp=vdamp, **k) if len(s.sim.mb) else (np.zeros((s.F, 0, 3)), None, np.zeros((0, 7))); p, q = p[:s.F], q[:s.F]; s.p, s.ev = p, ev; M = p.shape[1]; r = np.array([b[3] for b in s.sim.mb]); print(s.n, 'marbles', M, 'below floor', int((p[-1][:, 2] < -.3).sum()), 'top', round(float(np.nanpercentile(p[-1][:, 2], 98)), 2), 'events', len(ev), flush=True)
        bl.finish_mesh(s.m) if not hasattr(s, 'parts') else None; bl.st['meta'].update(groups=4, skymode=0); bl.world((0, 0, 0), (0, 0, 0), 0); bl.st['meta']['skymode'] = 0
        if sun: bl.light('SUN', sun[0], sun[1], sun[2], sun[3], .2)
        if fog: bl.st['meta'].update(fogd=fog[0], fogc=fog[1])
        bl.st['gains.f32'] = s.gn; pal = pal or MIX; st_ = [pal[int(k)] for k in np.random.default_rng(s.k).integers(0, len(pal), M)]; s.pal = st_; bl.marbles(s.n, p, r, [MCOL[a[1]] for a in st_], [a[0] for a in st_], [MCOL[a[2]] for a in st_], q)
        if s.k == 7: bl.st['mb'][-1][1][:, 9] = .62
        t = s.t; h = lambda a, b, c: hand * (a * np.sin(.83 * t + b) + .6 * a * np.sin(1.71 * t + 2 * b) + .3 * a * np.sin(3.1 * t + c)); C = np.broadcast_to(np.asarray(cam, float), (s.F, 3)) + np.c_[h(.022, 1, 0), h(.015, 2, 1), h(.016, 3, 2)]; L = np.broadcast_to(np.asarray(look, float), (s.F, 3)) + np.c_[h(.05, 4, 1), h(.02, 5, 2), h(.035, 6, 3)]
        bl.st['vig'] = .30; bl.camera(C, L, np.broadcast_to(fov, (s.F,)), F=s.F); bl.save('', s.n)
def room1():
    s = Room(1, 28); m, t = s.m, s.t; s.shell(-7.2, 7.2, -4, 17, H_)
    for b in ((-7.2, -3.2, 2.6, 2.95), (3.0, 3.35, -1.2, 5.2), (3.35, 7.2, 4.85, 5.2), (-3.6, -3.25, 7.2, 12.5), (-1.6, 2.2, 14.2, 14.55), (4.0, 7.2, 9.6, 9.95), (-7.2, -5.2, 12.2, 12.5)): s.block(*b, H_)
    garland(m, [(2.94, y, 2.62) for y in (-1.1, .5, 2.1, 3.7, 5.15)], .26, 11, .016, bulb_r=.036, power=.05, reach=1.6, group=2); garland(m, [(-3.14, 2.65, 2.62), (-3.14, 2.9, 2.62)], .01, 2, group=2); garland(m, [(x, 2.54, 2.62) for x in (-7.1, -5.8, -4.5, -3.2)], .26, 9, .016, bulb_r=.036, power=.05, reach=1.6, group=2); garland(m, [(-3.19, y, 2.62) for y in (7.2, 9.0, 10.8, 12.4)], .26, 10, .016, bulb_r=.036, power=.05, group=2); garland(m, [(x, 14.14, 2.62) for x in (-1.6, .3, 2.2)], .26, 10, .016, bulb_r=.036, power=.05, group=2)
    P = [(x, y) for x in (-5.0, -1.24, 2.0, 5.6) for y in (-2.2, 1.5, 6.6, 11.0, 15.4)]
    for x, y in P: s.panel(x, y, H_, p=1.15)
    s.hole(.62, 4.34, H_); s.hole(-1.86, 8.68, H_); s.hole(1.86, 12.4, H_, .62, 1.24); s.lit_tree(.9, 11.2, 2.1, .78, 5, lights=130, orn=34); [gift(m, (x, y, 0), (a, a, a * .8), *PAPERS[j], R=rotz(j)) for j, (x, y, a) in enumerate(((.2, 10.5, .42), (1.55, 10.45, .5), (.75, 10.2, .32)))]
    for x, y, a in ((.2, 10.5, .42), (1.55, 10.45, .5), (.75, 10.2, .32)): s.solid((x, y, a * .4), (a / 2, a / 2, a * .4), mat=1)
    r = .125; s.pour(.62, 4.34, H_ + .5, r, np.r_[2.2, 3.6, 4.6, 5.3, 5.9, 6.4, s.times(6.8, 27, 620)], nx=4, ny=4); s.pour(-1.86, 8.68, H_ + .5, r, s.times(11, 27, 330), nx=4, ny=4); s.pour(1.86, 12.4, H_ + .5, r, s.times(14, 27, 180), nx=2, ny=4)
    q = s.S3(0, 27); s.go(np.c_[-.9 + 1.1 * q, -3.3 + 3.9 * q, 1.62 - .1 * q], np.c_[.3 + .3 * q, 8 + 0 * q, 1.05 - .1 * q], 50); return s
def room2():
    s = Room(2, 28, -.12); m, t = s.m, s.t; m.mat('cstripe', lin('#f4efe6'), .02, tex=1, p=(1.35, 1.35), c2=lin('#c8101e')); m.mat('upper', lin('#e9dfc0'), 0, tex=2, p=(.42, 0, .25, 0), c2=lin('#cdbf95')); m.mat('chk', lin('#c21a24'), .06, tex=15, p=(.5,), c2=lin('#f0e9da')); X, Y0, Y1, h = 1.55, -1.6, 21.0, 2.7
    s.shell(-X, X, Y0, Y1, h, ['cstripe'] * 4, 'chk', skirt=None); 
    for sx in (-1, 1): m.box((sx * (X - .03), (Y0 + Y1) / 2, .06), (.03, (Y1 - Y0) / 2, .06), 'goldm', .4); m.box((sx * (X - .03), (Y0 + Y1) / 2, 2.52), (.03, (Y1 - Y0) / 2, .05), 'goldm', .4)
    for k in range(7): s.panel(0, .3 + 3.1 * k, h, .62, 1.24, p=1.0, reach=6)
    for k in range(5):
        for sx in (-1, 1): s.door(sx * X, 2.1 + 4.1 * k + (.9 if sx > 0 else 0), 0 if sx < 0 else math.pi, ('green', 'red')[(k + (sx > 0)) % 2])
    for sx in (-1, 1): garland(m, [(sx * (X - .08), y, 2.44) for y in np.arange(-1.4, 21, 1.6)], .16, 8, .016, bulb_r=.036, power=.055, reach=1.5, group=2)
    r = .15; m.box((0, Y1 - 1.3, h - .004), (1.24, 1.1, .004), 'void', .4, faces='z')
    for j, (x, y) in enumerate(((-.62, Y1 - 1.8), (.62, Y1 - 1.8), (-.62, Y1 - .8), (.62, Y1 - .8))): s.pour(x, y, h + .5, r, s.times(1.6 + .11 * j, 26.5, 620, 1.15), v=(0, -1.0, -3), nx=3, ny=3)
    s.sim.g = (0, -1.35, -9.75); q = s.S3(0, 9); b = s.S3(9.5, 17); up = s.S3(9, 25); s.go(np.c_[.25 * np.sin(.2 * t), .2 + 3.0 * q - 2.7 * b, 1.40 + .22 * up], np.c_[0 * t, 12 - 4 * b, 1.15 - .1 * up], 54); return s
def room3():
    s = Room(3, 28, .05); m, t = s.m, s.t; h = 4.4; X0, X1, Y0, Y1 = -6.2, 6.2, -3.4, 11.5; px, py0, py1, D = 3.7, 1.0, 8.4, 1.5
    m.mat('wt', lin('#e9f1ee'), .07, tex=10, p=(.21, .010), c2=lin('#9db5b0')); m.mat('rt', lin('#c8121f'), .08, tex=10, p=(.21, .010), c2=lin('#e8d9d0')); m.mat('gt', lin('#0b8a3a'), .08, tex=10, p=(.21, .010), c2=lin('#d8e8dc')); m.mat('pipe', lin('#f4efe6'), .07, tex=1, p=(1.0, 1.1), c2=lin('#cf1220')); m.mat('cool', (.9, .95, 1), 0, emis=(1.7, 2.0, 2.1), group=1)
    s.shell(X0, X1, Y0, Y1, h, 'wt', None, 'wt', skirt=None, fz=False)
    for q in (((X0, Y0, 0), (X1 - X0, 0, 0), (0, py0 - Y0, 0)), ((X0, py1, 0), (X1 - X0, 0, 0), (0, Y1 - py1, 0)), ((X0, py0, 0), (-px - X0, 0, 0), (0, py1 - py0, 0)), ((px, py0, 0), (X1 - px, 0, 0), (0, py1 - py0, 0))): m.quad(*q, 'wt', .2)
    m.quad((-px, py0, -D), (2 * px, 0, 0), (0, py1 - py0, 0), 'wt', .2); m.quad((-px, py1, -D), (2 * px, 0, 0), (0, 0, D), 'wt', .2); m.quad((px, py0, -D), (-2 * px, 0, 0), (0, 0, D), 'wt', .2); m.quad((-px, py0, -D), (0, py1 - py0, 0), (0, 0, D), 'wt', .2); m.quad((px, py1, -D), (0, py0 - py1, 0), (0, 0, D), 'wt', .2)
    for c, hh, mt in (((0, py0 - .12, .03), (px + .24, .12, .035), 'rt'), ((0, py1 + .12, .03), (px + .24, .12, .035), 'rt'), ((-px - .12, (py0 + py1) / 2, .03), (.12, (py1 - py0) / 2, .035), 'gt'), ((px + .12, (py0 + py1) / 2, .03), (.12, (py1 - py0) / 2, .035), 'gt')): m.box(c, hh, mt, .2, bevel=.01); s.solid(c, hh, mat=3)
    for z, mt in ((1.05, 'rt'), (1.27, 'gt')): m.box((0, Y1 - .012, z), (6.2, .014, .105), mt, .3, faces='yzZ'); m.box((X0 + .012, 4, z), (.014, 7.5, .105), mt, .3, faces='XzZ'); m.box((X1 - .012, 4, z), (.014, 7.5, .105), mt, .3, faces='xzZ')
    k3 = dict(mat=3, mu=.3, e=.45, roll=.3)
    for c, hh in (((0, (Y0 + py0) / 2 - .5, -1), (8, (py0 - Y0) / 2 + .5, 1)), ((0, (Y1 + py1) / 2 + .5, -1), (8, (Y1 - py1) / 2 + .5, 1)), ((-(px + 8) / 2, 4, -1), ((8 - px) / 2, 9, 1)), (((px + 8) / 2, 4, -1), ((8 - px) / 2, 9, 1)), ((0, 4, -D - 1), (8, 9, 1))): s.solid(c, hh, **k3)
    for x in (-4.9, 4.9):
        for y in (0.2, 4.7, 9.3):
            m.lathe([(.36, 0), (.36, h)], 'wt', 32, (x, y, 0), uvs=(2.26, 1)); [m.lathe([(.372, z), (.372, z + .21)], mt, 32, (x, y, 0), uvs=(2.26, 1)) for z, mt in ((.9, 'rt'), (1.11, 'gt'))]; s.sim.prim('disc', (x, y, h / 2), (.37, h / 2), None, 3); garland(m, [(x + .40 * math.cos(a), y + .40 * math.sin(a), 2.0 + 1.9 * a / 18.8) for a in np.linspace(0, 18.8, 19)], .0, 3, .012, bulb_r=.034, power=.05, group=2)
    for x, z in ((-2.3, 2.45), (0, 3.05), (2.3, 2.45)):
        m.lathe([(.50, 0), (.56, .0), (.56, 1.7), (.62, 1.72), (.62, 1.9), (.50, 1.9), (.50, 1.7)], 'pipe', 40, (x, Y1, z), rotx(math.pi / 2)); m.lathe([(.50, 1.85), (.495, .2), (0, .19)], 'void', 40, (x, Y1, z), rotx(math.pi / 2)); R = rotx(math.pi / 2); s.sim.prim('tube', (x, Y1 - .8, z), (.50, 1.1), R, 6, e=.3); wreath(m, (x, Y1 - 1.93, z), .60, -math.pi / 2, bow=False, n=60)
    for x in (-3.4, 0, 3.4):
        for y in (-1.5, 2.6, 6.8): m.lathe([(.62, .0), (.58, .03), (0, .03)], 'cool', 40, (x, y, h - .03), rotx(math.pi)); m.lathe([(.66, -.03), (.62, .03)], 'goldm', 40, (x, y, h)); m.bulbs.append([x, y, h - .5, 9, 1.05, 1.25, 1.30, 1])
    for x, y, r_, mt in ((-5.2, 2.5, .62, 'redm'), (5.3, 6.7, .75, 'goldm'), (4.75, 2.2, .42, 'greenm'), (-5.3, 7.2, .5, 'goldm'), (-4.75, -1.3, .45, 'greenm')): m.sphere((x, y, r_), r_, mt, 56); m.lathe([(r_ * .2, 0), (r_ * .2, r_ * .2), (0, r_ * .22)], 'goldm', 20, (x, y, r_ * 1.95)); s.sim.prim('ball', (x, y, r_), (r_,), None, 3)
    s.lit_tree(5.4, 10.6, 2.6, .9, 8, lights=110, orn=26); s.lit_tree(-5.4, 10.6, 2.6, .9, 9, lights=110, orn=26); r = .165
    for j, (x, z) in enumerate(((0, 3.05), (-2.3, 2.45), (2.3, 2.45))): s.pour(x, Y1 - .15, z, r, s.times(1.8 + 2.6 * j, 27, (1220, 1000, 1000)[j], 1.25), v=(0, -3.6, 0), nx=2, ny=2, ax=((1, 0, 0), (0, 0, 1)))
    q = s.S3(0, 28); s.go(np.c_[-4.6 + 6.4 * q, -2.7 + .5 * np.sin(np.pi * q), 2.05 + .75 * q], np.c_[.2 - .3 * q, 5.6 + 0 * q, .25 + .1 * q], 50, evmin=.8, sub=100); return s
def room4():
    s = Room(4, 28, .28); m, t = s.m, s.t; h = 4.2; X, Y0, Y1 = 4.8, -4.4, 6.2; r = .15; B, bh = 1.25, 1.35
    for n_, src, k in (('w_red', 'p_red', .55), ('w_green', 'p_green', .55), ('w_plaid', 'p_plaid', .9), ('w_mint', 'p_candy', 1)):
        a = m.mats[m.mnames[src]].copy(); m.mnames[n_] = len(m.mats); m.mats.append(a); a[12] = {'w_red': .62, 'w_green': .42, 'w_plaid': .95, 'w_mint': 1.7}[n_]; a[13] = {'w_red': 0, 'w_green': .22, 'w_plaid': 0, 'w_mint': 1.7}[n_]
        if n_ == 'w_red': a[0:3] = lin('#f1ece0'); a[18:21] = lin('#cf1020')
    m.mat('w_floor', lin('#f4f1ea'), .06, tex=7, p=(.5, .22), c2=lin('#d3121f')); s.shell(-X, X, Y0, Y1, h, ['w_red', 'w_red', 'w_green', 'w_plaid'], 'w_floor', 'w_mint', skirt=None)
    m.box((0, Y1 - .02, h / 2), (.34, .03, h / 2), 'goldm', .25, faces='xXy'); m.box((0, Y1 - .025, 1.9), (X, .03, .34), 'goldm', .25, faces='yzZ'); m.box((0, 1, h - .02), (.34, (Y1 - Y0) / 2, .03), 'goldm', .3, faces='xXz')
    for sx in (-1, 1): m.box((sx * (X - .02), 1.6, h / 2), (.03, .30, h / 2), 'goldm', .25, faces='xXyY'); m.box((sx * (X - .025), 1, 1.9), (.03, (Y1 - Y0) / 2, .30), 'goldm', .25, faces='xXzZ')
    m.box((0, 1.6, h - .025), (X, .30, .03), 'goldm', .3, faces='yYz')
    for a in np.arange(6) * math.pi / 3 + .52:               # the bow on the far wall
        q = np.linspace(0, 2 * math.pi, 21); L = 1.25; P = np.stack([L * (.5 - .5 * np.cos(q)), .34 * L * np.sin(q)], 1); pts = [(P[i, 0] * math.cos(a), Y1 - .42 - P[i, 1], 1.9 + P[i, 0] * math.sin(a)) for i in range(21)]; ribbon(m, pts, .24, 'redm', np.array([-math.sin(a), 0, math.cos(a)]))
    m.sphere((0, Y1 - .5, 1.9), .24, 'redm', 24)
    for k in range(6):
        for sx in (-1.9, 1.9): s.panel(sx, Y0 + 1.0 + k * 1.75, h, .62, 1.0, p=.95, reach=7) if k % 2 == 0 else None
    garland(m, [(-X + .1, Y0 + .1, h - .25), (-X + .1, Y1 - .1, h - .25), (X - .1, Y1 - .1, h - .25), (X - .1, Y0 + .1, h - .25)], .45, 34, .018, bulb_r=.045, power=.07, reach=1.8, group=2)
    y0 = 1.9; w = .07         # the giant open present
    for c, hh in (((0, y0 - B, bh / 2), (B + w, w, bh / 2)), ((0, y0 + B, bh / 2), (B + w, w, bh / 2)), ((-B, y0, bh / 2), (w, B, bh / 2)), ((B, y0, bh / 2), (w, B, bh / 2))): m.box(c, hh, 'p_green', .12, faces='xXyYZ', bevel=.012); s.solid(c, hh, mat=1)
    for a in range(4): R = rotz(a * math.pi / 2); m.box((np.array([0, y0, bh / 2]) + R @ np.array([0, -B - w - .008, 0])), (.17, .012, bh / 2), 'redm', .15, R)
    Rl = rotz(.3) @ rotx(1.15); lc = np.array([-2.75, 3.4, .92]); m.box(lc, (B + .14, B + .14, .13), 'p_green', .14, Rl, bevel=.015); m.box(lc, (.17, B + .16, .145), 'redm', .15, Rl); m.box(lc, (B + .16, .17, .146), 'redm', .15, Rl); s.solid(lc, (B + .14, B + .14, .13), Rl, mat=1)
    for j, (x, y, a, b) in enumerate(((-3.9, 5.2, 1.1, .9), (3.9, 5.1, 1.2, 1.3), (3.9, 3.8, .8, .7), (3.6, -.4, .8, .6), (-3.9, .2, .9, 1.0), (-3.7, -1.6, .7, .5), (3.95, 5.1, .7, .6))): z = 1.3 if j == 6 else 0; gift(m, (x, y, z), (a, a, b), *PAPERS[(j * 2 + 1) % 7], R=rotz(.2 * j)); s.solid((x, y, z + b / 2), (a / 2, a / 2, b / 2), rotz(.2 * j), mat=1)
    n = 2300; T = s.times(1.7, 26.6, n, 1.3); s.solid((0, y0, .30), (B, B, .30), mat=1); m.quad((-B, y0 - B, .60), (2 * B, 0, 0), (0, 2 * B, 0), 'redm', .2)
    for i, q in enumerate(T):       # a fountain out of the present
        j = (i * 7) % 9; p = ((j % 3 - 1) * .34, y0 + (j // 3 - 1) * .34, .55); a = s.g.uniform(0, 6.28); e = s.g.uniform(.2, 1.9); u = min(1, q / 8); s.sim.add(p, r, float(q), (e * math.cos(a), e * math.sin(a), 5.3 + 2.0 * u + s.g.uniform(-.4, .4)), w=tuple(s.g.normal(0, 5, 3)))
    q = s.S3(0, 28); a = np.radians(-90 - 24 + 44 * q); d = 5.7 - .5 * q; s.go(np.c_[d * np.cos(a), 1.6 + d * np.sin(a), 1.75 + .75 * q], np.c_[0 * t, 2.1 + 0 * t, 1.55 - .15 * q], 54, evmin=.9, sub=100); return s
def room5():
    s = Room(5, 28, -.12); m, t = s.m, s.t; h = 3.3; X, Y0, Y1 = 9.5, -4, 21; g = s.g; m.mat('carpetsnow', (0.90, 0.93, 0.98), 0, tex=11, p=(.7,)); s.shell(-X, X, Y0, Y1, h, 'yel', None, 'tiles'); bump = lambda x, y: .07 * np.sin(1.1 * x + .4) * np.cos(.9 * y) + .05 * np.sin(2.3 * x + 1.7 * y); m.quad((-X, Y0, 0), (2 * X, 0, 0), (0, Y1 - Y0, 0), 'carpetsnow', .16, fn=lambda P: bump(P[..., 0], P[..., 1]))
    dx = .16; gx, gy = np.meshgrid(np.arange(-X, X + dx, dx), np.arange(Y0, Y1 + dx, dx)); s.sim.field(bump(gx, gy), -X, Y0, dx, mu=.5, e=.22, roll=.7); s.sim.pr.pop(0)
    for x, y in ((-5.2, 6.0), (4.6, 9.5), (-3.0, 14.5), (6.6, 3.0)): s.block(x - .28, x + .28, y - .28, y + .28, h)
    T = []; k = 0
    while len(T) < 44 and k < 9000:
        k += 1; x, y = g.uniform(-X + 1, X - 1), g.uniform(-1.4, Y1 - 1)
        if abs(x - .5 * math.sin(.5 * y)) < 1.25 + .02 * y: continue
        if any(math.hypot(x - a, y - b) < 1.65 for a, b in T) or any(math.hypot(x - a, y - b) < 1.2 for a, b in ((-5.2, 6.0), (4.6, 9.5), (-3.0, 14.5), (6.6, 3.0))): continue
        T.append((x, y))
    for j, (x, y) in enumerate(T): hh = g.uniform(1.9, 2.85); lit = j % 2 == 0; s.lit_tree(x, y, hh, hh * .34, 40 + j, .72, 110 if lit else 0, 16 if lit else 0, z=-.03, dens=.55, star=lit, power=.024, needles=y < 13)
    HO = [(.1, 5.0), (-2.2, 9.0), (2.4, 11.5), (-.2, 15.2), (3.4, 1.2), (-4.2, 1.8), (-6.3, 11.8), (6.6, 14.6)]
    for x in np.arange(-7.6, 8, 3.8):
        for y in np.arange(-2, 20, 4.0):
            if all(math.hypot(x - a, y - b) > 1.5 for a, b in HO): s.panel(x, y, h, p=1.05, reach=8)
    r = .13
    for j, (x, y) in enumerate(HO): s.hole(x, y, h); s.pour(x, y, h + .5, r, s.times(1.8 + 1.1 * j, 27, 300 if j < 4 else 210, 1.5), nx=4, ny=4)
    q = s.S3(-2, 29); s.go(np.c_[.5 * np.sin(1.4 * q), -3.2 + 5.2 * q, 1.55 + .15 * q], np.c_[.15 * np.sin(2 * q), 8 + 1 * q, 1.0 - .1 * q], 52); return s
def room6():
    s = Room(6, 28, .0); m, t = s.m, s.t; n, ri, ru, W = 15, .215, .44, 2.6; h = 6.4; Yb = 2.0; Yt = Yb + n * ru; Z = n * ri; X, Y0, Y1 = 4.4, -5.2, Yt + 2.2; r = .15
    m.mat('gwall', lin('#0f6a3a'), 0, tex=1, p=(1.6, 0), c2=lin('#17834b')); m.mat('runner', lin('#b80f1e'), 0, tex=3, p=(34, .35)); m.mat('step', lin('#efe4cf'), .05); m.mat('fl', lin('#efe4cf'), .07, tex=15, p=(.7,), c2=lin('#0d6a34')); m.mat('beh', (.01, .008, .006), 0)
    s.shell(-X, X, Y0, Y1, h, ['gwall'] * 4, 'fl', 'tiles', skirt=None); m.box((0, Y1 - .02, 3), (X, .03, .06), 'goldm', .4)
    for sx in (-1, 1): m.box((sx * (X - .03), (Y0 + Y1) / 2, 1.05), (.035, (Y1 - Y0) / 2, .04), 'goldm', .4); m.quad((sx * X * .998, Y0 if sx < 0 else Y1, 0), (0, (Y1 - Y0) * (1 if sx < 0 else -1), 0), (0, 0, 1.03), 'step', .3)
    for k in range(n): c, hh = (0, Yb + k * ru + (Yt - Yb - k * ru) / 2 + 1.1, (k + .5) * ri), (W, (Yt - Yb - k * ru) / 2 + 1.1, ri / 2); m.box(c, hh, 'step', .2, faces='xXyZ', bevel=.012); m.box((0, Yb + k * ru + ru / 2 - .012, (k + 1) * ri + .008), (1.25, ru / 2 + .012, .008), 'runner', .2, faces='xXyZ'); m.box((0, Yb + k * ru - .008, (k + .5) * ri), (1.25, .008, ri / 2 + .008), 'runner', .2, faces='xXyZ'); s.solid(c, hh, mat=1, e=.45, roll=.3)
    m.box((0, Yt + 1.1, Z + .008), (1.25, 1.1, .008), 'runner', .2, faces='xXyZ')
    for sx in (-1, 1):          # side walls of the stair, banisters with garlands
        xs = sx * (W + .09); s.solid((xs, (Yb + Yt) / 2 + 1, 2.5), (.09, (Yt - Yb) / 2 + 1.1, 2.6), mat=1)
        for k in range(n): m.box((xs, Yb + k * ru + ru / 2, (k + 1) * ri / 2 + .06), (.09, ru / 2, (k + 1) * ri / 2 + .06), 'cream', .25); m.lathe([(.035, 0), (.02, .1), (.032, .3), (.02, .55), (.035, .66)], 'cream', 10, (xs, Yb + k * ru + ru / 2, (k + 1) * ri + .12))
        a, b = np.array([xs, Yb - .05, ri + .80]), np.array([xs, Yt, Z + .80]); m.tube([a, b, b + (0, 2.1, 0)], .055, 'mah' if 'mah' in m.mnames else m.mat('mah', lin('#6a2f16'), .08, rough=.1), 12); m.lathe([(.12, 0), (.12, .9), (.07, .95), (.07, 1.0)], 'mah', 20, (xs, Yb - .15, 0)); m.sphere((xs, Yb - .15, 1.13), .16, 'goldm', 28)
        for j in range(260):
            u = g_ = s.g.random(); p = a + (b - a) * u; p = p - (0, 0, .10 + .14 * abs(math.sin(u * 5 * math.pi))); an = s.g.uniform(0, 6.28); m.tube([p, p + np.array([math.cos(an) * .17, s.g.uniform(-.1, .1), math.sin(an) * .17])], [.022, .002], 'vcmatte', 4, vc=np.array(lin('#1f7036')) * s.g.uniform(.6, 1.5), cap=False)
        garland(m, [a + (b - a) * u + (-sx * .06, 0, -.10) for u in np.linspace(0, 1, 6)], .14, 9, .014, bulb_r=.034, power=.05, group=2)
        for u in np.linspace(.0, 1, 6): p = a + (b - a) * u - (sx * .10, 0, .02); m.sphere(p, .075, 'redm', 18); wreath(m, (sx * (X - .03), .5 + 1.55 * u * 5, 2.4 + .0 * u), .42, 0 if sx < 0 else math.pi, n=30) if u < .9 else None
    dh, dw = 2.3, .95          # double door that bursts open
    m.box((0, Y1 - .03, Z + dh / 2), (dw, .02, dh / 2), 'beh', .3)
    for c, hh in (((-dw - .09, Y1 - .05, Z + dh / 2 + .05), (.09, .07, dh / 2 + .05)), ((dw + .09, Y1 - .05, Z + dh / 2 + .05), (.09, .07, dh / 2 + .05)), ((0, Y1 - .05, Z + dh + .10), (dw + .2, .08, .10))): m.box(c, hh, 'cream', .2, bevel=.01)
    star5(m, (0, Y1 - .16, Z + dh + .52), .32, 'star2' if 'star2' in m.mnames else m.mat('star2', lin('#ffd24a'), .05, emis=(3.2, 2.0, .45), group=2)); m.bulbs.append([0, Y1 - .6, Z + dh + .5, 4, .5, .33, .1, 2])
    leaves = []
    for sx in (-1, 1): leaves.append(m.begin()); [m.box((-sx * dw / 2, -.10, Z + dh / 2), (dw / 2 - .01, .04, dh / 2 - .01), 'red', .15), *[m.box((-sx * dw / 2, -.145, Z + z_), (dw * .32, .010, q_), 'red', .15, bevel=.008) for z_, q_ in ((.55, .38), (1.62, .5))], m.sphere((-sx * (dw - .10), -.18, Z + 1.05), .05, 'goldm', 14)]; wreath(m, (-sx * dw / 2, -.17, Z + 1.62), .26, -math.pi / 2, n=30); m.end()
    for x in (-2.4, 2.4):
        for y in (-3.6, -.6, 2.4, 5.4): s.panel(x, y, h, .62, 1.24, p=2.0, reach=10)
    s.lit_tree(-3.5, .9, 2.6, .85, 12, lights=120, orn=30); s.lit_tree(3.5, .9, 2.6, .85, 13, lights=120, orn=30)
    s.sim.pr = [p for p in s.sim.pr if not (p[0] == 0 and abs(p[4][5] - (Y1 + 1)) < 1e-6)]     # the far wall has a doorway
    for c, hh in (((0, Y1 + .3, Z / 2 - .2), (X + 1, .3, Z / 2 + .2)), ((-(X + dw) / 2, Y1 + .3, 5), ((X - dw) / 2, .3, 5)), (((X + dw) / 2, Y1 + .3, 5), ((X - dw) / 2, .3, 5)), ((0, Y1 + .3, Z + dh + 2), (X, .3, 2)), ((0, Y1 + 2, Z - .2), (2, 2, .2)), ((0, Y1 + 1.55, Z + 2), (2, .3, 3)), ((-1.35, Y1 + .9, Z + 2), (.3, 1, 3)), ((1.35, Y1 + .9, Z + 2), (.3, 1, 3))): s.solid(c, hh)
    TO = 4.6; N = 2500; th = 2.05 * (1 - np.exp(-np.maximum(t - TO, 0) / .16) * np.cos(np.maximum(t - TO, 0) * 9)); shake = np.where((t > 2.2) & (t < TO), .035 * np.abs(np.sin(t * 22)) * np.clip((t - 2.2) / 2.4, 0, 1) * (np.sin(t * 3.1) > -.2), 0); s.TO = TO
    s.parts = bl.finish_mesh(m)
    for i, sx in enumerate((-1, 1)): bl.animate(s.parts[i], loc=np.tile([sx * dw, Y1, 0], (s.F, 1)).astype(float), rot=np.stack([rotz(-sx * -(a + b)) for a, b in zip(th, shake)]))
    s.pour(0, Y1 + .7, Z + .24, r, s.times(TO + .02, 26.5, N, 1.05), v=(0, -3.9, .3), nx=5, ny=4, ax=((1, 0, 0), (0, 0, 1)), jit=.35)
    q = s.S3(0, TO); b_ = s.S3(TO, 12); u = s.S3(8, 28); s.go(np.c_[1.1 * np.sin(.12 * t - .5), -3.4 + 1.6 * q - 2.6 * b_, 1.75 + 1.05 * b_ + .3 * u], np.c_[0 * t, 5.0 + 0 * t, 2.35 + .5 * q - 1.05 * b_], 54 - 4 * q + 6 * b_, evmin=.9, sub=100); return s
def room7():
    s = Room(7, 28, .35); m, t = s.m, s.t; h = 6.5; X, Y0, Y1 = 6.2, -4.2, 11.5; r = .15; g = s.g; m.mat('dk', lin('#1a1f4a'), .04, tex=8, p=(1.3,), c2=lin('#4a57a8')); m.mat('dkf', lin('#141833'), .10, tex=15, p=(.8,), c2=lin('#2a3166')); m.mat('dkc', lin('#0d1026'), 0)
    s.shell(-X, X, Y0, Y1, h, ['dk'] * 4, 'dkf', 'dkc', skirt=None); s.gn[:, 1] = .0
    orn = []; OR = [(-2.6, 3.2, 2.2, 1.05, 'redm'), (1.9, 2.4, 2.7, .85, 'goldm'), (.0, 6.4, 1.9, 1.25, 'greenm'), (3.9, 5.6, 2.3, 1.1, 'redm'), (-4.2, 7.6, 2.6, 1.0, 'goldm'), (2.6, 9.2, 2.0, 1.15, 'silverm'), (-1.9, 9.6, 3.2, .9, 'redm'), (-4.6, 1.0, 3.2, .7, 'silverm'), (4.7, 1.6, 3.4, .7, 'greenm')]
    for x, y, z, R_, mt in OR:
        orn.append(m.begin()); m.sphere((x, y, z), R_, mt, 72); m.lathe([(R_ * .2, 0), (R_ * .2, R_ * .2), (0, R_ * .22)], 'goldm', 28, (x, y, z + R_ * .96)); m.tube([(x, y, z + R_ * 1.15), (x, y, h)], .018, 'goldm', 6)
        for k in range(20): a = k * math.pi / 10; m.bulb((x + R_ * 1.005 * math.cos(a), y + R_ * 1.005 * math.sin(a), z), XLIGHTS[k % 4], .035, 0, 1, 2, light=False)
        m.end()
    for z in (1.2, 3.0, 4.8): garland(m, [(-X + .06, Y0, z), (-X + .06, Y1 - .06, z), (X - .06, Y1 - .06, z), (X - .06, Y0, z)], .55, 40, .02, bulb_r=.05, power=.16, reach=3.2, group=2)
    for k in range(46): a = np.array([g.uniform(-X, X), g.uniform(Y0, Y1), h - .05]); m.sprites.append([*a, .10, *(np.array(XLIGHTS[k % 4]) * .8), 2])
    for x, y in ((-3, 0), (3, 0), (-3, 6), (3, 6), (0, 10)): m.bulbs.append([x, y, h - .4, 13, 1.5, 1.6, 2.9, 2])
    for x in (-4.5, 4.5): m.bulbs.append([x, -3.2, 4.6, 18, 3.4, 3.0, 4.2, 2])
    s.parts = bl.finish_mesh(m)
    for i, (x, y, z, R_, mt) in enumerate(OR):
        tt = np.arange(s.F + 2) / FPS; A = np.stack([rotx(.045 * math.sin(.9 * q + i)) @ roty(.045 * math.sin(.8 * q + 2 * i)) for q in tt]); P = np.tile([x, y, h], (s.F + 2, 1)).astype(float); bl.animate(s.parts[i], loc=(P - np.einsum('nij,nj->ni', A, P))[:s.F], rot=A[:s.F]); mv = s.sim.mover(P, A); s.sim.prim('ball', (0, 0, z - h), (R_,), None, 2, mu=.2, e=.62, mover=mv)
    HO = [(-2.4, 3.0), (1.8, 2.3), (.2, 6.3), (3.8, 5.4), (-4.1, 7.5), (2.5, 9.0), (-1.8, 9.5), (0, .4)]
    for j, (x, y) in enumerate(HO): s.pour(x, y, h + .3, r, s.times(1.6 + .7 * j, 27, 215, 1.35), v=(0, 0, -1.5), nx=3, ny=3)
    pal = [('glow', c, c) for c in ('red', 'green', 'gold', 'red', 'ice', 'red', 'green', 'gold')]; bl.st['noop'] = 0; q = s.S3(-1, 29); s.go(np.c_[-2.2 + 4.4 * q, -3.3 + 1.0 * q, 1.7 + .5 * np.sin(np.pi * q)], np.c_[.4 - .8 * q, 5.5 + 0 * q, 1.95 - .35 * q], 54, pal=pal); return s
def room8():
    s = Room(8, 28, .12); m, t = s.m, s.t; h = 3.4; X, Y0, Y1 = 2.75, -2.6, 24.4; r = .145; m.mat('dado', lin('#7a1420'), 0, tex=8, p=(.55,), c2=lin('#b0303c')); m.mat('fl8', lin('#8a4f28'), .06, tex=5, p=(.24, 2.0), c2=lin('#5c3016'), rough=.28); m.mat('brk', lin('#a3402c'), 0, tex=6, p=(.30, .10), c2=lin('#d9c8b4')); m.mat('soot', (.012, .010, .008), 0); m.mat('mantle', lin('#efe4cf'), .05); m.mat('ember', (.3, .1, .02), 0, emis=(4, 1.2, .2), group=3); m.mat('knitr', lin('#c40d1f'), 0, tex=14, p=(.05,), c2=lin('#8d0915')); m.mat('knitg', lin('#0c8a35'), 0, tex=14, p=(.05,), c2=lin('#064d1c'))
    s.shell(-X, X, Y0, Y1, h, 'dado', 'fl8', 'tiles', solid=False); s.solid((0, 11, -1), (5, 16, 1), mat=1, e=.4); s.solid((0, Y1 + 1, 2), (5, 1, 4)); s.solid((0, Y0 - 1, 2), (5, 1, 4)); YF = [1.5 + 4.6 * k for k in range(5)]; ow, oh = .62, .98; dep = .34
    ed = [Y0 - 1] + [v for y in YF for v in (y - ow, y + ow)] + [Y1 + 1]
    for sx in (-1, 1):
        for a, b in zip(ed[0::2], ed[1::2]): s.solid((sx * (X + .5), (a + b) / 2, 3), (.5, (b - a) / 2, 3.2))
        for y in YF:
            s.solid((sx * (X + .5), y, oh + 2.5), (.5, ow, 2.5)); s.solid((sx * (X + 1.4), y, 1), (.2, 2, 2)); s.solid((sx * (X + .6), y, .10), (.8, ow, .10), mat=1); [s.solid((sx * (X + .6), y + q * (ow + .1), 1), (.8, .1, 1)) for q in (-1, 1)]; [s.solid((sx * (X - dep / 2), y + q * (ow + .20), h / 2), (dep / 2, .20, h / 2)) for q in (-1, 1)]
            for q in (-1, 1): m.box((sx * (X - dep / 2), y + q * (ow + .20), oh / 2 + .1), (dep / 2, .20, oh / 2 + .1), 'brk', .1, faces='xXyY')
            m.box((sx * (X - dep / 2), y, (oh + 1.35) / 2 + .1), (dep / 2, ow + .40, (1.55 - oh) / 2), 'brk', .1); m.box((sx * (X - dep / 2 + .06), y, 2.5), (dep / 2 - .06, ow + .12, .95), 'brk', .1); m.box((sx * (X - dep / 2 - .06), y, 1.47), (dep / 2 + .12, ow + .56, .055), 'mantle', .1, bevel=.012); m.box((sx * (X + .001), y, oh / 2), (.012, ow, oh / 2), 'soot', .1); xm = sx * (X - dep - .13)
            for k in range(16): m.sphere((sx * (X - .10), y + s.g.uniform(-.5, .5), .03), .04, 'ember', 6)
            m.bulbs.append([sx * (X - .35), y, .5, 4.5, 1.5, .55, .12, 3]); garland(m, [(xm, y - ow - .5, 1.50), (xm, y, 1.50), (xm, y + ow + .5, 1.50)], .12, 8, .014, bulb_r=.030, power=.04, group=2)
            for k, q in enumerate((-.40, 0, .40)):
                so = [(-.075, .50), (.075, .50), (.075, .18), (.11, .12), (.22, .10), (.25, .04), (.22, -.02), (.02, -.025), (-.06, .03), (-.075, .13)]; Rm = np.array([[0, 0, 1.], [1, 0, 0], [0, 1, 0]]) if sx > 0 else np.array([[0, 0, -1.], [-1, 0, 0], [0, 1, 0]]); Rm = Rm if np.linalg.det(Rm) > 0 else -Rm; m.prism(so, -.04, .04, ('knitr', 'knitg', 'knitr')[k], (xm + sx * .05, y + q, .92), Rm, bevel=.02); m.box((xm + sx * .05, y + q, 1.40), (.06, .095, .05), 'fluff', .05, bevel=.025)
            wreath(m, (sx * (X - dep - .02), y, 2.42), .32, math.pi if sx > 0 else 0, n=34)
        for k, y in enumerate([(a + b) / 2 for a, b in zip(YF[:-1], YF[1:])]):
            if (k + (sx > 0)) % 2: s.lit_tree(sx * (X - .52), y, 1.75, .50, 60 + k, lights=70, orn=16)
            else: gift(m, (sx * (X - .5), y, 0), (.7, .7, .6), *PAPERS[k], R=rotz(.1)); s.solid((sx * (X - .5), y, .3), (.35, .35, .3), mat=1)
    for k in range(9): s.panel(0, -1 + 3.0 * k, h, .62, 1.24, p=.80, reach=6.5)
    s.gn[:, 3] *= 1 + .12 * np.sin(11 * t) * np.sin(4.3 * t) + .08 * np.sin(23 * t)
    for j, (y, sx) in enumerate([(y, sx) for y in YF[::-1] for sx in (-1, 1)]): t0 = 1.8 + .75 * j; s.pour(sx * (X + .75), y, .46, r, s.times(t0, 26.8, 300, 1.15), v=(-sx * 3.2, 0, .5), nx=3, ny=2, ax=((0, 1, 0), (0, 0, 1)), jit=.3)
    s.S0 = 1.8; q = s.S3(0, 28); s.go(np.c_[.55 * np.sin(.16 * t), -1.9 + 3.6 * q, 1.62 + .1 * q], np.c_[0 * t, 9 + 2 * q, .98 - .08 * q], 54, evmin=.9, sub=100); return s
def room9():
    s = Room(9, 31, .1); m, t = s.m, s.t; X, Y0, Y1 = 4.6, -1.9, 9.2; r = .20; s.shell(-X, X, Y0, Y1, H_); s.flick(off=.35)
    HO = [(x, y) for x in (-2.48, 0, 2.48) for y in (.62, 3.1, 5.58)]; HO = [h for h in HO] + [(-2.48, 8.06), (2.48, 8.06)]
    for x in (-3.72, -1.24, 1.24, 3.72):
        for y in (-.6, 1.86, 4.34, 6.82): s.panel(x, y, H_, p=1.0, reach=6)
    for x, y in HO: s.hole(x, y, H_)
    m.quad((-X, Y1 - .002, 0), (2 * X, 0, 0), (0, 0, .001), 'skirt', 1); s.lit_tree(0, 7.4, 2.45, .95, 5, lights=230, orn=60, power=.07)
    for z in (2.62,): garland(m, [(-X + .06, Y0, z), (-X + .06, 1.8, z), (-X + .06, 5.5, z), (-X + .06, Y1 - .06, z), (0, Y1 - .06, z), (X - .06, Y1 - .06, z), (X - .06, 5.5, z), (X - .06, 1.8, z), (X - .06, Y0, z)], .30, 20, .018, bulb_r=.042, power=.07, reach=1.8, group=2)
    for j, (x, y, a) in enumerate(((-1.2, 6.9, .6), (1.25, 6.8, .7), (-.6, 6.3, .4), (.65, 6.2, .45))): gift(m, (x, y, 0), (a, a, a * .85), *PAPERS[j], R=rotz(j)); s.solid((x, y, a * .42), (a / 2, a / 2, a * .42), mat=1)
    snowman(m, (-3.5, 6.6, 0), .95, -1.2); s.sim.prim('ball', (-3.5, 6.6, .42), (.45,), None, 5); s.sim.prim('ball', (-3.5, 6.6, 1.0), (.33,), None, 5); s.sim.prim('ball', (-3.5, 6.6, 1.5), (.26,), None, 5)
    C = np.array([0, -1.0, 1.72]); s.sim.prim('ball', tuple(C), (.17,), None, 3); N = 3720; per = N // len(HO)
    for j, (x, y) in enumerate(HO): s.pour(x, y, H_ + .4, r, s.times(1.4 + .35 * ((j * 5) % 11), 29.3, per, 1.0), nx=2, ny=3, v=(0, 0, -2.6))
    q = s.S3(0, 28); s.go(np.tile(C, (s.F, 1)), np.c_[.0 * t, 6.5 + 0 * t, 1.25 + .15 * q], 56, hand=.45, evmin=1.0, sub=95); return s
ROOMS = {str(k): globals()[f'room{k}'] for k in range(1, 10)}
if __name__ == '__main__':
    s = ROOMS[sys.argv[1]](); mode = sys.argv[2]
    if mode == 'ev': np.savez(BUILD + f'/tmp/ev_{s.n}.npz', ev=s.ev, gn=s.gn, dur=s.dur)
    if mode == 'pv': bl.preview(BUILD + f'/tmp/room{sys.argv[1]}.png', [int(x) for x in sys.argv[3].split(',')])
    if mode == 'render': bl.render(f'{OUT}/{s.n}.mp4'); print('DONE', s.n, flush=True)
