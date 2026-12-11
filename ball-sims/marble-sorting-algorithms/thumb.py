"""Click-through thumbnails for the long-form, path-traced in Blender (bpy 5.3, Cycles on the CPU): a messy heap of
marbles on the left, a curved arrow, and the same marbles sorted into a glowing rainbow on brass cups that runs up
to the camera on the right, under a short hook in chunky white 3D letters with a black outline. One render per hook,
so YouTube's Test & Compare can pick the winner.

  python3 thumb.py                        # every hook -> build/thumbs/<key>.png (1920x1080)
  python3 thumb.py --draft                # 640x360, few samples, to check the framing
  python3 thumb.py --only ways
"""
import argparse
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

# ===================================================================== SETTINGS
HOOKS = {"ways": ("9 WAYS", "TO SORT"), "fastest": ("WHICH IS", "FASTEST?"), "satisfying": ("SO", "SATISFYING")}
SCALE = {"SO": 0.32, "9 WAYS": 1.0, "TO SORT": 1.0}   # a line's width as a share of the block
N_ROW, N_HEAP = 16, 60
R = 0.36                                   # marble radius
ROW_C, ROW_RAD, ROW_GAP = (-4.0, -0.9), 7.5, 0.82   # the sorted row curves round this centre, red in front     # the sorted row, from its front (red) to its back (purple)
HEAP_C = (-3.0, -1.2)
TEXT_Z, TEXT_Y, TEXT_SIZE = 4.3, 4.2, 1.75
WALL = (0.36, 0.06, 0.55)                  # Marble Pop's purple room
TABLE = (0.16, 0.065, 0.03)
SAMPLES, RES = 48, (1920, 1080)
# ================================================================= END SETTINGS


def hue_lin(v, n):
    import colorsys
    r, g, b = colorsys.hsv_to_rgb(0.86 * v / (n - 1), 0.95, 1.0)
    return tuple(c ** 2.2 for c in (r, g, b))


def look(d):
    import mathutils
    return mathutils.Vector(d).to_track_quat("-Z", "Y").to_euler()


def heap_positions(n, rng):
    """A loose pile: marbles dropped near the centre settle on the table or on each other (simple relaxation)."""
    pts = []
    for _ in range(n):
        for _try in range(400):
            ang, rad = rng.uniform(0, 2 * math.pi), abs(rng.normal(0, 0.9))
            x, y = HEAP_C[0] + rad * math.cos(ang) * 1.15, HEAP_C[1] + rad * math.sin(ang) * 0.8
            z = R
            for _ in range(60):
                hit = [p for p in pts if (p[0] - x) ** 2 + (p[1] - y) ** 2 + (p[2] - z) ** 2 < (2 * R) ** 2 - 1e-6]
                if not hit:
                    break
                z = max(p[2] + math.sqrt(max(0.0, (2 * R) ** 2 - (p[0] - x) ** 2 - (p[1] - y) ** 2)) for p in hit)
            if z < R + 5.0 * R * max(0.0, 1 - rad / 2.4) + 0.01:
                pts.append((x, y, z))
                break
    return pts


