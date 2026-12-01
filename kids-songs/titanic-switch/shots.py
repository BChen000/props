"""The shots of The Titanic Switch. Each scene function gets (t, x, gt) and returns a frame description:
dict(items, cam, lights, env, adds, post). t: seconds into the scene; x.T / x.E: line starts / ends in the scene."""
import paths  # noqa: F401  (../conspiracy-kit and the sibling props on sys.path)
import math
import numpy as np
from glr import T, R3, S, euler
from kit_shots import *          # noqa: F401,F403
import kit_shots as KSH
import kit_vehicles as V
from poses import G
import man
import layout as L

bind(L)
GLOBAL = KSH.GLOBAL
SE, YD, DP = L.SEA, L.YARD, L.DEEP
LL = L.HULL_L
DRAFT = LL * 0.075 * 0.38
HB = SE + np.array([0.0, 3000.0, 0.0])          # the night harbour (the switch)


class Sub:
    """The lines of scene context x from line i0 on, as their own context starting `lead` s before line i0."""
    def __init__(self, x, i0, lead=0.15):
        self.off = x.T[i0] - lead
        self.T = [v - self.off for v in x.T[i0:]]
        self.E = [v - self.off for v in x.E[i0:]]
        self.dur = x.dur - self.off


def ocean(center, t, amp=0.5, size=1400.0, n=70, col=(0.02, 0.07, 0.10), name='ocean', base=None):
    """A wavy sea of size x size metres centred under `center`, rebuilt for time t (waves are fixed to `base`)."""
    base = SE if base is None else np.asarray(base, float)
    loc = np.asarray(center, float) - base
    xs, ys = V.ocean_grid(size, n, (loc[0], loc[1]))
    GLOBAL['R'].set_dynamic(name, V.ocean_mesh(xs, ys, t, amp, col, base))
    return [(name, np.eye(4), dict(spec=1.2, shin=60, cast=False))]


LINER_MATS = {'hull': dict(spec=0.7, shin=40), 'red': dict(spec=0.3), 'white': dict(spec=0.3), 'funnels': dict(spec=0.2),
              'funnel_tops': {}, 'masts': {}, 'band': dict(spec=0.8, shin=50), 'win': dict(spec=0.2), 'props': dict(spec=1.2, shin=40),
              'rudder': {}, 'smoke': dict(spec=0.0, cast=False), 'gash': {}}


def ship_M(p, yaw=0.0, pitch=0.0, roll=0.0):
    """A ship's transform: p is the point on the waterline under midships; angles in degrees (pitch > 0: bow down)."""
    return T(p) @ R3(euler(math.radians(pitch), math.radians(roll), math.radians(yaw))) @ T((0, 0, -DRAFT))


def liner(Mx, lit=0.0, smoke=True, gash=False):
    its = []
    for part, mat in LINER_MATS.items():
        if (part == 'smoke' and not smoke) or (part == 'gash' and not gash):
            continue
        m = dict(mat)
        if part == 'win' and lit > 0:
            m['emit'] = (1.6 * lit, 1.15 * lit, 0.6 * lit)
        its.append((f'lin_{part}', Mx, m))
    return its


def hawke(Mx):
    return [(f'cr_{k}', Mx, dict(spec=0.5, shin=30)) for k in ('hull', 'sup', 'funnel', 'guns')]


def sun(energy=1.6, d=(0.4, 0.5, -0.6), col=(1.0, 0.95, 0.85)):
    return dict(type='dir', dir=d, col=col, energy=energy, spec=1.0)


DAY_ENV = dict(amb_top=(0.20, 0.24, 0.30), amb_bot=(0.06, 0.07, 0.08), fog_col=(0.62, 0.70, 0.78), fog_d=0.0004, fog_h=2000.0)
NIGHT_ENV = dict(amb_top=(0.015, 0.02, 0.035), amb_bot=(0.004, 0.005, 0.008), fog_col=(0.01, 0.015, 0.025), fog_d=0.0006, fog_h=2000.0)


