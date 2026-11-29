"""Imports every .glb listed in catalog.json into Blender (bpy as a Python module) and checks it against the model
it was built from: the importer runs without errors, each part with geometry is one mesh object, the materials
match, the anchor and socket empties are there, and the world-space bounds in Blender (Z up) match the model's to
0.5 mm.

    python3 test_blender.py                   # every file, ~15 s
    python3 test_blender.py --only crown,safe
"""
import argparse
import json
import logging
import os
import sys
import time

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
LOG_LEVEL = int(os.environ.get("GLTF_LOG", 30))   # lowest importer message shown; 20 shows its INFO lines
logging.getLogger("glTFImporter").addFilter(lambda r: r.levelno >= LOG_LEVEL)
sys.path.insert(0, HERE)
import models3d as M3  # noqa: E402

TOL = float(os.environ.get("TOL", 5e-4))


def files(only=None):
    with open(os.path.join(HERE, "catalog.json")) as f:
        cat = json.load(f)
    for name, e in cat["models"].items():
        if only and name not in only:
            continue
        yield name, {}, e["file"]
        for v in e["variants"].values():
            yield name, v["params"], v["file"]


def base_name(s):
    head, dot, tail = s.rpartition(".")
    return head if dot and tail.isdigit() else s


def check(name, params, rel):
    m = M3.build(name, **params)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.join(HERE, rel))
    bpy.context.view_layer.update()
    obs = list(bpy.data.objects)
    meshes = [o for o in obs if o.type == "MESH"]
    bad = []
    want = sorted(n for n, p in m.parts.items() if p.mesh_count())
    got = sorted(base_name(o.name) for o in meshes)
    if got != want:
        bad.append(f"mesh objects {got} != parts {want}")
    mats = sorted({base_name(s.material.name) for o in meshes for s in o.material_slots if s.material})
    if mats != sorted(m.materials()):
        bad.append(f"materials {mats} != {sorted(m.materials())}")
    names = {base_name(o.name) for o in obs}
    for k in m.anchors:
        if f"anchor_{k}" not in names:
            bad.append(f"no anchor_{k}")
    for s in m.sockets:
        if f"socket_{s['name']}" not in names:
            bad.append(f"no socket_{s['name']}")
    pts = []
    tris = 0
    for o in meshes:
        mw = np.array(o.matrix_world)
        v = np.array([x.co for x in o.data.vertices], float)
        if len(v):
            pts.append(v @ mw[:3, :3].T + mw[:3, 3])
        tris += len(o.data.polygons)
    lo, hi = m.bounds()
    if pts:
        p = np.concatenate(pts)
        err = max(np.abs(p.min(0) - lo).max(), np.abs(p.max(0) - hi).max())
    else:
        err = float("inf")
    if err > TOL:
        bad.append(f"bounds off by {err * 1000:.2f} mm")
    if tris != m.tri_count():
        bad.append(f"{tris} triangles, model has {m.tri_count()}")
    return bad, err


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", help="comma-separated model names")
    a = ap.parse_args()
    only = set(a.only.split(",")) if a.only else None
    t0 = time.time()
    n = fails = 0
    worst = 0.0
    for name, params, rel in files(only):
        n += 1
        try:
            bad, err = check(name, params, rel)
        except Exception as e:  # noqa: BLE001
            bad, err = [f"import failed: {e}"], float("inf")
        worst = max(worst, err)
        if bad:
            fails += 1
            print(f"FAIL {rel}: " + "; ".join(bad))
    print(f"{n} files imported into Blender {bpy.app.version_string}: {n - fails} ok, {fails} failed, "
          f"largest bounds error {worst * 1000:.3f} mm, {time.time() - t0:.0f} s")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
