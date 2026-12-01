"""The shots of The Hat Man. Each scene function gets (t, x, gt) and returns a frame description:
dict(items, cam, lights, env, adds, post). t: seconds into the scene; x.T / x.E: line starts / ends in the scene."""
import paths  # noqa: F401  (../conspiracy-kit and the sibling props on sys.path)
import math
import numpy as np
from glr import T, R3, S, euler
from kit_shots import *          # noqa: F401,F403  (room, man, cameras, easing)
import kit_shots as KS
from poses import G
import man
import layout as L

bind(L)
GLOBAL = KS.GLOBAL
BR = L.BEDROOM


def bpt(p):
    return BR + np.asarray(p, float)


BED_PARTS = [('b_floor', dict(spec=0.25, shin=25)), ('b_ceiling', {}), ('b_wall', {}), ('b_trim', dict(spec=0.2)), ('b_hall', {}),
             ('b_door', dict(spec=0.1)), ('b_winframe', dict(spec=0.3)), ('b_curtain', {}), ('b_bedframe', dict(spec=0.2)),
             ('b_mattress', {}), ('b_pillow', {}), ('b_head', dict(spec=0.1)), ('b_hair', {}), ('b_blanket', dict(spec=0.05)),
             ('b_stand', dict(spec=0.2)), ('b_clock', dict(spec=0.3)), ('b_lamp', {}), ('b_wardrobe', dict(spec=0.15)),
             ('b_wardtrim', {}), ('b_rug', {}), ('b_frame', {}), ('b_picture', dict(spec=0.6, shin=40))]


def bedroom_items(sleeper=True, clock=1.0, sky=1.0):
    its = [(n, np.eye(4), dict(m)) for n, m in BED_PARTS if sleeper or n not in ('b_head', 'b_hair')]
    its.append(('b_clockface', np.eye(4), dict(tex='clockface', tmode=2, temit=1.4 * clock, cast=False)))
    its.append(('b_outside', np.eye(4), dict(tex='nightsky', tmode=2, temit=0.9 * sky, cast=False)))
    return its


MOON_POS = bpt((L.WINDOW['x'] - 0.3, -5.8, 4.0))
MOON_TGT = bpt((0.65, 0.9, 0.15))
WIN_C = bpt((L.WINDOW['x'], -2.2, (L.WINDOW['z0'] + L.WINDOW['z1']) / 2))


def bed_lights(moon=1.0, clock=1.0, hall=1.0, corner=1.0, fill=1.0, face=0.0, face_pos=None):
    d = MOON_TGT - MOON_POS
    out = [dict(type='spot', pos=tuple(MOON_POS), dir=tuple(d), col=(0.55, 0.68, 1.0), energy=30.0 * moon, outer=22, inner=12,
                range=18, shadow=True, soft=2.2, sh_fov=50, sh_near=1.0, sh_far=14, spec=0.5),
            dict(type='point', pos=tuple(bpt((1.75, 2.0, 2.25))), col=(0.32, 0.42, 0.85), energy=0.55 * corner, range=2.8, spec=0.0),
            dict(type='point', pos=tuple(bpt((0.50, -1.80, 0.66))), col=(1.0, 0.08, 0.04), energy=0.06 * clock, range=1.3, spec=0.3),
            dict(type='point', pos=tuple(bpt((3.4, 0.2, 2.2))), col=(1.0, 0.68, 0.38), energy=1.6 * hall, range=4.0, spec=0.0),
            dict(type='point', pos=tuple(bpt((0.0, -0.4, 2.3))), col=(0.30, 0.38, 0.62), energy=0.16 * fill, range=5.0, spec=0.0)]
    if face > 0 and face_pos is not None:
        out.append(dict(type='point', pos=tuple(face_pos), col=(0.55, 0.65, 0.95), energy=0.35 * face, range=1.6, spec=0.3))
    return out


BED_ENV = dict(amb_top=(0.007, 0.009, 0.016), amb_bot=(0.002, 0.002, 0.003), fog_col=(0.003, 0.004, 0.008), fog_d=0.03)


def axis_M(apex, direction, radius, length):
    """Model matrix putting the beam cone's apex at `apex`, opening along `direction`."""
    d = np.asarray(direction, float); d /= np.linalg.norm(d)
    z = -d
    a = np.array([0, 0, 1.0]) if abs(z[2]) < 0.9 else np.array([1.0, 0, 0])
    x = np.cross(a, z); x /= np.linalg.norm(x); y = np.cross(z, x)
    return T(apex) @ R3(np.stack([x, y, z], 1)) @ S((radius, radius, length))


_MOTES = None


