"""hybrid: frames from Blender plates (shots.PLATES, rendered by blend_sets.py) with the kit's 2D people drawn over
them from the same camera, plus moving Blender layers (cars, a slab), 2D effects and the reference's captions.

A scene's draw(lib, t, x, st) returns a shot dict:
  plate     key in shots.PLATES (the still behind everything)
  zoom, pan 2D push-in (>= 1) and pan (fractions of the frame) on the plate; the people's camera follows
  items     the kit's items: people (cut-outs), props they hold, fx3d puffs; drawn flat over the plate
  layers    [dict(img=(plate, name), dx, dy (plate px), s (scale), rot (deg), z ('back'|'front'), a)]
  fx        [callable(frame RGB uint8, ctx)] drawn after the people (shimmer, dust, flashes)
  light     the kit's light preset for the people (stage.LIGHT key)
  shadows   False to skip the soft contact shadows under people
  shake     2D shake amplitude (fraction of the frame)
  cut       seconds since the shot's cut (as in episode3d)
"""
import math
import os
import subprocess
import sys
import time

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import look  # noqa: E402,F401  (cut-out people, sans captions)
sys.path.insert(0, os.path.join(HERE, '..', 'ballhead-toon'))
sys.path.insert(0, os.path.join(HERE, '..', 'ballhead-kit'))
import episode3d as E  # noqa: E402
import post3d  # noqa: E402
import stage  # noqa: E402
import shots as SH  # noqa: E402
from storytime_kit import scene_spans  # noqa: E402
from toon3d import look_at  # noqa: E402

# --------------------------------------------------------------------------- settings
OUT = os.environ.get('THUMP_OUT', os.path.join(HERE, 'out'))
PLATES = os.environ.get('THUMP_PLATES', os.path.join(OUT, 'plates'))
FPS = 30
PUNCH, PUNCH_T = 0.05, 0.3          # a small push-in at every cut, easing out
SHADOW = dict(r=(0.34, 0.24), dark=0.42, blur=0.018)   # contact shadow: ellipse (m), strength, blur (frame widths)
PEOPLE_POST = dict(dof=0.0, bloom=0.0, vignette=0.0, mblur=0.0)
VIGNETTE = 0.22
END_FADE = 0.4
CAP_HOLD = 0.35

_PL, _LY = {}, {}


def plate(key):
    if key not in _PL:
        p = os.path.join(PLATES, key + '.png')
        im = cv2.imread(p, cv2.IMREAD_COLOR)
        if im is None:
            raise FileNotFoundError(p)
        pw, ph = SH.plate_size()
        if im.shape[:2] != (ph, pw):                  # a quick draft: blown up to the plate size the cameras assume
            im = cv2.resize(im, (pw, ph), interpolation=cv2.INTER_LINEAR)
        _PL[key] = cv2.cvtColor(im, cv2.COLOR_BGR2RGB)
    return _PL[key]


def layer(key, name):
    k = (key, name)
    if k not in _LY:
        im = cv2.imread(os.path.join(PLATES, f'{key}__{name}.png'), cv2.IMREAD_UNCHANGED)
        pw, ph = SH.plate_size()
        if im.shape[:2] != (ph, pw):
            im = cv2.resize(im, (pw, ph), interpolation=cv2.INTER_LINEAR)
        im = cv2.cvtColor(im, cv2.COLOR_BGRA2RGBA)
        if (SH.PLATES[key].get('catch') or {}).get(name):
            # a shadow catcher also leaves a faint veil over the whole road (the car's bounce and occlusion): drop it,
            # or it travels with the car as a pale patch with hard edges
            a = im[..., 3].astype(np.float32)
            a = np.clip((a - 26.0) * (255.0 / 229.0), 0, 255)
            im[..., 3] = a.astype(np.uint8)
        _LY[k] = im
    return _LY[k]


