"""The shots of Dyatlov Pass. Each scene function gets (t, x, gt) and returns a frame description:
dict(items, cam, lights, env, adds, post). t: seconds into the scene; x.T / x.E: line starts / ends in the scene."""
import paths  # noqa: F401  (../conspiracy-kit and the sibling props on sys.path)
import math
import numpy as np
from glr import T, R3, S, euler
from kit_shots import *          # noqa: F401,F403
import kit_shots as KSH
import kit_sets as KS
from poses import G
import man
import layout as L
from build_sets import ground_z

bind(L)
GLOBAL = KSH.GLOBAL
MO = L.MOUNT
_tent = KS.ridge_tent(4.0, 1.8, 1.1)
HINGE_A, HINGE_B = _tent['flap_hinge']
HINGE_C = (HINGE_A + HINGE_B) / 2


def mp(x, y, dz=0.0):
    return MO + np.array([x, y, float(ground_z(x, y)) + dz])


MOUNT_PARTS = [('m_snow', dict(spec=0.25, shin=12)), ('m_ridges', {}), ('m_tent', dict(spec=0.1)), ('m_tent_ends', {}),
               ('m_tent_poles', {}), ('m_slit', dict(cast=False)), ('m_drift', dict(spec=0.2)), ('m_skis', dict(spec=0.3)),
               ('m_prints', {}), ('m_forest', {}), ('m_cedar', {}), ('m_logs', {}), ('m_ash', {})]
NIGHT_ENV = dict(amb_top=(0.030, 0.040, 0.075), amb_bot=(0.010, 0.012, 0.02), fog_col=(0.035, 0.045, 0.085), fog_d=0.006, fog_h=40.0)


def mount_items(flap=0.0, tent_sq=1.0, slab=None, embers=0.0):
    its = [(n, np.eye(4), dict(m)) for n, m in MOUNT_PARTS if not (tent_sq < 1.0 and n in ('m_tent', 'm_tent_ends', 'm_slit', 'm_tent_poles'))]
    if tent_sq < 1.0:
        Msq = T(MO) @ S((1.0, 1.0 + 0.25 * (1 - tent_sq), tent_sq))
        its += [('m_tent', Msq, dict(spec=0.1)), ('m_tent_ends', Msq, {}), ('m_slit', Msq, dict(cast=False))]
    its.append(('m_sky', np.eye(4), dict(cast=False, mode=5, temit=1.0)))
    its.append(('m_stars', np.eye(4), dict(cast=False, mode=5, temit=1.0)))
    axis = HINGE_B - HINGE_A; axis /= np.linalg.norm(axis)
    K_ = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]])
    Rf = np.eye(3) + math.sin(flap) * K_ + (1 - math.cos(flap)) * K_ @ K_
    if tent_sq >= 1.0:
        its.append(('m_flap', T(MO + HINGE_C) @ R3(Rf), dict(spec=0.1)))
    its.append(('m_embers', np.eye(4), dict(emit=(1.6 * embers, 0.35 * embers, 0.08 * embers), cast=False)))
    if slab is not None:
        its.append(('m_slab', slab, dict(spec=0.3)))
    return its


def moon_lights(focus, energy=1.0, extra=(), outer=14):
    """A cold moon: a far spot (with shadows) aimed at `focus`, plus a soft blue sky fill."""
    pos = focus + np.array([-55.0, 35.0, 70.0])
    return [dict(type='spot', pos=tuple(pos), dir=tuple(focus - pos), col=(0.62, 0.74, 1.0), energy=1.25 * 95.0 ** 2 * energy,
                 outer=outer, inner=outer * 0.6, range=400, shadow=True, soft=2.0, sh_fov=2 * outer + 6, sh_near=40, sh_far=170, spec=0.6),
            dict(type='dir', dir=(0.4, -0.3, -0.8), col=(0.35, 0.45, 0.75), energy=0.20 * energy, spec=0.0)] + list(extra)


_SNOWF = None


def snowfall(c, center, extent=(14, 14, 7), n=260, wind=(2.5, -1.0, -1.0), amt=1.0, name='snowf'):
    """Blowing snow around `center`, written as camera-facing motes."""
    global _SNOWF
    if _SNOWF is None:
        g = np.random.default_rng(5)
        _SNOWF = dict(p=g.random((400, 3)), s=g.uniform(0.008, 0.02, 400), b=g.uniform(0.4, 1.0, 400))
    gt = GLOBAL.get('gt', 0.0)
    ex = np.asarray(extent, float)
    p = (_SNOWF['p'][:n] + np.asarray(wind, float)[None] * gt / ex[None] * 0.25) % 1.0
    P = np.asarray(center, float)[None] + (p - 0.5) * ex[None]
    P[:, 0] += 0.15 * np.sin(gt * 2 + _SNOWF['p'][:n, 1] * 20)
    KSH.motes(name, P, c['eye'], _SNOWF['s'][:n], _SNOWF['b'][:n] * amt, near=0.4)
    return [(name, np.eye(4), dict(amode=2, col=(0.75, 0.82, 1.0), int=0.9 * amt))]


