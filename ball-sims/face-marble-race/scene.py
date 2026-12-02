"""The 3D picture: starfield, moons, the ribbon (road, dashes, cream wall), the finish arch and the face marbles.

The ribbon and arch are flat-shaded quads drawn back to front with skia; each marble is ray-cast per pixel in
numpy (exact silhouette, anti-aliased edge), its face wrapped around the sphere, then lit like a glass marble.
Everything runs on the CPU: ~0.2-0.4 s a 1080x1920 frame.

    cam = Camera(pos, target, up)          # world space, Z up
    rgb = render(cam, track, marbles, extras)
"""
import math

import cv2
import numpy as np
import skia

import settings as C
from track import profile

LIGHT = np.array([0.35, -0.45, 0.82])
LIGHT /= np.linalg.norm(LIGHT)
NEAR = 0.25


class Camera:
    def __init__(self, pos, target, up=(0, 0, 1), fov=None):
        self.pos = np.asarray(pos, float)
        f = np.asarray(target, float) - self.pos
        self.f = f / np.linalg.norm(f)
        r = np.cross(self.f, np.asarray(up, float))
        self.r = r / np.linalg.norm(r)
        self.u = np.cross(self.r, self.f)
        self.fpx = (C.H / 2) / math.tan(math.radians((fov or C.FOV) / 2))
        self.cx, self.cy = C.W / 2, C.H / 2

    def to_cam(self, P):
        d = np.asarray(P, float) - self.pos
        return np.stack([d @ self.r, d @ self.u, d @ self.f], -1)

    def proj_cam(self, Q):
        z = np.maximum(Q[..., 2], 1e-6)
        return np.stack([self.cx + self.fpx * Q[..., 0] / z, self.cy - self.fpx * Q[..., 1] / z], -1)

    def project(self, P):
        Q = self.to_cam(P)
        return self.proj_cam(Q), Q[..., 2]


def _col(c, a=255):
    return skia.Color(int(np.clip(c[0], 0, 255)), int(np.clip(c[1], 0, 255)), int(np.clip(c[2], 0, 255)), int(a))


def _fog(col, dist):
    k = np.exp(-np.asarray(dist) / 300.0)[..., None]
    return np.asarray(col, float) * k + np.asarray(C.SKY, float) * (1 - k)


# --- sky ------------------------------------------------------------------------------------------------------------
_rng = np.random.default_rng(5)
_STARS = _rng.normal(size=(2600, 3))
_STARS /= np.linalg.norm(_STARS, axis=1, keepdims=True)
_STAR_B = _rng.uniform(0.25, 1.0, len(_STARS)) ** 2
MOONS = [  # direction, angular radius, colour
    (np.array([0.55, 0.62, 0.56]), 0.012, (226, 222, 200)),
    (np.array([-0.4, 0.75, 0.52]), 0.008, (150, 150, 160)),
    (np.array([0.8, -0.3, 0.52]), 0.006, (200, 190, 170)),
]


def draw_sky(canvas, cam):
    canvas.clear(_col(C.SKY))
    Q = np.stack([_STARS @ cam.r, _STARS @ cam.u, _STARS @ cam.f], -1)
    vis = Q[:, 2] > 0.05
    xy = cam.proj_cam(Q[vis])
    b = _STAR_B[vis]
    ok = (xy[:, 0] > -4) & (xy[:, 0] < C.W + 4) & (xy[:, 1] > -4) & (xy[:, 1] < C.H + 4)
    p = skia.Paint(AntiAlias=True)
    for (x, y), bb in zip(xy[ok], b[ok]):
        p.setColor(_col((235, 232, 255), 60 + 195 * bb))
        canvas.drawCircle(float(x), float(y), float((0.9 + 1.6 * bb) * C.S), p)
    for d, ang, col in MOONS:
        d = d / np.linalg.norm(d)
        q = np.array([d @ cam.r, d @ cam.u, d @ cam.f])
        if q[2] < 0.1:
            continue
        x, y = cam.proj_cam(q)
        rad = ang * cam.fpx
        if not (-rad < x < C.W + rad and -rad < y < C.H + rad):
            continue
        lit = skia.GradientShader.MakeRadial(skia.Point(x - rad * 0.4, y - rad * 0.4), rad * 1.6,
                                             [_col(col), _col(np.array(col) * 0.35)], [0.2, 1.0])
        p2 = skia.Paint(AntiAlias=True, Shader=lit)
        canvas.drawCircle(float(x), float(y), float(rad), p2)


