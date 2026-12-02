"""The shots of The Dancing Plague. Each scene function gets (t, x, gt) and returns a frame description:
dict(items, cam, lights, env, adds, post). t: seconds into the scene; x.T / x.E: line starts / ends in the scene."""
import paths  # noqa: F401  (../conspiracy-kit and the sibling props on sys.path)
import math
import numpy as np
from glr import T, R3, S, euler
from kit_shots import *          # noqa: F401,F403
import kit_shots as KSH
from poses import G
import man
import layout as L

bind(L)
GLOBAL = KSH.GLOBAL
CT, SQ, ST, SH = L.CITY, L.SQUARE, L.STAGE, L.SHRINE
TORCHES = [(-22.0, -18.0), (22.0, -18.0), (-22.0, 14.0), (22.0, 14.0), (-10.0, 26.0), (10.0, 26.0), (-26.0, -2.0), (26.0, -2.0)]
CITY_PARTS = ['c_plaster', 'c_timber', 'c_roof', 'c_dark', 'c_ground', 'c_cathedral', 'c_well', 'c_stage', 'c_torches']


class Sub:
    def __init__(self, x, i0, lead=0.15):
        self.off = x.T[i0] - lead
        self.T = [v - self.off for v in x.T[i0:]]
        self.E = [v - self.off for v in x.E[i0:]]
        self.dur = x.dur - self.off


def dancer(name, p, t, k, energy=1.0, fall=0.0, speed=1.0):
    """One dancer at p (feet): name is a variant ('0'..'7' or 'woman'); energy 0 stands still; fall 0..1 tips them over."""
    f = (1.5 + 0.3 * (k % 4)) * speed
    ph = k * 1.73
    up = (math.sin(math.pi * f * t + ph) > 0) and energy > 0.3
    bob = 0.10 * energy * abs(math.sin(2 * math.pi * f * t + ph))
    yaw = ph * 2.0 + energy * (1.3 * math.sin(2 * math.pi * 0.35 * t + ph) + (2.2 * t * speed if k % 3 == 1 else 0.0))
    tx = math.radians(11) * energy * math.sin(2 * math.pi * f * t + ph)
    ty = math.radians(9) * energy * math.sin(math.pi * f * t + ph + 1.0)
    if fall > 0:
        Mx = T(p) @ R3(euler(0, 0, yaw)) @ R3(euler(-math.radians(88) * fall, 0, 0))
    else:
        Mx = T(np.asarray(p) + np.array([0, 0, bob])) @ R3(euler(tx, ty, yaw))
    nm = (f"woman_{'up' if up else 'dn'}" if name == 'woman' else f"{'up' if up else 'dn'}{name}")
    return (nm, Mx, dict(spec=0.2))


def crowd(center, n, radius, t, seed=3, energy=1.0, avoid=None, speed=1.0, falls=None):
    g = np.random.default_rng(seed)
    out = []
    for i in range(n):
        r = radius * math.sqrt(g.random()); a = g.uniform(0, 2 * math.pi)
        p = np.asarray(center, float) + np.array([r * math.cos(a), r * math.sin(a), 0.0])
        if avoid is not None and np.linalg.norm(p[:2] - np.asarray(avoid)[:2]) < 2.2:
            continue
        fl = falls(i) if falls else 0.0
        out.append(dancer(str(i % 8), p, t + i * 0.37, i, energy, fl, speed))
    return out


def city_items(night=False, flames=1.0):
    its = [(nm, np.eye(4), dict(spec=0.15)) for nm in CITY_PARTS]
    if night:
        its.append(('c_flames', np.eye(4), dict(emit=(2.4 * flames, 1.3 * flames, 0.4 * flames), cast=False)))
    return its


SUN = dict(type='dir', dir=(-0.4, 0.5, -0.75), col=(1.0, 0.92, 0.75), energy=1.6, spec=0.6)
DAY_ENV = dict(amb_top=(0.24, 0.25, 0.28), amb_bot=(0.10, 0.08, 0.06), fog_col=(0.80, 0.78, 0.72), fog_d=0.0007, fog_h=900.0)
NIGHT_ENV = dict(amb_top=(0.035, 0.04, 0.07), amb_bot=(0.012, 0.012, 0.018), fog_col=(0.02, 0.02, 0.035), fog_d=0.003, fog_h=900.0)
DUSK_ENV = dict(amb_top=(0.20, 0.15, 0.18), amb_bot=(0.07, 0.05, 0.05), fog_col=(0.55, 0.38, 0.32), fog_d=0.003, fog_h=900.0)


