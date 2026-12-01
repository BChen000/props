"""Shot helpers shared by the 3D conspiracy episodes (from ../area-51/shots.py): easing, cameras, the room (items, lights,
dust, red strings), the man, and ready-made room shots (hook dolly, talking medium shot, board card, CRT, desk phone).

An episode's shots.py does `from kit_shots import *` and `bind(layout)`, then writes its own scene functions. Each scene
function gets (t, x, gt) and returns dict(items, cam, lights, env, adds, post): t is seconds into the scene, x.T / x.E the
line starts / ends in the scene, gt the episode time."""
import math
import numpy as np
import kitpaths  # noqa: F401
from glr import T, R3, S, euler
import man
from man import track, add_life, merge, REST
from poses import G

GLOBAL = {}          # filled by the engine: R (renderer), parts, texwh, env (speech envelope)
L = None
DESK_R = DESK_O = CRT_C = CRT_N = PHONE_C = DESK_UP = None
HEADC = np.array([0, 0.0, 1.66])


def bind(layout):
    """Binds the episode's layout module (board items, lamp, desk) and works out the desk-relative points."""
    global L, DESK_R, DESK_O, CRT_C, CRT_N, PHONE_C, DESK_UP
    L = layout
    DESK_R, DESK_O = L.desk_frame()
    CRT_C = desk_pt((0, -0.142, L.DESK['top'] + 0.21))
    CRT_N = DESK_R @ np.array([0, -1.0, 0])
    PHONE_C = desk_pt((L.PHONE_LOCAL[0], L.PHONE_LOCAL[1], L.DESK['top'] + 0.0095))
    DESK_UP = DESK_R @ np.array([0, 1.0, 0])


def desk_pt(local):
    return DESK_R @ np.asarray(local, float) + DESK_O


# ------------------------------------------------------------------ maths
def ease(x):
    x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)


def eio(x):
    x = min(max(x, 0.0), 1.0); return 0.5 - 0.5 * math.cos(math.pi * x)


def lerp(a, b, t):
    return np.asarray(a, float) + (np.asarray(b, float) - np.asarray(a, float)) * t


def ramp(t, t0, d):
    return ease((t - t0) / d) if d > 0 else float(t >= t0)


def shake(t, amt=0.004, seed=0.0):
    return np.array([amt * (math.sin(1.3 * t + seed) + 0.5 * math.sin(2.9 * t + 1.7 + seed)),
                     0.0, amt * (math.sin(1.1 * t + 0.4 + seed) + 0.5 * math.sin(3.3 * t + seed))])


def jolt(t, amt, seed=0.0):
    """Fast camera shake for impacts (amt in metres)."""
    return np.array([amt * (math.sin(37 * t + seed) + 0.6 * math.sin(53 * t + 2 + seed)),
                     amt * 0.5 * math.sin(41 * t + 1 + seed), amt * (math.sin(43 * t + 0.5 + seed) + 0.5 * math.sin(61 * t + seed))])


def env_at(gt):
    e = GLOBAL.get('env')
    if e is None:
        return 0.0
    i = int(gt * 30)
    return float(e[min(max(i, 0), len(e) - 1)])


def billboard(p, cam_eye, size):
    p = np.asarray(p, float); f = p - np.asarray(cam_eye, float); f /= np.linalg.norm(f)
    up = np.array([0, 0, 1.0])
    x = np.cross(f, up); x /= max(np.linalg.norm(x), 1e-6); z = np.cross(x, f)
    Rm = np.stack([x, f, z], 1)
    return T(p) @ R3(Rm) @ S(size)


def yaw_to(d):
    """Rotation turning a model that faces -Y so its nose points along the horizontal direction d."""
    a = math.atan2(d[0], -d[1])
    return euler(0, 0, a)


def rot_slerp(Ra, Rb, s):
    Rr = Ra.T @ Rb
    ang = math.acos(max(-1.0, min(1.0, (np.trace(Rr) - 1) / 2)))
    if ang < 1e-6:
        return Ra
    ax = np.array([Rr[2, 1] - Rr[1, 2], Rr[0, 2] - Rr[2, 0], Rr[1, 0] - Rr[0, 1]]) / (2 * math.sin(ang))
    K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
    a = ang * s
    return Ra @ (np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K)


