"""Blender scene for the butter squishy: a light oak cutting board on a walnut table, warm fairy lights out
of focus, two spare butter squishies stacked at the back, cozy warm lighting, the butter (filling) mesh and
the wax shards mesh, both posed every frame from build/sim.npz in numpy.
Used by plates.py, render.py, quickview.py and thumb.py."""
import os, sys, math, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'glass-shatter'))
import bpy
import numpy as np
from mathutils import Vector
import settings as C
import geom as GM

BOARD_R = 0.175
BOARD_T = 0.020
STACK = [(-0.010, 0.128, C.COAT_T, 2.0), (0.002, 0.130, C.BH + 3.2 * C.COAT_T, -1.2)]
FAIRY_N = 34
WARM = (1.0, 0.80, 0.58)


def srgb2lin(c):
    c = np.asarray(c, float)
    return tuple(np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4))


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = C.FPS
    return sc


def node(nt, t, loc=(0, 0), **kw):
    n = nt.nodes.new(t)
    n.location = loc
    for k, v in kw.items():
        setattr(n, k, v)
    return n


def mesh_obj(name, verts, faces, smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    me.update()
    if smooth:
        me.shade_smooth()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def new_mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = node(nt, 'ShaderNodeOutputMaterial', (900, 0))
    return m, nt, out


# ---------------- materials ----------------
def wood_material(name, base, dark, scale=1.0, rough=0.42, ring=6.0, contrast=0.55, gloss=0.5):
    """Procedural wood: long noise-warped grain bands along x, fine pores, gentle colour drift."""
    m, nt, out = new_mat(name)
    L = nt.links.new
    tc = node(nt, 'ShaderNodeTexCoord', (-1400, 0))
    mp = node(nt, 'ShaderNodeMapping', (-1200, 0))
    mp.inputs['Scale'].default_value = (0.9 * scale, 14.0 * scale, 1.0 * scale)
    L(tc.outputs['Object'], mp.inputs['Vector'])
    warp = node(nt, 'ShaderNodeTexNoise', (-1000, 250))
    warp.inputs['Scale'].default_value = 3.0
    warp.inputs['Detail'].default_value = 4.0
    L(mp.outputs['Vector'], warp.inputs['Vector'])
    mixv = node(nt, 'ShaderNodeMix', (-800, 100), data_type='VECTOR')
    mixv.inputs['Factor'].default_value = 0.55
    L(mp.outputs['Vector'], mixv.inputs['A'])
    L(warp.outputs['Color'], mixv.inputs['B'])
    wv = node(nt, 'ShaderNodeTexWave', (-600, 100))
    wv.wave_type = 'BANDS'
    wv.bands_direction = 'Y'
    wv.inputs['Scale'].default_value = ring
    wv.inputs['Distortion'].default_value = 3.5
    wv.inputs['Detail'].default_value = 4.0
    wv.inputs['Detail Scale'].default_value = 1.5
    L(mixv.outputs['Result'], wv.inputs['Vector'])
    big = node(nt, 'ShaderNodeTexNoise', (-600, 350))
    big.inputs['Scale'].default_value = 1.2
    big.inputs['Detail'].default_value = 2.0
    L(tc.outputs['Object'], big.inputs['Vector'])
    fine = node(nt, 'ShaderNodeTexNoise', (-600, -250))
    fine.inputs['Scale'].default_value = 420.0
    fine.inputs['Detail'].default_value = 1.0
    L(mp.outputs['Vector'], fine.inputs['Vector'])
    g1 = node(nt, 'ShaderNodeMapRange', (-400, 100))
    L(wv.outputs['Fac'], g1.inputs[0])
    g1.inputs[3].default_value = 0.5 - contrast / 2
    g1.inputs[4].default_value = 0.5 + contrast / 2
    g2 = node(nt, 'ShaderNodeMath', (-250, 200), operation='MULTIPLY_ADD')
    L(big.outputs['Fac'], g2.inputs[0])
    g2.inputs[1].default_value = 0.5
    L(g1.outputs[0], g2.inputs[2])
    ramp = node(nt, 'ShaderNodeValToRGB', (-100, 0))
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (*srgb2lin(base), 1)
    ramp.color_ramp.elements[1].position = 1.0
    ramp.color_ramp.elements[1].color = (*srgb2lin(dark), 1)
    L(g2.outputs[0], ramp.inputs['Fac'])
    b = node(nt, 'ShaderNodeBsdfPrincipled', (250, 0))
    L(ramp.outputs['Color'], b.inputs['Base Color'])
    rr = node(nt, 'ShaderNodeMapRange', (0, -200))
    rr.inputs[3].default_value = rough - 0.06
    rr.inputs[4].default_value = rough + 0.12
    L(fine.outputs['Fac'], rr.inputs[0])
    L(rr.outputs[0], b.inputs['Roughness'])
    b.inputs['Specular IOR Level'].default_value = gloss
    bm = node(nt, 'ShaderNodeBump', (0, -400))
    bm.inputs['Strength'].default_value = 0.06
    bm.inputs['Distance'].default_value = 0.0003
    L(fine.outputs['Fac'], bm.inputs['Height'])
    L(bm.outputs['Normal'], b.inputs['Normal'])
    L(b.outputs[0], out.inputs[0])
    return m


def butter_material():
    """The creamy filling: warm butter yellow, soft subsurface glow, a whipped, slightly greasy surface."""
    m, nt, out = new_mat("Butter")
    L = nt.links.new
    at = node(nt, 'ShaderNodeAttribute', (-1200, 0))
    at.attribute_name = 'rest'
    nz = node(nt, 'ShaderNodeTexNoise', (-900, 0))
    nz.inputs['Scale'].default_value = 420.0
    nz.inputs['Detail'].default_value = 4.0
    nz.inputs['Roughness'].default_value = 0.62
    L(at.outputs['Vector'], nz.inputs['Vector'])
    nz2 = node(nt, 'ShaderNodeTexNoise', (-900, -300))
    nz2.inputs['Scale'].default_value = 70.0
    nz2.inputs['Detail'].default_value = 3.0
    L(at.outputs['Vector'], nz2.inputs['Vector'])
    b = node(nt, 'ShaderNodeBsdfPrincipled', (300, 0))
    b.inputs['Base Color'].default_value = (*srgb2lin((1.0, 0.90, 0.46)), 1)
    b.subsurface_method = 'BURLEY'
    b.inputs['Subsurface Weight'].default_value = 0.35
    b.inputs['Subsurface Radius'].default_value = (1.0, 0.65, 0.28)
    b.inputs['Subsurface Scale'].default_value = 0.004
    b.inputs['Specular IOR Level'].default_value = 0.55
    rr = node(nt, 'ShaderNodeMapRange', (-500, -300))
    rr.inputs[3].default_value = 0.16
    rr.inputs[4].default_value = 0.32
    L(nz2.outputs['Fac'], rr.inputs[0])
    L(rr.outputs[0], b.inputs['Roughness'])
    col = node(nt, 'ShaderNodeMix', (-200, 200), data_type='RGBA')
    col.inputs['A'].default_value = (*srgb2lin((1.0, 0.91, 0.48)), 1)
    col.inputs['B'].default_value = (*srgb2lin((0.99, 0.87, 0.40)), 1)
    L(nz2.outputs['Fac'], col.inputs['Factor'])
    L(col.outputs['Result'], b.inputs['Base Color'])
    bm = node(nt, 'ShaderNodeBump', (0, -200))
    bm.inputs['Strength'].default_value = 0.08
    bm.inputs['Distance'].default_value = 0.0003
    L(nz.outputs['Fac'], bm.inputs['Height'])
    L(bm.outputs['Normal'], b.inputs['Normal'])
    L(b.outputs[0], out.inputs[0])
    return m


def wax_materials():
    """0 outer face (thin milky wax with the blue print and a glossy skin), 1 inner face, 2 broken edge.
    The wax lets part of the light straight through, so the intact stick reads butter-yellow and a loose
    shard reads milky and translucent over the wood."""
    mats = []
    lab = bpy.data.images.load(os.path.join(C.BUILD, 'label.png'))
    lab.colorspace_settings.name = 'sRGB'
    P = {
        'outer': dict(col=(0.99, 0.94, 0.58), clear=0.06, transl=0.40, rough=0.22, blend=0.30, f0=0.02, f1=0.45),
        'inner': dict(col=(0.99, 0.93, 0.55), clear=0.06, transl=0.40, rough=0.30, blend=0.15, f0=0.02, f1=0.30),
        'edge': dict(col=(1.0, 0.96, 0.72), clear=0.04, transl=0.45, rough=0.40, blend=0.08, f0=0.01, f1=0.20),
    }
    for kind in ('outer', 'inner', 'edge'):
        p = P[kind]
        m, nt, out = new_mat(f"Wax_{kind}")
        L = nt.links.new
        cream = srgb2lin(p['col'])
        dif = node(nt, 'ShaderNodeBsdfDiffuse', (0, 300))
        tr = node(nt, 'ShaderNodeBsdfTranslucent', (0, 150))
        tp = node(nt, 'ShaderNodeBsdfTransparent', (0, 0))
        tp.inputs['Color'].default_value = (*srgb2lin((1.0, 0.98, 0.93)), 1)
        clear = node(nt, 'ShaderNodeValue', (-300, -100))
        clear.outputs[0].default_value = p['clear']
        clear_s = clear.outputs[0]
        if kind == 'outer':
            uv = node(nt, 'ShaderNodeUVMap', (-900, 300))
            uv.uv_map = 'label'
            tx = node(nt, 'ShaderNodeTexImage', (-700, 300))
            tx.image = lab
            tx.interpolation = 'Linear'
            L(uv.outputs['UV'], tx.inputs['Vector'])
            fm = node(nt, 'ShaderNodeMath', (-500, 450), operation='MULTIPLY')
            L(tx.outputs['Alpha'], fm.inputs[0])
            fm.inputs[1].default_value = 0.95
            mx = node(nt, 'ShaderNodeMix', (-300, 300), data_type='RGBA')
            mx.inputs['A'].default_value = (*cream, 1)
            mx.inputs['B'].default_value = (*srgb2lin((0.13, 0.48, 0.84)), 1)
            L(fm.outputs[0], mx.inputs['Factor'])
            L(mx.outputs['Result'], dif.inputs['Color'])
            L(mx.outputs['Result'], tr.inputs['Color'])
            cm = node(nt, 'ShaderNodeMath', (-300, -100), operation='MULTIPLY')
            om = node(nt, 'ShaderNodeMath', (-450, -100), operation='SUBTRACT')
            om.inputs[0].default_value = 1.0
            L(fm.outputs[0], om.inputs[1])
            L(om.outputs[0], cm.inputs[0])
            cm.inputs[1].default_value = p['clear']
            clear_s = cm.outputs[0]
        else:
            dif.inputs['Color'].default_value = (*cream, 1)
            tr.inputs['Color'].default_value = (*cream, 1)
        m1 = node(nt, 'ShaderNodeMixShader', (200, 220))
        m1.inputs['Fac'].default_value = p['transl'] / (1 - p['clear'])
        L(dif.outputs[0], m1.inputs[1])
        L(tr.outputs[0], m1.inputs[2])
        m2 = node(nt, 'ShaderNodeMixShader', (400, 120))
        L(clear_s, m2.inputs['Fac'])
        L(m1.outputs[0], m2.inputs[1])
        L(tp.outputs[0], m2.inputs[2])
        gl = node(nt, 'ShaderNodeBsdfGlossy', (400, -150))
        gl.inputs['Roughness'].default_value = p['rough']
        lw = node(nt, 'ShaderNodeLayerWeight', (200, -300))
        lw.inputs['Blend'].default_value = p['blend']
        fr = node(nt, 'ShaderNodeMapRange', (400, -320))
        L(lw.outputs['Fresnel'], fr.inputs[0])
        fr.inputs[3].default_value = p['f0']
        fr.inputs[4].default_value = p['f1']
        mxg = node(nt, 'ShaderNodeMixShader', (650, 0))
        L(fr.outputs[0], mxg.inputs['Fac'])
        L(m2.outputs[0], mxg.inputs[1])
        L(gl.outputs[0], mxg.inputs[2])
        if kind == 'inner':
            geo = node(nt, 'ShaderNodeNewGeometry', (450, 300))
            tp2 = node(nt, 'ShaderNodeBsdfTransparent', (650, 250))
            mb = node(nt, 'ShaderNodeMixShader', (800, 0))
            L(geo.outputs['Backfacing'], mb.inputs['Fac'])
            L(mxg.outputs[0], mb.inputs[1])
            L(tp2.outputs[0], mb.inputs[2])
            L(mb.outputs[0], out.inputs[0])
        else:
            L(mxg.outputs[0], out.inputs[0])
        mats.append(m)
    return mats


# ---------------- set ----------------
def board():
    n = 128
    verts, faces = [], []
    ang = np.linspace(0, 2 * np.pi, n, endpoint=False)
    prof = [(0.0, 0.0)]
    for r_, z_ in [(BOARD_R - 0.010, 0.0), (BOARD_R - 0.004, -0.0012), (BOARD_R - 0.0008, -0.0045),
                   (BOARD_R, -0.009), (BOARD_R, -BOARD_T + 0.004), (BOARD_R - 0.003, -BOARD_T), (0.0, -BOARD_T)]:
        prof.append((r_, z_))
    rings = []
    for i, (r_, z_) in enumerate(prof):
        if r_ == 0.0:
            verts.append((0, 0, z_))
            rings.append(None)
        else:
            idx = len(verts)
            for a in ang:
                verts.append((r_ * math.cos(a), r_ * math.sin(a), z_))
            rings.append(idx)
    faces += [(0, rings[1] + (k + 1) % n, rings[1] + k)[::-1] for k in range(n)]
    for i in range(1, len(prof) - 2):
        a0, a1 = rings[i], rings[i + 1]
        for k in range(n):
            faces.append((a0 + k, a1 + k, a1 + (k + 1) % n, a0 + (k + 1) % n))
    last = len(verts) - 1
    faces += [(last, rings[-2] + k, rings[-2] + (k + 1) % n)[::-1] for k in range(n)]
    ob = mesh_obj("Board", verts, faces, smooth=False)
    for p in ob.data.polygons:
        p.use_smooth = abs(p.normal.z) < 0.9
    ob.data.materials.append(wood_material("Oak", (0.64, 0.49, 0.30), (0.44, 0.30, 0.16), scale=1.3, rough=0.45, ring=3.0, contrast=0.55, gloss=0.35))
    return ob


def table():
    s = 2.5
    ob = mesh_obj("Table", [(-s, -s, -BOARD_T), (s, -s, -BOARD_T), (s, s, -BOARD_T), (-s, s, -BOARD_T)], [(0, 1, 2, 3)])
    ob.data.materials.append(wood_material("Walnut", (0.42, 0.20, 0.30), (0.30, 0.13, 0.22), scale=0.35, rough=0.55, ring=2.0, contrast=0.2, gloss=0.15))
    return ob


def fairy_lights():
    m, nt, out = new_mat("Fairy")
    em = node(nt, 'ShaderNodeEmission', (600, 0))
    em.inputs['Color'].default_value = (*srgb2lin((1.0, 0.45, 0.30)), 1)
    em.inputs['Strength'].default_value = 60.0
    nt.links.new(em.outputs[0], out.inputs[0])
    wire_m, wnt, wout = new_mat("Wire")
    wb = node(wnt, 'ShaderNodeBsdfPrincipled', (600, 0))
    wb.inputs['Base Color'].default_value = (0.35, 0.27, 0.12, 1)
    wb.inputs['Metallic'].default_value = 1.0
    wb.inputs['Roughness'].default_value = 0.3
    wnt.links.new(wb.outputs[0], wout.inputs[0])
    obs = []
    rng = np.random.default_rng(4)
    pts = []
    # a loose loop of lights on the table around the far half of the board
    for k in range(FAIRY_N):
        u = k / (FAIRY_N - 1)
        x = -0.34 + 0.68 * u
        y = BOARD_R + 0.045 + 0.05 * (0.5 + 0.5 * math.sin(u * 9.0 + 0.7)) + 0.06 * (2 * u - 1) ** 2 + 0.01 * rng.random()
        pts.append((x, y, -BOARD_T + 0.004))
    for k, p in enumerate(pts):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=0.006 if k % 3 == 0 else 0.0035, location=p)
        o = bpy.context.object
        o.name = f"Fairy{k}"
        o.data.materials.append(m)
        bpy.ops.object.shade_smooth()
        obs.append(o)
    curve = bpy.data.curves.new("WireC", 'CURVE')
    curve.dimensions = '3D'
    sp_ = curve.splines.new('POLY')
    sp_.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp_.points[i].co = (p[0], p[1], p[2] - 0.0025, 1)
    curve.bevel_depth = 0.0006
    wire = bpy.data.objects.new("Wire", curve)
    bpy.context.scene.collection.objects.link(wire)
    wire.data.materials.append(wire_m)
    return obs + [wire]


