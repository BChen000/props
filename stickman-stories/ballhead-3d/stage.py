"""stage: assets, frames and captions for the 3D ball-head Shorts.

  lib = Lib(Renderer(1080, 1920))     uploads meshes and textures once (faces, hair, outfits, hats, procedural tex)
  frame = shoot(lib, items, cam, env, post=..., sprites=..., lamps=...)   -> uint8 RGB (H, W, 3)
  caption(frame, text, age)           draws the references' word caption onto the frame (in place)

Cameras are dicts: eye, target, fov (vertical degrees), roll. env: see toon3d.Renderer.render and LIGHT presets.
"""
import math
import os

import numpy as np
import skia

import faces
import geo
import outfits
import people
import post3d
import tex
from toon3d import Renderer, look_at

HERE = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------- settings
CAP_FONT = os.environ.get('CAP_FONT', os.path.join(HERE, 'fonts', 'Montserrat[wght].ttf'))
CAP_WGHT = 800                # Montserrat ExtraBold
CAP_SIZE = 66                 # px at 1080 wide; one to three words, white with a black outline
CAP_STROKE = 11
CAP_Y = 0.705                 # caption centre, as a fraction of the frame height (measured on the references)

LIGHT = {   # lighting presets measured by eye on the reference frames
    'sunny': dict(sun_dir=(0.45, -0.55, 0.70), sun_col=(1.7, 1.58, 1.38), amb_top=(0.34, 0.44, 0.64),
                  amb_bot=(0.26, 0.22, 0.17), sky='sky:day', fog_col=(0.78, 0.86, 0.96), fog_d=0.012, fog_start=12,
                  fog_max=0.6, ramp=(-0.08, 0.22), rim=0.0, shadow=dict(radius=6.0, soft=2.2)),
    'desert': dict(sun_dir=(-0.5, -0.45, 0.72), sun_col=(1.75, 1.5, 1.2), amb_top=(0.34, 0.42, 0.62),
                   amb_bot=(0.34, 0.2, 0.13), sky='sky:day', fog_col=(0.9, 0.78, 0.7), fog_d=0.01, fog_start=15,
                   fog_max=0.5, ramp=(-0.08, 0.22), shadow=dict(radius=6.0, soft=2.2)),
    'golden': dict(sun_dir=(0.6, 0.2, 0.28), sun_col=(2.8, 1.9, 1.1), amb_top=(0.48, 0.45, 0.70),
                   amb_bot=(0.45, 0.28, 0.20), sky='sky:sunset', fog_col=(0.95, 0.66, 0.5), fog_d=0.02, fog_start=8,
                   fog_max=0.7, ramp=(-0.1, 0.2), rim=0.5, rim_col=(1.0, 0.7, 0.4), shadow=dict(radius=6.0, soft=2.4)),
    'night': dict(sun_dir=(-0.3, 0.4, 0.8), sun_col=(0.35, 0.45, 0.8), amb_top=(0.16, 0.2, 0.38),
                  amb_bot=(0.08, 0.08, 0.14), sky='sky:night', fog_col=(0.05, 0.07, 0.15), fog_d=0.03, fog_start=6,
                  fog_max=0.8, ramp=(-0.1, 0.25), rim=0.25, rim_col=(0.5, 0.6, 1.0), shadow=dict(radius=6.0, soft=2.5)),
    'office': dict(sun_dir=(0.25, -0.35, 0.9), sun_col=(1.4, 1.38, 1.32), amb_top=(0.80, 0.82, 0.88),
                   amb_bot=(0.45, 0.45, 0.50), sky=None, fog_col=(0.8, 0.82, 0.86), fog_d=0.0, ramp=(-0.15, 0.3),
                   shadow=dict(radius=5.0, soft=3.0)),
    'store': dict(sun_dir=(0.2, -0.3, 0.92), sun_col=(1.5, 1.48, 1.4), amb_top=(0.85, 0.86, 0.9),
                  amb_bot=(0.5, 0.48, 0.46), sky=None, fog_col=(0.85, 0.86, 0.88), fog_d=0.0, ramp=(-0.15, 0.3),
                  shadow=dict(radius=6.0, soft=3.0)),
    'warm_room': dict(sun_dir=(0.4, -0.2, 0.85), sun_col=(1.6, 1.3, 1.0), amb_top=(0.60, 0.50, 0.46),
                      amb_bot=(0.32, 0.24, 0.20), sky=None, fog_col=(0.3, 0.2, 0.15), fog_d=0.0, ramp=(-0.12, 0.28),
                      shadow=dict(radius=5.0, soft=2.5)),
}


