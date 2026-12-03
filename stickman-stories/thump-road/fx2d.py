"""2D effects drawn over the composited frame (skia), placed by projecting world points through the shot's camera:
a held newspaper, cracks in concrete, saw sparks, sweat, dust clouds, a flash, heat shimmer, birds wheeling over the
canyon (paler the deeper they are) and concrete debris. Each maker returns fx(frame, ctx) for hybrid.compose (ctx: t,
since, cam, w, h)."""
import math
import os
import sys

import numpy as np
import skia
import cv2

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hybrid as H  # noqa: E402

INK = skia.Color(28, 22, 20)
SERIF = '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'
SANS = '/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf'
_TF = {}


def tf(path):
    if path not in _TF:
        _TF[path] = skia.Typeface.MakeFromFile(path) if os.path.exists(path) else skia.Typeface('DejaVu Sans')
    return _TF[path]


def _canvas(frame):
    rgba = np.dstack([frame, np.full(frame.shape[:2], 255, np.uint8)])
    return rgba, skia.Surface(rgba)


def _done(frame, rgba):
    frame[...] = rgba[..., :3]
    return frame


def px(ctx, p):
    uv, z = H.project(ctx['cam'], [p], ctx['w'], ctx['h'])
    return uv[0], z[0]


def ppm(ctx, p):
    """Screen pixels per metre at a world point."""
    _, z = px(ctx, p)
    return (ctx['h'] / 2) / math.tan(math.radians(ctx['cam']['fov']) / 2) / max(z, 1e-3)


def newspaper(at, w_m=0.62, h_m=0.8, rot=-4.0, head=('THE THUMP-THUMP', 'ROAD!'), name='THE CANYON HERALD'):
    """A broadsheet held up in front of a person: masthead, a two-line headline, a little drawing of a bumpy car."""
    def fx(frame, ctx):
        (u, v), z = px(ctx, at)
        if z <= 0:
            return frame
        k = ppm(ctx, at)
        W, Hh = w_m * k, h_m * k
        rgba, s = _canvas(frame)
        c = s.getCanvas()
        c.save()
        c.translate(u, v)
        c.rotate(rot)
        r = skia.Rect.MakeXYWH(-W / 2, -Hh / 2, W, Hh)
        c.drawRect(r.makeOffset(W * 0.03, Hh * 0.02), skia.Paint(Color=skia.Color(0, 0, 0, 60), AntiAlias=True))
        c.drawRect(r, skia.Paint(Color=skia.Color(240, 233, 214), AntiAlias=True))
        c.drawRect(r, skia.Paint(Color=INK, AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=max(2, W * 0.012)))
        f = skia.Font(tf(SERIF), Hh * 0.075)
        while f.measureText(name) > W * 0.9:                      # the masthead fits the page
            f.setSize(f.getSize() * 0.95)
        tw = f.measureText(name)
        c.drawString(name, -tw / 2, -Hh * 0.38, f, skia.Paint(Color=INK, AntiAlias=True))
        c.drawLine(-W * 0.44, -Hh * 0.34, W * 0.44, -Hh * 0.34, skia.Paint(Color=INK, StrokeWidth=max(1.5, W * 0.008)))
        f2 = skia.Font(tf(SERIF), Hh * 0.105)
        for i, ln in enumerate(head):
            sz = f2.getSize()
            while f2.measureText(ln) > W * 0.88:
                sz *= 0.95
                f2.setSize(sz)
            c.drawString(ln, -f2.measureText(ln) / 2, -Hh * 0.17 + i * Hh * 0.13, f2,
                         skia.Paint(Color=skia.Color(150, 30, 26), AntiAlias=True))
        # the drawing: a car on a bumpy line
        p = skia.Paint(Color=INK, AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=max(1.5, W * 0.01))
        y0 = Hh * 0.22
        path = skia.Path()
        path.moveTo(-W * 0.4, y0)
        for j in range(9):
            x = -W * 0.4 + (j + 1) * W * 0.09
            path.lineTo(x - W * 0.02, y0)
            path.lineTo(x, y0 - Hh * 0.012)
        c.drawPath(path, p)
        c.drawRoundRect(skia.Rect.MakeXYWH(-W * 0.18, y0 - Hh * 0.12, W * 0.34, Hh * 0.07), W * 0.02, W * 0.02, p)
        for cx in (-W * 0.1, W * 0.08):
            c.drawCircle(cx, y0 - Hh * 0.03, Hh * 0.028, p)
        for j in range(5):
            c.drawLine(-W * 0.4, Hh * 0.33 + j * Hh * 0.025, W * 0.4 * (0.6 if j == 4 else 1), Hh * 0.33 + j * Hh * 0.025,
                       skia.Paint(Color=skia.Color(120, 112, 100), StrokeWidth=max(1, Hh * 0.006)))
        c.restore()
        return _done(frame, rgba)
    return fx