def mount_frame(c, items, focus, post=None, adds=(), moon=1.0, extra_lights=(), outer=14):
    p = dict(exposure=1.15, vignette=0.6, grain=0.026, bloom=0.4, shadow_tint=(0.9, 1.0, 1.12))
    p.update(post or {})
    c.setdefault('far', 3000)
    return dict(items=items, cam=c, lights=moon_lights(focus, moon, extra_lights, outer), env=NIGHT_ENV, adds=list(adds), post=p)


# ------------------------------------------------------------------ scenes
def s_hook(t, x, gt):
    return shot_hook(t, x, gt)


def s_slope(t, x, gt):
    GLOBAL['gt'] = gt
    k = eio(t / x.dur)
    eye = mp(5.0, -24.0, 1.7) + lerp((0, 0, 0), (-1.5, 6.0, 0.6), k)
    tgt = mp(0.0, 4.0, 2.0)
    c = cam(eye, tgt, 40, t, 0.01)
    focus = mp(0, 0)
    return mount_frame(c, mount_items(flap=0.25 + 0.2 * math.sin(gt * 3)), focus, dict(dof=1.2, focus=dist(c, focus)),
                       snowfall(c, np.asarray(c['eye']) + (np.asarray(c['target']) - np.asarray(c['eye'])) * 0.25), outer=36)


def s_tent(t, x, gt):
    GLOBAL['gt'] = gt
    k = eio(t / x.dur)
    eye = MO + lerp((5.6, -4.4, 1.5), (3.9, -2.9, 1.05), k)
    tgt = MO + lerp((0.4, -0.2, 0.45), (0.85, -0.45, 0.40), k)
    c = cam(eye, tgt, 40, t, 0.004)
    flap = 0.55 + 0.35 * math.sin(gt * 4.3) + 0.15 * math.sin(gt * 9.1)
    return mount_frame(c, mount_items(flap=flap), MO.copy(), dict(dof=3.0, focus=dist(c, tgt)),
                       snowfall(c, tgt + np.array([0, -1.0, 0.6]), (6, 6, 3)))


def s_tracks(t, x, gt):
    GLOBAL['gt'] = gt
    k = t / x.dur
    y = -3.0 - 9.0 * k
    eye = mp(0.2, y, 0.75)
    tgt = mp(3.0, y - 30.0, -1.0)
    c = cam(eye, tgt, 44, t, 0.006)
    return mount_frame(c, mount_items(), mp(0, y - 6), dict(dof=1.0, focus=6.0),
                       snowfall(c, np.asarray(eye) + np.array([0, -4.0, 0.5]), (8, 8, 4)), outer=40)


def s_cedar(t, x, gt):
    GLOBAL['gt'] = gt
    k = eio(t / x.dur)
    cx, cy = L.CEDAR
    fire = mp(cx - 1.4, cy + 1.6, 0.05)
    eye = mp(cx + 3.0, cy + 13.0, 0.45) + lerp((0, 0, 0), (-2.4, -1.6, 0.0), k)
    tgt = lerp(fire + np.array([0, 0, 0.3]), mp(cx, cy, 2.2), 0.15 + 0.1 * k)
    c = cam(eye, tgt, 46, t, 0.004)
    glow = 0.55 + 0.25 * math.sin(gt * 5.3) + 0.1 * math.sin(gt * 13)
    ember = dict(type='point', pos=tuple(fire + np.array([0, 0, 0.3])), col=(1.0, 0.35, 0.08), energy=0.8 * glow, range=4.0, spec=0.2)
    fr = mount_frame(c, mount_items(embers=glow), mp(cx, cy), dict(dof=2.0, focus=dist(c, fire)),
                     snowfall(c, np.asarray(eye) + (tgt - np.asarray(eye)) * 0.4, (8, 8, 5)), moon=0.8, extra_lights=[ember])
    fr['adds'].append(('quad', billboard(fire + np.array([0, 0, 0.15]), c['eye'], 0.9), dict(amode=1, col=(1.0, 0.45, 0.12), int=0.9 * glow)))
    return fr


def s_injury(t, x, gt):
    return shot_board(t, x, gt, 'p_injury', (-0.22, -1.4, 0.05), (-0.03, -0.85, 0.02))


def s_rad(t, x, gt):
    return shot_board(t, x, gt, 'p_rad', (-0.25, -1.6, 0.06), (-0.03, -0.85, 0.02))


def s_theory(t, x, gt):
    return shot_board_lines(t, x, gt, ['n_yeti', 'n_alien', 'n_test'], dist_=0.55)


def s_report(t, x, gt):
    return shot_board(t, x, gt, 'p_report', (-0.20, -1.8, -0.12), (0.0, -0.95, -0.10), aim0=(-0.05, 0, -0.08), aim1=(0, 0, -0.07))


SLAB_TOP = np.array([0.0, 6.2])        # the slab starts above the tent and slides down the slope onto it


def slab_M(u):
    y = SLAB_TOP[1] - 5.6 * u
    z = 0.42 * y + 0.55 - 0.35 * ease((u - 0.7) / 0.3)
    return T(MO + np.array([0.0, y, z])) @ R3(euler(math.atan(0.42), 0, 0))