def beam_M(pos, target, half_deg, length):
    """The 'beam' cone (apex at the origin, opening down -Z) pointed from pos at target."""
    d = np.asarray(target, float) - np.asarray(pos, float)
    d /= np.linalg.norm(d)
    z = -d
    xa = np.cross((0.0, 0.0, 1.0) if abs(z[2]) < 0.95 else (1.0, 0.0, 0.0), z); xa /= np.linalg.norm(xa)
    ya = np.cross(z, xa)
    R = np.eye(4); R[:3, 0], R[:3, 1], R[:3, 2] = xa, ya, z
    r = length * math.tan(math.radians(half_deg))
    return T(pos) @ R @ S((r, r, length))


# ------------------------------------------------------------------ scenes
def s_hook(t, x, gt):
    return shot_hook(t, x, gt)


def s_sisters(t, x, gt):
    v = 7.0
    A = SE + np.array([0.0, -v * gt, 0.0])
    B = SE + np.array([36.0, 10.0 - v * gt, 0.0])
    k = eio(t / x.dur)
    eye = A + lerp((-44.0, -84.0, 9.0), (-58.0, -138.0, 24.0), k)
    tgt = lerp(A + np.array([0.0, -8.0, 6.0]), (A + B) / 2 + np.array([0.0, 0.0, 6.0]), k)
    c = cam(eye, tgt, 38, t, 0.15)
    c['far'], c['near'] = 9000, 1.0
    bob = lambda s: 0.25 * math.sin(gt * 0.8 + s)
    items = (liner(ship_M(A + [0, 0, bob(0)], 0, 0.3 * math.sin(gt * 0.6))) + liner(ship_M(B + [0, 0, bob(2)], 0, 0.3 * math.sin(gt * 0.6 + 1)))
             + ocean((A + B) / 2, gt, 0.45) + [sky('sky_day'), ('clouds', np.eye(4), dict(spec=0.0))])
    return dict(items=items, cam=c, lights=[sun(1.7, (0.5, 0.6, -0.6)), dict(type='dir', dir=(-0.3, -0.2, 0.8), col=(0.4, 0.5, 0.6), energy=0.25)],
                env=DAY_ENV, adds=[], post=dict(exposure=1.0, vignette=0.45, grain=0.02, bloom=0.35))


PSI = math.radians(-25.0)                     # HMS Hawke's heading: bow towards -x, -y
BOWD = np.array([math.sin(PSI), -math.cos(PSI), 0.0])


def s_hawke(t, x, gt):
    if t >= x.T[1] - 0.15:
        s = Sub(x, 1)
        return shot_board_lines(t - s.off, s, gt, ['p_blame'], dist_=1.05)
    ti = x.T[0] + 2.0
    O = SE + np.array([0.0, -6.0 * t, 0.0])
    Oi = SE + np.array([0.0, -6.0 * ti, 0.0])
    hit = Oi + np.array([4.7, LL * 0.26, 0.0])
    Ci = hit - BOWD * 38.0
    if t < ti:
        C = Ci + BOWD * 9.0 * (t - ti)
        yaw = 0.0
    else:
        u = t - ti
        C = Ci + (O - Oi) * 0.8 - BOWD * 1.2 * (1 - math.exp(-u / 0.5))
        yaw = 7.0 * (1 - math.exp(-u / 0.8))
    MH = ship_M(C, math.degrees(PSI) + yaw, -0.4 * (t > ti) * math.exp(-max(t - ti, 0) / 0.6))
    roll_o = 1.5 * math.exp(-max(t - ti, 0) / 0.9) * math.sin(max(t - ti, 0) * 6) if t > ti else 0.0
    MO = ship_M(O, 0.0, 0.0, roll_o)
    eye = O + np.array([112.0, 118.0, 52.0])
    c = cam(eye, O + np.array([14.0, 26.0, 0.0]), 40, t, 0.12)
    if t > ti:
        j = jolt(t - ti, 0.9) * math.exp(-(t - ti) / 0.35)
        c['eye'] = tuple(np.add(c['eye'], j)); c['target'] = tuple(np.add(c['target'], j * 0.5))
    c['far'], c['near'] = 9000, 1.0
    items = liner(MO, gash=t > ti + 0.05) + hawke(MH) + ocean(O, gt, 0.45) + [sky('sky_day'), ('clouds', np.eye(4), dict(spec=0.0))]
    adds = []
    if t > ti:
        u = t - ti
        hp = O + np.array([6.0, LL * 0.26, -1.0])
        sc = 2.6 * math.sin(min(u / 1.4, 1.0) * math.pi) + 0.01
        items.append(('spray', T(hp + np.array([0, 0, 3.0 * min(u, 0.6)])) @ S((sc, sc, sc * 1.6)), dict(spec=0.2)))
    return dict(items=items, cam=c, lights=[sun(1.6, (-0.45, -0.5, -0.6)), dict(type='dir', dir=(0.3, 0.2, 0.8), col=(0.4, 0.5, 0.6), energy=0.25)],
                env=DAY_ENV, adds=adds, post=dict(exposure=1.0, vignette=0.45, grain=0.02, bloom=0.35))


