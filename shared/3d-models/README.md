# 3d-models

119 procedural 3D models as .glb files that Blender imports directly: a wooden marble-run kit and Marble Pop game pieces, a detective's office, a street, a home, nature and rewards. They're built in numpy, so making or changing one needs no Blender, and `build.py` rebuilds every file byte for byte. All models share one set of conventions: metres, Z up, the front facing -Y, the origin at the bottom centre, and one material library, so props from different packs match in one scene. Each model is a set of parts at their pivots, so drawers slide, lids lift, clock hands turn and a marble buddy's pupils look around. Models also carry named anchors (where the lamp's bulb is, where a hat sits on a head). Track pieces add sockets and the marble's centre line.

![preview](preview.png)

**Used in:** made in Nov 2026 for future 3D animations on any channel (Marble Pop's 3D marble Shorts, the detective look of Story Time with Kenji's 3D episodes); not in a posted video yet. Verified:
- **glTF:** all 147 files (119 models + 28 variants) pass the Khronos glTF validator (2.0.0-dev.3.10) with 0 errors and 0 warnings.
- **Blender:** `python3 test_blender.py` imports all 147 into Blender 5.3 (bpy) in 15 s. Each one has one object per part, the right materials and every anchor and socket. Its triangles equal the model's, and its bounds in Blender equal the model's (largest difference 0.000 mm).
- **Cycles:** `python3 blender_demo.py` renders the two stills below in 1.5 min on 2 cores. Its follow-path check puts a marble's centre exactly on the run's path (0.00 mm off at the halfway frame).
- **Rebuild:** `python3 build.py --check` rebuilds all 147 files and gets the same bytes.
- **Snippets:** every snippet under Reuse was run: the lamp sits on the desk's `top_center` anchor, a drawer moved 0.25 m slides out of the front, and a turned desk's anchors turn with it.
- **Other renderers:** every pack's contact sheet was rendered with `../lowpoly-gl` and checked by eye. One marble run was also written with `adapters.write_meshtrace` and rendered by `../../ball-sims/marble-raytrace-kit/meshtrace.c` (a 270×480 test G-buffer, every material's object id in frame).

![Blender](assets/blender_demo.png)

*Cycles in Blender 5.3, from the .glb files (`blender_demo.py`): the marble run with its 12 marbles and one more on `follow_path`, and the detective's corner, lit by the banker's lamp and a spot through the blinds.*

## Files
- `models3d/`: the library (`import models3d as M3`)
  - `core.py`: `Mesh` and its shapes. These include boxes, rounded boxes, cylinders, spheres, lathes, lofts and sweeps, extrusions of outlines with holes (earcut), 3D text from matplotlib's built-in glyph outlines (no font files) and puffy inflated shapes.
  - `materials.py`: 103 named PBR materials, Marble Pop's eight team colours, the rainbow-tile colours and the crown colours; `mat("name", color=..., name=...)` makes a variant
  - `model.py`: `Model` (parts with pivots, parents and motions; anchors; sockets; path), the registry, `build(name, **options)`, `names(pack)` and `packs()`
  - `gltf.py`: the .glb writer and reader
  - `adapters.py`: `lowpoly_parts` / `lowpoly_items` for `../lowpoly-gl`, and `write_meshtrace` for the marble path tracer
  - `shapes.py`: shared furniture parts (frames, pulls, knobs, legs, casters, cords, screw heads)
  - the packs: `marble.py` (38 models, with `assemble()` and `blocks()`), `detective.py` (29), `street.py` (15), `home.py` (16), `nature.py` (9), `rewards.py` (12)
- `build.py`: exports every model (`assets/glb/<pack>/<name>.glb` plus variants) and writes `catalog.json`, `MODELS.md`, `style.json`, the contact sheets and `preview.png`
- `sheet.py`: contact sheets with `../lowpoly-gl`
- `blender_import.py`: Blender helpers: `load()`, `find()`, `anchor()`, `path_curve()`, `follow_path()` and `add_grain()`
- `test_blender.py`: the import check above
- `blender_demo.py`: the two Cycles stills (into `build/blender/`)
- `catalog.json`: every model's file, size, bounds, triangles, parts (pivot, parent, materials, motion), materials, anchors, sockets and options
- `MODELS.md`: every model with its size, options, moving parts and anchors, pack by pack (generated)
- `assets/glb/`: the 147 .glb files, 13.7 MB in all; the largest is `detective_desk_set` (1.2 MB, 38k triangles)
- `assets/sheets/<pack>.png`: a contact sheet per pack; `assets/blender_demo.png`: the Cycles stills
- `style.json`: the conventions, the marble kit's measurements, the colours, every material and the sheet camera (generated)

