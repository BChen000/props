# marble-falling-sort (falling marbles)

One command for a falling-marbles Short in a new rack: 128 marbles in eight gradient colours (magenta through the warm colours to blue) are thrown one by one from a brass fountain at the top of an arched walnut rack and drop into the column of their colour, two marbles wide, faster and faster. Each column's strip on the dark back panel lights up as its marbles land, and every landing rings a harp note (the row's chord, low on the left, high on the right). When the rack is full, the upper shelf glows and vanishes and the whole block drops onto the lower shelf; then that one goes too and the block lands on the bottom, and the strips sweep and stay lit. It's a new take on Marble Pop's falling-marbles format (six rainbow columns on a light wooden rack): eight columns, a gradient, a fountain instead of marbles falling from the top, a double drop and a dark rack in a teal studio. No words on screen. It renders on the CPU with `../marble-raytrace-kit`, with no Blender and no GPU.

![preview](preview.png)

**Used in:** "128 Marbles Find Their Color 🌈" (Marble Pop, made Dec 5 2026; 26.73 s, 802 frames, 1080×1920, 30 fps, −13.0 LUFS). Verified on a 2-core cloud session:
- `python3 make_video.py` path-traced the rack three times (both shelves, only the lower one, none), built the timeline, the marble lighting for each trace and the soundtrack, rendered the 802 frames in two workers, muxed and made the thumbnail (frame 556) in about 20 min, while other renders shared the cores.
- `python3 timeline.py` reports 0 frames where two marbles touch: every throw is checked frame by frame against the throws before it and flies in front of them when it would touch one.
- The rack is also a 3D model: `3d/falling-sort-rack.glb`, written by `../../shared/glb-export` (`python3 export_models.py falling-sort-rack`).

## How it works
1. **The rack** (`scene.py`): an arched walnut back panel with a brass trim, side posts, a plinth, a brass feed pillar in the middle with a trumpet-shaped nozzle on top, eight columns (four each side of the pillar) between brass dividers, a dark strip behind each column (its own object id, so it lights up in the column's colour) and two walnut shelves. `build_mesh(shelves)` leaves out the shelves that have vanished.
2. **The throws** (`timeline.py`): row by row, the fountain throws to the outermost columns first and works inward, left and right in turn (0, 7, 1, 6, 2, 5, 3, 4), once for the outer slots and once for the slots next to the pillar. The time between landings shrinks from 0.24 s to 0.085 s. Every marble in a row flies for the same time, so marbles leave the nozzle in the order they land. A throw rises straight out of the mouth, drifts over to its column while it's above the dividers, then drops straight in with two small hops. A throw that would touch an earlier one flies in front of it (depth layers, `LAYERS`).
3. **The drops**: the full block falls rigidly onto the lower shelf, hops, waits, and falls again to the bottom. Every stack hops by its own amount, so the block doesn't land like a single brick.
4. **Frames** (`make_video.py`): the kit's compositor paints the marbles onto whichever trace is on screen; each worker loads one trace at a time. A shelf glows for 0.45 s before it vanishes, and a burst of four-point sparkles marks where it was. The nozzle flashes on every throw.
5. **Sound**: a harp note per landing (the row's chord: C, Am, F, G, C, Am, Dm, G7, as eight column pitches), a soft click, a little pop from the nozzle on every throw, the row's bass note at its start and halfway, a riser and a pop for each vanishing shelf, a thud and a rattle of 128 clicks when the block lands, then a run up the columns and a sparkle.

## Files
| file | what |
|---|---|
| `scene.py` | **the rack's settings** (colours, columns, rows, shelves, nozzle, camera, studio colour) and its mesh, with part marks |
| `timeline.py` | **the throws and the drops** → `build/<res>/timeline.json`, `marbles.npz`; `python3 timeline.py` checks that no two marbles ever touch |
| `make_video.py` | three traces, marble lighting per trace, sound, frames in two workers, mux at −13 LUFS, thumbnail; also `--stills`, `--thumb-frame`, `--no-thumb`, `--remux` |
| `draft_set.py` | the empty rack at low resolution (`AB`, `B` or `none` for the shelves) |
| `style.json` | the shipped values and the YouTube copy |
| `preview.png` | four moments of the video |
| `3d/falling-sort-rack.glb` | the rack as a 3D model |

## Reuse
```bash
./setup.sh ball-sims
python3 timeline.py                                     # the throws: times, and a check that no marbles touch
python3 draft_set.py 270 480 9 16 build/draft.png AB    # the empty rack at 270x480, in seconds
MARBLE_RES=540x960 SAMPLES=16,25 python3 make_video.py --stills 150,520,640,730   # half-size stills, about a minute
python3 make_video.py                                   # -> build/1080x1920/Marble_Falling_Sort.mp4 + thumbnail.png
```
Settings from the environment: `HUE` (−40), `SAT`, `BRIGHT` (the studio colour), `CAM_TX`, `CAM_TY`, `CAM_AZ` (11), `CAM_EL`, `CAM_DIST`, `CAM_SY`, `WORKERS` (2), `CRF` (17), `SAMPLES` ("36,49") and `MARBLE_RES`.

**A new episode:** new `COLORS` in `scene.py` (one per column; eight is what fits the frame), a new `HUE`, and new `ROW_CHORDS` in `make_video.py` for a different tune. `ROWS` sets how tall the block is (the rack, the nozzle and the camera framing grow with it); the shelves stay 8 units apart, so the two drops stay the same.

**Copy** (Marble Pop rules in the repo's `CLAUDE.md`): title `128 Marbles Find Their Color 🌈`; description `A fountain throws every marble into its own color, then the whole rainbow drops.` / `Which color is your favorite? Pick in the comments 🟣🩷🔴🟠🟡🟢🩵🔵` / `#marbles #satisfying #rainbow #asmr` / `Made by Marble Pop with our own 3D animation`. The thumbnail is the fountain at its busiest, with the columns half full, with no text.

## Gotchas
- **The first throws are already in the air at frame 0** (the first marble lands at 1.0 s after a 1.4 s flight), so the video opens on motion.
- **The nozzle sits on the pillar between columns 3 and 4**: the slots next to the pillar are 2.67 units from its axis, just clear of the trumpet's 1.6 radius. Make `CENTER_W` smaller and marbles would fall through the brass.
- **Three traces:** a shelf can't vanish from a traced set, so the rack is traced with both shelves, with the lower one and with none; changing the set or `HUE` traces all three again (about 3–4 min each on 2 cores at the shipped samples).
- **The strips are big glowing areas:** with many landings close together they stay lit, so keep their glow low (`col × 0.55`, `hold_level` 0.30) or the marbles in front lose contrast.
- **128 marbles on screen** make the later frames slower than the early ones; the workers split the frames by marble count (`../marble-raytrace-kit/pipeline.py`).

## What it can't do
- No physics: throws, stacking and drops are scripted (the stacks are perfect two-wide columns).
- Nothing in the set moves; the shelves vanish (a cut between traces, hidden by a glow and sparkles).
- One fixed camera.

## Dependencies (tested)
- Python 3.13.18, numpy 2.5.3, scipy 1.18.1, Pillow 13.0.0
- gcc with OpenMP (the kit compiles `meshtrace`), ffmpeg with libx264 and AAC
- `../marble-raytrace-kit` (tracer, compositor, bells, pipeline, `meshkit.py`)
- Linux x86-64, 2 cores