def s_switch(t, x, gt):
    if t >= x.T[2] - 0.15:
        s = Sub(x, 2)
        return shot_board_lines(t - s.off, s, gt, ['n_sink', 'n_money'], dist_=0.55)
    ts = x.T[1] + 0.15
    s = eio((t - ts) / 1.7)
    d, e = 17.0, 52.0
    A = HB + np.array([-d * math.cos(math.pi * s), -e * math.sin(math.pi * s), 0.0])
    B = HB + np.array([d * math.cos(math.pi * s), e * math.sin(math.pi * s), 0.0])
    a = math.radians(-8.0 + 6.0 * t / x.dur)
    eye = HB + np.array([300.0 * math.sin(a) * 0.25, -70.0 + 10.0 * t / x.dur, 285.0 - 8.0 * t / x.dur])
    c = cam(eye, HB + np.array([0.0, 4.0, 0.0]), 40, t, 0.1)
    c['far'], c['near'] = 9000, 1.0
    items = (liner(ship_M(A, 0, 0, 0.4 * math.sin(gt)), lit=1.0, smoke=False) + liner(ship_M(B, 0, 0, 0.4 * math.sin(gt + 1)), lit=1.0, smoke=False)
             + ocean(HB, gt, 0.08, size=320, n=96, col=(0.015, 0.03, 0.045), name='hocean')
             + [('quay', T(HB), dict(spec=0.2)), ('qlamps', T(HB), dict(emit=(2.2, 1.7, 1.0)))])
    adds = []
    for sx in (-1, 1):
        for y in np.arange(-190, 200, 30):
            adds.append(('quad', billboard(HB + np.array([sx * 47, y, 11.5]), c['eye'], 12.0), dict(amode=1, col=(1.0, 0.75, 0.45), int=0.5)))
    lights = [dict(type='dir', dir=(0.3, 0.2, -0.9), col=(0.5, 0.6, 0.85), energy=0.6, spec=1.0)]
    for sx in (-1, 1):
        for y in (-150, -60, 30, 120):
            lights.append(dict(type='point', pos=tuple(HB + [sx * 44, y, 12]), col=(1.0, 0.75, 0.45), energy=2500.0, range=80, spec=0.6))
    return dict(items=items, cam=c, lights=lights, env=NIGHT_ENV, adds=adds, post=dict(exposure=1.25, vignette=0.55, grain=0.026, bloom=0.55))


BOATS = [(30.0, 52.0), (10.0, 70.0), (44.0, 40.0), (-6.0, 50.0)]