# ---------------------------------------------------------------- the asset library
class Lib:
    def __init__(self, r=None, w=1080, h=1920):
        self.r = r or Renderer(w, h)
        self._hats = {}

    @property
    def w(self):
        return self.r.w

    @property
    def h(self):
        return self.r.h

    def mesh(self, key, builder=None):
        if not self.r.mesh(key):
            self.r.mesh(key, builder() if callable(builder) else builder)
        return key

    def dynamic(self, key, m):
        self.r.mesh(key, m)
        return key

    def tex(self, name, kw=None, **kw2):
        kw = dict(kw or {})
        kw.update(kw2)
        k = tex.key(name, **kw)
        if not self.r.texture(k):
            self.r.texture(k, tex.get(name, **kw))
        return k

    def sky(self, kind):
        return self.tex('sky', kind=kind)

    def face(self, expr, style=None, mouth=None, blink=False, gaze=None):
        st = tuple(sorted((style or {}).items()))
        g = (0.0, 0.0) if gaze is None else (round(float(gaze[0]), 2), round(float(gaze[1]), 2))
        k = f'face:{expr}:{st}:{mouth}:{int(bool(blink))}:{g}'
        if not self.r.texture(k):
            self.r.texture(k, faces.face_tex(expr, dict(st), mouth, blink, look=g), repeat=False)
        return k

    def hair(self, style, colr, shine=None):
        k = f'hair:{style}:{colr}:{shine}'
        if not self.r.texture(k):
            # no anisotropic filtering: on llvmpipe it leaves a dotted seam down the back of the head
            self.r.texture(k, faces.hair_tex(style, colr, shine=shine), repeat=True, aniso=1.0)
        return k

    def outfit(self, kind, top, bottom, trim, extra):
        ex = tuple(sorted((extra or {}).items()))
        k = f'outfit:{kind}:{top}:{bottom}:{trim}:{ex}'
        if not self.r.texture(k):
            self.r.texture(k, outfits.outfit_tex(kind, top, bottom, trim, dict(ex)))
        return k

    def hat(self, kind, col, trim):
        k = (kind, col, trim)
        if k not in self._hats:
            parts = []
            for i, (m, c, ex) in enumerate(people.hat_mesh(kind, col, trim)):
                mk = f'hat:{kind}:{col}:{trim}:{i}'
                self.r.mesh(mk, m)
                ex = dict(ex)
                if 'tex' in ex and isinstance(ex['tex'], tuple):
                    name, kw = ex['tex']
                    ex['tex'] = self.tex(name, kw)
                parts.append((mk, c, ex))
            self._hats[k] = parts
        return self._hats[k]

    def label(self, text, col='#FFFFFF', ink='#1C1614', w=512, h=180):
        k = f'label:{text}:{col}:{ink}'
        if not self.r.texture(k):
            arr = np.zeros((h, w, 4), np.uint8)
            s = skia.Surface(arr)
            c = s.getCanvas()
            f = skia.Font(_typeface(), 112)
            tw = f.measureText(text)
            sc = min(1.0, (w - 40) / max(tw, 1))
            f.setSize(112 * sc)
            tw = f.measureText(text)
            p = skia.Paint(AntiAlias=True, Color=skia.Color(*faces._rgb(ink)), Style=skia.Paint.kStroke_Style,
                           StrokeWidth=10, StrokeJoin=skia.Paint.kRound_Join)
            c.drawString(text, (w - tw) / 2, h * 0.5 + 40 * sc, f, p)
            c.drawString(text, (w - tw) / 2, h * 0.5 + 40 * sc, f, skia.Paint(AntiAlias=True,
                                                                               Color=skia.Color(*faces._rgb(col))))
            self.r.texture(k, arr, repeat=False)
        return k

    def text_tex(self, text, col='#FFFFFF', ink='#1C1614', size=200, w=None, h=None, font=None, wght=800, stroke=14):
        k = f'text:{text}:{col}:{ink}:{size}:{w}:{h}:{wght}:{stroke}'
        if not self.r.texture(k):
            tf = _typeface(wght)
            f = skia.Font(tf, size)
            tw = f.measureText(text)
            W_ = w or int(tw + stroke * 2 + 20)
            H_ = h or int(size * 1.35)
            arr = np.zeros((H_, W_, 4), np.uint8)
            s = skia.Surface(arr)
            c = s.getCanvas()
            x, y = (W_ - tw) / 2, H_ / 2 + size * 0.36
            if stroke:
                c.drawString(text, x, y, f, skia.Paint(AntiAlias=True, Color=skia.Color(*faces._rgb(ink)),
                                                       Style=skia.Paint.kStroke_Style, StrokeWidth=stroke,
                                                       StrokeJoin=skia.Paint.kRound_Join))
            c.drawString(text, x, y, f, skia.Paint(AntiAlias=True, Color=skia.Color(*faces._rgb(col))))
            self.r.texture(k, arr, repeat=False)
        return k


_TF = {}


