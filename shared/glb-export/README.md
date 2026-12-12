# glb-export

Builds the repo's 3D props and saves each one as a `.glb` (binary glTF) in the prop's own `3d/` folder, so people can turn the models around in the props dashboard or open them in any glTF viewer or 3D app. Low-poly props are written straight from their numpy meshes. Blender props have their procedural materials baked into vertex colours with Cycles first, because glTF can't hold Blender's node materials. gltfpack then simplifies and quantises everything. For new, reusable 3D models to build sets from, use `../3d-models`; this tool covers the props that already exist.

![preview](preview.png)

The preview shows 12 of the first 16 models in Google's model-viewer 3.5.0, the viewer the dashboard uses.

**Used in:** the 3D view of the props dashboard (`docs/`), which lists every `.glb` in the repo.

Verified before committing:
- **Fresh clone of this branch:** `python3 export_models.py` wrote all 15 bpy and numpy models in 2 min 22 s on a 2-core cloud session. That includes the first builds of the griffin and dragon meshes. `xvfb-run -a blender -b -noaudio --python export_models.py -- robin` wrote the robin with Blender 4.0.2 in under 2 s.
- **Repeatable:** 14 of the 16 files came out byte for byte the same as the committed ones. The two dragons came out the same size, with different bytes.
- **Viewer:** every model loads in model-viewer 3.5.0 (headless Chrome, SwiftShader) with no console errors. Dragging turns them.
- **Round trip:** the packed files import back into bpy 5.3 and Blender 4.0.2 with their vertex colours and true sizes: the hooded man is 1.83 m tall and the robin 8 cm.
- **Marble Pop set (Dec 12 2026):** `python3 export_models.py black-balls-treadmill` wrote the treadmill set of `ball-sims/marble-black-balls`, packed by gltfpack.
- **Marble Pop sets (Dec 6 2026):** `python3 export_models.py <name>` wrote `triple-stairs`, `wide-staircase`, `thin-staircase`, `red-light-green-light-3`, `calliope` and `chords-keyboard` one at a time, quantised by gltfpack (`npm i -g gltfpack`), so their sizes in the table are packed sizes.
- **Marble Pop sets (Dec 5 2026):** `python3 export_models.py falling-sort-rack pipe-organ bell-cannon pythagoras-board red-light-green-light-2 states-of-matter-tank` wrote the six sets from their props' `scene.build_mesh()` (the meshes the path tracer renders) in 1.3 s, and a second run wrote the same bytes. They are in the tracer's units (a marble's radius is 1), with Y up and see-through glass.

## Files
- `export_models.py` is the list of models and the command line.
  - `MODELS` maps each name to its prop, its builder, and what it needs.
  - Settings, overridable where noted:
    - `OUT_ROOT` (`GLB_OUT_ROOT`, default the repo)
    - `MAX_TRIS` (`GLB_MAX_TRIS`, 60000 per Blender model)
    - `YAW`: 30°, how far the creatures turn from facing the camera
    - `WING_FOLD`: 0.8, the adult griffin's wings
    - `WING_DROOP`: 0.35 rad, the pigeon's wings
    - `CHUTE_KEEP`: 14 units of the marble sets' 60-unit feeder chute
- `glb.py` writes a `.glb` from numpy, with no other dependency.
  - `write(path, meshes, up='z')`: meshes are dicts of `pos`, `nrm` (optional), `col` (linear RGB, per vertex or one colour), `idx` (optional), `rough`, `metal`, `emit` and `alpha`. It converts Z up to glTF's Y up, centres the model and stands it on the ground.
  - `from_items(parts, items)`: a lowpoly-gl scene, meaning meshkit parts plus the renderer's `(mesh, matrix, material)` items, with `tint` and `emit` applied.
  - `from_parts(parts, names, offsets)`: meshkit parts as they are.
  - `triangles(path)`, and `pack(path)`, which runs gltfpack.
- `bake.py` writes a `.glb` from Blender. It works in bpy 5.3 and in Blender 4.0.
  - `renderable()`: the visible mesh-like objects of the scene.
  - `export(objs, path, max_tris)`, which runs these steps:
    - `realize`: applies modifiers, pose and curve deform, and unparents.
    - `flatten_materials`: metal 0, transmission 0, alpha 1.
    - `bake_colors`: the diffuse colour pass into a colour attribute.
    - `join`: one mesh with one material that reads the attribute.
    - Blender's glTF exporter, then gltfpack.
- `style.json`: the output conventions, bake settings, poses, and every model's triangles and size.
- `preview.png`: the sheet above.

| Model | Prop | Triangles | Size | Made from |
|---|---|---|---|---|
| `hooded-man` | `kids-songs/hooded-man` | 3,255 | 148 KB | `out/man.npz` in the `rest` pose (`man.items`) |
| `pigeon`, `saucer`, `jet`, `car`, `protesters` | `kids-songs/lowpoly-sets` | 268–916 | 12–39 KB | `preview.pieces()`, in its colours |
| `liner` | `kids-songs/titanic-switch` | 6,762 | 252 KB | `build_sets.liner_parts()`, without the smoke and the gash |
| `warship` | `kids-songs/philadelphia-experiment` | 1,886 | 66 KB | `build_sets.ship()`, lights and coils glowing, without the field lines and hull number |
| `avenger` | `kids-songs/bermuda-triangle` | 316 | 14 KB | `kit_vehicles.avenger()` in the episode's colours |
| `rainbow-stairs` | `ball-sims/marble-stairs-song` | 324 | 14 KB | `scene.boxes()` |
| `twin-stairs` | `ball-sims/marble-twin-stairs` | 828 | 32 KB | `scene.boxes()` |
| `spiral-staircase` | `ball-sims/marble-stair-designs` | 3,054 | 291 KB | `designs/spiral_ring.build_mesh()` in its first gradient, drop tube trimmed, glass see-through |
| `zigzag-staircase` | `ball-sims/marble-stair-designs` | 1,584 | 152 KB | `designs/zigzag.build_mesh()` in its first gradient, chute trimmed, glass see-through |
| `griffin-adult`, `griffin-chick` | `animal-docs/griffin` | 60,000 each | 826–867 KB | `Griffin` standing (no tail tuft), `Chick` (no down) |
| `western-dragon`, `chinese-dragon` | `animal-docs/dragons` | 60,000 each | 830 KB each | `build_w()` with `w_idle`, and `CB.build()` on an S-shaped path |
| `robin` | `animal-docs/robin` | 22,098 | 329 KB | `bird.build_robin()` (Blender 4.0) |
| `falling-sort-rack` | `ball-sims/marble-falling-sort` | 2,798 | 266 KB | `scene.build_mesh(("A", "B"))`, both shelves in |
| `pipe-organ` | `ball-sims/marble-pipe-organ` | 9,160 | 863 KB | `scene.build_mesh()`, the jar see-through |
| `bell-cannon` | `ball-sims/marble-bell-cannon` | 28,652 | 2692 KB | `scene.build_mesh()`, with the Marble Pop jar on the arch |
| `pythagoras-board` | `ball-sims/marble-pythagoras` | 422 | 45 KB | `scene.build_mesh()` |
| `red-light-green-light-2` | `ball-sims/marble-red-light-green-light` | 2,046 | 197 KB | `scene.build_mesh()` with `EPISODE=mountain-king` |
| `states-of-matter-tank` | `ball-sims/marble-states-of-matter` | 7,664 | 725 KB | `scene.build_mesh()`: the glass tank on its heater, with the thermometer |
| `triple-stairs` | `ball-sims/marble-triple-stairs` | 1,212 | 46 KB | `scene.boxes()` |
| `wide-staircase` | `ball-sims/marble-stair-designs` | 576 | 22 KB | `designs/wide.build_mesh()` in its first gradient, ramp trimmed |
| `thin-staircase` | `ball-sims/marble-stair-designs` | 12,618 | 284 KB | `designs/thin.build_mesh()` in its first gradient, chute trimmed, the jar see-through |
| `red-light-green-light-3` | `ball-sims/marble-red-light-green-light` | 16,060 | 387 KB | `scene.build_mesh()` with `EPISODE=yellow-light` (the three-lamp light) |
| `calliope` | `ball-sims/marble-calliope` | 26,092 | 602 KB | `scene.build_mesh()`: the wagon, eight whistles and the Marble Pop jar |
| `chords-keyboard` | `ball-sims/marble-chords` | 14,860 | 360 KB | `scene.build_mesh()`: the 17-key keyboard and the Marble Pop jar |
| `black-balls-treadmill` | `ball-sims/marble-black-balls` | 2,916 | 111 KB | `scene.boxes()`: the walnut platform, rails, apron, shelf and pads, and 30 rows of tiles with ten holes |

The first 24 came to 9.8 MB; the six of Dec 6 add 1.7 MB. The xylophone ramp's own `xylophone-ramp.glb` is written by that prop's `build_set.py`, not by this tool.

## Reuse
```bash
npm i -g gltfpack@1.3.0                     # or set GLTFPACK=/path/to/gltfpack
python3 export_models.py --list
python3 export_models.py                    # everything but the robin (bpy 5.3 for the creatures and the hooded man)
python3 export_models.py pigeon liner       # just these
python3 export_models.py spiral-staircase zigzag-staircase   # the marble-stair-designs sets (numpy, no gltfpack needed)
xvfb-run -a blender -b -noaudio --python export_models.py -- robin    # Blender 4.0, with numpy in its Python
GLB_OUT_ROOT=/tmp/glb GLB_MAX_TRIS=30000 python3 export_models.py griffin-chick
```
To add a model, write a builder `fn(name, prop)` that saves to `out_path(prop, name)`, then add it to `MODELS`:
```python
glb.write(path, [dict(name='box', pos=P, col=(0.8, 0.2, 0.1))])     # numpy: Z up, facing -Y
glb.write(path, glb.from_items(meshkit.load(npz), items))            # a lowpoly-gl scene
bake.export(bake.renderable(), path, max_tris=MAX_TRIS)            # Blender: build and pose the scene first
```

## Gotchas
- **Use `3d/`, not `models/`:** many props gitignore `models/` for voice weights.
- **gltfpack:** without it the Blender models are written unsimplified, at about 3–8 times the size.
- **Blender 4.0 bakes black** unless the scene's bake passes are set. The operator's `pass_filter` is ignored there, so `bake_colors` sets `use_pass_color` on the scene.
- **One colour per vertex:** fine patterns such as feather cells, Voronoi scales and stripes blur. A higher `GLB_MAX_TRIS` keeps more of them.
- **Metal and glass** are baked as their base colour and exported matte (roughness 0.6).
- **The colour attribute:** the exporter writes the mesh's render colour attribute. The robin's wing meshes carry three of their own (`fcol`, `fedge`, `ftip`, with the render index on `fcol`), so `export` deletes every other colour attribute after joining.
- **The pigeon's wings:** `pigeon()` builds them around their pivot already and `add(..., pivot=)` subtracts the pivot again, so `lowpoly-sets/preview.py` draws them at the feet. The export puts them back at the shoulders, folded down 0.35 rad.
- **Rotated marble boxes** (the chute) are given relative to their pivot, as `boxtrace.c` reads them. Rotate first, then add the pivot.

## What it can't do
- Each model is one static, posed mesh: there are no rigs, animation or textures.
- Hair, particles, volumes, Blender lights and cameras are left out. The griffin chick is bald without its down.
- Not covered yet: `cliff-nest-set`, `marble-spiral-round` (meshtrace meshes), `marble-song-battle` (a Blender 4.0 scene), a vertex-coloured `xylophone-ramp`, the `ballhead-3d` sets and the `conspiracy-kit` room. The Blender rooms of `escape-room-set` and `wax-museum-set` ship as images, and the 2D looks have no geometry.

## Dependencies (tested)
- Python 3.13.18 and numpy 2.5.3
- bpy 5.3.0 (pip) for the Blender creatures and the hooded man's first mesh build
- Blender 4.0.2 (Ubuntu apt) with `python3-numpy` 1.26.4, for the robin
- gltfpack 1.3.0 (npm)
- Viewed with @google/model-viewer 3.5.0 in Google Chrome
