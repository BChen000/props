"""bake.py: turn posed Blender objects with procedural materials into one vertex-coloured .glb.

glTF can't hold Blender's node materials (noise, Voronoi scales, colour ramps), so a plain export comes out grey.
This bakes each material's diffuse colour into a colour attribute with Cycles, joins everything into one mesh with
one material that reads that attribute, and writes the .glb with Blender's own exporter. gltfpack, if it's
installed, then simplifies and quantises it.

    import bake
    objs = bake.renderable()                  # or your own list of mesh and curve objects
    bake.export(objs, 'out/thing.glb', max_tris=120000)

Works in Blender 4.0 (blender -b --python ...) and in bpy 5.3 (pip). Run it in a throwaway scene: it applies
modifiers, unparents and joins the objects it is given.
"""
import os
import shutil
import subprocess
import tempfile

import bpy

# ------------------------------------------------------------------ settings
COLOR_ATTR = 'glb_col'
BAKE_SAMPLES = int(os.environ.get('GLB_BAKE_SAMPLES', '1'))
ROUGHNESS = 0.6
GLTFPACK = os.environ.get('GLTFPACK', shutil.which('gltfpack') or '')
TYPES = {'MESH', 'CURVE', 'SURFACE', 'META', 'FONT'}


def renderable(collection=None, skip=()):
    """Every visible, renderable mesh-like object (in a collection, or the whole scene)."""
    obs = collection.all_objects if collection else bpy.context.scene.objects
    return [o for o in obs if o.type in TYPES and not o.hide_render and o.visible_get() is not False
            and not any(s in o.name for s in skip)]


def _materials(objs):
    seen = []
    for o in objs:
        for s in o.material_slots:
            if s.material and s.material not in seen:
                seen.append(s.material)
    return seen


def flatten_materials(mats):
    """Zero metalness and transmission and make every surface opaque, so the diffuse colour pass sees the real
    colour of metal, glass-like and cut-out materials instead of black."""
    for m in mats:
        if not m.use_nodes:
            continue
        nt = m.node_tree
        for n in nt.nodes:
            if n.type != 'BSDF_PRINCIPLED':
                continue
            for name, val in (('Metallic', 0.0), ('Transmission Weight', 0.0), ('Transmission', 0.0), ('Alpha', 1.0)):
                s = n.inputs.get(name)
                if s is None:
                    continue
                for l in list(s.links):
                    nt.links.remove(l)
                s.default_value = val


def realize(objs):
    """Replace each object by a plain mesh object with its modifiers (armature pose, curve, bevel...) applied and no
    parent. Keeps the world transform, the material slots and every attribute the materials read."""
    dg = bpy.context.evaluated_depsgraph_get()
    out = []
    for o in objs:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
        if len(me.polygons) == 0:
            bpy.data.meshes.remove(me)
            continue
        mw = o.matrix_world.copy()
        n = bpy.data.objects.new(o.name + '_glb', me)
        bpy.context.scene.collection.objects.link(n)
        n.matrix_world = mw
        out.append(n)
    for o in objs:
        o.hide_render = True
        o.hide_set(True)
    return out


def bake_colors(objs):
    """Bake the diffuse colour of each object's materials into the colour attribute COLOR_ATTR (per vertex)."""
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = BAKE_SAMPLES
    sc.cycles.bake_type = 'DIFFUSE'
    b = sc.render.bake                     # Blender 4.0 ignores the operator's pass_filter and reads these
    b.target = 'VERTEX_COLORS'
    b.use_pass_direct = False
    b.use_pass_indirect = False
    b.use_pass_color = True
    for o in objs:
        me = o.data
        old = me.color_attributes.get(COLOR_ATTR)
        if old is not None:
            me.color_attributes.remove(old)
        a = me.color_attributes.new(COLOR_ATTR, 'BYTE_COLOR', 'POINT')
        me.color_attributes.active_color = a
        if hasattr(me.color_attributes, 'render_color_index'):
            me.color_attributes.render_color_index = me.color_attributes.active_color_index
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.hide_set(False)
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.bake(type='DIFFUSE', pass_filter={'COLOR'}, target='VERTEX_COLORS', use_clear=True)


def join(objs, name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    j = bpy.context.view_layer.objects.active
    j.name = name
    return j


def vertex_color_material(name='glb'):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    p.inputs['Roughness'].default_value = ROUGHNESS
    a = nt.nodes.new('ShaderNodeVertexColor')
    a.layer_name = COLOR_ATTR
    nt.links.new(a.outputs['Color'], p.inputs['Base Color'])
    return m


def triangles(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


def export(objs, path, max_tris=150000, name=None, ground=True):
    """Bake, join and write objs to path (.glb). Returns dict(bytes)."""
    objs = realize(objs)
    flatten_materials(_materials(objs))
    bake_colors(objs)
    j = join(objs, name or os.path.splitext(os.path.basename(path))[0])
    ca = j.data.color_attributes
    for a in [a for a in ca if a.name != COLOR_ATTR]:
        ca.remove(a)                       # the exporter writes the render colour attribute: leave only ours
    ca.active_color = ca[COLOR_ATTR]
    if hasattr(ca, 'render_color_index'):
        ca.render_color_index = ca.active_color_index
    j.data.materials.clear()
    j.data.materials.append(vertex_color_material())
    bpy.ops.object.select_all(action='DESELECT')
    j.select_set(True)
    bpy.context.view_layer.objects.active = j
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    if ground:
        import mathutils
        vs = [v.co for v in j.data.vertices]
        lo = mathutils.Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
        hi = mathutils.Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
        j.data.transform(mathutils.Matrix.Translation((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z)))
    tris = triangles(j)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = tempfile.mkdtemp()
    raw = os.path.join(tmp, 'raw.glb')
    opts = dict(export_format='GLB', use_selection=True, export_apply=True, export_yup=True, export_texcoords=False,
                export_normals=True, export_tangents=False, export_materials='EXPORT', export_animations=False,
                export_skins=False, export_morph=False, export_cameras=False, export_lights=False, export_extras=False,
                export_vertex_color='MATERIAL', export_all_vertex_colors=False,     # Blender 4.2 and later
                export_colors=True)                                                  # Blender 4.0 and 4.1
    have = {p.identifier for p in bpy.ops.export_scene.gltf.get_rna_type().properties}
    bpy.ops.export_scene.gltf(filepath=raw, **{k: v for k, v in opts.items() if k in have})
    ratio = min(1.0, max_tris / max(tris, 1))
    if GLTFPACK:
        cmd = [GLTFPACK, '-i', raw, '-o', path, '-noq'] if os.environ.get('GLB_NO_QUANTIZE') else [GLTFPACK, '-i', raw, '-o', path]
        if ratio < 1.0:
            cmd += ['-si', '%.4f' % ratio]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL)
    else:
        if ratio < 1.0:
            print('gltfpack not found: writing %d triangles unsimplified' % tris)
        shutil.copy(raw, path)
    shutil.rmtree(tmp, ignore_errors=True)
    return dict(bytes=os.path.getsize(path))