def spot(pos, target, **k):
    return dict(type='spot', pos=tuple(pos), dir=tuple(np.subtract(target, pos)), **k)


def cam(eye, target, fov, t=0.0, sh=0.004, seed=0.0, **k):
    e = np.asarray(eye, float) + shake(t, sh, seed)
    c = dict(eye=tuple(e), target=tuple(np.asarray(target, float) + shake(t + 3, sh * 0.6, seed)), fov=fov)
    c.update(k)
    return c


def dist(c, p):
    return float(np.linalg.norm(np.asarray(c['eye']) - np.asarray(p)))


# ------------------------------------------------------------------ the room
ROOM_PARTS = [('floor', dict(spec=0.25, shin=30)), ('wall', {}), ('ceiling', {}), ('board_frame', dict(spec=0.2)),
              ('cork', dict(mode=2)), ('pins', dict(spec=0.8, shin=40)), ('lamp', {}), ('shade', dict(spec=0.6, shin=30)),
              ('desk', dict(spec=0.2)), ('crt', dict(spec=0.2)), ('keyboard', {}), ('mug', dict(spec=0.5)),
              ('desk_papers', {}), ('phone_body', dict(spec=0.8, shin=60))]


def room_items(t, post_scroll=0.0, bulb=1.0, crt=1.0, tex_over=None, hide=(), item_M=None, crt_uvx=None, crt_tex='crt',
               bulb_col=(9.0, 6.5, 3.6)):
    """tex_over: {item: texture} swaps a board item's picture; hide: items to leave out; item_M: {item: 4x4} moves one
    (about its own centre, see item_center); crt_uvx: the CRT texture window (u0, v0, du, dv)."""
    tex_over = tex_over or {}
    item_M = item_M or {}
    out = [(nm, np.eye(4), dict(m)) for nm, m in ROOM_PARTS]
    for name in L.ITEMS:
        if name in hide:
            continue
        out.append(('item_' + name, item_M.get(name, np.eye(4)), dict(tex=tex_over.get(name, name), spec=0.05)))
    out.append(('bulb', np.eye(4), dict(emit=tuple(c * bulb for c in bulb_col), cast=False)))
    cm = dict(tex=crt_tex, tmode=2, temit=0.55 * crt, cast=False)
    if crt_uvx is not None:
        cm['uvx'] = tuple(crt_uvx)
    out.append(('crt_screen', np.eye(4), cm))
    tw, th = GLOBAL['texwh'].get('post', (720, 3600))
    win = min(1.0, tw * 0.150 / 0.070 / th)
    out.append(('phone_screen', np.eye(4), dict(tex='post', tmode=2, temit=1.1, cast=False,
                                                uvx=(0, 1 - win - post_scroll, 1, win))))
    return out


FACE_KEY = 1.4                  # soft front light on his face, under the hat brim


def room_lights(t, bulb=1.0, swing=0.0, crt=1.0, key_col=(1.0, 0.76, 0.48), face=1.0):
    lx, ly, lz = L.LAMP
    sw = swing * math.sin(2 * math.pi * 0.35 * t)
    key = spot((lx, ly, lz - 0.03), (lx + 0.35 * sw, ly + 0.45, 0.0), col=key_col, energy=1.55 * bulb, outer=50,
               inner=26, shadow=True, range=9, soft=3.0, sh_fov=106, sh_near=0.05, sh_far=6)
    return [key,
            dict(type='point', pos=(lx, ly, lz - 0.1), col=(1.0, 0.7, 0.45), energy=0.16 * bulb, range=4.5, spec=0.0),
            spot((0.2, -1.2, 3.3), (0.0, L.WALL_Y, 1.55), col=(1.0, 0.82, 0.6), energy=1.5, outer=34, inner=18, range=9, spec=0.2),
            spot((-0.85, 0.95, 2.15), (0, 0, 1.55), col=(0.30, 0.52, 1.0), energy=1.5, outer=28, inner=14, range=5, spec=2.0),
            spot((0.85, 0.9, 2.05), (0, 0, 1.5), col=(0.30, 0.52, 1.0), energy=1.2, outer=28, inner=14, range=5, spec=2.0),
            dict(type='point', pos=tuple(CRT_C + CRT_N * 0.35), col=(0.45, 0.85, 0.8), energy=0.07 * crt, range=2.2, spec=0.3),
            dict(type='point', pos=(0.0, -2.2, 1.6), col=(0.75, 0.82, 1.0), energy=0.12, range=6, spec=0.0),
            spot((0.30, -2.0, 1.95), (0, 0, 1.68), col=(1.0, 0.9, 0.8), energy=FACE_KEY * face, outer=13, inner=6, range=6, spec=0.2)]


