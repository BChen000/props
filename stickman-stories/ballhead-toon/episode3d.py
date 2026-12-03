"""episode3d: turns a narrated timeline and a SCENES table into video, in the 3D ball-head look.

Same interface as ../ballhead-kit's render(), so an episode's build.py only swaps the import:
  render(tl, scenes, outdir, only=None, frames_at=None, captions=True) -> scene mp4s (+ list.txt) or RGB frames

SCENES[name] = dict(
    set=lambda lib: sets3d.maple_street(lib),     # built once and cached: (static items, info)
    draw=fn,                                      # fn(lib, t, x, st) -> shot dict (below)
)
  t: seconds since the scene started; x.T / x.E: its lines' starts and ends; x.C: its caption starts (beats);
  x.dur: its length; st: the cached (items, info).
A shot dict: items (people and props for this frame; the set's static items are added for you), cam
(eye, target, fov, roll), light (a stage.LIGHT name) or env (a full env dict), post (dof, focus, exposure, ...),
sprites, lamps, cut (seconds since the last cut inside the scene: the punch-in restarts), whip (0..1 motion blur),
enter='whip' (also allowed on the scene entry; whip_dir=+-1) to swing into a shot with motion blur, as the references
do now and then between places.

Pacing (from the references): a new camera set-up every 1-1.5 s, a short punch-in at every cut, the camera always
drifting (push-in, dolly or orbit), word captions at 70% of the height, a 0.4 s fade at the very end.

People are cut-outs (stage.shoot): they're drawn as seen from where the camera looks at the first frame of each shot,
so a camera move inside a shot slides and scales them like cards but never redraws them from another side.
"""
import math
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'kids-songs', 'storytime-kit'))
from storytime_kit import scene_spans, Ctx, concat_and_mux, X264, FPS  # noqa: E402,F401  (re-exported)

import stage  # noqa: E402

# ---------------------------------------------------------------- settings
PUNCH = 0.06                  # FOV punch-in at each cut (6%), easing out over PUNCH_T
PUNCH_T = 0.3
WHIP_T = 0.2                  # enter='whip': the camera swings in over this long, motion-blurred
WHIP_ANG = 0.5                # radians of swing at the first frame
END_FADE = 0.4
CAP_HOLD = 0.35


