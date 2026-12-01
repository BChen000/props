"""The shots of MKUltra. Each scene function gets (t, x, gt) and returns a frame description:
dict(items, cam, lights, env, adds, post[, post_fn]). t: seconds into the scene; x.T / x.E: line starts / ends in the scene."""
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
LB, BR, HT, AL, AR = L.LAB, L.BAR, L.HOTEL, L.ALLEY, L.ARCHIVE
GL = BR + L.GLASS                       # the cocktail glass (base of its foot)
DROP_TIP = GL + np.array([0.0, 0.0, 0.235])
LIQ_Z = 0.158                            # the liquid surface, above the glass foot


class Sub:
    """The lines of scene context x from line i0 on, as their own context starting `lead` s before line i0."""
    def __init__(self, x, i0, lead=0.15):
        self.off = x.T[i0] - lead
        self.T = [v - self.off for v in x.T[i0:]]
        self.E = [v - self.off for v in x.E[i0:]]
        self.dur = x.dur - self.off


def parts(prefix, mats=None):
    mats = mats or {}
    return [(nm, np.eye(4), mats.get(nm, dict(spec=0.3, shin=20))) for nm in GLOBAL['parts'] if nm.startswith(prefix)]


def beam_M(pos, target, half_deg, length):
    d = np.asarray(target, float) - np.asarray(pos, float)
    d /= np.linalg.norm(d)
    z = -d
    xa = np.cross((0.0, 0.0, 1.0) if abs(z[2]) < 0.95 else (1.0, 0.0, 0.0), z); xa /= np.linalg.norm(xa)
    ya = np.cross(z, xa)
    R = np.eye(4); R[:3, 0], R[:3, 1], R[:3, 2] = xa, ya, z
    r = length * math.tan(math.radians(half_deg))
    return T(pos) @ R @ S((r, r, length))


INDOOR = dict(amb_top=(0.05, 0.05, 0.05), amb_bot=(0.015, 0.015, 0.015), fog_col=(0.02, 0.02, 0.02), fog_d=0.02, fog_h=900.0, bg=(0, 0, 0))


# ------------------------------------------------------------------ scenes
def s_hook(t, x, gt):
    return shot_hook(t, x, gt)


def s_name(t, x, gt):
    return shot_board(t, x, gt, 'p_mk', (-0.25, -1.75, 0.0), (-0.03, -1.32, 0.0), aim0=(-0.10, 0, -0.02))


def s_start(t, x, gt):
    k = eio(t / x.dur)
    eye = LB + lerp((-1.9, 0.6, 1.75), (-0.05, 1.75, 1.36), k)
    tgt = LB + lerp((-0.8, 3.0, 1.05), (0.25, 2.9, 1.12), k)
    c = cam(eye, tgt, 40, t, 0.003)
    c['near'] = 0.02
    fl = 0.25 if (0.4 < (gt % 3.1) < 0.47 or 1.9 < (gt % 3.1) < 1.94) else 1.0
    items = parts('lab_', {'lab_lamp': dict(emit=(1.6 * fl, 1.6 * fl, 1.5 * fl)), 'lab_clock': dict(tex='clockface'),
                           'lab_label': dict(tex='bottlelabel'), 'lab_floor': dict(spec=0.5, shin=40),
                           'lab_clear': dict(spec=1.4, shin=80), 'lab_amber': dict(spec=1.2, shin=70), 'lab_green': dict(spec=1.2, shin=70),
                           'lab_lsd': dict(spec=1.4, shin=80)})
    lights = [spot(LB + np.array([0.0, 2.2, 3.1]), LB + np.array([0.0, 2.6, 0.9]), col=(0.92, 1.0, 0.95), energy=2.2 * fl, outer=70, inner=40,
                   range=8, shadow=True, soft=2.5, sh_fov=146, sh_near=0.1, sh_far=8, spec=0.8),
              dict(type='point', pos=tuple(LB + [0.0, 0.0, 2.6]), col=(0.85, 0.95, 0.9), energy=1.0 * fl, range=8, spec=0.2)]
    env = dict(INDOOR, amb_top=(0.07, 0.08, 0.075))
    return dict(items=items, cam=c, lights=lights, env=env, adds=[], post=dict(dof=3.0, focus=dist(c, tgt), exposure=1.15, vignette=0.55,
                                                                             grain=0.026, bloom=0.4))


