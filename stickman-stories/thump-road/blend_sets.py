"""Blender (bpy 5.3, Cycles on the CPU) sets for The Thump-Thump Road, built from code: a red sandstone canyon with
his gapped concrete highway on a ledge, the rival's seamless white highway on the far wall, a desert town and the
boss's office. Each plate in shots.PLATES is rendered once, a little wider than the frame, to out/plates/<key>.png;
`layers` are rendered alone on a transparent film (cars, the slab that slides) for the compositor to move.

  python3 blend_sets.py                 every plate not rendered yet
  python3 blend_sets.py road_low,office those plates (again)
  PLATE_SAMPLES=24 PLATE_SCALE=0.5      quick drafts
"""
import math
import os
import sys
import time

import numpy as np
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import shots as SH  # noqa: E402

# --------------------------------------------------------------------------- settings
OUT = os.path.join(os.environ.get('THUMP_OUT', os.path.join(HERE, 'out')), 'plates')
SAMPLES = int(os.environ.get('PLATE_SAMPLES', 20))
SCALE = float(os.environ.get('PLATE_SCALE', 1.0))
FONTS = dict(sign=['/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf',
                   '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'],
             paper=['/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'])
ROCK = ['#7A2C1A', '#963A22', '#AE4C2A', '#C2623A', '#CF7848', '#D98E5C', '#E2A877', '#B85A34']
SUN = dict(day=dict(elev=38.0, azim=40.0, power=4.0, col='#FFF1DC', sky=0.75),      # morning: from the east (+X)
           sun=dict(elev=24.0, azim=-50.0, power=4.6, col='#FFD7A0', sky=0.7,       # afternoon: from the west
                    grad=['#F6C9A0', '#F2D8C0', '#86B2E0', '#3A72C4']),
           office=dict(elev=30.0, azim=-20.0, power=3.0, col='#FFE7C4', sky=0.5))
HAZE = dict(col='#D8D2CC', dist=3500.0, deep0=-30.0, deep1=-190.0)


# --------------------------------------------------------------------------- small helpers
def lin(h, a=1.0):
    h = h.lstrip('#')
    return tuple((int(h[i:i + 2], 16) / 255.0) ** 2.2 for i in (0, 2, 4)) + (a,)


def link(ob):
    bpy.context.scene.collection.objects.link(ob)
    return ob


def font(kind):
    for p in FONTS[kind]:
        if os.path.exists(p):
            return bpy.data.fonts.load(p, check_existing=True)
    return None


def _hash(ix, iy, seed):
    v = np.sin(ix * 127.1 + iy * 311.7 + seed * 74.7) * 43758.5453
    return v - np.floor(v)


def vnoise(x, y, seed=0):
    xi, yi = np.floor(x), np.floor(y)
    xf, yf = x - xi, y - yi
    u, v = xf * xf * (3 - 2 * xf), yf * yf * (3 - 2 * yf)
    a, b = _hash(xi, yi, seed), _hash(xi + 1, yi, seed)
    c, d = _hash(xi, yi + 1, seed), _hash(xi + 1, yi + 1, seed)
    return (a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v) * 2 - 1


def fbm(x, y, octaves=5, seed=0):
    s, amp, tot = 0.0, 1.0, 0.0
    for k in range(octaves):
        s = s + amp * vnoise(x * 2 ** k, y * 2 ** k, seed + k * 13)
        tot += amp
        amp *= 0.5
    return s / tot


def mesh_obj(name, verts, faces, mat=None, smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    me.update()
    if smooth:
        try:
            me.shade_smooth()
        except AttributeError:
            me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    ob = link(bpy.data.objects.new(name, me))
    if mat:
        ob.data.materials.append(mat)
    return ob


def grid(name, X, Y, Z, mat, smooth=True):
    ny, nx = X.shape
    idx = np.arange(ny * nx).reshape(ny, nx)
    faces = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4)
    return mesh_obj(name, np.stack([X, Y, Z], -1).reshape(-1, 3), faces, mat, smooth)


