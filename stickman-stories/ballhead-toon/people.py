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
# Proportions measured on the cheese-and-pirates reference (Dec 1 2026), in head radii R: torso ~0.68 R across and
# ~1.7 R tall, pants ~1.35 R long ending in a pale cuff, ~1.1 R of bare stick leg under them, limbs ~0.06 R thick,
# ball hands ~0.18 R across. People without pants (coats, the captain) stand on long bare legs instead.
HEAD_R = 0.25                 # metres; a person is ~1.5 m to the top of the head
LIMB_R = 0.0085               # arm and leg tube radius
HAND_R = 0.024
FOOT = (0.028, 0.05, 0.02)    # foot half sizes: little black ovals, toes forward
INK_W = 0.014                 # outline width in metres (clamped to 2..22 px on screen)
LIMB_COL = '#2A1714'          # the arms, legs, hands and feet: warm ink
SKIN = '#F6E6CC'              # head albedo (the head key light in stage.py is calibrated against it)
PURPLE = '#7E4FC4'            # a 'mad' head
PANTS_R = 0.07                # pant leg radius
CUFF = (1.12, 0.045)          # the rolled cuff at the bottom of the pants: radius (x pant leg) and height (m)
CUFF_COL = '#EDE8DF'
HEAD_RAMP = (-0.55, 0.75)     # heads shade softly, like the references' white spheres (when the head key is off)
BODY_RAMP = (-0.35, 0.55)
BUILDS = {   # torso radius, torso height, hip height, pants length (0: bare legs), head scale, depth squash, taper
    'regular': dict(r=0.165, h=0.44, leg=0.68, pants=0.38, head=1.0, sy=0.86, taper=0.95),
    'slim': dict(r=0.15, h=0.46, leg=0.70, pants=0.39, head=1.0, sy=0.88, taper=0.95),
    'big': dict(r=0.235, h=0.50, leg=0.55, pants=0.0, head=1.0, sy=0.84, taper=0.92),
    'round': dict(r=0.26, h=0.46, leg=0.48, pants=0.0, head=1.0, sy=0.86, taper=0.88),
    'tall': dict(r=0.16, h=0.50, leg=0.76, pants=0.42, head=1.0, sy=0.86, taper=0.95),
    'coat': dict(r=0.185, h=0.58, leg=0.52, pants=0.0, head=1.0, sy=0.86, taper=0.9),
    'kid': dict(r=0.14, h=0.36, leg=0.42, pants=0.22, head=0.96, sy=0.88, taper=0.95),
    'short': dict(r=0.17, h=0.38, leg=0.44, pants=0.24, head=1.0, sy=0.86, taper=0.95),
}
LOOK_KEYS = ('skin', 'hair', 'hair_col', 'hat', 'hat_col', 'hat_trim', 'hat_tilt', 'label', 'outfit', 'top',
             'bottom', 'trim', 'extra', 'build', 'face', 'gloves', 'shoes', 'tuft', 'bun', 'seed', 'pants', 'cuff',
             'spikes', 'sash', 'belt')


def _rgb(h):
    return hexrgb(h)


# ---------------------------------------------------------------- meshes
def body_profile(r, h, taper=0.95, n=9):
    """The reference's torso: an upright pill, straight sides (a touch narrower at the shoulders), a round shoulder
    edge and a smaller round edge at the bottom. (r, z) pairs from the top centre down to the bottom centre."""
    rt = r * taper
    fb = min(0.34 * r, 0.3 * h)
    ft = min(0.62 * rt, 0.35 * h)
    pts = [(0.0, h)]
    for a in np.linspace(math.pi / 2, 0, n):
        pts.append((rt - ft + ft * math.cos(a), h - ft + ft * math.sin(a)))
    for a in np.linspace(0, -math.pi / 2, n):
        pts.append((r - fb + fb * math.cos(a), fb + fb * math.sin(a)))
    pts.append((0.0, 0.0))
    return pts


def body_mesh(build):
    """The torso, with the outfit texture's v running by height (0 at the top, 1 at the bottom), so outfits are drawn
    from under the chin down, whatever the torso's shape."""
    b = BUILDS[build]
    m = geo.lathe(body_profile(b['r'], b['h'], b.get('taper', 0.95)), n=56, sy=b['sy'], u0=0.5)
    m = dict(m)
    uv = np.array(m['uv'], dtype=np.float32, copy=True)
    uv[:, 1] = m['pos'][:, 2] / b['h']           # toon3d flips images on upload: v = 1 is the drawing's top row
    m['uv'] = uv
    return m