def frame_cam(pkey, zoom=1.0, pan=(0.0, 0.0), w=1080, h=1920):
    """The camera the people are drawn with: the plate's eye, a field of view narrowed by the zoom, turned towards
    the panned frame centre (pan in fractions of the frame, + right / down)."""
    pc = SH.PLATES[pkey]['cam']
    t = math.tan(math.radians(pc['fov']) / 2) / zoom
    V = look_at(pc['eye'], pc['target'], (0, 0, 1), pc.get('roll', 0.0))
    R, U, F = V[0, :3], V[1, :3], -V[2, :3]
    dx, dy = pan[0] * 2 * t * (w / h), pan[1] * 2 * t
    d = F + R * dx - U * dy
    return dict(eye=pc['eye'], target=tuple(np.asarray(pc['eye']) + d), fov=math.degrees(2 * math.atan(t)),
                roll=pc.get('roll', 0.0))


def plate_view(pkey, zoom, pan, w, h, shake=(0.0, 0.0)):
    """The frame's part of the plate, scaled to w x h (the plate is OVERSCAN x the frame at zoom 1)."""
    img = plate(pkey)
    ph, pw = img.shape[:2]
    s = (pw / SH.OVERSCAN) / w / zoom                 # plate px per frame px
    cx = pw / 2 + (pan[0] + shake[0]) * w * s
    cy = ph / 2 + (pan[1] + shake[1]) * h * s
    M = np.array([[s, 0, cx - s * w / 2], [0, s, cy - s * h / 2]], np.float32)
    return cv2.warpAffine(img, M, (w, h), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REFLECT), M


def raw_people(lib, items, cam, env, sprites=(), lamps=()):
    """The kit's frame without the set or the post: linear RGB premultiplied by coverage, and view depth x coverage."""
    env = dict(env)
    env['head_key'] = stage.head_key(env)
    env['sky'] = None
    env['shadow'] = None
    env['fog_d'] = 0.0
    scene, groups, idx = [], [], {}
    for it in items:
        cut = it[2].get('cut')
        if cut is None:
            scene.append(it)
            continue
        if id(cut) not in idx:
            idx[id(cut)] = len(groups)
            groups.append((cut, []))
        groups[idx[id(cut)]][1].append(it)
    cutouts = []
    if groups:
        cutouts, mappers = stage.plan_cutouts(lib, groups, cam, env, lamps, None)
        spr = []
        for mesh, M, sp in sprites:
            mp = mappers.get(id(sp.get('cut'))) if sp.get('cut') is not None else None
            if mp is not None:
                p, k = mp(sp['pos'])
                M = stage.billboard(cam, p, sp['size'] * k)
            spr.append((mesh, M, sp))
        sprites = spr
    img = lib.r.render(scene, cam, env, sprites=sprites, lamps=lamps, cutouts=cutouts)
    lib._limb_n = 0
    return img, [g[0] for g in groups]


def people_rgba(lib, items, cam, env, sprites=(), lamps=()):
    """The people as an sRGB image with alpha: coverage comes back from the depth channel (depth x coverage, divided by
    the full depth of the nearest covered neighbour), colour is unpremultiplied and given the kit's look."""
    img, cuts = raw_people(lib, items, cam, env, sprites, lamps)
    A = np.abs(img[..., 3])
    full = cv2.dilate(A, np.ones((3, 3), np.uint8))
    alpha = np.where(full > 1e-6, np.clip(A / np.maximum(full, 1e-6), 0, 1), 0.0).astype(np.float32)
    alpha[A <= 1e-6] = 0.0
    rgb = img[..., :3] / np.maximum(alpha[..., None], 1e-4)
    rgb = np.where(alpha[..., None] > 0, rgb, 0).astype(np.float32)
    out = post3d.finish(np.dstack([rgb, np.zeros_like(alpha)]), PEOPLE_POST)
    return out, alpha, cuts


def project(cam, pts, w, h):
    V = look_at(cam['eye'], cam['target'], (0, 0, 1), cam.get('roll', 0.0))
    f = (h / 2) / math.tan(math.radians(cam['fov']) / 2)
    P = np.c_[np.asarray(pts, float), np.ones(len(pts))] @ V.T
    z = -P[:, 2]
    return np.c_[w / 2 + f * P[:, 0] / z, h / 2 - f * P[:, 1] / z], z


