"""Blender scene for the wax keyboard squishy: desk, waffle case, keys (goo + cracked shell), lights, camera."""
import os, sys, math
import numpy as np
import bpy
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import settings as C
import keys as K


def srgb(c):
    c = np.asarray(c, float)
    return tuple(np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)) + (1.0,)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def mesh_obj(name, V, F, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in V], [], [tuple(int(i) for i in f) for f in F])
    if smooth:
        me.shade_smooth()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def principled(name, base, rough, sss=0.0, sss_r=0.002, coat=0.0, spec=0.5, trans=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = srgb(base)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Subsurface Weight'].default_value = sss
    b.inputs['Subsurface Scale'].default_value = sss_r
    b.inputs['Coat Weight'].default_value = coat
    b.inputs['Coat Roughness'].default_value = 0.08
    b.inputs['Specular IOR Level'].default_value = spec
    b.inputs['Transmission Weight'].default_value = trans
    return m


def materials():
    M = {}
    M['goo'] = principled('Goo', (0.08, 0.68, 0.60), 0.05, sss=0.35, sss_r=0.004, coat=0.6, spec=0.6)
    M['goo'].node_tree.nodes['Principled BSDF'].inputs['Subsurface Radius'].default_value = (0.6, 1.0, 0.9)
    M['wax_M'] = principled('WaxMint', (0.66, 0.92, 0.85), 0.45, sss=0.12, sss_r=0.0015, spec=0.45)
    M['wax_D'] = principled('WaxDark', (0.21, 0.105, 0.06), 0.30, sss=0.05, sss_r=0.001, spec=0.5, coat=0.25)
    M['edge_M'] = principled('EdgeMint', (0.80, 0.96, 0.90), 0.7)
    M['edge_D'] = principled('EdgeDark', (0.30, 0.19, 0.13), 0.65)
    # tan case with a diagonal waffle grid in the bump
    m = principled('Case', (0.76, 0.55, 0.38), 0.62, spec=0.35)
    nt = m.node_tree
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Rotation'].default_value = (0, 0, math.radians(45))
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(mp.outputs['Vector'], sep.inputs['Vector'])
    outs = []
    for ax in ('X', 'Y'):
        mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = 2 * math.pi / 0.0042
        nt.links.new(sep.outputs[ax], mul.inputs[0])
        sn = nt.nodes.new('ShaderNodeMath'); sn.operation = 'SINE'
        nt.links.new(mul.outputs[0], sn.inputs[0])
        ab = nt.nodes.new('ShaderNodeMath'); ab.operation = 'ABSOLUTE'
        nt.links.new(sn.outputs[0], ab.inputs[0])
        outs.append(ab)
    mn = nt.nodes.new('ShaderNodeMath'); mn.operation = 'MINIMUM'
    nt.links.new(outs[0].outputs[0], mn.inputs[0]); nt.links.new(outs[1].outputs[0], mn.inputs[1])
    pw = nt.nodes.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 0.35
    nt.links.new(mn.outputs[0], pw.inputs[0])
    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 1.0
    bump.inputs['Distance'].default_value = 0.0006
    nt.links.new(pw.outputs[0], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], nt.nodes['Principled BSDF'].inputs['Normal'])
    M['case'] = m
    M['desk'] = principled('Desk', (0.93, 0.925, 0.915), 0.45, spec=0.3)
    M['well'] = principled('Well', (0.70, 0.53, 0.39), 0.7, spec=0.3)
    return M


def rounded_box(name, sx, sy, sz, bevel, mat, z0=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1)
    ob = bpy.context.active_object
    ob.name = name
    ob.scale = (sx, sy, sz)
    ob.location = (0, 0, z0 + sz / 2)
    bpy.ops.object.transform_apply(scale=True)
    bv = ob.modifiers.new('bv', 'BEVEL')
    bv.width = bevel; bv.segments = 5; bv.limit_method = 'ANGLE'
    ob.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    return ob


def kb_matrix():
    a = math.radians(C.KB_ROT)
    return np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])


