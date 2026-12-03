"""library: Kenji's library at night, built from code for Blender 5.3 (bpy as a Python module) and rendered with Cycles
on the CPU. Floor-to-ceiling bookshelves, a stone fireplace with a log fire under a mantel of candles, a tall window
with the moon, a wingback armchair under a floor lamp, a side table, a rug and a beamed ceiling. A few things on the
shelves and the mantel come from the channel's stories: an hourglass, a straw beehive (Castle Bees), a pearl vase
(The Pearl Vase), a little red car (The Thump-Thump Road) and a castle at dusk in the painting.

  python library.py                    renders every plate in layout.CAMS that isn't in out/plates yet
  python library.py banner --force     just that plate, again
  PLATE_SCALE=0.3 PLATE_SAMPLES=12     a quick draft (~1 min a plate on 2 cores)

The textures (rug, painting, the night outside, the wallpaper) are drawn with numpy into out/tex first.
"""
import math
import os
import sys
import time

import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import layout as LY  # noqa: E402

OUT = os.path.join(os.environ.get('KENJI_OUT', os.path.join(HERE, 'out')), 'plates')
TEX = os.path.join(os.environ.get('KENJI_OUT', os.path.join(HERE, 'out')), 'tex')

# --------------------------------------------------------------------------- settings
SAMPLES = int(os.environ.get("PLATE_SAMPLES", 128))
SCALE = float(os.environ.get('PLATE_SCALE', 1.0))
SEED = 7
BOOKS = ['#6E1E22', '#7E2A1E', '#2E4A36', '#22384E', '#4A2E1E', '#8A6A2E', '#1E2A2E', '#5A1E34', '#3E5A4A',
         '#B08A4E', '#2A2A30', '#6A4A2A', '#9A3A26', '#38425E', '#D8C8A0', '#4E6A3A', '#A8763A']
GOLD = '#D9A94E'
WOOD = dict(base='#5C3520', dark='#33190E')          # walnut: shelves, mantel, beams, furniture
FLOOR = dict(a='#6A3E22', b='#8A5530', gap='#24140C')
WALL = '#2A4438'                                    # deep green wallpaper
STONE = ('#8E8374', '#A99D8A', '#776C60')
LEATHER = '#6E2A1C'
VELVET = '#5A0F1C'
FIRE = dict(power=90.0, front=180.0, col=(1.0, 0.48, 0.16))   # lights among the logs and just out of the opening (W)
FLAME = 3.2                                         # the flames' emission (brighter turns them white under AgX)
PICTURE = dict(power=22.0, col=(1.0, 0.74, 0.46), angle=70.0)   # the brass picture lights over each bay
LAMP = dict(power=140.0, col=(1.0, 0.72, 0.42))
CANDLE = dict(power=6.0, col=(1.0, 0.62, 0.3))
MOON = dict(strength=2.2, col=(0.58, 0.7, 1.0), dir=(-0.28, -1.0, -0.62))   # the moonlight's direction of travel
FILL = dict(power=600.0, col=(1.0, 0.82, 0.66))    # a big soft light behind the camera, so the front isn't black
WORLD = ((0.012, 0.016, 0.03), 1.0)
EXPOSURE = 0.25
WIN = (LY.WIN_X - 0.72, LY.WIN_X + 0.72, 1.0, 3.12)   # the window opening: left, right, bottom, top


def lin(h, a=1.0):
    h = h.lstrip('#')
    return tuple((int(h[i:i + 2], 16) / 255.0) ** 2.2 for i in (0, 2, 4)) + (a,)


def link(ob):
    bpy.context.scene.collection.objects.link(ob)
    return ob


# --------------------------------------------------------------------------- meshes
def mesh_obj(name, verts, faces, mat=None, smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, v)) for v in verts], [], [tuple(int(i) for i in f) for f in faces])
    me.update()
    if smooth:
        me.shade_smooth()
    ob = link(bpy.data.objects.new(name, me))
    if mat is not None:
        ob.data.materials.append(mat)
    return ob


def box(name, c, s, mat, bevel=0.0, rot=(0, 0, 0), seg=2):
    x, y, z = s[0] / 2, s[1] / 2, s[2] / 2
    v = [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z), (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    ob = mesh_obj(name, v, f, mat)
    ob.location = c
    ob.rotation_euler = rot
    if bevel > 0:
        m = ob.modifiers.new('bevel', 'BEVEL')
        m.width, m.segments, m.limit_method = bevel, seg, 'NONE'
        if seg > 2:
            ob.data.shade_smooth()
            try:
                m.harden_normals = True
            except AttributeError:
                pass
    return ob


def cyl(name, c, r, h, mat, n=32, rot=(0, 0, 0), r2=None, bevel=0.0, caps=True):
    r2 = r if r2 is None else r2
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    v = ([(r * math.cos(t), r * math.sin(t), -h / 2) for t in a] +
         [(r2 * math.cos(t), r2 * math.sin(t), h / 2) for t in a])
    f = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    if caps:
        f = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))] + f
    ob = mesh_obj(name, v, f, mat, smooth=True)
    ob.location, ob.rotation_euler = c, rot
    if caps:
        ob.data.polygons[0].use_smooth = False
        ob.data.polygons[1].use_smooth = False
    if bevel > 0:
        m = ob.modifiers.new('bevel', 'BEVEL')
        m.width, m.segments, m.limit_method = bevel, 2, 'ANGLE'
    return ob


def lathe(name, prof, c, mat, n=40, rot=(0, 0, 0)):
    """Revolves [(r, z), ...] (bottom to top) about Z."""
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    v = [(r * math.cos(t), r * math.sin(t), z) for r, z in prof for t in a]
    f = []
    for i in range(len(prof) - 1):
        for j in range(n):
            f.append((i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j))
    ob = mesh_obj(name, v, f, mat, smooth=True)
    ob.location, ob.rotation_euler = c, rot
    return ob


def sphere(name, c, r, mat, sub=3, scale=(1, 1, 1)):
    import bmesh
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bm.loops.layers.uv.new('UVMap')
    bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=r, calc_uvs=True)
    bm.to_mesh(me)
    bm.free()
    me.shade_smooth()
    ob = link(bpy.data.objects.new(name, me))
    ob.location, ob.scale = c, scale
    if mat is not None:
        ob.data.materials.append(mat)
    return ob


def torus(name, c, R, r, mat, rot=(0, 0, 0), n=40, m=12):
    v, f = [], []
    for i in range(n):
        a = 2 * math.pi * i / n
        for j in range(m):
            b = 2 * math.pi * j / m
            v.append(((R + r * math.cos(b)) * math.cos(a), (R + r * math.cos(b)) * math.sin(a), r * math.sin(b)))
    for i in range(n):
        for j in range(m):
            f.append((i * m + j, ((i + 1) % n) * m + j, ((i + 1) % n) * m + (j + 1) % m, i * m + (j + 1) % m))
    ob = mesh_obj(name, v, f, mat, smooth=True)
    ob.location, ob.rotation_euler = c, rot
    return ob


def plane(name, c, w, h, mat, rot=(math.pi / 2, 0, 0), uv=True):
    """A w x h rectangle, by default standing up and facing -Y (towards the camera)."""
    ob = mesh_obj(name, [(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)],
                  [(0, 1, 2, 3)], mat)
    if uv:
        ul = ob.data.uv_layers.new(name='UVMap')
        ul.data.foreach_set('uv', [0, 0, 1, 0, 1, 1, 0, 1])
    ob.location, ob.rotation_euler = c, rot
    return ob


# --------------------------------------------------------------------------- materials
MATS = {}


def new_mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    return m, nt, nt.nodes['Principled BSDF']


def _node(nt, kind, **inputs):
    n = nt.nodes.new(kind)
    for k, v in inputs.items():
        n.inputs[k].default_value = v
    return n


def _math(nt, op, a, b=None, clamp=False):
    n = nt.nodes.new('ShaderNodeMath')
    n.operation = op
    n.use_clamp = clamp
    for i, x in enumerate((a, b)):
        if x is None:
            continue
        if isinstance(x, (int, float)):
            n.inputs[i].default_value = x
        else:
            nt.links.new(x, n.inputs[i])
    return n.outputs[0]