def area_light(name, loc, target, size, power, color=(1, 1, 1), size_y=None):
    Lt = bpy.data.lights.new(name, 'AREA')
    Lt.shape = 'RECTANGLE' if size_y else 'SQUARE'
    Lt.size = size
    if size_y:
        Lt.size_y = size_y
    Lt.energy = power
    Lt.color = color
    ob = bpy.data.objects.new(name, Lt)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    d = Vector(target) - Vector(loc)
    ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    return ob


def add_lights():
    area_light("Key", (-0.40, 0.32, 0.55), (0, 0.0, 0.02), 0.34, 24, (1.0, 0.88, 0.72))
    area_light("Fill", (0.55, -0.45, 0.42), (0, 0, 0.02), 0.70, 7, (1.0, 0.78, 0.86))
    rim = area_light("Rim", (0.05, 0.50, 0.16), (0, 0, 0.03), 0.16, 24, (1.0, 0.62, 0.70))
    spec = area_light("Spec", (-0.08, -0.25, 0.60), (0, 0.02, 0.0), 0.32, 9, (1.0, 0.96, 0.92), size_y=0.06)
    spec.visible_diffuse = False
    sc = bpy.context.scene
    w = bpy.data.worlds.new("World")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (*srgb2lin((0.80, 0.32, 0.50)), 1)
    bg.inputs[1].default_value = 0.10


