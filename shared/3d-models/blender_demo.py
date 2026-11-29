"""Two Cycles test stills of the .glb models in Blender (bpy 5.3 as a Python module), built with blender_import.py:
the marble run demo with a marble that follows its path, and a detective's office corner lit by the banker's lamp
and a spot shining through the window blinds. It also checks that follow_path puts the marble's centre on the path.

    python3 blender_demo.py                    # both stills and blender_demo.png to build/blender/, 1.5 min
    RES=270x480 SAMPLES=8 python3 blender_demo.py marbles
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import blender_import as BI  # noqa: E402

# ---------------------------------------------------------------------------------------------- settings
OUT = os.environ.get("OUT", os.path.join(HERE, "build", "blender"))
RES = tuple(int(x) for x in os.environ.get("RES", "540x960").split("x"))
SAMPLES = int(os.environ.get("SAMPLES", 48))
SCENES = ("marbles", "detective")


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    c = sc.cycles
    c.device = "CPU"
    c.samples = SAMPLES
    c.use_adaptive_sampling = True
    c.adaptive_threshold = 0.03
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces = 8, 2, 3, 8
    c.caustics_reflective = c.caustics_refractive = False
    c.sample_clamp_indirect = 6.0
    c.use_denoising = True
    c.denoiser = "OPENIMAGEDENOISE"
    sc.render.resolution_x, sc.render.resolution_y = RES
    sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = "AgX"
    sc.render.image_settings.file_format = "PNG"
    return sc


def material(name, colour, rough=0.6, metal=0.0):
    m = bpy.data.materials.new(name)
    if m.node_tree is None:
        m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*colour, 1.0)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    return m


def plane(name, size, location, rotation, mat):
    sx, sy = size
    me = bpy.data.meshes.new(name)
    me.from_pydata([(-sx / 2, -sy / 2, 0), (sx / 2, -sy / 2, 0), (sx / 2, sy / 2, 0), (-sx / 2, sy / 2, 0)], [],
                   [(0, 1, 2, 3)])
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    ob.location = location
    ob.rotation_euler = rotation
    bpy.context.scene.collection.objects.link(ob)
    return ob


def world(colour, strength):
    w = bpy.data.worlds.new("world")
    bpy.context.scene.world = w
    if w.node_tree is None:
        w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (*colour, 1.0)
    bg.inputs["Strength"].default_value = strength


def light(kind, location, target, energy, colour=(1, 1, 1), size=0.5, spot_deg=None):
    li = bpy.data.lights.new(kind.lower(), kind)
    li.energy = energy
    li.color = colour
    if kind == "AREA":
        li.size = size
    if kind == "SPOT":
        li.spot_size = math.radians(spot_deg or 45)
        li.spot_blend = 0.3
        li.shadow_soft_size = 0.02
    ob = bpy.data.objects.new(li.name, li)
    ob.location = location
    aim(ob, target)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def aim(ob, target):
    d = Vector(target) - Vector(ob.location)
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def camera(location, target, lens=35):
    cd = bpy.data.cameras.new("camera")
    cd.lens = lens
    cd.sensor_fit = "VERTICAL" if RES[1] > RES[0] else "HORIZONTAL"
    ob = bpy.data.objects.new("camera", cd)
    ob.location = location
    aim(ob, target)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.scene.camera = ob
    return ob


def render(name):
    os.makedirs(OUT, exist_ok=True)
    sc = bpy.context.scene
    sc.render.filepath = os.path.join(OUT, f"{name}.png")
    bpy.ops.render.render(write_still=True)
    print("wrote", sc.render.filepath)


def point_at_fraction(pts, f):
    pts = np.asarray(pts, float)
    seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    s = np.r_[0, np.cumsum(seg)] / seg.sum()
    return np.array([np.interp(f, s, pts[:, k]) for k in range(3)])


def marbles():
    reset()
    world((0.55, 0.62, 0.75), 0.6)
    plane("table", (3, 3), (0.24, -0.23, 0), (0, 0, 0), material("table", (0.36, 0.42, 0.52), 0.8))
    BI.load("marble_run_demo")
    curve = BI.path_curve("marble_run_demo")
    m = BI.load("marble", variant="pink")
    BI.follow_path(m, curve, 1, 241)
    sc = bpy.context.scene
    sc.frame_set(121)
    body = BI.find(m, "body")
    centre = np.array(body.matrix_world @ Vector((0, 0, 0.008)))
    want = point_at_fraction(BI.path_points("marble_run_demo"), 0.5)
    err = np.linalg.norm(centre - want)
    print(f"follow_path: marble centre {err * 1000:.2f} mm from the path's midpoint at frame 121")
    assert err < 2e-3, err
    light("AREA", (-0.6, -0.9, 1.2), (0.25, -0.25, 0.05), 70, size=1.0)
    light("AREA", (1.2, 0.6, 0.7), (0.25, -0.25, 0.05), 20, colour=(0.9, 0.95, 1.0), size=1.5)
    camera((0.075, -1.195, 1.44), (0.245, -0.235, 0.05), lens=35)
    render("marbles")


def detective():
    reset()
    world((0.20, 0.24, 0.32), 0.1)
    plane("floor", (6, 6), (0, -1, 0), (0, 0, 0), material("floor", (0.17, 0.11, 0.07), 0.55))
    plane("wall", (6, 3.2), (0, 1.0, 1.6), (math.radians(90), 0, 0), material("wall", (0.36, 0.33, 0.27), 0.9))
    BI.load("detective_desk_set")
    BI.load("evidence_board", location=(-1.2, 0.6, 0), turn_deg=12)
    BI.load("filing_cabinet", location=(1.85, 0.62, 0))
    BI.load("window_blinds", location=(0.25, 1.0, 0.98))
    BI.load("wall_clock", location=(1.1, 1.0, 2.02))
    # between the window's glass and the blinds: Cycles stops direct light at glass when caustics are off
    light("SPOT", (0.25, 0.95, 1.65), (0.45, -1.2, 0.0), 1500, colour=(0.75, 0.85, 1.0), spot_deg=70)
    light("AREA", (-1.2, -2.6, 2.4), (0, 0, 0.8), 30, colour=(1.0, 0.85, 0.7), size=1.5)
    camera((-0.55, -3.9, 1.55), (0.05, 0.2, 0.92), lens=30)
    render("detective")


def side_by_side(names, width=720):
    """The stills next to each other, scaled to width (assets/blender_demo.png is this)."""
    from PIL import Image
    ims = [Image.open(os.path.join(OUT, f"{n}.png")).convert("RGB") for n in names]
    gap = 12
    out = Image.new("RGB", (sum(i.width for i in ims) + gap * (len(ims) - 1), max(i.height for i in ims)), "white")
    x = 0
    for im in ims:
        out.paste(im, (x, 0))
        x += im.width + gap
    out = out.resize((width, round(out.height * width / out.width)), Image.LANCZOS)
    path = os.path.join(OUT, "blender_demo.png")
    out.save(path, optimize=True)
    print("wrote", path)


def main():
    which = sys.argv[1:] or SCENES
    for name in which:
        globals()[name]()
    if len(which) > 1:
        side_by_side(which)


if __name__ == "__main__":
    main()
