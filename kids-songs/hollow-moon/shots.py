"""The shots of The Moon Rang Like a Bell. Each scene function gets (t, x, gt) and returns a frame description:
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
from build_sets import lunar_z

bind(L)
GLOBAL = KSH.GLOBAL
MO, SP = L.MOON, L.SPACE


def mp(x, y, dz=0.0):
    return MO + np.array([x, y, float(lunar_z(np.array(x), np.array(y))) + dz])


SUN_DIR = np.array([0.75, 0.35, -0.42])
MOON_PARTS = [('mo_ground', dict(spec=0.05)), ('lm_body', dict(spec=1.6, shin=40)), ('lm_panels', {}), ('lm_legs', dict(spec=0.8, shin=40)),
              ('lm_ladder', dict(spec=0.5)), ('se_body', dict(spec=0.8, shin=30)), ('se_skirt', dict(spec=1.2, shin=40)),
              ('se_station', dict(spec=0.6)), ('se_cable', {})]
MOON_ENV = dict(amb_top=(0.004, 0.004, 0.006), amb_bot=(0.006, 0.006, 0.006), fog_col=(0, 0, 0), fog_d=0.0, bg=(0, 0, 0))


def moon_items(asc=None):
    its = [(n, np.eye(4), dict(m)) for n, m in MOON_PARTS]
    its += [('mo_sky', np.eye(4), dict(cast=False, mode=5, temit=1.0)), ('mo_stars', np.eye(4), dict(cast=False, mode=5, temit=1.0)),
            ('mo_earth', np.eye(4), dict(spec=0.6, shin=30, cast=False))]
    if asc is not None:
        its += [('asc_body', asc, dict(spec=0.9, shin=40)), ('asc_win', asc, dict(spec=1.5)), ('asc_dish', asc, dict(spec=0.8))]
    return its


def sun_lights(focus, energy=1.0, sh_fov=30.0, extra=()):
    pos = np.asarray(focus, float) - SUN_DIR / np.linalg.norm(SUN_DIR) * 120.0
    return [dict(type='spot', pos=tuple(pos), dir=tuple(SUN_DIR), col=(1.0, 0.97, 0.92), energy=1.5 * 120.0 ** 2 * energy, outer=sh_fov / 2,
                 inner=sh_fov / 2 - 3, range=600, shadow=True, soft=1.2, sh_fov=sh_fov + 4, sh_near=60, sh_far=200, spec=1.0),
            dict(type='dir', dir=tuple(SUN_DIR), col=(1.0, 0.97, 0.92), energy=0.55 * energy, spec=0.6),
            dict(type='dir', dir=(-0.3, -0.6, 0.7), col=(0.25, 0.32, 0.5), energy=0.05, spec=0.0)] + list(extra)


def moon_frame(c, items, focus, post=None, adds=(), sh_fov=30.0, extra=()):
    p = dict(exposure=1.0, vignette=0.55, grain=0.022, bloom=0.5, bloom_t=0.9)
    p.update(post or {})
    c.setdefault('far', 4000)
    return dict(items=items, cam=c, lights=sun_lights(focus, 1.0, sh_fov, extra), env=MOON_ENV, adds=list(adds), post=p)


def s_hook(t, x, gt):
    return shot_hook(t, x, gt)


def s_lm(t, x, gt):
    t_b = x.T[1] - 0.12
    if t < t_b:
        u = ease(t / 2.4)
        z = 2.55 + 9.0 * u ** 2
        A = T(MO + np.array([0.0, 0.0, z])) @ R3(euler(0, math.radians(4 * u), 0))
        k = eio(t / t_b)
        eye = mp(7.5, -12.5, 1.3)
        c = cam(eye, MO + np.array([0.0, 0.0, 2.4 + z * 0.5]), 44, t, 0.004)
        plume = MO + np.array([0.0, 0.0, z - 0.25])
        adds = [('quad', billboard(plume, c['eye'], 3.0), dict(amode=1, col=(1.0, 0.85, 0.6), int=1.6 * (1 - 0.6 * u))),
                ('quad', billboard(MO + np.array([0, 0, 2.6]), c['eye'], 5.0), dict(amode=1, col=(1.0, 0.8, 0.5), int=0.8 * (1 - u)))]
        return moon_frame(c, moon_items(A), MO.copy(), dict(dof=1.0, focus=dist(c, MO + [0, 0, 3])), adds)
    tb = t - t_b
    eye = mp(3.0, -24.0, 2.0)
    tgt = MO + np.array([-20.0, 600.0, 120.0 - 40 * ease(tb / 2.5)])
    c = cam(eye, tgt, 36, t, 0.003)
    u = min(1.0, tb / 2.6)
    p0 = MO + np.array([150.0, 300.0, 380.0]); p1 = MO + np.array([L.IMPACT[0], L.IMPACT[1], 15.0])
    adds = []
    for j in range(8):
        uj = max(0.0, u - 0.025 * j)
        pp = p0 + (p1 - p0) * uj
        adds.append(('quad', billboard(pp, c['eye'], 9.0 - 0.8 * j), dict(amode=1, col=(1.0, 0.92, 0.75), int=1.5 * (1 - j / 8))))
    return moon_frame(c, moon_items(), MO.copy(), dict(exposure=1.0), adds, sh_fov=50)


IMP = MO + np.array([L.IMPACT[0], L.IMPACT[1], 12.0])
_DUST = None


def impact_adds(c, tt):
    """The flash and the dust plume on the horizon, tt seconds after the hit."""
    global _DUST
    if _DUST is None:
        g = np.random.default_rng(3)
        _DUST = dict(d=g.normal(0, 1, (220, 3)) * [1, 1, 0.3] + [0, 0, 1.2], s=g.uniform(4, 11, 220), b=g.uniform(0.4, 1.0, 220))
    if tt < 0:
        return []
    fl = math.exp(-tt / 0.25)
    grow = 1 - math.exp(-tt / 0.8)
    P = IMP + _DUST['d'] * np.array([60, 60, 60]) * grow
    P[:, 2] = np.maximum(P[:, 2], IMP[2] - 10)
    KSH.motes('imp_dust', P, c['eye'], _DUST['s'] * (0.6 + grow), _DUST['b'] * (0.25 + 0.75 * fl) * (0.3 + 0.7 * math.exp(-tt / 3)))
    return [('quad', billboard(IMP, c['eye'], 160.0 * (0.4 + fl)), dict(amode=1, col=(1.0, 0.9, 0.7), int=3.0 * fl)),
            ('imp_dust', np.eye(4), dict(amode=2, col=(0.55, 0.53, 0.5), int=0.9))]


def s_crash(t, x, gt):
    sx, sy = L.SEISMO
    seis = mp(sx, sy, 0.25)
    k = eio(t / x.dur)
    eye = seis + lerp((-0.2, -2.1, 0.75), (-0.1, -1.7, 0.6), k)
    tgt = lerp(seis, MO + np.array([L.IMPACT[0] * 0.3, 300.0, 30.0]), 0.012)
    c = cam(eye, tgt, 40, t, 0.002)
    c['eye'] = tuple(np.asarray(c['eye']) + jolt(t, 0.01 * max(0.0, 1 - abs(t - 0.9) / 0.5)))
    return moon_frame(c, moon_items(), seis, dict(dof=1.6, focus=dist(c, seis)), impact_adds(c, t - 0.25), sh_fov=20)


def s_seis(t, x, gt):
    def uvx(tt):
        return ((5.0 / 6.0) * eio(tt / x.dur), 0.0, 1.0 / 6.0, 1.0)
    return shot_crt(t, x, gt, 1.30, 0.80, uvx=uvx)


def s_theory(t, x, gt):
    return shot_board(t, x, gt, 'p_clip', (-0.25, -1.6, 0.0), (-0.03, -0.9, -0.02))


SPACE_ENV = dict(amb_top=(0.01, 0.01, 0.014), amb_bot=(0.004, 0.004, 0.006), fog_col=(0, 0, 0), fog_d=0.0, bg=(0, 0, 0))


def space_items(which='cut', core=1.0, grid=6.0, hatch=None):
    its = [('sp_stars', np.eye(4), dict(cast=False, mode=5, temit=1.0)), ('sp_earth', np.eye(4), dict(spec=0.5, cast=False))]
    if which == 'cut':
        its += [('sp_cut', np.eye(4), dict(spec=0.05)), ('sp_walls', np.eye(4), dict(spec=0.1)),
                ('sp_inner', np.eye(4), dict(mode=4, seed=grid, spec=0.0)), ('sp_struts', np.eye(4), dict(spec=0.6)),
                ('sp_pods', np.eye(4), dict(emit=(0.05 * core, 0.6 * core, 0.8 * core))),
                ('sp_core', np.eye(4), dict(emit=(1.2 * core, 2.6 * core, 3.2 * core), cast=False))]
    elif which == 'half':
        its += [('sp_half', np.eye(4), dict(spec=0.05))] + [(f'sp_layer{k}', np.eye(4), dict(spec=0.1)) for k in range(3)]
        its.append(('sp_layer3', np.eye(4), dict(emit=(1.4 * core, 1.0 * core, 0.25 * core))))
    else:
        its.append(('sp_whole', np.eye(4), dict(spec=0.05)))
    if hatch is not None:
        its.append(('sp_hatch', hatch[0], dict(emit=hatch[1], cast=False)))
    return its


def space_lights(core=0.0, ctr=SP):
    out = [dict(type='dir', dir=(0.85, 0.25, -0.35), col=(1.0, 0.97, 0.92), energy=2.2, spec=0.4),
           dict(type='dir', dir=(-0.4, 0.5, 0.3), col=(0.2, 0.25, 0.4), energy=0.08, spec=0.0)]
    if core > 0:
        out.append(dict(type='point', pos=tuple(ctr), col=(0.4, 0.85, 1.0), energy=3.0 * core, range=4.0, spec=0.5))
    return out


def s_cut(t, x, gt):
    a = math.radians(-30 + 22 * eio(t / x.dur))
    rr = 6.6 - 0.8 * eio(t / x.dur)
    eye = SP + np.array([rr * math.sin(-a) + 1.6, -rr * math.cos(a), 2.8])
    c = cam(eye, SP + np.array([0.4, 0.0, 0.3]), 40, t, 0.004)
    t_ring = x.T[4] - 0.1
    ringp = ease((t - t_ring) / 0.15) * math.exp(-max(0.0, t - t_ring) / 0.9)
    c['eye'] = tuple(np.asarray(c['eye']) + jolt(t, 0.03 * ringp))
    core = 0.8 + 0.2 * math.sin(gt * 3) + 1.5 * ringp
    adds = [('quad', billboard(SP, c['eye'], 1.6 + 2.5 * ringp), dict(amode=1, col=(0.4, 0.85, 1.0), int=0.8 + 2.0 * ringp))]
    if t > t_ring:
        g = np.random.default_rng(1)
        n = 140
        ang = np.linspace(0, 2 * math.pi, n, endpoint=False)
        for j in range(3):
            tt = t - t_ring - 0.25 * j
            if tt <= 0:
                continue
            rad = 2.1 + 2.2 * tt
            P = SP + np.stack([rad * np.cos(ang), np.zeros(n), rad * np.sin(ang)], 1) @ np.array([[1, 0, 0], [0, 0.4, 0.92], [0, -0.92, 0.4]]).T
            KSH.motes(f'wave{j}', P, c['eye'], np.full(n, 0.035), np.full(n, math.exp(-tt / 0.8)))
            adds.append((f'wave{j}', np.eye(4), dict(amode=2, col=(0.5, 0.9, 1.0), int=1.4)))
    return dict(items=space_items('cut', core), cam=c, lights=space_lights(core), env=SPACE_ENV, adds=adds,
                post=dict(exposure=1.1, vignette=0.55, grain=0.02, bloom=0.6, bloom_t=0.8, dof=1.0, focus=dist(c, SP)))


def s_truth(t, x, gt):
    k = t / x.dur
    y = -30.0 + 34.0 * k
    eye = mp(-6.0 + 4 * k, y, 3.2)
    tgt = mp(-2.0, y + 30.0, -2.0)
    c = cam(eye, tgt, 44, t, 0.004)
    adds = []
    src = np.array([-4.0, 12.0])
    n = 120
    ang = np.linspace(0, 2 * math.pi, n, endpoint=False)
    for j in range(5):
        tt = (t - 0.6 * j) % 3.0 if t > 0.6 * j else -1
        if tt < 0:
            continue
        rad = 2.0 + 9.0 * tt
        px = src[0] + rad * np.cos(ang); py = src[1] + rad * np.sin(ang)
        pz = lunar_z(px, py) + 0.25
        P = MO + np.stack([px, py, pz], 1)
        KSH.motes(f'sring{j}', P, c['eye'], np.full(n, 0.12), np.full(n, math.exp(-tt / 1.2)))
        adds.append((f'sring{j}', np.eye(4), dict(amode=2, col=(1.0, 0.75, 0.4), int=1.2)))
    return moon_frame(c, moon_items(), mp(-2.0, y + 14.0), dict(dof=0.8, focus=14.0), adds, sh_fov=40)


def s_core(t, x, gt):
    k = eio(t / x.dur)
    ctr = SP + np.array([0.0, 0.0, -6.0])
    eye = ctr + lerp((2.6, -13.0, 2.2), (1.2, -10.5, 1.0), k)
    c = cam(eye, ctr, 30, t, 0.003)
    core = 0.9 + 0.1 * math.sin(gt * 2.5) + 0.6 * ease((t - x.T[2]) / 0.6)
    return dict(items=space_items('half', core), cam=c, lights=space_lights(), env=SPACE_ENV,
                adds=[('quad', billboard(ctr + [0, -0.05, 0], c['eye'], 0.9), dict(amode=1, col=(1.0, 0.8, 0.3), int=0.5 * core))],
                post=dict(exposure=1.15, vignette=0.55, grain=0.02, bloom=0.55, bloom_t=0.8, dof=0.8, focus=dist(c, ctr)))


_FALL = None


def s_end(t, x, gt):
    global _FALL
    t_dong = x.E[2] + 0.35
    t_cut = t_dong + 1.45
    if t >= t_cut:
        tt = t - t_cut
        eye = SP + np.array([1.6, -11.0, 1.2]) + np.array([0.0, 1.2, 0.0]) * ease(tt / 1.5)
        c = cam(eye, SP + np.array([0.3, 0.0, 0.2]), 30, t, 0.002)
        op = ease(tt / 0.9)
        nrm = np.array([0.30, -0.93, 0.20]); nrm /= np.linalg.norm(nrm)
        pos = SP + nrm * 2.01
        up = np.array([0, 0, 1.0]) - nrm * nrm[2]; up /= np.linalg.norm(up); side = np.cross(up, nrm)
        Rh = np.stack([side, -nrm, up], 1)
        Mh = T(pos) @ R3(Rh) @ S((0.05 + 0.32 * op, 1.0, 0.28))
        adds = [('quad', billboard(pos - nrm * 0.02, c['eye'], 0.4 + 1.4 * op), dict(amode=1, col=(1.0, 0.85, 0.55), int=1.2 * op)),
                ('beam', T(pos) @ R3(np.stack([side, up, -nrm], 1)) @ S((0.5, 0.5, 3.0)), dict(amode=0, col=(1.0, 0.85, 0.6), int=0.25 * op))]
        return dict(items=space_items('whole', hatch=(Mh, (4.0 * op, 3.2 * op, 1.8 * op))), cam=c, lights=space_lights(), env=SPACE_ENV,
                    adds=adds, post=dict(exposure=1.1, vignette=0.6, grain=0.02, bloom=0.6, bloom_t=0.8), no_caption=True)
    hit = ease((t - t_dong) / 0.08) * math.exp(-max(0.0, t - t_dong) / 1.1)
    keys = [(0, {}), (x.T[0] + 0.1, dict(G['explain_R'], head=(2, -4, 0), dur=0.45)),
            (x.T[2] + 0.05, dict(G['small_shrug'], dur=0.4)),
            (t_dong + 0.12, dict(R=man.REST['R'], L=man.REST['L'], head=(-28, 6, 0), lean=(-3, 0), dur=0.35))]
    k = eio(t / x.dur)
    c = cam(lerp((0.08, -1.55, 1.56), (0.04, -1.30, 1.60), k), (0, 0, 1.58), 32, t)
    c['eye'] = tuple(np.asarray(c['eye']) + jolt(t, 0.02 * hit))
    fr = room_frame(t, gt, c, keys, dict(dof=6, focus=dist(c, HEADC)), swing=2.0 * hit, sag=0.025 + 0.05 * hit,
                    bulb=1.0 - 0.6 * hit * (0.5 + 0.5 * math.sin(gt * 40)))
    if t > t_dong:
        if _FALL is None:
            g = np.random.default_rng(6)
            _FALL = dict(p=g.uniform([-1.2, -1.0, 0], [1.2, 1.0, 1], (200, 3)), s=g.uniform(0.003, 0.007, 200))
        tt = t - t_dong
        P = _FALL['p'].copy()
        P[:, 2] = 3.4 - (P[:, 2] * 0.8 + 1.6 * tt ** 2 * (0.6 + P[:, 2]))
        KSH.motes('fall', P, c['eye'], _FALL['s'], np.full(len(P), 0.9) * (P[:, 2] > 0.2))
        fr['adds'].append(('fall', np.eye(4), dict(amode=2, col=(0.9, 0.85, 0.75), int=1.0)))
    return fr


SCENES = {
    'hook': dict(fn=s_hook, cap_y=1380), 'lm': dict(fn=s_lm, cap_y=1420), 'crash': dict(fn=s_crash, cap_y=1420),
    'seis': dict(fn=s_seis, cap_y=1450), 'theory': dict(fn=s_theory, cap_y=1500), 'cut': dict(fn=s_cut, cap_y=1420),
    'truth': dict(fn=s_truth, cap_y=1420), 'core': dict(fn=s_core, cap_y=1420), 'end': dict(fn=s_end, cap_y=1420),
}