def add_camera():
    sc = bpy.context.scene
    cam = bpy.data.cameras.new("Cam")
    cam.lens = C.CAM_LENS
    cam.sensor_fit = 'VERTICAL'
    cam.sensor_height = 36.0
    ob = bpy.data.objects.new("Cam", cam)
    sc.collection.objects.link(ob)
    el = math.radians(C.CAM_EL)
    t = Vector(C.CAM_TARGET)
    ob.location = t + C.CAM_DIST * Vector((0.0, -math.cos(el), math.sin(el)))
    d = t - ob.location
    ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    cam.dof.focus_distance = C.CAM_DIST
    cam.dof.aperture_fstop = 2.2
    sc.camera = ob
    return ob


# ---------------- the butter and its coat ----------------
def coat_uv(p, n):
    """Atlas UVs for points p with rest normals n (see label.py)."""
    import label as LB
    ax = np.argmax(np.abs(n), 1)
    sg = np.sign(n[np.arange(len(n)), ax])
    u = np.zeros(len(p)); v = np.zeros(len(p))
    for name, cond in (('top', (ax == 2) & (sg > 0)), ('front', (ax == 1) & (sg < 0)), ('back', (ax == 1) & (sg > 0)),
                       ('left', (ax == 0) & (sg < 0)), ('right', (ax == 0) & (sg > 0))):
        x0, y0, _, _ = LB.box(name)
        q = p[cond]
        if name == 'top':
            ix = x0 + (q[:, 0] + C.BL / 2) * LB.PX; iy = y0 + (C.BW / 2 - q[:, 1]) * LB.PX
        elif name == 'front':
            ix = x0 + (q[:, 0] + C.BL / 2) * LB.PX; iy = y0 + (C.BH - q[:, 2]) * LB.PX
        elif name == 'back':
            ix = x0 + (C.BL / 2 - q[:, 0]) * LB.PX; iy = y0 + (C.BH - q[:, 2]) * LB.PX
        elif name == 'left':
            ix = x0 + (C.BW / 2 - q[:, 1]) * LB.PX; iy = y0 + q[:, 2] * LB.PX
        else:
            ix = x0 + (q[:, 1] + C.BW / 2) * LB.PX; iy = y0 + q[:, 2] * LB.PX
        u[cond] = ix / LB.W
        v[cond] = 1 - iy / LB.H
    bot = (ax == 2) & (sg < 0)
    u[bot] = 0.99; v[bot] = 0.01
    return np.stack([u, v], 1)