# --- geometry -------------------------------------------------------------------------------------------------------
def _stations(track, cam, s_from, s_to):
    out, s = [], s_from
    while s < s_to:
        out.append(s)
        P = track.lerp(track.P, max(s, 0.0))
        dist = np.linalg.norm(P - cam.pos)
        s += float(np.clip(dist * 0.035, 0.6, 7.0))
    out.append(s_to)
    return np.array(out)


def _clip_near(poly):
    """Sutherland-Hodgman against z = NEAR in camera space. poly: (n, 3)."""
    out = []
    n = len(poly)
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        ia, ib = a[2] >= NEAR, b[2] >= NEAR
        if ia:
            out.append(a)
        if ia != ib:
            t = (NEAR - a[2]) / (b[2] - a[2])
            out.append(a + (b - a) * t)
    return np.array(out) if len(out) >= 3 else None


def _quad_items(cam, Pw, cols, keys):
    """Pw: (..., 4, 3) world quads, cols: (..., 3), keys: (...) painter keys (track distance; larger = drawn
    earlier). Returns painter items."""
    keys = np.broadcast_to(np.asarray(keys, float), Pw.shape[:-2]).reshape(-1)
    Pw = Pw.reshape(-1, 4, 3)
    cols = cols.reshape(-1, 3)
    Q = cam.to_cam(Pw)
    z = Q[..., 2]
    keep = (z > NEAR).any(1)
    items = []
    # shading: flat normal
    nrm = np.cross(Pw[:, 1] - Pw[:, 0], Pw[:, 3] - Pw[:, 0])
    nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-9)
    nrm *= np.sign((nrm * (cam.pos - Pw[:, 0])).sum(1, keepdims=True) + 1e-9)   # face the camera
    shade = 0.58 + 0.42 * np.clip(nrm @ LIGHT, 0, 1)
    dist = np.linalg.norm(Pw.mean(1) - cam.pos, axis=1)
    fc = _fog(cols * shade[:, None], dist)
    for i in np.where(keep)[0]:
        q = Q[i]
        if (q[:, 2] < NEAR).any():
            q = _clip_near(q)
            if q is None:
                continue
        xy = cam.proj_cam(q)
        if xy[:, 0].max() < -50 or xy[:, 0].min() > C.W + 50 or xy[:, 1].max() < -50 or xy[:, 1].min() > C.H + 50:
            continue
        items.append((float(keys[i]), 0, (xy, fc[i])))
    return items