def liquid_mesh(t_hit, t, n=22):
    """The cocktail's surface: a disc of radius 0.055 with rings spreading from the drop after t_hit."""
    rs = np.linspace(0, 0.055, 9)
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    Rr, A = np.meshgrid(rs, a, indexing='ij')
    u = t - t_hit
    Z = np.zeros_like(Rr)
    if u > 0:
        Z = 0.0025 * np.exp(-u / 0.9) * np.sin(2 * math.pi * (Rr / 0.012 - u * 2.2)) * (Rr < u * 0.03 + 0.004)
    P = np.stack([Rr * np.cos(A), Rr * np.sin(A), Z], -1)
    tris = []
    for i in range(len(rs) - 1):
        for j in range(n):
            j2 = (j + 1) % n
            tris += [(P[i, j], P[i + 1, j], P[i + 1, j2]), (P[i, j], P[i + 1, j2], P[i, j2])]
    T3 = np.array(tris)
    nn = np.cross(T3[:, 1] - T3[:, 0], T3[:, 2] - T3[:, 0]); nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-12)
    nn *= np.sign(nn[:, 2:3] + 1e-9)
    pos = T3.reshape(-1, 3).astype(np.float32)
    return dict(pos=pos, nrm=np.repeat(nn, 3, 0).astype(np.float32), uv=np.zeros((len(pos), 2), np.float32),
                col=np.tile(np.array([[0.80, 0.55, 0.22]], np.float32), (len(pos), 1)))


def bar_items(lamps=1.0):
    its = parts('bar_', {'bar_glow': dict(emit=(1.2 * lamps, 0.75 * lamps, 0.35 * lamps)), 'bar_lamps': dict(emit=(1.8 * lamps, 1.3 * lamps, 0.7 * lamps)),
                         'bar_top': dict(spec=1.0, shin=60), 'bar_bottles0': dict(spec=1.3, shin=80), 'bar_bottles1': dict(spec=1.3, shin=80),
                         'bar_bottles2': dict(spec=1.3, shin=80)})
    return its + [('glass', np.eye(4), dict(spec=1.5, shin=90))]


def bar_lights():
    return [spot(BR + np.array([x, 1.25, 2.5]), BR + np.array([x, 1.2, 1.0]), col=(1.0, 0.72, 0.42), energy=1.4, outer=48, inner=24, range=5,
                 spec=0.8) for x in (-2.0, 0.0, 2.0)] + [dict(type='point', pos=tuple(BR + [0, 3.0, 1.8]), col=(1.0, 0.6, 0.3), energy=0.8, range=6),
                                                        dict(type='point', pos=tuple(BR + [1.0, -1.5, 2.0]), col=(0.5, 0.55, 0.8), energy=0.35, range=8)]


