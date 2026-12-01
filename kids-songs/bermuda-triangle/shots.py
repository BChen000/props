"""The shots of The Bermuda Triangle. Each scene function gets (t, x, gt) and returns a frame description:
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
SE = L.SEA


def ocean(center, t, amp=1.0, size=1400.0, n=70, col=(0.02, 0.07, 0.10), name='ocean', base=None):
    """A wavy sea of size x size metres centred under `center`, rebuilt for time t (waves are fixed to `base`)."""
    base = SE if base is None else np.asarray(base, float)
    loc = np.asarray(center, float) - base
    xs, ys = V.ocean_grid(size, n, (loc[0], loc[1]))
    GLOBAL['R'].set_dynamic(name, V.ocean_mesh(xs, ys, t, amp, col, base))
    return [(name, np.eye(4), dict(spec=1.2, shin=60, cast=False))]


def sky(name, temit=1.0):
    return (name, np.eye(4), dict(cast=False, mode=5, temit=temit))


def plane_items(prefix, Mx, prop_spin=0.0):
    its = []
    for part, mat in (('body', dict(spec=0.5, shin=30)), ('canopy', dict(spec=1.5, shin=80))):
        nm = f'{prefix}_{part}'
        if nm in GLOBAL['parts']:
            its.append((nm, Mx, mat))
    return its


def ship_items(prefix, Mx):
    return [(nm, Mx, dict(spec=0.4)) for nm in GLOBAL['parts'] if nm.startswith(prefix + '_')]


FORM = [(0, 0), (-16, 12), (16, 12), (-32, 24), (32, 24)]


def formation(gt, y0, alt, speed=60.0, bank=0.0, drop=None):
    """Five Avengers flying along -Y; returns (items, lead position)."""
    its = []
    lead = SE + np.array([0.0, y0 - speed * gt, alt])
    for k, (dx, dy) in enumerate(FORM):
        bob = 0.8 * math.sin(gt * 1.3 + k)
        z = alt + bob - (drop(k) if drop else 0.0)
        p = SE + np.array([dx, y0 - speed * gt + dy, z])
        Mx = T(p) @ R3(euler(0, math.radians(bank + 3 * math.sin(gt * 0.9 + k)), 0))
        its += plane_items('av', Mx)
    return its, lead


DAY_ENV = dict(amb_top=(0.20, 0.24, 0.30), amb_bot=(0.06, 0.07, 0.08), fog_col=(0.62, 0.70, 0.78), fog_d=0.00025, fog_h=2000.0)
NIGHT_ENV = dict(amb_top=(0.015, 0.02, 0.035), amb_bot=(0.004, 0.005, 0.008), fog_col=(0.01, 0.015, 0.025), fog_d=0.0006, fog_h=2000.0)


def sun(energy=1.6, d=(0.4, 0.5, -0.6), col=(1.0, 0.95, 0.85)):
    return dict(type='dir', dir=d, col=col, energy=energy, spec=1.0)


def s_hook(t, x, gt):
    return shot_hook(t, x, gt)


def s_map(t, x, gt):
    return shot_board(t, x, gt, 'p_map', (-0.25, -1.7, 0.0), (-0.03, -0.95, -0.02))


def s_f19(t, x, gt):
    its, lead = formation(gt, 0.0, 300.0)
    k = eio(t / x.dur)
    eye = lead + np.array([70.0 - 12 * k, -40.0 + 14 * k, 22.0 - 6 * k])
    c = cam(eye, lead + np.array([0.0, 14.0, -4.0]), 38, t, 0.15)
    c['far'] = 9000
    items = its + ocean(lead, gt, 1.0) + [sky('sky_day'), ('clouds', np.eye(4), dict(spec=0.0))]
    return dict(items=items, cam=c, lights=[sun(), dict(type='dir', dir=(-0.3, -0.2, 0.8), col=(0.4, 0.5, 0.6), energy=0.25)], env=DAY_ENV,
                adds=[], post=dict(exposure=1.0, vignette=0.45, grain=0.02, bloom=0.4))


def s_compass(t, x, gt):
    R_, o = L.desk_frame()
    cx, cy = L.COMPASS_LOCAL
    c0 = R_ @ np.array([cx, cy, 0.0]) + o + np.array([0, 0, L.DESK['top'] + 0.04])
    k = eio(t / x.dur)
    eye = c0 + lerp((0.06, -0.28, 0.30), (0.03, -0.17, 0.20), k)
    c = cam(eye, c0, 40, t, 0.0015)
    spin = 0.0
    if t > x.T[1] - 0.2:
        tt = t - x.T[1] + 0.2
        spin = 9.0 * tt + 2.5 * math.sin(tt * 7)
    else:
        spin = 0.25 * math.sin(t * 2.0)
    fr = room_frame(t, gt, c, [(0, {})], dict(dof=2.0, focus=dist(c, c0), exposure=1.15, bloom=0.4), man_on=False)
    fr['items'] += [('compass_body', np.eye(4), dict(spec=1.2, shin=50)), ('compass_face', np.eye(4), dict(tex='compassface', spec=0.3)),
                    ('needle_n', T(c0 + [0, 0, 0.002]) @ R3(euler(0, 0, spin)), dict(spec=0.5)),
                    ('needle_s', T(c0 + [0, 0, 0.002]) @ R3(euler(0, 0, spin)), dict(spec=0.5))]
    return fr


def s_storm(t, x, gt):
    its, lead = formation(gt + 6.0, 0.0, 280.0)
    eye = lead + np.array([30.0, 90.0, 20.0])
    c = cam(eye, lead + np.array([0.0, -60.0, 20.0]), 40, t, 0.3)
    c['far'] = 9000
    env = dict(amb_top=(0.10, 0.11, 0.13), amb_bot=(0.03, 0.03, 0.035), fog_col=(0.20, 0.21, 0.24), fog_d=0.0006 + 0.012 * ease(t / x.dur), fog_h=4000.0)
    items = its + ocean(lead, gt, 2.2, col=(0.02, 0.05, 0.06)) + [sky('sky_storm'), ('stormwall', np.eye(4), dict(spec=0.0))]
    flash = 1.0 if 0.9 < (t % 2.3) < 1.0 else 0.0
    return dict(items=items, cam=c, lights=[sun(0.5, col=(0.7, 0.75, 0.85)), dict(type='dir', dir=(0.2, 0.4, -0.9), col=(0.9, 0.95, 1.0), energy=2.5 * flash)],
                env=env, adds=[], post=dict(exposure=1.05 + 0.6 * flash, vignette=0.55, grain=0.026, bloom=0.4))


def s_rescue(t, x, gt):
    p = SE + np.array([0.0, 400.0 - 55.0 * gt, 220.0])
    Mx = T(p) @ R3(euler(0, math.radians(4 * math.sin(gt * 0.7)), 0))
    eye = p + np.array([-75.0, -40.0, 18.0])
    c = cam(eye, p + np.array([0.0, -6.0, 0.0]), 36, t, 0.2)
    c['far'] = 9000
    fade = ease((t - x.T[1]) / 1.3)
    env = dict(amb_top=(0.05, 0.05, 0.08), amb_bot=(0.02, 0.015, 0.02), fog_col=(0.16, 0.12, 0.16), fog_d=0.0004 + 0.03 * fade, fog_h=4000.0)
    items = plane_items('mr', Mx) + ocean(p, gt, 1.4, col=(0.02, 0.04, 0.06)) + [sky('sky_dusk')]
    return dict(items=items, cam=c, lights=[sun(0.9, (0.9, 0.1, -0.25), (1.0, 0.6, 0.4)), dict(type='point', pos=tuple(p + [0, -12, -2]), col=(1, 0.2, 0.2),
                energy=40.0 * (int(gt * 2) % 2), range=20)], env=env, adds=[], post=dict(exposure=1.1, vignette=0.6, grain=0.025, bloom=0.5))


def s_count(t, x, gt):
    return shot_board(t, x, gt, 'p_count', (-0.25, -1.5, 0.02), (-0.03, -0.85, 0.0))


def s_theories(t, x, gt):
    return shot_board_lines(t, x, gt, ['n_alien', 'n_atl', 'n_vortex'], dist_=0.55)


SHIPS = [(-150, -300, 20), (220, -600, -15), (-420, -900, 10), (380, -1300, 30), (-80, -1700, -25), (600, -2100, 12)]


def s_truth(t, x, gt):
    eye = SE + np.array([60.0, 380.0, 140.0])
    c = cam(eye, SE + np.array([0.0, -700.0, -20.0]), 42, t, 0.3)
    c['far'] = 9000
    its = []
    for k, (sx, sy, yaw) in enumerate(SHIPS):
        Mx = T(SE + np.array([sx, sy - 6.0 * gt, -1.5])) @ R3(euler(0, 0, math.radians(yaw)))
        its += ship_items('fr' if k % 2 else 'tk', Mx)
    storm = ease((t - x.T[2] + 0.5) / 1.5)
    items = its + ocean(SE + np.array([0, -600, 0]), gt, 1.0 + 1.2 * storm, size=3000, n=80) + [sky('sky_day'), ('clouds', np.eye(4), {}),
                                                                                          ('stormwall', np.eye(4), dict(spec=0.0))]
    env = dict(DAY_ENV); env['fog_col'] = (0.55 - 0.3 * storm, 0.62 - 0.3 * storm, 0.70 - 0.3 * storm)
    return dict(items=items, cam=c, lights=[sun(1.6 - 0.9 * storm), dict(type='dir', dir=(-0.3, -0.2, 0.8), col=(0.4, 0.5, 0.6), energy=0.25)],
                env=env, adds=[], post=dict(exposure=1.0, vignette=0.45, grain=0.02, bloom=0.35))


def s_lost(t, x, gt):
    drop = lambda k: (0.0 if k != 0 else 260.0 * ease((t - x.T[1]) / 2.4))
    its, lead = formation(gt, 0.0, 260.0, 45.0, drop=drop)
    eye = lead + np.array([70.0, -40.0, 30.0])
    c = cam(eye, lead + np.array([0.0, 20.0, -40.0 * ease((t - x.T[1]) / 2.4)]), 42, t, 0.2)
    c['far'] = 9000
    items = its + ocean(lead, gt, 1.4, col=(0.01, 0.02, 0.03)) + [sky('sky_night'), sky('stars')]
    adds = []
    tt = t - x.T[1] - 2.3
    if tt > 0:
        p = lead + np.array([0.0, 0.0, -258.0])
        adds.append(('quad', billboard(p, c['eye'], 30.0 * min(1.0, tt * 3)), dict(amode=1, col=(0.8, 0.9, 1.0), int=1.2 * math.exp(-tt * 1.5))))
    return dict(items=items, cam=c, lights=[dict(type='dir', dir=(0.3, 0.6, -0.7), col=(0.45, 0.55, 0.8), energy=0.45, spec=0.8)],
                env=NIGHT_ENV, adds=adds, post=dict(exposure=1.25, vignette=0.6, grain=0.028, bloom=0.5))


def s_fire(t, x, gt):
    tk = SE + np.array([20.0, -40.0, -1.5])
    Mx = T(tk) @ R3(euler(0, 0, math.radians(70)))
    eye = SE + np.array([-15.0, 60.0, 14.0])
    c = cam(eye, SE + np.array([60.0, -600.0, 60.0]), 40, t, 0.05)
    c['far'] = 9000
    t_boom = x.T[2] - 0.6
    tb = t - t_boom
    fl = math.exp(-tb / 0.4) if tb > 0 else 0.0
    burn = (0.7 + 0.3 * math.sin(gt * 13) * math.sin(gt * 5.1)) if tb > 0 else 0.0
    fire = SE + np.array([60.0, -700.0, 8.0])
    adds = []
    if tb > 0:
        adds += [('quad', billboard(fire + np.array([0, 0, 120.0 * math.exp(-tb)]), c['eye'], 260.0 * (0.4 + fl)), dict(amode=1, col=(1.0, 0.7, 0.35), int=3.0 * fl)),
                 ('quad', billboard(fire, c['eye'], 60.0), dict(amode=1, col=(1.0, 0.45, 0.12), int=2.0 * burn))]
    items = ship_items('tk', Mx) + ocean(SE + np.array([0, -300, 0]), gt, 1.2, size=2200, n=80, col=(0.01, 0.02, 0.03)) + [sky('sky_night'), sky('stars')]
    lights = [dict(type='dir', dir=(0.3, 0.6, -0.7), col=(0.45, 0.55, 0.8), energy=0.35, spec=0.8),
              dict(type='point', pos=tuple(tk + [0, 0, 18]), col=(1.0, 0.85, 0.6), energy=30.0, range=40, spec=0.5)]
    if tb > 0:
        lights.append(dict(type='point', pos=tuple(fire + [0, 0, 30]), col=(1.0, 0.5, 0.2), energy=60000.0 * (burn + 3 * fl), range=1500, spec=1.0))
    return dict(items=items, cam=c, lights=lights, env=NIGHT_ENV, adds=adds, post=dict(exposure=1.25, vignette=0.6, grain=0.028, bloom=0.6))


def s_cg(t, x, gt):
    return shot_board(t, x, gt, 'p_cg', (-0.25, -1.6, 0.0), (-0.03, -0.9, 0.0))


def s_end(t, x, gt):
    t_sp = x.E[1] + 0.2
    sp = ease((t - t_sp) / 0.5)
    keys = [(0, {}), (x.T[0] + 0.1, dict(G['small_shrug'], head=(0, 0, 5), dur=0.4)),
            (x.T[1] + 0.05, dict(G['explain_R'], head=(2, -4, 0), dur=0.45)), (t_sp + 0.3, dict(R=man.REST['R'], L=man.REST['L'], head=(10, 30, 0), dur=0.5))]
    t_out = t_sp + 0.9
    out = ease((t - t_out) / 2.2)
    eye = lerp(lerp((0.10, -1.85, 1.50), (0.06, -1.60, 1.52), eio(min(t, t_out) / max(t_out, 0.1))), (1.5, -16.0, 4.5), out)
    tgt = lerp((0, 0, 1.45), (0.0, -1.0, 1.4), out)
    c = cam(eye, tgt, 36 + 14 * out, t, 0.004 + 0.02 * out)
    c['far'] = 3000
    flash = 1.0 if (t > t_sp and (0.0 < (t - t_sp) % 0.9 < 0.07 or 0.15 < (t - t_sp) % 0.9 < 0.2)) else 0.0
    bulb = 1.0 - 0.7 * flash
    fr = room_frame(t, gt, c, keys, dict(dof=6 * (1 - out), focus=dist(c, HEADC), exposure=1.0 + 0.6 * flash), bulb=bulb, swing=0.6 * sp)
    R_, o = L.desk_frame()
    cx, cy = L.COMPASS_LOCAL
    c0 = R_ @ np.array([cx, cy, 0.0]) + o + np.array([0, 0, L.DESK['top'] + 0.04])
    spin = 12.0 * max(0.0, t - t_sp)
    fr['items'] += [('compass_body', np.eye(4), dict(spec=1.2, shin=50)), ('compass_face', np.eye(4), dict(tex='compassface', spec=0.3)),
                    ('needle_n', T(c0 + [0, 0, 0.002]) @ R3(euler(0, 0, spin)), {}), ('needle_s', T(c0 + [0, 0, 0.002]) @ R3(euler(0, 0, spin)), {})]
    if out > 0:
        fr['items'] += [('shell', np.eye(4), dict(spec=0.2)), sky('room_sky')] + ocean((0, -20, 0), gt, 0.9, size=600, n=60, col=(0.04, 0.08, 0.10),
                                                                                      name='rocean', base=(0.0, 0.0, -0.45))
        if flash > 0:
            fr['items'].append(('rbolt', T((80.0, 300.0, 0.0)), dict(emit=(6.0, 6.5, 8.0), cast=False)))
        fr['lights'].append(dict(type='dir', dir=(0.2, 0.5, -0.8), col=(0.85, 0.9, 1.0), energy=2.2 * flash + 0.45, spec=1.5))
        fr['env'] = dict(amb_top=(0.04, 0.05, 0.065), amb_bot=(0.01, 0.012, 0.016), fog_col=(0.05, 0.06, 0.075), fog_d=0.0025, fog_h=200.0)
    return fr


SCENES = {
    'hook': dict(fn=s_hook, cap_y=1380), 'map': dict(fn=s_map, cap_y=1500), 'f19': dict(fn=s_f19, cap_y=1420),
    'compass': dict(fn=s_compass, cap_y=1420), 'storm': dict(fn=s_storm, cap_y=1420), 'rescue': dict(fn=s_rescue, cap_y=1420),
    'count': dict(fn=s_count, cap_y=1500), 'theories': dict(fn=s_theories, cap_y=1500), 'truth': dict(fn=s_truth, cap_y=1420),
    'lost': dict(fn=s_lost, cap_y=1420), 'fire': dict(fn=s_fire, cap_y=1420), 'cg': dict(fn=s_cg, cap_y=1520), 'end': dict(fn=s_end, cap_y=1420),
}