def s_ice(t, x, gt):
    k = t / x.dur
    P = SE + np.array([0.0, 0.0, -2.8 - 1.6 * k])
    MS = ship_M(P, 24.0, 12.5 + 4.0 * k, 2.0)
    fl = 1.0
    if 0.62 < k < 0.66 or 0.78 < k < 0.80:
        fl = 0.25
    eye = SE + np.array([42.0, 86.0, 4.0 + 0.25 * math.sin(gt * 1.1)])
    c = cam(eye, SE + np.array([12.0, 14.0, 9.0]), 46, t, 0.12)
    c['far'], c['near'] = 9000, 1.0
    items = liner(MS, lit=fl, smoke=False) + ocean(SE + np.array([-40, 90, 0]), gt, 0.18, size=1600, n=80, col=(0.008, 0.016, 0.024))
    items += [sky('sky_night'), sky('stars'), ('berg', T(SE + np.array([-380.0, -620.0, -3.0])) @ R3(euler(0, 0, 0.6)), dict(spec=0.4))]
    adds = []
    lights = [dict(type='dir', dir=(0.3, -0.4, -0.85), col=(0.5, 0.6, 0.85), energy=0.8, spec=0.8)]
    for kk, (bx, by) in enumerate(BOATS):
        p = SE + np.array([bx, by, -0.35 + 0.12 * math.sin(gt * 1.3 + kk)])
        items.append(('boat', T(p) @ R3(euler(0, 0.05 * math.sin(gt + kk), 0.6 * kk)), dict(spec=0.3)))
        items.append(('lantern', T(p), dict(emit=(1.2, 0.9, 0.5))))
        adds.append(('quad', billboard(p + np.array([0, 0, 1.4]), c['eye'], 1.0), dict(amode=1, col=(1.0, 0.75, 0.4), int=0.6)))
        lights.append(dict(type='point', pos=tuple(p + [0, 0, 1.6]), col=(1.0, 0.7, 0.4), energy=12.0, range=10, spec=0.5))
    for yy in (-30.0, 0.0, 30.0):
        q = MS @ np.array([-8.0, yy, DRAFT + 3.0, 1.0])
        lights.append(dict(type='point', pos=tuple(q[:3]), col=(1.0, 0.8, 0.5), energy=300.0 * fl, range=40, spec=0.8))
    return dict(items=items, cam=c, lights=lights, env=NIGHT_ENV, adds=adds, post=dict(exposure=1.3, vignette=0.6, grain=0.028, bloom=0.6))


def s_book(t, x, gt):
    return shot_board(t, x, gt, 'p_book', (0.25, -1.7, 0.0), (0.03, -0.95, -0.02), aim0=(0.12, 0, -0.02))


SIGN = {'400': YD + np.array([-10.5, -50.7, 14.0]), '401': YD + np.array([10.5, -50.7, 14.0])}


def s_numbers(t, x, gt):
    e_wide = lerp(YD + np.array([-46.0, -150.0, 36.0]), YD + np.array([-34.0, -134.0, 31.0]), eio(t / max(x.T[2], 0.1)))
    t_wide = YD + np.array([0.0, -8.0, 10.0])
    k2 = eio((t - (x.T[2] - 0.4)) / 0.9)
    k3 = eio((t - (x.T[3] - 0.35)) / 0.7)
    e400 = SIGN['400'] + np.array([-4.0, -21.0, -1.5])
    e401 = SIGN['401'] + np.array([4.0, -21.0, -1.5])
    eye = lerp(lerp(e_wide, e400, k2), e401, k3)
    tgt = lerp(lerp(t_wide, SIGN['400'], k2), SIGN['401'], k3)
    c = cam(eye, tgt, 38 - 4 * k2, t, 0.03)
    c['far'], c['near'] = 6000, 1.0
    items = [(nm, np.eye(4), dict(spec=0.3)) for nm in ('y_ground', 'y_hull400', 'y_hull400_red', 'y_hull401', 'y_hull401_red', 'y_blocks',
                                                       'y_scaff', 'y_sheds', 'sign_wires')]
    items += [('gantry', np.eye(4), dict(spec=0.4, shin=30)), ('y_water', np.eye(4), dict(spec=1.0, shin=60)),
              ('sign400', np.eye(4), dict(tex='yard400', spec=0.1)), ('sign401', np.eye(4), dict(tex='yard401', spec=0.1)), sky('yard_sky')]
    env = dict(amb_top=(0.24, 0.25, 0.27), amb_bot=(0.07, 0.07, 0.07), fog_col=(0.55, 0.57, 0.60), fog_d=0.0006, fog_h=3000.0)
    return dict(items=items, cam=c, lights=[sun(1.45, (0.35, 0.55, -0.7), (1.0, 0.96, 0.90)), dict(type='dir', dir=(-0.4, -0.3, 0.5), col=(0.5, 0.55, 0.6), energy=0.3)],
                env=env, adds=[], post=dict(exposure=1.05, vignette=0.45, grain=0.02, bloom=0.3))