ROOM_ENV = dict(amb_top=(0.012, 0.014, 0.02), amb_bot=(0.003, 0.003, 0.004), fog_col=(0.006, 0.007, 0.011), fog_d=0.05, bg=(0, 0, 0))

_DUST = None


def _quads(P, cam_eye, s):
    f = P - np.asarray(cam_eye, float); f /= np.maximum(np.linalg.norm(f, axis=1, keepdims=True), 1e-9)
    up = np.array([0, 0, 1.0])
    xs = np.cross(f, up); xs /= np.maximum(np.linalg.norm(xs, axis=1, keepdims=True), 1e-6); zs = np.cross(xs, f)
    s = np.asarray(s, float).reshape(-1, 1)
    c0 = P - xs * s - zs * s; c1 = P + xs * s - zs * s; c2 = P + xs * s + zs * s; c3 = P - xs * s + zs * s
    tri = np.stack([c0, c1, c2, c0, c2, c3], 1).reshape(-1, 3)
    uv = np.tile(np.array([[0, 0], [1, 0], [1, 1], [0, 0], [1, 1], [0, 1]], np.float32), (len(P), 1))
    return tri, uv


def motes(name, P, cam_eye, size, bright, near=0.55):
    """Writes a dynamic mesh of camera-facing motes (additive amode 2): P (n,3) positions, size and bright per mote.
    Motes closer than `near` metres to the camera fade out, so they never turn into big blobs."""
    P = np.asarray(P, float)
    if len(P) == 0:
        P = np.zeros((1, 3)); size = np.zeros(1); bright = np.zeros(1)
    dcam = np.linalg.norm(P - np.asarray(cam_eye, float), axis=1)
    fade = np.clip((dcam - near) / 0.5, 0, 1)
    tri, uv = _quads(P, cam_eye, np.broadcast_to(size, (len(P),)))
    br = (np.broadcast_to(bright, (len(P),)) * fade)[:, None] * np.ones((1, 3))
    GLOBAL['R'].set_dynamic(name, dict(pos=tri.astype(np.float32), nrm=np.zeros_like(tri, np.float32), uv=uv,
                                       col=np.repeat(br, 6, 0).astype(np.float32)))


def room_adds(t, cam_eye, bulb=1.0, dust=0.45, beam_col=(1.0, 0.78, 0.5)):
    """The lamp's beam cone, its glow and the dust motes in its light (dust: 0.45 as in Birds Aren't Real)."""
    global _DUST
    rng = np.random.default_rng(4)
    n = 140
    if _DUST is None:
        _DUST = dict(h=rng.uniform(0.15, 2.3, n), a=rng.uniform(0, 2 * math.pi, n), r=np.sqrt(rng.random(n)),
                     ph=rng.uniform(0, 6.28, n), s=rng.uniform(0.003, 0.007, n), b=rng.uniform(0.3, 1.0, n))
    d = _DUST
    lx, ly, lz = L.LAMP
    h = (d['h'] + 0.03 * t) % 2.3 + 0.15
    rad = h * math.tan(math.radians(24)) * d['r']
    x = lx + rad * np.cos(d['a'] + 0.05 * t) + 0.02 * np.sin(0.4 * t + d['ph'])
    y = ly + 0.22 * h / 2.3 * 2 + rad * np.sin(d['a'] + 0.05 * t) + 0.02 * np.cos(0.33 * t + d['ph'])
    z = lz - h
    P = np.stack([x, y, z], 1)
    motes('dust', P, cam_eye, d['s'], d['b'] * (1 - h / 2.6))
    beamM = T((lx, ly, lz - 0.02)) @ R3(euler(-0.11, 0, 0)) @ S((1.07, 1.07, 2.4))
    return [('beam', beamM, dict(amode=0, col=beam_col, int=0.05 * bulb)),
            ('quad', billboard(L.LAMP, cam_eye, 0.55), dict(amode=1, col=(1.0, 0.75, 0.45), int=1.4 * bulb)),
            ('dust', np.eye(4), dict(amode=2, col=(1.0, 0.85, 0.6), int=dust * bulb))]


