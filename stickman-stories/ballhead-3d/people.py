"""people: the 3D ball-head people of the reference Shorts, as toon3d render items.

A Person is a white oval head (10% wider than tall, faces.HEAD_SHAPE; ink face decal + painted hair), a bean-shaped
body wearing a painted outfit, thin ink-black rubber-hose arms and legs, ball hands, little foot stubs, and an optional
3D hat. Every part gets the inverted-hull ink outline. Measured on the references: the head is ~40% of the height, the
body is narrower than the head, the limbs are about a twentieth of the head across.

  Each pose is a cut-out (the references' method): stage.shoot draws it flat and stands it in the set as a card.
  Props a person holds or wears go in with stage.attach(prop_items, anchors); look=dict(cutout=False) keeps a
  person in real 3D.

  p = Person(look)                     look: dict, see LOOK_KEYS below
  items, anchors = p.pose(lib, at=(x, y), yaw=0, t=0, expr='neutral', arms=('down', 'down'), legs='stand',
                          walk=None, sit=None, look=(0, 0), talk=False, lean=0, scale=1, fx=(), gaze=None)
    look turns the head (x: yaw, y: nod); gaze (x, y in -1..1) slides the pupils under the lid lines.
    items: toon3d items (mesh, matrix, material); anchors: world points 'head', 'top', 'hand_l', 'hand_r', 'hip',
    'chest', 'mouth', 'face', so props can be held and puffs placed.
  arms (screen-left, screen-right for a person facing the camera): 'down', 'hip', 'wave', 'point', 'point_up', 'up',
        'cheer', 'front'/'hold', 'hold_high', 'chin', 'think', 'cross', 'shrug', 'phone', 'reach', 'behind', 'face',
        'head', 'swing' (walking), a target (outward, forward, height) in metres from the body side, or
        ('world', (x, y, z)) to put the hand on a point in the set.
  legs: 'stand', 'wide', 'walk' (set walk=phase in radians), 'run', 'sit' (sit=seat height), 'kneel', 'jump'.
  fx: 'steam' (anger puffs), 'mad' (purple head + steam), 'sweat', 'zzz', 'glow'.
"""
import math

import numpy as np

import faces
import geo
import outfits
from geo import T, S, Rx, Ry, Rz, chain, hexrgb

# ---------------------------------------------------------------- settings
HEAD_R = 0.25                 # metres; a person is ~1.25 m to the top of the head
LIMB_R = 0.0115               # arm and leg tube radius
HAND_R = 0.026
INK_W = 0.0105                # outline width in metres (clamped to 2..22 px on screen)
LIMB_COL = '#221A17'          # the arms, legs and hands: warm ink
SKIN = '#F7F6F3'
PURPLE = '#7E4FC4'            # a 'mad' head
HEAD_RAMP = (-0.55, 0.75)     # heads shade softly, like the references' white spheres
BODY_RAMP = (-0.3, 0.5)
BUILDS = {   # body radius, body height, leg length, head radius scale, depth squash
    'regular': dict(r=0.142, h=0.45, leg=0.40, head=1.0, sy=0.84),
    'slim': dict(r=0.128, h=0.47, leg=0.42, head=1.0, sy=0.86),
    'big': dict(r=0.215, h=0.50, leg=0.36, head=1.0, sy=0.82),
    'round': dict(r=0.25, h=0.46, leg=0.32, head=1.0, sy=0.85),
    'tall': dict(r=0.14, h=0.53, leg=0.52, head=1.0, sy=0.85),
    'kid': dict(r=0.13, h=0.38, leg=0.33, head=0.96, sy=0.86),
    'short': dict(r=0.15, h=0.40, leg=0.30, head=1.0, sy=0.85),
}
LOOK_KEYS = ('skin', 'hair', 'hair_col', 'hat', 'hat_col', 'hat_trim', 'hat_tilt', 'label', 'outfit', 'top',
             'bottom', 'trim', 'extra', 'build', 'face', 'gloves', 'shoes', 'tuft', 'bun', 'seed')


def _rgb(h):
    return hexrgb(h)


# ---------------------------------------------------------------- meshes
def body_profile(r, h, egg=0.22, n=40):
    th = np.linspace(0, math.pi, n)
    z = h * (0.5 + 0.5 * np.cos(th))
    rr = np.sin(th) ** 0.62 * (1 - egg * np.cos(th))
    rr = rr / rr.max() * r
    rr[0] = rr[-1] = 0.0
    return list(zip(rr, z))


