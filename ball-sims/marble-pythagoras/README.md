# marble-pythagoras (explainer with no words)

One command for an explainer Short that shows the Pythagorean theorem with marbles and no words: a walnut board with a right triangle in the middle (sides 3, 4 and 5 marbles long, a brass mark in its square corner) and a square tray of marble cells on each side. Red marbles drop into the 3 × 3 tray and blue ones into the 4 × 4 tray, the empty 5 × 5 tray on the long side lights up gold, and then every marble hops over into it, the red ones into the corner by the red tray and the blue ones round them, until it's exactly full: 9 + 16 = 25. The rims pulse red, blue, then gold to a three-note fanfare. GJ asked for an educational Short "like" Marble Pop's "Compound Interest Explained with Marbles" but told through the visuals, not through text; this one needs no words at all. It renders on the CPU with `../marble-raytrace-kit`, with no Blender and no GPU.

![preview](preview.png)

**Used in:** "Pythagoras Explained With Marbles 📐" (Marble Pop, made Dec 5 2026; 16.90 s, 507 frames, 1080×1920, 30 fps, −13.0 LUFS; 25 marbles). Verified on a 2-core cloud session:
- `python3 make_video.py` path-traced the board, built the timeline, the marble lighting and the soundtrack, rendered the frames in two workers, muxed and made the thumbnail (frame 292) in 7 min 37 s (the board's trace took 2 min 21 s of that).
- `python3 timeline.py` reports 0 frames where two marbles touch.
- The board is also a 3D model: `3d/pythagoras-board.glb`, written by `../../shared/glb-export` (`python3 export_models.py pythagoras-board`).

## How it works
1. **The board** (`scene.py`): a walnut slab, the triangle as a raised ivory plate with a brass right-angle mark, and three trays of dark felt cells with thin grid lines and a raised rim in the tray's colour (red, blue, gold). The figure lies flat; board coordinates (u right, v away from the camera) map to x = u, z = −v. `cell(tray, i, j)` gives the centre of a marble resting in a cell; the big tray's cells follow the long side, so it's turned like the textbook figure.
2. **The story** (`timeline.py`): the small trays fill cell by cell (each marble drops from 9 units up and bounces), the big tray lights up empty for a second, then 25 hops: the red marbles go first into the 3 × 3 corner next to the red tray, then the blue ones into the 16 cells round them. Each hop takes the marble nearest its target first so arcs don't cross; it flies over first and drops onto its cell at the end, and every other hop goes a little higher. The time between hops shrinks from 0.36 s to 0.19 s.
3. **Light and sound** (`make_video.py`): the rims flash as marbles drop in; the big tray's felt and rim glow while it waits; every landing rings the next note of a rising C major scale (the red run, then the longer blue run), with chords at the end of each run; at the end the rims pulse red, blue and gold with E, G and C and a sparkle.

## Files
| file | what |
|---|---|
| `scene.py` | **the board's settings** (the legs in marbles, cell size, colours, camera, studio colour), `cell()`, and the mesh with part marks |
| `timeline.py` | **the drops and the hops** → `build/<res>/timeline.json`, `marbles.npz`; `python3 timeline.py` checks that no marbles touch |
| `make_video.py` | glows, sound, frames in two workers, mux at −13 LUFS, thumbnail; also `--stills`, `--thumb-frame`, `--no-thumb`, `--remux` |
| `draft_set.py` | the empty board at low resolution |
| `style.json` | the shipped values and the YouTube copy |
| `preview.png` | four moments of the video |
| `3d/pythagoras-board.glb` | the board as a 3D model |

## Reuse
```bash
./setup.sh ball-sims
python3 timeline.py                                     # the drops and hops, and a check that no marbles touch
python3 draft_set.py 270 480 9 16 build/draft.png       # the empty board at 270x480, in seconds
MARBLE_RES=540x960 SAMPLES=16,25 python3 make_video.py --stills 100,215,320,480   # half-size stills, under a minute
python3 make_video.py                                   # -> build/1080x1920/Marble_Pythagoras.mp4 + thumbnail.png
```
Settings from the environment: `HUE` (−110), `SAT`, `BRIGHT` (the studio colour), `CAM_TX`, `CAM_TZ`, `CAM_AZ`, `CAM_EL` (62), `CAM_DIST` (82), `CAM_SY`, `WORKERS` (2), `CRF` (17), `SAMPLES` ("36,49") and `MARBLE_RES`.

**Another triangle:** `A` and `B` in `scene.py` are the legs in marbles; the long side is their hypotenuse rounded, so use a Pythagorean triple (3, 4; 6, 8; 5, 12). Bigger triples need a farther camera and smaller drops. The red block always takes the big tray's corner next to the red tray, so the picture shows `a² + b² = c²` as a rearrangement.

**Copy** (Marble Pop rules in the repo's `CLAUDE.md`): title `Pythagoras Explained With Marbles 📐`; description `9 red marbles and 16 blue marbles fill the big square exactly. That's a² + b² = c².` / `Did you know this one? Tell us in the comments 🔴🔵🟡` / `#marbles #math #pythagoras #satisfying` / `Made by Marble Pop with our own 3D animation`. The thumbnail is the moment just after the 15th of the 25 hops lands (frame 292): the red block done in its corner, blue marbles in the air and the blue tray half empty, with no text.

## Gotchas
- **The hops fly over first and then drop**: a straight parabola grazes the marbles already in the big tray on the way down.
- **Strong glows wash out marbles**: the gold glow on the big tray's felt lights the marbles on it too, so the felt glows low (0.35) and the rim carries the gold.
- **The figure sits off the board's centre** (`CENTRE`), so the whole triangle and its squares are centred in the frame.

## What it can't do
- One triangle, one camera; nothing in the set moves.
- The marbles follow timed paths (animation, not physics).

## Dependencies (tested)
- Python 3.13.18, numpy 2.5.3, scipy 1.18.1, Pillow 13.0.0
- gcc with OpenMP (the kit compiles `meshtrace`), ffmpeg with libx264 and AAC
- `../marble-raytrace-kit` (tracer, compositor, bells, pipeline, `meshkit.py`)
- Linux x86-64, 2 cores