class Butter:
    """The filling mesh (level-2 Catmull-Clark surface) and every shard (outer, inner and edge faces) in one mesh."""

    def __init__(self, g, sim, wax_mats, butter_mat, name=""):
        self.g = g
        self.sim = sim
        V2, F2 = g['V2'], g['F2']
        ob = mesh_obj("Butter" + name, V2, F2, smooth=True)
        ob.data.materials.append(butter_mat)
        at = ob.data.attributes.new('rest', 'FLOAT_VECTOR', 'POINT')
        at.data.foreach_set('vector', V2.astype(np.float32).ravel())
        self.ob = ob
        sh_v, sh_f, sh_b = g['sh_v'], g['sh_f'], g['sh_b']
        verts_idx, faces, mats, uvs = [], [], [], []
        self.blocks = []
        off = 0
        N2 = g['N2']
        rest_fn = np.cross(V2[F2[:, 2]] - V2[F2[:, 0]], V2[F2[:, 3]] - V2[F2[:, 1]])
        for s in range(len(sh_v)):
            I = np.asarray(sh_v[s], np.int64)
            Fl = np.asarray(sh_f[s], np.int64)
            Bl = np.asarray(sh_b[s], np.int64)
            n = len(I)
            self.blocks.append((off, n))
            verts_idx.append(I)
            for q in Fl:
                faces.append([off + n + int(i) for i in q])
                mats.append(0)
            for q in Fl:
                faces.append([off + int(i) for i in q[::-1]])
                mats.append(1)
            for a, b in Bl:
                faces.append([off + int(a), off + int(b), off + n + int(b), off + n + int(a)])
                mats.append(2)
            off += 2 * n
        self.vidx = np.concatenate(verts_idx)
        self.nv = off
        P = np.zeros((off, 3))
        sob = mesh_obj("Shards" + name, P, faces, smooth=True)
        for m in wax_mats:
            sob.data.materials.append(m)
        sob.data.polygons.foreach_set('material_index', np.array(mats, np.int32))
        # label UVs per face corner from the rest surface (outer faces only matter)
        me = sob.data
        uvl = me.uv_layers.new(name='label')
        lv = np.zeros(len(me.loops), np.int64)
        me.loops.foreach_get('vertex_index', lv)
        # map shard vertex -> rest surface vertex
        sv = np.zeros(off, np.int64)
        for s, (o, n) in enumerate(self.blocks):
            I = np.asarray(sh_v[s], np.int64)
            sv[o:o + n] = I
            sv[o + n:o + 2 * n] = I
        # rest positions with the crack-line smoothing applied, so the print lines up across cracks
        import scipy.sparse as sps
        rest_sm = np.zeros((off, 3))
        for s, (o, n) in enumerate(self.blocks):
            r, c, w = np.asarray(g['sh_M'][s], np.float64)
            Ms = sps.csr_matrix((w, (r.astype(int), c.astype(int))), shape=(n, n))
            I = np.asarray(sh_v[s], np.int64)
            rest_sm[o:o + n] = Ms @ V2[I]
            rest_sm[o + n:o + 2 * n] = rest_sm[o:o + n]
        lp = np.zeros(len(me.polygons), np.int64)
        me.polygons.foreach_get('loop_start', lp)
        ln = np.zeros(len(me.polygons), np.int64)
        me.polygons.foreach_get('loop_total', ln)
        pn = np.zeros(len(me.polygons) * 3)
        # rest normal per polygon from the rest surface vertices
        poly_rest_n = np.zeros((len(me.polygons), 3))
        surf = rest_sm[lv].reshape(-1, 4, 3)
        poly_rest_n = np.cross(surf[:, 2] - surf[:, 0], surf[:, 3] - surf[:, 1])
        # outer faces have the surface winding; inner faces are reversed -> flip their normal back
        mi = np.array(mats)
        poly_rest_n[mi == 1] *= -1
        corner_n = np.repeat(poly_rest_n, 4, axis=0)
        uv = coat_uv(rest_sm[lv], corner_n)
        uvl.data.foreach_set('uv', uv.astype(np.float32).ravel())
        me.update()
        self.sob = sob
        self.sv = sv
        # per-corner custom normals: layer faces take the smooth surface normal (so the intact coat has no seams),
        # broken edges stay flat
        self.loop_v = lv
        self.loop_poly = np.repeat(np.arange(len(me.polygons)), 4)
        self.poly_mat = np.array(mats)
        self.loop_kind = self.poly_mat[self.loop_poly]
        self.face_v = lv.reshape(-1, 4)
        self.cache = {}
        import scipy.sparse as sps
        self.bnd = [np.unique(np.asarray(g['sh_b'][s], np.int64).ravel()) for s in range(len(self.blocks))]
        self.M = []
        for s, (o, n) in enumerate(self.blocks):
            r, c, w = np.asarray(g['sh_M'][s], np.float64)
            self.M.append(sps.csr_matrix((w, (r.astype(int), c.astype(int))), shape=(n, n)))

    def smooth(self, s, P, N):
        M = self.M[s]
        Pn = M @ P
        Nn = M @ N
        Nn /= np.maximum(np.linalg.norm(Nn, axis=1, keepdims=True), 1e-12)
        return Pn, Nn

    def surface(self, f):
        x = self.sim['x'][f].astype(np.float64)
        V = self.g['S2'] @ x[self.g['bnodes']]
        N = GM.normals(V, self.g['F2'], self.g['A2'])
        return V, N

    def crack_geom(self, s):
        if s in self.cache:
            return self.cache[s]
        Wc = np.asarray(self.sim['Wc'][s], np.float64)
        Nc = np.asarray(self.sim['Nc'][s], np.float64)
        Wc, Nc = self.smooth(s, Wc, Nc)
        P = np.concatenate([Wc + Nc * 0.00015, Wc + Nc * C.COAT_T])
        self.cache[s] = (P, Wc.mean(0), Nc)
        return self.cache[s]

    def pose(self, f, hide_shards=False):
        V, N = self.surface(f)
        self.ob.data.vertices.foreach_set('co', V.astype(np.float32).ravel())
        self.ob.data.update()
        st = self.sim['state'][f]
        R = self.sim['R'][f].astype(np.float64)
        T = self.sim['t'][f].astype(np.float64)
        out = np.zeros((self.nv, 3))
        nrm = np.zeros((self.nv, 3))
        for s, (o, n) in enumerate(self.blocks):
            if st[s] in (0, 4):
                I = self.sv[o:o + n]
                Pv, Nv = self.smooth(s, V[I], N[I])
                if st[s] == 4:
                    # glued but cracked: the plate's rim pulls back a little and the plate lifts, so the crack shows
                    bi = self.bnd[s]
                    c = Pv.mean(0)
                    d = c - Pv[bi]
                    d -= np.sum(d * Nv[bi], 1, keepdims=True) * Nv[bi]
                    d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
                    Pv = Pv + Nv * C.GLUE_LIFT
                    Pv[bi] += d * C.CRACK_GAP_M
                out[o:o + n] = Pv + Nv * 0.00015
                out[o + n:o + 2 * n] = Pv + Nv * C.COAT_T
                nrm[o:o + n] = Nv
                nrm[o + n:o + 2 * n] = Nv
            else:
                P, c, Ncs = self.crack_geom(s)
                out[o:o + 2 * n] = (P - c) @ R[s].T + T[s]
                Nr = Ncs @ R[s].T
                nrm[o:o + n] = Nr
                nrm[o + n:o + 2 * n] = Nr
        if hide_shards:
            out[:, 2] -= 10
        me = self.sob.data
        me.vertices.foreach_set('co', out.astype(np.float32).ravel())
        fv = out[self.face_v]
        fn = np.cross(fv[:, 2] - fv[:, 0], fv[:, 3] - fv[:, 1])
        fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12)
        ln = nrm[self.loop_v]
        ln[self.loop_kind == 1] *= -1
        wall = self.loop_kind == 2
        ln[wall] = fn[self.loop_poly[wall]]
        me.update()
        me.normals_split_custom_set(ln.astype(np.float32))
        return V, out