def build(bpy, res, samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "Medium High Contrast"
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.5, 0.35, 0.6, 1.0)
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.12

    def mat(name, color, metal=0.0, rough=0.4, coat=0.0, emit=0.0):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*color, 1.0)
        b.inputs["Metallic"].default_value = metal
        b.inputs["Roughness"].default_value = rough
        if coat:
            b.inputs["Coat Weight"].default_value = coat
            b.inputs["Coat Roughness"].default_value = 0.03
        if emit:
            b.inputs["Emission Color"].default_value = (*color, 1.0)
            b.inputs["Emission Strength"].default_value = emit
        return m

    def sphere(loc, r, m):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=48, ring_count=24)
        o = bpy.context.object
        bpy.ops.object.shade_smooth()
        o.data.materials.append(m)
        return o

    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, 0))
    tm = mat("table", TABLE, rough=0.5)
    tm.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.25
    bpy.context.object.data.materials.append(tm)
    bpy.ops.mesh.primitive_plane_add(size=80, location=(0, 14, 0), rotation=(math.radians(90), 0, 0))
    bpy.context.object.data.materials.append(mat("wall", WALL, rough=0.8))
    brass = mat("brass", (1.0, 0.72, 0.32), metal=1.0, rough=0.22)
    marbles = [mat(f"m{v}", hue_lin(v, N_ROW), rough=0.05, coat=1.0) for v in range(N_ROW)]

    # the sorted row: brass cups with a glow in the marble's own colour under each marble
    for k in range(N_ROW):
        th = k * ROW_GAP / ROW_RAD
        x, y = ROW_C[0] + ROW_RAD * math.cos(th), ROW_C[1] + ROW_RAD * math.sin(th)
        bpy.ops.mesh.primitive_torus_add(major_radius=R * 0.78, minor_radius=R * 0.16, location=(x, y, R * 0.16))
        bpy.ops.object.shade_smooth()
        bpy.context.object.data.materials.append(brass)
        bpy.ops.mesh.primitive_cylinder_add(radius=R * 0.62, depth=0.02, location=(x, y, 0.012))
        bpy.context.object.data.materials.append(mat(f"glow{k}", hue_lin(k, N_ROW), emit=6.0))
        sphere((x, y, R + 0.1), R, marbles[k])
    # the messy heap: the same colours, mixed up
    rng = np.random.default_rng(11)
    for i, p in enumerate(heap_positions(N_HEAP, rng)):
        sphere(p, R, marbles[int(rng.integers(N_ROW))])

    # a fat red arrow that arcs from the heap to the rainbow
    bpy.ops.curve.primitive_bezier_curve_add()
    arc = bpy.context.object
    pts = arc.data.splines[0].bezier_points
    pts[0].co, pts[0].handle_left, pts[0].handle_right = (-1.6, -1.6, 2.0), (-1.9, -1.8, 1.5), (-0.9, -1.2, 3.1)
    pts[1].co, pts[1].handle_left, pts[1].handle_right = (2.1, 0.9, 1.45), (1.3, 0.4, 2.9), (2.3, 1.0, 1.05)
    for p in pts:
        p.handle_left_type = p.handle_right_type = "FREE"
    arc.data.bevel_depth = 0.16
    arc.data.bevel_resolution = 6
    arc.data.use_fill_caps = True
    red = mat("red", (0.95, 0.03, 0.04), rough=0.25, coat=0.6)
    arc.data.materials.append(red)
    tip = (2.3, 1.0, 1.05)
    d = np.array(tip) - np.array(pts[1].co)
    d /= np.linalg.norm(d)
    bpy.ops.mesh.primitive_cone_add(radius1=0.42, radius2=0.0, depth=0.75, location=tuple(np.array(pts[1].co) + d * 0.3))
    cone = bpy.context.object
    import mathutils
    cone.rotation_euler = mathutils.Vector(tuple(d)).to_track_quat("Z", "Y").to_euler()
    cone.data.materials.append(red)

    for name, loc, energy, color, size_ in (("key", (-6, -7, 8), 1900, (1.0, 0.94, 0.86), 5.0),
                                            ("rim", (6, 10, 6), 1400, (0.75, 0.6, 1.0), 4.0),
                                            ("fill", (4, -13, 8), 450, (1.0, 0.9, 0.95), 6.0),
                                            ("wall", (0, 8, 9), 1100, (1.0, 0.55, 0.95), 8.0)):
        bpy.ops.object.light_add(type="AREA", location=loc)
        L = bpy.context.object
        L.data.energy, L.data.color, L.data.size = energy, color, size_
        L.rotation_euler = look(tuple(-v for v in loc) if name != "wall" else (0, 1, -0.6))
        if name in ("fill", "wall"):
            L.visible_glossy = False
    bpy.ops.object.camera_add(location=(0.3, -8.6, 4.2))
    cam = bpy.context.object
    cam.rotation_euler = look((0.0, 8.6 + 1.6, 1.9 - 4.2))
    cam.data.lens = 28
    cam.data.dof.use_dof = True
    cam.data.dof.focus_distance = 10.2
    cam.data.dof.aperture_fstop = 5.6
    sc.camera = cam


def flat_font():
    """Montserrat ExtraBold with its overlapping contours merged: the plain instance leaves overlaps in Y and F that
    Blender's bevel turns into dark spikes."""
    path = os.path.join(HERE, "build", "fonts", "Montserrat-ExtraBold-flat.ttf")
    if not os.path.exists(path):
        import cards
        from fontTools.ttLib import TTFont
        from fontTools.varLib import instancer
        os.makedirs(os.path.dirname(path), exist_ok=True)
        instancer.instantiateVariableFont(TTFont(cards.FONT_SRC), {"wght": 800},
                                          overlap=instancer.OverlapMode.REMOVE).save(path)   # needs skia-pathops
    return path