def cracks(lines, grow=1.0, width_m=0.012):
    """Cracks across concrete: each line a list of world points on the surface, drawn up to `grow` of its length, as
    wide as width_m in perspective (tapering to the tip), a dark core with a thin sunlit lip on its far side."""
    def fx(frame, ctx):
        rgba, s = _canvas(frame)
        c = s.getCanvas()
        for ln in lines:
            uv, z = H.project(ctx['cam'], ln, ctx['w'], ctx['h'])
            if (z <= 0).any():
                continue
            n = max(2, int(round(len(uv) * min(1.0, grow))))
            for j in range(n - 1):
                k = ppm(ctx, ln[j])
                taper = 1.0 - 0.75 * j / max(1, len(uv) - 1)
                w = max(1.2, width_m * k * taper)
                (x0, y0), (x1, y1) = uv[j], uv[j + 1]
                c.drawLine(x0, y0 - w * 0.55, x1, y1 - w * 0.55, skia.Paint(
                    Color=skia.Color(255, 246, 226, 120), AntiAlias=True, StrokeWidth=max(1.0, w * 0.35),
                    StrokeCap=skia.Paint.kRound_Cap))
                c.drawLine(x0, y0, x1, y1, skia.Paint(Color=skia.Color(34, 24, 20, 235), AntiAlias=True, StrokeWidth=w,
                                                      StrokeCap=skia.Paint.kRound_Cap))
        return _done(frame, rgba)
    return fx


def crack_lines(center, n=5, length=1.6, seed=3, along=(0, 1, 0)):
    rng = np.random.default_rng(seed)
    out = []
    for k in range(n):
        a = rng.uniform(0, 2 * math.pi)
        p = np.asarray(center, float).copy()
        pts = [p.copy()]
        for j in range(8):
            a += rng.uniform(-0.6, 0.6)
            p = p + np.array([math.cos(a), math.sin(a), 0]) * length / 8
            pts.append(p.copy())
        out.append(np.array(pts))
    return out


def sparks(origin, t, n=26, seed=4, speed=2.2, life=0.35):
    """Saw sparks: short bright streaks thrown back and up from a point."""
    def fx(frame, ctx):
        rgba, s = _canvas(frame)
        c = s.getCanvas()
        rng = np.random.default_rng(seed + int(t * 20))
        for k in range(n):
            age = rng.uniform(0, life)
            d = np.array([rng.uniform(-0.4, 0.4), -rng.uniform(0.3, 1.0), rng.uniform(0.2, 0.9)])
            d /= np.linalg.norm(d)
            p0 = np.asarray(origin) + d * speed * age + np.array([0, 0, -2.0 * age * age])
            p1 = p0 - d * 0.06
            uv, z = H.project(ctx['cam'], [p0, p1], ctx['w'], ctx['h'])
            if (z <= 0).any():
                continue
            a = int(255 * (1 - age / life))
            c.drawLine(uv[0][0], uv[0][1], uv[1][0], uv[1][1],
                       skia.Paint(Color=skia.Color(255, 214, 120, a), StrokeWidth=3 * ctx['w'] / 1080, AntiAlias=True,
                                  StrokeCap=skia.Paint.kRound_Cap))
        return _done(frame, rgba)
    return fx