def radius_at(build, z):
    b = BUILDS[build]
    prof = body_profile(b['r'], b['h'], b.get('taper', 0.95))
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
    elif kind == 'cap':       # the reference hero's baseball cap: a glossy dome, a darker band, a long curved visor
        crown = geo.lathe([(0, 1.17), (0.42, 1.13), (0.77, 0.99), (0.98, 0.75), (1.06, 0.53), (1.07, 0.42),
                           (0, 0.42)], n=56)
        out.append((crown, c, dict(spec=0.9, shin=70)))
        out.append((geo.lathe([(1.072, 0.55), (1.085, 0.49), (1.08, 0.42), (1.06, 0.41), (1.06, 0.55)], n=56),
                    trim or outfits.dk(c, 0.78), dict(spec=0.5, shin=40)))
        out.append((geo.xform(visor_mesh(), chain(Rz(-2.45), T(0, -0.8, 0.47), Rx(0.06))), outfits.dk(c, 0.92),
                    dict(spec=0.6, shin=50)))
        out.append((geo.xform(geo.sphere(0.075, 12, 8), T(0, 0, 1.17)), c, dict(spec=0.8)))
    elif kind == 'helmet':    # the fort soldiers' round steel cap with a rim
        out.append((geo.lathe([(0, 1.3), (0.5, 1.26), (0.84, 1.04), (0.96, 0.74), (0.98, 0.56), (0, 0.56)], n=48),
                    c, dict(spec=0.8, shin=40)))
        out.append((geo.lathe([(0.97, 0.66), (1.07, 0.62), (1.07, 0.56), (0.97, 0.54)], n=48), trim or '#C8A04A',
                    dict(spec=0.6)))
    elif kind in ('knight', 'general'):   # a round steel helmet with a rim and a curling plume (trim = plume colour)
        big = kind == 'general'
        dome = geo.lathe([(0, 1.3), (0.5, 1.26), (0.84, 1.05), (0.99, 0.76), (1.04, 0.52), (1.05, 0.46), (0, 0.46)],
                         n=56)
        out.append((dome, c, dict(spec=1.0, shin=45)))
        rim = '#E2B23A' if big else outfits.dk(c, 0.82)
        out.append((geo.lathe([(1.05, 0.6), (1.1, 0.54), (1.1, 0.46), (1.05, 0.44)], n=56), rim, dict(spec=0.8, shin=40)))
        out.append((geo.xform(geo.cylinder(0.07, 0.16, 12, z0=0), T(0, 0.05, 1.24)), rim, dict(spec=0.8)))
        out.append((plume_mesh(1.45 if big else 1.0), trim or '#7A3FB8', dict(spec=0.15)))
        for sx in (-1, 1):     # cheek guards
            out.append((geo.xform(geo.ellipsoid(0.13, 0.42, 0.4, 20, 12), chain(T(sx * 0.97, -0.12, 0.2), Rz(sx * 0.25))),
                        c, dict(spec=1.0, shin=45)))
        if big:
            for k in range(5):
                a = (k - 2) * 0.42
                out.append((geo.xform(geo.cylinder(0.08, 0.26, 10, z0=0, r2=0.0),
                                      chain(Rz(a), T(0, -1.0, 0.5), Rx(-0.25))), '#E2B23A', dict(spec=1.0)))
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
    elif kind == 'fedora':    # Story Time's hooded man's hat: an oval crown with a centre crease, a band, a snap brim
        crown = geo.lathe([(0, 1.36), (0.3, 1.35), (0.56, 1.31), (0.72, 1.22), (0.8, 1.04), (0.84, 0.84), (0.87, 0.62),
                           (0, 0.62)], n=64, sx=0.9)
        p = crown['pos'].astype(np.float64)
        top = np.clip((p[:, 2] - 0.98) / 0.34, 0, 1) ** 1.5
        fade = np.clip(1 - (p[:, 1] / 0.95) ** 4, 0, 1)
        p[:, 2] -= 0.22 * np.exp(-(p[:, 0] / 0.2) ** 2) * top * fade          # the crease, front to back
        pinch = np.exp(-((p[:, 1] + 0.55) / 0.26) ** 2) * np.exp(-((p[:, 2] - 1.12) / 0.14) ** 2)
        p[:, 0] *= 1 - 0.16 * pinch                                           # the two pinches at the front
        crown['pos'] = p.astype(np.float32)
        out.append((_weld(crown), c, dict(spec=0.25, shin=30)))
        out.append((geo.lathe([(0.87, 0.845), (0.893, 0.835), (0.9, 0.79), (0.9, 0.67), (0.885, 0.62), (0.87, 0.615)],
                              n=64, sx=0.9),
                    trim or '#1E1C20', dict(spec=0.2)))
        brim = geo.lathe([(0.86, 0.69), (1.16, 0.675), (1.4, 0.7), (1.44, 0.67), (1.4, 0.63), (1.16, 0.625),
                          (0.86, 0.6)], n=72, sx=0.92)
        p = brim['pos'].astype(np.float64)
        rr = np.hypot(p[:, 0] / 0.92, p[:, 1])
        w = np.clip((rr - 0.86) / 0.58, 0, 1)
        cx, cy = p[:, 0] / 0.92 / np.maximum(rr, 1e-6), p[:, 1] / np.maximum(rr, 1e-6)
        p[:, 2] += 0.11 * w ** 2 * cx ** 2                                    # the sides curl up
        p[:, 2] -= 0.12 * w * np.clip(-cy, 0, 1) ** 2                         # the front snaps down
        p[:, 2] += 0.05 * w * np.clip(cy, 0, 1) ** 2
        brim['pos'] = p.astype(np.float32)
        out.append((_weld(brim), c, dict(spec=0.25, shin=30)))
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