def _typeface(wght=CAP_WGHT):
    if wght not in _TF:
        tf = None
        for path in (CAP_FONT, '/usr/share/fonts/truetype/google-fonts/ofl/montserrat/Montserrat[wght].ttf'):
            if os.path.exists(path):
                base = skia.Typeface.MakeFromFile(path)
                if base is not None:
                    arg = skia.FontArguments()
                    tag = (ord('w') << 24) | (ord('g') << 16) | (ord('h') << 8) | ord('t')
                    coords = skia.FontArguments.VariationPosition.Coordinates(
                        [skia.FontArguments.VariationPosition.Coordinate(tag, float(wght))])
                    arg.setVariationDesignPosition(skia.FontArguments.VariationPosition(coords))
                    tf = base.makeClone(arg)
                    break
        if tf is None:
            tf = skia.Typeface('DejaVu Sans', skia.FontStyle.Bold())
        _TF[wght] = tf
    return _TF[wght]


# ---------------------------------------------------------------- sprites
def billboard(cam, pos, size, aspect=1.0, spin=0.0):
    """A matrix that turns geo.quad(1, 1) to face the camera at pos, size metres tall."""
    V = look_at(cam['eye'], cam['target'], cam.get('up', (0, 0, 1)), cam.get('roll', 0.0))
    s_, u_, b_ = V[0, :3], V[1, :3], V[2, :3]
    f_ = -b_
    if spin:
        c, sn = math.cos(spin), math.sin(spin)
        s_, u_ = s_ * c + u_ * sn, -s_ * sn + u_ * c
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = s_ * size * aspect, f_ * size, u_ * size, pos
    return M


def person_sprites(lib, cam, anchors):
    out = []
    for kind, pos, size, a in anchors.get('sprites', []):
        if kind == 'Z':
            k = lib.text_tex('Z', '#FFFFFF', '#1C1614', 220, stroke=20)
            out.append((lib.mesh('quad', lambda: geo.quad(1, 1)), billboard(cam, pos, size), dict(mode='alpha', tex=k,
                                                                                                 a=a)))
        elif kind == 'glow':
            out.append((lib.mesh('quad', lambda: geo.quad(1, 1)), billboard(cam, pos, size),
                        dict(mode='add', col=(1.0, 0.85, 0.5), a=a, soft=1.0)))
    return out


def blob(lib, pos, r=0.3, a=0.35):
    """A soft contact shadow on the ground under someone (multiplied)."""
    m = lib.mesh('blob', lambda: geo.disc(1.0, 32))
    return (m, geo.chain(geo.T(pos[0], pos[1], 0.004), geo.S(r, r, 1)), dict(mode='mul', a=a, soft=1.0))


# ---------------------------------------------------------------- one frame
def shoot(lib, items, cam, env, post=None, sprites=(), lamps=()):
    env = dict(env)
    if env.get('sky') and isinstance(env['sky'], str) and env['sky'].startswith('sky:'):
        env['sky'] = lib.sky(env['sky'].split(':', 1)[1])
    if env.get('shadow') is not None:
        sh = dict(env['shadow'])
        sh.setdefault('center', cam['target'])
        env['shadow'] = sh
    img = lib.r.render(items, cam, env, sprites=sprites, lamps=lamps)
    return post3d.finish(img, post)


# ---------------------------------------------------------------- captions
def caption(frame, text, age=1.0, y=None, size=CAP_SIZE, pop=True):
    """The references' captions: white Montserrat ExtraBold with a heavy black outline and a soft drop shadow,
    one to three words, centred at 70% of the height. age: seconds since the words started (pops in over 3 frames)."""
    if age < 0 or not text:
        return frame
    h, w = frame.shape[:2]
    k = w / 1080.0
    size *= k
    yc = (CAP_Y if y is None else y) * h
    tf = _typeface()
    f = skia.Font(tf, size)
    tw = f.measureText(text)
    while tw > w - 90 * k:
        size *= 0.93
        f.setSize(size)
        tw = f.measureText(text)
    sc = 1.0
    if pop:
        u = min(1.0, age / 0.1)
        sc = 0.86 + 0.14 * (1 - (1 - u) ** 3)
    rgba = np.dstack([frame, np.full(frame.shape[:2], 255, np.uint8)])
    surf = skia.Surface(rgba)
    c = surf.getCanvas()
    c.save()
    c.translate(w / 2, yc)
    c.scale(sc, sc)
    x, yb = -tw / 2, size * 0.36
    sh = skia.Paint(AntiAlias=True, Color=skia.Color(0, 0, 0, 110), Style=skia.Paint.kStroke_Style,
                    StrokeWidth=CAP_STROKE * k * 1.6, StrokeJoin=skia.Paint.kRound_Join,
                    MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 6 * k))
    c.drawString(text, x + 2 * k, yb + 5 * k, f, sh)
    st = skia.Paint(AntiAlias=True, Color=skia.Color(0, 0, 0, 255), Style=skia.Paint.kStroke_Style,
                    StrokeWidth=CAP_STROKE * k, StrokeJoin=skia.Paint.kRound_Join)
    c.drawString(text, x, yb, f, st)
    c.drawString(text, x, yb, f, skia.Paint(AntiAlias=True, Color=skia.Color(255, 255, 255, 255)))
    c.restore()
    frame[...] = rgba[..., :3]
    return frame