## Reuse
```bash
./setup.sh 3d-models          # numpy, scipy, matplotlib, mapbox-earcut, Pillow, moderngl, OpenCV; --bpy adds bpy 5.3
cd shared/3d-models
python3 build.py              # everything, about 1 min on 2 cores (--glb: files, catalog, MODELS.md, style.json only)
python3 build.py --check      # rebuild in a temp folder and compare byte for byte
python3 test_blender.py       # import every .glb into bpy and compare with the model
python3 blender_demo.py       # two Cycles stills in build/blender/ (RES=270x480 SAMPLES=8 for a 10 s draft)
```
**In Blender** (bpy, or Blender's own Python console; the files also open with File > Import > glTF 2.0):
```python
import sys; sys.path.insert(0, "/path/to/props/shared/3d-models")    # needs only bpy (and Blender's numpy)
import blender_import as BI
desk = BI.load("office_desk")                                          # returns the model's root, an empty
BI.load("bankers_lamp", location=BI.anchor(desk, "top_center"), turn_deg=-20)
BI.find(desk, "drawer_r1").location.y -= 0.25                          # pull a drawer out (it slides along -Y)
BI.load("marble", variant="blue")                                      # variant files: see MODELS.md
curve = BI.path_curve("marble_run_demo")                               # the marble's centre line as a curve
BI.follow_path(BI.load("marble", variant="yellow"), curve, 1, 240)     # moves along the path in frames 1-240
```
**In Python, without Blender:** build, change and export models.
```python
import sys; sys.path.insert(0, "props/shared/3d-models")
import models3d as M3
M3.names("detective")                                                  # what's in a pack (MODELS.md lists them all)
M3.build("office_desk", wood="wood_walnut").save_glb("build/walnut_desk.glb")
run = M3.marble.assemble(["start_hopper", ("straight", dict(length=0.3)), ("curve", dict(turn=-90)), "spiral",
                          "finish_cup"], marbles=6)                    # pieces snap together socket to socket
run.save_glb("build/my_run.glb")                                       # BI.load / BI.path_curve take .glb paths too
```
**With `../lowpoly-gl`** (the renderer of the 3D Story Time episodes, about 1 s a 1080×1920 frame on a CPU):
```python
import sys; sys.path[:0] = ["props/shared/3d-models", "props/shared/lowpoly-gl"]
import numpy as np, post, models3d as M3
from glr import Renderer, T
from models3d.adapters import lowpoly_parts, lowpoly_items
r, items = Renderer(540, 960), []
for m, world in [(M3.build("office_desk"), np.eye(4)), (M3.build("bankers_lamp"), T((0.4, 0.05, 0.7615)))]:
    parts, entries = lowpoly_parts(m, prefix=m.name + "/", smooth=False)    # smooth=False: every face shaded flat
    r.add_meshes(parts)
    items += lowpoly_items(m, entries, world=world, pose={"drawer_r1": T((0, -0.25, 0))})
img = r.render(items, dict(eye=(1.4, -3.6, 2.0), target=(0.1, 0, 0.55), fov=35),
               [dict(type="spot", pos=(0.6, -1.2, 2.6), dir=(-0.25, 0.45, -1), col=(1, .85, .6), energy=3, outer=50,
                     shadow=True)], dict(amb_top=(.08, .08, .1), amb_bot=(.02, .02, .025)))
frame = post.finish(img, dict(exposure=1.1, bloom=0.3, vignette=0.4))   # uint8 RGB
```
**With Marble Pop's path tracer:** `write_meshtrace([(model, world_4x4_or_None), ...], "mesh.bin")` writes the mesh file of `../../ball-sims/marble-raytrace-kit/meshtrace.c` (Y up, marble radius = 1, one object id per material) and returns `{material: object id}`. Write the scene header with that kit's `look.write_scene_header`, then add a `mesh mesh.bin` line; `../../ball-sims/marble-spiral-round/scene.py` shows the whole flow.

**A new model:** write a function in the pack it belongs to, decorated with `@model(name, pack, desc, tags, variants)`, that builds and returns a `Model`. Then run `python3 build.py` and look at the pack's sheet. Keyword arguments become its options, and `variants={"suffix": dict(...)}` exports extra files. Glass, emission and two-sided sheets come from the material.

## Gotchas
- **Axes:** the code and `catalog.json` are Z up; the .glb files are Y up, as glTF requires (x, z, -y). Blender's importer turns them back, so Blender sizes and positions equal the catalog's. three.js, Godot and Unity read glTF's Y up natively.
- **Origins:** the origin is the bottom centre, except where a description says otherwise. Wall pieces (`window_blinds`, `office_door`, `wall_clock`, `wall_poster`, `picture_frame`) have their back on the wall at y = 0, and `brick_wall` has its face there. `hanging_bulb` hangs from its ceiling mount, and a track piece's origin is the floor under its `in` socket.
- **Real-world scale:** marbles are 16 mm (radius 8 mm), so a straight rail is 20 cm and the whole demo run is 56 cm across. Scale the root, not the parts, for close-ups.
- **The marble kit's track:** every rail descends at the kit's 7% grade. `assemble()` starts each piece where the last one ended, then lifts the whole run until its lowest point is on the floor, so a long run starts high. Its posts stand on the floor or on the track below.
- **Merged sets** (`detective_desk_set`, `marble_run_demo`, `block_tower_demo`) prefix part, anchor and socket names with the piece (`office_desk/drawer_l1`, `06_spiral/pole`).
- **Glass in Cycles:** with caustics off (the usual setting), a light behind glass doesn't shine through it. For the noir slat shadows, put the light between the window's glass and its blinds, as `blender_demo.py` does.
- **Wood grain comes from `blender_import.load()`.** It's a procedural ring texture in object space, so it doesn't follow every piece's length. The files themselves hold flat colours: three.js, lowpoly-gl and the path tracer show plain wood.
- **UVs:** only photos, labels, screens and posters have UVs (0 to 1), ready for your own images. Use generated or object coordinates for anything else.
- **The importer's log:** Blender's glTF importer prints INFO lines for every file. `blender_import` and `test_blender` hide them; `GLTF_LOG=20` shows them.
- **Generated files:** `catalog.json`, `MODELS.md`, `style.json`, the sheets and the preview come from the code. Change the model code and rerun `build.py`; don't edit them by hand.
- **Flat shading isn't low-poly:** `smooth=False` (and `sheet.py --flat`) shades every face flat, as the Story Time 3D episodes do. But most round parts here have dozens of segments, so the facets come out much finer than the chunky sets of those episodes.
- **Big models:** `marble_run_demo` (47k triangles), `block_tower_demo` (45k) and `detective_desk_set` (38k) are the heaviest. All are fine for Cycles and lowpoly-gl.

## What it can't do
- **No textures:** materials are flat PBR colours (plus the Blender grain). Photos, notes and posters are coloured cards with UVs, not pictures.
- **No characters or rigs:** parts move as rigid objects, and the only "character" is `marble_buddy`'s eyes.
- **No physics:** a track piece knows the marble's centre line, but not its speed, jumps or collisions. `follow_path` slides a marble at an even speed without rolling it, so a loop-the-loop needs real speed in the video.
- **No LODs and no game-engine tuning:** nothing was tested in three.js, Godot, Unity or Roblox, though the files are valid glTF.
- **Blender 4.0 untested:** only bpy 5.3 was tested, not the Blender 4.0 of the Wildlore stack.

## Dependencies (tested)
- Python 3.13, numpy 2.5.3, scipy 1.18.1, matplotlib 3.11.2 (text outlines), mapbox-earcut 2.1.0, Pillow 12.3.0
- sheets: moderngl 5.13.0 over EGL (Mesa llvmpipe), opencv-python-headless 5.0.0, via `../lowpoly-gl`
- Blender: bpy 5.3.0 (`./setup.sh 3d-models --bpy`)
- glTF checks: gltf-validator 2.0.0-dev.3.10 on Node 22 (`npm install gltf-validator`), optional
