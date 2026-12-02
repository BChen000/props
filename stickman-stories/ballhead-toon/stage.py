"""stage: assets, frames and captions for the 3D ball-head Shorts.

  lib = Lib(Renderer(1080, 1920))     uploads meshes and textures once (faces, hair, outfits, hats, procedural tex)
  frame = shoot(lib, items, cam, env, post=..., sprites=..., lamps=..., view=...)   -> uint8 RGB (H, W, 3)
  caption(frame, text, age)           draws the references' word caption onto the frame (in place)
  attach(prop_items, anchors)         makes props part of a person's cut-out (held, worn, on the head)

People are cut-outs, as in the references: every item a Person.pose() returns carries mat['cut'], and shoot() draws
each person flat with a level orthographic camera looking along `view` (a horizontal direction: the shot's, so camera
moves inside a shot don't redraw them), then stands the drawing in the set as a screen-facing card at the feet's depth.
CUTOUTS=0 in the environment draws them as real 3D again (the look before Nov 30 2026).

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
CAP_FONT = os.environ.get('CAP_FONT', os.path.join(HERE, 'fonts', 'KOMIKAX_.ttf'))     # Komika Axis (get_fonts.py)
LABEL_FONT = os.path.join(HERE, 'fonts', 'Montserrat[wght].ttf')                      # text painted on props
CAP_WGHT = 800                # labels: Montserrat ExtraBold
# captions, measured on the cheese-and-pirates reference (Dec 1 2026; 814x1448 recording scaled to 1080x1920):
CAP_SIZE = 57                 # px at 1080 wide: caps 49 px tall
CAP_STROKE = 8                # black outline (centred stroke: 4 px shows outside the white)
CAP_SHADOW = (4.0, 6.5)       # a hard black copy of the words, down and right (px at 1080)
CAP_GLOW = (7.0, 0.42)        # and a soft dark glow round all of it: blur sigma (px at 1080), opacity
CAP_Y = 0.6664                # centre of the caps, as a fraction of the frame height
LOOK_ENV = {}                 # merged into every frame's light: dict(set_ink=0, edge_amt=0, ramp=...) for a soft CG set
CAP_LOOK = os.environ.get('CAP_LOOK', 'komika')   # 'sans': the cut-out references' captions (see caption_sans)
SANS_WGHT, SANS_SIZE, SANS_STROKE, SANS_Y = 800, 66, 11, 0.705   # Montserrat ExtraBold, mixed case, at 70% height
CAP_MAX_W = 0.86              # longer captions shrink to fit this fraction of the width

# the heads' key light (toon3d): linear colours that post3d turns into the reference's cream and light blue in daylight
HEAD_KEY = dict(lit=(1.36, 0.82, 0.50), shade=(0.29, 0.40, 0.57), cam=(-0.22, 0.97, 0.06), ramp=(-0.5, -0.24))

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
    # the castle (Castle Bees): a high warm sun, a deep blue cel-shaded sky
    'castle_day': dict(sun_dir=(-0.42, -0.38, 0.82), sun_col=(1.9, 1.62, 1.28), amb_top=(0.36, 0.42, 0.62),
                       amb_bot=(0.30, 0.22, 0.16), sky='toon:day', fog_col=(0.55, 0.7, 0.95), fog_d=0.004,
                       fog_start=40, fog_max=0.45, ramp=(-0.1, 0.25), shadow=dict(radius=9.0, soft=2.2)),
    'castle_dawn': dict(sun_dir=(-0.75, -0.45, 0.42), sun_col=(2.3, 1.62, 1.08), amb_top=(0.46, 0.42, 0.66),
                        amb_bot=(0.38, 0.26, 0.22), sky='toon:dawn', fog_col=(0.85, 0.66, 0.66), fog_d=0.008,
                        fog_start=20, fog_max=0.6, ramp=(-0.1, 0.22), shadow=dict(radius=9.0, soft=2.4)),
    'castle_night': dict(sun_dir=(0.25, 0.35, 0.9), sun_col=(0.34, 0.38, 0.72), amb_top=(0.2, 0.2, 0.42),
                         amb_bot=(0.1, 0.08, 0.18), sky='toon:storm', fog_col=(0.12, 0.12, 0.26), fog_d=0.03,
                         fog_start=5, fog_max=0.75, ramp=(-0.1, 0.25), rim=0.3, rim_col=(0.55, 0.6, 1.0),
                         shadow=dict(radius=8.0, soft=2.5), head_lit_mul=1.5, head_shade_mul=1.3),
    'cellar': dict(sun_dir=(0.35, -0.45, 0.82), sun_col=(0.5, 0.38, 0.26), amb_top=(0.32, 0.25, 0.2),
                   amb_bot=(0.16, 0.12, 0.1), sky=None, fog_col=(0.12, 0.08, 0.06), fog_d=0.05, fog_start=4,
                   fog_max=0.5, ramp=(-0.12, 0.25), shadow=dict(radius=6.0, soft=2.6), head_lit_mul=1.6,
                   head_shade_mul=1.4),
    'warm_room': dict(sun_dir=(0.4, -0.2, 0.85), sun_col=(1.6, 1.3, 1.0), amb_top=(0.60, 0.50, 0.46),
                      amb_bot=(0.32, 0.24, 0.20), sky=None, fog_col=(0.3, 0.2, 0.15), fog_d=0.0, ramp=(-0.12, 0.28),
                      shadow=dict(radius=5.0, soft=2.5)),
}


# the cut-outs (people drawn flat and stood in the 3D set as cards, as in the references)
CUTOUTS = os.environ.get('CUTOUTS', '0') != '0'
CUT_SUN = (-0.45, 0.55, 0.70)  # the drawings' light: from the upper left, towards the viewer (right, up, out)
CUT_LIGHT = 'sunny'            # the drawings' light colours; a scene's light tints the cards relative to this
CUT_SUN_W = 0.65               # how much of a scene's sun reaches a card (the sun's direction is ignored)
CUT_BIAS = 0.15                # metres a card stands in front of the feet, so the floor never cuts the legs
CUT_BIAS_SIT = 0.4             # sitting: in front of the chair or bench too
CUT_PAD = 0.035                # metres of margin round a drawing
CUT_SS = (1.5, 1.25, 450, 1300) # supersampling: 1.5x for drawings under 450 px tall, 1.25x over 1300 px
CUT_MARGIN = 12                # px beyond the frame edge a drawing is kept (for blur)
CUT_INK = 1.0                  # outline width multiplier for the drawings (the dragon-jar reference: ~1.8)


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

    def limb_key(self):
        """A key for one pose's arms-and-legs mesh, unique within the frame (shoot() starts the count again).
        Keys made from Python ids collided when Person objects were made and dropped in a loop."""
        n = getattr(self, '_limb_n', 0)
        self._limb_n = n + 1
        return f'limbs:{n}'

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
        for path in (LABEL_FONT, '/usr/share/fonts/truetype/google-fonts/ofl/montserrat/Montserrat[wght].ttf'):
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
    cut = anchors.get('cut')
    for kind, pos, size, a in anchors.get('sprites', []):
        tag = dict(cut=cut, pos=np.asarray(pos, float), size=float(size)) if cut is not None else {}
        if kind == 'Z':
            k = lib.text_tex('Z', '#FFFFFF', '#1C1614', 220, stroke=20)
            out.append((lib.mesh('quad', lambda: geo.quad(1, 1)), billboard(cam, pos, size),
                        dict(mode='alpha', tex=k, a=a, **tag)))
        elif kind == 'glow':
            out.append((lib.mesh('quad', lambda: geo.quad(1, 1)), billboard(cam, pos, size),
                        dict(mode='add', col=(1.0, 0.85, 0.5), a=a, soft=1.0, **tag)))
    return out


def attach(items, anchors):
    """Props that belong to a person's drawing (in a hand, on the head): they're drawn into the person's cut-out."""
    cut = anchors.get('cut') if isinstance(anchors, dict) else anchors
    if cut is None:
        return list(items)
    return [(m, M, dict(mat, cut=cut)) for m, M, mat in items]


