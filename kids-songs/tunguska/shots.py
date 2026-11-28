"""The shots of Tunguska. Each scene function gets (t, x, gt) and returns a frame description:
dict(items, cam, lights, env, adds, post). t: seconds into the scene; x.T / x.E: line starts / ends in the scene."""
import paths  # noqa: F401  (../conspiracy-kit and the sibling props on sys.path)
import math
import os
import numpy as np
from glr import T, R3, S, euler
from kit_shots import *          # noqa: F401,F403
import kit_shots as KSH
from poses import G
import man
import layout as L
from build_sets import taiga_z, flat_z, TREE_SEEDS

bind(L)
GLOBAL = KSH.GLOBAL
TA, FL, IR = L.TAIGA, L.FLAT, L.IRELAND
BL = TA + L.BLAST


def tp(x, y, dz=0.0):
    return TA + np.array([x, y, float(taiga_z(np.array(x), np.array(y))) + dz])


def fp(x, y, dz=0.0):
    return FL + np.array([x, y, float(flat_z(np.array(x), np.array(y))) + dz])


DAY_ENV = dict(amb_top=(0.12, 0.15, 0.22), amb_bot=(0.05, 0.05, 0.045), fog_col=(0.55, 0.58, 0.64), fog_d=0.00022, fog_h=150.0)
SUN = np.array([-0.85, 0.35, -0.30])


def day_lights(focus, energy=1.0, extra=()):
    pos = np.asarray(focus, float) - SUN / np.linalg.norm(SUN) * 300.0
    return [dict(type='spot', pos=tuple(pos), dir=tuple(SUN), col=(1.0, 0.86, 0.66), energy=1.3 * 300.0 ** 2 * energy, outer=12, inner=9,
                 range=900, shadow=True, soft=1.5, sh_fov=26, sh_near=200, sh_far=420, spec=0.4),
            dict(type='dir', dir=tuple(SUN), col=(1.0, 0.86, 0.66), energy=0.55 * energy, spec=0.3),
            dict(type='dir', dir=(0.3, -0.2, -0.9), col=(0.45, 0.55, 0.75), energy=0.22, spec=0.0)] + list(extra)


def taiga_items(rock=None):
    its = [('t_ground', np.eye(4), dict(spec=0.05)), ('t_forest', np.eye(4), {}), ('t_sky', np.eye(4), dict(cast=False, mode=5, temit=1.0))]
    if rock is not None:
        its.append(('t_rock', rock, dict(emit=(2.0, 1.0, 0.4))))
    return its


# ------------------------------------------------------------------ the trees that fall
_FALL = None


def fallers():
    """The near trees, one by one: base, yaw, scale, which shape, and how far each falls."""
    global _FALL
    if _FALL is None:
        g = np.random.default_rng(14)
        rows = []
        for k in range(260):
            x = g.uniform(-150, 150); y = g.uniform(18, 520)
            rows.append((x, y, float(taiga_z(np.array(x), np.array(y))) - 0.4, g.uniform(0, 6.3), g.uniform(0.75, 1.25), k % 6,
                         g.uniform(70, 88), g.uniform(-0.15, 0.15)))
        _FALL = rows
    return _FALL