def s_lsd(t, x, gt):
    t_rel = x.T[0] + 0.35
    t_hit = t_rel + 0.13
    GLOBAL['R'].set_dynamic('liquid', liquid_mesh(t_hit, t))
    items = bar_items() + [('liquid', T(GL + np.array([0, 0, LIQ_Z])), dict(spec=1.6, shin=100))]
    tip = DROP_TIP
    items += [('dropper', T(tip), dict(spec=1.4, shin=90)), ('bulb', T(tip), dict(spec=0.5))]
    if t < t_rel:
        items.append(('drop', T(tip + np.array([0, 0, -0.004])), dict(spec=1.5, shin=100)))
    elif t < t_hit:
        z = 0.5 * 9.8 * (t - t_rel) ** 2
        items.append(('drop', T(tip + np.array([0, 0, -0.004 - z])), dict(spec=1.5, shin=100)))
    u = eio((t - x.T[1] + 0.25) / 1.6)
    eye = lerp(GL + np.array([0.12, -0.21, 0.30]), GL + np.array([1.10, -1.60, 0.50]), u)
    tgt = lerp(GL + np.array([0.0, 0.0, 0.195]), GL + np.array([-0.30, -0.15, 0.45]), u)
    c = cam(eye, tgt, 32 + 8 * u, t, 0.001)
    c['near'] = 0.01
    focus = dist(c, GL + np.array([0, 0, 0.17]))
    return dict(items=items, cam=c, lights=bar_lights(), env=dict(INDOOR, amb_top=(0.06, 0.04, 0.03)), adds=[],
                post=dict(dof=4.0 * (1 - u) + 2.0, focus=focus, exposure=1.15, vignette=0.55, grain=0.024, bloom=0.5))


def s_drinks(t, x, gt):
    if t >= x.T[1] - 0.15:
        s = Sub(x, 1)
        return shot_board_lines(t - s.off, s, gt, ['p_safe'], dist_=0.95)
    k = eio(t / x.dur)
    eye = BR + lerp((2.8, -3.6, 1.75), (2.2, -2.9, 1.6), k)
    c = cam(eye, BR + np.array([-0.6, 1.4, 1.15]), 42, t, 0.003)
    items = bar_items() + [('liquid', T(GL + np.array([0, 0, LIQ_Z])), dict(spec=1.6, shin=100))]
    GLOBAL['R'].set_dynamic('liquid', liquid_mesh(1e9, t))
    return dict(items=items, cam=c, lights=bar_lights(), env=dict(INDOOR, amb_top=(0.06, 0.04, 0.03)), adds=[],
                post=dict(dof=3.0, focus=dist(c, BR + np.array([-0.6, 1.2, 1.15])), exposure=1.15, vignette=0.55, grain=0.024, bloom=0.5))


def s_unis(t, x, gt):
    return shot_board(t, x, gt, 'p_unis', (0.25, -1.75, 0.02), (0.03, -1.28, 0.0), aim0=(0.10, 0, -0.02))


def curtain_mesh(gt, w=1.3, h=2.3, nu=8, nv=12):
    """A sheer curtain hanging from the open window's top edge and blowing out of it."""
    us, vs = np.linspace(-w / 2, w / 2, nu), np.linspace(0, 1, nv)
    U, Vv = np.meshgrid(us, vs, indexing='ij')
    out = (0.15 + 0.85 * Vv ** 1.2) * (1.1 + 0.35 * np.sin(gt * 1.7 + U * 3.0) + 0.15 * np.sin(gt * 3.1 + Vv * 4.0))
    X = U + 0.10 * Vv * np.sin(gt * 2.3 + Vv * 3.0)
    Y = -out
    Z = -Vv * h + 0.25 * Vv ** 2 * (0.6 + 0.3 * np.sin(gt * 1.3))
    P = np.stack([X, Y, Z], -1)
    tris = []
    for i in range(nu - 1):
        for j in range(nv - 1):
            a, b, c, d = P[i, j], P[i + 1, j], P[i + 1, j + 1], P[i, j + 1]
            tris += [(a, b, c), (a, c, d), (a, c, b), (a, d, c)]
    T3 = np.array(tris)
    nn = np.cross(T3[:, 1] - T3[:, 0], T3[:, 2] - T3[:, 0]); nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-12)
    pos = T3.reshape(-1, 3).astype(np.float32)
    return dict(pos=pos, nrm=np.repeat(nn, 3, 0).astype(np.float32), uv=np.zeros((len(pos), 2), np.float32),
                col=np.tile(np.array([[0.88, 0.87, 0.82]], np.float32), (len(pos), 1)))


