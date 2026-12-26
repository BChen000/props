from common import *
from sign import *
# The classic rainbow staircase at Christmas. Fourteen ornaments hop down in the rhythm of We Wish You a Merry Christmas;
# each one lights a letter of the sign behind the stairs, then a flood of ornaments celebrates.
NAME = '09 Merry Christmas Staircase'; R = .15; g = np.random.default_rng(12)
G4, A4, B4, C5, D5, E5, F5, G5 = 67, 69, 71, 72, 74, 76, 77, 79
# ---- the tune: (note, quarter notes)
LA = [(G4, 1), (C5, 1), (C5, .5), (D5, .5), (C5, .5), (B4, .5), (A4, 1), (A4, 1)]; LB = [(A4, 1), (D5, 1), (D5, .5), (E5, .5), (D5, .5), (C5, .5), (B4, 1), (G4, 1)]
LC = [(G4, 1), (E5, 1), (E5, .5), (F5, .5), (E5, .5), (D5, .5), (C5, 1), (A4, 1)]; LD = [(G4, .5), (G4, .5), (A4, 1), (D5, 1), (B4, 1), (C5, 2)]
RA = [(G4, 1), (C5, 1), (C5, 1), (C5, 1), (B4, 2), (B4, 1), (C5, 1), (B4, 1), (A4, 1), (G4, 2)]; RB = [(D5, 1), (E5, 1), (D5, 1), (C5, 1), (G5, 1), (G4, 1), (G4, .5), (G4, .5), (A4, 1), (D5, 1), (B4, 1), (C5, 2)]
TUNE = LA + LB + LC + LD + RA + RB + LC + LD; NB = len(TUNE); Q = .42; T0 = .85
sl = np.ones(NB); sl[52:] = .97; sl[-4:] = (1.04, 1.10, 1.18, 1.0)        # a touch faster at the end, then it broadens
tn = T0 + np.r_[0, np.cumsum([d * Q * k for (_, d), k in zip(TUNE, sl)])]; TE = tn[NB - 1]; DUR = TE + 5.0; F = int(round(DUR * FPS)); t = np.arange(F) / FPS
R1, R2, R3, R4 = [0], [8, 10], [18, 20, 22], list(range(30, 46, 2)); R5 = list(range(52, 59)); ONE = R1 + R2 + R3 + R4; NL = len(ONE)
starts = [(s, 0.0) for s in ONE] + [(s, y) for s in R5 for y in (-.335, 0, .335)]; M_ = len(starts)
# ---- the classic staircase, same proportions and camera angle
U = .15; DX_, DZ_, HX, HY, TH = 3.0 * U, 2.4 * U, 1.35 * U, 3.6 * U, .62 * U; Z0 = 3.0 * U + 7 * DZ_
TOP = np.array([(k * DX_, 0, Z0 - k * DZ_) for k in range(8)]); RAIN = ['#ee3434', '#fa8a1c', '#face26', '#96d630', '#24be60', '#1cc4cc', '#2c76ee', '#9852e4']
AZ, EL = math.radians(55), math.radians(24); fh = np.array([-math.cos(AZ), math.sin(AZ), 0]); rt = np.array([math.sin(AZ), math.cos(AZ), 0]); up = np.array([0, 0, 1.]); BR = np.stack([rt, fh, up], 1)
TG = np.array([16 * U, 0, 12.6 * U]) + rt * .27 + up * .62; CD = 19.8; FOV = 30.0
W2 = lambda a, b, z=0.: rt * a + fh * b + up * z + np.array([TG[0], TG[1], 0])       # right, away from the camera, up
def proj(p, d=CD):
    c = TG + d * (-fh * math.cos(EL) + up * math.sin(EL)); f = norm(TG - c); u_ = np.cross(rt, f); v = np.asarray(p) - c; k = 1 / (v @ f) / math.tan(math.radians(FOV / 2)); return .5 + .5 * (v @ rt) * k * 16 / 9, .5 - .5 * (v @ u_) * k
