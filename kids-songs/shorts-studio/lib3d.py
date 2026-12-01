"""Blender helpers for building and rendering shorts-studio rooms (bpy as a Python module, Cycles on the CPU).

reset() starts an empty scene: Cycles on the CPU, denoised, 4 bounces (2 diffuse, 2 glossy), AgX with the Punchy look,
a near-black blue world. mat() makes a Principled material (optionally emissive, checkered or noise-mottled); box(),
cyl() and sph() add bevelled or smooth primitives; light(), camera() (aimed at a target, with a roll in degrees),
text() (extruded 3D text) and render() (writes a still). The sets' build_set.py scripts use these.
"""
import bpy, math, random
from mathutils import Vector

def reset(w=1080, h=1920, pct=100, samples=24):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = samples; sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2
    sc.render.resolution_x, sc.render.resolution_y = w, h; sc.render.resolution_percentage = pct
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Punchy'
    w_ = bpy.data.worlds.new("w"); sc.world = w_; w_.use_nodes = True
    w_.node_tree.nodes["Background"].inputs[0].default_value = (0.02, 0.02, 0.04, 1); w_.node_tree.nodes["Background"].inputs[1].default_value = 1
    return sc

def mat(name, col, rough=0.5, metal=0.0, emit=None, estr=0.0, checker=None, noise=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    if emit: b.inputs["Emission Color"].default_value = (*emit, 1); b.inputs["Emission Strength"].default_value = estr
    if checker:
        c = nt.nodes.new("ShaderNodeTexChecker"); c.inputs["Scale"].default_value = checker[2]
        c.inputs["Color1"].default_value = (*checker[0], 1); c.inputs["Color2"].default_value = (*checker[1], 1)
        nt.links.new(c.outputs["Color"], b.inputs["Base Color"])
    if noise:
        n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = noise
        r = nt.nodes.new("ShaderNodeValToRGB"); r.color_ramp.elements[0].color = (*[c * 0.7 for c in col], 1); r.color_ramp.elements[1].color = (*col, 1)
        nt.links.new(n.outputs["Fac"], r.inputs["Fac"]); nt.links.new(r.outputs["Color"], b.inputs["Base Color"])
    return m

def _fin(o, m, bevel=0.0, smooth=False):
    if m: o.data.materials.append(m)
    if bevel:
        md = o.modifiers.new("b", "BEVEL"); md.width = bevel; md.segments = 2
    if smooth:
        for p in o.data.polygons: p.use_smooth = True
    return o

def box(loc, size, m, bevel=0.01, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot); o = bpy.context.object; o.scale = [s / 2 for s in size]; return _fin(o, m, bevel)

def cyl(loc, r, d, m, rot=(0, 0, 0), verts=32):
    bpy.ops.mesh.primitive_cylinder_add(location=loc, radius=r, depth=d, rotation=rot, vertices=verts); return _fin(bpy.context.object, m, 0.005, True)

def sph(loc, r, m, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(location=loc, radius=r, segments=32, ring_count=16); o = bpy.context.object; o.scale = scale; return _fin(o, m, 0, True)

def light(kind, loc, energy, col=(1, 1, 1), size=0.3, rot=(0, 0, 0)):
    bpy.ops.object.light_add(type=kind, location=loc, rotation=rot); l = bpy.context.object; l.data.energy = energy; l.data.color = col
    if kind in ('POINT', 'SPOT'): l.data.shadow_soft_size = size
    if kind == 'AREA': l.data.size = size
    return l

def camera(loc, target, lens=24, roll=0.0):
    bpy.ops.object.camera_add(location=loc); cam = bpy.context.object; bpy.context.scene.camera = cam; cam.data.lens = lens
    d = Vector(target) - cam.location; cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); cam.rotation_euler.rotate_axis('Z', math.radians(roll))
    return cam

def text(body, loc, size, m, rot=(math.radians(90), 0, 0), extrude=0.02):
    bpy.ops.object.text_add(location=loc, rotation=rot); t = bpy.context.object; t.data.body = body; t.data.size = size; t.data.extrude = extrude; t.data.align_x = 'CENTER'
    t.data.materials.append(m); return t

def render(path):
    bpy.context.scene.render.filepath = path; bpy.ops.render.render(write_still=True)