def spare_butters(wax_mats, butter_mat):
    """Two intact squishies stacked at the back: the rest surface plus its coat, as static objects."""
    g = GM.load()
    V2, F2, N2 = g['V2'], g['F2'], g['N2']
    obs = []
    for k, (dx, y, z, rot) in enumerate(STACK):
        ang = math.radians(rot)
        Rz = np.array([[math.cos(ang), -math.sin(ang), 0], [math.sin(ang), math.cos(ang), 0], [0, 0, 1]])
        P = V2 @ Rz.T + np.array([dx, y, z])
        b = mesh_obj(f"Spare{k}", P, F2, smooth=True)
        b.data.materials.append(butter_mat)
        Po = (V2 + N2 * C.COAT_T) @ Rz.T + np.array([dx, y, z])
        c = mesh_obj(f"SpareCoat{k}", Po, F2, smooth=True)
        c.data.materials.append(wax_mats[0])
        uvl = c.data.uv_layers.new(name='label')
        lv = np.zeros(len(c.data.loops), np.int64)
        c.data.loops.foreach_get('vertex_index', lv)
        surf = V2[lv].reshape(-1, 4, 3)
        pn = np.cross(surf[:, 2] - surf[:, 0], surf[:, 3] - surf[:, 1])
        uv = coat_uv(V2[lv], np.repeat(pn, 4, axis=0))
        uvl.data.foreach_set('uv', uv.astype(np.float32).ravel())
        obs += [b, c]
    return obs