def blob(lib, pos, r=0.3, a=0.35):
    """A soft contact shadow on the ground under someone (multiplied)."""
    m = lib.mesh('blob', lambda: geo.disc(1.0, 32))
    return (m, geo.chain(geo.T(pos[0], pos[1], 0.004), geo.S(r, r, 1)), dict(mode='mul', a=a, soft=1.0))


# ---------------------------------------------------------------- cut-outs
def view_dir(cam):
    """The horizontal direction a camera looks in: people are drawn as seen from this side."""
    f = np.subtract(cam['target'], cam['eye']).astype(float)
    d = np.array([f[0], f[1], 0.0])
    n = np.linalg.norm(d)
    if n < 1e-6:                          # looking straight down or up: use the camera's up instead
        up = np.asarray(cam.get('up', (0, 1, 0)), float)
        d, n = np.array([up[0], up[1], 0.0]), np.linalg.norm(up[:2])
        if n < 1e-6:
            return np.array([0.0, 1.0, 0.0])
    return d / n


def people_light(env, lamps, at):
    """The scene's light on a card, relative to the drawings' own light (1 = drawn colours): dark scenes darken
    people, coloured light tints them, lamps nearby add to it. env['people_light'] overrides it."""
    if env.get('people_light') is not None:
        return np.asarray(env['people_light'], float)

    def level(e):
        amb = 0.5 * (np.asarray(e.get('amb_top', (0.45, 0.55, 0.75)), float) +
                     np.asarray(e.get('amb_bot', (0.30, 0.26, 0.22)), float))
        return amb + np.asarray(e.get('sun_col', (2.2, 2.0, 1.8)), float) * CUT_SUN_W
    L = level(env)
    for lp in lamps:
        d = float(np.linalg.norm(np.subtract(lp['pos'], at)))
        rr = d / max(lp.get('range', 6.0), 1e-3)
        win = max(0.0, 1.0 - rr * rr)
        L = L + np.asarray(lp['col'], float) * lp.get('energy', 1.0) * win * win / (1.0 + d * d * 0.6) * 0.6
    return np.clip(L / level(LIGHT[CUT_LIGHT]), 0.04, 1.8)


