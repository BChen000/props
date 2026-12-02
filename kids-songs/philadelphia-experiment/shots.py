"""The shots of The Philadelphia Experiment. Each scene function gets (t, x, gt) and returns a frame description:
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
DK, NF, DE, OP = L.DOCK, L.NORF, L.DECK, L.OPEN
SL = L.SHIP_L
DRAFT = SL * 0.07 * 0.40
REACH = {'R': {'w': (-0.22, -0.52, 0.42), 'f': (-0.05, -1.0, 0.1), 'p': (0, 0, -1), 'g': 'open'},
         'L': {'w': (0.24, -0.46, 0.28), 'f': (0.05, -1.0, 0.0), 'p': (0, 0, -1), 'g': 'open'}}


class Sub:
    """The lines of scene context x from line i0 on, as their own context starting `lead` s before line i0."""
    def __init__(self, x, i0, lead=0.15):
        self.off = x.T[i0] - lead
        self.T = [v - self.off for v in x.T[i0:]]
        self.E = [v - self.off for v in x.E[i0:]]
        self.dur = x.dur - self.off


def ocean(center, t, base, amp=0.3, size=900.0, n=70, col=(0.02, 0.05, 0.07), name='ocean'):
    base = np.asarray(base, float)
    loc = np.asarray(center, float) - base
    xs, ys = V.ocean_grid(size, n, (loc[0], loc[1]))
    GLOBAL['R'].set_dynamic(name, V.ocean_mesh(xs, ys, t, amp, col, base))
    return [(name, np.eye(4), dict(spec=1.2, shin=60, cast=False))]


def ship_M(p, yaw=0.0, pitch=0.0, roll=0.0):
    return T(p) @ R3(euler(math.radians(pitch), math.radians(roll), math.radians(yaw))) @ T((0, 0, -DRAFT))


def de_items(Mx, lights=1.0, coil=0.0):
    its = [(f'de_{k}', Mx, dict(spec=0.5, shin=30)) for k in ('hull', 'red', 'sup', 'funnel', 'mast', 'guns')]
    its.append(('de_173', Mx, dict(tex='hull173', tmode=3, spec=0.2)))
    if lights > 0:
        its.append(('de_lights', Mx, dict(emit=(2.0 * lights, 1.6 * lights, 1.0 * lights))))
    if coil > 0:
        its.append(('de_coil', Mx, dict(emit=(2.6 * coil, 1.3 * coil, 0.35 * coil), cast=False)))
    return its


def dock_items(o, lamps=1.0):
    W = T(o)
    its = [('d_quay', W, dict(spec=0.2)), ('d_crane', W, dict(spec=0.4)), ('d_posts', W, dict(spec=0.3)), ('d_shore', W, {})]
    its += [('d_lamps', W, dict(emit=(2.2 * lamps, 1.8 * lamps, 1.1 * lamps))), ('d_shorelights', W, dict(emit=(1.6 * lamps, 1.2 * lamps, 0.7 * lamps)))]
    return its


def lamp_glows(o, c, lamps=1.0, size=5.0, inten=0.6):
    return [('quad', billboard(o + np.array([9.5, y, 9.8]), c['eye'], size), dict(amode=1, col=(1.0, 0.78, 0.45), int=inten * lamps))
            for y in np.arange(-140, 150, 18)]


def lamp_lights(o, lamps=1.0):
    return [dict(type='point', pos=tuple(o + [9.0, y, 9.4]), col=(1.0, 0.75, 0.45), energy=160.0 * lamps, range=28, spec=0.6)
            for y in (-50, -14, 22, 58)]


NIGHT_ENV = dict(amb_top=(0.02, 0.025, 0.04), amb_bot=(0.006, 0.007, 0.01), fog_col=(0.02, 0.025, 0.04), fog_d=0.0015, fog_h=2000.0)


def flicker(t, t0, t1, rate=22.0):
    """True while visible: steady before t0, stuttering between t0 and t1, gone after t1."""
    if t < t0:
        return True
    if t >= t1:
        return False
    return (int(t * rate) * 7919) % 5 > 1


# ------------------------------------------------------------------ scenes
def s_hook(t, x, gt):
    return shot_hook(t, x, gt)


def s_ship(t, x, gt):
    k = eio(t / x.dur)
    eye = DK + lerp((-86.0, -104.0, 12.0), (-70.0, -86.0, 10.0), k)
    c = cam(eye, DK + np.array([2.0, -6.0, 4.0]), 40, t, 0.08)
    c['far'], c['near'] = 6000, 1.0
    items = de_items(ship_M(DK + [0, 0, 0.08 * math.sin(gt)])) + de_items(ship_M(DK + [0, 112.0, 0]))
    items += dock_items(DK) + ocean(DK + np.array([-120, 0, 0]), gt, DK, 0.15, col=(0.012, 0.025, 0.035)) + [sky('sky_night'), sky('stars')]
    lights = [dict(type='dir', dir=(0.4, 0.3, -0.85), col=(0.5, 0.6, 0.85), energy=0.35, spec=0.8)] + lamp_lights(DK)
    return dict(items=items, cam=c, lights=lights, env=NIGHT_ENV, adds=lamp_glows(DK, c), post=dict(exposure=1.25, vignette=0.55, grain=0.026, bloom=0.55))


def green_glow(center, c, g, gt, n=7, spread=22.0, size=40.0, inten=0.55):
    rng = np.random.default_rng(2)
    out = []
    for k in range(n):
        off = rng.normal(0, 1, 3) * np.array([spread * 0.5, spread, 4.0]) + np.array([0, 0, 6.0])
        off += np.array([2.0 * math.sin(gt * 0.6 + k), 3.0 * math.cos(gt * 0.4 + k), 0.6 * math.sin(gt + k)])
        out.append(('quad', billboard(center + off, c['eye'], size * (0.7 + 0.2 * math.sin(gt * 0.8 + k))),
                    dict(amode=1, col=(0.35, 1.0, 0.55), int=inten * g)))
    return out


def s_fog(t, x, gt):
    t_gone = x.T[2] + 0.2
    g = ease(t / max(t_gone - 0.3, 0.1)) * (1.0 - 0.6 * ease((t - t_gone - 0.4) / 1.2))
    vis = flicker(t, t_gone - 0.55, t_gone)
    k = eio(t / x.dur)
    eye = DK + lerp((-50.0, -52.0, 7.0), (-44.0, -44.0, 6.5), k)
    c = cam(eye, DK + np.array([0.0, -2.0, 4.0]), 40, t, 0.08)
    c['far'], c['near'] = 6000, 1.0
    items = (de_items(ship_M(DK)) if vis else []) + de_items(ship_M(DK + [0, 112.0, 0]))
    items += dock_items(DK) + ocean(DK + np.array([-120, 0, 0]), gt, DK, 0.15, col=(0.012, 0.025, 0.035)) + [sky('sky_night'), sky('stars')]
    env = dict(NIGHT_ENV)
    env['fog_col'] = tuple(np.add((0.02, 0.025, 0.04), np.array([0.03, 0.16, 0.08]) * g))
    env['fog_d'] = 0.0015 + 0.006 * g
    tf = t - t_gone
    fl = math.exp(-tf / 0.25) if tf > 0 else 0.0
    adds = lamp_glows(DK, c) + green_glow(DK, c, g, gt)
    if tf > 0:
        adds.append(('quad', billboard(DK + np.array([0, 0, 6.0]), c['eye'], 90.0), dict(amode=1, col=(0.6, 1.0, 0.7), int=2.5 * fl)))
    lights = [dict(type='dir', dir=(0.4, 0.3, -0.85), col=(0.5, 0.6, 0.85), energy=0.35, spec=0.8)] + lamp_lights(DK)
    lights.append(dict(type='point', pos=tuple(DK + [0, 0, 8.0]), col=(0.3, 1.0, 0.5), energy=1800.0 * g + 20000.0 * fl, range=90, spec=0.5))
    return dict(items=items, cam=c, lights=lights, env=env, adds=adds,
                post=dict(exposure=1.25 + 0.8 * fl, vignette=0.55, grain=0.026, bloom=0.6, glitch=0.5 * fl + (0.25 if not vis and tf < 0 else 0.0)))


def s_norfolk(t, x, gt):
    t_in = x.T[0] + 0.25
    t_out = x.T[2] + 0.55
    vis = (t >= t_in) and flicker(t, t_out - 0.5, t_out) and (t > t_in + 0.25 or (int(t * 22) % 3 != 0))
    k = eio(t / x.dur)
    eye = NF + lerp((-78.0, -52.0, 10.0), (-70.0, -44.0, 9.0), k)
    c = cam(eye, NF + np.array([2.0, 2.0, 3.0]), 40, t, 0.08)
    c['far'], c['near'] = 6000, 1.0
    items = (de_items(ship_M(NF), 0.3) if vis else []) + dock_items(NF, 0.25)
    items += ocean(NF + np.array([-120, 0, 0]), gt, NF, 0.15, col=(0.04, 0.06, 0.08), name='nocean') + [sky('sky_dawn')]
    adds = []
    for tt in (t - t_in, t - t_out):
        if tt > 0:
            f = math.exp(-tt / 0.3)
            adds.append(('quad', billboard(NF + np.array([0, 0, 6.0]), c['eye'], 80.0), dict(amode=1, col=(0.6, 1.0, 0.7), int=2.2 * f)))
            adds += green_glow(NF, c, f, gt, 5, 18.0, 30.0, 0.8)
    env = dict(amb_top=(0.22, 0.19, 0.21), amb_bot=(0.06, 0.05, 0.05), fog_col=(0.55, 0.45, 0.45), fog_d=0.0007, fog_h=2000.0)
    fl = max([math.exp(-(t - tt) / 0.25) for tt in (t_in, t_out) if t > tt] + [0.0])
    return dict(items=items, cam=c, lights=[dict(type='dir', dir=(0.5, 0.85, -0.3), col=(1.0, 0.72, 0.5), energy=1.4, spec=1.0),
                                            dict(type='dir', dir=(-0.3, -0.2, -0.9), col=(0.45, 0.5, 0.65), energy=0.3)],
                env=env, adds=adds, post=dict(exposure=0.92 + 0.6 * fl, vignette=0.5, grain=0.022, bloom=0.45, glitch=0.4 * fl))


def s_crew(t, x, gt):
    if t < x.T[2] - 0.15:
        return shot_board_lines(t, x, gt, ['n_sick', 'n_mad'], dist_=0.55)
    s = Sub(x, 2)
    tt = t - s.off
    k = eio(tt / s.dur)
    eye = DE + lerp((1.4, -4.6, 1.25), (0.0, -3.4, 0.95), k)
    tgt = DE + lerp((-0.8, -1.1, 0.55), (-1.0, -1.2, 0.62), k)
    c = cam(eye, tgt, 40, tt, 0.004)
    c['far'], c['near'] = 3000, 0.05
    items = [(nm, np.eye(4), dict(spec=0.6, shin=40)) for nm in ('dk_plate', 'dk_rivets', 'dk_bulkhead', 'dk_door', 'dk_rail', 'dk_gun')]
    items += [('dk_stuck', np.eye(4), dict(spec=0.2)), ('dk_sailor', np.eye(4), dict(spec=0.2)),
              ('dk_lamp', np.eye(4), dict(emit=(2.4, 2.0, 1.2))), ('dk_ports', np.eye(4), dict(emit=(0.6, 0.5, 0.3))),
              sky('deck_sky'), sky('deck_stars')] + ocean(DE, gt, DE + np.array([0, 0, -1.2]), 0.3, 500, 60, (0.01, 0.02, 0.03), 'docean')
    lamp = DE + np.array([0.0, 3.6, 2.7])
    lights = [spot(lamp, DE + np.array([-1.0, -1.0, 0.4]), col=(1.0, 0.8, 0.5), energy=6.0, outer=55, inner=25, range=14, shadow=True,
                   soft=2.0, sh_fov=110, sh_near=0.1, sh_far=14, spec=0.8),
              dict(type='dir', dir=(0.3, 0.6, -0.7), col=(0.45, 0.55, 0.8), energy=0.25, spec=0.6),
              dict(type='point', pos=tuple(DE + [-1.6, -2.4, 0.3]), col=(0.3, 1.0, 0.5), energy=0.25 + 0.08 * math.sin(gt * 3), range=4, spec=0.3)]
    adds = [('quad', billboard(lamp + [0, -0.2, 0], c['eye'], 0.9), dict(amode=1, col=(1.0, 0.8, 0.5), int=1.2)),
            ('quad', billboard(DE + np.array([-1.0, -1.2, 0.05]), c['eye'], 2.0), dict(amode=1, col=(0.3, 1.0, 0.5), int=0.12))]
    env = dict(amb_top=(0.02, 0.025, 0.035), amb_bot=(0.006, 0.007, 0.01), fog_col=(0.01, 0.015, 0.025), fog_d=0.01, fog_h=900.0)
    return dict(items=items, cam=c, lights=lights, env=env, adds=adds, post=dict(dof=3.0, focus=dist(c, tgt), exposure=1.3, vignette=0.6,
                                                                                 grain=0.03, bloom=0.5))


def board_lines_pts(t, x, gt, pts, dist_=0.8, fov=32, move=0.45, keys=None):
    """Like kit_shots.shot_board_lines, with explicit board points (so one line can look at part of a card)."""
    i = 0
    for k in range(1, len(pts)):
        if t >= x.T[min(k, len(x.T) - 1)] - 0.15:
            i = k
    p_prev, p_cur = np.asarray(pts[max(i - 1, 0)], float), np.asarray(pts[i], float)
    t0 = (x.T[min(i, len(x.T) - 1)] - 0.15) if i > 0 else 0.0
    f = eio((t - t0) / move) if i > 0 else 1.0
    tgt = p_prev + (p_cur - p_prev) * f
    hold = (t - t0) / max(x.dur, 0.1)
    eye = tgt + np.array([-0.06 + 0.12 * hold, -dist_ + 0.12 * hold, 0.04])
    c = cam(eye, tgt, fov, t, 0.0025)
    keys = keys or [(0, dict(head=(0, 14, 0)))]
    return room_frame(t, gt, c, keys, dict(dof=5, focus=dist(c, tgt), exposure=1.15))


def s_letters(t, x, gt):
    let = board_point('p_letter')
    sig = let + np.array([0.06, 0.0, -0.18])
    return board_lines_pts(t, x, gt, [let, board_point('p_ufo'), let + np.array([0.0, 0.0, -0.05]), sig], dist_=0.95)


def s_navy(t, x, gt):
    return shot_board(t, x, gt, 'p_log', (-0.25, -1.7, 0.02), (-0.03, -1.22, 0.0), aim0=(-0.10, 0, -0.02))


FIELD_C = np.array([0.0, 0.0, DRAFT])


def field_item(Mx, s, f):
    Mf = Mx @ T(FIELD_C) @ S((s, s, s)) @ T(-FIELD_C)
    return ('field', Mf, dict(emit=(0.35 * f, 0.75 * f, 1.3 * f), cast=False))


def s_degauss(t, x, gt):
    p = OP + np.array([0.0, -2.0 * gt, 0.0])
    Mx = ship_M(p + [0, 0, 0.1 * math.sin(gt * 0.8)], 0, 0.3 * math.sin(gt * 0.5))
    pulse = 0.75 + 0.25 * math.sin(gt * 4.0)
    if t < x.T[2] - 0.15:
        k = eio(t / max(x.T[2], 0.1))
        eye = p + lerp((92.0, -84.0, 40.0), (80.0, -70.0, 32.0), k)
        c = cam(eye, p + np.array([0.0, 0.0, 2.0]), 44, t, 0.1)
        c['far'], c['near'] = 6000, 1.0
        items = de_items(Mx, 0.0) + [field_item(Mx, 1.0, pulse)] + ocean(p, gt, OP, 0.35, col=(0.03, 0.08, 0.11), name='oocean')
        items += [sky('open_sky')]
        env = dict(amb_top=(0.20, 0.24, 0.30), amb_bot=(0.06, 0.07, 0.08), fog_col=(0.62, 0.70, 0.78), fog_d=0.0005, fog_h=2000.0)
        return dict(items=items, cam=c, lights=[dict(type='dir', dir=(-0.4, 0.5, -0.6), col=(1.0, 0.95, 0.85), energy=1.6, spec=1.0),
                                                dict(type='dir', dir=(0.3, -0.2, 0.8), col=(0.4, 0.5, 0.6), energy=0.25)],
                    env=env, adds=[], post=dict(exposure=1.0, vignette=0.45, grain=0.02, bloom=0.5))
    s = Sub(x, 2)
    tt = t - s.off
    k = eio(tt / s.dur)
    coil = ease((tt - s.T[1] - 0.1) / 0.6)
    shrink = ease((tt - s.T[2] - 0.2) / 1.3)
    eye = p + lerp((30.0, -36.0, -7.5), (26.0, -30.0, -8.0), k)
    c = cam(eye, p + np.array([7.0, -5.0, -4.0]), 46, tt, 0.05)
    c['far'], c['near'] = 2000, 0.3
    items = de_items(Mx, 0.0, coil) + [('surf', np.eye(4), dict(mode=5, temit=0.9, cast=False)), ('mine', T((0, -2.0 * gt, 0)), dict(spec=0.6)),
                                       ('chain', T((0, -2.0 * gt, 0)), {})]
    if shrink < 1.0:
        items.append(field_item(Mx, 1.0 - 0.95 * shrink, pulse * (1.0 - shrink)))
    g = np.random.default_rng(6)
    adds = []
    for kk in range(7):
        top = p + np.array([g.uniform(-40, 50), g.uniform(-60, 40), -0.2])
        adds.append(('beam', beam_M(top, top + np.array([6.0, 4.0, -40.0]), 4, 45), dict(amode=0, col=(0.6, 0.9, 0.9), int=0.025)))
    env = dict(amb_top=(0.10, 0.22, 0.25), amb_bot=(0.02, 0.05, 0.06), fog_col=(0.05, 0.20, 0.24), fog_d=0.028, fog_h=900.0,
               bg=(0.04, 0.15, 0.18))
    lights = [dict(type='dir', dir=(0.1, 0.2, -1.0), col=(0.6, 0.9, 0.95), energy=1.1, spec=0.6)]
    if coil > 0:
        lights.append(dict(type='point', pos=tuple(p + [6.0, 0.0, 1.0]), col=(1.0, 0.55, 0.2), energy=90.0 * coil, range=22, spec=0.5))
    return dict(items=items, cam=c, lights=lights, env=env, adds=adds, post=dict(exposure=1.1, vignette=0.55, grain=0.026, bloom=0.55))


def beam_M(pos, target, half_deg, length):
    d = np.asarray(target, float) - np.asarray(pos, float)
    d /= np.linalg.norm(d)
    z = -d
    xa = np.cross((0.0, 0.0, 1.0) if abs(z[2]) < 0.95 else (1.0, 0.0, 0.0), z); xa /= np.linalg.norm(xa)
    ya = np.cross(z, xa)
    R = np.eye(4); R[:3, 0], R[:3, 1], R[:3, 2] = xa, ya, z
    r = length * math.tan(math.radians(half_deg))
    return T(pos) @ R @ S((r, r, length))


# ------------------------------------------------------------------ the ending: he vanishes, and comes back stuck in the board
def s_end(t, x, gt):
    t_v = x.E[2] + 0.35
    tv = t - t_v
    t_gone = t_v + 1.0
    t_back = t_gone + 0.75
    keys = [(0, {}), (x.T[0] + 0.1, dict(G['small_shrug'], head=(0, 0, 5), dur=0.4)),
            (x.T[1] + 0.05, dict(G['explain_R'], head=(2, -4, 0), dur=0.45)), (x.T[2] + 0.05, dict(G['shrug'], dur=0.4)),
            (t_v, dict(R=man.REST['R'], L=man.REST['L'], head=(-10, 0, 0), dur=0.5))]
    k = eio(min(t, t_back) / max(t_back, 0.1))
    eye = lerp((0.10, -1.85, 1.50), (0.06, -1.60, 1.52), k)
    tgt = np.array([0.0, 0.0, 1.45])
    if t > t_back:
        u = eio((t - t_back) / 2.6)
        eye = lerp(eye, (0.10, -0.95, 1.62), u)
        tgt = lerp(tgt, (0.1, 1.05, 1.58), u)
    c = cam(eye, tgt, 36, t, 0.004 + (0.012 * math.exp(-(t - t_back) / 0.4) if t > t_back else 0.0))
    g = ease(tv / 0.8) if tv > 0 else 0.0
    if t > t_gone:
        g *= max(0.0, 1.0 - (t - t_gone) / 1.6)
    on = t < t_gone and flicker(t, t_v + 0.55, t_gone)
    glitch = 0.55 * g if t < t_gone else 0.0
    fr = room_frame(t, gt, c, keys, dict(dof=5, focus=dist(c, tgt if t > t_back else HEADC)), glitch=glitch, man_on=on,
                    swing=0.35 * ease((t - t_back) / 0.5) if t > t_back else 0.0)
    if t > t_back:
        pose = dict(REACH, root=(0.1, L.WALL_Y + 0.12, 0.26, 8.0), lean=(45.0, 9.0), head=(-12, 10, -8))
        fr['items'] += man.items(pose)
    tf = t - t_gone
    fl = math.exp(-tf / 0.25) if tf > 0 else 0.0
    tb = t - t_back
    fb = math.exp(-tb / 0.2) if tb > 0 else 0.0
    if g > 0 or fl > 0 or fb > 0:
        fr['lights'].append(dict(type='point', pos=(0.0, -0.4, 1.4), col=(0.3, 1.0, 0.5), energy=0.8 * g + 4.0 * fl + 2.0 * fb, range=5, spec=0.3))
        fr['adds'] += [('quad', billboard(np.array([0.0, -0.05, 1.3]), c['eye'], 2.4), dict(amode=1, col=(0.3, 1.0, 0.5), int=0.45 * g + 2.0 * fl)),
                       ('quad', billboard(np.array([0.1, 1.0, 1.6]), c['eye'], 1.6), dict(amode=1, col=(0.4, 1.0, 0.6), int=1.5 * fb))]
        env = dict(fr['env']); env['fog_col'] = tuple(np.add(env['fog_col'], np.array([0.01, 0.06, 0.03]) * g))
        fr['env'] = env
    fr['post']['glitch'] = 0.35 * g + 0.6 * fl + 0.5 * fb
    fr['post']['exposure'] = fr['post'].get('exposure', 1.0) + 0.9 * fl + 0.5 * fb
    if tv > 0.3:
        fr['no_caption'] = True
    return fr


SCENES = {
    'hook': dict(fn=s_hook, cap_y=1380), 'ship': dict(fn=s_ship, cap_y=1420), 'fog': dict(fn=s_fog, cap_y=1420),
    'norfolk': dict(fn=s_norfolk, cap_y=1420), 'crew': dict(fn=s_crew, cap_y=1450), 'letters': dict(fn=s_letters, cap_y=1520),
    'navy': dict(fn=s_navy, cap_y=1520), 'degauss': dict(fn=s_degauss, cap_y=1420), 'end': dict(fn=s_end, cap_y=1420),
}
