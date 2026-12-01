"""The shots of Phantom Time. Each scene function gets (t, x, gt) and returns a frame description:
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
HA, CO, SC, TW, PG, SP = L.HALL, L.COURT, L.SCRIPT, L.TOWN, L.PAGODA, L.STUMP
INDOOR = dict(amb_top=(0.05, 0.045, 0.04), amb_bot=(0.015, 0.012, 0.01), fog_col=(0.02, 0.018, 0.015), fog_d=0.02, fog_h=900.0, bg=(0, 0, 0))


def parts(prefix, mats=None):
    mats = mats or {}
    return [(nm, np.eye(4), mats.get(nm, dict(spec=0.2, shin=20))) for nm in GLOBAL['parts'] if nm.startswith(prefix)]


def beam_M(pos, target, half_deg, length):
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


def s_claim(t, x, gt):
    d = lerp(1.1, 1.75, eio((t - x.T[1] + 0.15) / 0.5))
    return shot_board_lines(t, x, gt, ['p_claim', 'p_timeline', 'p_timeline'], dist_=d)


def s_throne(t, x, gt):
    k = eio(t / x.dur)
    eye = HA + lerp((0.6, -6.5, 1.7), (0.3, 1.2, 1.9), k)
    tgt = HA + lerp((0.0, 6.0, 2.2), (0.0, 6.5, 3.4), eio((t - x.T[2] + 0.4) / 1.2) * 0.8)
    c = cam(eye, tgt, 40, t, 0.004)
    fl = 0.9 + 0.1 * math.sin(gt * 13) * math.sin(gt * 4.7)
    items = parts('h_', {'h_plaque': dict(tex='plaque', spec=0.4), 'h_floor': dict(spec=0.6, shin=50)})
    cpos = [HA + np.array([x_, y_, 1.42]) for x_, y_ in ((-2.6, 5.2), (2.6, 5.2), (-2.2, 4.6), (2.2, 4.6))]
    lights = [dict(type='point', pos=tuple(p + [0, 0, 0.1]), col=(1.0, 0.7, 0.4), energy=2.0 * fl, range=9, spec=0.4) for p in cpos]
    lights += [spot(HA + np.array([0.0, 2.0, 8.5]), HA + np.array([0.0, 6.2, 1.5]), col=(1.0, 0.9, 0.75), energy=4.0, outer=34, inner=16, range=14,
                    shadow=True, soft=2.0, sh_fov=74, sh_near=0.2, sh_far=14, spec=0.5)]
    adds = [('quad', billboard(p + np.array([0, 0, 0.06]), c['eye'], 0.35), dict(amode=1, col=(1.0, 0.7, 0.35), int=1.2 * fl)) for p in cpos]
    adds.append(('beam', beam_M(HA + np.array([0.0, 2.0, 8.5]), HA + np.array([0.0, 6.2, 1.5]), 16, 8.0), dict(amode=0, col=(1.0, 0.9, 0.7), int=0.03)))
    return dict(items=items, cam=c, lights=lights, env=INDOOR, adds=adds, post=dict(dof=3.0, focus=dist(c, tgt), exposure=1.2, vignette=0.6,
                                                                                   grain=0.026, bloom=0.5))


def s_statue(t, x, gt):
    t_b = x.T[1] + 0.05                   # "Invented.": it shatters
    u = t - t_b
    k = eio(t / x.dur)
    eye = CO + lerp((2.0, -9.0, 2.6), (1.4, -7.4, 2.8), k)
    tgt = CO + np.array([0.0, 0.0, 3.6])
    c = cam(eye, tgt, 40, t, 0.004 + (0.03 * math.exp(-u / 0.3) if u > 0 else 0.0))
    items = parts('c_', {'c_court': dict(spec=0.2)})
    if u <= 0:
        items.append(('statue', np.eye(4), dict(spec=0.3, shin=20)))
    else:
        d = man.explode(GLOBAL['parts']['statue'], 26.0 * ease(u / 0.9) + 2.0 * u, seed=4, swirl=0.08)
        P = d['pos'].reshape(-1, 3, 3)
        P[:, :, 2] -= 4.9 * max(0.0, u - 0.25) ** 2 * 0.5
        P[:, :, 2] = np.maximum(P[:, :, 2], 0.02)
        d['pos'] = P.reshape(-1, 3).astype(np.float32)
        GLOBAL['R'].set_dynamic('statue_x', d)
        items.append(('statue_x', np.eye(4), dict(spec=0.3, shin=20)))
    adds = []
    if u > 0:
        adds.append(('quad', billboard(CO + np.array([0, 0, 3.8]), c['eye'], 5.0 + 6.0 * u), dict(amode=1, col=(0.9, 0.85, 0.75), int=0.5 * math.exp(-u / 0.4))))
    env = dict(amb_top=(0.28, 0.29, 0.31), amb_bot=(0.10, 0.10, 0.10), fog_col=(0.70, 0.70, 0.72), fog_d=0.002, fog_h=900.0)
    return dict(items=items, cam=c,
                lights=[dict(type='dir', dir=(-0.4, 0.6, -0.7), col=(1.0, 0.95, 0.88), energy=1.4, spec=0.6),
                        dict(type='dir', dir=(0.4, -0.3, 0.4), col=(0.5, 0.55, 0.6), energy=0.3)], env=dict(env, bg=(0.62, 0.66, 0.70)),
                adds=adds, post=dict(exposure=1.05, vignette=0.5, grain=0.022, bloom=0.35))


def s_monk(t, x, gt):
    k = eio(t / x.dur)
    book = SC + np.array([0.0, 1.6, 1.12])
    if t < x.T[1] - 0.2:
        eye = SC + lerp((2.4, 0.5, 1.8), (1.8, 0.75, 1.68), k)
        tgt = SC + np.array([0.15, 1.2, 1.25])
    else:
        v = eio((t - x.T[1] + 0.2) / 1.0)
        eye = lerp(SC + np.array([1.8, 0.75, 1.68]), book + np.array([0.30, -0.32, 0.52]), v)
        tgt = lerp(SC + np.array([0.15, 1.2, 1.25]), book + np.array([0.10, 0.0, 0.0]), v)
    c = cam(eye, tgt, 40, t, 0.003)
    c['near'] = 0.02
    fl = 0.85 + 0.15 * math.sin(gt * 11) * math.sin(gt * 3.7)
    items = parts('s_', {'s_book': dict(tex='book', spec=0.1), 's_window': dict(emit=(1.4, 1.35, 1.2)), 's_flame': dict(emit=(3.0 * fl, 2.0 * fl, 0.8 * fl))})
    flame = SC + np.array([0.5, 1.45, 1.38])
    lights = [dict(type='point', pos=tuple(flame + [0, 0, 0.05]), col=(1.0, 0.68, 0.35), energy=1.4 * fl, range=5, spec=0.4),
              spot(SC + np.array([1.4, 3.3, 2.4]), SC + np.array([0.2, 1.0, 0.6]), col=(0.9, 0.92, 1.0), energy=2.2, outer=22, inner=10, range=8,
                   shadow=True, soft=2.0, sh_fov=50, sh_near=0.1, sh_far=8, spec=0.3)]
    adds = [('quad', billboard(flame, c['eye'], 0.14), dict(amode=1, col=(1.0, 0.7, 0.35), int=0.8 * fl)),
            ('beam', beam_M(SC + np.array([1.4, 3.1, 2.4]), SC + np.array([0.2, 1.0, 0.4]), 10, 3.6), dict(amode=0, col=(0.9, 0.92, 1.0), int=0.05))]
    return dict(items=items, cam=c, lights=lights, env=INDOOR, adds=adds, post=dict(dof=3.0, focus=dist(c, tgt), exposure=1.25, vignette=0.6,
                                                                                   grain=0.026, bloom=0.5))


def s_proof(t, x, gt):
    return shot_board_lines(t, x, gt, ['n_proof', 'p_ruins', 'p_calendar'], dist_=0.95 if t > x.T[1] - 0.2 else 0.55)


COMET_PASSES = [((-0.22, 0.50), (-0.5, 0.45)), ((0.24, 0.72), (0.6, 0.45)), ((-0.05, 0.95), (-0.6, 0.6))]


def comet_adds(c, head, tail_dir, inten):
    tail_end = head + tail_dir * 260.0
    return [('quad', billboard(head, c['eye'], 26.0), dict(amode=1, col=(0.85, 0.95, 1.0), int=1.6 * inten)),
            ('quad', billboard(head, c['eye'], 70.0), dict(amode=1, col=(0.5, 0.7, 1.0), int=0.35 * inten)),
            ('beam', beam_M(head - tail_dir * 4.0, tail_end, 9, 260.0), dict(amode=0, col=(0.6, 0.8, 1.0), int=0.16 * inten)),
            ('beam', beam_M(head - tail_dir * 2.0, tail_end + np.array([0, 0, 30.0]), 4, 230.0), dict(amode=0, col=(0.9, 0.95, 1.0), int=0.16 * inten))]


def s_sky(t, x, gt):
    k = eio(t / x.dur)
    eye = TW + np.array([0.0, -20.0, 3.0])
    tgt = TW + np.array([0.0, 400.0, 260.0 + 30.0 * k])
    c = cam(eye, tgt, 50, t, 0.003)
    c['far'], c['near'] = 4000, 0.5
    items = [('t_ground', np.eye(4), dict(spec=0.1)), ('t_town', np.eye(4), dict(spec=0.1)), ('t_windows', np.eye(4), dict(emit=(1.3, 0.95, 0.5))),
             sky('t_sky'), sky('t_stars')]
    adds = []
    if t > x.T[1] - 0.1:
        if t < x.T[2] - 0.1:
            i, f = 0, ease((t - x.T[1] + 0.1) / 0.8)
        else:
            seg = (x.dur - x.T[2] + 0.1) / 3.0
            i = min(2, int((t - x.T[2] + 0.1) / seg))
            f = 1.0
        (hx, hz), (tx, tz) = COMET_PASSES[i]
        drift = (t % 3.0) * 0.004
        head = TW + np.array([hx * 400.0 + drift * 400, 700.0, 160.0 + hz * 600.0])
        tail = np.array([tx, 0.15, tz]); tail /= np.linalg.norm(tail)
        adds = comet_adds(c, head, tail, f)
    lights = [dict(type='dir', dir=(0.2, 0.6, -0.7), col=(0.5, 0.6, 0.85), energy=0.3, spec=0.3)]
    return dict(items=items, cam=c, lights=lights, env=dict(amb_top=(0.02, 0.025, 0.045), amb_bot=(0.006, 0.007, 0.01), fog_col=(0.02, 0.025, 0.04),
                                                             fog_d=0.002, fog_h=900.0),
                adds=adds, post=dict(exposure=1.3, vignette=0.55, grain=0.026, bloom=0.7))


def s_tang(t, x, gt):
    if t >= x.T[2] - 0.15:
        s = type('Sub', (), {})()
        s.off = x.T[2] - 0.15
        s.T = [v - s.off for v in x.T[2:]]; s.E = [v - s.off for v in x.E[2:]]; s.dur = x.dur - s.off
        return shot_board_lines(t - s.off, s, gt, ['p_tang'], dist_=1.0)
    k = eio(t / x.T[2])
    eye = PG + lerp((6.0, -24.0, 2.0), (3.0, -6.0, 2.6), k)
    tgt = PG + np.array([0.0, 40.0, 14.0])
    c = cam(eye, tgt, 44, t, 0.004)
    c['far'], c['near'] = 4000, 0.3
    items = parts('p_', {'p_ground': dict(spec=0.2)})
    items = [it for it in items if it[0] != 'p_sky'] + [sky('p_sky')]
    return dict(items=items, cam=c, lights=[dict(type='dir', dir=(-0.5, -1.0, -0.25), col=(1.0, 0.62, 0.36), energy=1.3, spec=0.5),
                                            dict(type='dir', dir=(0.3, 0.5, -0.8), col=(0.45, 0.45, 0.65), energy=0.35)],
                env=dict(amb_top=(0.22, 0.17, 0.20), amb_bot=(0.07, 0.05, 0.05), fog_col=(0.60, 0.42, 0.36), fog_d=0.0035, fog_h=900.0),
                adds=[], post=dict(exposure=1.1, vignette=0.5, grain=0.022, bloom=0.5))


def s_rings(t, x, gt):
    k = eio(t / x.dur)
    top = SP + np.array([0.0, 0.0, 0.70 + float(np.asarray(0.4 * _noise0()))])
    eye = top + lerp((-1.2, -2.2, 1.6), (-0.15, -0.9, 1.15), k)
    c = cam(eye, top + lerp((0, 0.3, 0), (0.25, 0.1, 0), k), 40, t, 0.003)
    c['near'] = 0.05
    items = parts('r_', {'r_top': dict(tex='rings', spec=0.1)})
    items = [it for it in items if it[0] != 'r_sky'] + [sky('r_sky')]
    return dict(items=items, cam=c, lights=[dict(type='dir', dir=(-0.4, 0.5, -0.75), col=(1.0, 0.95, 0.85), energy=1.5, spec=0.4),
                                            dict(type='dir', dir=(0.4, -0.3, 0.5), col=(0.5, 0.55, 0.6), energy=0.25)],
                env=dict(amb_top=(0.25, 0.27, 0.30), amb_bot=(0.08, 0.09, 0.07), fog_col=(0.65, 0.72, 0.78), fog_d=0.006, fog_h=900.0),
                adds=[], post=dict(dof=2.0, focus=dist(c, top), exposure=1.05, vignette=0.5, grain=0.022, bloom=0.3))


def _noise0():
    import kit_sets as KS
    return KS.noise2(np.array(0.0), np.array(0.0), 9)


# ------------------------------------------------------------------ the ending: the calendar turns to 1729
def item_centre(name):
    x_, z_ = L.ITEMS[name][0], L.ITEMS[name][1]
    return np.array([x_, L.CORK_Y - 0.01, z_])


def s_end(t, x, gt):
    t_f = x.E[1] + 0.35                   # the calendar flips from 2026 to 1729
    tf = t - t_f
    keys = [(0, {}), (x.T[0] + 0.1, dict(G['small_shrug'], head=(0, 0, 5), dur=0.4)),
            (x.T[1] + 0.05, dict(G['explain_R'], head=(2, -4, 0), dur=0.45)),
            (t_f + 0.2, dict(R=man.REST['R'], L=man.REST['L'], head=(4, 34, 0), dur=0.8))]
    k = eio(min(t, x.T[1]) / max(x.T[1], 0.1))
    eye = lerp((0.10, -1.85, 1.50), (0.06, -1.60, 1.52), k)
    tgt = np.array([0.0, 0.0, 1.45])
    cc = item_centre('p_year')
    u = eio((t - x.T[1] + 0.1) / 1.3)
    eye = lerp(eye, cc + np.array([-0.18, -0.95, 0.02]), u)
    tgt = lerp(tgt, cc, u)
    v = eio((tf - 0.9) / 1.8)
    eye = lerp(eye, (0.85, -2.15, 1.58), v)
    tgt = lerp(tgt, (0.30, 0.5, 1.48), v)
    c = cam(eye, tgt, 36 - 4 * u + 6 * v, t, 0.003)
    tex_over, item_M = {}, {}
    if tf > 0.0:
        p = min(1.0, tf / 0.45)
        sy = abs(math.cos(math.pi * p))
        if p >= 0.5:
            tex_over['p_year'] = 'year1729'
        top = cc + np.array([0, 0, L.ITEMS['p_year'][3] / 2])
        item_M['p_year'] = T(top) @ S((1.0, 1.0, max(sy, 0.02))) @ T(-top)
    candle = 1.0
    if tf > 0.5:
        candle = 0.55 + 0.25 * math.sin(gt * 13) * math.sin(gt * 5.3) + 0.1 * math.sin(gt * 29)
    fr = room_frame(t, gt, c, keys, dict(dof=6 * (1 - u) + 3 * u, focus=dist(c, tgt if v < 0.5 else HEADC)), bulb=candle,
                    crt=0.0 if tf > 0.5 else 1.0, tex_over=tex_over, item_M=item_M,
                    bulb_col=(9.0, 5.2, 2.0) if tf > 0.5 else (9.0, 6.5, 3.6))
    if tf > 0.3:
        fr['no_caption'] = True
    if tf > 0.5:
        fr['post']['exposure'] = 0.95
    return fr


SCENES = {
    'hook': dict(fn=s_hook, cap_y=1380), 'claim': dict(fn=s_claim, cap_y=1520), 'throne': dict(fn=s_throne, cap_y=1420),
    'statue': dict(fn=s_statue, cap_y=1420), 'monk': dict(fn=s_monk, cap_y=1420), 'proof': dict(fn=s_proof, cap_y=1500),
    'sky': dict(fn=s_sky, cap_y=1420), 'tang': dict(fn=s_tang, cap_y=1450), 'rings': dict(fn=s_rings, cap_y=1420),
    'end': dict(fn=s_end, cap_y=1420),
}
