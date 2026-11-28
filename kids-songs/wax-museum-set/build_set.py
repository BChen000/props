"""wax-museum-set: the 9 Blender rooms of The Wax Museum, an old wax museum with a green gallery of spotlit pedestals.

Rooms: gallery, pedestals, pairs, dark, door, office, booth, workshop, entrance.
The gallery is one scene seen four ways (down the hall, at the pedestals, at a pair of pedestals, lights off) and lit
four ways (night, dark, the back door, morning); plus the curator's office, the guard's monitor booth, the back-room
workshop and the sunlit entrance.

  python build_set.py                       -> renders every room into assets/ at 1080x1920, 14 samples
  python build_set.py gallery office        -> only those rooms
  RES=540x960 SAMPLES=8 python build_set.py gallery  -> a quick draft into out/ (any other size or sample count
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

def gallery(mode="night"):
    floor = mat("mf", (.5, .48, .45), .25, checker=((.6, .58, .55), (.12, .1, .1), 10))
    wall = mat("gw", (.08, .2, .16), .7, noise=5); trim = mat("gt", (.95, .7, .25), .3, metal=.85)
    ceil = mat("gc", (.06, .05, .05), .8); vel = mat("vel", (.5, .02, .05), .8)
    box((0, 4, 0), (7, 16, .1), floor); box((0, 4, 4.6), (7, 16, .1), ceil)
    box((-3.3, 4, 2.3), (.2, 16, 4.6), wall); box((3.3, 4, 2.3), (.2, 16, 4.6), wall); box((0, 11.5, 2.3), (7, .2, 4.6), wall)
    for side in (-1, 1):
        for y in (0, 3, 6, 9):
            box((side * 3.18, y, 2.6), (.05, 1.4, 1.1), trim, .02)
            box((side * 3.15, y, 2.6), (.03, 1.2, .9), mat(f"pt{side}{y}", [(.5, .2, .1), (.15, .25, .45), (.4, .35, .1), (.3, .1, .3)][(y // 3) % 4], .7))
        for y in (1.5, 4.5, 7.5):
            cyl((side * 2.2, y, .35), .55, .7, mat("ped", (.85, .82, .78), .4), verts=40); cyl((side * 2.2, y, .72), .6, .06, trim)
            for yy in (y - .9, y + .9): cyl((side * 1.4, yy, .5), .04, 1.0, trim); sph((side * 1.4, yy, 1.02), .07, trim)
            box((side * 1.4, y, .85), (.04, 1.8, .06), vel, 0)
            if mode != "dark":
                l = light('SPOT', (side * 1.6, y, 4.4), 220 if mode == "night" else 120, (1, .85, .6), .2); l.rotation_euler = ((Vector((side * 2.2, y, 1.2)) - l.location).to_track_quat('-Z', 'Y').to_euler()); l.data.spot_size = math.radians(35); l.data.spot_blend = .4
    # back door
    dm = mat("bd", (.25, .12, .06), .5, noise=8); box((0, 11.38, 1.2), (1.3, .06, 2.4), dm); box((0, 11.36, 2.5), (1.5, .08, .12), trim); sph((.45, 11.3, 1.15), .06, trim)
    if mode == "door": light('POINT', (0, 10.6, 2.9), 60, (1, .3, .2), .3)
    # chandelier
    for a in range(6): sph((math.cos(a) * .5, 4 + math.sin(a) * .5, 4.0), .08, mat("cb", (1, .85, .5), emit=(1, .8, .4), estr=15 if mode != "dark" else 2))
    if mode == "night": light('POINT', (0, 4, 3.8), 120, (1, .7, .4), .6); light('AREA', (0, -3, 3), 80, (.4, .45, 1), 4, (math.radians(55), 0, 0))
    elif mode == "dark": light('POINT', (0, 4, 3.8), 15, (.4, .5, 1), .6); light('AREA', (0, -3, 3), 25, (.3, .35, .9), 4, (math.radians(55), 0, 0))
    elif mode == "door": light('POINT', (0, 4, 3.8), 40, (.6, .5, 1), .6); light('AREA', (0, -3, 3), 30, (.3, .35, .9), 4, (math.radians(55), 0, 0))
    elif mode == "morning":
        light('POINT', (0, 4, 3.8), 200, (1, .9, .75), .6); light('AREA', (0, -3, 3), 300, (1, .95, .85), 5, (math.radians(55), 0, 0))

def office():
    wall = mat("ow", (.32, .2, .1), .6, noise=8); floor = mat("of", (.25, .12, .06), .4, checker=((.3, .15, .07), (.2, .1, .05), 12))
    box((0, 0, 0), (8, 8, .1), floor); box((0, 3.2, 2), (8, .2, 4), wall); box((-3.2, 0, 2), (.2, 8, 4), wall); box((3.2, 0, 2), (.2, 8, 4), wall)
    wood = mat("dw", (.3, .14, .06), .4, noise=14); trim = mat("ot", (.9, .65, .2), .3, metal=.8)
    box((0, 1.2, .45), (2.6, 1.1, .9), wood, .03); box((0, 1.2, .93), (2.7, 1.2, .06), mat("lt", (.1, .25, .12), .6))
    cyl((.8, 1.3, 1.25), .03, .6, trim); box((.8, 1.3, 1.6), (.5, .25, .12), mat("gl", (.1, .6, .2), .2, emit=(.2, .9, .3), estr=1)); light('POINT', (.8, 1.2, 1.45), 60, (1, .85, .5), .1)
    for i in range(3):
        box((-2.2 + i * 2.2, 3.0, 1.9), (1.8, .4, 3.4), wood)
        for z in (.7, 1.5, 2.3, 3.1): box((-2.2 + i * 2.2, 2.85, z), (1.7, .3, .04), trim)
    rnd = random.Random(2)
    for i in range(30):
        x = -3 + rnd.random() * 6; z = rnd.choice((.85, 1.65, 2.45)); sph((x, 2.85, z + .14), .1 + rnd.random() * .05, mat(f"wh{i}", (.92, .85, .75), .3))
    light('AREA', (0, -2, 3.5), 60, (.6, .5, 1), 3, (math.radians(50), 0, 0)); light('POINT', (-2, 2, 3), 40, (1, .6, .3), .4)

def booth():
    wall = mat("bw", (.12, .14, .18), .7); floor = mat("bf", (.1, .1, .12), .6)
    box((0, 0, 0), (8, 8, .1), floor); box((0, 2.4, 2), (8, .2, 4), wall); box((-2.6, 0, 2), (.2, 8, 4), wall)
    desk = mat("dk", (.2, .2, .22), .4); box((0, 1.6, .45), (3.6, 1.2, .9), desk, .02)
    scr = mat("scr", (.1, .3, .2), emit=(.3, .8, .5), estr=2.5)
    for i in range(3):
        for j in range(2): box((-1.1 + i * 1.1, 2.2, 1.4 + j * .75), (1.0, .08, .65), scr, .01)
    tv = mat("tv", (.9, .2, .2), emit=(.9, .3, .25), estr=4); box((2.2, 2.1, 2.6), (1.2, .1, .75), tv)
    light('POINT', (0, 1, 3), 30, (.5, .6, 1), .5); light('POINT', (0, 1.6, 1.5), 40, (.4, 1, .6), .3)

def workshop():
    wall = mat("ww", (.25, .22, .2), .8, noise=6); floor = mat("wf", (.15, .13, .12), .6, noise=20)
    box((0, 0, 0), (8, 8, .1), floor); box((0, 3, 2), (8, .2, 4), wall); box((-3, 0, 2), (.2, 8, 4), wall); box((3, 0, 2), (.2, 8, 4), wall)
    wood = mat("tw", (.35, .2, .1), .5, noise=12); box((0, 1.2, .5), (2.8, 1.2, .1), wood); [box((x, y, .25), (.1, .1, .5), wood) for x in (-1.3, 1.3) for y in (.7, 1.7)]
    cyl((0, 1.2, 3.6), .01, 1.4, mat("cord", (.05, .05, .05))); bpy.ops.mesh.primitive_cone_add(radius1=.4, depth=.3, location=(0, 1.2, 2.8)); bpy.context.object.data.materials.append(mat("shade", (.15, .3, .2), .4))
    light('SPOT', (0, 1.2, 2.55), 500, (1, .85, .6), .1).data.spot_size = math.radians(80); light('POINT', (0, 0, 3.2), 60, (1, .7, .45), .5)
    rnd = random.Random(5); wax = mat("wx", (.92, .82, .72), .25)
    for i in range(18): sph((-2.6 + (i % 9) * .65, 2.75, 1.4 + (i // 9) * .8), .18, wax)
    for z in (1.1, 1.9): box((0, 2.8, z), (5.8, .4, .05), wood)
    box((-2.0, 2.7, .6), (.8, .4, 1.2), wood); light('AREA', (0, -2, 3), 90, (.5, .5, 1), 3, (math.radians(50), 0, 0))

def entrance():
    floor = mat("ef", (.6, .58, .55), .25, checker=((.7, .68, .65), (.2, .18, .17), 10)); wall = mat("ew", (.6, .5, .4), .7, noise=5); trim = mat("et", (.95, .7, .25), .3, metal=.85)
    box((0, 0, 0), (9, 9, .1), floor); box((0, 3.4, 2.5), (9, .2, 5), wall); box((-3.5, 0, 2.5), (.2, 9, 5), wall); box((3.5, 0, 2.5), (.2, 9, 5), wall)
    day = mat("day", (1, 1, 1), emit=(1, .95, .85), estr=12); box((0, 3.32, 1.6), (2.2, .05, 3.2), day)
    dm = mat("ed", (.3, .15, .07), .5); box((-1.4, 3.0, 1.6), (.08, 1.1, 3.2), dm, rot=(0, 0, math.radians(30))); box((1.4, 3.0, 1.6), (.08, 1.1, 3.2), dm, rot=(0, 0, math.radians(-30)))
    box((0, 3.3, 3.4), (2.6, .1, .2), trim); text("MUSEUM OF WAX", (0, 3.25, 3.9), .3, trim)
    cyl((1.8, 1.5, .35), .55, .7, mat("ped2", (.85, .82, .78), .4)); cyl((1.8, 1.5, .72), .6, .06, trim)
    light('AREA', (0, 2.5, 2), 400, (1, .95, .85), 2.5, (math.radians(-80), 0, 0)); light('AREA', (0, -3, 4), 200, (1, .9, .8), 5, (math.radians(50), 0, 0))

SCN = {
 "gallery":    (lambda: gallery("night"), ((0, -3.0, 1.7), (0, 8, 1.4), 18, 0)),
 "pedestals":  (lambda: gallery("night"), ((-.6, -.6, 1.8), (2.2, 3.0, 1.2), 20, 5)),
 "pairs":      (lambda: gallery("night"), ((.5, -.5, 1.6), (-2.2, 3.6, 1.2), 20, -4)),
 "dark":       (lambda: gallery("dark"), ((.8, -2.4, 1.6), (-.6, 8, 1.3), 18, -6)),
 "door":       (lambda: gallery("door"), ((0, 1.0, 1.5), (0, 11.4, 1.4), 20, 3)),
 "office":     (lambda: office(), ((0, -2.4, 1.6), (0, 2.4, 1.2), 20, -3)),
 "booth":      (lambda: booth(), ((-.6, -1.2, 1.6), (.6, 2.2, 1.9), 20, 4)),
 "workshop":   (lambda: workshop(), ((.6, -2.0, 2.2), (0, 1.6, .8), 20, -5)),
 "entrance":   (lambda: entrance(), ((-1.6, -2.6, 1.5), (.8, 2.6, 1.5), 18, 3)),
}


def main(which):
    os.makedirs(OUT, exist_ok=True)
    for key, (build, (loc, tgt, lens, roll)) in SCN.items():
        if which and key not in which:
            continue
        reset(RES[0], RES[1], pct=100, samples=SAMPLES)
        g = build()
        camera(loc, tgt, lens, roll)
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