def strings_items(progress=1.0, sag=0.025, fall=0.0):
    wh = GLOBAL['texwh']
    pins = {k: L.pin_pos(k, wh[k]) for k in L.ITEMS if k.startswith('p_')}
    rng = np.random.default_rng(21)
    tris = []
    for k, (a, b) in enumerate(L.STRINGS):
        pr = progress if np.isscalar(progress) else progress[k]
        if pr <= 0:
            continue
        A, B = pins[a] + [0, -0.004, 0], pins[b] + [0, -0.004, 0]
        n = 14
        ts = np.linspace(0, pr, n)
        P = A[None] + (B - A)[None] * ts[:, None]
        s = sag * (1 + 2.0 * rng.random())
        P[:, 2] -= s * 4 * ts * (1 - ts) * (np.linalg.norm(B - A) / 1.0)
        if fall > 0 and k % 3 != 1:
            fr = min(1.0, fall * (1.2 + 0.3 * (k % 4)))
            drop = fr * (0.6 + 0.4 * (k % 2))
            P[:, 2] -= drop * ts ** 1.5 * 1.2
            P[:, 1] -= 0.04 * fr * ts
        tris.append(_tube_soup(P, 0.0022))
    if not tris:
        tris = [np.zeros((3, 3), np.float32)]
    pos = np.concatenate(tris).astype(np.float32)
    e1 = pos[1::3] - pos[0::3]; e2 = pos[2::3] - pos[0::3]
    nn = np.cross(e1, e2); nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-9)
    nrm = np.repeat(nn, 3, 0).astype(np.float32)
    GLOBAL['R'].set_dynamic('strings_dyn', dict(pos=pos, nrm=nrm, uv=np.zeros((len(pos), 2), np.float32),
                                                col=np.tile(np.array([[0.55, 0.02, 0.02]], np.float32), (len(pos), 1))))
    return [('strings_dyn', np.eye(4), dict(spec=0.3, cast=False))]


def _tube_soup(P, r, sides=4):
    out = []
    for i in range(len(P) - 1):
        t = P[i + 1] - P[i]; ln = np.linalg.norm(t)
        if ln < 1e-6:
            continue
        t /= ln
        a = np.array([0, 0, 1.0]) if abs(t[2]) < 0.9 else np.array([1.0, 0, 0])
        u = np.cross(t, a); u /= np.linalg.norm(u); w = np.cross(t, u)
        ring = [r * (math.cos(2 * math.pi * k / sides) * u + math.sin(2 * math.pi * k / sides) * w) for k in range(sides)]
        for k in range(sides):
            p0, p1 = P[i] + ring[k], P[i] + ring[(k + 1) % sides]
            q0, q1 = P[i + 1] + ring[k], P[i + 1] + ring[(k + 1) % sides]
            out += [p0, p1, q1, p0, q1, q0]
    return np.array(out, np.float32).reshape(-1, 3)


def man_items(t, gt, keys, life=1.0, glitch=0.0, mats=None, base=None, pose_fn=None):
    """The man posed from keyframes at scene time t; pose_fn(pose) may change the pose before it's drawn."""
    pose = track(keys, t)
    pose = add_life(pose, gt, env_at(gt) * life, 0.3, life)
    if pose_fn is not None:
        pose = pose_fn(pose)
    gh = None
    if glitch > 0:
        gh = {}
        for nm in man.HEAD_PARTS:
            d = man.explode(GLOBAL['parts'][nm], glitch, seed=hash(nm) % 1000)
            GLOBAL['R'].set_dynamic(nm + '_x', d)
            gh[nm] = nm + '_x'
    return man.items(pose, base=base, mats=mats, glitch_head=gh)