def faller_mesh(t_wave, v=420.0):
    """All the near trees as one dynamic mesh, each tipping away from the blast when the wave reaches it."""
    parts = GLOBAL['parts']
    P_all, N_all, C_all = [], [], []
    for (x, y, z, yaw, s, kind, ang_max, jit) in fallers():
        d = parts[f'tv{kind}']
        base = TA + np.array([x, y, z])
        away = base[:2] - BL[:2]; dist_ = float(np.linalg.norm(away)); away /= dist_
        arrive = (dist_ - (BL[1] - TA[1] - 540)) / v
        u = ease((t_wave - arrive) / 0.45) if t_wave > arrive else 0.0
        bounce = 0.06 * math.sin(max(0.0, t_wave - arrive - 0.45) * 14) * math.exp(-max(0.0, t_wave - arrive - 0.45) * 5) if u >= 1 else 0.0
        ang = math.radians(ang_max) * (u - bounce)
        axis = np.array([-away[1], away[0], 0.0])
        K_ = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]])
        Rf = np.eye(3) + math.sin(ang) * K_ + (1 - math.cos(ang)) * K_ @ K_
        Rr = Rf @ euler(0, 0, yaw)
        P_all.append(d['pos'] @ (Rr * s).T + base)
        N_all.append(d['nrm'] @ Rr.T)
        C_all.append(d['col'])
    P = np.concatenate(P_all).astype(np.float32)
    GLOBAL['R'].set_dynamic('fallers', dict(pos=P, nrm=np.concatenate(N_all).astype(np.float32), uv=np.zeros((len(P), 2), np.float32),
                                            col=np.concatenate(C_all).astype(np.float32)))
    return [('fallers', np.eye(4), {})]


def s_hook(t, x, gt):
    return shot_hook(t, x, gt)


FB0 = TA + np.array([900.0, 1800.0, 900.0])
FB1 = BL + np.array([0.0, 0.0, 220.0])


def fireball_adds(c, u, size=60.0, trail=10):
    adds = []
    for j in range(trail):
        uj = max(0.0, u - 0.018 * j)
        p = FB0 + (FB1 - FB0) * uj
        adds.append(('quad', billboard(p, c['eye'], size * (1.0 - 0.07 * j)), dict(amode=1, col=(1.0, 0.85 - 0.03 * j, 0.6 - 0.04 * j),
                                                                                  int=2.4 * (1 - j / trail))))
    return adds


def s_sky(t, x, gt):
    u = min(1.0, max(0.0, (t - x.T[1] + 0.4) / (x.dur - x.T[1] + 0.6)))
    eye = tp(4.0, -40.0, 1.7)
    look = lerp(TA + np.array([60.0, 700.0, 90.0]), TA + np.array([250.0, 1400.0, 380.0]), ease((t - x.T[1] + 0.3) / 1.2))
    c = cam(eye, look, 50, t, 0.004)
    c['far'] = 6000
    p = FB0 + (FB1 - FB0) * u
    glow = 1.0 if u > 0 else 0.0
    extra = [dict(type='dir', dir=tuple((np.asarray(eye) - p) / np.linalg.norm(np.asarray(eye) - p)), col=(1.0, 0.8, 0.55), energy=1.2 * glow, spec=0.4)]
    return dict(items=taiga_items() + faller_mesh(0.0), cam=c, lights=day_lights(tp(0, 0), 1.0, extra), env=DAY_ENV,
                adds=fireball_adds(c, u) if u > 0 else [], post=dict(exposure=1.0 + 0.3 * glow, vignette=0.5, grain=0.022, bloom=0.7, bloom_t=0.9))


_DUSTW = None


