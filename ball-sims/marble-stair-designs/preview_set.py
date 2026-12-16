#!/usr/bin/env python3
"""Previews a design's empty set as the video will look (tile glow and gradients included) at 540x960 in ~30 s, to
try cameras, gradients and studio colours. Renders one picture per gradient in the design's ROUND_PALETTES (or the
--palettes you list) side by side.

    python3 preview_set.py spiral_ring                            # -> build/previews/spiral_ring.png
    python3 preview_set.py zigzag --palettes ice,neon --look=0,0.25,0.3 --tag grey
    CAM_EL=40 python3 preview_set.py zigzag --tag el40
"""
import argparse
import importlib
import os
import subprocess
import sys

os.environ.setdefault("MARBLE_RES", "540x960")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "marble-raytrace-kit"))

ap = argparse.ArgumentParser()
ap.add_argument("design")
ap.add_argument("--samples", default="9,16")
ap.add_argument("--tag", default="")
ap.add_argument("--palettes", default="", help="comma-separated gradient names (default: the design's rounds)")
ap.add_argument("--look", default="", help="hue,sat,bright to try instead of the design's LOOK")
args = ap.parse_args()

import numpy as np
import look
import designs
LOOK = designs.look_of(args.design)
if args.look:
    LOOK = dict(zip(("hue", "sat", "bright"), (float(v) for v in args.look.split(","))))
look.set_hue(LOOK.get("hue", 0.0), LOOK.get("sat", 1.0), LOOK.get("bright", 1.0))
D = importlib.import_module("designs." + args.design)
designs.sync_look(D)
import tracers
import compositor as C
import palette
from PIL import Image

out = os.path.join(HERE, "build", "previews")
os.makedirs(out, exist_ok=True)
ns, na = (int(v) for v in args.samples.split(","))
name = args.design + (("_" + args.tag) if args.tag else "")
binary = tracers.build("meshtrace", os.path.join(HERE, "build"))
prefixes = []
for alb, sfx in ((palette.WHITE, "w"), (0.0, "b")):
    mesh = os.path.join(out, f"{name}_{sfx}_mesh.bin")
    scene = os.path.join(out, f"{name}_{sfx}_scene.txt")
    D.build_mesh(tile_alb=(alb, alb, alb)).write(mesh)
    D.write_scene(scene, os.path.basename(mesh), 2 * D.W, 2 * D.H, ns, na)
    prefixes.append(os.path.join(out, f"{name}_{sfx}"))
    subprocess.run([binary, scene, prefixes[-1]], check=True, stdout=subprocess.DEVNULL, cwd=out)
C.configure(D)
names = args.palettes.split(",") if args.palettes else list(D.ROUND_PALETTES)
pics = []
for pal in names:
    if hasattr(D, "part_state"):            # rainbow_bands: --palettes 0,3,7 shows that many bands painted
        colors = lambda t, n=(int(pal) if pal.isdigit() else D.NBANDS): D.part_state(n)
    else:
        colors = palette.Repaint(D, [pal], [np.full(D.T, -1.0)])
    glows = [dict(oid=D.OID_TILE0 + k, col=colors(0)[k], events=[], hold=[(-1.0, 9.0)]) for k in range(D.T)]
    comp = palette.PaletteCompositor(prefixes[0], prefixes[1], [g["oid"] for g in glows], colors,
                                     np.zeros((1, 0, 3)), np.zeros((1, 0), bool), [], glows,
                                     env_fn=lambda *a: None, hold_level=D.BASE_GLOW,
                                     paint=getattr(D, "PAINT", ()))
    pics.append(comp.render(0))
sheet = np.concatenate(pics, axis=1)
Image.fromarray(sheet).save(os.path.join(out, name + ".png"))
for f in os.listdir(out):
    if f.startswith(name + "_") and f.endswith((".f32", ".u8", ".ppm", ".sha", ".bin", ".txt")):
        os.remove(os.path.join(out, f))
print(os.path.join(out, name + ".png"))