def _mix(nt, fac, a, b):
    n = nt.nodes.new('ShaderNodeMix')
    n.data_type = 'RGBA'
    for sock, x in (('A', a), ('B', b)):
        if isinstance(x, tuple):
            n.inputs[sock].default_value = x
        else:
            nt.links.new(x, n.inputs[sock])
    if isinstance(fac, (int, float)):
        n.inputs['Factor'].default_value = fac
    else:
        nt.links.new(fac, n.inputs['Factor'])
    return n.outputs['Result']


def _ramp(nt, cols, pos=None):
    r = nt.nodes.new('ShaderNodeValToRGB')
    pos = pos or np.linspace(0, 1, len(cols))
    els = r.color_ramp.elements
    while len(els) < len(cols):
        els.new(0.5)
    for e, c, p in zip(els, cols, pos):
        e.position, e.color = p, lin(c) if isinstance(c, str) else c
    return r


def _bump(nt, bsdf, height, strength, dist=0.01):
    b = nt.nodes.new('ShaderNodeBump')
    b.inputs['Strength'].default_value = strength
    b.inputs['Distance'].default_value = dist
    nt.links.new(height, b.inputs['Height'])
    nt.links.new(b.outputs['Normal'], bsdf.inputs['Normal'])


def mat_plain(name, col, rough=0.6, metal=0.0, coat=0.0, sheen=0.0, emit=None, spec=0.5):
    if name in MATS:
        return MATS[name]
    m, nt, b = new_mat(name)
    b.inputs['Base Color'].default_value = lin(col)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = coat
    b.inputs['Sheen Weight'].default_value = sheen
    b.inputs['Specular IOR Level'].default_value = spec
    if emit:
        b.inputs['Emission Color'].default_value = lin(emit[0])
        b.inputs['Emission Strength'].default_value = emit[1]
    MATS[name] = m
    return m