def s_blast(t, x, gt):
    t_flash = x.T[0] + 0.05
    t_wave = t - t_flash
    fl = math.exp(-max(0.0, t_wave) / 0.22) if t_wave > 0 else 0.0
    eye = tp(10.0, -6.0, 9.0)
    c = cam(eye, tp(-4.0, 220.0, 25.0), 46, t, 0.004)
    hit = ease((t_wave - 1.3) / 0.15) * math.exp(-max(0.0, t_wave - 1.3) / 0.8) if t_wave > 1.3 else 0.0
    c['eye'] = tuple(np.asarray(c['eye']) + jolt(t, 0.25 * hit))
    c['far'] = 6000
    items = taiga_items() + faller_mesh(max(0.0, t_wave))
    adds = [('quad', billboard(BL + np.array([0, 0, 300.0]), c['eye'], 2600.0 * (0.3 + fl)), dict(amode=1, col=(1.0, 0.9, 0.7), int=4.0 * fl))]
    global _DUSTW
    if t_wave > 0:
        if _DUSTW is None:
            g = np.random.default_rng(4)
            _DUSTW = dict(x=g.uniform(-180, 180, 300), dy=g.uniform(-30, 30, 300), z=g.uniform(0, 25, 300), s=g.uniform(2, 6, 300))
        front = (BL[1] - TA[1] - 540) - 420.0 * t_wave
        ys = np.clip(front + _DUSTW['dy'] + 40, -20, 900)
        P = TA + np.stack([_DUSTW['x'], ys, _DUSTW['z'] + taiga_z(_DUSTW['x'], ys)], 1)
        KSH.motes('dustw', P, c['eye'], _DUSTW['s'], np.full(300, 0.7) * (ys > 0))
        adds.append(('dustw', np.eye(4), dict(amode=2, col=(0.75, 0.68, 0.55), int=0.8)))
    env = dict(DAY_ENV); env['fog_d'] = DAY_ENV['fog_d'] * (1 + 6 * ease(t_wave / 1.5)) if t_wave > 0 else DAY_ENV['fog_d']
    env['fog_col'] = (0.55, 0.52, 0.48)
    extra = [dict(type='dir', dir=(0.0, -0.85, -0.5), col=(1.0, 0.9, 0.75), energy=6.0 * fl, spec=0.5)]
    return dict(items=items, cam=c, lights=day_lights(tp(0, 150), 1.0, extra), env=env, adds=adds,
                post=dict(exposure=1.0 + 1.2 * fl, vignette=0.5, grain=0.024, bloom=0.6, bloom_t=0.9))


FLAT_ENV = dict(amb_top=(0.10, 0.12, 0.16), amb_bot=(0.04, 0.04, 0.035), fog_col=(0.55, 0.58, 0.64), fog_d=0.00006, fog_h=300.0)


def flat_items(kulik=None):
    its = [('f_ground', np.eye(4), dict(spec=0.05)), ('f_trunks', np.eye(4), dict(spec=0.05)), ('f_snags', np.eye(4), {}),
           ('f_alive', np.eye(4), {}), ('f_sky', np.eye(4), dict(cast=False, mode=5, temit=1.0))]
    if kulik is not None:
        its.append(('f_kulik', kulik, dict(spec=0.1)))
    return its


def flat_lights(focus, sh=26.0):
    pos = np.asarray(focus, float) - SUN / np.linalg.norm(SUN) * 500.0
    return [dict(type='spot', pos=tuple(pos), dir=tuple(SUN), col=(1.0, 0.92, 0.8), energy=1.1 * 500.0 ** 2, outer=sh / 2, inner=sh / 2 - 2,
                 range=2000, shadow=True, soft=1.5, sh_fov=sh + 4, sh_near=300, sh_far=800, spec=0.3),
            dict(type='dir', dir=tuple(SUN), col=(1.0, 0.92, 0.8), energy=0.7, spec=0.2),
            dict(type='dir', dir=(0.3, -0.2, -0.9), col=(0.45, 0.55, 0.75), energy=0.25, spec=0.0)]


def s_aerial(t, x, gt):
    a = math.radians(-20 + 25 * eio(t / x.dur))
    h = 620 - 120 * eio(t / x.dur)
    eye = FL + np.array([260 * math.sin(a), -260 * math.cos(a), h])
    c = cam(eye, FL + np.array([0.0, 60.0, 0.0]), 44, t, 0.5)
    c['far'] = 8000
    return dict(items=flat_items(), cam=c, lights=flat_lights(FL, 120.0), env=FLAT_ENV, adds=[],
                post=dict(exposure=1.1, vignette=0.5, grain=0.022, bloom=0.35))