# ---- the sign
SC = W2(-.02, 4.0, 5.02); LET = letters(SC, rt, fh)        # where the sign hangs
te = np.array([tn[s + 7] for s, _ in starts]); tl = np.array([tn[np.searchsorted(tn, te[i] + .40)] for i in range(NL)])        # when each letter comes on: the next note after its ornament's last hop
# ---- paths
GR = 19.9; apex = lambda T_: min(.72, .27 * (T_ / .42) ** 1.25); EXZ = .60; tf = math.sqrt(2 * EXZ / GR); EX_ = .66; vx = EX_ / tf; SLP = math.radians(7)
def build_paths():
    pos = np.full((F, M_, 3), np.nan, np.float32); rot = np.zeros((F, M_, 3, 3), np.float32); rot[:] = np.eye(3); ex = []; ax = np.array([0, 1., 0])
    for i, (s, y) in enumerate(starts):
        A = hop.rodr(np.array([0, 0, 1.]), g.uniform(0, 6)) @ hop.rodr(np.array([1., 0, 0]), g.uniform(-.7, .7)); A = A.reshape(3, 3); P = TOP + (0, y, R); a0 = tn[s] - tf; E0 = P[0] + (-EX_, 0, EXZ); m = (t < a0) & (t > a0 - 1.9)
        d = (a0 - t[m]) * vx; pos[m, i] = E0 + np.c_[-d, 0 * d, d * math.tan(SLP)]; rot[m, i] = hop.rodr(ax, -d / R) @ A
        m = (t >= a0) & (t < tn[s]); q = t[m] - a0; pos[m, i] = E0 + np.c_[vx * q, 0 * q, -.5 * GR * q * q]; rot[m, i] = hop.rodr(ax, q * vx / R * .8) @ A; A = hop.rodr(ax, tf * vx / R * .8).reshape(3, 3) @ A
        for k in range(7):
            a, b = tn[s + k], tn[s + k + 1]; m = (t >= a) & (t < b); w = DX_ / R * .8; pos[m, i], _ = hop.arc(P[k], P[k + 1], apex(b - a), b - a, t[m] - a); rot[m, i] = hop.rodr(ax, (t[m] - a) / (b - a) * w) @ A; A = hop.rodr(ax, w).reshape(3, 3) @ A
        ex.append((tn[s + 7], P[7], A))
    return pos, rot, ex
pos, rot, ex = build_paths()
TX0, TX1, TYW, TZ, TW = 7 * DX_ + HX + .10, 7 * DX_ + HX + 1.98, .96, .08, .46        # tray: from, to, half width, floor, wall top
tc = np.array([(TX0 + TX1) / 2, 0, 0]); thx = (TX1 - TX0) / 2; sm = Sim(F + 1)
for sx in (-1, 1): sm.prim('box', (tc[0] + sx * (thx + .04), 0, TW / 2), (.04, TYW + .08, TW / 2), None, 1, e=.3); sm.prim('box', (tc[0], sx * (TYW + .04), TW / 2 + 0), (thx, .04, TW / 2), None, 1, e=.3); sm.prim('box', (tc[0], sx * (TYW + .08), 1.2), (thx + .1, .01, .8), None, 1, e=.2); sm.prim('box', (TX1 + .10, 0, 1.2), (.01, TYW + .1, .8), None, 1, e=.2)
sm.prim('box', (tc[0], 0, TZ - .25), (thx + .1, TYW + .1, .25), None, 1, e=.35)
for i, (t_, p, _) in enumerate(ex):
    tg = np.array([tc[0] + g.uniform(-.45, .55), starts[i][1] * 1.3 + g.uniform(-.35, .35), TZ + R]); vz = 2.0; tt = (vz + math.sqrt(vz * vz + 2 * 9.81 * (p[2] - tg[2]))) / 9.81; sm.add(p, R, t_, ((tg[0] - p[0]) / tt, (tg[1] - p[1]) / tt, vz), w=(0, 9, 0))