def ease(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


def eout(u):
    u = min(max(u, 0.0), 1.0)
    return 1 - (1 - u) ** 3


def lerp(a, b, u):
    return tuple(float(x + (y - x) * u) for x, y in zip(a, b))


def dolly(t, dur, eye0, eye1, tgt0, tgt1=None, fov0=40.0, fov1=None, e=ease, roll=0.0):
    """A camera moving from (eye0, tgt0, fov0) to (eye1, tgt1, fov1) over dur seconds."""
    u = e(t / max(dur, 1e-3))
    return dict(eye=lerp(eye0, eye1, u), target=lerp(tgt0, tgt1 or tgt0, u),
                fov=fov0 + ((fov1 if fov1 is not None else fov0) - fov0) * u, roll=roll)


def orbit(t, dur, center, radius, height, a0, a1, fov=40.0, look_z=None, e=ease):
    """A camera circling center from angle a0 to a1 (radians, 0 = in front at -Y)."""
    u = e(t / max(dur, 1e-3))
    a = a0 + (a1 - a0) * u
    cx, cy, cz = center
    return dict(eye=(cx + radius * math.sin(a), cy - radius * math.cos(a), height),
                target=(cx, cy, cz if look_z is None else look_z), fov=fov)


def shake(cam, t, amp=0.006, seed=0):
    """A light handheld wobble on the target (metres)."""
    c = dict(cam)
    tx, ty, tz = c['target']
    n = lambda f, p: math.sin(t * f + p + seed) * 0.6 + math.sin(t * f * 2.3 + p * 1.7 + seed) * 0.4
    c['target'] = (tx + amp * n(1.3, 0.2), ty + amp * n(1.1, 1.3), tz + amp * n(1.7, 2.1))
    return c


def shot(beats, t):
    """Which shot of a scene is on: beats are cut times (scene seconds), e.g. [0, x.C[2]]. Returns (index, since)."""
    k = 0
    for i, b in enumerate(beats):
        if t >= b:
            k = i
    return k, t - beats[k]


class X(Ctx):
    def __init__(self, sp, tl):
        super().__init__(sp)
        caps = [c for c in tl.get('captions', []) if sp['start'] <= c['start'] < sp['end']]
        self.C = [c['start'] - sp['start'] for c in caps]
        self.W = [c['start'] - sp['start'] for c in caps for _ in c['text'].split()]   # per word: its caption's start
        self.name = sp['scene']


_LIB = {}
_SETS = {}


def lib_for(w, h):
    if (w, h) not in _LIB:
        _LIB[(w, h)] = stage.Lib(w=w, h=h)
    return _LIB[(w, h)]


def get_set(lib, name, sc):
    fn = sc.get('set')
    key = (id(lib), fn if fn else name)          # scenes sharing a set function share one build
    if key not in _SETS:
        _SETS[key] = fn(lib) if fn else ([], dict(light='sunny'))
    return _SETS[key]


_VIEW = {}


def shot_view(lib, sc, sp, x, st, s, lt, since):
    """The direction people are drawn from in this shot: where the camera looks at the shot's first frame."""
    t0 = lt - since
    key = (sp['scene'], sp['start'], round(t0, 4), id(lib))
    if key not in _VIEW:
        if abs(t0 - lt) < 1e-9:
            _VIEW[key] = stage.view_dir(s['cam'])
        else:
            _VIEW[key] = stage.view_dir(sc['draw'](lib, t0, x, st)['cam'])
            s = sc['draw'](lib, lt, x, st)          # draw this frame again: the first frame's poses replaced its meshes
    return _VIEW[key], s


def frame(lib, scenes, sp, tl, t, captions=True):
    lt = t - sp['start']
    x = X(sp, tl)
    sc = scenes[sp['scene']]
    st = get_set(lib, sp['scene'], sc)
    s = sc['draw'](lib, lt, x, st)
    since = s.get('cut', lt)
    view, s = shot_view(lib, sc, sp, x, st, s, lt, since)
    cam = dict(s['cam'])
    if sp['start'] > 0 or since != lt:
        cam['fov'] = cam['fov'] * (1 - PUNCH * (1 - eout(since / PUNCH_T)))
    enter = s.get('enter', sc.get('enter'))
    if enter == 'whip' and since < WHIP_T:            # a whip pan into the shot: swing in, blurred, from the side
        u = 1 - eout(since / WHIP_T)
        ang = WHIP_ANG * u * s.get('whip_dir', sc.get('whip_dir', 1))
        ex, ey, ez = cam['eye']
        tx, ty, tz = cam['target']
        c_, s_ = math.cos(ang), math.sin(ang)
        dx, dy = tx - ex, ty - ey
        cam['target'] = (ex + dx * c_ - dy * s_, ey + dx * s_ + dy * c_, tz)
        s = dict(s, whip=max(s.get('whip', 0.0), u))
    env = s.get('env') or dict(stage.LIGHT[s.get('light', st[1].get('light', 'sunny'))])
    if stage.LOOK_ENV:
        env = dict(env, **stage.LOOK_ENV)
    if s.get('env_mod'):
        env = dict(env)
        env.update(s['env_mod'])
    post = dict(s.get('post', {}))
    if post.get('dof') and 'focus' not in post:
        post['focus'] = float(np.linalg.norm(np.subtract(cam['target'], cam['eye'])))
    if s.get('whip'):
        post['mblur'] = 60 * s['whip'] * lib.w / 1080
        post['mblur_angle'] = s.get('whip_angle', 0.0)
    tail = tl['duration'] - t
    if tail < END_FADE:
        post['fade'] = max(0.0, tail / END_FADE)
    items = list(st[0]) + list(s.get('items', []))
    img = stage.shoot(lib, items, cam, env, post=post, sprites=s.get('sprites', ()), lamps=s.get('lamps', ()),
                      view=s.get('view', view))
    if captions:
        for cp in tl.get('captions', []):
            if cp['start'] - 0.03 <= t < cp.get('until', cp['end'] + CAP_HOLD):
                stage.caption(img, cp['text'], t - cp['start'] + 0.03, y=s.get('cap_y'))
                break
    return img


def render(tl, scenes, outdir, only=None, frames_at=None, captions=True, log=print, res=None):
    w, h = res or (int(os.environ.get('RES', '1080x1920').split('x')[0]), int(os.environ.get('RES', '1080x1920').split('x')[1]))
    lib = lib_for(w, h)
    spans = scene_spans(tl)
    if frames_at is not None:
        outs = []
        for t in frames_at:
            sp = [s_ for s_ in spans if s_['start'] <= t < s_['end']][0]
            outs.append(frame(lib, scenes, sp, tl, t, captions))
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
        import time
        t0 = time.time()
        for f in range(f0, f1):
            pr.stdin.write(frame(lib, scenes, sp, tl, f / FPS, captions).tobytes())
        pr.stdin.close()
        if pr.wait() == 0:
            os.replace(tmp, fn)
        log(f'scene {k:2d} {sp["scene"]:10s} {f1 - f0:4d} frames  {time.time() - t0:6.1f} s')
    with open(f'{outdir}/list.txt', 'w') as fh:
        for fn in files:
            fh.write(f"file '{os.path.basename(fn)}'\n")
    return files