def moon_adds(c, amt=1.0):
    global _MOTES
    if _MOTES is None:
        g = np.random.default_rng(9)
        _MOTES = dict(u=g.random(90), v=g.normal(0, 1, (90, 2)), ph=g.uniform(0, 6.3, 90), b=g.uniform(0.3, 1.0, 90))
    d = MOON_TGT - MOON_POS; d /= np.linalg.norm(d)
    win = WIN_C
    gt = GLOBAL.get('gt', 0.0)
    u = (_MOTES['u'] + 0.004 * gt) % 1.0
    P = win + d[None] * (0.3 + 2.4 * u)[:, None]
    side = np.cross(d, [0, 0, 1.0]); side /= np.linalg.norm(side); up = np.cross(side, d)
    P += side[None] * (_MOTES['v'][:, 0] * 0.22)[:, None] + up[None] * (_MOTES['v'][:, 1] * 0.22 + 0.03 * np.sin(gt * 0.4 + _MOTES['ph']))[:, None]
    KS.motes('bdust', P, c['eye'], 0.004, _MOTES['b'] * 0.7)
    return [('beam', axis_M(win - d * 0.4, d, 0.75, 4.2), dict(amode=0, col=(0.5, 0.65, 1.0), int=0.10 * amt)),
            ('bdust', np.eye(4), dict(amode=2, col=(0.6, 0.75, 1.0), int=0.6 * amt))]


def hatman(t, gt, root=(1.35, 1.55, 0.0), yaw=-28.0, tilt=0.0, keys=None, life=0.35, head=(4, 0, 0)):
    """Our man in the bedroom; `tilt` leans the whole figure forward from the feet (degrees)."""
    base = T(bpt(root)) @ R3(euler(0, 0, math.radians(yaw)) @ euler(math.radians(tilt), 0, 0))
    keys = keys or [(0, dict(head=head))]
    return KS.man_items(t, gt, keys, life=life, base=base)


def bed_frame(c, items, post=None, adds=True, **lk):
    """A bedroom frame; lk goes to bed_lights."""
    p = dict(exposure=1.25, vignette=0.75, grain=0.03, bloom=0.45, shadow_tint=(0.9, 1.0, 1.15))
    p.update(post or {})
    return dict(items=items, cam=c, lights=bed_lights(**lk), env=BED_ENV, adds=moon_adds(c) if adds else [], post=p)


# ------------------------------------------------------------------ scenes
def s_hook(t, x, gt):
    keys = [(0, dict(head=(20, -6, 0))), (x.T[1] - 0.3, dict(head=(-1, 0, 0), dur=0.7)),
            (x.T[3] - 0.15, dict(head=(-6, 0, 6), dur=0.45)),
            (x.T[4] - 0.1, dict(head=(-4, 0, 0), dur=0.5))]
    return shot_hook(t, x, gt, keys)


def s_name(t, x, gt):
    return shot_board(t, x, gt, 'p_sketch', (-0.30, -1.9, 0.10), (-0.04, -1.05, 0.02))


def s_bed(t, x, gt):
    GLOBAL['gt'] = gt
    k = eio(t / x.dur)
    eye = bpt(lerp((1.92, 2.12, 2.20), (1.86, 2.02, 2.12), k))
    tgt = bpt(lerp((-0.25, -1.30, 0.80), (-0.40, -1.55, 0.85), k))
    c = cam(eye, tgt, 40, t, 0.002)
    items = bedroom_items() + hatman(t, gt, root=(1.02, 1.02, 0.0), yaw=-32.0, head=(10, 0, 0))
    return bed_frame(c, items, dict(dof=2.2, focus=dist(c, bpt((-0.45, -1.5, 0.7)))))


EYE = bpt(L.HEAD_ON_PILLOW + np.array([0.0, 0.03, 0.08]))
MAN_HEAD = bpt((1.35, 1.55, 1.66))


def saccade(t, marks):
    """Gaze offsets that jump between targets at the given times (fast eased moves, like eyes)."""
    p = np.asarray(marks[0][1], float)
    for tm, off in marks[1:]:
        p = p + (np.asarray(off, float) - p) * ease((t - tm) / 0.12)
    return p


def pov_cam(t, tgt, fov=52, breathe=1.0):
    b = 0.004 * breathe * math.sin(2 * math.pi * 0.25 * t)
    return dict(eye=tuple(EYE + np.array([0, 0, b])), target=tuple(tgt), fov=fov)


def s_pov(t, x, gt):
    GLOBAL['gt'] = gt
    foot = bpt((-0.2, 0.6, 0.9))
    door = bpt((1.9, 0.3, 1.2))
    off = saccade(t, [(0, foot - MAN_HEAD), (x.T[1] + 0.1, door - MAN_HEAD),
                      (x.T[2] + 0.2, bpt((-0.9, 1.6, 1.4)) - MAN_HEAD), (x.T[3] - 0.05, (0, 0, -0.12))])
    fov = 52 - 10 * ease((t - x.T[3]) / 1.5)
    c = pov_cam(t, MAN_HEAD + off, fov)
    items = bedroom_items(sleeper=False) + hatman(t, gt)
    return bed_frame(c, items, dict(dof=2.0, focus=dist(c, MAN_HEAD), vignette=0.95, exposure=1.3))


