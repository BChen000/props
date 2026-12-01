"""Loads the shared/3d-models .glb files into Blender (tested with bpy 5.3 as a Python module).

    import sys; sys.path.insert(0, "/path/to/props/shared/3d-models")
    import blender_import as BI
    desk = BI.load("office_desk")                          # -> the model's root object (an empty)
    BI.load("bankers_lamp", location=BI.anchor(desk, "top_center"), turn_deg=-20)
    BI.load("marble", variant="blue")                      # a variant file, here marble_blue.glb
    run = BI.load("marble_run_demo", location=(1, 0, 0))
    path = BI.path_curve("marble_run_demo", location=(1, 0, 0))   # the marble's centre line as a curve
    BI.follow_path(BI.load("marble", variant="yellow"), path, 1, 240)

The importer turns the files' +Y up back into Blender's +Z up, so sizes and positions match catalog.json. Each
part is its own object under the root, at its pivot, so a drawer, lid or hand animates by moving that object
(catalog.json lists each part's motion). Anchors and sockets come in as empties named anchor_<name> and
socket_<name>. Wood gets a procedural grain unless load(..., grain=False).
"""
import json
import logging
import math
import os
import struct

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
LOG_LEVEL = int(os.environ.get("GLTF_LOG", 30))   # lowest importer message shown; 20 shows its INFO lines
logging.getLogger("glTFImporter").addFilter(lambda r: r.levelno >= LOG_LEVEL)

GRAIN_SCALE = 60.0       # ring density of the wood grain in object space; higher is finer
GRAIN_STRENGTH = 0.3     # how much darker the dark rings are
_CATALOG = None


def catalog():
    global _CATALOG
    if _CATALOG is None:
        with open(os.path.join(HERE, "catalog.json")) as f:
            _CATALOG = json.load(f)
    return _CATALOG


def glb_path(name, variant=None):
    entry = catalog()["models"][name]
    rel = entry["variants"][variant]["file"] if variant else entry["file"]
    return os.path.join(HERE, rel)


def base_name(s):
    """'anchor_top.001' -> 'anchor_top' (Blender adds the suffix when a name is taken)."""
    head, dot, tail = s.rpartition(".")
    return head if dot and tail.isdigit() else s


def load(name, variant=None, location=(0, 0, 0), turn_deg=0.0, scale=1.0, grain=True, collection=None):
    """Imports a model by catalog name (or a .glb path) and returns its root object, an empty at the model's
    origin. location is in metres; turn_deg turns it about Z (counter-clockwise seen from above)."""
    path = name if name.endswith(".glb") else glb_path(name, variant)
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    root = next(o for o in new if o.parent is None)
    root.location = location
    root.rotation_mode = "XYZ"
    root.rotation_euler = (0.0, 0.0, math.radians(turn_deg))
    root.scale = (scale, scale, scale)
    if collection is not None:
        for o in new:
            for c in list(o.users_collection):
                c.objects.unlink(o)
            collection.objects.link(o)
    if grain:
        for o in new:
            for slot in getattr(o, "material_slots", []):
                n = base_name(slot.material.name) if slot.material else ""
                if n.startswith("wood_") and not n.startswith("wood_painted"):
                    add_grain(slot.material)
    bpy.context.view_layer.update()
    return root


def find(root, name):
    """The object under root whose name (without Blender's .001 suffix) is name, e.g. 'drawer' or 'anchor_top'."""
    for o in [root, *root.children_recursive]:
        if base_name(o.name) == name:
            return o
    raise KeyError(f"{name} not under {root.name}")


def anchor(root, name):
    """World position of a model's anchor (catalog.json lists them), e.g. where to stand a lamp on a desk."""
    bpy.context.view_layer.update()
    return tuple(find(root, f"anchor_{name}").matrix_world.translation)