DECAL = DP + np.array([9.33, -8.84, 6.29])
DECAL_N = np.array([-math.sin(0.42), math.cos(0.42), 0.0])
_SNOW = None


def s_prop(t, x, gt):
    global _SNOW
    k = eio(t / max(x.T[1] + 0.2, 0.1))
    eye = lerp(DP + np.array([19.0, 14.0, 7.5]), DECAL + DECAL_N * 6.0 + np.array([1.0, 0.0, 0.8]), k)
    eye = eye + np.array([0.15 * math.sin(gt * 0.5), 0.0, 0.1 * math.sin(gt * 0.7)])
    tgt = lerp(DP + np.array([5.0, -10.0, 4.0]), DECAL, k)
    c = cam(eye, tgt, 42 - 6 * k, t, 0.03)
    c['far'], c['near'] = 400, 0.3
    items = [(nm, np.eye(4), dict(spec=0.3, shin=20)) for nm in ('seabed', 'w_stern', 'w_rudder', 'w_shaft', 'w_rusticles', 'w_debris')]
    items += [('w_prop', np.eye(4), dict(spec=1.0, shin=30)), ('w_401', np.eye(4), dict(tex='blade401', tmode=3, spec=1.2, shin=40)),
              sky('deep_sky')]
    side = np.cross(np.subtract(c['target'], c['eye']), (0, 0, 1.0)); side /= np.linalg.norm(side)
    l1 = np.asarray(c['eye']) + side * 1.2 + np.array([0, 0, 1.4])
    l2 = np.asarray(c['eye']) - side * 1.2 + np.array([0, 0, 1.4])
    boost = 1.0 + 0.5 * ease((t - x.T[1] + 0.2) / 0.5)
    d1, d2 = np.linalg.norm(l1 - tgt), np.linalg.norm(l2 - tgt)
    lights = [spot(l1, tgt, col=(0.85, 0.95, 1.0), energy=0.24 * d1 ** 2 * boost, outer=30, inner=14, range=120, shadow=True, soft=2.0,
                   sh_fov=66, sh_near=0.3, sh_far=120, spec=1.0),
              spot(l2, tgt, col=(0.85, 0.95, 1.0), energy=0.13 * d2 ** 2 * boost, outer=30, inner=14, range=120, spec=0.8)]
    g = np.random.default_rng(3)
    if _SNOW is None:
        _SNOW = dict(p=g.uniform(-1, 1, (380, 3)), s=g.uniform(0.012, 0.035, 380), b=g.uniform(0.3, 1.0, 380))
    E = np.asarray(c['eye'])
    P = E + (_SNOW['p'] * np.array([9.0, 9.0, 6.0]) + np.array([0.0, 0.0, -0.25 * gt]) + 9.0) % 18.0 - 9.0
    motes('snow', P, E, _SNOW['s'], _SNOW['b'], near=0.4)
    adds = [('beam', beam_M(l1, tgt, 8, 22), dict(amode=0, col=(0.7, 0.85, 1.0), int=0.014)),
            ('beam', beam_M(l2, tgt, 8, 22), dict(amode=0, col=(0.7, 0.85, 1.0), int=0.010)),
            ('snow', np.eye(4), dict(amode=2, col=(0.7, 0.85, 0.95), int=0.55))]
    env = dict(amb_top=(0.010, 0.022, 0.028), amb_bot=(0.004, 0.007, 0.009), fog_col=(0.0, 0.014, 0.019), fog_d=0.022, fog_h=900.0)
    return dict(items=items, cam=c, lights=lights, env=env, adds=adds, post=dict(exposure=1.25, vignette=0.65, grain=0.03, bloom=0.45))


def s_money(t, x, gt):
    return shot_board(t, x, gt, 'p_insure', (0.25, -1.7, 0.02), (0.03, -1.18, 0.0), aim0=(0.10, 0, -0.02))