def body_mesh(build):
    b = BUILDS[build]
    return geo.lathe(body_profile(b['r'], b['h']), n=56, sy=b['sy'], u0=0.5)


def radius_at(build, z):
    b = BUILDS[build]
    prof = body_profile(b['r'], b['h'])
    zs = np.array([p[1] for p in prof])[::-1]
    rs = np.array([p[0] for p in prof])[::-1]
    return float(np.interp(z, zs, rs))


def head_mesh():
    return geo.sphere(1.0, 64, 40)


def hat_mesh(kind, col='#2A2A30', trim=None):
    """A hat as a list of (mesh, colour, material extras), built for a head of radius 1 centred at the origin."""
    c = col
    out = []
    if kind == 'bowler':
        dome = geo.lathe([(0, 1.36), (0.38, 1.33), (0.66, 1.18), (0.8, 0.95), (0.84, 0.72), (0.86, 0.62), (0, 0.62)],
                         n=48)
        brim = geo.lathe([(0.84, 0.66), (1.06, 0.7), (1.2, 0.8), (1.22, 0.74), (1.06, 0.6), (0.84, 0.58)], n=48)
        out += [(dome, c, dict(spec=0.6, shin=60)), (brim, c, dict(spec=0.5, shin=60))]
        out.append((geo.lathe([(0.855, 0.75), (0.87, 0.66), (0.86, 0.62), (0.845, 0.71)], n=48), trim or '#141416', {}))
    elif kind == 'flatcap':      # the striped railroad cap: a puffy crown, a band and a short visor
        crown = geo.lathe([(0, 1.22), (0.5, 1.2), (0.86, 1.08), (0.98, 0.9), (0.94, 0.74), (0.86, 0.66), (0, 0.66)],
                          n=56)
        crown = geo.xform(crown, chain(T(0, 0.04, 0), S(1.02, 1.08, 1.0)))
        out.append((crown, c, dict(tex=('stripes', dict(a=c, b=trim or '#EEF2F6', n=18)), spec=0.1)))
        out.append((geo.lathe([(0.9, 0.8), (0.93, 0.74), (0.9, 0.64), (0.86, 0.66)], n=56), outfits.dk(c, 0.85),
                    dict(tex=('stripes', dict(a=outfits.dk(c, 0.85), b=outfits.lt(c, 0.3), n=36)))))
        # the visor slopes down at the front, so its striped top shows (GJ's crop)
        out.append((geo.xform(geo.ellipsoid(0.62, 0.42, 0.05), chain(T(0, -0.76, 0.7), Rx(0.2))), outfits.lt(c, 0.15),
                    dict(tex=('stripes', dict(a=outfits.lt(c, 0.1), b=outfits.lt(c, 0.55), n=24)))))
        out.append((geo.xform(geo.sphere(0.07, 12, 8), T(0, 0.02, 1.22)), c, {}))
    elif kind == 'tophat':
        out.append((geo.cylinder(0.62, 1.05, 40, z0=0.68, r2=0.66), c, dict(spec=0.3)))
        out.append((geo.cylinder(0.64, 0.2, 40, z0=0.74, r2=0.665), trim or '#8A1E2A', {}))
        brim = geo.lathe([(0.6, 0.74), (1.05, 0.72), (1.12, 0.8), (1.14, 0.74), (1.04, 0.64), (0.6, 0.66)], n=48)
        out.append((brim, c, dict(spec=0.3)))
    elif kind == 'hardhat':
        out.append((geo.lathe([(0, 1.3), (0.5, 1.26), (0.82, 1.06), (0.93, 0.8), (0.95, 0.6), (0, 0.6)], n=48), c,
                    dict(spec=0.5, shin=50)))
        out.append((geo.lathe([(0.9, 0.66), (1.18, 0.62), (1.2, 0.56), (0.9, 0.56)], n=48), c, dict(spec=0.4)))
        out.append((geo.xform(geo.ellipsoid(0.12, 0.6, 0.06), chain(T(0, 0, 1.24), Rx(0.25))), outfits.dk(c, 0.85), {}))
    elif kind == 'cap':
        out.append((geo.lathe([(0, 1.24), (0.5, 1.2), (0.84, 1.0), (0.95, 0.76), (0.96, 0.62), (0, 0.62)], n=48), c,
                    {}))
        out.append((geo.xform(geo.ellipsoid(0.62, 0.55, 0.05), chain(T(0, -0.86, 0.7), Rx(-0.12))),
                    trim or outfits.dk(c, 0.85), {}))
        out.append((geo.xform(geo.sphere(0.08, 12, 8), T(0, 0, 1.24)), c, {}))
    elif kind == 'helmet':    # the fort soldiers' round steel cap with a rim
        out.append((geo.lathe([(0, 1.3), (0.5, 1.26), (0.84, 1.04), (0.96, 0.74), (0.98, 0.56), (0, 0.56)], n=48),
                    c, dict(spec=0.8, shin=40)))
        out.append((geo.lathe([(0.97, 0.66), (1.07, 0.62), (1.07, 0.56), (0.97, 0.54)], n=48), trim or '#C8A04A',
                    dict(spec=0.6)))
    elif kind == 'kettle':    # wide-brimmed kettle hat
        out.append((geo.lathe([(0, 1.3), (0.5, 1.26), (0.84, 1.04), (0.94, 0.74), (0.96, 0.6), (0, 0.6)], n=48), c,
                    dict(spec=0.8, shin=40)))
        out.append((geo.lathe([(0.9, 0.7), (1.45, 0.58), (1.5, 0.52), (1.42, 0.5), (0.9, 0.62)], n=56), c,
                    dict(spec=0.7)))
    elif kind == 'beanie':
        out.append((geo.lathe([(0, 1.3), (0.55, 1.24), (0.86, 1.02), (0.98, 0.72), (1.0, 0.6), (0, 0.6)], n=48), c, {}))
        out.append((geo.lathe([(1.0, 0.8), (1.04, 0.72), (1.03, 0.58), (0.98, 0.56)], n=48), outfits.dk(c, 0.8), {}))
        out.append((geo.xform(geo.sphere(0.22, 16, 12), T(0, 0, 1.38)), trim or '#FFFFFF', {}))
    elif kind == 'police':
        out.append((geo.cylinder(0.92, 0.34, 48, z0=0.6, r2=0.98), c, {}))
        top = geo.lathe([(0, 1.12), (0.9, 1.1), (1.18, 1.02), (1.16, 0.94), (0.96, 0.92), (0, 0.94)], n=48)
        out.append((geo.xform(top, chain(T(0, 0.1, 0), Rx(0.06))), c, dict(spec=0.2)))
        out.append((geo.cylinder(0.935, 0.08, 48, z0=0.66, r2=0.95), trim or '#E8C04A', dict(spec=0.6)))
        out.append((geo.xform(geo.ellipsoid(0.7, 0.42, 0.045), chain(T(0, -0.88, 0.66), Rx(-0.35))), '#141418',
                    dict(spec=0.9, shin=80)))
        badge = geo.xform(geo.extrude([(-0.13, 0), (0.13, 0), (0.13, 0.12), (0, 0.24), (-0.13, 0.12)], 0.05),
                          T(0, -0.99, 0.78))
        out.append((badge, '#E8C04A', dict(spec=0.8)))
    elif kind == 'cowboy':
        crown = geo.lathe([(0, 1.36), (0.35, 1.26), (0.66, 1.34), (0.78, 1.1), (0.8, 0.7), (0, 0.7)], n=48)
        out.append((crown, c, {}))
        out.append((geo.lathe([(0.8, 0.86), (0.84, 0.76), (0.81, 0.72), (0.78, 0.8)], n=48), trim or '#3A2416', {}))
        brim = geo.lathe([(0.78, 0.76), (1.3, 0.72), (1.62, 0.86), (1.66, 0.8), (1.3, 0.64), (0.78, 0.68)], n=56)
        out.append((geo.xform(brim, S(1.0, 0.9, 1.0)), c, {}))
    elif kind == 'chef':
        out.append((geo.cylinder(0.86, 0.45, 40, z0=0.6, r2=0.9), '#FFFFFF', {}))
        for (x, y, z, r) in [(0, 0, 1.38, 0.68), (-0.45, 0, 1.25, 0.5), (0.45, 0, 1.25, 0.5), (0, -0.42, 1.25, 0.5),
                             (0, 0.42, 1.25, 0.5)]:
            out.append((geo.xform(geo.sphere(r, 24, 16), T(x, y, z)), '#FFFFFF', {}))
    elif kind == 'crown':
        out.append((geo.cylinder(0.7, 0.32, 48, z0=0.82, r2=0.74), '#F2C230', dict(spec=1.0, shin=30)))
        for k in range(6):
            a = k / 6 * 2 * math.pi
            sx, sy = math.sin(a), -math.cos(a)
            out.append((geo.xform(geo.cylinder(0.12, 0.34, 12, z0=0, r2=0.0), T(0.72 * sx, 0.72 * sy, 1.12)),
                        '#F2C230', dict(spec=1.0, shin=30)))
            out.append((geo.xform(geo.sphere(0.07, 10, 8), T(0.72 * sx, 0.72 * sy, 1.47)), '#F2C230', dict(spec=1.0)))
            out.append((geo.xform(geo.sphere(0.07, 10, 8), T(0.77 * sx, 0.77 * sy, 0.98)),
                        ['#D83A4A', '#3A6ED8', '#3AB86A'][k % 3], dict(spec=1.0)))
    elif kind == 'headband':
        out.append((geo.xform(geo.torus(0.97, 0.07, 48, 10), chain(T(0, 0, 0.46), Rx(-0.12))), c or '#F4F0E6', {}))
    elif kind == 'pith':
        out.append((geo.lathe([(0, 1.28), (0.6, 1.2), (0.92, 0.9), (1.3, 0.66), (1.32, 0.6), (0, 0.62)], n=48), c, {}))
    elif kind == 'beret':
        out.append((geo.xform(geo.lathe([(0, 1.18), (0.8, 1.12), (1.06, 0.96), (0.9, 0.78), (0, 0.8)], n=48),
                              chain(T(0.12, 0, 0), Ry(0.18))), c, {}))
    elif kind == 'bucket':
        out.append((geo.lathe([(0, 1.24), (0.7, 1.2), (0.9, 0.72), (1.24, 0.5), (1.24, 0.44), (0.86, 0.6), (0, 0.6)],
                              n=48), c, {}))
    elif kind == 'emperor':   # a flat board crown with bead strings
        out.append((geo.cylinder(0.8, 0.5, 40, z0=0.62, r2=0.78), '#1E1E28', {}))
        out.append((geo.xform(geo.rbox(1.9, 0.9, 0.08, 0.03), chain(T(0, 0, 1.18), Rx(0.08))), '#1E1E28', {}))
        out.append((geo.cylinder(0.81, 0.08, 40, z0=0.8, r2=0.81), '#E8B83A', dict(spec=0.8)))
        for k in range(9):
            x = -0.85 + k * 0.21
            for side in (-1, 1):
                out.append((geo.tube([(x, side * 0.42, 1.14), (x, side * 0.44, 0.9)], 0.018, n=6), '#E8B83A', {}))
                out.append((geo.xform(geo.sphere(0.05, 8, 6), T(x, side * 0.44, 0.88)),
                            ['#D83A4A', '#3AB86A', '#3A6ED8'][k % 3], dict(spec=0.8)))
    return out