def dust_cloud(center, radius, u, seed=2, col=(214, 176, 140), n=14, alpha=0.85, ink=False):
    """An expanding dust cloud (u 0..1): overlapping puffs, fading at the end. Soft-edged by default, like the Blender
    world it hangs in; ink=True gives each puff a cartoon rim."""
    def fx(frame, ctx):
        if u <= 0 or u >= 1.2:
            return frame
        rng = np.random.default_rng(seed)
        rgba, s = _canvas(frame)
        c = s.getCanvas()
        k = ppm(ctx, center)
        g = 1 - (1 - min(1.0, u)) ** 3
        fade = 1.0 if u < 0.75 else max(0.0, 1 - (u - 0.75) / 0.45)
        for j in range(n):
            d = rng.normal(0, 1, 3)
            d[2] = abs(d[2]) * 0.8
            d /= np.linalg.norm(d)
            p = np.asarray(center) + d * radius * g * rng.uniform(0.3, 1.0)
            (uu, vv), z = px(ctx, p)
            if z <= 0:
                continue
            r = radius * k * rng.uniform(0.35, 0.7) * (0.4 + 0.6 * g)
            sh = rng.uniform(0.85, 1.05)
            rgb = (int(col[0] * sh), int(col[1] * sh), int(col[2] * sh))
            colr = skia.Color(*rgb, int(255 * alpha * fade))
            if ink:
                c.drawCircle(uu, vv, r, skia.Paint(Color=colr, AntiAlias=True))
                c.drawCircle(uu, vv, r, skia.Paint(Color=skia.Color(60, 44, 36, int(160 * fade)), AntiAlias=True,
                                                   Style=skia.Paint.kStroke_Style, StrokeWidth=max(2, r * 0.05)))
            else:
                shader = skia.GradientShader.MakeRadial(
                    skia.Point(uu, vv), max(1.0, r), [colr, skia.Color(*rgb, int(150 * alpha * fade)), skia.Color(*rgb, 0)],
                    [0.0, 0.55, 1.0])
                c.drawCircle(uu, vv, r, skia.Paint(Shader=shader, AntiAlias=True))
        return _done(frame, rgba)
    return fx


def sweat(at, t, seed=1):
    """Two sweat drops sliding off a head."""
    def fx(frame, ctx):
        rgba, s = _canvas(frame)
        c = s.getCanvas()
        k = ppm(ctx, at)
        for j, (dx, ph) in enumerate(((0.2, 0.0), (-0.22, 0.45))):
            u = ((t + ph) % 0.9) / 0.9
            p = np.asarray(at) + np.array([dx, 0, -0.08 * u])
            (uu, vv), z = px(ctx, p)
            r = 0.035 * k
            path = skia.Path()
            path.moveTo(uu, vv - r * 1.8)
            path.quadTo(uu + r, vv - r * 0.2, uu, vv + r)
            path.quadTo(uu - r, vv - r * 0.2, uu, vv - r * 1.8)
            c.drawPath(path, skia.Paint(Color=skia.Color(140, 200, 245, 235), AntiAlias=True))
            c.drawPath(path, skia.Paint(Color=INK, AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=max(2, r * 0.18)))
        return _done(frame, rgba)
    return fx


def flash(a):
    def fx(frame, ctx):
        if a <= 0:
            return frame
        return (frame.astype(np.float32) * (1 - a) + 255 * a).astype(np.uint8)
    return fx