def track_items(cam, track, s_cam):
    st = _stations(track, cam, max(s_cam - 8, 0.0), min(s_cam + 460, track.length - 1))
    prof = profile()
    ys = np.array([p[0] for p in prof])
    hs = np.array([p[1] for p in prof])
    mats = [p[2] for p in prof]
    Cc, _, N, U = track.frame(st)
    G = Cc[:, None, :] + N[:, None, :] * ys[None, :, None] + U[:, None, :] * hs[None, :, None]  # (K, P, 3)
    quads = np.stack([G[:-1, :-1], G[1:, :-1], G[1:, 1:], G[:-1, 1:]], 2)                     # (K-1, P-1, 4, 3)
    cols = np.zeros(quads.shape[:2] + (3,))
    band = np.where((((st[:-1] + st[1:]) / 2) // 12) % 2 == 0, 1.0, C.ROAD_BAND)
    for j in range(len(prof) - 1):
        m = mats[j + 1]
        if m == "road":
            # the road brightens a little toward the wall, like the reference
            k = 0.82 + 0.18 * (j / 5)
            cols[:, j] = np.array(C.ROAD) * band[:, None] * k
        elif m == "side":
            cols[:, j] = np.array(C.ROAD) * 0.45
        elif m == "wall":
            cols[:, j] = C.WALL_EDGE if j == 5 else C.WALL
        else:
            cols[:, j] = np.array(C.WALL) * 0.8
    # painter keys: rows far along the track first; within a row the road before the wall
    mid = (st[:-1] + st[1:]) / 2
    keys = mid[:, None] + np.where(np.array([m == "wall" or m == "lip" for m in mats[1:]]), -0.002, 0.0)[None, :]
    items = _quad_items(cam, quads, cols, keys)
    # centre dashes: 3.5 long every 11, slightly above the road
    d0 = math.ceil(max(s_cam - 8, 0) / 11.0) * 11
    ds = np.arange(d0, min(s_cam + 300, track.finish - 4), 11.0)
    if len(ds):
        a, b = ds, ds + 3.5
        w = 0.28
        Ca, _, Na, Ua = track.frame(a)
        Cb, _, Nb, Ub = track.frame(b)
        q = np.stack([Ca - Na * w, Cb - Nb * w, Cb + Nb * w, Ca + Na * w], 1) + Ua[:, None] * 0.03
        items += _quad_items(cam, q, np.tile(np.array(C.DASH, float), (len(ds), 1)), a - 0.001)
    return items


def arch_items(cam, track):
    sf = track.finish
    if not (-30 < sf - _s_of(cam, track) < 480):
        return []
    hw = C.ROAD_W / 2
    yc, rr, tube = 0.6, hw + 1.2, 0.55
    Cc, T, N, U = track.frame(sf)
    th = np.linspace(0, np.pi, 33)
    ring = np.linspace(0, 2 * np.pi, 9)
    centres = Cc + N * (yc + rr * np.cos(th))[:, None] + U * (rr * np.sin(th))[:, None] - U * 0.2
    radial = N * np.cos(th)[:, None] + U * np.sin(th)[:, None]
    G = centres[:, None] + tube * (radial[:, None] * np.cos(ring)[None, :, None] + T * np.sin(ring)[None, :, None])
    quads = np.stack([G[:-1, :-1], G[1:, :-1], G[1:, 1:], G[:-1, 1:]], 2)
    cols = np.tile(np.array(C.ARCH, float), quads.shape[:2] + (1,))
    dist = np.linalg.norm(quads.mean(2) - cam.pos, axis=-1)
    items = _quad_items(cam, quads, cols, sf - 0.3 + 1e-3 * dist)     # far side of the tube first
    # finish line across the road
    a, b = sf - 0.35, sf + 0.35
    Ca, _, Na, Ua = track.frame(a)
    Cb, _, Nb, Ub = track.frame(b)
    q = np.array([[Ca - Na * hw, Cb - Nb * hw, Cb + Nb * hw, Ca + Na * hw]]) + Ua * 0.03
    items += _quad_items(cam, q, np.array([[235.0, 228, 214]]), sf - 0.36)
    return items


def _s_of(cam, track):
    d = np.linalg.norm(track.P - cam.pos, axis=1)
    return float(track.s[int(np.argmin(d))])


# --- marbles --------------------------------------------------------------------------------------------------------
def marble_item(cam, s, centre, rot, tex, up):
    Q = cam.to_cam(centre)
    if Q[2] < NEAR + C.R:
        return None
    return (float(s) - 1.4 * C.R, 1, (centre, Q, rot, tex, up))


def draw_shadow(canvas, cam, centre, up):
    base = centre - up * C.R * 0.98
    xy, z = cam.project(base[None])
    if z[0] < NEAR:
        return
    rpx = cam.fpx * C.R / z[0]
    p = skia.Paint(AntiAlias=True, Color=skia.Color(0, 0, 0, 120),
                   MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, max(rpx * 0.25, 0.5)))
    x, y = float(xy[0, 0]), float(xy[0, 1])
    canvas.drawOval(skia.Rect(x - rpx * 1.05, y - rpx * 0.32, x + rpx * 1.05, y + rpx * 0.32), p)


def draw_marble(arr, cam, centre, Q, rot, tex, up):
    """Ray-cast one marble straight into the RGBA numpy canvas."""
    z = Q[2]
    rpx = cam.fpx * C.R / z
    cx, cy = cam.proj_cam(Q)
    x0, x1 = int(max(cx - rpx * 1.25 - 2, 0)), int(min(cx + rpx * 1.25 + 2, C.W))
    y0, y1 = int(max(cy - rpx * 1.25 - 2, 0)), int(min(cy + rpx * 1.25 + 2, C.H))
    if x1 <= x0 or y1 <= y0:
        return
    xs = (np.arange(x0, x1) + 0.5 - cam.cx) / cam.fpx
    ys = -(np.arange(y0, y1) + 0.5 - cam.cy) / cam.fpx
    dx, dy = np.meshgrid(xs, ys)
    d = np.stack([dx, dy, np.ones_like(dx)], -1)
    d /= np.linalg.norm(d, axis=-1, keepdims=True)
    b = d @ Q
    cc = Q @ Q
    perp = np.sqrt(np.maximum(cc - b * b, 0))
    pix = b / cam.fpx
    alpha = np.clip((C.R - perp) / pix + 0.5, 0, 1)
    if alpha.max() <= 0:
        return
    t = b - np.sqrt(np.maximum(C.R * C.R - perp * perp, 0))
    nc = (d * t[..., None] - Q) / C.R
    nc /= np.maximum(np.linalg.norm(nc, axis=-1, keepdims=True), 1e-9)
    # to world
    nw = nc[..., 0:1] * cam.r + nc[..., 1:2] * cam.u + nc[..., 2:3] * cam.f
    dw = d[..., 0:1] * cam.r + d[..., 1:2] * cam.u + d[..., 2:3] * cam.f
    loc = nw @ rot          # rot^T applied to row vectors
    team = tex[1] if isinstance(tex, tuple) else None
    if team is not None:
        import faces as _F
        MB = _F.gp()
        flat = loc.reshape(-1, 3)
        alb = MB.pattern_fast(team, flat).reshape(loc.shape)
        col = np.power(np.clip(alb, 0, 1), 1 / 2.2) * 255.0
        col = col.astype(np.float32)
    else:
        lon = np.arctan2(loc[..., 1], loc[..., 0])
        lat = np.arcsin(np.clip(loc[..., 2], -1, 1))
        u = 0.5 + lon / 3.9
        u = 1 - np.abs((u % 2) - 1)                          # mirror-repeat round the back
        v = np.clip(0.5 - lat / 2.7, 0, 1)
        th, tw = tex.shape[:2]
        col = cv2.remap(tex, (u * (tw - 1)).astype(np.float32), (v * (th - 1)).astype(np.float32),
                        cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT).astype(np.float32)
    ndl = np.clip(nw @ LIGHT, 0, 1)
    ndu = nw @ up
    ao = 0.55 + 0.45 * np.clip(ndu + 0.6, 0, 1)
    diffuse = (0.42 + 0.75 * ndl) * ao
    vv = -dw
    h = LIGHT + vv
    h /= np.linalg.norm(h, axis=-1, keepdims=True)
    spec = np.clip((nw * h).sum(-1), 0, 1) ** 90 * 1.1 + np.clip((nw * h).sum(-1), 0, 1) ** 12 * 0.12
    fres = (1 - np.clip((nw * vv).sum(-1), 0, 1)) ** 3
    refl = np.where((ndu < 0)[..., None], np.array(C.ROAD, np.float32) * 1.4, np.array([60, 56, 70], np.float32))
    if team is not None and MB.is_metal(team):
        f0 = (MB.metal_f0(team) * 255.0).astype(np.float32)
        rd = dw - 2 * (dw * nw).sum(-1, keepdims=True) * nw
        ru = np.clip(rd @ up, -1, 1)[..., None]
        env = np.where(ru > 0, 0.55 + 0.5 * ru, 0.32 + 0.25 * (1 + ru))
        out = f0 * env * (0.55 + 0.55 * ndl[..., None]) * ao[..., None] + f0 * 1.6 * spec[..., None]
    else:
        out = col * diffuse[..., None] * (1 - 0.45 * fres[..., None]) + refl * fres[..., None] * 0.6 + 255 * spec[..., None]
    out = _fog(out, np.linalg.norm(centre - cam.pos))
    a = alpha[..., None]
    region = arr[y0:y1, x0:x1, :3].astype(np.float32)
    arr[y0:y1, x0:x1, :3] = np.clip(region * (1 - a) + out * a, 0, 255).astype(np.uint8)


def draw_glow(canvas, cam, track, s, strength):
    """The jet stream: a soft white wash on the road ahead of a boosted marble."""
    if strength <= 0.01:
        return
    P = track.point(s + 7.0, 0.5, 0.5)
    xy, z = cam.project(P[None])
    if z[0] < NEAR:
        return
    rad = min(cam.fpx * 9.0 / z[0], C.H * 0.6)
    x, y = float(xy[0, 0]), float(xy[0, 1])
    a = int(200 * strength)
    sh = skia.GradientShader.MakeRadial(skia.Point(x, y), rad,
                                        [skia.Color(255, 255, 255, a), skia.Color(240, 236, 255, a // 3),
                                         skia.Color(255, 255, 255, 0)], [0.0, 0.45, 1.0])
    canvas.drawPaint(skia.Paint(Shader=sh, BlendMode=skia.BlendMode.kScreen))


# --- frame ----------------------------------------------------------------------------------------------------------
def render(cam, track, marbles, glows=(), s_cam=None):
    """marbles: [(s, y, rot3x3, tex)], glows: [(s, strength)]. Returns an RGB uint8 array (H, W, 3)."""
    arr = np.zeros((C.H, C.W, 4), np.uint8)
    surf = skia.Surface(arr, colorType=skia.kRGBA_8888_ColorType)
    canvas = surf.getCanvas()
    draw_sky(canvas, cam)
    s_cam = _s_of(cam, track) if s_cam is None else s_cam
    items = track_items(cam, track, s_cam) + arch_items(cam, track)
    for (s, y, rot, tex) in marbles:
        Cc, _, N, U = track.frame(max(s, 0.0))
        centre = Cc + N * y + U * C.R
        it = marble_item(cam, s, centre, rot, tex, U)
        if it:
            items.append(it)
    items.sort(key=lambda it: -it[0])
    paint = skia.Paint(AntiAlias=True, Style=skia.Paint.kStrokeAndFill_Style, StrokeWidth=1.2 * C.S)
    for depth, kind, data in items:
        if kind == 0:
            xy, col = data
            path = skia.Path()
            path.moveTo(*xy[0])
            for p in xy[1:]:
                path.lineTo(*p)
            path.close()
            paint.setColor(_col(col))
            canvas.drawPath(path, paint)
        else:
            centre, Q, rot, tex, up = data
            draw_shadow(canvas, cam, centre, up)
            draw_marble(arr, cam, centre, Q, rot, tex, up)
    for s, k in glows:
        draw_glow(canvas, cam, track, s, k)
    return arr[:, :, :3].copy()