def _pack(sizes, S):
    """Shelf-packs (w, h) rectangles into an S x S atlas: positions, or None if they don't fit."""
    order = sorted(range(len(sizes)), key=lambda i: -sizes[i][1])
    pos = [None] * len(sizes)
    x = y = shelf = 0
    for i in order:
        w, h = sizes[i]
        if w > S or h > S:
            return None
        if x + w > S:
            x, y, shelf = 0, y + shelf, 0
        if y + h > S:
            return None
        pos[i] = (x, y)
        x += w + 1
        shelf = max(shelf, h + 1)
    return pos


def plan_cutouts(lib, groups, cam, env, lamps, view=None):
    """Works out where each person's card goes, what part of the drawing is on screen, at what resolution, in what
    light, and packs the drawings into the atlas. groups: [(cut, items)]. Returns (cutouts, mappers): cutouts for
    toon3d.Renderer.render, mappers[id(cut)](world point) -> (world point on the card, scale) for sprites."""
    from toon3d import ATLAS
    r = lib.r
    W, H = r.w, r.h
    V = look_at(cam['eye'], cam['target'], cam.get('up', (0, 0, 1)), cam.get('roll', 0.0))
    Vi = np.linalg.inv(V)
    near = cam.get('near', 0.05)
    focal = (H / 2) / math.tan(math.radians(cam['fov']) / 2)
    D = view_dir(cam) if view is None else np.asarray(view, float) / np.linalg.norm(view)
    Z = np.array([0.0, 0.0, 1.0])
    Rr = np.cross(D, Z)
    Rr /= np.linalg.norm(Rr)
    upv = V[:3, :3] @ Z
    upv = np.array([upv[0], upv[1], 0.0])
    upv = upv / np.linalg.norm(upv) if np.linalg.norm(upv) > 1e-6 else np.array([0.0, 1.0, 0.0])
    rgv = np.array([upv[1], -upv[0], 0.0])
    sun = CUT_SUN[0] * Rr + CUT_SUN[1] * Z - CUT_SUN[2] * D
    sun /= np.linalg.norm(sun)
    st = LIGHT[CUT_LIGHT]
    studio = dict(sun_col=st['sun_col'], amb_top=st['amb_top'], amb_bot=st['amb_bot'], ramp=st.get('ramp'))
    m = CUT_MARGIN
    plans, mappers = [], {}
    for cut, its in groups:
        F = np.asarray(cut['foot'], float)
        Fv = V @ np.r_[F, 1.0]
        depth = -Fv[2]
        if depth < near * 4:
            continue
        sc = float(cut.get('scale', 1.0))
        us, vs = [], []
        for mesh, M, mat in its:
            lo, hi = r.meshes[mesh].bound
            cs = np.array([[x, y, z, 1.0] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
            wc = (np.asarray(M, float) @ cs.T).T[:, :3] - F
            us.append(wc @ Rr)
            vs.append(wc @ Z)
        us, vs = np.concatenate(us), np.concatenate(vs)
        pad = CUT_PAD * sc
        u0, u1, v0, v1 = us.min() - pad, us.max() + pad, vs.min() - pad, vs.max() + pad
        bias = (CUT_BIAS_SIT if cut.get('sit') else CUT_BIAS) * sc
        zc = max(depth - bias, near * 2, depth * 0.5)
        k = zc / depth
        A = Fv[:3] * k
        ppm = focal / depth                               # screen px per metre of the drawing
        sF = np.array([W / 2 + focal * Fv[0] / depth, H / 2 + focal * Fv[1] / depth])
        # the part of the drawing on screen (plus a margin)
        Rm = np.array([[rgv[0], upv[0]], [rgv[1], upv[1]]])
        corners = np.array([[-m, -m], [W + m, -m], [-m, H + m], [W + m, H + m]], float)
        uv = (Rm.T @ ((corners - sF).T / ppm)).T
        cu0, cu1 = max(u0, uv[:, 0].min()), min(u1, uv[:, 0].max())
        cv0, cv1 = max(v0, uv[:, 1].min()), min(v1, uv[:, 1].max())
        if cu1 <= cu0 or cv1 <= cv0:
            continue
        hpx = (v1 - v0) * ppm
        s0, s1, h0, h1 = CUT_SS
        ss = s0 + (s1 - s0) * min(1.0, max(0.0, (hpx - h0) / (h1 - h0)))
        if CUT_INK != 1.0:
            its = [(mm, MM, dict(mt, ink=mt['ink'] * CUT_INK, ink_px=mt.get('ink_px', 2.2) * CUT_INK,
                                 ink_max=mt.get('ink_max', 22.0) * CUT_INK)) if mt.get('ink') else (mm, MM, mt)
                   for mm, MM, mt in its]
        plans.append(dict(cut=cut, items=its, F=F, A=A, k=k, ppm=ppm, ss=ss, crop=(cu0, cu1, cv0, cv1), zc=zc))

        def mapper(p, F=F, A=A, k=k):
            d = np.asarray(p, float) - F
            vp = A + k * ((d @ Rr) * rgv + (d @ Z) * upv) + np.array([0, 0, 0.03])
            return (Vi @ np.r_[vp, 1.0])[:3], k
        mappers[id(cut)] = mapper
    if not plans:
        return [], mappers
    shrink = 1.0
    while True:
        sizes = []
        for p in plans:
            cu0, cu1, cv0, cv1 = p['crop']
            ppc = p['ppm'] * p['ss'] * shrink
            sizes.append((max(2, int(math.ceil((cu1 - cu0) * ppc))), max(2, int(math.ceil((cv1 - cv0) * ppc)))))
        pos = _pack(sizes, ATLAS)
        if pos is not None:
            break
        shrink *= 0.85
    out = []
    res0 = W / 1080.0
    for p, (cw, ch), (x, y) in zip(plans, sizes, pos):
        cu0, cu1, cv0, cv1 = p['crop']
        ppc = p['ppm'] * p['ss'] * shrink
        uc, vc = (cu0 + cu1) / 2, (cv0 + cv1) / 2
        hu, hv = cw / (2 * ppc), ch / (2 * ppc)
        F = p['F']
        eye = F + Rr * uc + Z * vc - D * 30.0
        Vo = look_at(eye, eye + D, (0, 0, 1))
        Po = np.eye(4)
        Po[0, 0], Po[1, 1] = 1.0 / hu, 1.0 / hv
        Po[2, 2], Po[2, 3] = -2.0 / 59.9, -60.1 / 59.9
        job = dict(items=p['items'], V=Vo, P=Po, rect=(x, y, cw, ch), eye=eye, sun_dir=sun, env=studio,
                   pw=1.0 / ppc, res=res0 * p['ss'] * shrink)
        A, k = p['A'], p['k']
        hu_, hv_ = hu - 0.5 / ppc, hv - 0.5 / ppc            # the card spans the texel centres it samples
        card = dict(c0=A + k * ((uc - hu_) * rgv + (vc - hv_) * upv), cx=k * 2 * hu_ * rgv, cy=k * 2 * hv_ * upv,
                    uvr=((x + 0.5) / ATLAS, (y + 0.5) / ATLAS, (x + cw - 0.5) / ATLAS, (y + ch - 0.5) / ATLAS),
                    light=people_light(env, lamps, F + Z * 1.0))
        out.append(dict(job=job, card=card))
    return out, mappers


# ---------------------------------------------------------------- one frame
def head_key(env):
    """The heads' own light (toon3d's head key): calibrated so a default head comes out as the reference's warm cream
    (248, 228, 200) on top and light blue (168, 195, 216) underneath in daylight; other light presets scale both, the
    cream by the scene's key light and the blue by its ambient. env['head_key'] (a dict, or False) overrides it."""
    hk = env.get('head_key')
    if hk is False:
        return None
    if isinstance(hk, dict):
        return dict(HEAD_KEY, skin=_lin(people.SKIN), **hk)
    day = LIGHT['sunny']

    def key(e):
        return np.asarray(e.get('sun_col', (2.2, 2.0, 1.8)), float) * 0.75 + 0.5 * (
            np.asarray(e.get('amb_top', (0.45, 0.55, 0.75)), float) + np.asarray(e.get('amb_bot', (0.3, 0.26, 0.22)), float))

    def amb(e):
        return np.asarray(e.get('amb_top', (0.45, 0.55, 0.75)), float) + 0.25 * np.asarray(e.get('sun_col', (2.2, 2.0, 1.8)), float)
    kr = np.clip(key(env) / key(day), 0.03, 2.0)
    ar = np.clip(amb(env) / amb(day), 0.03, 2.0)
    out = dict(HEAD_KEY)
    out['lit'] = tuple(np.asarray(HEAD_KEY['lit']) * kr * env.get('head_lit_mul', 1.0))
    out['shade'] = tuple(np.asarray(HEAD_KEY['shade']) * ar * env.get('head_shade_mul', 1.0))
    out['skin'] = _lin(people.SKIN)
    return out


def _lin(h):
    return tuple(float(v) ** 2.2 for v in geo.hexrgb(h))


def shoot(lib, items, cam, env, post=None, sprites=(), lamps=(), view=None):
    """One frame. view: the horizontal direction people are drawn from (default: where the camera looks)."""
    env = dict(env)
    env['head_key'] = head_key(env)
    if env.get('sky') and isinstance(env['sky'], str) and env['sky'].startswith('sky:'):
        env['sky'] = lib.sky(env['sky'].split(':', 1)[1])
    elif env.get('sky') and isinstance(env['sky'], str) and env['sky'].startswith('toon:'):
        env['sky'] = lib.tex('toon_sky', kind=env['sky'].split(':', 1)[1])
    if env.get('shadow') is not None:
        sh = dict(env['shadow'])
        sh.setdefault('center', cam['target'])
        env['shadow'] = sh
    cutouts = []
    if CUTOUTS:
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
        if groups:
            cutouts, mappers = plan_cutouts(lib, groups, cam, env, lamps, view)
            spr = []
            for mesh, M, sp in sprites:
                mp = mappers.get(id(sp.get('cut'))) if sp.get('cut') is not None else None
                if mp is not None:
                    p, k = mp(sp['pos'])
                    M = billboard(cam, p, sp['size'] * k)
                spr.append((mesh, M, sp))
            sprites = spr
        items = scene
    k = env.get('set_ink', 1.0)                  # 0: the set has no ink hulls (a soft CG world behind 2D people)
    if k != 1.0:
        items = [(m, M, dict(mt, ink=mt.get('ink', 0.0) * k)) if mt.get('ink') else (m, M, mt) for m, M, mt in items]
    img = lib.r.render(items, cam, env, sprites=sprites, lamps=lamps, cutouts=cutouts)
    lib._limb_n = 0
    return post3d.finish(img, post)


# ---------------------------------------------------------------- captions
_CAPTF = []


def _cap_typeface():
    if not _CAPTF:
        tf = skia.Typeface.MakeFromFile(CAP_FONT) if os.path.exists(CAP_FONT) else None
        if tf is None:
            print('stage: no caption font at', CAP_FONT, '- run get_fonts.py; using Montserrat')
            tf = _typeface()
        _CAPTF.append(tf)
    return _CAPTF[0]


def caption_sans(frame, text, age=1.0, y=None, size=None, pop=True):
    """The cut-out references' captions (GJ's dragon-jar reference, Dec 1 2026, like ../ballhead-3d's): white
    Montserrat ExtraBold in the words' own case, a heavy black outline and a soft drop shadow, centred at 70% of the
    height, popping in over 3 frames."""
    if age < 0 or not text:
        return frame
    h, w = frame.shape[:2]
    k = w / 1080.0
    size = (SANS_SIZE if size is None else size) * k
    yc = (SANS_Y if y is None else y) * h
    f = skia.Font(_typeface(SANS_WGHT), size)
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
                    StrokeWidth=SANS_STROKE * k * 1.6, StrokeJoin=skia.Paint.kRound_Join,
                    MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 6 * k))
    c.drawString(text, x + 2 * k, yb + 5 * k, f, sh)
    st = skia.Paint(AntiAlias=True, Color=skia.Color(0, 0, 0, 255), Style=skia.Paint.kStroke_Style,
                    StrokeWidth=SANS_STROKE * k, StrokeJoin=skia.Paint.kRound_Join)
    c.drawString(text, x, yb, f, st)
    c.drawString(text, x, yb, f, skia.Paint(AntiAlias=True, Color=skia.Color(255, 255, 255, 255)))
    c.restore()
    frame[...] = rgba[..., :3]
    return frame