def torch_light(flick=1.0):
    lights, adds = [], []
    for k, (x, y) in enumerate(TORCHES):
        p = SQ + np.array([x, y, 3.0])
        f = flick * (0.85 + 0.15 * math.sin(KSH.GLOBAL.get('gt', 0.0) * 9 + k))
        lights.append(dict(type='point', pos=tuple(p), col=(1.0, 0.6, 0.25), energy=70.0 * f, range=20, spec=0.4))
        adds.append(('quad', None, p, f))
    return lights, adds


def torch_adds(c, flick=1.0):
    out = []
    for k, (x, y) in enumerate(TORCHES):
        p = SQ + np.array([x, y, 3.0])
        out.append(('quad', billboard(p, c['eye'], 1.6), dict(amode=1, col=(1.0, 0.6, 0.25), int=0.9 * flick)))
    return out


# ------------------------------------------------------------------ scenes
def s_hook(t, x, gt):
    return shot_hook(t, x, gt)


WOMAN_Y = -20.0


def woman_pos(t, t_out):
    u = eio((t - t_out) / 1.3)
    return CT + np.array([lerp(-4.0, -1.0, u), WOMAN_Y + 1.2 * u, 0.0])


def s_street(t, x, gt):
    GLOBAL['gt'] = gt
    t_out = x.T[2] + 0.1                  # she steps out of a doorway
    t_dance = x.T[3] + 0.05
    t_lapse = x.T[5] - 0.15
    wp = woman_pos(t, t_out)
    energy = ease((t - t_dance) / 0.6)
    speed = 1.0
    sky_name, env, lights = 'sky_day', dict(DAY_ENV), [dict(SUN)]
    if t > t_lapse:                       # "She kept going for days.": days and nights race by
        speed = 1.8
        ph = ((t - t_lapse) / 1.1) % 1.0
        s = math.sin(2 * math.pi * ph)
        sun = dict(SUN, energy=1.6 * max(s, 0.0), dir=(-0.6 * math.cos(2 * math.pi * ph), 0.4, -max(0.15, s)))
        lights = [sun]
        if s > 0.25:
            sky_name = 'sky_day'
        elif s > -0.25:
            sky_name, env = 'sky_dusk', dict(DUSK_ENV)
        else:
            sky_name, env = 'sky_night', dict(NIGHT_ENV)
    if t < x.T[2] - 0.2:
        k = eio(t / max(x.T[2] - 0.2, 0.1))
        eye = CT + lerp((0.0, -64.0, 21.0), (0.6, -50.0, 5.0), k)
        tgt = CT + lerp((0.0, 40.0, 24.0), (0.0, 20.0, 6.0), k)
        fov = 42
    elif t < x.T[4] - 0.15:
        eye = CT + np.array([3.2, -31.0, 1.7]) + np.array([0, 0.6 * eio((t - x.T[2]) / 3.0), 0])
        tgt = wp + np.array([0, 0, 1.1])
        fov = 34
    else:
        a = math.radians(lerp(-105, -70, eio((t - x.T[4]) / (x.dur - x.T[4]))))
        eye = wp + np.array([4.5 * math.cos(a) + 0.8, 4.5 * math.sin(a), 1.6])
        tgt = wp + np.array([0, 0, 1.0])
        fov = 38
    c = cam(eye, tgt, fov, t, 0.004)
    c['far'], c['near'] = 3000, 0.1
    items = city_items(sky_name == 'sky_night') + [sky(sky_name)] + ([sky('stars')] if sky_name == 'sky_night' else [])
    if t >= t_out - 0.2:
        items.append(dancer('woman', wp, t, 0, energy, 0.0, speed))
    if sky_name == 'sky_night':
        lights.append(dict(type='point', pos=tuple(wp + [2.0, -2.0, 3.0]), col=(1.0, 0.65, 0.3), energy=8.0, range=10))
    return dict(items=items, cam=c, lights=lights, env=env, adds=[], post=dict(dof=3.0 if t > x.T[2] else 0.0, focus=dist(c, tgt),
                                                                             exposure=1.05, vignette=0.5, grain=0.022, bloom=0.4))