def _weld(m):
    """Normals for a displaced lathe: recomputed from the triangles, then averaged over vertices that share a place
    (the seam and the poles), so no seam line shows in the shading."""
    m = geo.recompute_normals(m)
    key = np.round(m['pos'] / 1e-4).astype(np.int64)
    _, inv = np.unique(key, axis=0, return_inverse=True)
    inv = inv.reshape(-1)
    acc = np.zeros((inv.max() + 1, 3))
    np.add.at(acc, inv, m['nrm'].astype(np.float64))
    n = acc[inv]
    m['nrm'] = (n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)).astype(np.float32)
    return m


def plume_mesh(k=1.0, n=14):
    """A feather plume rising from the top of a helmet and arching back (head radius 1): one tube along a curve,
    fattest in the middle and tapering to a tip."""
    p0, p1, p2 = np.array([0, 0.08, 1.28]), np.array([0, -0.25, 2.05 * k]), np.array([0, 0.9 * k, 1.85 * k])
    us = np.linspace(0, 1, n)
    pts = np.array([(1 - u) ** 2 * p0 + 2 * (1 - u) * u * p1 + u * u * p2 for u in us])
    rad = (0.1 + 0.24 * np.sin(np.pi * np.clip(us * 1.1, 0, 1)) ** 0.8) * (0.85 + 0.15 * k)
    rad[-1] = 0.03
    return geo.tube(pts, rad, n=14, caps=True)


def sash_mesh(build):
    """The reference hero's sash: a fat band round the waist, a knot on the left hip and two tails hanging over the
    pants. Body coordinates (z up from the torso bottom, -Y forward)."""
    b = BUILDS[build]
    r, h, sy = b['r'], b['h'], b['sy']
    z0 = 0.17 * h
    band = geo.xform(geo.torus(r * 1.0, 0.042, 56, 12), chain(T(0, 0, z0), Ry(0.12), S(1.04, sy * 1.04, 0.8)))
    kx, ky = r * 0.72, -r * sy * 0.72
    knot = geo.xform(geo.ellipsoid(0.055, 0.045, 0.05, 16, 10), T(kx, ky, z0 + 0.012))
    tails = []
    for k, (dx, ln) in enumerate(((0.0, 0.3), (0.05, 0.24))):
        pts = np.array([[kx + dx * 0.3, ky - 0.01, z0], [kx + dx * 0.6 + 0.02, ky - 0.04, z0 - ln * 0.5],
                        [kx + dx + 0.03, ky - 0.03, z0 - ln]])
        tails.append(geo.xform(geo.tube(geo.bezier(pts[0], pts[1], pts[2], 8), np.linspace(0.03, 0.036, 8), n=10),
                               np.eye(4)))
    return geo.merge(band, knot, *tails)