def s_stat(t, x, gt):
    return shot_board(t, x, gt, 'p_stat', (-0.30, -1.9, 0.06), (-0.04, -0.92, 0.02))


def s_crt(t, x, gt):
    def uvx(tt):
        s = (2.0 / 3.0) * eio(min(1.0, tt / max(x.T[3] + 0.6, 0.1)))
        return (s, 0.0, 1.0 / 3.0, 1.0)
    return shot_crt(t, x, gt, 1.35, 0.80, uvx=uvx)


def s_dream(t, x, gt):
    GLOBAL['gt'] = gt
    root = (-0.40, 0.32, 0.0)
    head = bpt((root[0], root[1], 1.62))
    c = pov_cam(t, head + np.array([0.0, 0.0, -0.18 + 0.08 * eio(t / x.dur)]), 46)
    items = bedroom_items(sleeper=False) + hatman(t, gt, root=root, yaw=0.0, life=0.3, head=(14, 0, 0))
    gl = 0.16 * (0.5 + 0.5 * math.sin(gt * 9.0)) * (1.0 if int(gt * 3) % 2 == 0 else 0.25)
    return bed_frame(c, items, dict(dof=2.0, focus=dist(c, head), vignette=1.0, exposure=1.35, glitch=gl), face=1.2,
                     face_pos=head + np.array([0.0, -0.9, -0.3]))


def s_online(t, x, gt):
    return shot_phone(t, x, gt, scroll_fn=lambda tt: 0.18 * ease(tt / max(x.dur, 0.1)))


def s_names(t, x, gt):
    return shot_board_lines(t, x, gt, ['p_map', 'p_names'], dist_=1.10)


def s_why(t, x, gt):
    keys = [(0, {}), (x.T[0] - 0.1, dict(G['small_shrug'], head=(-3, 0, 12), dur=0.45)),
            (x.T[1] - 0.05, dict(G['shrug'], dur=0.4))]
    return shot_talk(t, x, gt, keys, near=False)


def s_end(t, x, gt):
    GLOBAL['gt'] = gt
    t_glide = x.T[3] - 0.25
    g = eio((t - t_glide) / 1.6)
    lean = eio((t - t_glide - 0.7) / 1.4)
    end_root = np.array([0.76, -1.72, 0.0])
    root = lerp((1.35, 1.55, 0.0), end_root, g)
    yaw = lerp(-28.0, -90.0, ease((t - t_glide) / 1.1))
    tilt = 30.0 * lean
    roll = 10.0 * ease((t - t_glide - 1.9) / 0.8)
    hd = (6 + 24 * lean, 0, roll)
    Rz = euler(0, 0, math.radians(yaw))
    f = Rz @ np.array([0.0, -1.0, 0.0])
    mhead = bpt(root) + f * (1.66 * math.sin(math.radians(tilt))) + np.array([0, 0, 1.66 * math.cos(math.radians(tilt))])
    look = saccade(t, [(0, bpt((-0.2, 0.6, 0.9))), (x.T[1] + 0.05, bpt((1.9, 0.3, 1.2))), (x.T[2] + 0.25, MAN_HEAD + np.array([0, 0, -0.1]))])
    tgt = look + (mhead - look) * ease((t - t_glide) / 0.9)
    c = pov_cam(t, tgt, 52 - 4 * lean, breathe=1.0 + 1.5 * g)
    items = bedroom_items(sleeper=False) + hatman(t, gt, root=tuple(root), yaw=yaw, tilt=tilt, life=0.3, head=hd)
    moon = 1.0 - 0.7 * ease((t - x.E[3] - 0.6) / 1.0)
    return bed_frame(c, items, dict(dof=2.0, focus=dist(c, mhead), vignette=0.95 + 0.25 * lean, exposure=1.3), moon=moon,
                     face=lean, face_pos=EYE + np.array([0.10, 0.05, 0.25]))


SCENES = {
    'hook': dict(fn=s_hook, cap_y=1380), 'name': dict(fn=s_name, cap_y=1500), 'bed': dict(fn=s_bed, cap_y=1420),
    'pov': dict(fn=s_pov, cap_y=1420), 'stat': dict(fn=s_stat, cap_y=1500), 'crt': dict(fn=s_crt, cap_y=1450),
    'dream': dict(fn=s_dream, cap_y=1420), 'names': dict(fn=s_names, cap_y=1500), 'online': dict(fn=s_online, cap_y=1500),
    'why': dict(fn=s_why, cap_y=1420),
    'end': dict(fn=s_end, cap_y=1420),
}