def s_olson(t, x, gt):
    if t < x.T[1] - 0.15:
        return shot_board_lines(t, x, gt, ['p_olson'], dist_=1.05)
    s = Sub(x, 1)
    tt = t - s.off
    k = eio(tt / s.dur)
    win = HT + L.OPEN_WIN
    eye = HT + lerp((-13.0, -42.0, 1.7), (-8.0, -33.0, 1.9), k)
    tgt = lerp(HT + np.array([2.0, 0.0, 14.0]), win + np.array([0, -0.8, -0.3]), eio(tt / (s.dur * 0.75)))
    c = cam(eye, tgt, 40 - 28 * eio((tt - 0.6) / (s.dur - 0.6)), tt, 0.02)
    c['far'], c['near'] = 3000, 0.5
    GLOBAL['R'].set_dynamic('curtain', curtain_mesh(gt))
    items = parts('h_', {'h_lit': dict(emit=(1.3, 1.0, 0.6)), 'h_nlit': dict(emit=(1.1, 0.85, 0.5)), 'h_heads': dict(emit=(2.0, 1.7, 1.1)),
                         'h_street': dict(spec=1.2, shin=60), 'h_car': dict(spec=1.0, shin=60), 'h_carglass': dict(spec=1.5, shin=90)})
    items = [it for it in items if it[0] != 'h_sky'] + [sky('h_sky'), ('curtain', T(win + np.array([0, 0.75, 0.80])), dict(spec=0.2, cast=False, emit=(0.35, 0.32, 0.26)))]
    lights = [dict(type='point', pos=tuple(win + [0, 1.2, 0.3]), col=(1.0, 0.80, 0.55), energy=30.0, range=6, spec=0.3),
              dict(type='dir', dir=(0.3, 0.6, -0.5), col=(0.35, 0.40, 0.6), energy=0.2, spec=0.6)]
    lights += [dict(type='point', pos=tuple(HT + [xx, -9.5, 5.8]), col=(1.0, 0.8, 0.5), energy=40.0, range=14, spec=0.8) for xx in (-30, -10, 10, 30)]
    adds = [('quad', billboard(HT + np.array([xx, -9.5, 6.1]), c['eye'], 2.2), dict(amode=1, col=(1.0, 0.8, 0.5), int=0.8)) for xx in (-30, -10, 10, 30)]
    env = dict(amb_top=(0.015, 0.015, 0.025), amb_bot=(0.008, 0.008, 0.01), fog_col=(0.05, 0.04, 0.06), fog_d=0.004, fog_h=900.0)
    adds.append(('quad', billboard(win + np.array([0, 0.3, 0.0]), c['eye'], 2.6), dict(amode=1, col=(1.0, 0.8, 0.5), int=0.35)))
    return dict(items=items, cam=c, lights=lights, env=env, adds=adds, post=dict(exposure=1.25, vignette=0.6, grain=0.028, bloom=0.55))


_EMB = None
PAPERS = [(0.0, 0.3, 1.3), (0.7, -0.2, 1.1), (1.4, 0.25, 1.5), (2.1, -0.3, 1.2), (2.8, 0.1, 1.4), (3.5, -0.15, 1.0)]


