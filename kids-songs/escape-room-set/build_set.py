"""escape-room-set: the 14 Blender rooms of The Last Hour, an escape room in a red-walled, gold-trimmed parlour.

Rooms: lobby, speaker, wall, table, wide, redwide, mirror_text, mirror, corner, door, reddoor, parking, dash, rearview.
Each room is one camera on one scene: the parlour (warm or red-lit, door shut or open onto light, writing on the mirror
or not), the neon lobby, a candlelit table close-up, a night parking lot with a car, and a car interior.
mirror.json and rearview.json hold the mirror glass's rectangle on screen (0..1), for reflections.

  python build_set.py                       -> renders every room into assets/ at 1080x1920, 14 samples
  python build_set.py mirror rearview       -> only those rooms
  RES=540x960 SAMPLES=8 python build_set.py mirror   -> a quick draft into out/ (any other size or sample count
                                               goes to out/, so drafts never replace the shipped rooms)
  python build_set.py --list                -> the room names
Needs bpy (./setup.sh kids-songs --bpy). SET_OUT overrides the output folder.
"""
import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'shorts-studio'))

# --------------------------------------------------------------------------- settings
RES = tuple(int(v) for v in os.environ.get('RES', '1080x1920').split('x'))     # render size
SAMPLES = int(os.environ.get('SAMPLES', '14'))                                  # Cycles samples (denoised)
SHIPPED = RES == (1080, 1920) and SAMPLES == 14
OUT = os.environ.get('SET_OUT') or os.path.join(HERE, 'assets' if SHIPPED else 'out')   # drafts never replace assets/

from lib3d import *  # noqa: E402,F401,F403  (bpy, Vector and the helpers)
from bpy_extras.object_utils import world_to_camera_view  # noqa: E402

