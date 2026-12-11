"""On-screen words for the final cut, path-traced in Blender (bpy 5.3, Cycles) as transparent sprites: beveled
brass letters in the same font and metal as the title cards, so the words look like objects, not captions.

  python3 texts.py            -> build/text/*.png (headlines, the algorithm labels, the stopwatch's characters)
                                 and build/cards/results.png (the results board)
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

# ===================================================================== SETTINGS
SAMPLES = 24
OUT = os.path.join(HERE, "build", "text")
HEADLINES = {"goal": "THE GOAL", "ways": "9 WAYS TO SORT IT", "fastest": "WHICH IS FASTEST?",
             "bonus": "BONUS ROUND"}
PX_HEAD, PX_LABEL, PX_DIGIT, PX_RULE = 260, 120, 150, 110        # pixel height of one unit of text (about the capital height)
CHARS = "0123456789.s"
# ================================================================= END SETTINGS


def slug(s):
    return "".join(c.lower() if c.isalnum() else "_" for c in s).strip("_")


def setup(bpy, samples):
    import cards
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.film_transparent = True
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Punchy"
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.42, 0.36, 0.40, 1.0)
    for loc, energy, color, size in (((-4, -6, 5), 2600, (1.0, 0.88, 0.72), 3.0),
                                     ((0, -3, 8), 1800, (1.0, 0.96, 0.9), 8.0),
                                     ((5, 4, 3), 900, (0.6, 0.7, 1.0), 3.0)):
        bpy.ops.object.light_add(type="AREA", location=loc)
        L = bpy.context.object
        L.data.energy, L.data.color, L.data.size = energy, color, size
        L.rotation_euler = cards._look_rot([-v for v in loc])
    return sc


def sprite(bpy, body, px, out, samples, brass=True, box=None):
    """One line of brass (or cream) letters, cropped to its own width; `box` = (bottom, top) in text units fixes the
    vertical frame so separately rendered characters share a baseline."""
    import cards
    sc = setup(bpy, samples)
    m = cards.mat(bpy, "m", (1.0, 0.80, 0.42) if brass else cards.CREAM, metal=1.0 if brass else 0.0,
                  rough=0.2 if brass else 0.35, coat=0.0 if brass else 0.3)
    o = cards.text_obj(bpy, body, 1.0, m, extrude=0.12, bevel=0.016)
    o.data.align_y = "BOTTOM_BASELINE"
    o.location = (0.0, 0.0, 0.0)
    bpy.context.view_layer.update()
    w = max(0.3, o.dimensions.x) + 0.3
    lo, hi = box or (-0.32, 1.05)
    h = hi - lo
    bpy.ops.object.camera_add(location=(0.0, -20.0, (lo + hi) / 2 + 20.0 * math.tan(math.radians(7))))
    cam = bpy.context.object
    cam.rotation_euler = (math.radians(90 - 7), 0.0, 0.0)
    cam.data.type = "ORTHO"
    sc.camera = cam
    sc.render.resolution_x = int(round(w * px))
    sc.render.resolution_y = int(round(h * px))
    cam.data.ortho_scale = max(w, h)
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)
    from PIL import Image
    im = Image.open(out)
    a = im.getchannel("A")
    bb = a.getbbox()
    if bb and box is None:
        im = im.crop((max(0, bb[0] - 6), max(0, bb[1] - 6), min(im.width, bb[2] + 6), min(im.height, bb[3] + 6)))
    elif bb:
        im = im.crop((max(0, bb[0] - 3), 0, min(im.width, bb[2] + 3), im.height))
    im.save(out)


def results_card(bpy, rows, out, res, samples):
    """The results board: the times, fastest first, as brass rows on the walnut plinth scene of the title cards."""
    import cards
    import timeline
    cards.build(bpy, ["RESULTS"], "", timeline.start_order(), res, samples)
    brass = cards.mat(bpy, "brass2", cards.BRASS, metal=1.0, rough=0.26)
    cream = cards.mat(bpy, "cream2", cards.CREAM, rough=0.35, coat=0.3)
    for o in list(bpy.data.objects):                       # the board replaces the plinth, the marbles go
        if o.type == "MESH" and o.name.startswith(("Cube", "Sphere")):
            bpy.data.objects.remove(o)
    for o in bpy.data.objects:
        if o.type == "FONT":
            o.location = (0.0, 1.6, 3.62)
            o.scale = (0.8, 0.8, 0.8)
    for i, (name, secs) in enumerate(rows):
        z = 3.12 - i * 0.33
        lab = cards.text_obj(bpy, f"{i + 1}. {name}", 0.3, brass if i == 0 else cream, extrude=0.04, bevel=0.008)
        lab.data.align_x = "LEFT"
        lab.location = (-2.6, 1.55, z)
        t = cards.text_obj(bpy, f"{secs:.1f}s", 0.3, brass if i == 0 else cream, extrude=0.04, bevel=0.008)
        t.data.align_x = "RIGHT"
        t.location = (2.6, 1.55, z)
    cam = bpy.context.scene.camera
    cam.location = (0.0, -9.0, 2.6)
    cam.rotation_euler = cards._look_rot((0.0, 10.6, -0.45))
    cam.data.dof.focus_distance = 10.6
    cam.data.dof.aperture_fstop = 5.6
    cards.render(bpy, out)


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--samples", type=int, default=SAMPLES)
    ap.add_argument("--only", default="")
    args = ap.parse_args()
    import bpy
    import algos
    import json
    os.makedirs(OUT, exist_ok=True)
    only = [k for k in args.only.split(",") if k]
    want = lambda k: not only or k in only
    for key, s in HEADLINES.items():
        if want(key):
            sprite(bpy, s, PX_HEAD, os.path.join(OUT, f"head_{key}.png"), args.samples)
            print("text", key, flush=True)
    if want("labels"):
        for key, name, _, _ in algos.ALGOS + algos.BONUS:
            sprite(bpy, name, PX_LABEL, os.path.join(OUT, f"label_{key}.png"), args.samples)
            print("text label", key, flush=True)
    if want("rules"):
        for key, rule in algos.RULES.items():
            sprite(bpy, rule, PX_RULE, os.path.join(OUT, f"rule_{key}.png"), args.samples, brass=False)
            print("text rule", key, flush=True)
    if want("digits"):
        for c in CHARS:
            sprite(bpy, c, PX_DIGIT, os.path.join(OUT, f"char_{slug(c) or 'dot'}.png"), args.samples,
                   box=(-0.32, 1.05))
            print("text char", c, flush=True)
    if want("results"):
        tl = json.load(open(os.path.join(HERE, "build", "1920x1080", "timeline.json")))
        rows = sorted(((s["name"], s["sort1"] - s["sort0"]) for s in tl["segments"]), key=lambda r: r[1])
        results_card(bpy, rows, os.path.join(HERE, "build", "cards", "results.png"), (1920, 1080), 32)
        print("text results", flush=True)


if __name__ == "__main__":
    main()
