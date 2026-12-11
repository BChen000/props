"""The title cards and the thumbnail, path-traced in Blender (bpy 5.3, Cycles on the CPU): the algorithm's name as
beveled brass letters standing on a walnut table, its running time in smaller cream letters, and the 16 rainbow
marbles in front in the starting order, with a shallow depth of field. No flat overlay text anywhere in the video.

  python3 cards.py                      # every card -> build/cards/<key>.png, and build/cards/thumbnail.png
  python3 cards.py --only bubble --samples 16 --res 960x540     # a quick draft
"""
import argparse
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

# ===================================================================== SETTINGS
SAMPLES = 20
RES = (1920, 1080)
FONT_SRC = os.path.join(HERE, "..", "marble-raytrace-kit", "fonts", "Montserrat[wght].ttf")
FONT = os.path.join(HERE, "build", "fonts", "Montserrat-ExtraBold.ttf")
BRASS = (1.0, 0.74, 0.34)
CREAM = (0.95, 0.90, 0.80)
WALNUT = (0.11, 0.055, 0.03)
BACK = (0.035, 0.03, 0.06)
THUMB_TEXT = ("WHICH SORT", "IS FASTEST?")
# ================================================================= END SETTINGS


def make_font():
    if os.path.exists(FONT):
        return FONT
    from fontTools.ttLib import TTFont
    from fontTools.varLib import instancer
    os.makedirs(os.path.dirname(FONT), exist_ok=True)
    instancer.instantiateVariableFont(TTFont(FONT_SRC), {"wght": 800}).save(FONT)
    return FONT


def srgb_to_lin(c):
    return tuple((v / 255.0 / 12.92) if v / 255.0 <= 0.04045 else ((v / 255.0 + 0.055) / 1.055) ** 2.4 for v in c)


def mat(bpy, name, color, metal=0.0, rough=0.4, coat=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1.0)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    if coat:
        b.inputs["Coat Weight"].default_value = coat
        b.inputs["Coat Roughness"].default_value = 0.03
    return m


def text_obj(bpy, body, size, mat_, z_rot=0.0, extrude=0.09, bevel=0.018):
    bpy.ops.object.text_add()
    o = bpy.context.object
    o.data.body = body
    o.data.font = bpy.data.fonts.load(make_font(), check_existing=True)
    o.data.size = size
    o.data.extrude = extrude
    o.data.bevel_depth = bevel
    o.data.bevel_resolution = 3
    o.data.align_x = "CENTER"
    o.data.align_y = "BOTTOM"
    o.rotation_euler = (math.radians(90), 0.0, z_rot)
    o.data.materials.append(mat_)
    return o


def build(bpy, lines, sub, order, res, samples):
    import scene as S
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.film_transparent = False
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Punchy"
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (*BACK, 1.0)
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0
    # walnut table and a dark backdrop
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
    bpy.context.object.data.materials.append(mat(bpy, "walnut", WALNUT, rough=0.45, coat=0.12))
    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 9, 0), rotation=(math.radians(90), 0, 0))
    bpy.context.object.data.materials.append(mat(bpy, "back", (0.05, 0.04, 0.09), rough=0.9))
    brass = mat(bpy, "brass", BRASS, metal=1.0, rough=0.28)
    cream = mat(bpy, "cream", CREAM, rough=0.35, coat=0.3)
    # the name (one or two lines) and the running time under it
    size = 1.15 if max(len(l) for l in lines) <= 12 else 0.92
    y_line = 0.0
    width = 0.0
    for i, line in enumerate(reversed(lines)):
        o = text_obj(bpy, line, size, brass)
        o.location = (0.0, 1.2, 0.56 + i * size * 1.08)
        y_line = 0.56 + i * size * 1.08
        bpy.context.view_layer.update()
        width = max(width, o.dimensions.x)
    if sub:
        o = text_obj(bpy, sub, 0.27, cream, extrude=0.04, bevel=0.008)
        o.location = (0.0, 1.2 - 0.36 - 0.02, 0.13)
        bpy.context.view_layer.update()
        width = max(width, o.dimensions.x)
    # brass plinth under the letters
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 1.2, 0.28))
    pl = bpy.context.object
    pl.scale = (width + 0.9, 0.7, 0.56)
    pl.data.materials.append(mat(bpy, "plinth", (0.16, 0.08, 0.045), rough=0.3, coat=0.5))
    # the marbles in front, in the starting order
    for k, v in enumerate(order):
        x = (k - (len(order) - 1) / 2) * 0.34
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.14, location=(x, -1.2 - 0.06 * math.sin(k * 0.7), 0.14),
                                             segments=48, ring_count=24)
        s = bpy.context.object
        bpy.ops.object.shade_smooth()
        s.data.materials.append(mat(bpy, f"m{k}", srgb_to_lin(S.hue_srgb(v)), rough=0.06, coat=1.0))
    # lights: a warm key from the upper left, a cool rim from behind, a soft fill
    for name, loc, energy, color, size_ in (("key", (-4, -4, 5), 1300, (1.0, 0.86, 0.7), 3.0),
                                            ("top", (0, -1.5, 7), 700, (1.0, 0.95, 0.88), 9.0),
                                            ("rim", (4, 7, 5), 900, (0.6, 0.7, 1.0), 3.0),
                                            ("fill", (3, -14, 6), 250, (1.0, 0.95, 0.9), 3.0)):
        bpy.ops.object.light_add(type="AREA", location=loc)
        L = bpy.context.object
        L.data.energy, L.data.color, L.data.size = energy, color, size_
        if name in ("top", "fill"):
            L.visible_glossy = False            # light the letters without a bright square in the table
        d = [-v for v in loc]
        L.rotation_euler = _look_rot(d)
    # camera
    bpy.ops.object.camera_add(location=(0.0, -9.2, 2.6))
    cam = bpy.context.object
    cam.rotation_euler = _look_rot((0.0, 9.2 + 0.9, (y_line * 0.5 + 0.55) - 2.6))
    cam.data.lens = 48
    cam.data.dof.use_dof = True
    cam.data.dof.focus_distance = 10.1
    cam.data.dof.aperture_fstop = 2.2
    sc.camera = cam


def _look_rot(d):
    import mathutils
    return mathutils.Vector(d).to_track_quat("-Z", "Y").to_euler()


def render(bpy, out):
    bpy.context.scene.render.filepath = out
    bpy.ops.render.render(write_still=True)


def split(name):
    words = name.split()
    if len(name) <= 14 or len(words) == 1:
        return [name]
    return [" ".join(words[:-1]), words[-1]]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--samples", type=int, default=SAMPLES)
    ap.add_argument("--res", default=f"{RES[0]}x{RES[1]}")
    ap.add_argument("--no-thumb", action="store_true")
    args = ap.parse_args()
    res = tuple(int(v) for v in args.res.split("x"))
    import bpy
    import algos
    import timeline
    order = timeline.start_order()
    out_dir = os.path.join(HERE, "build", "cards")
    os.makedirs(out_dir, exist_ok=True)
    only = [k for k in args.only.split(",") if k]
    for key, name, big_o, _ in algos.ALGOS + algos.BONUS:
        if only and key not in only:
            continue
        build(bpy, split(name), algos.RULES.get(key, big_o), order, res, args.samples)
        render(bpy, os.path.join(out_dir, key + ".png"))
        print("card", key, flush=True)
    if not args.no_thumb and (not only or "thumbnail" in only):
        build(bpy, list(THUMB_TEXT), "", order, res, args.samples)
        render(bpy, os.path.join(out_dir, "thumbnail.png"))
        print("card thumbnail", flush=True)


if __name__ == "__main__":
    main()