sp, sr, ev = sm.run(110)
for i, (t_, p, A) in enumerate(ex): f0 = int(math.ceil(t_ * FPS)); pos[f0:, i] = sp[f0:F, i]; rot[f0:, i] = sr[f0:F, i] @ (sr[f0, i].T @ A)
hits = [sorted({round(tn[s + k], 4) for s, _ in starts}) for k in range(8)]
if __name__ == '__main__':
    mode = sys.argv[1]; print(NAME, F, 'frames', round(DUR, 1), 's', M_, 'ornaments; letters lit', tl.round(2), 'last note', round(TE, 2), 'in tray', int(((sp[-1][:, 0] > TX0) & (sp[-1][:, 0] < TX1) & (sp[-1][:, 2] > 0)).sum()))
    if mode in ('build', 'pv', 'render'):
        m = Mesh(); std_mats(m, 3.0); papers(m); bl.start(F, exposure=-.02, bloom=.50)
        for k in range(8): m.mat(f'tile{k}', lin(RAIN[k]), .07, hit=1.0)
        sign_mats(m); m.mat('trayr', lin('#b80d1c'), .07); m.mat('felt', lin('#0b4a22'), 0); m.mat('chute', lin('#c00f1f'), .07)
        fn = lambda P: .10 * np.sin(P[..., 0] * .55 + 1) * np.cos(P[..., 1] * .5) + .03 * np.sin(P[..., 0] * 1.7) * np.sin(P[..., 1] * 1.3 + 2) - .06; hz = lambda p: float(fn(np.asarray(p, float)))
        c0 = W2(-12 - EX, -9); m.quad((c0[0], c0[1], 0), rt * (24 + 2 * EX), fh * 19, 'snow', .16, fn=fn); c0 = W2(-26 - EX, 10); m.quad((c0[0], c0[1], 0), rt * (52 + 2 * EX), fh * 46, 'snow', .7, fn=fn)
        # stairs: eight moving tiles on candy-cane pillars, an ornament hanging from every tile
        for k in range(8):
            m.tube([(TOP[k][0], .05, -.2), (TOP[k][0], .05, TOP[k][2] - TH - .01)], .105, 'candy', 20, cap=False, uvs=(1, .80))
        tiles, bau = [], []; BC = ['goldm', 'greenm', 'redm', 'silverm'] * 2
        for k in range(8): tiles.append(m.begin()); m.box(TOP[k] - (0, 0, TH / 2), (HX, HY, TH / 2), f'tile{k}', .12, bevel=.018); m.end()
        for k in range(8):
            q = TOP[k] + (0, -HY + .03, -TH); bau.append((m.begin(), q)); L_ = .13; m.tube([q, q - (0, 0, L_)], .007, 'goldm', 6, cap=False); m.sphere(q - (0, 0, L_ + .145), .125, BC[k], 24); m.lathe([(.040, 0), (.040, .050), (0, .050)], 'goldm', 14, q - (0, 0, L_ + .034), smooth=False); m.end()
        # chute
        e = TOP[0] + (-EX_ + .02, 0, EXZ); cd = np.array([-math.cos(SLP), 0, math.sin(SLP)]); RC = np.stack([-cd, np.array([0, 1., 0]), np.cross(-cd, (0, 1., 0))], 1); LC_ = 5.2
        m.box(e + cd * LC_ / 2 - RC[:, 2] * .03, (LC_ / 2, HY + .05, .03), 'chute', .2, RC, bevel=.01)
        for sy in (-1, 1): m.box(e + cd * LC_ / 2 + RC[:, 2] * .075 + (0, sy * (HY + .02), 0), (LC_ / 2, .03, .105), 'chute', .2, RC, bevel=.01); m.box(e + cd * LC_ / 2 + RC[:, 2] * .19 + (0, sy * (HY + .02), 0), (LC_ / 2, .036, .014), 'goldm', .2, RC)
        for d in (.55, 2.6): m.tube([e + cd * d - (0, -.38, .06), e * (1, 1, 0) + cd * (d, 0, 0) + (0, .38, -.2)], .085, 'candy', 16, cap=False, uvs=(1, 1.1)); m.tube([e + cd * d - (0, .38, .06), e * (1, 1, 0) + cd * (d, 0, 0) - (0, .38, .2)], .085, 'candy', 16, cap=False, uvs=(1, 1.1))
        # tray
        m.box((tc[0], 0, TZ / 2), (thx + .08, TYW + .08, TZ / 2), 'trayr', .15, faces='xXyY'); m.quad((TX0, -TYW, TZ), (2 * thx, 0, 0), (0, 2 * TYW, 0), 'felt', .08)
        for sx in (-1, 1): m.box((tc[0] + sx * (thx + .04), 0, TW / 2), (.04, TYW + .08, TW / 2), 'trayr', .12, bevel=.012); m.box((tc[0], sx * (TYW + .04), TW / 2), (thx, .04, TW / 2), 'trayr', .12); m.box((tc[0] + sx * (thx + .04), 0, TW + .012), (.05, TYW + .09, .014), 'goldm', .12); m.box((tc[0], sx * (TYW + .04), TW + .012), (thx, .05, .014), 'goldm', .12)
        # the sign
        gl, gs = sign(m, SC, rt, fh, LET)
        # around the stairs
        T1 = W2(2.05, 2.1); tree(m, (T1[0], T1[1], hz(T1) - .1), 3.15, 1.02, 4, 1.0, .30, lights=110, power=.06, orn=46, bulb_r=.036, orn_r=.095); T2 = W2(-2.55, -2.1); tree(m, (T2[0], T2[1], hz(T2) - .1), 2.15, .78, 9, .9, .34, lights=60, power=.05, orn=24, bulb_r=.030, orn_r=.075)
        for a, b, s, p in ((-1.55, -3.0, .62, 0), (-2.15, -3.55, .46, 4), (-1.02, -3.75, .40, 1), (-1.55, -3.95, .30, 2), (2.62, .35, .56, 3), (2.45, -4.3, .46, 6)): q = W2(a, b); gift(m, (q[0], q[1], hz(q) - .02), (s, s, s * .85), *PAPERS[p], R=rotz(g.uniform(0, 1.5)), snowtop=.045)
        q = W2(-2.05, .1); snowman(m, (q[0], q[1], hz(q) - .04), .92, math.atan2(-fh[1], -fh[0]) + .25)
        for a, b, c in ((-.45, -3.35, 'redm'), (.15, -4.15, 'goldm'), (1.55, -4.55, 'greenm'), (-2.6, -4.2, 'silverm')): q = W2(a, b); m.sphere((q[0], q[1], hz(q) + .10), .125, c, 26); m.lathe([(.04, 0), (.04, .05), (0, .05)], 'goldm', 14, (q[0], q[1], hz(q) + .215), smooth=False)
        g3 = np.random.default_rng(6); n = 0
        while n < 74:
            b = g3.uniform(12, 42) if n > 26 else g3.uniform(9.5, 13); a = g3.uniform(-1, 1) * (4.6 + EX + b * .34); s = g3.uniform(3.6, 5.6) if b > 13 else g3.uniform(3.2, 4.8); q = W2(a, b); tree(m, (q[0], q[1], hz(q) - .1), s, s * .32, 40 + n, .45, .8, star=False, needles=b < 16, lights=60 if n % 6 == 0 else 0, bulb_r=.05, power=.08); n += 1
        # ornament caps, one per marble, built in the open above the stairs so their baked light is right
        caps = []; QC = np.array([1.2, -.9, 3.3])
        for i in range(M_): caps.append(m.begin()); m.lathe([(.052, .138), (.052, .182), (.030, .188), (0, .188)], 'goldm', 16, QC, smooth=False); a = np.linspace(0, 2 * math.pi, 13); m.tube([QC + (.026 * math.cos(x), 0, .207 + .026 * math.sin(x)) for x in a], .008, 'goldm', 6, closed=True, cap=False); m.end()
        parts = bl.finish_mesh(m); bl.st['meta'].update(groups=4); GG = bl.st['glow']
        for k in range(8): bl.animate(parts[tiles[k]], loc=np.c_[np.zeros((F, 2)), -.030 * hop.pulses(F, FPS, hits[k], .10)], glow=.10 + hop.pulses(F, FPS, hits[k], .32, 1.25))
        for k in range(8):          # the hanging ornaments swing when their tile is hit
            th = np.zeros(F)
            for h in hits[k]: a = t - h; th += np.where(a > 0, .30 * np.sin(9.5 * a) * np.exp(-np.maximum(a, 0) / .55), 0)
            th = .55 * np.tanh(th / .55) + .03 * np.sin(2.1 * t + k); Rm = np.stack([rotx(x) for x in th]); q = bau[k][1]; bl.animate(parts[bau[k][0]], loc=q - Rm @ q + np.c_[np.zeros((F, 2)), -.030 * hop.pulses(F, FPS, hits[k], .10)], rot=Rm)
        for i in range(M_):
            ok = np.isfinite(pos[:, i, 0]); lo = np.where(ok[:, None], np.nan_to_num(pos[:, i]), (0, 0, -60)); bl.animate(parts[caps[i]], loc=lo - np.einsum('fij,j->fi', rot[:, i], QC), rot=rot[:, i])
        on = np.stack([np.clip((t - x) / .07, 0, 1) for x in tl], 1); beat = hop.pulses(F, FPS, [x for x in tn[52:NB] if x > tl[-1]], .22, .55); fin = hop.pulses(F, FPS, [TE], 1.1, .9)
        for i in range(NL): GG[:, gl[i]] = .014 + on[:, i] * (.96 + hop.pulses(F, FPS, [tl[i]], .30, 1.7) + beat + fin + (t > TE + .9) * .28 * np.sin(5.2 * (t - TE) - i * .9) * np.clip(t - TE - .9, 0, 1))
        GG[:, gs] = .05 + np.clip((t - tl[-1]) / .1, 0, 1) * (.95 + hop.pulses(F, FPS, [tl[-1]], .4, 1.4) + beat + fin); gn = np.ones((F, 4), np.float32); gn[:, 1] = on[:, :5].mean(1) * (1 + beat + fin); gn[:, 2] = on[:, 5:].mean(1) * (1 + beat + fin); gn[:, 3] = GG[:, gs]; bl.st['gains.f32'] = gn
        pl = np.zeros((F, 8, 8), np.float32)
        for k in range(8): pl[:, k, :3] = TOP[k] + (0, -.1, .30); pl[:, k, 3] = 1.15; pl[:, k, 4:7] = np.array(lin(RAIN[k])) * (hop.pulses(F, FPS, hits[k], .28, .55))[:, None]
        bl.st['pl.f32'] = pl
        # sparks: from the last step up to the letter, and a burst when it comes on; gold rain at the end
        po, pd = [0], []; h2 = np.random.default_rng(3); BU = [(h2.normal(0, 1, (26, 3)), h2.uniform(.5, 1, 26)) for _ in range(NL)]; CF = [(h2.normal(0, 1, 3), h2.uniform(2.6, 6.2), h2.integers(4)) for _ in range(420)]
        for f in range(F):
            rows = []
            for i in range(NL):
                a = te[i]; b = tl[i]; p0 = ex[i][1]; p1 = LET[i][1]; pc = (p0 + p1) / 2 + rt * 1.6 + up * .9 - fh * 1.2; col = np.array(NEON[CN[i]])
                if a <= t[f] < b + .22:
                    for j in range(26):
                        q = (t[f] - a - j * .0085) / (b - a)
                        if 0 <= q <= 1: q = q * q * (3 - 2 * q) * .35 + q * .65; p = p0 * (1 - q) ** 2 + 2 * pc * q * (1 - q) + p1 * q * q; k = 1 - j / 26; rows.append((*p, .050 + .075 * k, *((col * .7 + .3) * 4.2 * k * k), 2))
                a = t[f] - b
                if 0 <= a < .8:
                    for v, s in zip(*BU[i]): rows.append((*(p1 - fh * .1 + v * s * (1 - math.exp(-a * 5)) * .42 - up * .9 * a * a), .036, *((col * .6 + .4) * 3.0 * (1 - a / .8) ** 1.6), 2))
            a = t[f] - TE
            if a >= 0:
                for v, s, c in CF: p = tc - rt * .8 + (0, 0, .5) + np.array([v[0] * .75, v[1] * .75, 0]) * s * .34 * (1 - math.exp(-a * 1.5)) * 1.6 + up * (s * (1 - math.exp(-a * 1.9)) * .95 - .62 * a * a * .55); k = min(1, max(0, 1.0 - (a - 2.4) / 2.2)); rows.append((*p, .080, *(np.array(NEON[('gold', 'red', 'green', 'white')[c]]) * 3.6 * k * (.6 + .4 * math.sin(11 * a + s * 9))), 2)) if p[2] > .1 and k > 0 else None
            pd += rows; po.append(len(pd))
        bl.st['poff.i32'] = np.array(po, np.int32); bl.st['pdat.f32'] = np.array(pd, np.float32).reshape(-1, 8)
        K1 = {'red': ('metal', 'red'), 'green': ('metal', 'green'), 'gold': ('metal', 'gold'), 'white': ('metal', 'silver')}; sty = [(K1[c][0], K1[c][1], K1[c][1]) for c in CN] + [STYLES[(j * 7 + 2) % 12] for j in range(M_ - NL)]
        bl.world((.020, .030, .150), (.15, .19, .60), .55, strength=.62); bl.light('SUN', TG - fh * 3 - rt * 5.5 + up * 9, TG, 1.35, (.90, .90, 1), .10); bl.light('AREA', W2(-3.5, -6, 6.5), (0, 0, 2), 75, (1, .80, .62), 4, shadow=False)
        bl.marbles('m09', pos, R, [MCOL[s[1]] for s in sty], [s[0] for s in sty], [MCOL[s[2]] for s in sty], rot); bl.snowfall(TG, (13, 13, 13), 3000, .013)
        q = np.linspace(0, 1, F); q = q * q * (3 - 2 * q); d = CD * (1.0 - .035 * q); C = TG + d[:, None] * (-fh * math.cos(EL) + up * math.sin(EL)); bl.camera(C, np.tile(TG, (F, 1)), FOV, F=F); bl.save('', '09')
        if mode == 'pv': bl.preview(BUILD + '/tmp/s09.png', [int(x) for x in sys.argv[2].split(',')], *([540, 960] if len(sys.argv) > 3 else []))
        if mode == 'render': finish('09')
    if mode == 'audio':
        a = aud.Track(DUR, 9); qp = np.r_[0, np.cumsum([d for _, d in TUNE])]; T_ = lambda q: float(np.interp(q, qp[:-1], tn[:NB])); three = lambda *c: [(x, x, x) if isinstance(x, str) else x for x in c]; tag = ('Dm', 'Dm', 'G7')
        bars = three('C', 'F', 'D7', 'G', 'E7', 'Am', tag, 'C', 'C', 'G', 'D7', 'G', 'C', 'G', tag, 'C', 'E7', 'Am', tag); act = lambda x: sum(1 for (s, _) in starts if tn[s] - .01 <= x <= tn[s + 7] + .01)
        for i, (n, d) in enumerate(TUNE):       # the tune: one marble hop per note
            last = i >= 52; a.note(tn[i], n, .50 if not last else .46); a.note(tn[i], n + 12, .09 if i < 30 else .15 if not last else .24, 'spark' if not last else 'lead', .3)
            if i >= 30:                         # a second voice: the next chord note below the tune
                q0 = qp[i] - 1; cs = 'C' if q0 < 0 or q0 >= 3 * len(bars) else bars[int(q0 // 3)][int(q0 % 3)]; h = next(v for v in range(n - 3, n - 13, -1) if any((v - 60 - c) % 12 == 0 for c in aud.CH[cs])); a.note(tn[i], h, .13, 'inner', -.4)
            if last: a.note(tn[i], n + 24, .05, 'spark', -.3)
        for b, cs in enumerate(bars):           # a waltz underneath, fuller with every round
            q0 = 1 + 3 * b; k = b / len(bars); a.pad(T_(q0), T_(q0 + 3) - T_(q0) if q0 + 3 < qp[-2] else 1.2, cs[0], .012 + .010 * k)
            for j in range(3):
                x = T_(q0 + j); c = aud.CH[cs[j]]
                if q0 + j > qp[-2]: continue
                if j == 0 or (cs[j] != cs[j - 1]): a.note(x, 36 + c[0] % 12, .26 + .08 * k, 'bass')
                if j > 0: [a.note(x + .01 * w, 60 + v if 60 + v < 74 else 48 + v, .050 + .035 * k, 'inner', (-.35, .35, 0)[w]) for w, v in enumerate(c)]
                a.sleigh(x, .016 + .022 * k)
                if b >= 16: a.sleigh((x + T_(q0 + j + 1)) / 2, .016) if q0 + j + 1 <= qp[-2] else None
        for i in range(NL):                     # a spark flies up, the letter comes on
            c = aud.CH['C'] if i % 2 == 0 else (4, 7, 12); a.whoosh(te[i], tl[i] - te[i], .030, 500, 3800)
            for j, v in enumerate(c): a.note(tl[i] + .045 * j, 84 + v, .055, 'spark', -.8 + 1.6 * i / 13)
        for j, v in enumerate((0, 4, 7, 12, 16, 19)): a.note(tl[-1] + .10 + .05 * j, 84 + v, .050, 'spark', (-1) ** j * .4)
        for v in (36, 48): a.note(TE, v, .40 if v == 36 else .22, 'bass')
        for v in (60, 64, 67, 72, 76, 79, 84): a.note(TE, v, .17, 'inner' if v < 72 else 'lead')
        for j, v in enumerate((72, 76, 79, 84, 88, 91, 96, 100, 103, 108)): a.note(TE + .42 + .085 * j, v, .15, 'spark' if v > 90 else 'lead', (-1) ** j * .35)
        for j in range(14): a.sleigh(TE + .42 * (j + 1) / 2, .030 * (1 - j / 15))
        a.whoosh(TE - .05, 1.3, .07, 400, 3000)
        for e_ in ev: a.knock(e_[0], e_[2], e_[3], .75)
        a.write(f'{OUT}/audio/09.wav')