def room(red=False, door_open=False, mirror_text=False, speaker=True):
    floor = mat("floor", (.32, .16, .08), .35, checker=((.4, .2, .1), (.26, .12, .06), 14))
    wall = mat("wall", (.36, .08, .12), .75, noise=5); trim = mat("trim", (.95, .68, .2), .3, metal=.85)
    ceil = mat("ceil", (.12, .06, .05), .8); wood = mat("wood", (.38, .2, .09), .5, noise=18); rug = mat("rug", (.25, .05, .3), .9, checker=((.35, .06, .4), (.18, .04, .22), 6))
    box((0, 0, 0), (9, 9, .1), floor); box((0, 0, 4.2), (9, 9, .1), ceil)
    box((0, 3.6, 2.1), (9, .2, 4.2), wall); box((-3.6, 0, 2.1), (.2, 9, 4.2), wall); box((3.6, 0, 2.1), (.2, 9, 4.2), wall); box((0, -4.4, 2.1), (9, .2, 4.2), wall)
    for x in (-2.8, -1.2, 1.2, 2.8): box((x, 3.48, 2.1), (.1, .05, 4), trim)
    for z in (.9, 3.5): box((0, 3.48, z), (7.2, .05, .08), trim); box((-3.48, 0, z), (.05, 7.2, .08), trim); box((3.48, 0, z), (.05, 7.2, .08), trim)
    box((0, .5, .06), (4, 3, .02), rug)
    # mirror on back wall
    glass = mat("glass", (.08, .06, .07), .05, metal=.9)
    box((0, 3.45, 2.0), (1.5, .06, 2.3), trim, .03); mg = box((0, 3.41, 2.0), (1.3, .04, 2.1), glass)
    if mirror_text:
        lip = mat("lip", (.85, .02, .05), .4, emit=(.8, .0, .05), estr=1.5)
        for i, t in enumerate(["ONE OF YOU", "DOESN'T BELONG", "HERE"]): text(t, (0, 3.37, 2.65 - i * .32), .2, lip, extrude=.005)
    # door on left wall
    dm = mat("door", (.3, .15, .07), .5, noise=10)
    if door_open:
        bright = mat("bright", (1, 1, 1), emit=(1, .92, .75), estr=25); box((-3.55, -1.2, 1.15), (.05, 1.1, 2.3), bright)
        box((-3.0, -1.75, 1.15), (1.0, .08, 2.3), dm, rot=(0, 0, math.radians(-50)))
        light('POINT', (-3.0, -1.2, 1.4), 300, (1, .9, .7), .8)
    else:
        box((-3.48, -1.2, 1.15), (.06, 1.1, 2.3), dm); sph((-3.42, -.8, 1.1), .06, trim)
    box((-3.48, -1.2, 2.35), (.08, 1.3, .1), trim)
    # props: chest, shelf, clock
    box((2.6, 2.6, .35), (1.0, .6, .7), wood, .03); box((2.6, 2.6, .72), (1.0, .62, .08), trim)
    box((-2.6, 3.2, 1.3), (1.2, .4, 2.6), wood); [box((-2.6, 3.0, z), (1.1, .4, .05), trim) for z in (.6, 1.2, 1.8, 2.4)]
    for i in range(14): box((-3.1 + (i % 7) * .15, 3.0, .75 + (i // 7) * .6), (.1, .3, .3 + (i % 3) * .05), mat(f"bk{i}", [(.6, .1, .1), (.1, .3, .5), (.6, .5, .1), (.2, .4, .2)][i % 4], .6))
    clk = mat("clk", (.05, .02, .02), .3, emit=(1, .1, .05), estr=8 if red else 3)
    text("10:00" if red else "60:00", (1.9, 3.46, 3.0), .32, clk, extrude=.01)
    if speaker:
        sp = mat("sp", (.1, .1, .11), .5); box((3.3, 3.3, 3.9), (.35, .35, .25), sp, .03)
        sph((3.25, 3.1, 3.82), .04, mat("led", (1, 0, 0), emit=(1, .05, .05), estr=30))
    lamp = mat("lamp", (1, .8, .5), emit=(1, .75, .45), estr=20); sph((0, .5, 3.9), .18, lamp); cyl((0, .5, 4.05), .02, .3, trim)
    if red:
        light('POINT', (0, .5, 3.6), 350, (1, .08, .06), .5); light('POINT', (2.5, 2.5, 1.5), 120, (1, .1, .1), .3); light('AREA', (0, -3, 3), 60, (.5, .1, .2), 3, (math.radians(50), 0, 0))
    else:
        light('POINT', (0, .5, 3.6), 300, (1, .6, .35), .5); light('POINT', (2.5, 2.5, 1.5), 80, (1, .3, .5), .3); light('AREA', (0, -3, 3), 140, (.5, .45, 1), 3, (math.radians(50), 0, 0))
        light('POINT', (-2.4, 2.4, 3), 70, (.6, .4, 1), .3)
    return mg

def export_rect(obj, name):
    sc = bpy.context.scene; cam = sc.camera
    bpy.context.view_layer.update()  # the camera's aim and the glass's scale aren't in matrix_world until this runs
    pts = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    co = [world_to_camera_view(sc, cam, p) for p in pts]
    xs = [c.x for c in co]; ys = [1 - c.y for c in co]
    r = {"x0": min(xs), "x1": max(xs), "y0": min(ys), "y1": max(ys)}
    p = os.path.join(OUT, f"{name}.json")
    if os.path.exists(p):  # mirror.json is hand-tuned to sit inside the frame: keep it
        print(f"kept {p}; the glass's bounding box is", {k: round(v, 4) for k, v in r.items()}, flush=True)
    else:
        json.dump(r, open(p, "w"))

def lobby():
    wall = mat("lw", (.12, .05, .16), .7, noise=4); floor = mat("lf", (.1, .08, .12), .3, checker=((.14, .1, .16), (.06, .05, .08), 10))
    box((0, 0, 0), (9, 9, .1), floor); box((0, 3.6, 2.1), (9, .2, 4.2), wall); box((-3.6, 0, 2.1), (.2, 9, 4.2), wall); box((3.6, 0, 2.1), (.2, 9, 4.2), wall); box((0, 0, 4.2), (9, 9, .1), wall)
    neon = mat("neon", (1, .2, .4), emit=(1, .12, .35), estr=18); text("THE LAST HOUR", (0, 3.45, 2.9), .42, neon)
    neon2 = mat("neon2", (.3, .8, 1), emit=(.2, .7, 1), estr=10); text("ESCAPE ROOM", (0, 3.45, 2.5), .2, neon2)
    ctr = mat("ctr", (.2, .1, .08), .4, noise=14); box((1.8, 2.2, .55), (2.2, .7, 1.1), ctr, .03); box((1.8, 2.2, 1.12), (2.3, .8, .06), mat("ct", (.9, .65, .2), .3, metal=.8))
    for i, c in enumerate([(.8, .1, .1), (.1, .4, .6), (.5, .1, .6)]):
        box((-2.6 + i * .9, 3.48, 1.8), (.7, .03, 1.0), mat(f"po{i}", c, .6))
    light('POINT', (0, 2.2, 3), 200, (1, .3, .5), .6); light('AREA', (0, -2, 3.5), 100, (.4, .4, 1), 3, (math.radians(45), 0, 0)); light('POINT', (1.8, 2.2, 2.4), 60, (1, .7, .4), .3)

def parking():
    sc = bpy.context.scene; sc.world.node_tree.nodes["Background"].inputs[0].default_value = (.01, .015, .04, 1)
    asph = mat("asph", (.08, .08, .09), .8, noise=60); box((0, 0, 0), (40, 40, .1), asph)
    paint = mat("paint", (.9, .85, .6), .6)
    for x in range(-4, 5): box((x * 1.6, 1.5, .06), (.08, 2.4, .01), paint)
    bld = mat("bld", (.14, .1, .14), .8); box((0, 8, 2.5), (20, 1, 5), bld)
    win = mat("win", (1, .8, .4), emit=(1, .75, .35), estr=6); neon = mat("neon", (1, .2, .4), emit=(1, .12, .35), estr=14)
    for x in (-6, -3, 3, 6): box((x, 7.48, 2), (1.2, .05, 1.2), win)
    text("THE LAST HOUR", (0, 7.45, 3.6), .6, neon)
    pole = mat("pole", (.2, .2, .22), .4, metal=.6); cyl((3.5, 1, 2.5), .07, 5, pole); sph((3.5, 1, 5), .2, mat("bulb", (1, .9, .6), emit=(1, .85, .55), estr=30))
    light('SPOT', (3.5, 1, 4.9), 2500, (1, .8, .55), .3, (0, 0, 0)).data.spot_size = math.radians(110)
    body = mat("car", (.15, .2, .45), .25, metal=.4); glass = mat("cg", (.05, .07, .1), .05, metal=.8); tire = mat("tire", (.03, .03, .03), .8)
    box((0, 1.6, .65), (3.8, 1.7, .7), body, .15); box((-.1, 1.6, 1.25), (2.2, 1.5, .6), glass, .12)
    for x in (-1.2, 1.2):
        for y in (.75, 2.45): cyl((x, y, .38), .38, .25, tire, rot=(math.radians(90), 0, 0))
    hl = mat("hl", (1, .95, .8), emit=(1, .9, .7), estr=20); box((-1.92, 1.1, .75), (.05, .3, .15), hl); box((-1.92, 2.1, .75), (.05, .3, .15), hl)
    light('AREA', (0, -6, 6), 300, (.3, .35, 1), 8, (math.radians(50), 0, 0))
    stars = mat("stars", (1, 1, 1), emit=(1, 1, 1), estr=8)
    import random; rnd = random.Random(3)
    for _ in range(120): sph((rnd.uniform(-25, 25), rnd.uniform(12, 20), rnd.uniform(6, 18)), .03, stars)

def car_interior(mirror_close=False):
    dash = mat("dash", (.06, .06, .07), .6); seat = mat("seat", (.12, .1, .1), .8); trim = mat("ctrim", (.3, .3, .32), .3, metal=.7)
    box((0, 1.0, .9), (2.2, .8, .3), dash, .08)
    cyl((-.45, .7, 1.0), .28, .05, dash, rot=(math.radians(70), 0, 0)); cyl((-.45, .7, 1.0), .24, .06, mat("wh", (.02, .02, .02), .5), rot=(math.radians(70), 0, 0))
    box((0, 1.6, 1.4), (2.4, .05, 1.0), mat("wind", (.02, .03, .06), .05, metal=.5))
    box((0, 1.6, 1.95), (2.4, .3, .1), dash); box((-1.15, 1.2, 1.4), (.1, .8, 1.1), dash); box((1.15, 1.2, 1.4), (.1, .8, 1.1), dash)
    mframe = box((0, 1.45, 1.78), (.5, .06, .16), dash, .03); mg = box((0, 1.41, 1.78), (.44, .02, .11), mat("mg", (.1, .12, .16), .05, metal=.9))
    box((-.45, -.2, .6), (.6, .6, .9), seat, .1); box((.45, -.2, .6), (.6, .6, .9), seat, .1)
    glow = mat("glow", (.3, .6, 1), emit=(.3, .6, 1), estr=3); box((.3, 1.0, 1.06), (.3, .05, .02), glow)
    sc = bpy.context.scene; sc.world.node_tree.nodes["Background"].inputs[0].default_value = (.01, .015, .03, 1)
    light('POINT', (0, .3, 1.8), 30, (.4, .5, 1), .5); light('POINT', (2, 4, 3), 200, (1, .7, .4), .3); light('AREA', (0, -1, 2), 20, (.3, .3, .6), 1, (math.radians(30), 0, 0))
    return mg

def table_close():
    wood = mat("tw", (.4, .2, .09), .45, noise=16); trim = mat("tt", (.95, .68, .2), .3, metal=.85)
    box((0, 0, 0), (6, 6, .2), wood, .02); box((0, 0, -3), (20, 20, .1), mat("fl", (.1, .05, .03), .8))
    cyl((1.6, 1.2, .5), .15, .8, mat("cnd", (.95, .9, .8), .5)); sph((1.6, 1.2, .98), .06, mat("fl2", (1, .7, .3), emit=(1, .6, .2), estr=40))
    light('POINT', (1.6, 1.2, 1.2), 60, (1, .6, .3), .1); light('AREA', (0, -2, 4), 150, (.6, .4, .8), 4, (math.radians(30), 0, 0))
    cyl((-1.8, 1.6, .2), .35, .2, trim); box((-1.4, -1.8, .2), (.8, .5, .2), mat("bk", (.5, .1, .1), .6), rot=(0, 0, .4))

SCN = {
    "lobby":       (lambda: lobby(), ((-.5, -3.6, 1.5), (.3, 3, 2.0), 20, -4)),
    "speaker":     (lambda: room(), ((-.5, -1.5, 1.4), (3.3, 3.2, 3.8), 18, 6)),
    "wall":        (lambda: room(), ((-2.2, 1.0, 1.6), (-2.6, 3.4, 1.5), 22, 3)),
    "table":       (lambda: table_close(), ((0, -2.2, 2.6), (0, .2, 0), 22, -5)),
    "wide":        (lambda: room(), ((1.8, -3.4, 1.5), (-.3, 3, 1.6), 18, -5)),
    "redwide":     (lambda: room(red=True), ((-1.6, -3.4, 1.4), (.4, 3, 1.8), 18, 5)),
    "mirror_text": (lambda: room(red=True, mirror_text=True), ((0, 0.2, 1.9), (0, 3.4, 2.0), 22, -2)),
    "mirror":      (lambda: room(red=True), ((.2, 0.0, 1.6), (0, 3.4, 1.9), 20, 3)),
    "corner":      (lambda: room(red=True), ((0, -2.0, 1.3), (3.4, 3.4, 1.6), 18, -6)),
    "door":        (lambda: room(door_open=True), ((1.6, 1.2, 1.4), (-3.5, -1.2, 1.3), 18, 4)),
    "reddoor":     (lambda: room(red=True), ((1.8, 1.4, 1.5), (-3.5, -1.2, 1.4), 18, -4)),
    "parking":     (lambda: parking(), ((-3.2, -6.5, 1.4), (0, 2, 1.3), 22, -3)),
    "dash":        (lambda: car_interior(), ((0, -.7, 1.45), (0, 1.6, 1.25), 18, 0)),
    "rearview":    (lambda: car_interior(), ((.05, .55, 1.6), (0, 1.41, 1.78), 22, -4)),
}


def main(which):
    os.makedirs(OUT, exist_ok=True)
    for key, (build, (loc, tgt, lens, roll)) in SCN.items():
        if which and key not in which:
            continue
        reset(RES[0], RES[1], pct=100, samples=SAMPLES)
        g = build()
        camera(loc, tgt, lens, roll)
        if key in ("mirror", "rearview"):
            export_rect(g, key)
        render(os.path.join(OUT, f"{key}.png"))
        print("done", key, flush=True)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--"]
    if "--list" in args:
        print(" ".join(SCN))
        sys.exit()
    bad = [a for a in args if a not in SCN]
    if bad:
        raise SystemExit(f"unknown room(s) {bad}; rooms: {' '.join(SCN)}")
    main(args or None)