def room_frame(t, gt, c, keys, post=None, bulb=1.0, swing=0.0, strings=1.0, sag=0.025, fall=0.0, glitch=0.0,
               scroll=0.0, man_on=True, **rk):
    """A whole room frame. rk goes to room_items (tex_over, hide, item_M, crt_uvx, crt_tex, crt, bulb_col)."""
    crt = rk.pop('crt', 1.0)
    items = room_items(t, scroll, bulb, crt=crt, **rk) + strings_items(strings, sag, fall)
    if man_on:
        items += man_items(t, gt, keys, glitch=glitch)
    p = dict(exposure=1.0, vignette=0.55, grain=0.022, bloom=0.4)
    p.update(post or {})
    return dict(items=items, cam=c, lights=room_lights(gt, bulb, swing, crt), env=ROOM_ENV, adds=room_adds(gt, c['eye'], bulb), post=p)


# ------------------------------------------------------------------ ready-made room shots
def shot_hook(t, x, gt, keys=None, flicker=True, d0=1.55, d1=1.12, **rk):
    """The opening: the lamp flickers on as the camera eases in on his face."""
    k = ease(t / x.dur)
    c = cam(lerp((0.05, -d0, 1.60), (0.03, -d1, 1.64), k), (0, 0, 1.60), 30, t)
    fl = [0, 0.15, 0, 0, 0.6, 0.1, 1, 0.3, 1, 1]
    bulb = fl[min(int(t / 0.06), len(fl) - 1)] if (flicker and t < 0.6) else 1.0
    if keys is None:
        keys = [(0, dict(head=(20, -6, 0))), (x.T[min(1, len(x.T) - 1)] - 0.3, dict(head=(-1, 0, 0), dur=0.7))]
    return room_frame(t, gt, c, keys, dict(dof=7, focus=dist(c, HEADC)), bulb=bulb, **rk)


def shot_talk(t, x, gt, keys=None, near=False, **rk):
    """Medium shot of him talking in front of the board."""
    k = eio(t / x.dur)
    if near:
        c = cam(lerp((0.08, -1.45, 1.58), (0.04, -1.22, 1.60), k), (0, 0, 1.56), 31, t)
    else:
        c = cam(lerp((0.10, -1.85, 1.50), (0.06, -1.60, 1.52), k), (0, 0, 1.45), 36, t)
    if keys is None:
        keys = [(0, {}), (x.T[0] + 0.2, dict(G['explain_R'], head=(2, -4, 0), dur=0.5))]
    return room_frame(t, gt, c, keys, dict(dof=6, focus=dist(c, HEADC)), **rk)


def board_point(name):
    qx, qz = L.ITEMS[name][0], L.ITEMS[name][1]
    return np.array([qx, L.CORK_Y, qz])


def shot_board(t, x, gt, name, k0=(-0.35, -2.25, 0.10), k1=(-0.05, -1.32, 0.03), keys=None, fov=32, aim0=(-0.12, 0, -0.02),
               aim1=(0, 0, 0), **rk):
    """A slow push in on one board item (the man stands in front of the board, out of focus or out of frame)."""
    card = board_point(name)
    k = eio(t / x.dur)
    eye = card + lerp(k0, k1, k)
    c = cam(eye, card + lerp(aim0, aim1, k), fov, t, 0.0025)
    keys = keys or [(0, dict(head=(0, 14, 0)))]
    return room_frame(t, gt, c, keys, dict(dof=6, focus=dist(c, card), exposure=1.15), **rk)


def shot_board_pan(t, x, gt, names, dist_=0.75, fov=34, keys=None, **rk):
    """The camera drifts across several board items in order, close to the cork."""
    pts = [board_point(n) for n in names]
    u = eio(t / x.dur) * (len(pts) - 1)
    i = min(int(u), len(pts) - 2) if len(pts) > 1 else 0
    f = u - i if len(pts) > 1 else 0.0
    tgt = pts[i] + (pts[min(i + 1, len(pts) - 1)] - pts[i]) * eio(f)
    eye = tgt + np.array([0.08 * math.sin(t * 0.7), -dist_, 0.03])
    c = cam(eye, tgt, fov, t, 0.0025)
    keys = keys or [(0, dict(head=(0, 14, 0)))]
    return room_frame(t, gt, c, keys, dict(dof=5, focus=dist(c, tgt), exposure=1.15), **rk)