def s_glow(t, x, gt):
    top = float(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'build', 'ireland_top.txt')).read())
    k = eio(t / x.dur)
    eye = IR + np.array([0.25, -3.0, top + 1.75]) + lerp((0, 0, 0), (0.05, 0.8, -0.05), k)
    tgt = IR + np.array([0.6, 20.0, top + 3.0])
    c = cam(eye, tgt, 44, t, 0.003)
    c['far'] = 6000
    items = [('i_ground', np.eye(4), dict(spec=0.05)), ('i_obs', np.eye(4), dict(spec=0.3)), ('i_dome', np.eye(4), dict(spec=0.8, shin=40)),
             ('i_slit', np.eye(4), {}), ('i_person', np.eye(4), dict(spec=0.1)), ('i_paper', np.eye(4), dict(spec=0.2)),
             ('i_sky', np.eye(4), dict(cast=False, mode=5, temit=1.0)), ('i_stars', np.eye(4), dict(cast=False, mode=5, temit=1.0))]
    lights = [dict(type='dir', dir=(0.0, -0.9, -0.3), col=(1.0, 0.6, 0.45), energy=0.55, spec=0.3),
              dict(type='point', pos=tuple(IR + np.array([0.3, 2.0, top + 2.5])), col=(1.0, 0.65, 0.5), energy=1.4, range=6.0, spec=0.2)]
    env = dict(amb_top=(0.05, 0.04, 0.07), amb_bot=(0.01, 0.01, 0.015), fog_col=(0.10, 0.06, 0.08), fog_d=0.0005, fog_h=60.0)
    return dict(items=items, cam=c, lights=lights, env=env, adds=[],
                post=dict(exposure=1.05, vignette=0.6, grain=0.026, bloom=0.5, dof=1.5, focus=dist(c, IR + np.array([0, 0, top + 1.3]))))


def s_kulik(t, x, gt):
    k = eio(t / x.dur)
    rise = ease((t - x.T[1] + 0.3) / 2.2)
    kp = fp(-160.0, -40.0)
    KM = T(kp) @ R3(euler(0, 0, math.radians(-75)))
    eye = lerp(fp(-150.0, -62.0, 2.0), FL + np.array([-420.0, -380.0, 420.0]), rise)
    tgt = lerp(kp + np.array([-20.0, 10.0, 1.0]), FL + np.array([0.0, 0.0, 0.0]), ease((t - x.T[1] + 0.2) / 1.6))
    if t > x.T[2] - 0.15:
        u = ease((t - x.T[2] + 0.15) / 1.0)
        eye = lerp(eye, FL + np.array([-90.0, -110.0, 55.0]), u)
        tgt = lerp(tgt, fp(0.0, 0.0, 4.0), u)
    c = cam(eye, tgt, 44, t, 0.01)
    c['far'] = 8000
    return dict(items=flat_items(KM), cam=c, lights=flat_lights(lerp(kp, FL, rise), 30.0 + 90 * rise), env=FLAT_ENV, adds=[],
                post=dict(exposure=1.1, vignette=0.5, grain=0.022, bloom=0.35))


def s_theory(t, x, gt):
    return shot_board_lines(t, x, gt, ['n_alien', 'n_hole', 'n_anti'], dist_=0.55)