def build_static(M, W, Dp):
    desk = mesh_obj('Desk', [(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [(0, 1, 2, 3)], smooth=False)
    desk.data.materials.append(M['desk'])
    cx, cy = W + 2 * C.CASE_PAD, Dp + 2 * C.CASE_PAD
    case = rounded_box('Case', cx, cy, C.CASE_H, 0.004, M['case'])
    well = rounded_box('WellCut', W + 0.003, Dp + 0.003, 0.02, 0.0015, M['well'], z0=C.PLATE_Z)
    bo = case.modifiers.new('well', 'BOOLEAN')
    bo.object = well; bo.operation = 'DIFFERENCE'
    well.hide_render = True; well.hide_viewport = True
    case.rotation_euler = (0, 0, math.radians(C.KB_ROT))
    well.rotation_euler = (0, 0, math.radians(C.KB_ROT))
    floor = rounded_box('WellFloor', W + 0.003, Dp + 0.003, 0.001, 0.0004, M['well'], z0=C.PLATE_Z - 0.001)
    floor.rotation_euler = (0, 0, math.radians(C.KB_ROT))
    return [desk, case, floor]


class KeyObj:
    def __init__(self, key, M):
        self.k = key
        R = kb_matrix()
        p = R @ np.array([key.cx, key.cy])
        self.goo = mesh_obj(f'Goo{id(key)}', key.P0, key.F)
        self.goo.data.materials.append(M['goo'])
        F, kind, nv = key.shell_topology()
        self.kind_f = kind
        self.shell = mesh_obj(f'Shell{id(key)}', np.zeros((nv, 3)), F)
        for nm in ('wax_' + key.kind, 'wax_' + key.kind, 'edge_' + key.kind):
            self.shell.data.materials.append(M[nm])
        self.shell.data.polygons.foreach_set('material_index', np.where(kind == 2, 2, 0).astype(np.int32))
        me = self.shell.data
        lv = np.zeros(len(me.loops), np.int64)
        me.loops.foreach_get('vertex_index', lv)
        self.loop_v = lv
        self.loop_kind = np.repeat(kind, 4)
        self.loop_poly = np.repeat(np.arange(len(F)), 4)
        self.face_v = lv.reshape(-1, 4)
        for ob in (self.goo, self.shell):
            ob.location = (p[0], p[1], C.PLATE_Z - 0.0003)
            ob.rotation_euler = (0, 0, math.radians(C.KB_ROT))
        self.sig = None

    def pose(self, tau, sig):
        if sig == self.sig:
            return
        self.sig = sig
        V, P, N = self.k.pose(tau)
        me = self.goo.data
        me.vertices.foreach_set('co', V.astype(np.float32).ravel())
        me.update()
        me = self.shell.data
        me.vertices.foreach_set('co', P.astype(np.float32).ravel())
        fv = P[self.face_v]
        fn = np.cross(fv[:, 2] - fv[:, 0], fv[:, 3] - fv[:, 1])
        fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12)
        ln = N[self.loop_v].copy()
        ln[self.loop_kind == 1] *= -1
        wall = self.loop_kind == 2
        ln[wall] = fn[self.loop_poly[wall]]
        me.update()
        me.normals_split_custom_set(ln.astype(np.float32))


def lights():
    sc = bpy.context.scene
    def area(name, loc, size, power, col=(1, 1, 1)):
        L = bpy.data.lights.new(name, 'AREA')
        L.shape = 'RECTANGLE'; L.size = size; L.size_y = size; L.energy = power; L.color = col
        ob = bpy.data.objects.new(name, L)
        sc.collection.objects.link(ob)
        ob.location = loc
        d = Vector((0, 0, 0.01)) - Vector(loc)
        ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    area('Key', (-0.25, -0.35, 0.75), 0.9, 45, (1.0, 0.98, 0.95))
    area('Fill', (0.45, 0.10, 0.45), 0.6, 12, (0.95, 0.97, 1.0))
    area('Rim', (0.10, 0.55, 0.35), 0.4, 10)
    w = bpy.data.worlds.new('W')
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.92, 0.92, 0.93, 1)
    w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.25


def camera():
    sc = bpy.context.scene
    cam = bpy.data.cameras.new('Cam')
    cam.lens = C.CAM_LENS
    cam.sensor_fit = 'VERTICAL'
    cam.sensor_height = 36.0
    ob = bpy.data.objects.new('Cam', cam)
    sc.collection.objects.link(ob)
    el, az = math.radians(C.CAM_EL), math.radians(C.CAM_AZ)
    t = Vector(C.CAM_TARGET)
    ob.location = t + C.CAM_DIST * Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
    ob.rotation_euler = (t - ob.location).to_track_quat('-Z', 'Y').to_euler()
    cam.dof.use_dof = True
    cam.dof.focus_distance = C.CAM_DIST
    cam.dof.aperture_fstop = C.FSTOP
    sc.camera = ob
    return ob


def setup_cycles(w, h, spp):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    cy = sc.cycles
    cy.device = 'CPU'
    cy.samples = spp
    cy.seed = 5
    cy.use_adaptive_sampling = False
    cy.use_denoising = True
    try:
        cy.denoiser = 'OPENIMAGEDENOISE'
        cy.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
        cy.denoising_quality = 'BALANCED'
    except Exception:
        pass
    cy.max_bounces = 6; cy.diffuse_bounces = 2; cy.glossy_bounces = 2; cy.transmission_bounces = 2
    cy.caustics_reflective = False; cy.caustics_refractive = False
    cy.sample_clamp_indirect = 4.0
    sc.render.resolution_x = w; sc.render.resolution_y = h; sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Base Contrast'
    sc.view_settings.exposure = 0.0
    sc.render.image_settings.file_format = 'PNG'
    sc.render.film_transparent = False


def build():
    reset()
    M = materials()
    keys, W, Dp = K.build_keys()
    static = build_static(M, W, Dp)
    kos = [KeyObj(k, M) for k in keys]
    lights()
    cam = camera()
    setup_cycles(C.WIDTH, C.HEIGHT, C.SPP)
    return kos, cam