def s_olympic(t, x, gt):
    P = SE + np.array([0.0, 200.0 - 8.0 * gt, 0.0])
    k = eio(t / x.dur)
    eye = P + np.array([-74.0 + 6.0 * k, 52.0 + 10.0 * k, 11.0 + 2.0 * k])
    c = cam(eye, P + np.array([8.0, -10.0, 9.0]), 42, t, 0.12)
    c['far'], c['near'] = 9000, 1.0
    items = liner(ship_M(P + [0, 0, 0.25 * math.sin(gt * 0.8)], 0, 0.3 * math.sin(gt * 0.6)), lit=0.35)
    items += ocean(P, gt, 0.45, col=(0.05, 0.045, 0.06)) + [sky('sky_sunset'), ('sunclouds', np.eye(4), dict(spec=0.0))]
    items[-3] = (items[-3][0], items[-3][1], dict(spec=0.45, shin=40, cast=False))
    sd = np.array([0.8, -0.6, 0.06]); sd /= np.linalg.norm(sd)
    sunp = SE + sd * 4200.0
    env = dict(amb_top=(0.24, 0.17, 0.19), amb_bot=(0.07, 0.05, 0.05), fog_col=(0.62, 0.40, 0.33), fog_d=0.0005, fog_h=2000.0)
    adds = [('quad', billboard(sunp, c['eye'], 260.0), dict(amode=1, col=(1.0, 0.75, 0.45), int=2.2)),
            ('quad', billboard(sunp, c['eye'], 900.0), dict(amode=1, col=(1.0, 0.55, 0.30), int=0.35))]
    return dict(items=items, cam=c, lights=[sun(1.7, (-0.8, 0.6, -0.18), (1.0, 0.62, 0.36)), dict(type='dir', dir=(0.3, -0.2, -0.9), col=(0.45, 0.4, 0.55), energy=0.35)],
                env=env, adds=adds, post=dict(exposure=1.05, vignette=0.5, grain=0.022, bloom=0.55))


# ------------------------------------------------------------------ the ending: the room floods
def flood_mesh(wz, gt, x0=-3.3, x1=3.3, y0=-3.4, y1=1.38, n=34):
    xs, ys = np.linspace(x0, x1, n), np.linspace(y0, y1, n)
    X, Y = np.meshgrid(xs, ys, indexing='ij')

    def h(X, Y):
        return (0.012 * np.sin(3.1 * X + 2.3 * gt) + 0.010 * np.sin(4.3 * Y - 1.7 * gt + 1.0) + 0.006 * np.sin(7.0 * X + 5.0 * Y + 3.0 * gt))
    Z = wz + h(X, Y)
    e = 1e-3
    dx = (h(X + e, Y) - h(X - e, Y)) / (2 * e)
    dy = (h(X, Y + e) - h(X, Y - e)) / (2 * e)
    N = np.stack([-dx, -dy, np.ones_like(X)], -1); N /= np.linalg.norm(N, axis=-1, keepdims=True)
    V3 = np.stack([X, Y, Z], -1)
    a, b, c_, d = V3[:-1, :-1], V3[1:, :-1], V3[1:, 1:], V3[:-1, 1:]
    na, nb, nc, nd = N[:-1, :-1], N[1:, :-1], N[1:, 1:], N[:-1, 1:]
    P = np.stack([a, b, c_, a, c_, d], 2).reshape(-1, 3)
    NN = np.stack([na, nb, nc, na, nc, nd], 2).reshape(-1, 3)
    col = np.tile(np.array([[0.025, 0.06, 0.07]], np.float32), (len(P), 1))
    return dict(pos=P.astype(np.float32), nrm=NN.astype(np.float32), uv=np.zeros((len(P), 2), np.float32), col=col)


