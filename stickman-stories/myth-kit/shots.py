"""shots: the camera and shot helpers the myth Shorts share (from ../pearl-vase/scenes.py), plus posing for the
mythcast characters (people and ball-head animals with their tails).

  cam(eye, target, fov), move(t, dur, a, b), around(target, dist, yaw, pitch, fov), drift(t, dur, target, d0, d1, y0,
  y1, p0, p1, fov)        cameras; yaw 0 looks from -Y, + to the right; pitch + looks down
  beats(x, *words)        shot start times on word positions (counted over the scene's lines)
  shot(lib, t, since, c_, items, ...)   a shot dict for ../ballhead-toon/episode3d.py
  pose(lib, who, at, yaw, t, **kw)      a mythcast character (with its tail), returns (items, anchors)
  moon_for(lib, c_, right, up, size)    a moon sprite placed in this camera's sky
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import myth_look  # noqa: E402,F401
sys.path.insert(0, os.path.join(HERE, '..', 'ballhead-toon'))
import episode3d as E  # noqa: E402
import fx3d as F  # noqa: E402
import geo  # noqa: E402
import mythcast as MC  # noqa: E402
import people  # noqa: E402
import stage  # noqa: E402
from geo import T, S, Rz, chain  # noqa: E402

TAILS = dict(jackal=('bushy', '#C8965A', '#2A1A14'), jackal_blue=('bushy', '#3A78E8', '#14204A'),
             jackal_king=('bushy', '#3A78E8', '#14204A'), pack1=('bushy', '#B8844C', '#2A1A14'),
             pack2=('bushy', '#A87A4A', '#2A1A14'), lion=('tuft', '#E8A93A', '#B8561E'),
             tiger=('striped', '#F08A2A', '#2A1A14'), elephant=('thin', '#9AA2AC', None),
             dog1=('short', '#B07A48', None), dog2=('short', '#E8E0D0', None), monkey=('curl', '#8A5A34', None),
             deer=('short', '#C88A4E', None))


def cam(eye, target, fov=40.0, roll=0.0):
    return dict(eye=tuple(map(float, eye)), target=tuple(map(float, target)), fov=float(fov), roll=float(roll))


def move(t, dur, a, b, e=E.ease):
    u = e(min(max(t / max(dur, 1e-3), 0.0), 1.0))
    return dict(eye=E.lerp(a['eye'], b['eye'], u), target=E.lerp(a['target'], b['target'], u),
                fov=a['fov'] + (b['fov'] - a['fov']) * u, roll=a.get('roll', 0) + (b.get('roll', 0) - a.get('roll', 0)) * u)


def around(target, dist, yaw, pitch, fov=40.0, roll=0.0):
    tx, ty, tz = target
    ex = tx + dist * math.cos(pitch) * math.sin(yaw)
    ey = ty - dist * math.cos(pitch) * math.cos(yaw)
    ez = tz + dist * math.sin(pitch)
    return cam((ex, ey, ez), target, fov, roll)


def drift(t, dur, target, d0, d1, y0, y1, p0, p1=None, fov=40.0, t1=None):
    u = E.ease(min(max(t / max(dur, 1e-3), 0.0), 1.0))
    tg = target if t1 is None else E.lerp(target, t1, u)
    return around(tg, d0 + (d1 - d0) * u, y0 + (y1 - y0) * u, p0 + ((p0 if p1 is None else p1) - p0) * u, fov)


def beats(x, *words):
    return [0.0] + [x.W[w] - 0.06 for w in words if w < len(x.W)]


def shot_dur(bt, k, x):
    return (bt[k + 1] if k + 1 < len(bt) else x.dur) - bt[k]


def which(x, t, *words):
    """(shot index, seconds since its cut, its length) for cuts on these words."""
    bt = beats(x, *words)
    k, since = E.shot(bt, t)
    return k, since, shot_dur(bt, k, x)


def shot(lib, t, since, c_, items, light=None, sprites=(), lamps=(), dof=0.4, env_mod=None, **kw):
    d = dict(cam=c_, items=items, cut=since, sprites=list(sprites), lamps=list(lamps)[:4], post=dict(dof=dof))
    if light:
        d['light'] = light
    if env_mod:
        d['env_mod'] = env_mod
    d.update(kw)
    return d


def face_to(a, b):
    """The yaw that turns someone at a to face b (people face -Y at yaw 0)."""
    return math.atan2(b[0] - a[0], -(b[1] - a[1]))


def pose(lib, who, at, yaw=0.0, t=0.0, z=0.0, tail=True, wag=1.0, **kw):
    """A mythcast character posed at (x, y) on height z, with its tail if it's an animal."""
    p = MC.person(who)
    items, an = p.pose(lib, at=at, yaw=yaw, t=t, z=z, **kw)
    items = list(items)
    if tail and who in TAILS:
        k, c, tip = TAILS[who]
        items += MC.tail(lib, an, yaw, k, c, t, tip=tip, scale=kw.get('scale', 1.0), wag=wag)
    for kind, pos, size, a in an.get('sprites', []):
        pass
    return items, an


def plane(lib, key, w, d, center, texname=None, wsc=0.3, col=None, **tk):
    m = lib.mesh(key, lambda: geo.plane(w, d, 1, 1, center=center))
    if texname:
        return (m, np.eye(4), dict(tex=lib.tex(texname, **tk), wsc=wsc, tint=(1, 1, 1), edges=0.0))
    return (m, np.eye(4), MC._m(col or '#888888', edges=0.0))


# ---------------------------------------------------------------- the moon
def _moon_tex(lib):
    key = 'mk_moon_tex'
    if not lib.r.texture(key):
        import skia
        n = 256
        arr = np.zeros((n, n, 4), np.uint8)
        c = skia.Surface(arr).getCanvas()
        glow = skia.Paint(AntiAlias=True, Color=skia.Color(255, 244, 214, 90),
                          MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 18))
        c.drawCircle(n / 2, n / 2, n * 0.34, glow)
        c.drawCircle(n / 2, n / 2, n * 0.27, skia.Paint(AntiAlias=True, Color=skia.Color(255, 248, 226, 255)))
        for (x, y, r) in ((0.44, 0.42, 0.05), (0.58, 0.55, 0.035), (0.5, 0.62, 0.025)):
            c.drawCircle(n * x, n * y, n * r, skia.Paint(AntiAlias=True, Color=skia.Color(232, 222, 196, 255)))
        lib.r.texture(key, arr, repeat=False)
    return key


def sky_point(c_, right, up, dist=200.0):
    """A point in this camera's view: right/up are fractions of the half view (vertical half-angle)."""
    e, tg = np.asarray(c_['eye'], float), np.asarray(c_['target'], float)
    d = (tg - e) / np.linalg.norm(tg - e)
    r = np.cross(d, [0, 0, 1.0])
    r /= np.linalg.norm(r)
    u = np.cross(r, d)
    k = math.tan(math.radians(c_['fov']) / 2) * dist
    return tuple(e + d * dist + r * right * k * 0.5625 + u * up * k)


def moon_for(lib, c_, right=0.1, up=0.22, size=16.0):
    m = lib.mesh('quad', lambda: geo.quad(1, 1))
    return (m, stage.billboard(c_, sky_point(c_, right * 1.78, up), size), dict(mode='alpha', tex=_moon_tex(lib)))