def s_square(t, x, gt):
    GLOBAL['gt'] = gt
    night = t > x.T[2] - 0.1
    u = eio((t - x.T[1] + 0.3) / (x.T[2] - x.T[1] + 0.2))
    eye = SQ + lerp((0.0, -27.0, 2.0), (2.0, -36.0, 27.0), u)
    tgt = SQ + lerp((0.0, -6.0, 1.6), (0.0, 2.0, 0.0), u)
    if night:
        v = eio((t - x.T[2] + 0.1) / 1.5)
        eye = lerp(eye, SQ + np.array([-12.0, -24.0, 9.0]), v)
        tgt = lerp(tgt, SQ + np.array([0.0, 0.0, 1.5]), v)
    c = cam(eye, tgt, 42, t, 0.01)
    c['far'], c['near'] = 3000, 0.1
    n = 40 if u < 0.05 else 150
    items = city_items(night) + crowd(SQ, n, 19.0, gt, 3, avoid=SQ + np.array([-8.0, -4.0, 0]))
    items += crowd(SQ + np.array([0, -34.0, 0]), 25, 3.0, gt, 9) if u > 0.3 else []
    if night:
        lights, _ = torch_light()
        lights.append(dict(type='dir', dir=(0.3, 0.6, -0.7), col=(0.4, 0.5, 0.8), energy=0.25))
        return dict(items=items + [sky('sky_night'), sky('stars')], cam=c, lights=lights, env=NIGHT_ENV, adds=torch_adds(c),
                    post=dict(exposure=1.25, vignette=0.55, grain=0.026, bloom=0.55))
    return dict(items=items + [sky('sky_day')], cam=c, lights=[dict(SUN)], env=DAY_ENV, adds=[],
                post=dict(exposure=1.05, vignette=0.5, grain=0.022, bloom=0.4))


def s_doctors(t, x, gt):
    return shot_board_lines(t, x, gt, ['p_doctor', 'n_cure'], dist_=0.95 if t < x.T[1] - 0.15 else 0.55)


def s_stage(t, x, gt):
    GLOBAL['gt'] = gt
    items = city_items()
    if t < x.T[1] - 0.15:
        k = eio(t / x.T[1])
        eye = SQ + lerp((4.0, -9.0, 1.5), (2.5, -7.5, 1.6), k)
        tgt = SQ + np.array([0.0, -2.0, 1.3])
    else:
        k = eio((t - x.T[1]) / (x.dur - x.T[1]))
        eye = ST + lerp((5.0, -17.0, 2.4), (3.0, -13.0, 2.6), k)
        tgt = ST + np.array([0.0, 0.0, 2.4])
    c = cam(eye, tgt, 40, t, 0.004)
    c['far'], c['near'] = 3000, 0.1
    items += crowd(SQ + np.array([0, -1.0, 0]), 120, 15.0, gt, 5, avoid=SQ + np.array([-8.0, -4.0, 0]), speed=1.15)
    beat = abs(math.sin(math.pi * 2.5 * gt))
    for k in range(3):
        p = ST + np.array([-2.6 + 2.6 * k, 0.6, 1.2 + 0.03 * beat])
        items.append((f'mus{k}', T(p) @ R3(euler(0.04 * math.sin(gt * 5 + k), 0, 0.15 * math.sin(gt * 1.3 + k))), dict(spec=0.2)))
    return dict(items=items + [sky('sky_day')], cam=c, lights=[dict(SUN)], env=DAY_ENV, adds=[],
                post=dict(dof=2.5, focus=dist(c, tgt), exposure=1.05, vignette=0.5, grain=0.022, bloom=0.4))


FALLERS = {2: 0.0, 7: 0.9, 11: 1.7, 4: 3.0, 15: 3.6}