def s_burn(t, x, gt):
    global _EMB
    bar_c = AL + np.array([0.6, 2.0, 0.92])
    k = eio(t / x.dur)
    eye = AL + lerp((-1.7, -2.4, 1.25), (-1.0, -1.3, 1.05), k)
    tgt = lerp(bar_c + np.array([-0.5, -0.2, -0.2]), bar_c + np.array([-0.4, -0.2, 0.0]), k)
    c = cam(eye, tgt, 42, t, 0.003)
    fl = 0.75 + 0.15 * math.sin(gt * 11) + 0.1 * math.sin(gt * 23.7)
    sc = 0.9 + 0.2 * math.sin(gt * 7.3)
    Mfl = T(bar_c - np.array([0, 0, 0.06])) @ S((1.0, 1.0, sc)) @ T(-(bar_c - np.array([0, 0, 0.06])))
    items = [(nm, np.eye(4), dict(spec=0.8 if nm == 'a_ground' else 0.2, shin=40)) for nm in ('a_ground', 'a_walls', 'a_door', 'a_barrel', 'a_boxes', 'a_folders')]
    items += [('a_label', np.eye(4), dict(tex='filelabel')), ('a_lamp', np.eye(4), dict(emit=(1.8, 1.5, 1.0))),
              ('a_flames', Mfl, dict(emit=(2.6 * fl, 1.3 * fl, 0.35 * fl), cast=False))]
    for kk, (ph, dx, sp) in enumerate(PAPERS):
        u = ((t + ph) % 3.6) / 3.6
        p = bar_c + np.array([dx * (0.4 + u), 0.2 * math.sin(u * 7 + kk), 0.2 + 2.6 * u * sp])
        items.append(('paper', T(p) @ R3(euler(u * 9 + kk, u * 5, u * 7 + kk)) @ S((1 - u, 1 - u, 1 - u)), dict(emit=(0.8 * (1 - u), 0.45 * (1 - u), 0.15 * (1 - u)))))
    g = np.random.default_rng(5)
    if _EMB is None:
        _EMB = dict(p=g.uniform(0, 1, (90, 3)), s=g.uniform(0.006, 0.016, 90), b=g.uniform(0.5, 1.0, 90))
    E = _EMB['p']
    hh = (E[:, 2] + t * 0.35) % 1.0
    P = bar_c + np.stack([(E[:, 0] - 0.5) * 0.6 + 0.3 * hh * np.sin(gt + E[:, 1] * 6), (E[:, 1] - 0.5) * 0.6, hh * 3.2], 1)
    motes('embers', P, c['eye'], _EMB['s'], _EMB['b'] * (1 - hh), near=0.3)
    adds = [('quad', billboard(bar_c + np.array([0, 0, 0.35]), c['eye'], 1.6), dict(amode=1, col=(1.0, 0.55, 0.2), int=1.0 * fl)),
            ('quad', billboard(bar_c + np.array([0, 0, 0.8]), c['eye'], 3.5), dict(amode=1, col=(1.0, 0.45, 0.15), int=0.25 * fl)),
            ('embers', np.eye(4), dict(amode=2, col=(1.0, 0.6, 0.25), int=1.2))]
    lights = [dict(type='point', pos=tuple(bar_c + [0, 0, 0.5]), col=(1.0, 0.55, 0.22), energy=5.0 * fl, range=9, spec=0.6, shadow=False),
              dict(type='point', pos=tuple(AL + [-1.0, 7.4, 2.4]), col=(1.0, 0.85, 0.6), energy=1.5, range=8, spec=0.4),
              dict(type='dir', dir=(0.2, 0.4, -0.9), col=(0.3, 0.35, 0.5), energy=0.15)]
    return dict(items=items, cam=c, lights=lights, env=dict(INDOOR, amb_top=(0.02, 0.02, 0.03)), adds=adds,
                post=dict(dof=2.5, focus=dist(c, tgt), exposure=1.15, vignette=0.6, grain=0.028, bloom=0.6))