def puff_mesh(seed=0):
    rng = np.random.default_rng(seed)
    parts = [geo.sphere(1.0, 20, 14)]
    for k in range(4):
        a = k / 4 * 2 * math.pi + rng.uniform(-0.3, 0.3)
        parts.append(geo.xform(geo.sphere(rng.uniform(0.6, 0.8), 18, 12),
                               T(0.75 * math.cos(a), 0.2 * math.sin(a), 0.55 * math.sin(a))))
    return geo.merge(*parts)


def drop_mesh():
    return geo.lathe([(0, 1.0), (0.18, 0.7), (0.42, 0.32), (0.5, 0.0), (0.42, -0.3), (0.22, -0.46), (0, -0.5)], n=24)


# ---------------------------------------------------------------- IK
def ik2(a, c, l1, l2, pole):
    """Two-bone IK: the joint between a and c, bending towards pole."""
    a, c, pole = (np.asarray(v, float) for v in (a, c, pole))
    d = c - a
    L = np.linalg.norm(d)
    if L < 1e-6:
        return a + pole * l1
    u = d / L
    L = min(L, (l1 + l2) * 0.9999)
    x = (l1 * l1 - l2 * l2 + L * L) / (2 * L)
    hgt = math.sqrt(max(l1 * l1 - x * x, 0.0))
    p = pole - u * np.dot(pole, u)
    pn = np.linalg.norm(p)
    p = p / pn if pn > 1e-6 else np.array([0, 0, 1.0])
    return a + u * x + p * hgt


