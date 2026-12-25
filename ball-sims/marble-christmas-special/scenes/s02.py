from common import *
# Spiral: candy-cane steps winding around a giant lit tree. Every step a marble lands on switches on, and stays softly lit.
NAME = '02 Spiral Around the Tree'; BPM = 176; T = 60 / BPM; T0 = 1.0; R = .17; N = 24
E4, F4, G4, A4, B4, C5, D5, E5, D4 = 64, 66, 67, 69, 71, 72, 74, 76, 62
# God Rest Ye Merry, Gentlemen (English carol, public domain), E minor, one note per beat
LINE = [E4, E4, B4, B4, A4, G4, F4, E4, D4, E4, F4, G4, A4, B4, -B4, -B4]
LCH = ['Em', 'Em', 'Em', 'Em', 'Em', 'Em', 'Em', 'Em', 'D', 'C', 'C', 'Am', 'Am', 'B7', 'B7', 'B7']
mel = (LINE * 5)[:-2] + [E4, -E4, -E4]; chs = (LCH * 5)[:-2] + ['Em'] * 3; NB = len(mel)
starts = [0] + [16 + 4 * i for i in range(4)] + [32 + 2 * i for i in range(5)] + [42 + i for i in range(13)]; M = len(starts)
DUR = T0 + NB * T + 2.4; F = int(round(DUR * FPS)); m = Mesh(); std_mats(m, 3.0); papers(m); g = np.random.default_rng(8)
m.mat('step_red', lin('#d3121f'), .06, tex=1, p=(2.6, 2.6), c2=WHITE, hit=.75); m.mat('step_side', lin('#f4f1ea'), .06, hit=1.2); m.mat('polec', lin('#d3121f'), .06, tex=1, p=(1.0, 3.2), c2=WHITE)
fn = lambda P: .14 * np.sin(P[..., 0] * .5 + 1) * np.cos(P[..., 1] * .45) + .04 * np.sin(P[..., 0] * 1.7) * np.sin(P[..., 1] * 1.3 + 2) + .015 * np.maximum(0, np.hypot(P[..., 0], P[..., 1]) - 6) ** 1.5 - .12
hills(m, -15 - EX, 15 + EX, -9, 26 + EX, fn, .24)
H, RB = 7.6, 1.55; tree(m, (0, 0, 0), H, RB, 3, 1.7, .45, tint=(.62, .95, .95), lights=300, orn=130, bulb_r=.05, orn_r=.125, star=True, group=0)
# the helix hugs the tree: it widens with it on the way down
th = np.radians(172) - np.arange(N) * np.radians(530 / (N - 1)); zz = np.linspace(6.15, 1.10, N); rad = RB * (1 - (zz - .9) / 6.4) ** .86 + .92; pts = [np.array([rad[k] * math.cos(-th[k]), rad[k] * math.sin(-th[k]), zz[k]]) for k in range(N)]
steps = []
for k in range(N):
    p = pts[k]; q = pts[min(k + 1, N - 1)] - pts[max(k - 1, 0)]; a = math.atan2(p[1], p[0]); wd = min(.74, .485 * np.linalg.norm(q[:2])); Rk = rotz(a); steps.append(m.begin())
    ang = np.linspace(-1, 1, 9); ri, ro = -.46, .46; ol = [(ro, wd / 1.0 * s) for s in (-.92, .92)] + [(ri, wd * .80 * s) for s in (.92, -.92)]
    m.prism(np.array(ol)[:, ::1], -.24, 0, 'step_red', p, Rk, side='step_red', bevel=.06); m.end()
    o = p * (1 + .30 / np.hypot(p[0], p[1])); m.tube([(o[0], o[1], -.1), (o[0], o[1], p[2] - .24)], .045, 'polec', 10, cap=False, uvs=(1, 1.4))
    if k % 2 == 0: m.sphere((o[0], o[1], p[2] - .36), .09, ['redm', 'goldm', 'greenm'][k // 2 % 3], 14)
# a sleigh of snow-filled red tub to land in
bc = np.array([.35, -3.55]); m.lathe([(0, 0), (.68, 0), (.78, .52), (.78, .60), (.72, .60), (.62, .10), (.0, .10)], 'red', 44, (*bc, 0), smooth=False); m.lathe([(.785, .50), (.80, .56), (.785, .62)], 'goldm', 44, (*bc, 0)); m.disc((*bc, .16), .64, 'snowcap', 40)
for k in range(52):
    a, d = g.uniform(0, 2 * math.pi), g.uniform(6.2, 17); x, y = d * math.cos(a), d * math.sin(a) + 3
    if y < 2.2 and abs(x) < 7: continue
    s = g.uniform(3.0, 5.6); tree(m, (x, y, float(fn(np.array([x, y, 0.]))) - .1), s, s * .31, 50 + k, .42, .8, star=False, needles=d < 11)
for i, (x, y, s) in enumerate([(-1.9, -2.5, .62), (-2.5, -1.6, .8), (-1.15, -3.4, .46), (2.9, -.5, .8), (1.75, -3.6, .42), (-2.9, -2.9, .5), (2.5, 1.0, .7)]): gift(m, (x, y, -.1), (s, s * g.uniform(.8, 1.1), s * g.uniform(.6, 1.0)), *PAPERS[i % 7], R=rotz(g.uniform(0, 1.5)), snowtop=.05 * (i % 2))
# lanterns and little glowing gingerbread windows are left out: the tree is the light
e = pts[0] + (.0, 0, 1.0)
# ---- marbles
st = [T0 + q * T for q in starts]; pos, rot, ex = hop.path_marbles(pts, st, T, F, FPS, R, .24, e + (0, 0, .6)); sm = Sim(F + 1); sm.prim('disc', (*bc, .08), (.66, .08), None, 5, e=.15, roll=1)
for k in range(28): a = k * 2 * math.pi / 28; sm.prim('box', (bc[0] + .735 * math.cos(a), bc[1] + .735 * math.sin(a), .34), (.03, .10, .30), rotz(a) @ roty(.16), 6, e=.3)
sm.prim('box', (0, 0, -.5), (8, 8, .5), None, 5, e=.1, roll=2)
for i, (te, p, _) in enumerate(ex):
    tg = np.array([bc[0] + g.uniform(-.2, .2), bc[1] + g.uniform(-.2, .2), .5]); vz = 2.0; tt = (vz + math.sqrt(vz * vz + 2 * 9.81 * (p[2] - tg[2]))) / 9.81; sm.add(p, R, te, ((tg[0] - p[0]) / tt, (tg[1] - p[1]) / tt, vz), w=(6, 2, 0))
sp, sr, ev = sm.run(110)
for i, (te, p, Rl0) in enumerate(ex):
    f0 = int(math.ceil(te * FPS))
    if f0 < F: pos[f0:, i] = sp[f0:F, i]; rot[f0:, i] = sr[f0:F, i] @ (sr[f0, i].T @ Rl0)
if __name__ == '__main__':
    mode = sys.argv[1]; print('beats needed', max(starts) + N, 'song', NB, 'end', pts[-1].round(2))
    if mode in ('build', 'pv', 'render'):
        bl.start(F, samples=20, exposure=.35, bloom=.42, thr=1.0, sat=1.08, look='AgX - Medium High Contrast'); parts = bl.finish_mesh(m); tt = np.arange(F) / FPS
        for k in range(N):
            hits = [T0 + (q + k) * T for q in starts]; on = np.clip((tt - hits[0]) / .15, 0, 1) * .22; bl.animate(parts[k], loc=np.c_[np.zeros((F, 2)), -.03 * hop.pulses(F, FPS, hits, .10)], glow=on + hop.pulses(F, FPS, hits, .30, 1.3))
        bl.world((.002, .006, .030), (.012, .040, .085), 1.2, aurora=(.04, .42, .22), strength=1.0); bl.light('SUN', (-5, -6, 8), (0, 0, 2), 1.15, (.62, .74, 1), .10); bl.light('AREA', (3.5, -8, 4), (0, 0, 3), 130, (1, .80, .58), 3, shadow=False); bulb_lights(m, 40, 9, 2.8, .06)
        sty = [STYLES[(i * 7 + 4) % 12] for i in range(M)]; bl.marbles('m02', pos, R, [MCOL[s[1]] for s in sty], [s[0] for s in sty], [MCOL[s[2]] for s in sty], rot, OUT + '/cache')
        bl.snowfall((0, 0, 4), (13, 15, 11), 3800, .012); t = np.linspace(0, 1, F); q = t * t * (3 - 2 * t)
        # the camera climbs down with the first marble, then pulls back to the whole tree
        k0 = (T0 + 26 * T) / DUR; u = np.clip(t / k0, 0, 1); u = u * u * (3 - 2 * u); az = np.radians(-90 - 14 + 26 * q); d = 10.2 + 3.0 * u; cz = 8.2 - 1.6 * u; lz = 4.9 - 1.25 * u
        bl.camera(np.c_[d * np.cos(az), d * np.sin(az), cz], np.c_[.12 * np.ones(F), 0 * t, lz], 41 + 3 * u, F=F); bl.save(f'{OUT}/{NAME}.blend', '02')
        if mode == 'pv': bl.preview(BUILD + '/tmp/s02.png', [int(x) for x in sys.argv[2].split(',')])
        if mode == 'render': finish(bl.st['name'])
    if mode == 'audio':
        a = aud.Track(DUR, 2)
        for b in range(NB):
            t = T0 + b * T; act = sum(1 for q in starts if q <= b < q + N); n = mel[b]; up = 12
            if n > 0: a.note(t, n + up, .46); a.note(t, n + up + 12, .07, 'spark', .3)
            else: a.note(t, -n + up + 12, .09, 'spark', -.3)
            if b >= 16: q = aud.CH[chs[b]]; a.note(t + T / 2, 72 + q[b % 3], .07 + .008 * min(act, 8), 'inner', -.4)
            if b >= 32 and n > 0: a.note(t, n + up - 5 if n in (71, 69) else n + up - 4 if n in (67,) else n + up - 3, .14, 'inner', .35)
            if b % 2 == 1 or b in (0,): a.chord(t, chs[b], .04 + .006 * min(act, 10), bass=.26 if b >= 16 else .14)
            a.sleigh(t, .022 + .010 * (b % 2)) if b >= 16 else None
        for x in (64, 71, 76, 83, 88): a.note(T0 + (NB - 3) * T, x, .16, 'inner')
        for e_ in ev: a.knock(e_[0], e_[2], e_[3], .8)
        a.write(f'{OUT}/audio/02.wav')
    print(NAME, F, 'frames', round(DUR, 1), 's', M, 'marbles', 'in tub', int((np.hypot(*(sp[-1][:, :2] - bc).T) < .9).sum()))