def caption(frame, text, age=1.0, y=None, size=CAP_SIZE, pop=False):
    """The reference's captions: one or two words in white Komika Axis capitals with a thin black outline, a hard
    black shadow down and to the right and a soft dark glow, centred at two thirds of the height. They cut in at full
    size (no pop), as on the reference. Draws onto the frame in place."""
    if CAP_LOOK == 'sans':
        return caption_sans(frame, text, age, y)
    if age < 0 or not text:
        return frame
    h, w = frame.shape[:2]
    k = w / 1080.0
    text = text.upper()
    size *= k
    yc = (CAP_Y if y is None else y) * h
    f = skia.Font(_cap_typeface(), size)
    tw = f.measureText(text)
    while tw > w * CAP_MAX_W:
        size *= 0.95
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
    x, yb = -tw / 2, size * 0.43                     # baseline: the caps' middle sits on yc
    dx, dy = CAP_SHADOW[0] * k, CAP_SHADOW[1] * k
    sw = CAP_STROKE * k
    glow = skia.Paint(AntiAlias=True, Color=skia.Color(0, 0, 0, int(255 * CAP_GLOW[1])), Style=skia.Paint.kStrokeAndFill_Style,
                      StrokeWidth=sw * 1.6, StrokeJoin=skia.Paint.kRound_Join,
                      MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, CAP_GLOW[0] * k))
    c.drawString(text, x + dx * 0.5, yb + dy * 0.5, f, glow)
    ink = skia.Paint(AntiAlias=True, Color=skia.Color(0, 0, 0, 255), Style=skia.Paint.kStrokeAndFill_Style,
                     StrokeWidth=sw, StrokeJoin=skia.Paint.kRound_Join)
    for j in range(4):                               # the hard shadow, swept so it joins the outline
        u = (j + 1) / 4
        c.drawString(text, x + dx * u, yb + dy * u, f, ink)
    c.drawString(text, x, yb, f, ink)
    c.drawString(text, x, yb, f, skia.Paint(AntiAlias=True, Color=skia.Color(255, 255, 255, 255)))
    c.restore()
    frame[...] = rgba[..., :3]
    return frame