def s_end(t, x, gt):
    t_sink = x.E[1] + 0.3
    ts = t - t_sink
    keys = [(0, {}), (x.T[0] + 0.1, dict(G['small_shrug'], head=(0, 0, 5), dur=0.4)),
            (x.T[1] + 0.05, dict(G['explain_R'], head=(2, -4, 0), dur=0.45)),
            (t_sink + 0.1, dict(R=man.REST['R'], L=man.REST['L'], head=(14, 0, 0), dur=0.9))]
    rise = ease(ts / 3.2) if ts > 0 else 0.0
    wz = -0.05 + 2.12 * rise
    k = eio(min(t, t_sink) / max(t_sink, 0.1))
    eye0 = lerp((0.10, -1.85, 1.50), (0.06, -1.60, 1.52), k)
    u = eio(ts / 3.3) if ts > 0 else 0.0
    eye = lerp(eye0, (0.16, -1.62, 2.50), u)
    eye[2] = max(eye[2], wz + 0.34)
    tgt = lerp((0.0, 0.0, 1.45), (0.03, -0.05, 2.02), u)
    roll = math.radians(3.0) * ease(ts / 1.6) if ts > 0 else 0.0
    sh = 0.004 + (0.03 * math.exp(-ts / 0.5) if ts > 0 else 0.0)
    c = cam(eye, tgt, 36 - 3 * u, t, sh, up=(math.sin(roll), 0.0, math.cos(roll)))
    bulb = 1.0
    if ts > 1.7:
        tt = ts - 1.7
        bulb = 0.55 + 0.45 * (1.0 if (math.sin(tt * 23) * math.sin(tt * 7.1)) > -0.3 else 0.15)
    crt = 0.0 if wz > 0.9 else 1.0
    fr = room_frame(t, gt, c, keys, dict(dof=6 * (1 - u) + 2 * u, focus=dist(c, lerp(HEADC, (0.03, -0.05, 2.02), u)), exposure=1.0 + 0.1 * u),
                    bulb=bulb, swing=0.55 * ease(ts / 0.8) if ts > 0 else 0.0, crt=crt)
    # the hat floats off his head when the water reaches it
    hat_c, hat_zb = hat_local()
    its = []
    for it in fr['items']:
        if it[0] in HAT_PARTS:
            Wh = it[1]
            brim = Wh @ np.array([hat_c[0], hat_c[1], hat_zb, 1.0])
            if wz + 0.005 >= brim[2]:
                s = min(1.0, (wz - brim[2]) / 0.35) if rise < 1 else 1.0
                s2 = max(0.0, ts - 3.2)
                p = np.array([brim[0] + 0.10 * s + 0.05 * s2, brim[1] - 0.14 * s - 0.06 * s2, wz + 0.004 + 0.008 * math.sin(gt * 2.1)])
                Rw = euler(0.07 * math.sin(gt * 1.3), 0.06 * math.sin(gt * 1.7 + 1.0), 0.35 * s + 0.22 * s2)
                Rf = rot_slerp(Wh[:3, :3], Rw, min(1.0, s * 2.5))
                it = (it[0], T(p) @ R3(Rf) @ T((-hat_c[0], -hat_c[1], -hat_zb)), it[2])
        its.append(it)
    fr['items'] = its
    if ts > 0.4:
        fr['no_caption'] = True
    if ts > 0:
        GLOBAL['R'].set_dynamic('flood', flood_mesh(wz, gt))
        tilt = math.radians(2.2) * ease(ts / 1.6)
        Wf = T((0, 0, wz)) @ R3(euler(0, tilt, 0)) @ T((0, 0, -wz))
        fr['items'].append(('flood', Wf, dict(spec=1.8, shin=90, cast=False)))
    return fr


SCENES = {
    'hook': dict(fn=s_hook, cap_y=1380), 'sisters': dict(fn=s_sisters, cap_y=1420), 'hawke': dict(fn=s_hawke, cap_y=1450),
    'switch': dict(fn=s_switch, cap_y=1450), 'ice': dict(fn=s_ice, cap_y=1420), 'book': dict(fn=s_book, cap_y=1520),
    'numbers': dict(fn=s_numbers, cap_y=1450), 'prop': dict(fn=s_prop, cap_y=1450), 'money': dict(fn=s_money, cap_y=1520),
    'olympic': dict(fn=s_olympic, cap_y=1420), 'end': dict(fn=s_end, cap_y=1420),
}