def build(sim=None, spares=False, fairy=True):
    g = GM.load()
    static = [board(), table()]
    if fairy:
        static += fairy_lights()
    wax = wax_materials()
    bm = butter_material()
    if spares:
        static += spare_butters(wax, bm)
    add_lights()
    cam = add_camera()
    but = Butter(g, sim, wax, bm) if sim is not None else None
    return static, but, cam


def setup_cycles(sc, w, h, spp=16):
    sc.render.engine = 'CYCLES'
    cy = sc.cycles
    cy.device = 'CPU'
    cy.samples = spp
    cy.use_adaptive_sampling = True
    cy.adaptive_threshold = 0.03
    cy.use_denoising = True
    try:
        cy.denoiser = 'OPENIMAGEDENOISE'
        cy.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
        cy.denoising_prefilter = 'FAST'
        cy.denoising_quality = 'BALANCED'
    except Exception:
        pass
    cy.max_bounces = 5
    cy.diffuse_bounces = 1
    cy.glossy_bounces = 2
    cy.transmission_bounces = 2
    cy.transparent_max_bounces = 6
    cy.caustics_reflective = False
    cy.caustics_refractive = False
    cy.blur_glossy = 1.0
    cy.sample_clamp_indirect = 4.0
    try:
        cy.use_light_tree = False
    except Exception:
        pass
    sc.render.resolution_x = w
    sc.render.resolution_y = h
    sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.render.image_settings.file_format = 'PNG'


def load_sim(path=C.SIM):
    d = np.load(path, allow_pickle=True)
    return {k: d[k] for k in d.files}