def limb_curve(a, j, c, n=10):
    """A smooth rubber-hose limb through joint j (a quadratic Bezier whose control point makes it meet j)."""
    a, j, c = (np.asarray(v, float) for v in (a, j, c))
    return geo.bezier(a, 2 * j - (a + c) / 2, c, n)


# ---------------------------------------------------------------- the person
class Person:
    def __init__(self, look=None, **kw):
        L = dict(look or {})
        L.update(kw)
        self.L = L
        self.build = L.get('build', 'regular')
        self.B = BUILDS[self.build]
        self.seed = L.get('seed', 0)
        self.key = f'p{id(self)}'

    def _assets(self, lib):
        L, b = self.L, self.build
        body_key = lib.mesh(f'body:{b}', lambda: body_mesh(b))
        lib.mesh('head', head_mesh)
        okey = lib.outfit(L.get('outfit', 'tee'), L.get('top', '#3C7AD8'), L.get('bottom', '#3A3A44'),
                          L.get('trim'), L.get('extra'))
        hkey = lib.hair(L.get('hair', 'short'), L.get('hair_col', '#6B4A2E'), L.get('hair_shine'))
        return body_key, okey, hkey

    def pose(self, lib, at=(0.0, 0.0), yaw=0.0, t=0.0, expr='neutral', arms=('down', 'down'), legs='stand',
             walk=None, sit=None, look=(0.0, 0.0), talk=False, lean=0.0, scale=1.0, fx=(), z=0.0, squash=0.0,
             head_tilt=0.0, blink=True, alpha=1.0, face_style=None, mouth=None, roll=0.0, ink=True, slot='',
             gaze=None):
        L, B = self.L, self.B
        body_key, okey, hkey = self._assets(lib)
        items = []
        anchors = {}
        s = scale
        hr = HEAD_R * B['head']
        x0, y0 = at
        root = chain(T(x0, y0, z), Rz(yaw), S(s))
        bob = 0.0
        leg_len = B['leg']
        hip_z = leg_len * 0.93
        if walk is not None or legs == 'run':
            bob = 0.02 * abs(math.sin(walk if walk is not None else t * 10))
        if sit is not None or legs == 'sit':
            hip_z = (float(sit) if sit is not None else 0.45) / s + 0.02
        if legs == 'kneel':
            hip_z = leg_len * 0.55
        if legs == 'jump':
            hip_z = leg_len * 0.9
        body_base = hip_z - 0.035 + bob
        sq = 1.0 + squash
        body_local = chain(T(0, 0, body_base), Rx(-lean), Ry(roll), S(1.0 / math.sqrt(sq), 1.0 / math.sqrt(sq), sq))
        BM = root @ body_local
        oid0 = 1 + (self.seed % 31) * 7
        inkw = INK_W if ink else 0.0
        items.append((body_key, BM, dict(tex=okey, ink=inkw, edges=1.0, oid=oid0, spec=0.0, alpha=alpha,
                                         ramp=BODY_RAMP, sh_amt=0.7)))
        h = B['h']

        def bp(x, y, zz):
            return (BM @ np.array([x, y, zz, 1.0]))[:3]
        # ---- head
        mad = 'mad' in fx or expr == 'mad'
        # the head sits a little forward so the chin stays in front of the body, as on the references
        HM = BM @ chain(T(0, -hr * 0.1, h + hr * 0.55), Rz(look[0] * 0.75), Rx(-look[1] * 0.5), Ry(head_tilt),
                        S(hr), S(*faces.HEAD_SHAPE))
        bl = False
        if blink and expr not in ('sleep', 'happy', 'joy', 'laugh', 'laughcry', 'cry', 'dead', 'cool', 'hypno'):
            bl = (t + self.seed * 1.37) % 3.7 < 0.12
        mo = mouth
        if talk and mo is None:
            k = int((t + self.seed * 0.31) * 9.0) % (2 * len(faces.MOUTHS_TALK))
            mo = faces.MOUTHS_TALK[k // 2] if k % 2 == 0 else faces.EXPR.get(expr, faces.EXPR['neutral'])[2]
        fst = dict(L.get('face', {}))
        if face_style:
            fst.update(face_style)
        fkey = lib.face(expr, fst, mo, bl, gaze)
        skin = PURPLE if mad else L.get('skin', SKIN)
        items.append(('head', HM, dict(head=dict(face=fkey, hair=hkey, skin=_rgb(skin)), ink=inkw, edges=1.0,
                                       oid=oid0 + 1, spec=0.0, alpha=alpha, ramp=HEAD_RAMP, sh_amt=0.45)))
        anchors['head'] = (HM @ np.array([0, 0, 0, 1.0]))[:3]
        anchors['top'] = (HM @ np.array([0, 0, 1.0, 1.0]))[:3]
        anchors['mouth'] = (HM @ np.array([0, -0.91, -0.4, 1.0]))[:3]
        anchors['face'] = (HM @ np.array([0, -1.0, 0.0, 1.0]))[:3]
        anchors['chest'] = bp(0, -B['r'] * B['sy'], h * 0.55)
        anchors['hip'] = bp(0, 0, 0.05)
        anchors['head_r'] = hr * s
        anchors['HM'] = HM
        # ---- hat and 3D hair parts
        hat = L.get('hat')
        if hat:
            for k, (mk, col, ex) in enumerate(lib.hat(hat, L.get('hat_col', '#2A2A30'), L.get('hat_trim'))):
                mm = dict(tint=_rgb(col), ink=inkw * 0.85, edges=1.0, oid=oid0 + 2 + k, alpha=alpha)
                mm.update(ex)
                if 'tex' in ex:
                    mm['tint'] = (1, 1, 1)
                items.append((mk, HM @ Rx(L.get('hat_tilt', 0.0)), mm))
            if L.get('label'):
                lk = lib.label(L['label'], L.get('label_col', '#FFFFFF'), L.get('label_ink', '#1C1614'))
                lm = lib.mesh('label_quad', lambda: geo.quad(0.9, 0.32))
                M = HM @ Rx(L.get('hat_tilt', 0.0)) @ chain(T(0, -0.9, 0.98), Rx(-0.5))
                items.append((lm, M, dict(tex=lk, tmode=3, tint=(1, 1, 1), edges=0.0, cast=False, oid=oid0 + 9)))
        if L.get('tuft'):
            tm = lib.mesh('tuft', lambda: geo.lathe([(0, 1.62), (0.06, 1.5), (0.2, 1.25), (0.26, 1.08), (0.18, 0.95),
                                                     (0, 0.92)], n=24))
            items.append((tm, HM @ Ry(0.2), dict(tint=_rgb(L.get('hair_col', '#8A5A34')), ink=inkw * 0.8, edges=1.0)))
        if L.get('bun'):
            bm = lib.mesh('bun', lambda: geo.xform(geo.sphere(0.34, 20, 14), T(0, 0.55, 0.85)))
            items.append((bm, HM, dict(tint=_rgb(L.get('hair_col', '#A0A0A8')), ink=inkw * 0.8, edges=1.0)))
        # ---- limbs: one dynamic mesh per person
        parts = []
        sh_z = h * 0.74
        sh_x = radius_at(self.build, sh_z) * 0.92
        hip_x = B['r'] * 0.36
        l_seg = 0.17 * (h / 0.45) ** 0.4
        hand_pos = {}
        inv_BM = np.linalg.inv(BM)
        for side, spec in zip((-1, 1), arms):
            S0 = np.array([side * sh_x, 0.0, sh_z])
            if isinstance(spec, tuple) and spec and spec[0] == 'world':
                target = (inv_BM @ np.r_[np.asarray(spec[1], float), 1.0])[:3]
                pole = np.array([side * 0.7, 0.3, -0.5])
            else:
                target, pole = self._arm_target(spec, side, S0, t, walk)
            el = ik2(S0, target, l_seg, l_seg, pole)
            curve = limb_curve(S0, el, target, 12)
            wc = (BM @ np.c_[curve, np.ones(len(curve))].T).T[:, :3]
            parts.append(geo.tube(wc, LIMB_R * s, n=8, caps=False))
            hand_pos[side] = wc[-1]
            if not L.get('gloves'):
                parts.append(geo.xform(geo.sphere(HAND_R * s, 14, 10), T(*wc[-1])))
        anchors['hand_l'], anchors['hand_r'] = hand_pos[-1], hand_pos[1]
        inv_root = np.linalg.inv(root)
        for side in (-1, 1):
            hipw = BM @ np.array([side * hip_x, 0.0, 0.06, 1.0])
            hip_local = (inv_root @ hipw)[:3]
            foot, pole, toe = self._leg_target(legs, side, walk, sit, hip_local, leg_len, t)
            kn = ik2(hip_local, foot, leg_len * 0.52, leg_len * 0.52, pole)
            curve = np.vstack([limb_curve(hip_local, kn, foot, 12), foot + toe])
            wc = (root @ np.c_[curve, np.ones(len(curve))].T).T[:, :3]
            parts.append(geo.tube(wc, LIMB_R * s, n=8, caps=True))
            if L.get('shoes'):
                fw = (root @ np.r_[foot + toe * 0.6, 1.0])[:3]
                sm = geo.xform(geo.ellipsoid(0.032, 0.06, 0.024), chain(T(*fw), Rz(yaw), S(s)))
                parts.append(geo.paint(sm, _rgb(L['shoes'])))
        limbs = geo.merge(*[geo.paint(p, _rgb(LIMB_COL)) if p['col'][0, 0] == 1.0 and p['col'][0, 1] == 1.0 else p
                            for p in parts])
        lk = lib.dynamic(lib.limb_key() if hasattr(lib, 'limb_key') else f'limbs:{self.key}:{slot}', limbs)
        items.append((lk, np.eye(4), dict(edges=1.0, oid=oid0 + 5, spec=0.12, shin=30, alpha=alpha, ink=0.0)))
        if L.get('gloves'):
            gm = lib.mesh('glove', lambda: geo.sphere(1.0, 16, 12))
            for side in (-1, 1):
                items.append((gm, T(*hand_pos[side]) @ S(HAND_R * s * 1.35),
                              dict(tint=_rgb(L['gloves']), ink=inkw * 0.5, edges=1.0)))
        # ---- effects
        sprites = []
        if mad or 'steam' in fx:
            pm = lib.mesh('puff', lambda: puff_mesh(1))
            for k, side in enumerate((-1, 1)):
                ph = (t * 1.6 + k * 0.5) % 1.0
                p = HM @ np.array([side * (1.05 + ph * 0.5), 0, 0.55 + ph * 0.9, 1.0])
                r_ = hr * s * (0.22 + 0.25 * ph) * max(0.0, 1 - max(0, ph - 0.75) * 4)
                if r_ > 0.005:
                    items.append((pm, T(*p[:3]) @ Rz(t * 2) @ S(r_),
                                  dict(tint=(1, 1, 1), ink=inkw * 0.8, edges=1.0, cast=False, rim=0.2)))
        if 'sweat' in fx:
            ph = (t * 0.8) % 1.0
            p = HM @ np.array([0.78, -0.45, 0.45 - ph * 0.3, 1.0])
            items.append((lib.mesh('drop', drop_mesh), T(*p[:3]) @ Rz(yaw) @ Ry(-0.4) @ S(hr * s * 0.16),
                          dict(tint=_rgb('#5BB8F0'), ink=inkw * 0.6, edges=1.0, spec=0.8, cast=False)))
        if 'zzz' in fx:
            for k in range(3):
                ph = (t * 0.5 + k / 3) % 1.0
                p = HM @ np.array([0.7 + ph * 0.6, -0.3, 1.0 + ph * 1.4, 1.0])
                sprites.append(('Z', p[:3], hr * s * (0.25 + 0.35 * ph), 1 - ph))
        if 'glow' in fx:
            sprites.append(('glow', anchors['head'], hr * s * 4, 0.5))
        anchors['sprites'] = sprites
        # ---- a cut-out: stage.shoot draws everything tagged with this cut flat and stands it in the set as one card
        if L.get('cutout', True):
            cut = dict(foot=(x0, y0, z), scale=s, sit=sit is not None or legs == 'sit')
            items = [(m, M, dict(mat, cut=cut)) for m, M, mat in items]
            anchors['cut'] = cut
        return items, anchors

    # ---------------------------------------------------- arm and leg targets (body space, metres; -Y is forward)
    def _arm_target(self, spec, side, S0, t, walk):
        B = self.B
        r, h, fr = B['r'], B['h'], B['r'] * B['sy']
        if isinstance(spec, (tuple, list)) and len(spec) == 3 and not isinstance(spec[0], str):
            return np.array([side * (r + spec[0]), -spec[1], spec[2]], float), np.array([side * 0.7, 0.3, -0.5])
        k = spec
        table = {
            'down': ((side * (r + 0.07), 0.0, S0[2] - 0.31), (side * 0.4, 0.6, 0)),
            'hip': ((side * (r * 0.92), -0.02, h * 0.38), (side * 1.0, 0.3, 0.1)),
            'point': ((side * (r + 0.22), -0.26, S0[2] + 0.02), (side * 0.5, 0.4, -0.6)),
            'point_up': ((side * (r + 0.12), -0.12, S0[2] + 0.3), (side * 0.8, 0.3, -0.4)),
            'up': ((side * (r + 0.07), 0.0, S0[2] + 0.36), (side * 1.0, 0.3, 0)),
            'cheer': ((side * (r + 0.2), -0.04, S0[2] + 0.3), (side * 1.0, 0.3, -0.3)),
            'front': ((side * 0.09, -(fr + 0.15), h * 0.52), (side * 1.0, 0.2, -0.6)),
            'hold': ((side * 0.09, -(fr + 0.15), h * 0.52), (side * 1.0, 0.2, -0.6)),
            'hold_high': ((side * 0.1, -(fr + 0.17), h * 0.85), (side * 1.0, 0.2, -0.6)),
            'chin': ((side * 0.05, -(fr + 0.06), h + 0.01), (side * 0.8, 0.3, -0.8)),
            'think': ((side * 0.06, -(fr + 0.05), h + 0.05), (side * 1.0, 0.4, -0.6)),
            'cross': ((-side * 0.07, -(fr + 0.05), h * 0.6), (side * 1.0, 0.0, -0.3)),
            'fist': ((side * 0.1, -(fr + 0.1), h * 0.75), (side * 1.0, 0.0, -0.6)),
            'shrug': ((side * (r + 0.2), -0.1, h * 0.55), (side * 0.4, 0.3, -1.0)),
            'phone': ((side * 0.07, -(fr + 0.2), h + 0.06), (side * 1.0, 0.0, -0.6)),
            'reach': ((side * 0.12, -(fr + 0.3), S0[2] - 0.02), (side * 0.6, 0.2, -0.5)),
            'behind': ((side * (r * 0.5), fr + 0.06, h * 0.35), (side * 1.0, 0.4, 0)),
            'face': ((side * 0.12, -(fr + 0.17), h + 0.15), (side * 1.0, 0.0, -0.4)),
            'head': ((side * 0.24, -0.02, h + 0.3), (side * 1.0, 0.0, 0.2)),
        }
        if k == 'wave':
            wv = math.sin(t * 9) * 0.07
            return np.array([side * (r + 0.13 + wv), -0.06, S0[2] + 0.26]), np.array([side * 1.0, 0.2, -0.5])
        if k == 'swing':
            sw = math.sin((walk or 0) + (0 if side > 0 else math.pi))
            return (np.array([side * (r + 0.05), -0.16 * sw, S0[2] - 0.3 + 0.03 * abs(sw)]),
                    np.array([side * 0.3, 0.5, 0]))
        tg, pole = table.get(k, table['down'])
        return np.array(tg, float), np.array(pole, float)

    def _leg_target(self, legs, side, walk, sit, hip, L, t):
        toe = np.array([0, -0.055, 0.0])
        if legs in ('walk', 'stand') and walk is not None:
            legs = 'walk'
        if legs == 'walk':
            ph = (walk or 0) + (0 if side > 0 else math.pi)
            return (np.array([hip[0] * 1.05, -0.12 * math.sin(ph), LIMB_R + 0.07 * max(0.0, math.cos(ph))]),
                    np.array([0, -1.0, 0.2]), toe)
        if legs == 'run':
            ph = (walk if walk is not None else t * 10) + (0 if side > 0 else math.pi)
            return (np.array([hip[0], -0.2 * math.sin(ph), LIMB_R + 0.14 * max(0.0, math.cos(ph))]),
                    np.array([0, -1.0, 0.2]), toe)
        if legs == 'sit' or sit is not None:
            return np.array([hip[0] * 1.25, -0.3, LIMB_R]), np.array([0, -1.0, 0.6]), toe
        if legs == 'kneel':
            return np.array([hip[0] * 1.2, 0.18, LIMB_R]), np.array([0, -1.0, -0.2]), toe
        if legs == 'wide':
            return np.array([side * 0.15, -0.02, LIMB_R]), np.array([side * 0.6, -0.8, 0]), toe
        if legs == 'jump':
            return np.array([hip[0] * 1.3, 0.05, hip[2] - L * 0.62]), np.array([0, -1.0, 0.2]), toe
        return np.array([hip[0] * 1.15, -0.01, LIMB_R]), np.array([side * 0.15, -1.0, 0.1]), toe