def s_found(t, x, gt):
    k = eio(t / x.dur)
    eye = AR + lerp((0.05, -11.5, 1.65), (0.10, -4.6, 0.95), k)
    tgt = lerp(AR + np.array([0.0, 0.0, 1.2]), AR + np.array([0.15, -3.0, 0.22]), eio(t / (x.dur * 0.9)))
    c = cam(eye, tgt, 42, t, 0.003)
    lamp_ys = np.arange(-12, 13, 4.0)
    on = [min(1.0, max(0.0, (t - 0.25 - 0.12 * i) / 0.08)) * (0.3 if (i == 3 and int(gt * 9) % 4 == 0) else 1.0) for i in range(len(lamp_ys))]
    lamp_e = float(np.mean(on))
    items = [(nm, np.eye(4), dict(spec=0.3, shin=20)) for nm in ('r_floor', 'r_ceiling', 'r_shelves', 'r_boxes', 'r_box', 'r_papers')]
    items += [('r_label', np.eye(4), dict(tex='finlabel')), ('r_lamps', np.eye(4), dict(emit=(1.8 * lamp_e, 1.75 * lamp_e, 1.6 * lamp_e)))]
    lights = [dict(type='point', pos=tuple(AR + [0, y, 3.3]), col=(1.0, 0.96, 0.88), energy=1.6 * on[i], range=6, spec=0.3)
              for i, y in enumerate(lamp_ys)]
    fpos = np.asarray(c['eye']) + np.array([0.25, 0.1, -0.25])
    lights.append(spot(fpos, AR + np.array([0.15, -3.0, 0.2]), col=(1.0, 0.95, 0.8), energy=2.5, outer=16, inner=8, range=12, spec=0.8))
    adds = [('beam', beam_M(fpos, AR + np.array([0.15, -3.0, 0.2]), 8, 8), dict(amode=0, col=(1.0, 0.95, 0.8), int=0.03))]
    return dict(items=items, cam=c, lights=lights, env=dict(INDOOR, amb_top=(0.03, 0.03, 0.03), fog_d=0.05), adds=adds,
                post=dict(dof=3.0, focus=dist(c, tgt), exposure=1.15, vignette=0.6, grain=0.026, bloom=0.4))


def s_senate(t, x, gt):
    return shot_crt(t, x, gt, 1.55, 0.95)


# ------------------------------------------------------------------ the ending: "Enjoy your coffee."
_R, _o = L.desk_frame()
MUG = _R @ np.array([L.MUG_LOCAL[0], L.MUG_LOCAL[1], 0.0]) + _o + np.array([0, 0, L.DESK['top']])


def hue_matrix(a):
    """RGB rotation about the grey axis by angle a."""
    c, s = math.cos(a), math.sin(a)
    k = 1.0 / 3.0
    sq = math.sqrt(k)
    return np.array([[c + (1 - c) * k, k * (1 - c) - sq * s, k * (1 - c) + sq * s],
                     [k * (1 - c) + sq * s, c + k * (1 - c), k * (1 - c) - sq * s],
                     [k * (1 - c) - sq * s, k * (1 - c) + sq * s, c + k * (1 - c)]], np.float32)


def trip(img, amt, gt):
    """The dose kicking in: hue rotation, a slow liquid warp and colour fringes, all scaled by amt (0..1)."""
    if amt <= 0.001:
        return img
    H, W = img.shape[:2]
    a = img.astype(np.float32)
    yy = np.arange(H, dtype=np.float32)[:, None]
    xx = np.arange(W, dtype=np.float32)[None, :]
    dx = amt * (26.0 * np.sin(yy / 97.0 + gt * 2.1) + 14.0 * np.sin(yy / 41.0 - gt * 3.3))
    dy = amt * (20.0 * np.sin(xx / 83.0 + gt * 1.7))
    sx = np.clip((xx + dx).astype(np.int32), 0, W - 1)
    sy = np.clip((yy + dy).astype(np.int32), 0, H - 1)
    w = a[sy, sx]
    sh = int(10 * amt) + 1
    w[..., 0] = np.roll(w[..., 0], sh, axis=1)
    w[..., 2] = np.roll(w[..., 2], -sh, axis=1)
    rot = hue_matrix(amt * (1.2 + 2.2 * math.sin(gt * 0.9)) + gt * 2.5 * amt)
    out = w @ rot.T
    sat = 1.0 + 0.8 * amt
    grey = out.mean(-1, keepdims=True)
    out = grey + (out - grey) * sat
    return np.clip(out, 0, 255).astype(np.uint8)


_STEAM = None