def visor_mesh(w=0.82, d=0.86, th=0.07, droop=0.22):
    """A cap visor: a flat half-ellipse reaching forward (-Y) from y = 0, curled down at the sides."""
    poly = [(w * math.cos(a), -d * math.sin(a)) for a in np.linspace(0, math.pi, 26)]
    poly += [(-w * 0.92, 0.12), (0.0, 0.2), (w * 0.92, 0.12)]
    m = geo.extrude([(x, z) for x, z in poly][::-1], th)          # (x, z) plane, thickness along +y
    m = geo.xform(m, chain(Rx(-math.pi / 2), T(0, 0, 0)))       # lay it flat: z -> forward
    p = m['pos'].copy()
    p[:, 2] -= droop * (p[:, 0] / w) ** 2 + 0.06 * np.clip(-p[:, 1] / d, 0, 1)
    m['pos'] = p
    return geo.recompute_normals(m) if hasattr(geo, 'recompute_normals') else m


def spikes_mesh(n=13, seed=4):
    """Spiky hair poking out under a cap at the sides and back of the head (head radius 1): flattened cones hanging
    down along the head and flicking outward, as on the reference hero."""
    rng = np.random.default_rng(seed)
    parts = []
    for k in range(n):
        a = math.radians(62 + 236 * k / (n - 1)) + rng.uniform(-0.07, 0.07)
        z = 0.5 + rng.uniform(-0.06, 0.04)
        ln = rng.uniform(0.42, 0.62)
        rad = np.array([math.sin(a), -math.cos(a), 0.0])
        base = rad * 0.93 + np.array([0, 0, z])
        dirn = rad * rng.uniform(0.45, 0.8) + np.array([0, 0, -1.0])
        dirn /= np.linalg.norm(dirn)
        cone = geo.xform(geo.cylinder(0.15, ln, 10, caps=True, r2=0.0), S(1.0, 0.45, 1.0))
        tang = np.cross([0, 0, 1.0], rad)
        F = geo.frame_to(dirn, base)
        # turn the flat side of the tuft to face out of the head
        x_ax = F[:3, 0]
        ang = math.atan2(np.dot(np.cross(x_ax, tang), dirn), np.dot(x_ax, tang))
        parts.append(geo.xform(cone, F @ Rz(ang)))
    return geo.merge(*parts)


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
        has_pants = self.B.get('pants', 0) > 0 and L.get('pants', True)
        okey = lib.outfit(L.get('outfit', 'tee'), L.get('top', '#3C7AD8'), None if has_pants else L.get('bottom', '#3A3A44'),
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
        if L.get('sash'):
            sm = lib.mesh(f'sash:{self.build}', lambda: sash_mesh(self.build))
            items.append((sm, BM, dict(tint=_rgb(L['sash']), ink=inkw * 0.8, edges=1.0, oid=oid0 + 7, spec=0.2,
                                       shin=20, ramp=BODY_RAMP, alpha=alpha)))

        def bp(x, y, zz):
            return (BM @ np.array([x, y, zz, 1.0]))[:3]
        # ---- head
        mad = 'mad' in fx or expr == 'mad'
        # the head sits a little forward so the chin stays in front of the body, as on the references
        HM = BM @ chain(T(0, -hr * 0.05, h + hr * 0.78), Rz(look[0] * 0.75), Rx(-look[1] * 0.5), Ry(head_tilt),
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
                lw_, lh_ = L.get('label_size', (0.9, 0.32))
                lm = lib.mesh(f'label_quad:{lw_}:{lh_}', lambda: geo.quad(lw_, lh_))
                lx, ly, lz, la = L.get('label_at', (0, -0.9, 0.98, -0.5))
                M = HM @ Rx(L.get('hat_tilt', 0.0)) @ chain(T(lx, ly, lz), Rx(la))
                items.append((lm, M, dict(tex=lk, tmode=3, tint=(1, 1, 1), edges=0.0, cast=False, oid=oid0 + 9)))
        if L.get('spikes'):
            sk = lib.mesh('spikes', spikes_mesh)
            items.append((sk, HM, dict(tint=_rgb(L.get('hair_col', '#1E1A1C')), ink=inkw * 0.7, edges=1.0,
                                       oid=oid0 + 8, spec=0.1)))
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
        hip_x = B['r'] * (0.5 if B.get('pants') else 0.36)
        l_seg = 0.2 * (h / 0.44) ** 0.4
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
        pl = B.get('pants', 0.0) if L.get('pants', True) else 0.0
        pants = []
        for side in (-1, 1):
            hipw = BM @ np.array([side * hip_x, 0.0, 0.06, 1.0])
            hip_local = (inv_root @ hipw)[:3]
            foot, pole, toe = self._leg_target(legs, side, walk, sit, hip_local, leg_len, t)
            kn = ik2(hip_local, foot, leg_len * 0.52, leg_len * 0.52, pole)
            curve = np.vstack([limb_curve(hip_local, kn, foot, 12), foot + toe * 0.3])
            wc = (root @ np.c_[curve, np.ones(len(curve))].T).T[:, :3]
            parts.append(geo.tube(wc, LIMB_R * s, n=8, caps=True))
            # the foot: a little black oval at the end of the leg, toes forward
            fl = (root @ np.r_[foot + toe * 0.45, 1.0])[:3]
            fm = geo.xform(geo.ellipsoid(*FOOT, nu=14, nv=8), chain(T(fl[0], fl[1], fl[2] + FOOT[2] * 0.2 * s), Rz(yaw),
                                                                     S(s)))
            parts.append(geo.paint(fm, _rgb(L['shoes'])) if L.get('shoes') else fm)
            if pl > 0:
                # pants: a thick tube over the top of the leg, ending in a pale rolled cuff
                lc = limb_curve(hip_local, kn, foot, 24)
                seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(lc, axis=0), axis=1))]
                stop = min(pl, seg[-1] * 0.82)
                ts = np.linspace(0.0, stop, 9)
                pts = np.array([np.interp(ts, seg, lc[:, k]) for k in range(3)]).T
                up = (inv_root @ BM @ np.array([side * hip_x, 0.0, 0.16, 1.0]))[:3]
                pts = np.vstack([up, pts])
                wp = (root @ np.c_[pts, np.ones(len(pts))].T).T[:, :3]
                rad = PANTS_R * s * np.linspace(1.0, 0.93, len(wp))
                pants.append(geo.paint(geo.tube(wp, rad, n=16, caps=False), _rgb(L.get('bottom', '#2F5FB8'))))
                d = wp[-1] - wp[-2]
                d /= max(np.linalg.norm(d), 1e-9)
                c0, c1 = wp[-1] - d * CUFF[1] * 0.75 * s, wp[-1] + d * CUFF[1] * 0.25 * s
                cuff = geo.cylinder(PANTS_R * CUFF[0] * s * 0.93, CUFF[1] * s, 20, caps=True)
                pants.append(geo.paint(geo.xform(cuff, geo.frame_to(d, c0)), _rgb(L.get('cuff', CUFF_COL))))
        limbs = geo.merge(*[geo.paint(p, _rgb(LIMB_COL)) if p['col'][0, 0] == 1.0 and p['col'][0, 1] == 1.0 else p
                            for p in parts])
        lk = lib.dynamic(lib.limb_key() if hasattr(lib, 'limb_key') else f'limbs:{self.key}:{slot}', limbs)
        items.append((lk, np.eye(4), dict(edges=1.0, oid=oid0 + 5, spec=0.12, shin=30, alpha=alpha, ink=0.0)))
        if pants:
            pk = lib.dynamic(lib.limb_key() if hasattr(lib, 'limb_key') else f'pants:{self.key}:{slot}', geo.merge(*pants))
            items.append((pk, np.eye(4), dict(edges=1.0, oid=oid0 + 6, spec=0.06, shin=12, alpha=alpha, ink=inkw * 0.8,
                                               ramp=BODY_RAMP, sh_amt=0.7)))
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
        if L.get('cutout', False):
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
            'down': ((side * (r + 0.06), 0.0, S0[2] - 0.37), (side * 0.4, 0.6, 0)),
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