def mat_wood(name='wood', base=WOOD['base'], dark=WOOD['dark'], scale=3.0, rough=0.42, coat=0.25):
    """Varnished wood: wave-texture grain with noise, a light clear coat (the fire glints in it)."""
    if name in MATS:
        return MATS[name]
    m, nt, b = new_mat(name)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    w = _node(nt, 'ShaderNodeTexWave', Scale=scale, Distortion=7.0, Detail=4.0)
    w.wave_type = 'BANDS'
    w.bands_direction = 'Z'
    nt.links.new(tc.outputs['Object'], w.inputs['Vector'])
    nz = _node(nt, 'ShaderNodeTexNoise', Scale=40.0, Detail=6.0)
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    r = _ramp(nt, [dark, base, dark, base], [0.0, 0.45, 0.7, 1.0])
    mixf = _math(nt, 'ADD', _math(nt, 'MULTIPLY', w.outputs['Fac'], 0.8), _math(nt, 'MULTIPLY', nz.outputs['Fac'], 0.2))
    nt.links.new(mixf, r.inputs['Fac'])
    nt.links.new(r.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough
    b.inputs['Coat Weight'].default_value = coat
    b.inputs['Coat Roughness'].default_value = 0.15
    _bump(nt, b, nz.outputs['Fac'], 0.08, 0.004)
    MATS[name] = m
    return m


def mat_floor(name='floor'):
    """Long walnut planks running away from the camera, glossy enough to catch the fire."""
    if name in MATS:
        return MATS[name]
    m, nt, b = new_mat(name)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Object'], sep.inputs[0])
    comb = nt.nodes.new('ShaderNodeCombineXYZ')
    nt.links.new(sep.outputs['Y'], comb.inputs['X'])          # planks run along Y
    nt.links.new(sep.outputs['X'], comb.inputs['Y'])
    br = _node(nt, 'ShaderNodeTexBrick', Scale=1.0, **{'Mortar Size': 0.004, 'Mortar Smooth': 0.2, 'Bias': 0.0,
                                                        'Brick Width': 2.1, 'Row Height': 0.19})
    br.offset, br.offset_frequency, br.squash, br.squash_frequency = 0.37, 1, 1.0, 1
    br.inputs['Color1'].default_value = lin(FLOOR['a'])
    br.inputs['Color2'].default_value = lin(FLOOR['b'])
    br.inputs['Mortar'].default_value = lin(FLOOR['gap'])
    nt.links.new(comb.outputs[0], br.inputs['Vector'])
    w = _node(nt, 'ShaderNodeTexWave', Scale=1.6, Distortion=9.0, Detail=5.0)
    w.bands_direction = 'X'
    sc = nt.nodes.new('ShaderNodeMapping')
    sc.inputs['Scale'].default_value = (0.25, 4.0, 1.0)
    nt.links.new(comb.outputs[0], sc.inputs['Vector'])
    nt.links.new(sc.outputs[0], w.inputs['Vector'])
    grain = _ramp(nt, ['#5A5A5A', '#FFFFFF'])
    nt.links.new(w.outputs['Fac'], grain.inputs['Fac'])
    mul = nt.nodes.new('ShaderNodeMix')
    mul.data_type, mul.blend_type = 'RGBA', 'MULTIPLY'
    mul.inputs['Factor'].default_value = 0.55
    nt.links.new(br.outputs['Color'], mul.inputs['A'])
    nt.links.new(grain.outputs['Color'], mul.inputs['B'])
    nt.links.new(mul.outputs['Result'], b.inputs['Base Color'])
    rough = _math(nt, 'ADD', 0.26, _math(nt, 'MULTIPLY', br.outputs['Factor'], 0.5))
    nt.links.new(rough, b.inputs['Roughness'])
    b.inputs['Coat Weight'].default_value = 0.35
    b.inputs['Coat Roughness'].default_value = 0.12
    _bump(nt, b, _math(nt, 'SUBTRACT', 1.0, br.outputs['Factor']), 0.4, 0.004)
    MATS[name] = m
    return m


def mat_image(name, path, rough=0.8, emit=0.0, sheen=0.0, bump=0.0, extension='REPEAT', mapping=None):
    if name in MATS:
        return MATS[name]
    m, nt, b = new_mat(name)
    im = nt.nodes.new('ShaderNodeTexImage')
    im.image = bpy.data.images.load(path, check_existing=True)
    im.extension = extension
    im.interpolation = 'Cubic'
    if mapping is not None:
        tc = nt.nodes.new('ShaderNodeTexCoord')
        mp = nt.nodes.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = mapping
        nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
        nt.links.new(mp.outputs[0], im.inputs['Vector'])
        im.projection, im.projection_blend = 'BOX', 0.15
    if emit > 0:
        # a picture that is its own light (the night outside): emission only
        out = nt.nodes['Material Output']
        em = nt.nodes.new('ShaderNodeEmission')
        em.inputs['Strength'].default_value = emit
        nt.links.new(im.outputs['Color'], em.inputs['Color'])
        nt.links.new(em.outputs[0], out.inputs['Surface'])
    else:
        nt.links.new(im.outputs['Color'], b.inputs['Base Color'])
        b.inputs['Roughness'].default_value = rough
        b.inputs['Sheen Weight'].default_value = sheen
        if bump > 0:
            bw = nt.nodes.new('ShaderNodeRGBToBW')
            nt.links.new(im.outputs['Color'], bw.inputs[0])
            _bump(nt, b, bw.outputs[0], bump, 0.003)
    MATS[name] = m
    return m


def mat_stone(name='stone'):
    if name in MATS:
        return MATS[name]
    m, nt, b = new_mat(name)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Object'], sep.inputs[0])
    comb = nt.nodes.new('ShaderNodeCombineXYZ')          # stones on the front (x, z) and sides (y, z)
    nt.links.new(_math(nt, 'ADD', sep.outputs['X'], sep.outputs['Y']), comb.inputs['X'])
    nt.links.new(sep.outputs['Z'], comb.inputs['Y'])
    br = _node(nt, 'ShaderNodeTexBrick', Scale=1.0, **{'Mortar Size': 0.012, 'Mortar Smooth': 0.6, 'Bias': 0.0,
                                                        'Brick Width': 0.42, 'Row Height': 0.2})
    br.offset = 0.5
    br.inputs['Color1'].default_value = lin(STONE[0])
    br.inputs['Color2'].default_value = lin(STONE[1])
    br.inputs['Mortar'].default_value = lin('#4E463E')
    nt.links.new(comb.outputs[0], br.inputs['Vector'])
    nz = _node(nt, 'ShaderNodeTexNoise', Scale=18.0, Detail=8.0, Roughness=0.65)
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    dirt = _ramp(nt, [STONE[2], '#FFFFFF'], [0.35, 0.7])
    nt.links.new(nz.outputs['Fac'], dirt.inputs['Fac'])
    mul = nt.nodes.new('ShaderNodeMix')
    mul.data_type, mul.blend_type = 'RGBA', 'MULTIPLY'
    mul.inputs['Factor'].default_value = 0.6
    nt.links.new(br.outputs['Color'], mul.inputs['A'])
    nt.links.new(dirt.outputs['Color'], mul.inputs['B'])
    nt.links.new(mul.outputs['Result'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.85
    h = _math(nt, 'ADD', _math(nt, 'MULTIPLY', br.outputs['Factor'], -1.0), _math(nt, 'MULTIPLY', nz.outputs['Fac'],
                                                                                    0.3))
    _bump(nt, b, h, 0.6, 0.01)
    MATS[name] = m
    return m


def mat_books(name='books'):
    """Leather spines coloured per book (the 'Col' attribute; its alpha is a random number per book), with gold bands
    near the ends and, on some, a gold title block. Only the spines (facing the camera) get the gold."""
    if name in MATS:
        return MATS[name]
    m, nt, b = new_mat(name)
    at = nt.nodes.new('ShaderNodeAttribute')
    at.attribute_name = 'Col'
    uvn = nt.nodes.new('ShaderNodeUVMap')
    uvn.uv_map = 'UVMap'
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(uvn.outputs['UV'], sep.inputs[0])
    v = sep.outputs['Y']
    geo_ = nt.nodes.new('ShaderNodeNewGeometry')
    dot = nt.nodes.new('ShaderNodeVectorMath')
    dot.operation = 'DOT_PRODUCT'
    dot.inputs[1].default_value = (0.0, -1.0, 0.0)
    nt.links.new(geo_.outputs['Normal'], dot.inputs[0])
    spine = _math(nt, 'GREATER_THAN', dot.outputs['Value'], 0.6)

    def band(lo, hi):
        return _math(nt, 'MULTIPLY', _math(nt, 'GREATER_THAN', v, lo), _math(nt, 'LESS_THAN', v, hi))
    rnd = at.outputs['Alpha']
    bands = _math(nt, 'MAXIMUM', _math(nt, 'MAXIMUM', band(0.07, 0.095), band(0.115, 0.13)),
                  _math(nt, 'MAXIMUM', band(0.87, 0.885), band(0.9, 0.925)))
    bands = _math(nt, 'MULTIPLY', bands, _math(nt, 'GREATER_THAN', rnd, 0.28))
    label = _math(nt, 'MULTIPLY', band(0.6, 0.74), _math(nt, 'GREATER_THAN', rnd, 0.62))
    gold = _math(nt, 'MULTIPLY', _math(nt, 'MAXIMUM', bands, label), spine)
    base = at.outputs['Color']
    col = _mix(nt, gold, base, lin(GOLD))
    nt.links.new(col, b.inputs['Base Color'])
    nt.links.new(_math(nt, 'ADD', 0.5, _math(nt, 'MULTIPLY', gold, -0.25)), b.inputs['Roughness'])
    nt.links.new(_math(nt, 'MULTIPLY', gold, 0.9), b.inputs['Metallic'])
    nz = _node(nt, 'ShaderNodeTexNoise', Scale=90.0, Detail=6.0)
    _bump(nt, b, nz.outputs['Fac'], 0.15, 0.002)
    MATS[name] = m
    return m


def mat_flame(name, strength=3.5):
    """Fire: emission whose colour runs from a yellow core (facing the camera, low in the flame) to orange edges and
    red tips, see-through at the edges and the top (Generated Z runs 0 at the root to 1 at the tip)."""
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != 'OUTPUT_MATERIAL':
            nt.nodes.remove(n)
    out = nt.nodes['Material Output']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    lw = nt.nodes.new('ShaderNodeLayerWeight')
    lw.inputs['Blend'].default_value = 0.45
    edge = lw.outputs['Facing']                                  # 0 facing the camera, 1 at the silhouette
    heat = _math(nt, 'ADD', _math(nt, 'MULTIPLY', sep.outputs['Z'], 0.75), _math(nt, 'MULTIPLY', edge, 0.55), True)
    r = _ramp(nt, ['#FFE9A0', '#FFB23A', '#FF6A12', '#C2250A'], [0.0, 0.3, 0.62, 1.0])
    nt.links.new(heat, r.inputs['Fac'])
    em = nt.nodes.new('ShaderNodeEmission')
    nt.links.new(r.outputs['Color'], em.inputs['Color'])
    nt.links.new(_math(nt, 'MULTIPLY', _math(nt, 'SUBTRACT', 1.25, heat), strength), em.inputs['Strength'])
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    mx = nt.nodes.new('ShaderNodeMixShader')
    see = _math(nt, 'MAXIMUM', _math(nt, 'POWER', sep.outputs['Z'], 2.2), _math(nt, 'POWER', edge, 2.5), True)
    nt.links.new(see, mx.inputs['Fac'])
    nt.links.new(em.outputs[0], mx.inputs[1])
    nt.links.new(tr.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs['Surface'])
    MATS[name] = m
    return m


def flame_obj(name, c, h, r, bend=0.0, twist=0.0, mat=None):
    """A teardrop flame h tall, r wide at its belly, leaning by bend (m at the tip)."""
    nz, na = 14, 18
    v, f = [], []
    for i in range(nz + 1):
        t = i / nz
        rr = r * math.sin(math.pi * min(1.0, t ** 0.6)) * (1 - 0.4 * t) if 0 < i < nz else 0.0
        ox = bend * t * t
        for j in range(na):
            a = 2 * math.pi * j / na + twist * t
            v.append((ox + rr * math.cos(a), rr * 0.8 * math.sin(a), h * t))
    for i in range(nz):
        for j in range(na):
            f.append((i * na + j, i * na + (j + 1) % na, (i + 1) * na + (j + 1) % na, (i + 1) * na + j))
    ob = mesh_obj(name, v, f, mat, smooth=True)
    ob.location = c
    ob.visible_shadow = False
    return ob


def mat_emit(name, col, strength):
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != 'OUTPUT_MATERIAL':
            nt.nodes.remove(n)
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = lin(col)
    em.inputs['Strength'].default_value = strength
    nt.links.new(em.outputs[0], nt.nodes['Material Output'].inputs['Surface'])
    MATS[name] = m
    return m


def mat_shade(name='lampshade'):
    """A fabric shade lit from inside: cream cloth that also glows a little."""
    if name in MATS:
        return MATS[name]
    m, nt, b = new_mat(name)
    b.inputs['Base Color'].default_value = lin('#E8CFA0')
    b.inputs['Roughness'].default_value = 0.9
    b.inputs['Emission Color'].default_value = lin('#FFC27A')
    b.inputs['Emission Strength'].default_value = 1.6
    m.use_backface_culling = False
    MATS[name] = m
    return m


# --------------------------------------------------------------------------- textures (numpy, into out/tex)
def _save(name, arr):
    import cv2
    os.makedirs(TEX, exist_ok=True)
    p = os.path.join(TEX, name)
    cv2.imwrite(p, cv2.cvtColor(np.clip(arr, 0, 255).astype(np.uint8), cv2.COLOR_RGB2BGR))
    return p


def _hexf(h):
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32)


def _smooth(a, k):
    import cv2
    return cv2.GaussianBlur(a, (0, 0), k)


def tex_rug(w=1600, h=1060):
    """A Persian-style rug: a deep red field with a navy medallion, gold and navy borders, a little wear."""
    rng = np.random.default_rng(SEED)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    u, v = (x + 0.5) / w * 2 - 1, (y + 0.5) / h * 2 - 1
    red, navy, gold, cream, dark = _hexf('#8A1E1A'), _hexf('#1E2A4A'), _hexf('#C8964A'), _hexf('#E8D6B0'), _hexf(
        '#3A0E0C')
    img = np.broadcast_to(red, (h, w, 3)).copy()
    # field pattern: small diamonds
    d = (np.abs(((x / 34) % 2) - 1) + np.abs(((y / 34) % 2) - 1))
    img[d < 0.35] = img[d < 0.35] * 0.55 + gold * 0.45
    img[(d > 0.9) & (d < 1.05)] = img[(d > 0.9) & (d < 1.05)] * 0.7 + dark * 0.3
    # medallion
    r = np.sqrt((u * 1.0) ** 2 + (v * w / h) ** 2 * 0.45)
    ang = np.arctan2(v, u)
    petal = 0.42 + 0.06 * np.cos(ang * 8)
    med = r < petal
    img[med] = navy
    img[(r < petal) & (r > petal - 0.03)] = gold
    inner = r < 0.2 + 0.03 * np.cos(ang * 8 + 0.4)
    img[inner] = red * 0.9
    img[(r < 0.08)] = gold
    ring = (r > 0.26) & (r < 0.28)
    img[ring & med] = cream
    # borders (distance to the edge)
    e = np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y))
    for lo, hi, col in ((0, 18, dark), (18, 30, gold), (30, 92, navy), (92, 100, gold), (100, 108, cream)):
        sel = (e >= lo) & (e < hi)
        img[sel] = col
    vine = (e >= 30) & (e < 92)
    wave = np.sin((x + y) / 14.0) * np.sin((x - y) / 14.0)
    img[vine & (wave > 0.55)] = red * 0.95
    img[vine & (wave < -0.75)] = gold * 0.9
    # wool: fine noise and a little wear in the middle
    n = rng.normal(0, 1, (h, w)).astype(np.float32)
    img *= (1 + 0.07 * _smooth(n, 0.8))[..., None]
    wear = _smooth(rng.normal(0, 1, (h // 8, w // 8)).astype(np.float32), 3)
    import cv2
    wear = cv2.resize(wear, (w, h))
    img *= (1 - 0.12 * np.clip(wear * 3, 0, 1))[..., None]
    return _save('rug.png', img)


def tex_painting(w=900, h=660):
    """The painting over the mantel: a castle on a hill at dusk, in oils (Castle Bees)."""
    rng = np.random.default_rng(SEED + 1)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    t = y / h
    top, mid, low = _hexf('#2A2E5A'), _hexf('#B8604A'), _hexf('#F0B060')
    sky = np.where(t[..., None] < 0.45, top + (mid - top) * (t / 0.45)[..., None],
                   mid + (low - mid) * np.clip((t - 0.45) / 0.25, 0, 1)[..., None])
    img = sky.astype(np.float32)
    # sun
    sun = ((x - w * 0.7) ** 2 + (y - h * 0.62) ** 2) < (h * 0.07) ** 2
    img[sun] = _hexf('#FFE0A0')
    # hills
    hill1 = h * (0.68 - 0.08 * np.exp(-((x - w * 0.32) / (w * 0.28)) ** 2) + 0.015 * np.sin(x / 37))
    hill2 = h * (0.8 - 0.05 * np.exp(-((x - w * 0.78) / (w * 0.3)) ** 2) + 0.01 * np.sin(x / 23))
    img[y > hill1] = _hexf('#3A2E3E')
    img[y > hill2] = _hexf('#24202A')
    # the castle on the first hill: walls, two towers with crenels, a keep
    cx, base = w * 0.32, h * 0.6
    sil = np.zeros((h, w), bool)

    def rect(x0, x1, y0, y1):
        sil[int(y0):int(y1), int(x0):int(x1)] = True
    rect(cx - 120, cx + 120, base - 70, base + 20)
    for tx in (-120, 120):
        rect(cx + tx - 26, cx + tx + 26, base - 135, base + 20)
        for k in range(3):
            rect(cx + tx - 26 + k * 20, cx + tx - 26 + k * 20 + 12, base - 150, base - 135)
    rect(cx - 45, cx + 45, base - 175, base - 60)
    for k in range(4):
        rect(cx - 45 + k * 25, cx - 45 + k * 25 + 14, base - 192, base - 175)
    for k in range(10):
        rect(cx - 120 + k * 24, cx - 120 + k * 24 + 13, base - 84, base - 70)
    img[sil] = _hexf('#2C2230')
    win = np.zeros((h, w), bool)
    for wx, wy in ((cx - 8, base - 140), (cx + 18, base - 140), (cx - 120 - 6, base - 100), (cx + 120 - 6, base - 100)):
        win[int(wy):int(wy + 16), int(wx):int(wx + 9)] = True
    img[win] = _hexf('#FFC870')
    # brush strokes
    import cv2
    n = rng.normal(0, 1, (h // 3, w // 3, 3)).astype(np.float32)
    n = cv2.resize(n, (w, h))
    k = np.zeros((9, 9), np.float32)
    k[4, :] = 1 / 9
    n = cv2.filter2D(n, -1, k)
    img = img * (1 + 0.06 * n)
    return _save('painting.png', img)


def tex_night(w=1400, h=1400):
    """The night through the window: a deep blue sky, stars, the moon low on the left, black hills and pines."""
    rng = np.random.default_rng(SEED + 2)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    t = y / h
    top, hor = _hexf('#0A1430'), _hexf('#3A4E86')
    img = (top + (hor - top) * (t ** 1.6)[..., None]).astype(np.float32)
    st = rng.random((h, w)) > 0.9985
    img[st] = np.maximum(img[st], rng.uniform(150, 255, (st.sum(), 1)))
    import cv2
    img = np.maximum(img, cv2.GaussianBlur(img, (0, 0), 1.0))
    mx, my, mr = w * 0.45, h * 0.31, w * 0.05
    d = np.sqrt((x - mx) ** 2 + (y - my) ** 2)
    halo = np.exp(-np.maximum(d - mr, 0) / (w * 0.08))[..., None]
    img = img + halo * _hexf('#5A6E9E') * 0.6
    moon = d < mr
    mt = _hexf('#F4EEDA') * (1 - 0.08 * _smooth(rng.normal(0, 1, (h, w)).astype(np.float32), 6)[..., None])
    img[moon] = mt[moon]
    hill = h * (0.8 - 0.06 * np.sin(x / w * 5.0 + 1.0) - 0.03 * np.sin(x / w * 13.0))
    img[y > hill] = _hexf('#070A14')
    for k in range(26):                               # pines on the hills
        px = rng.uniform(0, w)
        hb = h * (0.8 - 0.06 * math.sin(px / w * 5.0 + 1.0) - 0.03 * math.sin(px / w * 13.0))
        ph = rng.uniform(0.05, 0.12) * h
        tri = (y < hb + 4) & (y > hb - ph) & (np.abs(x - px) < (y - (hb - ph)) * 0.28)
        img[tri] = _hexf('#070A14')
    return _save('night.png', img)


def tex_wallpaper(w=512, h=512):
    """Deep green damask: a quiet lighter-green motif on a tile, so the wall isn't a flat colour."""
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    base, motif = _hexf(WALL), _hexf('#3A5A4A')
    img = np.broadcast_to(base, (h, w, 3)).copy()
    for cx, cy in ((w / 2, h / 2), (0, 0), (w, 0), (0, h), (w, h)):
        u, v = (x - cx) / (w * 0.22), (y - cy) / (h * 0.3)
        r = np.sqrt(u ** 2 + v ** 2)
        a = np.arctan2(v, u)
        shape = r < 0.75 + 0.22 * np.cos(4 * a) + 0.08 * np.cos(8 * a)
        edge = shape & (r > 0.62 + 0.22 * np.cos(4 * a) + 0.08 * np.cos(8 * a))
        img[edge] = motif
        img[(r < 0.18)] = motif
    img[(np.abs(x - w / 2) < 2) | (np.abs(x) < 2) | (np.abs(x - w) < 2)] *= 0.92
    return _save('wallpaper.png', img)


# --------------------------------------------------------------------------- the room
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATS.clear()
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = SAMPLES
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.02
    sc.cycles.use_denoising = True
    try:
        sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    except TypeError:
        pass
    sc.cycles.max_bounces, sc.cycles.diffuse_bounces, sc.cycles.glossy_bounces = 8, 4, 3
    sc.cycles.transmission_bounces, sc.cycles.transparent_max_bounces, sc.cycles.volume_bounces = 4, 12, 0
    sc.cycles.caustics_reflective = sc.cycles.caustics_refractive = False
    sc.cycles.sample_clamp_indirect = 8.0
    vs = sc.view_settings
    vs.view_transform = 'AgX'
    for lk in ('AgX - Punchy', 'Punchy'):
        try:
            vs.look = lk
            break
        except TypeError:
            continue
    vs.exposure = EXPOSURE
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGB'
    w = bpy.data.worlds.new('world')
    w.use_nodes = True
    bg = w.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = WORLD[0] + (1.0,)
    bg.inputs['Strength'].default_value = WORLD[1]
    sc.world = w
    return sc


def room():
    wood = mat_wood()
    X0, X1 = LY.ROOM_X
    B = LY.BACK_Y
    floor = plane('floor', (0, -3.2, 0), X1 - X0, 11.6, mat_floor(), rot=(0, 0, 0))
    floor.data.uv_layers.remove(floor.data.uv_layers[0])
    plane('ceiling', (0, -3.2, LY.CEIL), X1 - X0, 11.6, mat_plain('plaster', '#B9A68A', 0.9), rot=(math.pi, 0, 0))
    wall = mat_image('wallpaper', tex_wallpaper(), rough=0.85, mapping=(1.6, 1.6, 1.6))
    wl, wr, wb, wt = WIN
    # the back wall, with the window's hole
    for name, x0, x1, z0, z1 in (('wall_l', X0, wl, 0, LY.CEIL), ('wall_r', wr, X1, 0, LY.CEIL),
                                 ('wall_lo', wl, wr, 0, wb), ('wall_hi', wl, wr, wt, LY.CEIL)):
        box(name, ((x0 + x1) / 2, B + 0.1, (z0 + z1) / 2), (x1 - x0, 0.2, z1 - z0), wall)
    for name, x in (('wall_side_l', X0), ('wall_side_r', X1)):
        box(name, (x, -3.2, LY.CEIL / 2), (0.2, 11.6, LY.CEIL), wall)
    # wainscot and skirting along the visible back wall
    for x0, x1 in ((X0, LY.SHELF_X[0] - 0.02), (LY.SHELF_X[1] + 0.02, X1)):
        box(f'dado_{x0:.0f}', ((x0 + x1) / 2, B - 0.03, 0.47), (x1 - x0, 0.06, 0.94), mat_wood('panel', '#4A2A18',
                                                                                           '#2E180C', 2.0))
        box(f'dado_rail_{x0:.0f}', ((x0 + x1) / 2, B - 0.07, 0.95), (x1 - x0, 0.08, 0.05), wood, bevel=0.01)
        box(f'crown_{x0:.0f}', ((x0 + x1) / 2, B - 0.06, LY.CEIL - 0.06), (x1 - x0, 0.12, 0.12), wood, bevel=0.015)
    for k in range(9):                               # beams
        x = X0 + 0.75 + k * 1.5
        box(f'beam_{k}', (x, -3.2, LY.CEIL - 0.14), (0.2, 11.6, 0.28), wood, bevel=0.01)
    box('beam_cross', (0, B - 0.9, LY.CEIL - 0.3), (X1 - X0, 0.24, 0.3), wood, bevel=0.01)
    # rug
    rug = plane('rug', (-0.35, -0.2, 0.012), 4.6, 3.05, mat_image('rug', tex_rug(), rough=0.95, sheen=0.12,
                                                                   bump=0.25, extension='CLIP'), rot=(0, 0, 0))
    m = rug.modifiers.new('thick', 'SOLIDIFY')
    m.thickness = 0.012


def window():
    B, cx = LY.BACK_Y, LY.WIN_X
    wood = mat_wood('frame', '#3E2416', '#22120A', 3.0)
    paint = mat_plain('sill', '#E2D6BE', 0.6)
    wl, wr, wb, wt = WIN
    # reveals (the wall is thick here), sill, mullions
    for name, c, s in (('rev_l', (wl - 0.03, B + 0.1, (wb + wt) / 2), (0.06, 0.42, wt - wb)),
                       ('rev_r', (wr + 0.03, B + 0.1, (wb + wt) / 2), (0.06, 0.42, wt - wb)),
                       ('rev_t', (cx, B + 0.1, wt + 0.03), (wr - wl + 0.12, 0.42, 0.06))):
        box(name, c, s, paint)
    box('sill', (cx, B - 0.06, wb - 0.02), (wr - wl + 0.3, 0.32, 0.06), paint, bevel=0.01)
    box('mull_v', (cx, B + 0.08, (wb + wt) / 2), (0.06, 0.08, wt - wb), wood)
    for k in (1, 2):
        box(f'mull_h{k}', (cx, B + 0.08, wb + (wt - wb) * k / 3), (wr - wl, 0.08, 0.06), wood)
    for name, x in (('frame_l', wl + 0.035), ('frame_r', wr - 0.035)):
        box(name, (x, B + 0.08, (wb + wt) / 2), (0.07, 0.1, wt - wb), wood)
    for name, z in (('frame_b', wb + 0.035), ('frame_t', wt - 0.035)):
        box(name, (cx, B + 0.08, z), (wr - wl, 0.1, 0.07), wood)
    # the night outside (its own light) and the moon's light coming in
    plane('night', (cx * 1.333, B + 3.2, 2.36), 7.0, 7.0, mat_image('night', tex_night(), emit=1.0,
                                                                     extension='CLIP'))
    sun = bpy.data.lights.new('moon', 'SUN')
    sun.energy = MOON['strength']
    sun.color = MOON['col']
    sun.angle = math.radians(0.6)
    ob = link(bpy.data.objects.new('moon', sun))
    ob.rotation_euler = Vector(MOON['dir']).to_track_quat('-Z', 'Y').to_euler()
    # curtains: velvet folds on a brass rod
    vel = mat_plain('velvet', VELVET, 0.75, sheen=1.0)
    for side in (-1, 1):
        x0 = cx + side * 0.95
        n, m = 40, 2
        xs = np.linspace(-0.28, 0.28, n)
        verts, faces = [], []
        for i, zz in enumerate(np.linspace(0.02, 3.3, m)):
            for xx in xs:
                verts.append((x0 + xx, B - 0.2 + 0.05 * math.sin(xx * 34 + side), zz))
        for j in range(n - 1):
            faces.append((j, j + 1, n + j + 1, n + j))
        ob = mesh_obj(f'curtain_{side}', verts, faces, vel, smooth=True)
        sol = ob.modifiers.new('thick', 'SOLIDIFY')
        sol.thickness = 0.02
    cyl('rod', (cx, B - 0.2, 3.36), 0.022, 2.6, mat_plain('brass', '#C89848', 0.3, metal=1.0),
        rot=(0, math.pi / 2, 0))
    for side in (-1, 1):
        sphere(f'rod_end_{side}', (cx + side * 1.32, B - 0.2, 3.36), 0.045, MATS['brass'])


def fireplace():
    B, cx = LY.BACK_Y, LY.FIRE_X
    st = mat_stone()
    wood = mat_wood()
    soot = mat_plain('soot', '#0C0908', 0.98, spec=0.0)     # no specular: at a grazing angle it turned the soot beige
    W, D, H = 1.9, 0.48, 1.48
    ow, oh, f0 = 0.96, 0.78, 0.36        # the opening, and the raised firebox floor (the fire sits at seat height)
    y = B - D / 2
    box('fp_pier_l', (cx - (W + ow) / 4, y, H / 2), ((W - ow) / 2, D, H), st)
    box('fp_pier_r', (cx + (W + ow) / 4, y, H / 2), ((W - ow) / 2, D, H), st)
    box('fp_lintel', (cx, y, f0 + oh + (H - f0 - oh) / 2), (ow, D, H - f0 - oh), st)
    box('fp_base', (cx, y, f0 / 2), (ow, D, f0), st)
    box('fp_back', (cx, B - 0.04, f0 + oh / 2), (ow, 0.08, oh), soot)
    for side in (-1, 1):                 # sooty firebox sides and roof, so the fire doesn't light up bare stone
        box(f'fp_side_{side}', (cx + side * (ow / 2 - 0.015), y + 0.02, f0 + oh / 2), (0.03, D - 0.04, oh), soot)
    box('fp_roof', (cx, y + 0.02, f0 + oh - 0.015), (ow, D - 0.04, 0.03), soot)
    box('fp_floor', (cx, y, f0 + 0.02), (ow, D, 0.04), soot)
    box('hearth', (cx, B - D - 0.2, f0 - 0.04), (W + 0.3, 0.42, 0.08), mat_stone('hearth'), bevel=0.01)
    box('mantel', (cx, B - D / 2 - 0.05, H + 0.05), (W + 0.26, D + 0.16, 0.1), wood, bevel=0.012, seg=3)
    box('chimney', (cx, B - 0.17, (H + 0.1 + LY.CEIL) / 2), (W - 0.2, 0.34, LY.CEIL - H - 0.1),
        mat_plain('chimney_plaster', '#5E5246', 0.9))
    # andirons, logs, embers, flames
    iron = mat_plain('iron', '#1A1A1E', 0.5, metal=0.8)
    for side in (-1, 1):
        box(f'andiron_{side}', (cx + side * 0.26, y - 0.02, f0 + 0.1), (0.04, 0.42, 0.04), iron)
        cyl(f'andiron_post_{side}', (cx + side * 0.26, y - 0.22, f0 + 0.18), 0.02, 0.24, iron)
    bark = mat_wood('bark', '#3A2416', '#1A0E08', 9.0, rough=0.9, coat=0.0)
    bark.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = 0.0
    logs = ((-0.05, 0.02, 0.17, 0.12), (0.08, -0.06, 0.18, -0.2), (0.0, 0.04, 0.29, 0.5))
    for k, (dx, dy, dz, rz) in enumerate(logs):
        cyl(f'log_{k}', (cx + dx, y + dy, f0 + dz - 0.03), 0.065, 0.62, bark, n=14, rot=(0, math.pi / 2, rz))
    plane('embers', (cx, y, f0 + 0.045), 0.7, 0.34, mat_emit('embers', '#FF4A10', 2.4), rot=(0, 0, 0), uv=False)
    rng = np.random.default_rng(SEED + 3)
    fl = mat_flame('flame', FLAME)
    for k in range(11):
        fx = cx + rng.uniform(-0.27, 0.27)
        hgt = rng.uniform(0.2, 0.42) * (1.0 - abs(fx - cx) * 1.3)
        flame_obj(f'flame_{k}', (fx, y + rng.uniform(-0.07, 0.05), f0 + 0.1), hgt, rng.uniform(0.045, 0.075),
                  bend=rng.uniform(-0.05, 0.05), twist=rng.uniform(-1, 1), mat=fl)
    for name, at, pw in (('fire', (cx, y, f0 + 0.2), FIRE['power']),                   # among the logs
                         ('fire_front', (cx, B - D - 0.22, f0 + 0.24), FIRE['front'])):  # just out of the opening
        li = bpy.data.lights.new(name, 'POINT')
        li.energy, li.color, li.shadow_soft_size = pw, FIRE['col'], 0.3     # a fire is a big, soft light
        link(bpy.data.objects.new(name, li)).location = at
    # the mantel: candles, a clock, a beehive skep and the pearl vase (on the shelf in front of the chimney breast);
    # the painting above
    yy, zz = B - D, H + 0.1
    brass = mat_plain('brass', '#C89848', 0.3, metal=1.0)
    wax = mat_plain('wax', '#F2E8D0', 0.5)
    for k, dx in enumerate((-0.78, -0.62, 0.7)):
        hh = (0.26, 0.18, 0.22)[k]
        lathe(f'stick_{k}', [(0.06, 0), (0.06, 0.015), (0.02, 0.03), (0.016, 0.12), (0.03, 0.14), (0.022, 0.15)],
              (cx + dx, yy, zz), brass)
        cyl(f'candle_{k}', (cx + dx, yy, zz + 0.15 + hh / 2), 0.018, hh, wax, n=16)
        flame_obj(f'cflame_{k}', (cx + dx, yy, zz + 0.15 + hh + 0.004), 0.05, 0.009, mat=mat_flame('cflame', 6.0))
        cl = bpy.data.lights.new(f'candle_{k}', 'POINT')
        cl.energy, cl.color, cl.shadow_soft_size = CANDLE['power'], CANDLE['col'], 0.01
        link(bpy.data.objects.new(f'candle_{k}', cl)).location = (cx + dx, yy - 0.01, zz + 0.15 + hh + 0.03)
    # clock
    box('clock', (cx - 0.25, yy + 0.02, zz + 0.13), (0.24, 0.12, 0.26), wood, bevel=0.02, seg=3)
    cyl('clock_face', (cx - 0.25, yy - 0.045, zz + 0.16), 0.075, 0.01, mat_plain('dial', '#F0E6CC', 0.4),
        rot=(math.pi / 2, 0, 0))
    # straw skep (Castle Bees)
    straw = mat_plain('straw', '#C8A050', 0.85)
    for k in range(6):
        r = 0.13 * math.cos(k / 6 * math.pi / 2.2)
        torus(f'skep_{k}', (cx + 0.32, yy, zz + 0.03 + k * 0.042), max(r, 0.03), 0.024, straw)
    # the pearl vase (The Pearl Vase)
    lathe('vase', [(0.0, 0), (0.06, 0.0), (0.09, 0.06), (0.1, 0.13), (0.07, 0.2), (0.04, 0.24), (0.05, 0.27),
                   (0.045, 0.28)], (cx + 0.5, yy, zz), mat_plain('porcelain', '#E8EEF2', 0.25, coat=0.6))
    pearl = mat_plain('pearl', '#F4F0EA', 0.2, coat=1.0)
    for k in range(4):
        a = k / 4 * 2 * math.pi + 0.4
        sphere(f'pearl_{k}', (cx + 0.5 + 0.105 * math.cos(a), yy + 0.105 * math.sin(a), zz + 0.17), 0.016, pearl)
    # the painting
    fr = mat_plain('gilt', '#B08A3A', 0.35, metal=1.0)
    py, pz = B - 0.37, 2.42
    box('frame_top', (cx, py, pz + 0.44), (1.22, 0.05, 0.08), fr, bevel=0.012)
    box('frame_bot', (cx, py, pz - 0.44), (1.22, 0.05, 0.08), fr, bevel=0.012)
    box('frame_l', (cx - 0.57, py, pz), (0.08, 0.05, 0.96), fr, bevel=0.012)
    box('frame_r', (cx + 0.57, py, pz), (0.08, 0.05, 0.96), fr, bevel=0.012)
    plane('painting', (cx, py + 0.012, pz), 1.08, 0.8, mat_image('painting', tex_painting(), rough=0.55,
                                                                  extension='CLIP'))


def bookshelves():
    """Shelving from the fireplace to the window, four bays, eight shelves, about a thousand books in one mesh."""
    B = LY.BACK_Y
    x0, x1 = LY.SHELF_X
    wood = mat_wood('shelf', WOOD['base'], WOOD['dark'], 2.5)
    D = 0.42
    yf = B - D
    box('shelf_back', ((x0 + x1) / 2, B - 0.02, LY.CEIL / 2), (x1 - x0, 0.04, LY.CEIL), mat_wood(
        'shelf_back', '#3A2014', '#24120A', 2.0))
    nb = 4
    posts = np.linspace(x0, x1, nb + 1)
    for k, px in enumerate(posts):
        box(f'post_{k}', (px, B - D / 2, LY.CEIL / 2 - 0.05), (0.07, D, LY.CEIL - 0.1), wood, bevel=0.008)
    box('plinth', ((x0 + x1) / 2, B - D / 2, 0.06), (x1 - x0 + 0.07, D + 0.02, 0.12), wood, bevel=0.008)
    box('cornice', ((x0 + x1) / 2, B - D / 2 - 0.02, LY.CEIL - 0.08), (x1 - x0 + 0.14, D + 0.06, 0.16), wood,
        bevel=0.02, seg=3)
    shelf_z = [0.12 + k * 0.445 for k in range(8)]
    for k, z in enumerate(shelf_z[1:], 1):
        box(f'shelf_{k}', ((x0 + x1) / 2, B - D / 2, z - 0.02), (x1 - x0, D, 0.04), wood, bevel=0.006)
    rng = np.random.default_rng(SEED)
    specs = []
    deco = []
    for b in range(nb):
        bx0, bx1 = posts[b] + 0.04, posts[b + 1] - 0.04
        for s, z in enumerate(shelf_z):
            gap = (shelf_z[s + 1] - 0.04 if s + 1 < len(shelf_z) else LY.CEIL - 0.17) - z
            x = bx0 + rng.uniform(0.0, 0.04)
            if (b, s) in ((1, 3), (2, 2), (3, 4), (0, 5)):
                deco.append((b, s, bx0, bx1, z))
                x = bx0 + (bx1 - bx0) * 0.38
            lean_next = False
            while x < bx1 - 0.03:
                r = rng.random()
                if r < 0.05:
                    x += rng.uniform(0.05, 0.14)
                    lean_next = True
                    continue
                if r < 0.1 and bx1 - x > 0.32:          # a stack lying flat
                    sw, sd = rng.uniform(0.2, 0.28), rng.uniform(0.16, 0.22)
                    zz = z
                    for _ in range(rng.integers(3, 7)):
                        th = rng.uniform(0.025, 0.05)
                        col = lin(BOOKS[rng.integers(len(BOOKS))])
                        specs.append((x + sw / 2 + rng.uniform(-0.01, 0.01), yf + sd / 2 + 0.03, zz,
                                      sw * rng.uniform(0.85, 1.0), sd, th, 0.0, col, rng.random(), True))
                        zz += th
                    x += sw + 0.02
                    continue
                n = rng.integers(2, 9)                    # a run of a set: one height and colour
                h = min(rng.uniform(0.21, 0.36), gap - 0.02)
                base = np.array(lin(BOOKS[rng.integers(len(BOOKS))])[:3])
                d = rng.uniform(0.16, 0.25)
                rset = rng.random()
                for i in range(n):
                    w = rng.uniform(0.024, 0.058)
                    if x + w > bx1 - 0.01:
                        break
                    hh = h * rng.uniform(0.97, 1.0)
                    col = tuple(np.clip(base * rng.uniform(0.85, 1.15), 0, 1)) + (1.0,)
                    tilt = 0.0
                    if lean_next and i == 0:
                        tilt = rng.uniform(0.12, 0.25)
                        x += hh * math.sin(tilt) * 0.9
                        lean_next = False
                    specs.append((x + w / 2, yf + d / 2 + rng.uniform(0.0, 0.03), z, w, d, hh, tilt, col,
                                  rset * 0.5 + rng.random() * 0.5, False))
                    x += w + rng.uniform(0.0, 0.004)
    books_obj(specs, mat_books())
    brass = mat_plain('brass', '#C89848', 0.3, metal=1.0)
    for k in range(nb):
        px = (posts[k] + posts[k + 1]) / 2
        cyl(f'pl_bar_{k}', (px, yf - 0.13, LY.CEIL - 0.22), 0.028, 0.5, brass, rot=(0, math.pi / 2, 0))
        cyl(f'pl_glow_{k}', (px, yf - 0.13, LY.CEIL - 0.245), 0.012, 0.44, mat_emit('pl_glow', '#FFD9A0', 6.0),
            rot=(0, math.pi / 2, 0)).visible_shadow = False
        for side in (-1, 1):
            cyl(f'pl_arm_{k}_{side}', (px + side * 0.16, yf - 0.07, LY.CEIL - 0.2), 0.008, 0.14, brass,
                rot=(math.pi / 2, 0, 0))
        sp = bpy.data.lights.new(f'picture_{k}', 'SPOT')
        sp.energy, sp.color, sp.shadow_soft_size = PICTURE['power'], PICTURE['col'], 0.15
        sp.spot_size, sp.spot_blend = math.radians(PICTURE['angle']), 0.6
        ob = link(bpy.data.objects.new(f'picture_{k}', sp))
        ob.location = (px, yf - 0.16, LY.CEIL - 0.27)
        ob.rotation_euler = Vector((0, 0.22, -1)).to_track_quat('-Z', 'Y').to_euler()
    # the hourglass, a globe, bookends and a candle among the books
    brass = mat_plain('brass', '#C89848', 0.3, metal=1.0)
    glass = mat_plain('glass', '#FFFFFF', 0.02)
    glass.node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value = 1.0
    sand = mat_plain('sand', '#E2B870', 0.9)
    for (b, s, bx0, bx1, z) in deco:
        cxd = bx0 + (bx1 - bx0) * 0.2
        if b == 1:      # hourglass
            for dz in (0.0, 0.25):
                cyl(f'hg_plate_{dz}', (cxd, yf + 0.18, z + 0.01 + dz), 0.075, 0.02, wood, bevel=0.004)
            for k in range(3):
                a = k / 3 * 2 * math.pi
                cyl(f'hg_post_{k}', (cxd + 0.06 * math.cos(a), yf + 0.18 + 0.06 * math.sin(a), z + 0.135), 0.008,
                    0.25, wood)
            lathe('hg_glass', [(0.0, 0.02), (0.05, 0.03), (0.055, 0.07), (0.012, 0.13), (0.055, 0.19), (0.05, 0.23),
                               (0.0, 0.24)], (cxd, yf + 0.18, z), glass)
            lathe('hg_sand', [(0.0, 0.025), (0.045, 0.033), (0.045, 0.06), (0.0, 0.075)], (cxd, yf + 0.18, z), sand)
            lathe('hg_sand_top', [(0.0, 0.15), (0.03, 0.17), (0.04, 0.19), (0.0, 0.195)], (cxd, yf + 0.18, z), sand)
        elif b == 2:    # globe
            cyl('globe_base', (cxd, yf + 0.2, z + 0.015), 0.07, 0.03, wood, bevel=0.005)
            cyl('globe_post', (cxd, yf + 0.2, z + 0.06), 0.01, 0.08, brass)
            sphere('globe', (cxd, yf + 0.2, z + 0.2), 0.11, mat_image('globe', tex_globe(), rough=0.45),
                   ).rotation_euler = (0.4, 0, 0.6)
            torus('globe_ring', (cxd, yf + 0.2, z + 0.2), 0.125, 0.006, brass, rot=(0.4, 0, 0))
        elif b == 3:    # candle in a holder
            lathe('shelf_stick', [(0.05, 0), (0.05, 0.012), (0.018, 0.03), (0.03, 0.05)], (cxd, yf + 0.2, z), brass)
            cyl('shelf_candle', (cxd, yf + 0.2, z + 0.12), 0.02, 0.14, mat_plain('wax', '#F2E8D0', 0.5), n=16)
        else:           # a small skull, for the stories with a sinister twist
            sphere('skull', (cxd, yf + 0.2, z + 0.085), 0.075, mat_plain('bone', '#E6DCC4', 0.6),
                   scale=(1.0, 1.15, 0.95))
            for side in (-1, 1):
                sphere(f'skull_eye_{side}', (cxd + side * 0.028, yf + 0.13, z + 0.09), 0.019,
                       mat_plain('hole', '#1A1410', 0.9))
            box('skull_jaw', (cxd, yf + 0.15, z + 0.025), (0.07, 0.07, 0.04), MATS['bone'], bevel=0.015, seg=3)


def tex_globe(w=512, h=256):
    rng = np.random.default_rng(SEED + 4)
    import cv2
    sea = np.broadcast_to(_hexf('#4E7A8A'), (h, w, 3)).astype(np.float32).copy()
    n = cv2.resize(rng.normal(0, 1, (h // 16, w // 16)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC)
    land = _smooth(n, 4) > 0.25
    sea[land] = _hexf('#C8B070')
    return _save('globe.png', sea * (0.92 + 0.08 * rng.random((h, w, 1))))


def books_obj(specs, mat):
    V, F, C, UV = [], [], [], []
    for i, (cx, cy, z0, w, d, h, tilt, col, rnd, flat) in enumerate(specs):
        L = np.array([[-w / 2, -d / 2, 0], [w / 2, -d / 2, 0], [w / 2, d / 2, 0], [-w / 2, d / 2, 0],
                      [-w / 2, -d / 2, h], [w / 2, -d / 2, h], [w / 2, d / 2, h], [-w / 2, d / 2, h]])
        P = L.copy()
        if tilt:                                    # leans right, on its lower right edge
            px = w / 2
            ca, sa = math.cos(tilt), math.sin(tilt)
            xx, zz = P[:, 0] - px, P[:, 2]
            P[:, 0], P[:, 2] = px + xx * ca + zz * sa, -xx * sa + zz * ca
        P += [cx, cy, z0]
        off = len(V)
        V.extend(P.tolist())
        C.extend([tuple(col[:3]) + (float(rnd),)] * 8)
        faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        for f in faces:
            F.append(tuple(off + j for j in f))
            for j in f:
                if flat:        # lying down: the spine faces the camera along its length
                    UV.append(((L[j, 0] + w / 2) / w, 0.5))
                else:
                    UV.append(((L[j, 0] + w / 2) / w, L[j, 2] / h))
    ob = mesh_obj('books', V, F, mat)
    me = ob.data
    ul = me.uv_layers.new(name='UVMap')
    ul.data.foreach_set('uv', np.asarray(UV, np.float32).ravel())
    ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
    ca.data.foreach_set('color', np.asarray(C, np.float32).ravel())
    m = ob.modifiers.new('bevel', 'BEVEL')
    m.width, m.segments, m.limit_method = 0.003, 1, 'NONE'
    return ob


def furniture():
    """The wingback armchair, the floor lamp and the side table (with a mug, books and a little red car)."""
    wood = mat_wood()
    lea = mat_plain('leather', LEATHER, 0.45, coat=0.25)
    cx, cy = LY.CHAIR['at']
    yaw = math.radians(LY.CHAIR['yaw'])
    parts = []
    parts.append(box('ch_base', (0, 0, 0.27), (0.84, 0.76, 0.3), lea, bevel=0.05, seg=4))
    parts.append(box('ch_seat', (0, -0.04, 0.47), (0.64, 0.66, 0.13), lea, bevel=0.05, seg=4))
    parts.append(box('ch_back', (0, 0.3, 0.86), (0.82, 0.18, 0.92), lea, bevel=0.07, seg=4))
    for side in (-1, 1):
        parts.append(box(f'ch_arm_{side}', (side * 0.36, -0.02, 0.55), (0.14, 0.72, 0.26), lea, bevel=0.06, seg=4))
        parts.append(cyl(f'ch_roll_{side}', (side * 0.38, -0.02, 0.68), 0.085, 0.74, lea, rot=(math.pi / 2, 0, 0),
                         bevel=0.03))
        w = box(f'ch_wing_{side}', (side * 0.38, 0.12, 1.02), (0.12, 0.36, 0.48), lea, bevel=0.06, seg=4)
        w.rotation_euler = (0, 0, side * 0.12)
        parts.append(w)
        for fb in (-1, 1):
            parts.append(cyl(f'ch_leg_{side}_{fb}', (side * 0.34, fb * 0.3, 0.05), 0.03, 0.1, wood, r2=0.022))
    root = link(bpy.data.objects.new('chair', None))
    root.location, root.rotation_euler = (cx, cy, 0), (0, 0, yaw)
    for p in parts:
        p.parent = root
    # floor lamp
    lx, ly = LY.LAMP_AT
    brass = mat_plain('brass', '#C89848', 0.3, metal=1.0)
    lathe('lamp_base', [(0.17, 0.0), (0.17, 0.02), (0.12, 0.04), (0.03, 0.07), (0.0, 0.075)], (lx, ly, 0), brass)
    cyl('lamp_pole', (lx, ly, 0.8), 0.013, 1.5, brass, n=16)
    shade = lathe('lamp_shade', [(0.27, 0.0), (0.17, 0.3)], (lx, ly, 1.36), mat_shade())
    sol = shade.modifiers.new('thick', 'SOLIDIFY')
    sol.thickness = 0.006
    sphere('lamp_bulb', (lx, ly, 1.47), 0.045, mat_emit('bulb', '#FFE2B0', 12.0)).visible_shadow = False
    li = bpy.data.lights.new('lamp', 'POINT')
    li.energy, li.color, li.shadow_soft_size = LAMP['power'], LAMP['col'], 0.05
    link(bpy.data.objects.new('lamp', li)).location = (lx, ly, 1.47)
    # side table
    tx, ty = LY.TABLE_AT
    cyl('tbl_top', (tx, ty, 0.6), 0.3, 0.035, wood, n=48, bevel=0.008)
    lathe('tbl_ped', [(0.05, 0.0), (0.035, 0.1), (0.05, 0.3), (0.03, 0.5), (0.05, 0.58)], (tx, ty, 0.0), wood)
    for k in range(3):
        a = k / 3 * 2 * math.pi + 0.3
        box(f'tbl_foot_{k}', (tx + 0.14 * math.cos(a), ty + 0.14 * math.sin(a), 0.03), (0.26, 0.05, 0.04), wood,
            rot=(0, 0, a), bevel=0.01)
    zt = 0.62
    cer = mat_plain('mug', '#2E5A7A', 0.3, coat=0.5)
    cyl('mug', (tx + 0.1, ty - 0.08, zt + 0.055), 0.045, 0.11, cer, n=32)
    torus('mug_handle', (tx + 0.155, ty - 0.08, zt + 0.06), 0.03, 0.009, cer, rot=(math.pi / 2, 0, 0))
    cyl('tea', (tx + 0.1, ty - 0.08, zt + 0.1), 0.04, 0.005, mat_plain('tea', '#5A3418', 0.1), n=32)
    for k, (col, th) in enumerate((('#22384E', 0.04), ('#7E2A1E', 0.035), ('#B08A4E', 0.045))):
        box(f'tbl_book_{k}', (tx - 0.09, ty + 0.05, 0.618 + (0.0, 0.04, 0.075)[k] + th / 2),
            (0.22 - k * 0.02, 0.16 - k * 0.01, th), mat_plain(f'tb{k}', col, 0.6), rot=(0, 0, 0.2 - k * 0.25),
            bevel=0.004)
    # the little red car (The Thump-Thump Road)
    red = mat_plain('toycar', '#B3261E', 0.3, coat=0.8)
    cz = zt + 0.0
    car = link(bpy.data.objects.new('toycar', None))
    car.location, car.rotation_euler = (tx + 0.02, ty + 0.17, cz), (0, 0, -0.5)
    parts = [box('car_body', (0, 0, 0.035), (0.16, 0.075, 0.035), red, bevel=0.012, seg=3),
             box('car_cab', (-0.01, 0, 0.065), (0.08, 0.065, 0.03), red, bevel=0.01, seg=3)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(cyl(f'car_wheel_{sx}_{sy}', (sx * 0.05, sy * 0.04, 0.018), 0.018, 0.014,
                             mat_plain('tyre', '#1A1A1A', 0.7), rot=(math.pi / 2, 0, 0)))
    for p in parts:
        p.parent = car


def fill_light():
    li = bpy.data.lights.new('fill', 'AREA')
    li.shape, li.size, li.size_y = 'RECTANGLE', 8.0, 3.0
    li.energy, li.color = FILL['power'], FILL['col']
    ob = link(bpy.data.objects.new('fill', li))
    ob.location = (0.5, -8.0, 2.6)
    ob.rotation_euler = Vector((0, 1, -0.12)).to_track_quat('-Z', 'Y').to_euler()


def build():
    reset()
    room()
    window()
    fireplace()
    bookshelves()
    furniture()
    fill_light()


# --------------------------------------------------------------------------- cameras and plates
def camera(c):
    sc = bpy.context.scene
    for ob in [o for o in bpy.data.objects if o.name == 'cam']:
        bpy.data.objects.remove(ob)
    cd = bpy.data.cameras.new('cam')
    cd.sensor_fit = 'VERTICAL'
    cd.sensor_height = 24.0
    cd.angle_y = math.radians(c['fov'])
    cd.clip_start, cd.clip_end = 0.03, 200.0
    if c.get('dof'):
        cd.dof.use_dof = True
        cd.dof.focus_distance = c['dof'][0]
        cd.dof.aperture_fstop = c['dof'][1]
        cd.dof.aperture_blades = 7
    ob = link(bpy.data.objects.new('cam', cd))
    eye, tgt = Vector(c['eye']), Vector(c['target'])
    ob.location = eye
    ob.rotation_euler = (tgt - eye).to_track_quat('-Z', 'Y').to_euler()
    sc.camera = ob
    w, h = c['size']
    sc.render.resolution_x, sc.render.resolution_y = int(round(w * SCALE)), int(round(h * SCALE))
    sc.render.resolution_percentage = 100


def render_plate(key, force=False):
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, key + '.png')
    if os.path.exists(path) and not force:
        return path
    camera(LY.CAMS[key])
    sc = bpy.context.scene
    sc.render.filepath = path
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print(f'plate {key}: {time.time() - t0:.0f} s', flush=True)
    return path


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    force = '--force' in sys.argv
    build()
    for key in (args or list(LY.CAMS)):
        render_plate(key, force)


if __name__ == '__main__':
    main()