def shimmer(t, amp=3.0, y0=0.45, freq=0.035):
    """Heat haze: the lower part of the plate wobbles sideways a few pixels (a plate effect, before the people)."""
    def fx(frame, ctx):
        h, w = frame.shape[:2]
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        ramp = np.clip((yy / h - y0) / 0.2, 0, 1) * (1 - np.clip((yy / h - 0.85) / 0.15, 0, 1))
        k = w / 1080
        dx = amp * k * ramp * np.sin(yy * freq / k + t * 9.0) * np.sin(xx * 0.011 / k + t * 3.1)
        return cv2.remap(frame, xx + dx, yy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    return fx


def lines_hot(t):
    """Wavy heat lines rising (for the hottest day)."""
    def fx(frame, ctx):
        rgba, s = _canvas(frame)
        c = s.getCanvas()
        w, h = ctx['w'], ctx['h']
        for j in range(5):
            x0 = w * (0.12 + j * 0.19)
            u = ((t * 0.7 + j * 0.23) % 1.0)
            y0 = h * (0.62 - u * 0.25)
            path = skia.Path()
            path.moveTo(x0, y0)
            for q in range(1, 7):
                path.lineTo(x0 + 10 * w / 1080 * math.sin(q * 1.3 + t * 6), y0 - q * h * 0.012)
            c.drawPath(path, skia.Paint(Color=skia.Color(255, 250, 235, int(140 * math.sin(u * math.pi))), AntiAlias=True,
                                        Style=skia.Paint.kStroke_Style, StrokeWidth=5 * w / 1080,
                                        StrokeCap=skia.Paint.kRound_Cap))
        return _done(frame, rgba)
    return fx


def _haze_mix(col, p, cam):
    """Fade a colour into the canyon haze the way the Blender materials do (deep and far things go pale)."""
    hz = np.array([216, 210, 204], float)
    d = float(np.linalg.norm(np.asarray(p, float) - np.asarray(cam['eye'], float)))
    f = max(1 - math.exp(-d / 3500.0), min(0.96, max(0.0, (-p[2] - 30.0) / 160.0) * 0.96))
    return tuple(int(round(v)) for v in (np.asarray(col, float) * (1 - f) + hz * f))


def birds(center, t, n=5, radius=25.0, seed=3, span=2.2, speed=0.22, height=8.0, col=(48, 34, 30)):
    """Big birds wheeling on a thermal over the canyon: dark flapping Vs circling a world point, smaller and paler the
    farther and deeper they are."""
    rng = np.random.default_rng(seed)
    ph = rng.uniform(0, 2 * math.pi, n)
    rr = radius * rng.uniform(0.45, 1.0, n)
    dz = rng.uniform(-0.5, 0.5, n) * height
    sp = speed * rng.uniform(0.75, 1.25, n)
    fl = rng.uniform(2.6, 3.4, n)
    glide = rng.random(n) < 0.5
    cx, cy, cz = center

    def fx(frame, ctx):
        rgba, s = _canvas(frame)
        c = s.getCanvas()
        for i in range(n):
            a = ph[i] + sp[i] * t
            p = (cx + rr[i] * math.cos(a), cy + rr[i] * math.sin(a), cz + dz[i] + 1.5 * math.sin(0.7 * t + i))
            (u, v), z = px(ctx, p)
            if z <= 0:
                continue
            k = max(2.2, span / 2 * ppm(ctx, p))
            w = 0.25 if glide[i] else 0.5 + 0.5 * math.sin(2 * math.pi * fl[i] * t + ph[i])
            hd = math.atan2(math.cos(a), -math.sin(a))          # heading along the circle, for a little bank
            bank = 0.25 * math.sin(hd)
            cr, cg, cb = _haze_mix(col, p, ctx['cam'])
            path = skia.Path()
            path.moveTo(u - k, v - k * (0.45 * w + bank))
            path.quadTo(u - k * 0.45, v - k * (0.05 + 0.3 * w), u, v + k * 0.1)
            path.quadTo(u + k * 0.45, v - k * (0.05 + 0.3 * w), u + k, v - k * (0.45 * w - bank))
            c.drawPath(path, skia.Paint(Color=skia.Color(cr, cg, cb, 235), AntiAlias=True,
                                        Style=skia.Paint.kStroke_Style, StrokeWidth=max(1.3, k * 0.2),
                                        StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join))
        return _done(frame, rgba)
    return fx


def debris(origin, u, n=22, seed=6, speed=7.0, size=0.35, col=(226, 220, 208)):
    """Chunks of concrete thrown out of a burst: tumbling grey polygons on parabolas, u seconds after it."""
    rng = np.random.default_rng(seed)
    vel = np.c_[rng.normal(0, 0.5, n), rng.normal(0, 0.5, n), rng.uniform(0.6, 1.2, n)] * speed
    sz = size * rng.uniform(0.3, 1.0, n)
    spin = rng.uniform(-9, 9, n)
    shapes = [rng.uniform(0.55, 1.0, 5) for _ in range(n)]

    def fx(frame, ctx):
        if u <= 0:
            return frame
        rgba, s = _canvas(frame)
        c = s.getCanvas()
        for i in range(n):
            p = np.asarray(origin, float) + vel[i] * u + np.array([0, 0, -4.9 * u * u])
            if p[2] < origin[2] - 1.5:
                continue
            (x, y), z = px(ctx, p)
            if z <= 0:
                continue
            k = max(2.0, sz[i] * ppm(ctx, p))
            path = skia.Path()
            for j in range(5):
                a = spin[i] * u + j * 2 * math.pi / 5
                q = (x + k * shapes[i][j] * math.cos(a), y + k * shapes[i][j] * math.sin(a))
                path.moveTo(*q) if j == 0 else path.lineTo(*q)
            path.close()
            shade = 0.75 + 0.25 * math.sin(spin[i] * u)
            c.drawPath(path, skia.Paint(Color=skia.Color(*[int(v * shade) for v in col]), AntiAlias=True))
            c.drawPath(path, skia.Paint(Color=skia.Color(90, 80, 72), AntiAlias=True, Style=skia.Paint.kStroke_Style,
                                        StrokeWidth=max(1.0, k * 0.12)))
        return _done(frame, rgba)
    return fx