def shot_board_lines(t, x, gt, names, dist_=0.8, fov=32, move=0.45, keys=None, **rk):
    """One board item per caption line: the camera eases to names[i] as line i starts and drifts in while it holds."""
    i = 0
    for k in range(1, len(names)):
        if t >= x.T[min(k, len(x.T) - 1)] - 0.15:
            i = k
    p_prev = board_point(names[max(i - 1, 0)])
    p_cur = board_point(names[i])
    t0 = (x.T[min(i, len(x.T) - 1)] - 0.15) if i > 0 else 0.0
    f = eio((t - t0) / move) if i > 0 else 1.0
    tgt = p_prev + (p_cur - p_prev) * f
    hold = (t - t0) / max(x.dur, 0.1)
    eye = tgt + np.array([-0.06 + 0.12 * hold, -dist_ + 0.12 * hold, 0.04])
    c = cam(eye, tgt, fov, t, 0.0025)
    keys = keys or [(0, dict(head=(0, 14, 0)))]
    return room_frame(t, gt, c, keys, dict(dof=5, focus=dist(c, tgt), exposure=1.15), **rk)


def shot_crt(t, x, gt, d0=1.55, d1=0.95, uvx=None, flick=True, **rk):
    """Push in on the CRT on the desk; uvx(t) may return the screen's texture window (for scrolling pictures)."""
    k = eio(t / x.dur)
    d = lerp(1.55 if d0 is None else d0, d1, k)
    side = DESK_R @ np.array([1.0, 0, 0])
    eye = CRT_C + CRT_N * d + side * 0.05 * (1 - k) + np.array([0, 0, -0.03])
    c = cam(eye, CRT_C + np.array([0, 0, -0.06]), 40, t, 0.003)
    if uvx is not None:
        rk['crt_uvx'] = uvx(t)
    fr = room_frame(t, gt, c, [(0, {})], dict(dof=4, focus=dist(c, CRT_C), exposure=1.2, bloom=0.5), **rk)
    if flick:
        for it in fr['items']:
            if it[0] == 'crt_screen':
                it[2]['temit'] = 0.6 * (0.93 + 0.07 * math.sin(gt * 50) * math.sin(gt * 7.3))
    return fr


def shot_phone(t, x, gt, scroll_fn=None, **rk):
    """Top-down on the desk phone, its feed scrolling by scroll_fn(t) (0..1 of the texture)."""
    k = eio(t / x.dur)
    h = lerp(0.36, 0.25, k)
    off = DESK_UP * lerp(-0.01, 0.01, k)
    eye = PHONE_C + np.array([0, 0, h]) + off - DESK_UP * 0.02
    c = dict(eye=tuple(eye + shake(t, 0.0015)), target=tuple(PHONE_C + off), fov=34, up=tuple(DESK_UP))
    scroll = scroll_fn(t) if scroll_fn else 0.0
    return room_frame(t, gt, c, [(0, {})], dict(dof=2.5, focus=dist(c, PHONE_C), exposure=1.05, bloom=0.35), scroll=scroll,
                      man_on=False, **rk)


HAT_PARTS = ('hat_crown', 'hat_band', 'hat_brim')


def hat_local():
    """Centre and lowest z of the hat in head-local coordinates."""
    P = []
    for nm in HAT_PARTS:
        d = GLOBAL['parts'][nm]
        P.append(np.asarray(d['pos'] if isinstance(d, dict) else d, float).reshape(-1, 3))
    P = np.concatenate(P)
    return P.mean(0), P[:, 2].min()


def without_man(items):
    return [it for it in items if it[0] not in man.MAN_PARTS and not it[0].startswith(('upper_', 'fore_', 'hand_'))
            and not it[0].endswith('_x')]


def sky(name, temit=1.0):
    return (name, np.eye(4), dict(cast=False, mode=5, temit=temit))