def contact_shadows(frame, cam, cuts, ground=None):
    """Soft dark ellipses on the ground under each person."""
    h, w = frame.shape[:2]
    m = np.zeros((h, w), np.float32)
    a = np.linspace(0, 2 * math.pi, 28, endpoint=False)
    for cut in cuts:
        if cut.get('no_shadow'):
            continue
        fx, fy, fz = cut['foot']
        sc = cut.get('scale', 1.0)
        rx, ry = SHADOW['r'][0] * sc, SHADOW['r'][1] * sc
        pts = np.c_[fx + rx * np.cos(a), fy + ry * np.sin(a), np.full(len(a), fz + 0.005)]
        uv, z = project(cam, pts, w, h)
        if (z <= 0.05).any():
            continue
        cv2.fillPoly(m, [np.round(uv).astype(np.int32)], 1.0, lineType=cv2.LINE_AA)
    if m.max() <= 0:
        return frame
    k = int(SHADOW['blur'] * w) | 1
    m = cv2.GaussianBlur(m, (k, k), 0)
    return (frame.astype(np.float32) * (1 - SHADOW['dark'] * m[..., None])).astype(np.uint8)


def over(dst, rgb, alpha, x=0, y=0):
    """Alpha-composite rgb (h, w, 3 uint8) with alpha (h, w float) onto dst at (x, y), clipped."""
    H, W = dst.shape[:2]
    h, w = rgb.shape[:2]
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0:
        return dst
    sub = (slice(y0 - y, y1 - y), slice(x0 - x, x1 - x))
    a = alpha[sub][..., None]
    d = dst[y0:y1, x0:x1].astype(np.float32)
    dst[y0:y1, x0:x1] = (d * (1 - a) + rgb[sub].astype(np.float32) * a).astype(np.uint8)
    return dst