def s_truth(t, x, gt):
    t_burst = x.T[1] + 0.2
    u = min(1.0, max(0.0, t / t_burst))
    R0, R1 = BL + np.array([700.0, -300.0, 1400.0]), BL + np.array([0.0, 0.0, 480.0])
    rp = R0 + (R1 - R0) * u
    eye = TA + np.array([1500.0, 900.0, 260.0])
    c = cam(eye, BL + np.array([150.0, 0.0, 260.0]), 46, t, 0.6)
    c['far'] = 8000
    tb = t - t_burst
    adds = []
    rock = None
    if tb < 0:
        rock = T(rp) @ S(9.0)
        for j in range(10):
            pj = R0 + (R1 - R0) * max(0.0, u - 0.03 * j)
            adds.append(('quad', billboard(pj, c['eye'], 70.0 * (1 - 0.08 * j)), dict(amode=1, col=(1.0, 0.75, 0.45), int=1.8 * (1 - j / 10))))
    else:
        fl = math.exp(-tb / 0.5)
        adds.append(('quad', billboard(R1, c['eye'], 1800.0 * (0.3 + fl)), dict(amode=1, col=(1.0, 0.9, 0.7), int=3.0 * fl)))
        n = 220
        g = np.random.default_rng(3)
        dirs = g.normal(size=(n, 3)); dirs /= np.linalg.norm(dirs, axis=1, keepdims=True)
        rad = 650.0 * (1 - math.exp(-tb / 0.9))
        P = R1 + dirs * rad
        keep = P[:, 2] > BL[2] + 5
        KSH.motes('shock', P[keep], c['eye'], np.full(keep.sum(), 14.0), np.full(keep.sum(), 0.8 * math.exp(-tb / 1.6)))
        adds.append(('shock', np.eye(4), dict(amode=2, col=(1.0, 0.85, 0.6), int=1.0)))
        ang = np.linspace(0, 2 * math.pi, 160, endpoint=False)
        rr = max(0.0, rad ** 2 - 470.0 ** 2) ** 0.5
        if rr > 0:
            P2 = BL + np.stack([rr * np.cos(ang), rr * np.sin(ang), np.full(160, 20.0)], 1)
            KSH.motes('ring', P2, c['eye'], np.full(160, 22.0), np.full(160, 0.9))
            adds.append(('ring', np.eye(4), dict(amode=2, col=(0.8, 0.7, 0.55), int=1.0)))
    return dict(items=taiga_items(rock), cam=c, lights=day_lights(BL, 1.0), env=DAY_ENV, adds=adds,
                post=dict(exposure=1.05, vignette=0.5, grain=0.022, bloom=0.6, bloom_t=0.9))


def s_chel(t, x, gt):
    return shot_board(t, x, gt, 'p_chel', (0.25, -1.6, 0.06), (0.04, -0.9, 0.02), aim0=(0.1, 0, -0.02))


def s_end(t, x, gt):
    t_glow = x.E[2] + 0.25
    g_ = ease((t - t_glow) / 1.1)
    keys = [(0, {}), (x.T[0] + 0.1, dict(G['explain_R'], head=(2, -4, 0), dur=0.45)),
            (x.T[2] + 0.05, dict(G['finger_up_R'], head=(0, 3, -3), dur=0.4)),
            (t_glow + 0.2, dict(R=man.REST['R'], L=man.REST['L'], head=(-6, -45, 0), dur=0.5))]
    k = eio(t / x.dur)
    c = cam(lerp((0.10, -1.85, 1.50), (0.06, -1.55, 1.52), k), (0, 0, 1.47), 36, t)
    c['eye'] = tuple(np.asarray(c['eye']) + jolt(t, 0.015 * g_ * (0.5 + 0.5 * math.sin(gt * 3))))
    fr = room_frame(t, gt, c, keys, dict(dof=6, focus=dist(c, HEADC), exposure=1.0 + 3.5 * g_ ** 2, bloom=0.4 + 0.8 * g_),
                    swing=0.8 * g_, sag=0.025 + 0.04 * g_)
    if g_ > 0:
        src = np.array([-2.4, -1.2, 1.9])
        fr['lights'].append(dict(type='spot', pos=tuple(src), dir=(1.0, 0.9, -0.15), col=(1.0, 0.92, 0.78), energy=40.0 * g_ ** 2,
                                 outer=70, inner=40, range=12, spec=0.5))
        fr['adds'].append(('quad', billboard(src, c['eye'], 2.0 + 6.0 * g_), dict(amode=1, col=(1.0, 0.95, 0.85), int=2.5 * g_)))
    return fr


SCENES = {
    'hook': dict(fn=s_hook, cap_y=1380), 'sky': dict(fn=s_sky, cap_y=1420), 'blast': dict(fn=s_blast, cap_y=1420),
    'aerial': dict(fn=s_aerial, cap_y=1420), 'glow': dict(fn=s_glow, cap_y=1420), 'kulik': dict(fn=s_kulik, cap_y=1420),
    'theory': dict(fn=s_theory, cap_y=1500), 'truth': dict(fn=s_truth, cap_y=1420), 'chel': dict(fn=s_chel, cap_y=1500),
    'end': dict(fn=s_end, cap_y=1420),
}