def word_sprite(bpy, body, color, px, out, samples):
    """One line of glossy 3D letters on a transparent background, cropped to the letters."""
    import cards
    import texts
    sc = texts.setup(bpy, samples)
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "Medium High Contrast"
    o = cards.text_obj(bpy, body, 1.0, cards.mat(bpy, "m", color, rough=0.25, coat=0.6), extrude=0.12, bevel=0.02)
    o.data.font = bpy.data.fonts.load(flat_font(), check_existing=True)
    o.data.align_y = "BOTTOM_BASELINE"
    bpy.context.view_layer.update()
    w, lo, hi = o.dimensions.x + 0.4, -0.32, 1.05
    bpy.ops.object.camera_add(location=(0.0, -20.0, (lo + hi) / 2 + 20.0 * math.tan(math.radians(7))))
    cam = bpy.context.object
    cam.rotation_euler = (math.radians(90 - 7), 0.0, 0.0)
    cam.data.type = "ORTHO"
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = int(w * px), int((hi - lo) * px)
    cam.data.ortho_scale = max(w, hi - lo)
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)
    from PIL import Image
    im = Image.open(out)
    im.crop(im.getchannel("A").getbbox()).save(out)


def compose(base, lines, out, width=860, top=40, stroke=20, left=70):
    """The hook over the render: each line scaled to `width`, a thick black outline grown from the letters' alpha
    and a soft drop shadow, the way hand-made thumbnails do it."""
    from PIL import Image, ImageFilter
    im = Image.open(base).convert("RGBA")
    y = top
    for path, scale in lines:
        sp = Image.open(path).convert("RGBA")
        w = int(width * scale)
        sp = sp.resize((w, int(sp.height * w / sp.width)), Image.LANCZOS)
        pad = stroke * 2 + 20
        a = Image.new("L", (sp.width + 2 * pad, sp.height + 2 * pad), 0)
        a.paste(sp.getchannel("A"), (pad, pad))
        ring = a.point(lambda v: 255 if v > 60 else 0).filter(ImageFilter.MaxFilter(2 * stroke + 1))
        ring = ring.filter(ImageFilter.GaussianBlur(1.2))
        shadow = ring.filter(ImageFilter.GaussianBlur(14)).point(lambda v: int(v * 0.75))
        x = left - pad
        black = Image.new("RGBA", a.size, (8, 4, 14, 255))
        im.paste(black, (x + 10, y + 14), shadow)
        im.paste(black, (x, y), ring)
        im.alpha_composite(sp, (x + pad, y + pad))
        y += a.height - 2 * pad + 6
    im.convert("RGB").save(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--draft", action="store_true")
    ap.add_argument("--only")
    args = ap.parse_args()
    import bpy
    out = os.path.join(HERE, "build", "thumbs")
    os.makedirs(out, exist_ok=True)
    res, samples = ((640, 360), 8) if args.draft else (RES, SAMPLES)
    base = os.path.join(out, "base" + (".draft" if args.draft else "") + ".png")
    build(bpy, res, samples)
    bpy.context.scene.render.filepath = base
    bpy.ops.render.render(write_still=True)
    k = res[0] / 1920
    spr = {}
    for key, lines in HOOKS.items():
        if args.only and key not in args.only.split(","):
            continue
        parts = []
        for i, line in enumerate(lines):
            p = os.path.join(out, f"word_{line.replace(' ', '_').replace('?', 'Q')}_{i}.png")
            if p not in spr:
                word_sprite(bpy, line, (1.0, 1.0, 1.0) if i == 0 else (1.0, 0.80, 0.02), 220, p, 16 if args.draft else 64)
                spr[p] = 1
            parts.append((p, SCALE.get(line, 1.0) * k))
        compose(base, parts, os.path.join(out, key + (".draft" if args.draft else "") + ".png"),
                top=int(40 * k), stroke=max(4, int(20 * k)), left=int(70 * k))
        print("thumb", key, flush=True)


if __name__ == "__main__":
    main()