def put_layer(frame, M, ly, w, h):
    """A Blender layer (plate pixels) moved by dx, dy, scaled about its anchor, rotated, onto the frame."""
    img = layer(*ly['img'])
    s, rot = ly.get('s', 1.0), ly.get('rot', 0.0)
    ax, ay = ly.get('anchor', (img.shape[1] / 2, img.shape[0] / 2))
    A = cv2.getRotationMatrix2D((ax, ay), rot, s)
    A[0, 2] += ly.get('dx', 0.0)
    A[1, 2] += ly.get('dy', 0.0)
    # plate -> frame: invert the view's frame->plate map
    Mi = cv2.invertAffineTransform(M)
    T = np.vstack([Mi, [0, 0, 1]]) @ np.vstack([A, [0, 0, 1]])
    out = cv2.warpAffine(img, T[:2].astype(np.float32), (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT,
                         borderValue=(0, 0, 0, 0))
    al = out[..., 3].astype(np.float32) / 255.0 * ly.get('a', 1.0)
    return over(frame, out[..., :3], al)


def compose(lib, s, t_global, tl, w, h, captions=True):
    since = s.get('cut', 0.0)
    zoom = s.get('zoom', 1.0) * (1 + PUNCH * (1 - E.eout(min(1.0, since / PUNCH_T)))) if s.get('punch', True) else \
        s.get('zoom', 1.0)
    pan = s.get('pan', (0.0, 0.0))
    sh = s.get('shake', 0.0)
    shk = (sh * math.sin(t_global * 71.3), sh * math.cos(t_global * 53.1)) if sh else (0.0, 0.0)
    frame, M = plate_view(s['plate'], zoom, pan, w, h, shk)
    frame = np.ascontiguousarray(frame)
    for fx in s.get('plate_fx', ()):
        frame = np.ascontiguousarray(fx(frame, dict(t=t_global, since=since, w=w, h=h)))
    for ly in s.get('layers', ()):
        if ly.get('z', 'back') == 'back':
            frame = put_layer(frame, M, ly, w, h)
    cam = frame_cam(s['plate'], zoom, (pan[0] + shk[0], pan[1] + shk[1]), w, h)
    items = list(s.get('items', ()))
    if items:
        env = dict(stage.LIGHT[s.get('light', 'canyon')])
        env.update(s.get('env_mod', {}))
        rgb, alpha, cuts = people_rgba(lib, items, cam, env, s.get('sprites', ()), s.get('lamps', ()))
        if s.get('shadows', True):
            frame = contact_shadows(frame, cam, cuts)
        frame = over(frame, rgb, alpha)
    for ly in s.get('layers', ()):
        if ly.get('z') == 'front':
            frame = put_layer(frame, M, ly, w, h)
    ctx = dict(t=t_global, since=since, cam=cam, w=w, h=h, M=M)
    for fx in s.get('fx', ()):
        frame = fx(frame, ctx)
    frame = (frame.astype(np.float32) * vignette(h, w)[..., None]).astype(np.uint8)
    tail = tl['duration'] - t_global
    if tail < END_FADE:
        frame = (frame.astype(np.float32) * max(0.0, tail / END_FADE)).astype(np.uint8)
    if captions:
        for cp in tl.get('captions', []):
            if cp['start'] - 0.03 <= t_global < cp.get('until', cp['end'] + CAP_HOLD):
                stage.caption(frame, cp['text'], t_global - cp['start'] + 0.03, y=s.get('cap_y'))
                break
    return frame


_VIG = {}


def vignette(h, w):
    if (h, w) not in _VIG:
        y, x = np.mgrid[0:h, 0:w].astype(np.float32)
        r = np.sqrt(((x - w / 2) / (w / 2)) ** 2 + ((y - h / 2) / (h / 2)) ** 2) / math.sqrt(2)
        _VIG[(h, w)] = (1 - VIGNETTE * np.clip((r - 0.45) / 0.55, 0, 1) ** 1.6).astype(np.float32)
    return _VIG[(h, w)]


def frame(lib, scenes, sp, tl, t, captions=True, w=1080, h=1920):
    lt = t - sp['start']
    x = E.X(sp, tl)
    sc = scenes[sp['scene']]
    st = E.get_set(lib, sp['scene'], sc)
    s = dict(sc['draw'](lib, lt, x, st))
    s.setdefault('cut', lt)
    if sp['start'] == 0 and s['cut'] == lt:
        s['punch'] = False
    return compose(lib, s, t, tl, w, h, captions)


X264 = ['-c:v', 'libx264', '-preset', 'veryfast', '-crf', '17', '-pix_fmt', 'yuv420p']


def render(tl, scenes, outdir, only=None, frames_at=None, captions=True, log=print, res=None):
    w, h = res or tuple(int(v) for v in os.environ.get('RES', '1080x1920').split('x'))
    lib = E.lib_for(w, h)
    spans = scene_spans(tl)
    if frames_at is not None:
        outs = []
        for t in frames_at:
            sp = [s_ for s_ in spans if s_['start'] <= t < s_['end']][0]
            outs.append(frame(lib, scenes, sp, tl, t, captions, w, h))
        return outs
    os.makedirs(outdir, exist_ok=True)
    files = []
    for k, sp in enumerate(spans):
        f0, f1 = int(round(sp['start'] * FPS)), int(round(sp['end'] * FPS))
        fn = f'{outdir}/s{k:02d}.mp4'
        files.append(fn)
        if only is not None and k not in only and os.path.exists(fn):
            continue
        tmp = f'{outdir}/s{k:02d}.tmp.mp4'
        cmd = ['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}', '-r', str(FPS),
               '-i', '-'] + X264 + [tmp]
        pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        t0 = time.time()
        for f in range(f0, f1):
            pr.stdin.write(frame(lib, scenes, sp, tl, f / FPS, captions, w, h).tobytes())
        pr.stdin.close()
        if pr.wait() == 0:
            os.replace(tmp, fn)
        log(f'scene {k:2d} {sp["scene"]:10s} {f1 - f0:4d} frames  {time.time() - t0:6.1f} s')
    with open(f'{outdir}/list.txt', 'w') as fh:
        for fn in files:
            fh.write(f"file '{os.path.basename(fn)}'\n")
    return files
