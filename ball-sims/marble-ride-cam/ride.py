#!/usr/bin/env python3
"""Marble cam: the camera rides down a long rainbow staircase in the clouds with one gold marble. It starts beside it, chases
it from behind, circles it in the spiral, looks back up at everybody who joined, and flies over a bowl full of marbles at
the end. Every hop is one note of Offenbach's Can-can, and it keeps getting faster. No words on screen.

    python3 ride.py pv 20,200,420        # stills -> build/tmp/ride.png
    python3 ride.py render               # sound and video -> build/out/final/ride.mp4
    python3 ride.py thumb                # -> build/thumbnail.png
Uses the moving-camera ray tracer of ../marble-christmas-special (needs ispc, Embree and TBB; see its README).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
XMAS = os.environ.get("XMAS", os.path.join(HERE, "..", "marble-christmas-special"))
os.environ.setdefault("XMAS_BUILD", os.path.join(HERE, "build"))
sys.path.insert(0, os.path.join(XMAS, "scenes"))
from common import *
import colorsys
from scipy.interpolate import CubicSpline, PchipInterpolator

# ===================================================================== SETTINGS (shipped values)
R = .15                                 # marble radius, m
N = 64                                  # steps, one beat each
HOP, DROP = .50, .27                    # a step's run and drop
HX, HY, TH = .205, .56, .11             # half a tread's depth and width, its thickness
T0 = .50                               # the gold marble's first landing
SLOW, FAST = .345, .235                 # s a hop, at the start and at the end
APEX = .24                              # a hop's height above the higher step
# how much the path turns at every step, degrees: straight, an S, one and a half spiral turns, straight into the bowl
TURN = np.r_[np.zeros(7), np.full(7, 7.), np.full(9, -9.), np.full(3, 0.), np.full(26, 17.), np.full(4, 6.), np.zeros(8)]
# who joins, when and where: (beat, places ahead (+) or behind (-) of the gold marble)
JOIN = [(8, 2), (12, 4), (16, 3), (20, 6), (24, 5), (27, 1), (30, -2), (31, -4), (32, 7), (33, -1), (34, -5), (35, -3), (36, 8), (38, -6),
        (40, -7), (41, 9), (42, -8), (44, -9), (46, -10), (47, -11), (48, -12)]
BOWL = 210                              # marbles already in the bowl
# camera keys: beat, (along the path, to the side, up) from the gold marble, how far ahead it looks, field of view
CAM = [(-4, (.3, -3.3, .9), .1, 47), (5, (-.2, -3.2, 1.2), .3, 47), (12, (-2.2, -.9, 2.1), .6, 50), (21, (-2.3, .7, 2.2), 1.0, 50),
       (29, (-1.0, 2.8, 1.6), .3, 50), (37, (2.6, 1.3, .55), -.5, 52), (45, (3.0, .2, .75), -.9, 54), (52, (.3, -3.2, 1.7), .1, 52),
       (58, (-2.7, -.6, 2.7), 1.5, 52), (63, (-2.9, -.2, 3.1), 2.2, 52)]
# ================================================================= END SETTINGS

G4, A4, B4, C5, D5, E5, F5, G5, A5, B5, C6 = 67, 69, 71, 72, 74, 76, 77, 79, 81, 83, 84
TUNE = [C5, -1, -1, -1, D5, F5, E5, D5, G5, -1, G5, -1, G5, A5, E5, F5, D5, -1, D5, -1, D5, F5, E5, D5, C5, C6, B5, A5, G5, F5, E5, D5,
        C5, -1, -1, -1, D5, F5, E5, D5, G5, -1, G5, -1, G5, A5, E5, F5, D5, -1, D5, -1, D5, F5, E5, D5, C5, G5, D5, E5, C5, -1, G5, C6]
CHORD = (["C"] * 4 + ["G7"] * 4 + ["C"] * 8 + ["G7"] * 8 + ["C"] * 4 + ["G7"] * 4) * 2
CHORD[60:] = ["C"] * 4
assert len(TUNE) == len(CHORD) == N == len(TURN)

g = np.random.default_rng(8)
beat = np.linspace(SLOW, FAST, N)
tn = T0 + np.r_[0, np.cumsum(beat[:-1])]                         # when beat b sounds
TE = tn[-1]
DUR = TE + 3.6
F = int(round(DUR * FPS))
t = np.arange(F) / FPS

# ---- the path
th = np.radians(np.cumsum(TURN))
fw = np.stack([np.cos(th), np.sin(th), 0 * th], 1)               # forward and to the left at every step
lf = np.stack([-np.sin(th), np.cos(th), 0 * th], 1)
TOP = np.zeros((N, 3))
for k in range(1, N):
    TOP[k] = TOP[k - 1] + (fw[k - 1] + fw[k]) / 2 * HOP - (0, 0, DROP)
TOP += (0, 0, N * DROP + 1.0)
TS = CubicSpline(np.arange(N), TOP)
YAW = CubicSpline(np.arange(N), np.unwrap(th))


def tm(b):
    """Time of beat b, also before the first and after the last."""
    return tn[0] + b * SLOW if b < 0 else tn[-1] + (b - N + 1) * FAST if b >= N else tn[int(b)]


# ---- the bowl
BR, BD = 1.75, .62                                               # radius and depth
BC = TOP[-1] + fw[-1] * (BR + .28) - (0, 0, 1.75)                # middle of its rim
# ---- the marbles: gold first, then whoever joins from the sky
WHO = [(0, 0)] + JOIN
LAT = [0.0] + [float(x) for x in g.uniform(-.20, .20, len(JOIN))]


def build_paths():
    M_ = len(WHO)
    pos = np.full((F, M_, 3), np.nan, np.float32)
    rot = np.zeros((F, M_, 3, 3), np.float32)
    rot[:] = np.eye(3)
    hits, ex = [[] for _ in range(N)], []
    for i, (b0, off) in enumerate(WHO):
        A = (hop.rodr(np.array([0, 0, 1.]), g.uniform(0, 6)) @ hop.rodr(np.array([1., 0, 0]), g.uniform(0, 3))).reshape(3, 3)
        P = TOP + lf * LAT[i] + (0, 0, R)
        k0 = b0 + off
        a0 = tm(b0)
        Te = .85                                                 # falls in from above
        m = (t < a0) & (t >= a0 - Te)
        q = (a0 - t[m])[:, None]
        pos[m, i] = P[k0] - fw[k0] * q * .5
        pos[m, i, 2] += (4.9 * (2 * Te * q - q * q))[:, 0] * 1.0
        rot[m, i] = A
        b = b0
        for k in range(k0, N - 1):
            a, c = tm(b), tm(b + 1)
            hits[k].append(a)
            m = (t >= a) & (t < c)
            d = P[k + 1] - P[k]
            ax = hop.roll_axis(d)
            w = HOP / R * .8
            pos[m, i], _ = hop.arc(P[k], P[k + 1], APEX, c - a, t[m] - a)
            rot[m, i] = hop.rodr(ax, (t[m] - a) / (c - a) * w) @ A
            A = hop.rodr(ax, w).reshape(3, 3) @ A
            b += 1
        hits[N - 1].append(tm(b))
        ex.append((tm(b), P[N - 1], A))
    return pos, rot, hits, ex


pos, rot, hits, ex = build_paths()
# ---- the bowl's marbles and everybody who jumps in: soft-sphere physics
PRE = 5.0                                                        # s of settling before the video starts
FS = F + int(PRE * FPS) + 1
sm = Sim(FS)
hw = 40
for a in np.arange(hw) / hw * 2 * math.pi:                       # the wall, from flat plates
    c, s = math.cos(a), math.sin(a)
    sm.prim('box', BC + (c * (BR + .06), s * (BR + .06), -BD / 2 + .3), (.06, math.pi * (BR + .1) / hw * 1.1, BD / 2 + .3), rotz(a), 3, e=.3)
sm.prim('box', BC - (0, 0, BD + .2), (BR + .2, BR + .2, .2), None, 3, e=.35)
col0 = []
for i in range(BOWL):
    a, q = g.uniform(0, 2 * math.pi), math.sqrt(g.uniform(0, 1)) * (BR - .2)
    sm.add(BC + (q * math.cos(a), q * math.sin(a), .2 + .035 * i), R, 0.0)
for i, (t_, p, _) in enumerate(ex):
    a, q = g.uniform(0, 2 * math.pi), math.sqrt(g.uniform(0, 1)) * (BR - .55)
    if i == 0:
        q = 0                                                    # gold lands in the middle
    to = BC + (q * math.cos(a) * .8, q * math.sin(a) * .8, -BD + .45)
    vz = 2.3
    tt = (vz + math.sqrt(vz * vz + 2 * 9.81 * (p[2] - to[2]))) / 9.81
    sm.add(p, R, t_ + PRE, ((to[0] - p[0]) / tt, (to[1] - p[1]) / tt, vz), w=tuple(hop.roll_axis(fw[-1]) * 9))
sp, sr, ev = sm.run(110)
o = int(PRE * FPS)
bpos, brot = sp[o:o + F, :BOWL], sr[o:o + F, :BOWL]
for i, (t_, p, A) in enumerate(ex):
    f0 = int(math.ceil(t_ * FPS))
    if f0 < F:
        pos[f0:, i] = sp[o + f0:o + F, BOWL + i]
        rot[f0:, i] = sr[o + f0:o + F, BOWL + i] @ (sr[o + f0, BOWL + i].T @ A)

# ---- the camera: keys in the gold marble's own frame, eased
u = np.interp(t, np.r_[tm(-4), tn, TE + 3], np.r_[-4., np.arange(N), N + .6])
u = np.convolve(np.pad(u, 9, mode='edge'), np.hanning(19) / np.hanning(19).sum(), 'valid')
kb = np.array([c[0] for c in CAM], float)
key = lambda v: PchipInterpolator(kb, np.array(v, float))(np.clip(u, kb[0], kb[-1]))
al, sd, hi = (key([c[1][i] for c in CAM]) for i in range(3))
ahead, fov = key([c[2] for c in CAM]), key([c[3] for c in CAM])


def on_path(x):
    """The path at fractional step x, continued straight past both ends."""
    c = np.clip(x, 0, N - 1)
    y = YAW(c)
    f_ = np.stack([np.cos(y), np.sin(y), 0 * y], -1)
    return TS(c) + f_ * ((x - c) * HOP)[..., None] - (0, 0, 1.) * ((x - c) * DROP)[..., None], f_


base, f_ = on_path(u)
l_ = np.stack([-f_[:, 1], f_[:, 0], 0 * f_[:, 0]], -1)
campos = base + f_ * al[:, None] - l_ * sd[:, None] + np.c_[np.zeros((F, 2)), hi + .25]
look, _ = on_path(u + ahead / HOP)
look = look + (0, 0, .22)
s_ = np.clip((t - (TE - .5)) / 2.2, 0, 1)
s_ = (s_ * s_ * (3 - 2 * s_))[:, None]                           # at the end it lifts over the bowl
campos = campos * (1 - s_) + (BC - fw[-1] * 3.1 + (0, 0, 4.9)) * s_
look = look * (1 - s_) + (BC + (0, 0, -.35)) * s_
fov = fov * (1 - s_[:, 0]) + 46 * s_[:, 0]

def smoothness():
    """Largest camera acceleration (m/s2) and turn rate (degrees/s): a jerky key shows up here."""
    a = np.abs(np.diff(campos, 2, axis=0) * FPS * FPS).max()
    d = look - campos
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    return round(float(a), 1), round(float(np.degrees(np.arccos(np.clip((d[1:] * d[:-1]).sum(1), -1, 1))).max() * FPS), 1)


if __name__ == '__main__':
    mode = sys.argv[1]
    print('ride', F, 'frames', round(DUR, 1), 's', len(WHO), 'riders; last beat', round(TE, 2))
    d = np.linalg.norm(np.nan_to_num(pos, nan=99) - campos[:, None], axis=2)
    f0, i0 = np.unravel_index(d.argmin(), d.shape)
    print('closest a rider gets to the camera:', round(float(d.min()), 2), 'm, rider', i0, 'frame', f0)
    print('camera: at most', *smoothness(), '(m/s2, degrees/s)')
    if mode in ('pv', 'render', 'thumb'):
        m = Mesh()
        std_mats(m, 3.0)
        bl.start(F, exposure=.02, bloom=.50)
        rgb = lambda h, s=.86, v=1.0: tuple(int(255 * x) for x in colorsys.hsv_to_rgb(h % 1, s, v))
        for k in range(N):                                       # two and a half rainbows
            m.mat(f'tile{k}', lin(rgb(k / N * 2.5)), .07, hit=1.0)
        m.mat('cloud', (.93, .90, .95), 0.0)
        m.mat('rim', lin('#ffd15c'), .9, metal=1)
        m.mat('bowl', lin('#f4f1fb'), .08)
        tiles = []
        for k in range(N):
            tiles.append(m.begin())
            Rk = np.stack([fw[k], lf[k], (0, 0, 1.)], 1)
            m.box(TOP[k] - (0, 0, TH / 2), (HX, HY, TH / 2), f'tile{k}', .14, Rk, bevel=.02)
            m.end()
        # the bowl
        m.lathe([(0, -BD - .10), (BR * .7, -BD - .10), (BR + .02, -BD + .05), (BR + .12, -.05), (BR + .12, .02)], 'bowl', 72, BC)
        m.lathe([(BR, .02), (BR, -BD + .06), (BR - .06, -BD), (0, -BD)], 'bowl', 72, BC)
        a = np.linspace(0, 2 * math.pi, 73)
        m.tube([BC + ((BR + .06) * math.cos(x), (BR + .06) * math.sin(x), .03) for x in a], .075, 'rim', 12, closed=True, cap=False)
        # clouds under and around the stairs, never in the way of the camera
        h = np.random.default_rng(3)
        n = 0
        while n < 150:
            k = h.uniform(-6, N + 14)
            p, d = on_path(np.array(k))
            q = p + np.array([h.normal(0, 7), h.normal(0, 7), h.uniform(-7.5, .5)])
            s = h.uniform(.7, 1.9)
            near = np.linalg.norm(np.r_[campos[::6], TOP, [BC]] - q, axis=1).min()
            if near < 1.9 * s + 1.3 or np.linalg.norm((q - BC)[:2]) < BR + 2.2 * s and q[2] > BC[2] - 2.6 * s:
                continue
            for _ in range(9):
                v = h.normal(0, 1, 3) * (.75, .75, .20) * s
                m.sphere(q + v, s * h.uniform(.42, .72), 'cloud', 36, sc=(1.1, 1.1, .82))
            n += 1
        parts = bl.finish_mesh(m)
        for k in range(N):
            on = np.array(hits[k])
            bl.animate(parts[tiles[k]], loc=np.c_[np.zeros((F, 2)), -.035 * hop.pulses(F, FPS, on, .10)], glow=.10 + hop.pulses(F, FPS, on, .28, .80))
        pl = np.zeros((F, 8, 8), np.float32)                     # coloured light from the steps just hit, on the marbles near the gold one
        for f in range(F):
            b = int(np.searchsorted(tn, t[f] + 1e-6)) - 1
            for j in range(8):
                k = b + (j - 4)
                if 0 <= k < N and hits[k]:
                    d = min((t[f] - x for x in hits[k] if t[f] >= x - .02), default=9)
                    pl[f, j, :3], pl[f, j, 3] = TOP[k] + (0, 0, .28), 1.0
                    pl[f, j, 4:7] = np.array(lin(rgb(k / N * 2.5))) * .5 * math.exp(-max(0, d) / .25)
        bl.st['pl.f32'] = pl
        bl.world((.13, .10, .46), (.98, .46, .62), .5, strength=.80)
        bl.light('SUN', (-5, -7, 9), (0, 0, 0), 3.1, (1, .88, .78), .10)
        CO = ['#ff4d6d', '#ff8a1f', '#ffd23a', '#58d64a', '#21c7d9', '#3b7bff', '#a45bff', '#ff6fc4', '#f4f3ee']
        st = ['plastic', 'plastic', 'stripe', 'plastic', 'dots', 'plastic', 'half']
        cols = [lin('#ffc02e')] + [lin(CO[(i * 4 + 1) % 9]) for i in range(len(JOIN))]
        bl.marbles('riders', pos, R, cols, ['metal'] + [st[i % 7] for i in range(len(JOIN))], [lin('#ffffff')] * len(WHO), rot)
        bl.marbles('bowl', bpos, R, [lin(CO[i % 9]) for i in range(BOWL)], [st[(i * 3) % 7] for i in range(BOWL)], [lin('#ffffff')] * BOWL, brot)
        bl.camera(campos, look, fov, F=F)
        bl.save('', 'ride')
        if mode == 'pv':
            bl.preview(BUILD + '/tmp/ride.png', [int(x) for x in sys.argv[2].split(',')])
        if mode == 'thumb':
            bl.st['job'].still(int(sys.argv[2]) if len(sys.argv) > 2 else int(tn[62] * FPS) - 1, 1080, 1920, 4, os.path.join(BUILD, 'thumbnail.png'))
    if mode in ('audio', 'render'):
        a = aud.Track(DUR, 9)
        CH_ = {'C': (48, (64, 67, 72)), 'G7': (43, (65, 67, 71))}
        for b in range(N):
            n_ = sum(1 for (b0, off) in WHO if b0 <= b and b + off < N)
            k = min(1.0, (n_ - 1) / 14)
            root, tri = CH_[CHORD[b]]
            x = TUNE[b]
            if x > 0:
                a.note(tn[b], x, .46)
                a.note(tn[b], x + 12, .06 + .14 * k, 'spark', .25)
            else:
                a.note(tn[b], tri[b % 3] + 12, .14, 'spark', -.2)
            if b % 2 == 0:
                a.note(tn[b], root if b % 4 == 0 else root + 7, .14 + .12 * k, 'bass')
            elif n_ > 1:
                for q, x2 in enumerate(tri):
                    a.note(tn[b], x2, .03 + .08 * k, 'inner', (-.35, .35, 0)[q])
            a.knock(tn[b], 3.0 + 2 * k, 7, 1.2)
        for q, x in enumerate((48, 60, 64, 67, 72, 76, 79, 84)):
            a.note(TE + .30, x, .30 if q else .4, 'bass' if q < 1 else 'lead', (q % 3 - 1) * .3)
        for q in range(10):
            a.note(TE + .36 + .05 * q, (72, 76, 79, 84, 88, 91, 96, 91, 88, 96)[q], .07, 'spark', -.5 + .1 * q)
        a.whoosh(0, .8, .05, 300, 1500)
        a.whoosh(TE - .2, 1.2, .09, 250, 2400)
        last = {}
        n = 0
        for e in ev:                                             # clicks from the bowl
            if PRE < e[0] < PRE + DUR - 1.0 and n < 1200:
                a.knock(e[0] - PRE, e[2], e[3], .8)
                n += 1
        a.write(f'{OUT}/audio/ride.wav', lufs=-14.2)
    if mode == 'render':
        import glob
        import hashlib
        import shutil
        jd = bl.st['job'].path                                   # finished 90-frame chunks are kept only while nothing changed
        h = hashlib.sha256()
        for p in sorted(glob.glob(jd + '/*.*')):
            if not p.endswith('bake.bin') and os.path.basename(p) != 'chunks.sha':
                h.update(open(p, 'rb').read())
        c = os.path.join(jd, 'chunks.sha')
        if not os.path.exists(c) or open(c).read() != h.hexdigest():
            for p in glob.glob(jd + '/ch_*'):
                shutil.rmtree(p)
            open(c, 'w').write(h.hexdigest())
        finish('ride')