def s_end(t, x, gt):
    global _STEAM
    t_c = x.T[2] - 0.2                   # "Enjoy your coffee.": the camera goes to the mug
    t_trip = x.E[2] + 0.3
    keys = [(0, {}), (x.T[0] + 0.1, dict(G['small_shrug'], head=(0, 0, 5), dur=0.4)),
            (x.T[1] + 0.05, dict(G['explain_R'], head=(2, -4, 0), dur=0.45)),
            (x.T[2] + 0.05, dict(G['present_R'], head=(10, -25, 0), dur=0.5)),
            (t_trip + 0.4, dict(R=man.REST['R'], L=man.REST['L'], head=(-6, 0, 18), dur=1.2))]
    k = eio(min(t, t_c) / max(t_c, 0.1))
    eye = lerp((0.10, -1.85, 1.50), (0.06, -1.60, 1.52), k)
    tgt = np.array([0.0, 0.0, 1.45])
    u = eio((t - t_c) / 0.9)
    if t > t_c:
        eye = lerp(eye, MUG + np.array([-0.30, -0.42, 0.30]), u)
        tgt = lerp(tgt, MUG + np.array([0, 0, 0.06]), u)
    v = eio((t - t_trip - 0.6) / 2.2)
    if v > 0:
        eye = lerp(eye, (0.05, -1.05, 1.62), v)
        tgt = lerp(tgt, (0.0, 0.0, 1.62), v)
    c = cam(eye, tgt, 36 - 6 * u + 10 * v, t, 0.004)
    c['near'] = 0.02
    amt = ease((t - t_trip) / 2.8)
    hue = (gt * 0.9) % 1.0
    bulb_col = tuple(0.5 + 0.5 * np.cos(2 * math.pi * (hue + np.array([0.0, 0.33, 0.66]))))
    fr = room_frame(t, gt, c, keys, dict(dof=4.0, focus=dist(c, tgt)), swing=0.4 * amt)
    fr['items'] += [('cmug', np.eye(4), dict(spec=1.0, shin=60)), ('coffee', np.eye(4), dict(spec=1.6, shin=100))]
    if amt > 0:
        fr['lights'].append(dict(type='point', pos=(0.0, -0.6, 2.2), col=bulb_col, energy=0.6 * amt, range=5, spec=0.3))
    g = np.random.default_rng(8)
    if _STEAM is None:
        _STEAM = dict(p=g.uniform(0, 1, (60, 3)), s=g.uniform(0.0015, 0.004, 60))
    St = _STEAM['p']
    hh = (St[:, 2] + t * 0.12) % 1.0
    P = MUG + np.stack([0.03 * np.sin(hh * 9 + St[:, 0] * 6 + gt), 0.03 * np.cos(hh * 7 + St[:, 1] * 6), 0.10 + 0.32 * hh], 1)
    motes('steam', P, c['eye'], _STEAM['s'] * (1 + 2.5 * hh), (1 - hh) * 0.35, near=0.05)
    fr['adds'].append(('steam', np.eye(4), dict(amode=2, col=(0.9, 0.9, 0.95), int=0.35)))
    if amt > 0:
        a_ = amt
        g_ = gt
        fr['post_fn'] = lambda img: trip(img, a_, g_)
    if t > t_trip + 0.9:
        fr['no_caption'] = True
    return fr


SCENES = {
    'hook': dict(fn=s_hook, cap_y=1380), 'name': dict(fn=s_name, cap_y=1520), 'start': dict(fn=s_start, cap_y=1420),
    'lsd': dict(fn=s_lsd, cap_y=1420), 'drinks': dict(fn=s_drinks, cap_y=1450), 'unis': dict(fn=s_unis, cap_y=1520),
    'olson': dict(fn=s_olson, cap_y=1450), 'burn': dict(fn=s_burn, cap_y=1420), 'found': dict(fn=s_found, cap_y=1420),
    'senate': dict(fn=s_senate, cap_y=1420), 'end': dict(fn=s_end, cap_y=1420),
}