def s_collapse(t, x, gt):
    GLOBAL['gt'] = gt
    t0 = x.T[1] + 0.3
    k = eio(t / x.dur)
    eye = SQ + lerp((-5.0, -15.0, 1.1), (-6.0, -19.0, 4.5), k)
    tgt = SQ + lerp((0.0, -4.0, 0.8), (0.0, -2.0, 0.4), k)
    c = cam(eye, tgt, 42, t, 0.006)
    c['far'], c['near'] = 3000, 0.1

    def falls(i):
        if i in FALLERS:
            return ease((t - t0 - FALLERS[i]) / 0.55)
        return 0.0
    items = city_items(True, 0.6) + crowd(SQ + np.array([0, -4.0, 0]), 90, 12.0, gt, 11, avoid=SQ + np.array([-8.0, -4.0, 0]), falls=falls)
    items.append(dancer('woman', SQ + np.array([-3.2, -10.5, 0.0]), gt, 3, 1.0, ease((t - t0 - 0.1) / 0.6)))     # one falls right in front of us
    lights, _ = torch_light(0.7)
    lights.append(dict(type='dir', dir=(0.2, -1.0, -0.25), col=(1.0, 0.55, 0.3), energy=1.0, spec=0.4))
    return dict(items=items + [sky('sky_dusk')], cam=c, lights=lights, env=DUSK_ENV, adds=torch_adds(c, 0.6),
                post=dict(dof=2.5, focus=dist(c, tgt), exposure=1.1, vignette=0.6, grain=0.026, bloom=0.5))


def s_theory(t, x, gt):
    return shot_board_lines(t, x, gt, ['n_curse', 'n_bread'], dist_=0.55)


TRUTH_LIFT = {'p_vitus': -0.06}         # aim lower so the Saint Vitus card's title sits above the caption


def s_truth(t, x, gt):
    """shot_board_lines, with the camera aimed lower on the cards in TRUTH_LIFT."""
    names, dist_, move = ['p_famine', 'p_famine', 'p_vitus'], 1.15, 0.45
    pt = lambda n: board_point(n) + np.array([0.0, 0.0, TRUTH_LIFT.get(n, 0.0)])
    i = 0
    for k in range(1, len(names)):
        if t >= x.T[min(k, len(x.T) - 1)] - 0.15:
            i = k
    t0 = (x.T[min(i, len(x.T) - 1)] - 0.15) if i > 0 else 0.0
    f = eio((t - t0) / move) if i > 0 else 1.0
    tgt = pt(names[max(i - 1, 0)]) + (pt(names[i]) - pt(names[max(i - 1, 0)])) * f
    hold = (t - t0) / max(x.dur, 0.1)
    eye = tgt + np.array([-0.06 + 0.12 * hold, -dist_ + 0.12 * hold, 0.04])
    c = cam(eye, tgt, 32, t, 0.0025)
    return room_frame(t, gt, c, [(0, dict(head=(0, 14, 0)))], dict(dof=5, focus=dist(c, tgt), exposure=1.15))


SH_DANCERS = [(-3.0, 18.0), (-1.0, 16.5), (1.2, 17.5), (3.0, 16.0), (-2.0, 14.5), (0.4, 14.0), (2.2, 13.6), (-0.6, 19.4)]


def s_shrine(t, x, gt):
    GLOBAL['gt'] = gt
    t_stop = x.T[2] + 0.15
    energy = 1.0 - ease((t - t_stop) / 0.25)
    k = eio(t / x.dur)
    gz = lambda xx, yy: 0.10 * max(yy + 10.0, 0.0) + 1.2 * float(np.asarray(KSH_noise(xx, yy)))
    eye = SH + np.array([lerp(4.0, 2.5, k), lerp(-6.0, 1.0, k), gz(3, -4) + 1.7])
    tgt = SH + np.array([0.0, 22.0, gz(0, 22) + 1.6])
    c = cam(eye, tgt, 40, t, 0.004)
    c['far'], c['near'] = 2000, 0.1
    items = [(nm, np.eye(4), dict(spec=0.15)) for nm in ('s_ground', 's_chapel', 's_door', 's_rocks', 's_trees')]
    items += [('s_candles', np.eye(4), dict(emit=(1.6, 1.4, 1.0))), sky('s_sky')]
    for i, (dx, dy) in enumerate(SH_DANCERS):
        p = SH + np.array([dx, dy, gz(dx, dy)])
        items.append(dancer(str(i % 8), p, gt + i * 0.37, i, energy * 0.8))
    cz = gz(0, 30)
    lights = [dict(type='dir', dir=(-0.3, -1.0, -0.25), col=(1.0, 0.6, 0.35), energy=1.1, spec=0.4),
              dict(type='point', pos=tuple(SH + [0, 25.0, cz + 0.6]), col=(1.0, 0.75, 0.4), energy=6.0, range=10)]
    adds = [('quad', billboard(SH + np.array([-1.6 + 0.35 * kk + (1.4 if kk > 3 else 0), 25.55, cz + 0.33]), c['eye'], 0.25),
             dict(amode=1, col=(1.0, 0.75, 0.4), int=1.0)) for kk in range(8)]
    return dict(items=items, cam=c, lights=lights, env=DUSK_ENV, adds=adds, post=dict(exposure=1.1, vignette=0.55, grain=0.024, bloom=0.5))