def add_grain(material, scale=None, strength=None):
    """Darkens a material's base colour in wavy rings (a procedural wood grain), once per material."""
    if material.get("m3d_grain"):
        return
    nt = material.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        return
    base = bsdf.inputs["Base Color"]
    coord = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (1.0, 1.0, 0.25)
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "RINGS"
    wave.inputs["Scale"].default_value = GRAIN_SCALE if scale is None else scale
    wave.inputs["Distortion"].default_value = 8.0
    wave.inputs["Detail"].default_value = 2.0
    shade = nt.nodes.new("ShaderNodeMapRange")
    s = GRAIN_STRENGTH if strength is None else strength
    shade.inputs["To Min"].default_value = 1.0 - s
    shade.inputs["To Max"].default_value = 1.0
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = 1.0
    col_a, col_b = [i for i in mix.inputs if i.type == "RGBA"][:2]
    col_out = next(o for o in mix.outputs if o.type == "RGBA")
    if base.is_linked:
        nt.links.new(base.links[0].from_socket, col_a)
    else:
        col_a.default_value = tuple(base.default_value)
    nt.links.new(coord.outputs["Object"], mapping.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], wave.inputs["Vector"])
    nt.links.new(wave.outputs["Fac"], shade.inputs["Value"])
    nt.links.new(shade.outputs["Result"], col_b)
    nt.links.new(col_out, base)
    material["m3d_grain"] = True


def glb_json(path):
    """The JSON chunk of a .glb file (models, parts and extras), read without any other package."""
    with open(path, "rb") as f:
        data = f.read()
    magic, version, _ = struct.unpack_from("<4sII", data, 0)
    if magic != b"glTF" or version != 2:
        raise ValueError(f"{path} is not a glTF 2.0 binary")
    length, _ = struct.unpack_from("<I4s", data, 12)
    return json.loads(data[20:20 + length])


def path_points(name):
    """The marble's centre line (Z up, metres, model coordinates) of a track piece or run, from its .glb."""
    gl = glb_json(name if name.endswith(".glb") else glb_path(name))
    root = gl["nodes"][gl["scenes"][0]["nodes"][0]]
    return root.get("extras", {}).get("path_zup")


def path_curve(name, location=(0, 0, 0), turn_deg=0.0, obj_name=None):
    """A poly curve along a model's marble path; give it the same location and turn as the model."""
    pts = path_points(name)
    if not pts:
        raise ValueError(f"{name} has no marble path")
    cu = bpy.data.curves.new(obj_name or f"{name}_path", "CURVE")
    cu.dimensions = "3D"
    sp = cu.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    for p, q in zip(sp.points, pts):
        p.co = (q[0], q[1], q[2], 1.0)
    ob = bpy.data.objects.new(cu.name, cu)
    ob.location = location
    ob.rotation_euler = (0.0, 0.0, math.radians(turn_deg))
    bpy.context.scene.collection.objects.link(ob)
    return ob


def follow_path(obj, curve, frame_start=1, frame_end=240, radius=None):
    """Moves obj (a marble's root) along a path curve at an even speed from frame_start to frame_end. A marble's
    origin is its bottom, so it is lowered by its radius to put its centre on the line. It slides; add a roll
    (rotation about the axis across the track) for close-ups of patterned marbles."""
    if radius is None:
        meshes = [c for c in [obj, *obj.children_recursive] if c.type == "MESH"]
        radius = max(meshes[0].dimensions) / 2 if meshes else 0.008
    cu = curve.data
    cu.use_path = True
    cu.path_duration = max(1, frame_end - frame_start)
    con = obj.constraints.new("FOLLOW_PATH")
    con.target = curve
    con.use_fixed_location = True
    prefs = bpy.context.preferences.edit
    old = prefs.keyframe_new_interpolation_type
    prefs.keyframe_new_interpolation_type = "LINEAR"
    try:
        con.offset_factor = 0.0
        con.keyframe_insert("offset_factor", frame=frame_start)
        con.offset_factor = 1.0
        con.keyframe_insert("offset_factor", frame=frame_end)
    finally:
        prefs.keyframe_new_interpolation_type = old
    obj.location = (0.0, 0.0, -radius)
    return con