def s_slab(t, x, gt):
    GLOBAL['gt'] = gt
    t_go = x.T[3] - 0.25
    u = ease((t - t_go) / 1.4) if t > t_go else 0.0
    sq = 1.0 - 0.62 * ease((t - t_go - 0.9) / 0.5)
    k = eio(t / x.dur)
    eye = MO + lerp((4.6, -13.5, 0.2), (3.8, -11.0, -0.4), k)
    tgt = MO + np.array([0.0, 2.6, 1.6])
    c = cam(eye, tgt, 34, t, 0.004)
    shake_amt = 0.05 * max(0.0, 1.0 - abs(t - t_go - 1.3) / 0.6)
    c['eye'] = tuple(np.asarray(c['eye']) + jolt(t, shake_amt))
    return mount_frame(c, mount_items(tent_sq=sq, slab=slab_M(u)), MO.copy(), dict(dof=1.5, focus=dist(c, tgt)),
                       snowfall(c, tgt + np.array([2.0, -1.0, 1.0]), (10, 10, 5), amt=0.6))


def s_frozen(t, x, gt):
    return shot_crt(t, x, gt, 1.35, 0.82)


SLIT_X = L.SLIT['x']


def s_end(t, x, gt):
    GLOBAL['gt'] = gt
    t_rip = x.E[1] + 0.35
    r = ease((t - t_rip) / 0.45)
    wide = ease((t - t_rip - 0.9) / 1.4)
    keys = [(0, {}), (x.T[0] + 0.1, dict(G['small_shrug'], head=(0, 0, 5), dur=0.4)),
            (x.T[1] + 0.05, dict(R=man.REST['R'], L=man.REST['L'], head=(3, 0, 0), dur=0.45)),
            (t_rip + 0.15, dict(head=(0, -58, 4), lean=(0, -3), dur=0.35))]
    k = eio(t / x.dur)
    eye = lerp((-0.05, -1.95, 1.52), (-0.25, -1.75, 1.52), k) + jolt(t, 0.012 * max(0.0, 1 - abs(t - t_rip - 0.2) / 0.4))
    c = cam(eye, lerp((0.0, 0.0, 1.50), (-0.30, 0.3, 1.52), ease((t - t_rip) / 1.0)), 40, t)
    fr = room_frame(t, gt, c, keys, dict(dof=5, focus=dist(c, HEADC)), swing=1.2 * r, sag=0.025 + 0.02 * r * (0.5 + 0.5 * math.sin(gt * 9)))
    if r > 0:
        z0, z1 = L.SLIT['z0'], L.SLIT['z1']
        h = (z1 - z0) * r
        w = 0.015 + 0.10 * wide
        zc = z1 - h / 2
        Ms = T((SLIT_X, L.CORK_Y - 0.02, zc)) @ S((w, 1.0, h))
        fr['items'].append(('slit', Ms, dict(emit=(1.6 + 2.0 * wide, 2.4 + 2.5 * wide, 4.2 + 3.0 * wide), cast=False)))
        src = np.array([SLIT_X, L.CORK_Y - 0.1, zc])
        fr['lights'].append(dict(type='spot', pos=tuple(src), dir=(0.25, -1.0, -0.2), col=(0.55, 0.7, 1.0), energy=1.8 * r + 2.5 * wide,
                                 outer=40, inner=18, range=6, spec=0.8))
        g = np.random.default_rng(12)
        n = 160
        age = ((t - t_rip) * 1.3 + g.random(n)) % 1.0
        P = src[None] + np.stack([0.9 * age + g.normal(0, 0.15, n), -2.2 * age + g.normal(0, 0.1, n),
                                  (g.random(n) - 0.5) * (z1 - z0) * 0.9 - 0.3 * age], 1)
        KSH.motes('snow_in', P, c['eye'], g.uniform(0.004, 0.009, n), (1 - age) * r)
        fr['adds'].append(('snow_in', np.eye(4), dict(amode=2, col=(0.8, 0.88, 1.0), int=1.4)))
        fr['adds'].append(('quad', billboard(src, c['eye'], 0.35 + 0.5 * wide), dict(amode=1, col=(0.6, 0.75, 1.0), int=0.9 * r)))
    return fr


SCENES = {
    'hook': dict(fn=s_hook, cap_y=1380), 'slope': dict(fn=s_slope, cap_y=1420), 'tent': dict(fn=s_tent, cap_y=1420),
    'tracks': dict(fn=s_tracks, cap_y=1420), 'cedar': dict(fn=s_cedar, cap_y=1420), 'injury': dict(fn=s_injury, cap_y=1500),
    'rad': dict(fn=s_rad, cap_y=1500), 'theory': dict(fn=s_theory, cap_y=1500), 'report': dict(fn=s_report, cap_y=1520),
    'slab': dict(fn=s_slab, cap_y=1420), 'frozen': dict(fn=s_frozen, cap_y=1450), 'end': dict(fn=s_end, cap_y=1420),
}