def KSH_noise(xx, yy):
    import kit_sets as KS
    return KS.noise2(np.array(float(xx)), np.array(float(yy)), 4)


# ------------------------------------------------------------------ the ending: he starts to dance
ARM_UP = {'R': {'w': (-0.26, -0.05, 0.78), 'f': (0, 0, 1), 'p': (-1, 0, 0), 'g': 'open'},
          'L': {'w': (0.26, -0.05, 0.78), 'f': (0, 0, 1), 'p': (1, 0, 0), 'g': 'open'}}


def blend_arm(a, b, s):
    return {'w': tuple(np.add(np.multiply(a['w'], 1 - s), np.multiply(b['w'], s))), 'f': b['f'] if s > 0.5 else a['f'],
            'p': b['p'] if s > 0.5 else a['p'], 'g': 'open'}


def s_end(t, x, gt):
    GLOBAL['gt'] = gt
    t_d = x.E[2] + 0.25
    keys = [(0, {}), (x.T[0] + 0.1, dict(G['small_shrug'], head=(0, 0, 5), dur=0.4)),
            (x.T[1] + 0.05, dict(G['explain_R'], head=(2, -4, 0), dur=0.45)), (x.T[2] + 0.05, dict(G['shrug'], dur=0.4))]
    k = eio(t / x.dur)
    out = eio((t - t_d - 0.8) / 2.6)
    eye = lerp(lerp((0.10, -1.85, 1.50), (0.06, -1.60, 1.52), k), (0.25, -2.6, 1.35), out)
    tgt = np.array([0.0, 0.0, 1.35])
    c = cam(eye, tgt, 36 + 6 * out, t, 0.004)
    td = t - t_d
    if td <= 0:
        return room_frame(t, gt, c, keys, dict(dof=6, focus=dist(c, HEADC)))
    en = ease(td / 1.6)
    f = 1.7
    s = 0.5 + 0.5 * math.sin(2 * math.pi * f * td)
    s2 = 0.5 + 0.5 * math.sin(2 * math.pi * f * td + 2.0)
    tap = 0.05 * abs(math.sin(2 * math.pi * 2.0 * td)) * min(1.0, td / 0.4)
    yaw = 30 * en * math.sin(2 * math.pi * 0.5 * td) + (110.0 * max(0.0, td - 1.4) if td > 1.4 else 0.0)
    pose = dict(root=(0.05 * en * math.sin(2 * math.pi * 0.85 * td), 0.0, tap + 0.06 * en * abs(math.sin(2 * math.pi * f * td)), yaw),
                lean=(10 * en * math.sin(2 * math.pi * f * td), 12 * en * math.sin(math.pi * f * td)),
                head=(12 * en * math.sin(2 * math.pi * f * td + 1), 20 * en * math.sin(math.pi * f * td), 15 * en * math.sin(math.pi * f * td + 0.5)),
                R=blend_arm(man.REST['R'], ARM_UP['R'], s * en), L=blend_arm(man.REST['L'], ARM_UP['L'], s2 * en))
    fr = room_frame(t, gt, c, keys, dict(dof=6 * (1 - out) + 2, focus=dist(c, HEADC)), man_on=False, swing=0.5 * en)
    fr['items'] += man.items(pose)
    if td > 0.6:
        fr['no_caption'] = True
    return fr


SCENES = {
    'hook': dict(fn=s_hook, cap_y=1380), 'street': dict(fn=s_street, cap_y=1420), 'square': dict(fn=s_square, cap_y=1420),
    'doctors': dict(fn=s_doctors, cap_y=1500), 'stage': dict(fn=s_stage, cap_y=1420), 'collapse': dict(fn=s_collapse, cap_y=1420),
    'theory': dict(fn=s_theory, cap_y=1500), 'truth': dict(fn=s_truth, cap_y=1520), 'shrine': dict(fn=s_shrine, cap_y=1420),
    'end': dict(fn=s_end, cap_y=1420),
}