def box(name, c, s, mat, bevel=0.0, rot=(0, 0, 0)):
    x, y, z = s[0] / 2, s[1] / 2, s[2] / 2
    v = [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z), (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    ob = mesh_obj(name, v, f, mat)
    ob.location = c
    ob.rotation_euler = rot
    if bevel > 0:
        m = ob.modifiers.new('bevel', 'BEVEL')
        m.width, m.segments, m.limit_method = bevel, 2, 'NONE'
    return ob


def cyl(name, c, r, h, mat, n=24, rot=(0, 0, 0), r2=None, bevel=0.0):
    r2 = r if r2 is None else r2
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    v = [(r * math.cos(t), r * math.sin(t), -h / 2) for t in a] + [(r2 * math.cos(t), r2 * math.sin(t), h / 2) for t in a]
    f = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    ob = mesh_obj(name, v, f, mat, smooth=True)
    ob.location, ob.rotation_euler = c, rot
    ob.data.polygons[0].use_smooth = False
    ob.data.polygons[1].use_smooth = False
    if bevel > 0:
        m = ob.modifiers.new('bevel', 'BEVEL')
        m.width, m.segments, m.limit_method = bevel, 2, 'ANGLE'
    return ob


def sphere(name, c, r, mat, sub=3, scale=(1, 1, 1)):
    me = bpy.data.meshes.new(name)
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    bm.to_mesh(me)
    bm.free()
    try:
        me.shade_smooth()
    except AttributeError:
        pass
    ob = link(bpy.data.objects.new(name, me))
    ob.location, ob.scale = c, scale
    if mat:
        ob.data.materials.append(mat)
    return ob


def text(name, body, c, size, mat, kind='sign', rot=(math.pi / 2, 0, 0), extrude=0.004, align='CENTER'):
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body = body
    f = font(kind)
    if f:
        cu.font = f
    cu.size, cu.extrude, cu.align_x, cu.align_y = size, extrude, align, 'CENTER'
    ob = link(bpy.data.objects.new(name, cu))
    ob.location, ob.rotation_euler = c, rot
    ob.data.materials.append(mat)
    return ob


# --------------------------------------------------------------------------- materials
def new_mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    try:
        m.cycles.emission_sampling = 'NONE'     # the haze glows but is no light: treating every wall as a lamp halved the speed
    except (AttributeError, TypeError):
        pass
    nt = m.node_tree
    return m, nt, nt.nodes['Principled BSDF']


def _haze(nt, bsdf):
    """Aerial haze in the material: far and deep surfaces fade to the sky's haze, so the canyon has no bottom."""
    out = nt.nodes['Material Output']
    cd = nt.nodes.new('ShaderNodeCameraData')
    geo_ = nt.nodes.new('ShaderNodeNewGeometry')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(geo_.outputs['Position'], sep.inputs[0])
    m1 = nt.nodes.new('ShaderNodeMath'); m1.operation = 'MULTIPLY'; m1.inputs[1].default_value = -1.0 / HAZE['dist']
    nt.links.new(cd.outputs['View Distance'], m1.inputs[0])
    e1 = nt.nodes.new('ShaderNodeMath'); e1.operation = 'EXPONENT'
    nt.links.new(m1.outputs[0], e1.inputs[0])
    f1 = nt.nodes.new('ShaderNodeMath'); f1.operation = 'SUBTRACT'; f1.inputs[0].default_value = 1.0
    nt.links.new(e1.outputs[0], f1.inputs[1])
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value, mr.inputs['From Max'].default_value = HAZE['deep0'], HAZE['deep1']
    mr.inputs['To Min'].default_value, mr.inputs['To Max'].default_value = 0.0, 0.96
    nt.links.new(sep.outputs['Z'], mr.inputs['Value'])
    mx = nt.nodes.new('ShaderNodeMath'); mx.operation = 'MAXIMUM'; mx.use_clamp = True
    nt.links.new(f1.outputs[0], mx.inputs[0])
    nt.links.new(mr.outputs['Result'], mx.inputs[1])
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = lin(HAZE['col'])
    em.inputs['Strength'].default_value = 1.05
    mix = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(mx.outputs[0], mix.inputs['Fac'])
    nt.links.new(bsdf.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs['Surface'])


def _bump(nt, bsdf, scale, strength, detail=6.0, kind='noise', dist=0.1):
    n = nt.nodes.new('ShaderNodeTexNoise' if kind == 'noise' else 'ShaderNodeTexVoronoi')
    n.inputs['Scale'].default_value = scale
    if kind == 'noise':
        n.inputs['Detail'].default_value = detail
    geo_ = nt.nodes.new('ShaderNodeNewGeometry')
    nt.links.new(geo_.outputs['Position'], n.inputs['Vector'])
    b = nt.nodes.new('ShaderNodeBump')
    b.inputs['Strength'].default_value = strength
    b.inputs['Distance'].default_value = dist
    nt.links.new(n.outputs['Fac'] if kind == 'noise' else n.outputs['Distance'], b.inputs['Height'])
    prev = bsdf.inputs['Normal'].links[0].from_socket if bsdf.inputs['Normal'].is_linked else None
    if prev is not None:
        nt.links.new(prev, b.inputs['Normal'])
    nt.links.new(b.outputs['Normal'], bsdf.inputs['Normal'])
    return n


def _ramp(nt, cols, positions=None):
    r = nt.nodes.new('ShaderNodeValToRGB')
    el = r.color_ramp.elements
    positions = positions or np.linspace(0, 1, len(cols)).tolist()
    while len(el) < len(cols):
        el.new(0.5)
    for e, c, p in zip(el, cols, positions):
        e.position, e.color = p, lin(c)
    return r


MATS = {}


def mat_rock(name='rock', cols=ROCK, band=7.0, haze=True):
    """Sandstone: strata of every thickness from a noise read along the (warped) height, the odd bleached layer,
    dark desert-varnish streaks running down the face, grime in the hollows and two scales of bumps."""
    if name in MATS:
        return MATS[name]
    m, nt, bsdf = new_mat(name)
    L = nt.links.new
    geo_ = nt.nodes.new('ShaderNodeNewGeometry')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    L(geo_.outputs['Position'], sep.inputs[0])

    def noise(vec, scale, detail, rough=0.55):
        n = nt.nodes.new('ShaderNodeTexNoise')
        n.inputs['Scale'].default_value, n.inputs['Detail'].default_value = scale, detail
        n.inputs['Roughness'].default_value = rough
        L(vec, n.inputs['Vector'])
        return n.outputs['Fac']

    def math_(op, a, b=None, c=None, clamp=False):
        n = nt.nodes.new('ShaderNodeMath')
        n.operation, n.use_clamp = op, clamp
        for i, v in enumerate((a, b, c)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = float(v)
            else:
                L(v, n.inputs[i])
        return n.outputs[0]

    def vec(fx, fy, fz, zsock=None):
        c = nt.nodes.new('ShaderNodeCombineXYZ')
        L(math_('MULTIPLY', sep.outputs['X'], fx), c.inputs['X'])
        L(math_('MULTIPLY', sep.outputs['Y'], fy), c.inputs['Y'])
        L(math_('MULTIPLY', zsock if zsock is not None else sep.outputs['Z'], fz), c.inputs['Z'])
        return c.outputs['Vector']

    def mix(a, b, fac, blend='MULTIPLY'):
        n = nt.nodes.new('ShaderNodeMix')
        n.data_type, n.blend_type = 'RGBA', blend
        n.inputs['Factor'].default_value = fac
        L(a, n.inputs['A'])
        L(b, n.inputs['B'])
        return n.outputs['Result']

    # the strata lean and wander: height + a slow warp
    warp = math_('MULTIPLY_ADD', noise(geo_.outputs['Position'], 0.03, 3.0), 5.0, -2.5)
    zw = math_('ADD', sep.outputs['Z'], warp)
    strata = noise(vec(0.004, 0.004, 1.0 / band, zw), 1.0, 7.0, 0.62)
    r = _ramp(nt, list(cols), [0.26, 0.34, 0.41, 0.47, 0.53, 0.59, 0.66, 0.74][:len(cols)])
    L(strata, r.inputs['Fac'])
    col = r.outputs['Color']
    # thin laminations inside each layer
    lam = _ramp(nt, ['#C9AE9C', '#FFFFFF', '#FFF6EC'], [0.3, 0.5, 0.75])
    L(noise(vec(0.01, 0.01, 1.7, zw), 1.0, 2.0), lam.inputs['Fac'])
    col = mix(col, lam.outputs['Color'], 0.45)
    # the odd bleached layer
    ble = _ramp(nt, ['#000000', '#000000', '#FFFFFF'], [0.0, 0.64, 0.72])
    L(noise(vec(0.002, 0.002, 1.0 / (band * 2.3), zw), 1.0, 2.0), ble.inputs['Fac'])
    pale = nt.nodes.new('ShaderNodeMix')
    pale.data_type, pale.blend_type = 'RGBA', 'MIX'
    L(ble.outputs['Color'], pale.inputs['Factor'])
    L(col, pale.inputs['A'])
    pale.inputs['B'].default_value = lin('#E3B48C')
    col = pale.outputs['Result']
    # desert varnish: dark streaks down the face
    var = _ramp(nt, ['#4E3022', '#8A6450', '#FFFFFF'], [0.30, 0.40, 0.52])
    L(noise(vec(0.45, 0.45, 0.012), 1.0, 5.0, 0.6), var.inputs['Fac'])
    col = mix(col, var.outputs['Color'], 0.55)
    # grime in the hollows and a fine grain
    gr = _ramp(nt, ['#5A4A40', '#FFFFFF'], [0.35, 0.62])
    L(noise(geo_.outputs['Position'], 0.6, 4.0), gr.inputs['Fac'])
    col = mix(col, gr.outputs['Color'], 0.3)
    fine = _ramp(nt, ['#B89A88', '#FFFFFF', '#FFF4E8'], [0.3, 0.55, 0.8])
    L(noise(geo_.outputs['Position'], 2.2, 8.0), fine.inputs['Fac'])
    col = mix(col, fine.outputs['Color'], 0.22)
    L(col, bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.92
    _bump(nt, bsdf, 0.7, 0.45, kind='voronoi', dist=0.4)
    _bump(nt, bsdf, 3.0, 0.3, detail=6.0, dist=0.06)
    if haze:
        _haze(nt, bsdf)
    MATS[name] = m
    return m


def mat_plain(name, col, rough=0.6, metal=0.0, haze=True, spec=0.5, bump=None, emit=None, coat=0.0):
    key = name
    if key in MATS:
        return MATS[key]
    m, nt, bsdf = new_mat(name)
    bsdf.inputs['Base Color'].default_value = lin(col)
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Metallic'].default_value = metal
    if 'Coat Weight' in bsdf.inputs and coat:
        bsdf.inputs['Coat Weight'].default_value = coat
    if emit:
        bsdf.inputs['Emission Color'].default_value = lin(emit[0])
        bsdf.inputs['Emission Strength'].default_value = emit[1]
    if bump:
        _bump(nt, bsdf, bump[0], bump[1], dist=bump[2] if len(bump) > 2 else 0.05)
    if haze:
        _haze(nt, bsdf)
    MATS[key] = m
    return m


def mat_glass(name='glass_car'):
    """A windscreen you can see the 2D passengers through: clear glass, transparent to the film in a layer render."""
    if name in MATS:
        return MATS[name]
    m, nt, bsdf = new_mat(name)
    bsdf.inputs['Base Color'].default_value = lin('#E8F2F6')
    bsdf.inputs['Roughness'].default_value = 0.02
    bsdf.inputs['Transmission Weight'].default_value = 1.0
    bsdf.inputs['IOR'].default_value = 1.2
    MATS[name] = m
    return m


def mat_ruled(name='ruled_paper'):
    """Notebook paper: blue rules every 7 mm and a red margin, on world coordinates (the sheet stands at y ~ G)."""
    if name in MATS:
        return MATS[name]
    m, nt, bsdf = new_mat(name)
    L = nt.links.new
    geo_ = nt.nodes.new('ShaderNodeNewGeometry')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    L(geo_.outputs['Position'], sep.inputs[0])
    mz = nt.nodes.new('ShaderNodeMath'); mz.operation = 'MULTIPLY'; mz.inputs[1].default_value = 1 / 0.007
    L(sep.outputs['Z'], mz.inputs[0])
    fr = nt.nodes.new('ShaderNodeMath'); fr.operation = 'FRACT'
    L(mz.outputs[0], fr.inputs[0])
    lt = nt.nodes.new('ShaderNodeMath'); lt.operation = 'LESS_THAN'; lt.inputs[1].default_value = 0.13
    L(fr.outputs[0], lt.inputs[0])
    mx = nt.nodes.new('ShaderNodeMath'); mx.operation = 'SUBTRACT'; mx.inputs[1].default_value = SH.GAP_CX - 0.03
    L(sep.outputs['X'], mx.inputs[0])
    ab = nt.nodes.new('ShaderNodeMath'); ab.operation = 'ABSOLUTE'
    L(mx.outputs[0], ab.inputs[0])
    mg = nt.nodes.new('ShaderNodeMath'); mg.operation = 'LESS_THAN'; mg.inputs[1].default_value = 0.0007
    L(ab.outputs[0], mg.inputs[0])
    c1 = nt.nodes.new('ShaderNodeMix'); c1.data_type = 'RGBA'
    c1.inputs['A'].default_value, c1.inputs['B'].default_value = lin('#F7F5EF'), lin('#7FA6D6')
    L(lt.outputs[0], c1.inputs['Factor'])
    c2 = nt.nodes.new('ShaderNodeMix'); c2.data_type = 'RGBA'
    c2.inputs['B'].default_value = lin('#D8504A')
    L(c1.outputs['Result'], c2.inputs['A'])
    L(mg.outputs[0], c2.inputs['Factor'])
    L(c2.outputs['Result'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.8
    tr = nt.nodes.new('ShaderNodeBsdfTranslucent')                 # the sun behind it shines through
    L(c2.outputs['Result'], tr.inputs['Color'])
    mixs = nt.nodes.new('ShaderNodeMixShader')
    mixs.inputs['Fac'].default_value = 0.4
    L(bsdf.outputs[0], mixs.inputs[1])
    L(tr.outputs[0], mixs.inputs[2])
    L(mixs.outputs[0], nt.nodes['Material Output'].inputs['Surface'])
    MATS[name] = m
    return m


def mat_concrete(name='concrete', base='#A39A8C', var=('#8E8578', '#B5AD9F'), rough=0.85, gloss=False):
    if name in MATS:
        return MATS[name]
    m, nt, bsdf = new_mat(name)
    geo_ = nt.nodes.new('ShaderNodeNewGeometry')
    n = nt.nodes.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value, n.inputs['Detail'].default_value = 0.8, 6.0
    nt.links.new(geo_.outputs['Position'], n.inputs['Vector'])
    oi = nt.nodes.new('ShaderNodeObjectInfo')
    add = nt.nodes.new('ShaderNodeMath'); add.operation = 'MULTIPLY_ADD'
    add.inputs[1].default_value = 0.25
    nt.links.new(oi.outputs['Random'], add.inputs[0])
    nt.links.new(n.outputs['Fac'], add.inputs[2])
    r = _ramp(nt, [var[0], base, var[1]], [0.25, 0.55, 0.9])
    nt.links.new(add.outputs[0], r.inputs['Fac'])
    nt.links.new(r.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = rough
    if gloss and 'Coat Weight' in bsdf.inputs:
        bsdf.inputs['Coat Weight'].default_value = 0.25
        bsdf.inputs['Coat Roughness'].default_value = 0.25
    _bump(nt, bsdf, 25.0, 0.12, detail=6.0, dist=0.01)
    _haze(nt, bsdf)
    MATS[name] = m
    return m


def mat_pebbles(name='pebbles'):
    if name in MATS:
        return MATS[name]
    m, nt, bsdf = new_mat(name)
    oi = nt.nodes.new('ShaderNodeObjectInfo')
    r = _ramp(nt, ['#5E4A40', '#8C5A44', '#A9826A', '#7A7470', '#B46A48', '#C9AE94', '#6E3A2A'])
    nt.links.new(oi.outputs['Random'], r.inputs['Fac'])
    nt.links.new(r.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.85
    _bump(nt, bsdf, 18.0, 0.25, detail=4.0, dist=0.01)
    _haze(nt, bsdf)
    MATS[name] = m
    return m


def mat_ground(name='ground', cols=('#9A5A3C', '#B8754A', '#C98E60'), scale=0.4):
    if name in MATS:
        return MATS[name]
    m, nt, bsdf = new_mat(name)
    geo_ = nt.nodes.new('ShaderNodeNewGeometry')
    n = nt.nodes.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value, n.inputs['Detail'].default_value = scale, 6.0
    nt.links.new(geo_.outputs['Position'], n.inputs['Vector'])
    r = _ramp(nt, list(cols))
    nt.links.new(n.outputs['Fac'], r.inputs['Fac'])
    nt.links.new(r.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.95
    _bump(nt, bsdf, 12.0, 0.35, detail=6.0, dist=0.02)
    _haze(nt, bsdf)
    MATS[name] = m
    return m


def mat_wood(name='wood', base='#8A5A36', dark='#5E3A22', scale=2.0, paint=None):
    if name in MATS:
        return MATS[name]
    m, nt, bsdf = new_mat(name)
    geo_ = nt.nodes.new('ShaderNodeNewGeometry')
    w = nt.nodes.new('ShaderNodeTexWave')
    w.inputs['Scale'].default_value = scale
    w.inputs['Distortion'].default_value = 6.0
    w.inputs['Detail'].default_value = 3.0
    nt.links.new(geo_.outputs['Position'], w.inputs['Vector'])
    r = _ramp(nt, [dark, base, dark if paint is None else base])
    nt.links.new(w.outputs['Fac'], r.inputs['Fac'])
    nt.links.new(r.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.7
    _bump(nt, bsdf, 30.0, 0.1, dist=0.005)
    _haze(nt, bsdf)
    MATS[name] = m
    return m


def mat_stripes(name, a, b, scale=4.0, rough=0.5, axis='Z'):
    if name in MATS:
        return MATS[name]
    m, nt, bsdf = new_mat(name)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Object'], sep.inputs[0])
    mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = scale
    nt.links.new(sep.outputs[axis], mu.inputs[0])
    fr = nt.nodes.new('ShaderNodeMath'); fr.operation = 'FRACT'
    nt.links.new(mu.outputs[0], fr.inputs[0])
    gt = nt.nodes.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 0.5
    nt.links.new(fr.outputs[0], gt.inputs[0])
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'
    mix.inputs['A'].default_value, mix.inputs['B'].default_value = lin(a), lin(b)
    nt.links.new(gt.outputs[0], mix.inputs['Factor'])
    nt.links.new(mix.outputs['Result'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = rough
    _haze(nt, bsdf)
    MATS[name] = m
    return m


# --------------------------------------------------------------------------- the world
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATS.clear()
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = SAMPLES
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.04
    try:
        sc.cycles.use_fast_gi = True            # bounce light approximated past the first bounce
        sc.cycles.fast_gi_method = 'ADD'
    except (AttributeError, TypeError):
        pass
    sc.cycles.use_denoising = True
    try:
        sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    except TypeError:
        pass
    sc.cycles.max_bounces, sc.cycles.diffuse_bounces, sc.cycles.glossy_bounces = 4, 2, 1
    sc.cycles.transmission_bounces, sc.cycles.transparent_max_bounces, sc.cycles.volume_bounces = 2, 4, 0
    sc.cycles.caustics_reflective = sc.cycles.caustics_refractive = False
    vs = sc.view_settings
    vs.view_transform = 'AgX'
    for lk in ('AgX - Punchy', 'Punchy'):
        try:
            vs.look = lk
            break
        except TypeError:
            continue
    vs.exposure = 0.0
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGB'
    w = bpy.data.worlds.new('world')
    sc.world = w
    return sc


def sky_and_sun(state='day'):
    """A painted sky like the reference's: deep blue overhead, pale at the horizon, soft white cumulus; it lights the
    scene as the ambient. The sun is a lamp (sharp, cheap shadows)."""
    s = SUN[state]
    sc = bpy.context.scene
    w = sc.world
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputWorld')
    bg = nt.nodes.new('ShaderNodeBackground')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    grad = _ramp(nt, s.get('grad', ['#F2D6B8', '#BFD8F0', '#6FA6E2', '#2F6EC8']), [0.0, 0.08, 0.3, 0.75])
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value, mr.inputs['From Max'].default_value = -0.05, 1.0
    nt.links.new(sep.outputs['Z'], mr.inputs['Value'])
    nt.links.new(mr.outputs['Result'], grad.inputs['Fac'])
    # clouds: noise on the direction projected onto a cloud ceiling, kept to the upper sky
    dv = nt.nodes.new('ShaderNodeVectorMath'); dv.operation = 'DIVIDE'
    nt.links.new(tc.outputs['Generated'], dv.inputs[0])
    mz = nt.nodes.new('ShaderNodeMath'); mz.operation = 'MAXIMUM'; mz.inputs[1].default_value = 0.06
    nt.links.new(sep.outputs['Z'], mz.inputs[0])
    cz = nt.nodes.new('ShaderNodeCombineXYZ')
    for i in range(3):
        nt.links.new(mz.outputs[0], cz.inputs[i])
    nt.links.new(cz.outputs[0], dv.inputs[1])
    nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value, nz.inputs['Detail'].default_value = 0.9, 6.0
    nz.inputs['Roughness'].default_value = 0.6
    nt.links.new(dv.outputs[0], nz.inputs['Vector'])
    cr = _ramp(nt, ['#000000', '#FFFFFF'], [0.56, 0.7])
    nt.links.new(nz.outputs['Fac'], cr.inputs['Fac'])
    fade = nt.nodes.new('ShaderNodeMapRange')
    fade.inputs['From Min'].default_value, fade.inputs['From Max'].default_value = 0.03, 0.2
    nt.links.new(sep.outputs['Z'], fade.inputs['Value'])
    cm = nt.nodes.new('ShaderNodeMath'); cm.operation = 'MULTIPLY'
    nt.links.new(cr.outputs['Color'], cm.inputs[0])
    nt.links.new(fade.outputs['Result'], cm.inputs[1])
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'
    nt.links.new(cm.outputs[0], mix.inputs['Factor'])
    nt.links.new(grad.outputs['Color'], mix.inputs['A'])
    mix.inputs['B'].default_value = lin('#FFFFFF')
    nt.links.new(mix.outputs['Result'], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = s['sky']
    nt.links.new(bg.outputs[0], out.inputs['Surface'])
    for ob in [o for o in bpy.data.objects if o.name.startswith('sun_lamp')]:
        bpy.data.objects.remove(ob)
    ld = bpy.data.lights.new('sun_lamp', 'SUN')
    ld.energy = s['power']
    ld.color = lin(s['col'])[:3]
    ld.angle = math.radians(2.5)
    ob = link(bpy.data.objects.new('sun_lamp', ld))
    el, az = math.radians(s['elev']), math.radians(s['azim'])
    d = Vector((math.cos(el) * math.sin(az), -math.cos(el) * math.cos(az), math.sin(el)))   # towards the sun
    ob.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()


def camera(c, dof=None, scale=1.0):
    sc = bpy.context.scene
    for ob in [o for o in bpy.data.objects if o.name == 'cam']:
        bpy.data.objects.remove(ob)
    cd = bpy.data.cameras.new('cam')
    cd.sensor_fit = 'VERTICAL'
    cd.sensor_height = 24.0
    cd.angle_y = math.radians(SH.plate_fov(c['fov']))
    cd.clip_start, cd.clip_end = 0.03, 5000.0
    if dof:
        cd.dof.use_dof = True
        cd.dof.focus_distance = dof[0]
        cd.dof.aperture_fstop = dof[1]
    ob = link(bpy.data.objects.new('cam', cd))
    eye, tgt = Vector(c['eye']), Vector(c['target'])
    ob.location = eye
    q = (tgt - eye).to_track_quat('-Z', 'Y')
    ob.rotation_euler = q.to_euler()
    if c.get('roll'):
        ob.rotation_euler.rotate_axis('Z', -c['roll'])
    sc.camera = ob
    w, h = SH.plate_size()
    sc.render.resolution_x, sc.render.resolution_y = int(w * scale), int(h * scale)
    sc.render.resolution_percentage = 100


# --------------------------------------------------------------------------- the canyon
def canyon(rival_detail=True):
    """Both canyon walls and the abyss: his ledge (road at z 0, x -3.5..3.5) on the west wall, the rival's ledge on
    the east wall at x ~ RIVAL_X. Rock faces are heightfields displaced along X with sandstone ledges. The cliffs below
    the ledges step in as they go down (the canyon narrows to a V far below in the haze), and the canyon runs on for
    three kilometres so the roads fade into the distance instead of ending at a wall."""
    rock = mat_rock()
    rng = np.random.default_rng(3)
    YB, YN, YF = np.linspace(-1500, -155, 150), np.linspace(-150, 900, 420), np.linspace(905, 3000, 170)
    # the west wall above his road: x = -6 - d(y, z), z 0..95
    Y, Z = np.meshgrid(np.concatenate([YB, YN, YF]), np.concatenate([np.linspace(-0.4, 12, 40), np.linspace(12.5, 95, 70)]))
    d = 2.4 * fbm(Y * 0.012, Z * 0.03, 5, 1) + 1.1 * fbm(Y * 0.08, Z * 0.12, 4, 2) + 0.25 * fbm(Y * 0.5, Z * 0.6, 3, 9)
    ledge = 1.3 * ((Z / 6.5) % 1.0) ** 3 + 0.8 * ((Z / 15.0) % 1.0) ** 4
    lean = np.clip(Z, 0, None) * 0.12                      # the wall leans back as it rises
    X = -6.0 - np.abs(d) - ledge - lean + 0.6 * np.exp(-np.clip(Z, 0, None) / 0.8)   # a toe meeting the shoulder
    grid('wall_west', X, Y, Z, rock)
    # the cliff under his road, down into the haze: x = 5.7 + g(y, z), stepping out towards the middle as it drops
    Y, Z = np.meshgrid(np.concatenate([np.linspace(-1500, -155, 110), np.linspace(-150, 900, 300), np.linspace(905, 3000, 120)]),
                       np.concatenate([np.linspace(0.05, -8, 30), np.linspace(-9, -330, 70)]))
    g = 3.6 * fbm(Y * 0.015, Z * 0.03, 5, 4) + 1.6 * fbm(Y * 0.045, Z * 0.06, 4, 13) + 0.9 * fbm(Y * 0.1, Z * 0.1, 4, 5)
    X = 5.7 + np.abs(g) * np.clip(-Z / 3.0, 0, 1) + 1.6 * ((-Z / 7.0) % 1.0) ** 3 + np.clip(-Z, 0, None) * 0.11
    grid('cliff_west', X, Y, Z, rock)
    dirt = mat_ground('dirt', ('#6E4634', '#8A5A40', '#9E6E4E'), 2.0)
    # the ledge he builds on, on both sides of the road bed (no dirt under the slabs: a gap shows the black bed)
    for nm, x0, x1 in (('ledge_west_a', -16, -3.52), ('ledge_west_b', 3.52, 5.75)):
        grid(nm, *np.meshgrid(np.linspace(x0, x1, 2), np.linspace(-1500, 3000, 2)), np.full((2, 2), -0.07), dirt)
    grid('ledge_east', *np.meshgrid(np.linspace(SH.RIVAL_X - 5.65, SH.RIVAL_X + 16, 2), np.linspace(-1500, 3000, 2)),
         np.full((2, 2), -0.07), mat_ground('sand_ledge', ('#C08458', '#D49A6A', '#E0B080'), 0.8))
    # the east wall, with the rival's ledge at z 0 (x RIVAL_X - 5.6 .. ) and rock above and below
    Y, Z = np.meshgrid(np.concatenate([np.linspace(-1500, -205, 120), np.linspace(-200, 1000, 380), np.linspace(1005, 3000, 150)]),
                       np.concatenate([np.linspace(-330, -1.0, 70), np.linspace(-0.4, 12, 30), np.linspace(12.5, 110, 50)]))
    e = 7.0 * fbm(Y * 0.006, Z * 0.012, 4, 7) + 2.5 * fbm(Y * 0.03, Z * 0.05, 4, 8) + 0.8 * fbm(Y * 0.12, Z * 0.15, 3, 6)
    e = e + 9.0 * np.clip(np.sin(Y / 23.0 + 2.0 * fbm(Y * 0.01, Z * 0.01, 3, 12)), -0.2, 1.0) * np.clip(np.abs(Z) / 30.0, 0, 1)
    above = Z > 0
    X = np.where(above, SH.RIVAL_X + 5.8 + np.abs(e) + 1.3 * ((Z / 6.0) % 1.0) ** 3 + np.clip(Z, 0, None) * 0.15,
                 SH.RIVAL_X - 5.6 - np.abs(e) - 0.9 * ((-Z / 7.0) % 1.0) ** 3 - np.clip(-Z, 0, None) * 0.11)
    grid('wall_east', X, Y, Z, rock)
    # the canyon floor, far below in the haze
    grid('floor_deep', *np.meshgrid(np.linspace(-60, SH.RIVAL_X + 60, 2), np.linspace(-1500, 3000, 2)),
         np.full((2, 2), -330.0), rock)
    # mesas out on the plateaus, and one far beyond the canyon's end (seen from the air)
    for k, (cx, cy, w_, h_) in enumerate(((-330, 1500, 200, 150), (480, 1900, 260, 140), (-420, 2700, 260, 170),
                                          (520, 3300, 300, 150))):
        xs = np.linspace(cx - w_, cx + w_, 120)
        z0, z1 = 80.0, h_ + 95.0
        u = (xs - cx) / w_
        prof = (0.8 + 0.35 * fbm(xs * 0.006, np.full_like(xs, k * 7.0), 4, 40 + k)) * np.clip((1 - np.abs(u)) * 4.0, 0, 1) ** 0.5
        V = np.linspace(0, 1, 30)
        XX, VV = np.meshgrid(xs, V)
        ZZ = z0 + (z1 - z0) * prof[None, :] * VV
        YY = cy + 20 * fbm(XX * 0.01, ZZ * 0.02, 4, 20 + k) + np.clip(VV - 0.85, 0, None) * 120.0
        grid(f'mesa_{k}', XX, YY, ZZ, rock)
    # the plateau tops on both sides
    for name, x0, x1 in (('top_west', -700, -5.8 - 95 * 0.12 - 2), ('top_east', SH.RIVAL_X + 22, 900)):
        Xp, Yp = np.meshgrid(np.linspace(x0, x1, 70), np.linspace(-1500, 3200, 260))
        Zp = 95.0 + 3 * fbm(Xp * 0.02, Yp * 0.02, 4, 30) if name == 'top_west' else 110 + 3 * fbm(Xp * 0.02, Yp * 0.02, 4, 31)
        grid(name, Xp, Yp, Zp, mat_ground('plateau', ('#A8613C', '#C07C4C', '#D39A68'), 0.05))
    return rng


def _rocks(n=6):
    """A few lumpy pebbles to scatter (hidden from the render; instanced)."""
    out = []
    rng = np.random.default_rng(11)
    mat = mat_pebbles()
    import bmesh
    for k in range(n):
        me = bpy.data.meshes.new(f'pebble_{k}')
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        for v in bm.verts:
            p = v.co
            f = 1.0 + 0.22 * math.sin(3.1 * p.x + k) * math.cos(2.3 * p.y - k) + 0.12 * rng.standard_normal()
            v.co = Vector((p.x * f * rng.uniform(0.8, 1.3), p.y * f * rng.uniform(0.8, 1.2), p.z * f * rng.uniform(0.45, 0.7)))
        bm.to_mesh(me)
        bm.free()
        ob = link(bpy.data.objects.new(f'pebble_{k}', me))
        ob.data.materials.append(mat)
        ob.location = (0, -2000, -900)                     # the instancing source, out of sight under the canyon
        out.append(ob)
    coll = bpy.data.collections.new('pebbles')
    for ob in out:
        coll.objects.link(ob)
    return coll


def scatter(name, x0, x1, y0, y1, z, count, coll, size=(0.06, 0.14), seed=1):
    """Pebbles instanced on a strip (a hair particle system with object instances)."""
    ob = grid(name, *np.meshgrid(np.linspace(x0, x1, 2), np.linspace(y0, y1, 2)), np.full((2, 2), z), mat_ground('dirt',
              ('#6E4634', '#8A5A40', '#9E6E4E'), 2.0))
    ps = ob.modifiers.new('scatter', 'PARTICLE_SYSTEM').particle_system
    st = ps.settings
    st.type = 'HAIR'
    st.count = int(count)
    st.hair_length = 1.0
    try:
        st.use_advanced_hair = True
    except AttributeError:
        pass
    st.render_type = 'COLLECTION'
    st.instance_collection = coll
    st.use_collection_pick_random = True
    st.particle_size = (size[0] + size[1]) / 2
    st.size_random = 0.7
    st.use_rotations = True
    st.rotation_mode = 'NOR'
    st.rotation_factor_random = 1.0
    st.phase_factor_random = 2.0
    st.emit_from = 'FACE'
    st.distribution = 'RAND'
    ps.seed = seed
    return ob


def his_road(pebbles, state=None):
    """Concrete slabs fifteen feet long with a finger-wide gap between each, a gravel bed, shoulders, the guard posts
    on the drop side and a painted centre line. state 'may', 'july' or 'shut' narrows the close-ups' gap (number 6)
    to SH.GAP_STATE[state]: the slab before it (number 5, the far one from the close-ups' camera) creeps up to it."""
    conc = mat_concrete()
    bed = mat_plain('bed', '#0E0B0A', 1.0)           # the slit under a gap reads black
    paint = mat_plain('paint', '#F2D16B', 0.55)
    w6 = SH.GAP_STATE.get(state, SH.GAP)
    n0, n1 = -8, 70
    for k in range(n0, n1):
        y0 = SH.gap_y(k) + SH.GAP / 2
        y1 = SH.gap_y(k + 1) - SH.GAP / 2 if k != 5 else SH.gap_y(6) + SH.GAP / 2 - w6
        box(f'slab_{k:02d}' if k >= 0 else f'slab_m{-k:02d}', (0, (y0 + y1) / 2, -0.15), (SH.ROAD_W, y1 - y0, 0.3), conc,
            bevel=0.004)
        if k >= 0:                       # the joint below gap k: dark filler just under the surface, so a gap reads black
            gw = SH.GAP if k != 6 else w6
            if gw > 0.0005:
                yj = SH.gap_y(k) + SH.GAP / 2 - gw / 2 if k == 6 else SH.gap_y(k)
                box(f'joint_{k:02d}', (0, yj, -0.155), (SH.ROAD_W - 0.02, gw * 0.98, 0.29), bed)
        for d0 in (0.4, 2.4):
            box(f'line_{k}_{d0}', (0, y0 + d0 + 0.8, 0.0015), (0.12, 1.6, 0.004), paint)
    box('roadbed', (0, (SH.gap_y(n0) + SH.gap_y(n1)) / 2, -0.36), (SH.ROAD_W + 0.4, SH.gap_y(n1) - SH.gap_y(n0), 0.12), bed)
    # beyond the slabs: plain road far away
    box('road_far', (0, SH.gap_y(n1) + 1350, -0.15), (SH.ROAD_W, 2700, 0.3), conc)
    box('road_back', (0, SH.gap_y(n0) - 750, -0.15), (SH.ROAD_W, 1500, 0.3), conc)
    # shoulders
    scatter('shoulder_w', -5.9, -3.5, -40, 140, -0.05, 26000, pebbles, seed=2)
    scatter('shoulder_e', 3.5, 5.6, -40, 140, -0.05, 22000, pebbles, seed=3)
    grid('shoulder_w_far', *np.meshgrid(np.linspace(-6.2, -3.5, 2), np.linspace(140, 3000, 2)), np.full((2, 2), -0.05),
         mat_ground('dirt'))
    grid('shoulder_e_far', *np.meshgrid(np.linspace(3.5, 5.6, 2), np.linspace(140, 3000, 2)), np.full((2, 2), -0.05),
         mat_ground('dirt'))
    # guard posts with a rail on the drop side
    white = mat_plain('post_white', '#F4EFE6', 0.5)
    blk = mat_plain('post_black', '#1E1A18', 0.5)
    rail = mat_wood('rail_wood', '#9A6A44', '#6A4428', 3.0)
    for k in range(-12, 160):
        y = k * 3.0
        box(f'post_{k}', (4.85, y, 0.4), (0.18, 0.18, 0.9), white, bevel=0.02)
        box(f'postband_{k}', (4.85, y, 0.72), (0.19, 0.19, 0.12), blk)
    box('guardrail', (4.85, 750, 0.62), (0.08, 4500, 0.16), rail, bevel=0.01)
    for nm, x0, x1 in (('shoulder_w_back', -6.2, -3.5), ('shoulder_e_back', 3.5, 5.6)):
        grid(nm, *np.meshgrid(np.linspace(x0, x1, 2), np.linspace(-1500, -40, 2)), np.full((2, 2), -0.05), mat_ground('dirt'))


def site_props(state=None):
    """His crew's work site around gap 6: cones, barrels, the concrete saw, a barricade, planks they sit on, a shack
    with a calendar and a thermometer."""
    G = SH.G
    orange = mat_stripes('cone', '#F26A1B', '#F7F2EA', 7.0, 0.45)
    barrel = mat_stripes('barrel', '#E8641A', '#F4EFE6', 3.5, 0.5)
    for k, (x, y) in enumerate(((2.9, G - 6), (2.9, G + 3), (2.9, G + 12), (-2.9, G + 18), (2.6, G + 26))):
        cyl(f'cone_{k}', (x, y, 0.33), 0.17, 0.62, orange, 24, r2=0.025)
        box(f'cone_base_{k}', (x, y, 0.02), (0.42, 0.42, 0.04), mat_plain('cone_base', '#2A2624', 0.6), bevel=0.01)
    for k, (x, y) in enumerate(((-4.6, G - 3), (-4.9, G - 2.2), (4.2, G + 9))):
        cyl(f'barrel_{k}', (x, y, 0.45), 0.29, 0.9, barrel, 28, bevel=0.01)
    # the concrete saw: a little cart with a blade
    red = mat_plain('saw_red', '#C23A26', 0.4, coat=0.3)
    steel = mat_plain('steel', '#B9BCC2', 0.25, metal=1.0)
    blackr = mat_plain('rubber', '#1A1918', 0.8)
    sx, sy = SH.ENG[0] + 0.9, SH.ENG[1] + 0.7
    box('saw_body', (sx, sy, 0.32), (0.5, 0.75, 0.32), red, bevel=0.03)
    box('saw_engine', (sx, sy + 0.05, 0.56), (0.36, 0.4, 0.2), mat_plain('engine', '#3A3836', 0.5), bevel=0.02)
    cyl('saw_blade', (sx - 0.3, sy + 0.25, 0.28), 0.26, 0.012, steel, 48, rot=(0, math.pi / 2, 0))
    for k, dx in enumerate((-0.27, 0.27)):
        cyl(f'saw_wheel_{k}', (sx + dx, sy - 0.25, 0.1), 0.1, 0.06, blackr, 24, rot=(0, math.pi / 2, 0))
    box('saw_handle', (sx, sy - 0.65, 0.75), (0.05, 0.6, 0.05), steel, rot=(0.6, 0, 0))
    # barricade
    bar = mat_stripes('barricade', '#F4EFE6', '#E8641A', 3.0, 0.5, axis='X')
    box('barricade', (-2.2, G - 9.0, 0.85), (1.8, 0.06, 0.3), bar, bevel=0.01, rot=(0, 0, 0.1))
    for dx in (-0.8, 0.8):
        box(f'bar_leg_{dx}', (-2.2 + dx, G - 9.0, 0.45), (0.06, 0.5, 0.9), mat_wood('legwood'), rot=(0, 0, 0.1))
    sign_mat = mat_plain('sign_board', '#F2C230', 0.5)
    ink = mat_plain('sign_ink', '#1C1614', 0.6)
    box('sign_road_work', (-2.2, G - 9.0, 1.35), (1.2, 0.04, 0.5), sign_mat, bevel=0.01, rot=(0, 0, 0.1))
    text('sign_road_work_t', 'ROAD WORK', (-2.2 + 0.0025, G - 9.03, 1.35), 0.2, ink, rot=(math.pi / 2, 0, 0.1))
    # a stack of planks by the wall where the crew sits
    plank = mat_wood('plank', '#B07A4A', '#7A4E2C', 2.5)
    for k in range(4):
        box(f'plank_{k}', (-4.4, SH.G + 12.0, 0.08 + k * 0.1), (0.9, 3.6, 0.09), plank, bevel=0.008, rot=(0, 0, 0.02 * k))
    # the site shack with its calendar and thermometer
    shack = mat_wood('shack', '#A26E44', '#6E4628', 1.5)
    box('shack', (-5.0, SH.G + 21.0, 1.25), (2.0, 2.6, 2.5), shack, bevel=0.02)
    box('shack_roof', (-5.0, SH.G + 21.0, 2.56), (2.4, 3.0, 0.12), mat_plain('tin', '#7C8088', 0.4, metal=0.6), rot=(0, 0.08, 0))
    box('shack_door', (-3.99, SH.G + 21.9, 1.0), (0.02, 0.8, 1.9), mat_wood('door', '#7A4E2C', '#5A3820', 2.0), bevel=0.01)
    paper = mat_plain('calendar_paper', '#F6F1E6', 0.7)
    redp = mat_plain('calendar_red', '#C8302A', 0.6)
    cx, cy = -3.99, SH.G + 20.5
    box('calendar', (cx, cy, 1.62), (0.02, 0.56, 0.7), paper)
    box('calendar_top', (cx + 0.003, cy, 1.88), (0.02, 0.56, 0.14), redp)
    text('calendar_month', 'MAY', (cx + 0.016, cy, 1.72), 0.15, ink, kind='paper', rot=(math.pi / 2, 0, math.pi / 2))
    for i in range(5):
        for j in range(4):
            box(f'cal_day_{i}_{j}', (cx + 0.012, cy - 0.2 + i * 0.1, 1.56 - j * 0.08), (0.004, 0.06, 0.05),
                mat_plain('cal_day', '#D9D2C4', 0.7))
    box('thermo', (cx, cy + 0.55, 1.62), (0.02, 0.1, 0.62), mat_plain('thermo_wood', '#E8E0D0', 0.6), bevel=0.01)
    cyl('thermo_tube', (cx + 0.015, cy + 0.55, 1.65), 0.012, 0.48, mat_plain('glass', '#E8F0F4', 0.1))
    cyl('thermo_red', (cx + 0.02, cy + 0.55, 1.55), 0.008, 0.28, mat_plain('thermo_red', '#D8241C', 0.3))
    sphere('thermo_bulb', (cx + 0.02, cy + 0.55, 1.38), 0.025, mat_plain('thermo_red', '#D8241C', 0.3))
    # in the close-ups: a coin pushed into the May gap, a sheet of paper pinched in the July one
    gy = SH.gap_y(6) + SH.GAP / 2 - SH.GAP_STATE.get(state, SH.GAP) / 2
    if state == 'may':
        brass = mat_plain('coin_gold', '#E2B04E', 0.32, metal=0.85)
        lean = (-(math.pi / 2 - 0.6), 0.06, 0)          # face towards the camera (+Y), leaning back to catch the sky
        cyl('coin', (SH.GAP_CX, gy, 0.006), 0.017, 0.0022, brass, 72, rot=lean, bevel=0.0005)
        r = Matrix.Rotation(lean[2], 3, 'Z') @ Matrix.Rotation(lean[1], 3, 'Y') @ Matrix.Rotation(lean[0], 3, 'X')
        n = r @ Vector((0, 0, 1))
        for k, (rr, hh) in enumerate(((0.0158, 0.0006), (0.0068, 0.0005))):      # a raised rim and a boss
            c = Vector((SH.GAP_CX, gy, 0.006)) + n * (0.0011 + hh / 2)
            cyl(f'coin_relief_{k}', tuple(c), rr, hh, mat_plain('coin_gold_dark', '#B8862E', 0.38, metal=0.85), 64, rot=lean,
                r2=rr * (0.92 if k == 0 else 0.8))
    if state == 'july':
        zs = np.linspace(-0.012, 0.082, 12)
        xs = np.linspace(SH.GAP_CX - 0.046, SH.GAP_CX + 0.046, 2)
        XX, ZZ = np.meshgrid(xs, zs)
        uu = np.clip(ZZ, 0, None) / 0.082
        YY = gy - 0.0004 - 0.022 * uu ** 2 - 0.002 * np.sin(XX * 60)      # it bends away above the slit
        grid('paper', XX, YY, ZZ, mat_ruled(), smooth=True)


def rival_road(state=None):
    """The rival's road: one long piece of pale, polished concrete with white curbs, flags and a grand sign. state
    'ribbon' adds the opening ribbon; 'burst' heaves two lengths up into a ramp with broken chunks round it."""
    X = SH.RIVAL_X
    conc = mat_concrete('smooth', '#E4DDD0', ('#D8D0C2', '#F0EAE0'), 0.35, gloss=True)
    paint = mat_plain('paint_white', '#FFFFFF', 0.5)
    BY = SH.BURST_Y                                      # where it bursts
    pieces = [(-1500, BY - 10), (BY + 10, 3000)] if state == 'burst' else [(-1500, 3000)]
    for k, (y0, y1) in enumerate(pieces):
        box(f'rival_road_{k}', (X, (y0 + y1) / 2, -0.15), (SH.ROAD_W, y1 - y0, 0.3), conc, bevel=0.01)
        box(f'rival_line_{k}', (X, (y0 + y1) / 2, 0.002), (0.12, y1 - y0, 0.004), paint)
    if state == 'burst':
        for k, (ya, yb, sgn) in enumerate(((BY - 10, BY, 1), (BY, BY + 10, -1))):
            L = yb - ya
            ang = math.radians(15.0) * sgn
            cy = ya + L / 2
            box(f'rival_ramp_{k}', (X, cy - sgn * 0.15, -0.15 + math.sin(abs(ang)) * L / 2), (SH.ROAD_W, L, 0.3), conc,
                     bevel=0.01, rot=(ang, 0, 0))
            box(f'rival_ramp_line_{k}', (X, cy - sgn * 0.15, 0.002 + math.sin(abs(ang)) * L / 2 + 0.153 * math.cos(ang)),
                (0.12, L, 0.004), paint, rot=(ang, 0, 0))
        rng = np.random.default_rng(5)
        for k in range(70):                 # broken concrete heaped at the feet of the ramp and thrown about
            s = rng.uniform(0.12, 0.7)
            yb = BY + rng.choice((-10.2, 10.2)) + rng.normal(0, 1.3)
            box(f'chunk_{k}', (X + rng.uniform(-3.6, 3.6), yb, s * 0.25 + rng.uniform(0, 0.15)), (s, s * 1.3, s * 0.5),
                conc, bevel=0.01, rot=tuple(rng.uniform(-1, 1, 3)))
        for k in range(14):                 # and a few slabs' worth of rubble on the crest
            s = rng.uniform(0.15, 0.45)
            yb = BY + rng.uniform(-1.5, 1.5)
            box(f'crestchunk_{k}', (X + rng.uniform(-3.2, 3.2), yb, 2.68 - abs(yb - BY) * 0.27 + s * 0.2), (s, s * 1.2, s * 0.5),
                conc, bevel=0.01, rot=tuple(rng.uniform(-1, 1, 3)))
    curb = mat_plain('curb_white', '#F7F4EE', 0.45)
    for side in (-1, 1):
        if state == 'burst':
            for k, (y0, y1) in enumerate(((-1500, BY - 10.5), (BY + 10.5, 3000))):
                box(f'rival_curb_{side}_{k}', (X + side * 3.7, (y0 + y1) / 2, 0.08), (0.3, y1 - y0, 0.3), curb, bevel=0.03)
        else:
            box(f'rival_curb_{side}', (X + side * 3.7, 750, 0.08), (0.3, 4500, 0.3), curb, bevel=0.03)
    red = mat_plain('flag_red', '#D8302A', 0.6)
    pole = mat_plain('pole', '#E8E4DC', 0.3, metal=0.4)
    for k in range(-6, 60):
        y = k * 9.0
        if (state == 'burst' and abs(y - BY) < 12) or state == 'pour':      # no flags up yet while they pour
            continue
        cyl(f'flagpole_{k}', (X - 4.4, y, 1.6), 0.035, 3.2, pole, 12)
        box(f'flag_{k}', (X - 4.4, y + 0.42, 2.85), (0.02, 0.8, 0.5), red if k % 2 else paint)
    # the grand sign at the start of the road
    navy = mat_plain('navy', '#1E2A5A', 0.5)
    gold = mat_plain('gold', '#E8B83A', 0.3, metal=0.8)
    for dx in (-4.6, 4.6):
        cyl(f'arch_post_{dx}', (X + dx, -8.0, 3.2), 0.18, 6.4, navy, 24)
    box('arch_board', (X, -8.0, 6.3), (9.8, 0.25, 1.4), navy, bevel=0.04)
    text('arch_text', 'SMOOTHWAY HIGHWAY CO.', (X, -8.14, 6.3), 0.7, gold)
    if state == 'ribbon':
        for dx in (-3.2, 3.2):
            cyl(f'ribbon_post_{dx}', (X + dx, 62.0, 0.55), 0.05, 1.1, gold, 16)
        box('ribbon', (X, 62.0, 0.95), (6.4, 0.02, 0.16), mat_plain('ribbon', '#D8241C', 0.5))
        sphere('ribbon_bow', (X, 61.98, 0.95), 0.18, mat_plain('ribbon', '#D8241C', 0.5), scale=(1.6, 0.4, 1.0))
        box('opening_sign', (X + 3.2, 62.0, 1.35), (1.6, 0.06, 0.6), mat_plain('sign_white', '#F7F2E6', 0.5), bevel=0.02)
        text('opening_text', 'GRAND OPENING', (X + 3.2, 61.96, 1.35), 0.2, navy)
    # a cement mixer truck parked by the pour
    green = mat_plain('truck_green', '#2F6E4A', 0.35, coat=0.3)
    box('mixer_cab', (X + 1.4, 12.0, 1.2), (2.0, 1.8, 1.6), green, bevel=0.08)
    box('mixer_bed', (X + 1.4, 16.0, 0.75), (2.2, 6.0, 0.4), mat_plain('truck_dark', '#2A2A2C', 0.5), bevel=0.03)
    cyl('mixer_drum', (X + 1.4, 16.6, 2.0), 1.15, 3.6, mat_stripes('drum', '#F2EEE6', '#D8302A', 1.2, 0.4, axis='Z'), 32,
        rot=(math.pi / 2 - 0.25, 0, 0), r2=0.7)
    for k, (dx, dy) in enumerate(((-1.0, 11.5), (1.0, 11.5), (-1.0, 15.0), (1.0, 15.0), (-1.0, 18.0), (1.0, 18.0))):
        cyl(f'mixer_wheel_{k}', (X + 1.4 + dx * 1.1, dy, 0.45), 0.45, 0.35, mat_plain('rubber', '#1A1918', 0.8), 28,
            rot=(0, math.pi / 2, 0))
    box('chute', (X - 0.2, 20.2, 1.2), (0.3, 1.6, 0.12), mat_plain('steel', '#B9BCC2', 0.25, metal=1.0), rot=(0.5, 0, 0.4))
    if state == 'pour':                  # wet concrete pouring off the chute and spreading down the road
        wet = mat_plain('wet_concrete', '#8C877F', 0.12, bump=(6.0, 0.25, 0.02))
        cyl('pour_stream', (X - 0.5, 21.0, 0.42), 0.13, 0.84, wet, 24, rot=(0.12, 0, 0), r2=0.1)
        sphere('pour_puddle', (X - 0.4, 23.2, 0.0), 1.0, wet, 4, scale=(2.6, 3.4, 0.07))
        sphere('pour_heap', (X - 0.5, 21.2, 0.02), 1.0, wet, 4, scale=(0.75, 0.9, 0.22))


def car(name, at, yaw=0.0, color='#B3261E', trim='#F4EFE6', top=False, pitch=0.0, roll=0.0, lift=0.0):
    """A 1930s open tourer: rounded fenders, running boards, a long hood with a chrome grille, round headlamps,
    white-wall tyres, two seats (the seat backs are left out so 2D passengers can sit in it). Faces +Y at yaw 0."""
    paint = mat_plain(f'paint_{color}', color, 0.28, coat=0.6)
    chrome = mat_plain('chrome', '#E6E8EC', 0.08, metal=1.0)
    blackm = mat_plain('car_black', '#18171A', 0.45)
    tyre = mat_plain('tyre', '#141313', 0.75)
    wall = mat_plain('whitewall', '#F2EFE8', 0.5)
    seat = mat_plain('seat', trim, 0.6)
    parts = []
    parts.append(box(f'{name}_body', (0, -0.15, 0.78), (1.62, 3.0, 0.5), paint, bevel=0.12))
    parts.append(box(f'{name}_hood', (0, 1.55, 0.86), (1.12, 1.5, 0.46), paint, bevel=0.14))
    parts.append(box(f'{name}_grille', (0, 2.32, 0.86), (0.78, 0.08, 0.6), chrome, bevel=0.03))
    for k in range(7):                                   # the grille's slats
        parts.append(box(f'{name}_slat_{k}', (-0.3 + k * 0.1, 2.365, 0.86), (0.035, 0.02, 0.52), blackm))
    parts.append(box(f'{name}_floor', (0, -0.15, 0.55), (1.5, 2.8, 0.06), blackm))
    parts.append(box(f'{name}_seat_bottom', (0, -0.55, 0.72), (1.3, 0.6, 0.12), seat, bevel=0.04))
    parts.append(box(f'{name}_seat_bottom2', (0, 0.45, 0.72), (1.3, 0.55, 0.12), seat, bevel=0.04))
    # a low windscreen, so the 2D passengers' heads clear its frame
    parts.append(box(f'{name}_windscreen', (0, 0.84, 1.2), (1.4, 0.02, 0.34), mat_glass(), bevel=0.005,
                     rot=(-0.25, 0, 0)))
    parts.append(box(f'{name}_wsframe', (0, 0.80, 1.38), (1.46, 0.06, 0.045), chrome, rot=(-0.25, 0, 0)))
    for sx in (-1, 1):
        for sy, wy in ((1, 1.55), (-1, -1.45)):
            parts.append(sphere(f'{name}_fender_{sx}_{sy}', (sx * 0.8, wy, 0.74), 1.0, paint, 3, scale=(0.3, 0.62, 0.36)))
            t = cyl(f'{name}_tyre_{sx}_{sy}', (sx * 0.8, wy, 0.42), 0.42, 0.26, tyre, 32, rot=(0, math.pi / 2, 0), bevel=0.05)
            parts.append(t)
            parts.append(cyl(f'{name}_wall_{sx}_{sy}', (sx * 0.935, wy, 0.42), 0.3, 0.012, wall, 32, rot=(0, math.pi / 2, 0)))
            parts.append(cyl(f'{name}_hub_{sx}_{sy}', (sx * 0.94, wy, 0.42), 0.15, 0.03, chrome, 24, rot=(0, math.pi / 2, 0)))
        parts.append(box(f'{name}_board_{sx}', (sx * 0.9, 0.05, 0.36), (0.24, 2.3, 0.04), blackm))
        parts.append(sphere(f'{name}_lamp_{sx}', (sx * 0.5, 2.25, 1.18), 0.13, chrome, 3, scale=(1, 0.8, 1)))
        parts.append(sphere(f'{name}_lens_{sx}', (sx * 0.5, 2.34, 1.18), 0.1, mat_plain('lens', '#FFF6D8', 0.1,
                     emit=('#FFF2C8', 0.4)), 3, scale=(1, 0.4, 1)))
    parts.append(box(f'{name}_bumper_f', (0, 2.55, 0.42), (1.9, 0.1, 0.12), chrome, bevel=0.04))
    parts.append(box(f'{name}_bumper_r', (0, -1.95, 0.42), (1.8, 0.1, 0.12), chrome, bevel=0.04))
    parts.append(cyl(f'{name}_spare', (0, -1.75, 0.95), 0.4, 0.22, tyre, 32, rot=(math.pi / 2, 0, 0), bevel=0.04))
    root = link(bpy.data.objects.new(name, None))
    for p in parts:
        p.parent = root
    root.location = (at[0], at[1], at[2] + lift if len(at) > 2 else lift)
    root.rotation_euler = (pitch, roll, yaw)
    return root


LIGHTS = dict(road='day', canyon='day', rival='sun', town='day', office='office')


def build_canyon(state=None):
    reset()
    canyon()
    peb = _rocks()
    his_road(peb, state)
    site_props(state)
    rival_road(state)
    car('car_thump', SH.CAR_THUMP, color='#2B5A9E', trim='#E8DCC8')
    car('car_smooth', SH.CAR_SMOOTH, color='#7A1E2A', trim='#EFE2C8')
    car('car_fly', SH.CAR_FLY[:3], color='#C23A26', trim='#F2E6CC', pitch=math.radians(SH.CAR_FLY[3]))


# --------------------------------------------------------------------------- the town
def build_town(state=None):
    reset()
    TX, TY = SH.TOWN
    ground = mat_ground('desert', ('#C27E4E', '#D69A62', '#E2B07A'), 0.05)
    grid('desert', *np.meshgrid(np.linspace(TX - 600, TX + 600, 2), np.linspace(TY - 400, TY + 900, 2)), np.full((2, 2), -0.02),
         ground)
    street = mat_ground('street', ('#A87452', '#B98660', '#C89870'), 0.6)
    grid('street', *np.meshgrid(np.linspace(TX - 5, TX + 5, 2), np.linspace(TY - 60, TY + 120, 2)), np.full((2, 2), 0.0), street)
    walk = mat_wood('boardwalk', '#9C6A42', '#6A4428', 6.0)
    fronts = [('#C2563A', 'GENERAL STORE'), ('#3E6E8E', 'HOTEL'), ('#E2B04A', 'DINER'), ('#7A4E8E', 'BANK'),
              ('#4E8A5A', 'SALOON'), ('#C8783A', 'POST OFFICE')]
    ink = mat_plain('town_ink', '#1C1614', 0.6)
    cream = mat_plain('cream', '#F4E6C8', 0.6)
    glass = mat_plain('window', '#2E3E4E', 0.15)
    rng = np.random.default_rng(9)
    for side in (-1, 1):
        box(f'walk_{side}', (TX + side * 6.2, TY + 30, 0.15), (2.4, 170, 0.3), walk, bevel=0.01)
        for k in range(8):
            col, name = fronts[(k + (side > 0) * 3) % len(fronts)]
            y = TY - 30 + k * 17.0
            h = rng.uniform(6.5, 9.5)
            body = mat_plain(f'front_{col}', col, 0.75, bump=(3.0, 0.15, 0.02))
            box(f'bld_{side}_{k}', (TX + side * 12.5, y, h / 2), (10, 15.4, h), body, bevel=0.05)
            box(f'trim_{side}_{k}', (TX + side * 7.45, y, h - 0.35), (0.2, 15.6, 0.5), cream, bevel=0.02)
            box(f'awn_{side}_{k}', (TX + side * 6.4, y, 3.1), (2.2, 15.0, 0.12), mat_stripes(f'awning_{k % 3}', ['#E8DCC4', '#F2EEE6', '#E8DCC4'][k % 3],
                ['#C8302A', '#2E5E8E', '#3E7A4A'][k % 3], 1.5, 0.6, axis='Y'), rot=(0, side * 0.22, 0))
            for j in range(3):
                box(f'win_{side}_{k}_{j}', (TX + side * 7.47, y - 5 + j * 5, 1.6), (0.05, 2.6, 1.8), glass)
                box(f'win2_{side}_{k}_{j}', (TX + side * 7.47, y - 5 + j * 5, h - 2.2), (0.05, 1.8, 1.5), glass)
            box(f'signb_{side}_{k}', (TX + side * 7.5, y, h - 1.2), (0.08, 8.0, 1.1), cream, bevel=0.03)
            text(f'signt_{side}_{k}', name, (TX + side * 7.56, y, h - 1.2), 0.75, ink,
                 rot=(math.pi / 2, 0, -side * math.pi / 2))
            for j in range(4):
                cyl(f'postw_{side}_{k}_{j}', (TX + side * 5.2, y - 7 + j * 4.6, 1.6), 0.08, 3.2, mat_wood('postwood'), 12)
    # the banner across the street
    canvas = mat_plain('banner', '#F7EEDA', 0.7)
    red = mat_plain('banner_red', '#C8302A', 0.6)
    box('banner', (TX, TY + 10, 6.8), (9.0, 0.06, 2.0), canvas, bevel=0.03)
    box('banner_band_t', (TX, TY + 10.0, 7.7), (9.0, 0.07, 0.18), red)
    box('banner_band_b', (TX, TY + 10.0, 5.9), (9.0, 0.07, 0.18), red)
    text('banner_t1', 'FIRST ROAD IN', (TX, TY + 9.96, 7.15), 0.62, red)
    text('banner_t2', 'GETS EVERY CAR!', (TX, TY + 9.96, 6.4), 0.62, ink)
    for dx in (-4.6, 4.6):
        box(f'banner_rope_{dx}', (TX + dx, TY + 10, 7.0), (0.04, 0.04, 2.4), mat_plain('rope', '#8A7A60', 0.8))
    # bunting
    for k in range(18):
        cyl(f'bunt_{k}', (TX - 5 + k * 0.6, TY + 26, 6.2 - 0.25 * math.sin(k / 17 * math.pi)), 0.2, 0.02,
            mat_plain(f'bunt_{k % 3}', ['#D8302A', '#F2EEE6', '#2E5E8E'][k % 3], 0.6), 3, rot=(math.pi / 2, 0, 0))
    # a newspaper stand and a gas pump
    stand = mat_plain('stand_green', '#2F6E4A', 0.5)
    box('news_stand', (TX + 4.6, TY + 3.0, 0.7), (0.9, 1.6, 1.4), stand, bevel=0.03)
    for k in range(5):
        box(f'paper_{k}', (TX + 4.12, TY + 2.4 + k * 0.3, 1.1), (0.02, 0.26, 0.36), mat_plain('newsprint', '#ECE6D8', 0.8),
            rot=(0, 0.2, 0))
    box('pump', (TX - 4.8, TY - 6, 1.1), (0.6, 0.6, 2.2), mat_plain('pump_red', '#C8302A', 0.35, coat=0.4), bevel=0.06)
    sphere('pump_globe', (TX - 4.8, TY - 6, 2.45), 0.3, mat_plain('pump_globe', '#F7F2E6', 0.2, emit=('#FFF2D8', 0.3)))
    # mesas on the horizon
    rock = mat_rock('rock_far', band=7.0)
    for k, (cx, cy, w_, h_) in enumerate(((-200, 500, 160, 90), (150, 650, 220, 120), (420, 420, 140, 70), (-420, 300, 120, 60))):
        xs = np.linspace(cx - w_, cx + w_, 60)
        zs = np.linspace(-5, h_, 24)
        XX, ZZ = np.meshgrid(xs, zs)
        YY = TY + cy + 15 * fbm(XX * 0.02, ZZ * 0.03, 4, 40 + k) - np.clip(ZZ - h_ * 0.85, 0, None) * 4.0
        grid(f'tmesa_{k}', XX, YY, ZZ, rock)
    if state == 'fork':
        post = mat_wood('signpost', '#8A5A36', '#5E3A22', 3.0)
        cyl('fork_post', (TX + 1.0, TY + 52.0, 1.6), 0.09, 3.2, post, 16)
        for k, (txt, ang, z, col) in enumerate((('SMOOTH HIGHWAY', 0.3, 2.6, '#F7F2E6'), ('THUMP-THUMP ROAD', -0.4, 2.0, '#E2C080'))):
            ob = box(f'fork_board_{k}', (TX + 1.0 + math.cos(ang) * 0.9, TY + 52.0 + math.sin(ang) * 0.9, z), (1.9, 0.06, 0.38),
                     mat_plain(f'board_{k}', col, 0.6), bevel=0.02, rot=(0, 0, ang))
            text(f'fork_text_{k}', txt, (TX + 1.0 + math.cos(ang) * 0.9 + math.sin(ang) * 0.035,   # on the face to town
                 TY + 52.0 + math.sin(ang) * 0.9 - math.cos(ang) * 0.035, z), 0.17, ink, rot=(math.pi / 2, 0, ang))
        for k, ang in enumerate((0.3, -0.4)):
            ob = grid(f'fork_road_{k}', *np.meshgrid(np.linspace(-3, 3, 2), np.linspace(0, 300, 2)), np.full((2, 2), 0.01),
                      street)
            ob.location = (TX + 1.0, TY + 56.0, 0.0)
            ob.rotation_euler = (0, 0, -ang * 0.6)


# --------------------------------------------------------------------------- the office
def build_office(state=None):
    reset()
    panel = mat_wood('panel', '#7A4A2C', '#5A3420', 1.2)
    floor = mat_wood('floor', '#8A5A36', '#5E3A22', 4.0)
    plaster = mat_plain('plaster', '#E8D8B8', 0.85, haze=False, bump=(4.0, 0.1, 0.02))
    box('floor', (0, 2, -0.05), (8, 8, 0.1), floor)
    box('wall_back', (0, 2.0, 1.6), (8, 0.15, 3.2), plaster)
    box('wainscot', (0, 1.9, 0.6), (8, 0.06, 1.2), panel, bevel=0.01)
    for sx in (-1, 1):
        box(f'wall_side_{sx}', (sx * 3.2, 0, 1.6), (0.15, 6, 3.2), plaster)
    # the window behind the desk, with the canyon out there (a bright painted backdrop)
    box('window_hole_frame', (0.0, 1.94, 1.9), (1.8, 0.1, 1.3), mat_wood('frame', '#5A3420', '#3E2416', 2.0), bevel=0.02)
    sky = mat_plain('backdrop_sky', '#9CC8F0', 0.9, haze=False, emit=('#BFDDF8', 2.2))
    box('backdrop', (0, 4.0, 2.0), (6, 0.05, 4), sky)
    rockb = mat_plain('backdrop_rock', '#D06A3A', 0.9, haze=False, emit=('#E07A44', 1.0))
    for k, (x, w_, h_) in enumerate(((-1.6, 1.8, 1.1), (0.4, 1.3, 1.5), (1.8, 1.5, 0.9))):
        box(f'backdrop_mesa_{k}', (x, 3.9, 0.9 + h_ / 2), (w_, 0.05, h_), rockb)
    glassw = mat_plain('window_glass', '#DDEEF8', 0.02)
    box('window_glass', (0, 1.98, 1.9), (1.6, 0.01, 1.1), glassw)
    box('window_bar', (0, 1.96, 1.9), (0.05, 0.04, 1.1), mat_wood('frame'))
    # the desk and the big red button
    desk = mat_wood('desk', '#6A3E22', '#4A2A16', 2.0)
    box('desk_top', (0, 0.55, 0.78), (1.9, 0.9, 0.07), desk, bevel=0.015)
    for sx in (-1, 1):
        box(f'desk_ped_{sx}', (sx * 0.7, 0.55, 0.38), (0.45, 0.85, 0.74), desk, bevel=0.01)
    green = mat_plain('blotter', '#2F5A3E', 0.7)
    box('blotter', (-0.1, 0.5, 0.82), (0.8, 0.5, 0.01), green)
    metal = mat_plain('button_box', '#2A2A2E', 0.35, metal=0.5)
    box('button_box', (0.0, 0.32, 0.86), (0.36, 0.3, 0.1), metal, bevel=0.02)
    redb = mat_plain('button_red', '#E01E14', 0.15, coat=0.8, emit=('#FF2A1A', 0.15))
    sphere('button', (0.0, 0.32, 0.92), 0.11, redb, 4, scale=(1, 1, 0.55))
    plate = mat_plain('brass', '#D8B04A', 0.25, metal=1.0)
    box('button_label', (0.0, 0.166, 0.88), (0.24, 0.01, 0.06), plate)
    text('button_text', 'FIRE', (0.0, 0.16, 0.88), 0.05, mat_plain('ink_dark', '#1C1614', 0.6, haze=False))
    box('lamp_base', (0.7, 0.75, 0.83), (0.18, 0.18, 0.04), plate, bevel=0.01)
    cyl('lamp_stem', (0.7, 0.75, 1.0), 0.015, 0.34, plate, 12)
    cyl('lamp_shade', (0.7, 0.68, 1.17), 0.12, 0.14, mat_plain('lamp_green', '#2E6A46', 0.3), 24, rot=(1.2, 0, 0), r2=0.06)
    for k in range(6):
        box(f'paperpile_{k}', (-0.62, 0.65, 0.825 + k * 0.012), (0.3, 0.38, 0.01), mat_plain('paper_w', '#F2EDE0', 0.8),
            rot=(0, 0, 0.1 * math.sin(k)))
    # a framed map of the highway and a picture
    box('map_frame', (-1.6, 1.9, 1.95), (1.2, 0.04, 0.8), mat_wood('frame'), bevel=0.01)
    box('map', (-1.6, 1.875, 1.95), (1.05, 0.01, 0.66), mat_plain('map_paper', '#E8D8A8', 0.8, haze=False))
    box('map_road', (-1.6, 1.865, 1.95), (0.9, 0.005, 0.04), mat_plain('map_red', '#C8302A', 0.6, haze=False), rot=(0, 0.4, 0))
    box('frame2', (1.6, 1.9, 1.95), (0.7, 0.04, 0.9), mat_wood('frame'), bevel=0.01)
    box('pic2', (1.6, 1.875, 1.95), (0.58, 0.01, 0.76), mat_plain('pic_sepia', '#B89868', 0.8, haze=False))
    # light: the window, a warm ceiling lamp
    al = bpy.data.lights.new('area', 'AREA')
    al.energy, al.size, al.color = 260.0, 1.8, lin('#FFE6C4')[:3]
    ob = link(bpy.data.objects.new('area', al))
    ob.location = (0.3, -0.6, 2.9)
    ob.rotation_euler = (0.25, 0, 0)
    wl = bpy.data.lights.new('window_light', 'AREA')
    wl.energy, wl.size, wl.color = 180.0, 1.5, lin('#DDEEFF')[:3]
    ob = link(bpy.data.objects.new('window_light', wl))
    ob.location = (0.0, 1.85, 1.9)
    ob.rotation_euler = (math.radians(-90), 0, 0)


BUILDERS = dict(road=build_canyon, canyon=build_canyon, rival=build_canyon, town=build_town, office=build_office)


def set_key(p):
    s = p['set']
    world = 'canyon' if s in ('road', 'canyon', 'rival') else s
    return world, p.get('state')


def apply_visibility(p):
    """Each plate shows the set without the objects it hides; layers are rendered with only their objects."""
    hide = tuple(p.get('hide', ()))
    for ob in bpy.data.objects:
        if ob.type in ('CAMERA', 'LIGHT') or ob.name.startswith('pebble_'):
            continue
        root = ob
        while root.parent is not None:
            root = root.parent
        ob.hide_render = any(root.name.startswith(h) or ob.name.startswith(h) for h in hide) or root.name.startswith('car_')


def render_plate(key, p, force=False):
    os.makedirs(OUT, exist_ok=True)
    sc = bpy.context.scene
    sky_and_sun(p.get('light', LIGHTS[p['set']]))
    camera(p['cam'], p.get('dof'), SCALE)
    path = os.path.join(OUT, key + '.png')
    if force or not os.path.exists(path):
        apply_visibility(p)
        sc.render.film_transparent = False
        sc.render.image_settings.color_mode = 'RGB'
        sc.render.filepath = path
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        print(f'plate {key}: {time.time() - t0:.0f} s', flush=True)
    for name, keep in (p.get('layers') or {}).items():
        lp = os.path.join(OUT, f'{key}__{name}.png')
        if os.path.exists(lp) and not force:
            continue
        catch = tuple((p.get('catch') or {}).get(name, ()))
        gone = tuple(p.get('hide', ()))
        for ob in bpy.data.objects:
            if ob.type in ('CAMERA', 'LIGHT') or ob.name.startswith('pebble_'):
                continue
            root = ob
            while root.parent is not None:
                root = root.parent
            kept = any(root.name.startswith(k) or ob.name.startswith(k) for k in keep)
            caught = not kept and any(ob.name.startswith(k) for k in catch)
            # the rest of the set stays in the light (it shades, shadows and is reflected in the layer) but out of the
            # picture; what the plate hides for good (the other cars) goes altogether
            ob.hide_render = not (kept or caught) and (any(root.name.startswith(h) or ob.name.startswith(h) for h in gone)
                                                      or root.name.startswith('car_'))
            ob.visible_camera = kept or caught
            ob.is_shadow_catcher = caught
        sc.render.film_transparent = True
        sc.cycles.film_transparent_glass = True
        sc.render.image_settings.color_mode = 'RGBA'
        sc.render.filepath = lp
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        for ob in bpy.data.objects:
            ob.is_shadow_catcher = False
            ob.visible_camera = True
        print(f'layer {key}/{name}: {time.time() - t0:.0f} s', flush=True)


def main():
    want = sys.argv[1].split(',') if len(sys.argv) > 1 and sys.argv[1] else None
    force = want is not None
    keys = [k for k in SH.PLATES if want is None or k in want]
    groups = {}
    for k in keys:
        groups.setdefault(set_key(SH.PLATES[k]), []).append(k)
    for (world, state), ks in groups.items():
        if not force and all(os.path.exists(os.path.join(OUT, k + '.png')) and
                             all(os.path.exists(os.path.join(OUT, f'{k}__{n}.png')) for n in (SH.PLATES[k].get('layers') or {}))
                             for k in ks):
            continue
        t0 = time.time()
        BUILDERS[world](state)
        print(f'built {world}/{state} in {time.time() - t0:.0f} s', flush=True)
        for k in ks:
            render_plate(k, SH.PLATES[k], force)


if __name__ == '__main__':
    main()
