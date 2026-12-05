# marble-states-of-matter (explainer with no words)

One command for an explainer Short that shows solid, liquid and gas with marbles and no words: 57 rainbow marbles stand in for molecules in a thin glass tank on a walnut heater, and a real particle simulation (`sim.py`) melts their crystal into a sloshing puddle, boils the puddle into a tank of flying marbles, then cools them back into a puddle and a crystal again, with the colours mixed. The heater's coil and the tank's copper floor glow orange while it heats and ice blue while it cools, the back panel warms up from the bottom, and a thermometer beside the tank follows the marbles' temperature, flashing an ice-blue ring as the column passes the melting point and an orange one at boiling. The music's notes come faster the hotter the marbles are, and every marble that hits another, the glass or the floor clicks. GJ asked for two educational Shorts "like" Marble Pop's "Compound Interest Explained with Marbles", told through the visuals and not through text (Dec 5 2026); this is the second, after `../marble-pythagoras`. It renders on the CPU with `../marble-raytrace-kit`, with no Blender and no GPU.

![preview](preview.png)

**Used in:** "Solid, Liquid, Gas Explained With Marbles 🔥" (Marble Pop, made Dec 5 2026; 29.5 s, 885 frames, 1080×1920, 30 fps, −13.1 LUFS; 57 marbles). Verified on a 2-core cloud session:
- `python3 make_video.py` ran the physics, path-traced the set, traced the marbles' lighting grid (2,318 points), built the soundtrack, rendered the frames in two workers, muxed and made the thumbnail (frame 354) in 26 min 27 s (the set's trace took 3 min of that; the frames run at about 3 s each per worker, because 57 marbles shade each other).
- `python3 sim.py` runs the physics in about 4 s. The closest two marbles ever come is 1.953 apart (they touch at 2), and only 23 of the 885 frames have a pair closer than 1.97.
- `python3 timeline.py` finds the moments the soundtrack uses: melted at 4.40 s, boiling at 11.37 s, condensed at 22.43 s, frozen again at 27.07 s.
- The tank is also a 3D model: `3d/states-of-matter-tank.glb`, written by `../../shared/glb-export` (`python3 export_models.py states-of-matter-tank`).

## How it works
1. **The physics** (`sim.py`, numba): 2D, in the plane of the tank. Each marble is a hard ball (a stiff contact spring: two marbles overlap by at most about 2.5% of a diameter) with a short-range pull towards its neighbours, like a molecule: a smooth well, deepest at a centre distance of 2.08 (a 0.08 gap, so the crystal can jiggle) and gone by 3.08. Gravity pulls them down; the floor pulls a little more strongly than another marble does, so the puddle spreads out flat and freezes in flat layers, and the side walls pull a little, like water. A thermostat (velocity rescaling towards the target temperature, plus a little random noise) stands in for the heater, and the target follows `SCHEDULE`: 9 (a crystal that jiggles in place), up to 76 (it melts at about 40 into a flat, sloshing puddle; a few marbles evaporate), up to 505 (it boils at about 120 and the gas fills the tank), down to 76 (it condenses), a slow pass through 31–25 (it freezes, layer by layer from the floor) and down to 2.
2. **The timeline** (`timeline.py`): the marbles' positions in the world, the heater's power (`HEATER`: off, medium, full, then cooling and off), the thermometer's reading (the marbles' temperature, smoothed over 0.35 s), every contact with its speed, and the moments it melts, boils, condenses and freezes.
3. **The set** (`scene.py`): a walnut base with a window in its front where a serpentine heating coil sits; a copper plate that is the tank's floor; a glass tank (front, sides and lid) with a felt back panel cut into 16 bands, and a walnut frame behind the marbles' plane; and a thermometer on the right: a glass tube with a red bulb, a column of 20 segments, brass ticks, an ice-blue ring where it melts and an orange ring where it boils.
4. **Light** (`make_video.py`): the coil and the floor glow orange (with a flicker) while it heats and ice blue while it cools, the floor a little behind the coil and lighting the lowest marbles from below; the back panel's bands warm up with the gas and just above the heater, and turn cold blue near the floor while it cools; each thermometer segment lights up as the reading passes it, and the rings flash as the column crosses them. Once the crystal is back, five little star glints twinkle on it.
5. **Sound**: an arpeggio over C, Am, F and G whose notes come 2.2 to 7 times a second as the marbles heat up (and climb an extra octave when they are a gas), bass on every chord, and a C major chord with a sparkle when the crystal is back; the loudest six marble clicks of each frame (marble on marble, on the glass, on the copper floor and on the lid); a click when the heater switches, a warm crackle while it heats and cold air while it cools; a bloop when it melts, bubbling bloops as it boils and tinks of ice as it freezes.

## Files
| file | what |
|---|---|
| `sim.py` | **the physics settings** (the crystal, the pull, gravity, the tank, the thermostat, `SCHEDULE`, `SEED`) and the simulation; `--preview` draws a flat 360x640 preview video of the sim |
| `scene.py` | **the set's settings** (tank, heater, thermometer and its rings, marble colours, camera, studio colour) and its mesh, with part marks |
| `timeline.py` | the heater's keyframes and switch clicks, the thermometer's lag, the moments → `build/<res>/timeline.json`, `marbles.npz` |
| `make_video.py` | glows and their per-frame tables, the marbles' lighting grid, sound, frames in two workers, mux at −13 LUFS, thumbnail; also `--stills`, `--thumb-frame`, `--no-thumb`, `--remux` |
| `draft_set.py` | the empty set at low resolution |
| `style.json` | the shipped values and the YouTube copy |
| `preview.png` | four moments of the video |
| `3d/states-of-matter-tank.glb` | the set as a 3D model |

## Reuse
```bash
./setup.sh ball-sims
python3 sim.py --preview                                # the physics alone, about 4 s, and a flat preview video
python3 draft_set.py 270 480 9 16 build/draft.png       # the empty set at 270x480, in seconds
MARBLE_RES=540x960 SAMPLES=16,25 python3 make_video.py --stills 30,150,270,355,480,640,760,845   # half-size stills
python3 make_video.py                                   # -> build/1080x1920/Marble_States_of_Matter.mp4 + thumbnail.png
```
Settings from the environment: `SIM_SEED` (9), `SIM_G` (25), `SIM_EPS` (120), `SIM_EPS_FLOOR` (350), `SIM_EPS_WALL` (120), `SIM_T_SCALE` (1, scales every temperature in `SCHEDULE`), `SIM_OUT_DIR`; `HUE` (20), `SAT`, `BRIGHT` (the studio colour), `CAM_TX`, `CAM_TY`, `CAM_AZ`, `CAM_EL` (12), `CAM_DIST`, `CAM_SY`; `WORKERS` (2), `CRF` (17), `SAMPLES` ("36,49") and `MARBLE_RES`.

**A new run:** change `SCHEDULE` (and `HEATER` and `SWITCHES` in `timeline.py` to match) or the seed. Watch the end: the crystal's final shape depends on how it freezes. Seed 9 freezes into flat layers like the start; seeds 2 and 3 freeze into a dome. `sim.py` prints the order (the share of marbles with six neighbours: 0.53 is a perfect slab) and the highest marble every second, and `--preview` shows it.

**Copy** (Marble Pop rules in the repo's `CLAUDE.md`): title `Solid, Liquid, Gas Explained With Marbles 🔥`; description `Heat makes the marbles move faster: the solid melts into a liquid, then boils into a gas. Cool it down and it freezes again.` / `Solid, liquid or gas: which one is your favorite? Tell us in the comments 🧊💧💨` / `#marbles #science #statesofmatter #satisfying` / `Made by Marble Pop with our own 3D animation`. The thumbnail is the moment it starts to boil (`pick_thumb_frame()`, 0.45 s after the boiling moment): a puddle on the glowing floor with marbles leaping out of it, the coil orange and the thermometer high, with no text.

## Gotchas
- **Nothing that isn't glass may stand in front of the marbles' plane.** The key light comes from the upper right and a little in front, so the walnut frame sits behind the marbles (its front at z = −0.25) and the tank's sides and lid are glass. With a wooden cap and posts in front, every marble was in their shadow.
- **The sim's settings are compile-time constants**: numba freezes them when `sim.py` is imported, so change them with the `SIM_*` variables (read at import), not by editing the module from another script.
- **The camera is 12° above the tank on purpose:** the front glass reflects the floor below the eye line and the sky above it, and from lower down that line cut across the tank.
- **The marbles' lighting is looked up on a grid** in the plane z = 0 (`ENV_STEP`, 0.5): they must stay in that plane.
- **The set is cached** by the scene file and mesh hash in `build/<res>/`; changing `HUE` or the mesh traces it again.

## What it can't do
- It's a 2D model: the marbles move in one plane between the back panel and the glass.
- Real marbles don't pull on each other; these do, as a stand-in for molecules.
- One camera; nothing in the set moves (the coil and floor glow, the thermometer's segments light up).

## Dependencies (tested)
- Python 3.13.18, numpy 2.5.3, scipy 1.18.1, numba 0.68.1, Pillow 13.0.0
- gcc with OpenMP (the kit compiles `meshtrace`), ffmpeg with libx264 and AAC
- `../marble-raytrace-kit` (tracer, compositor, bells, pipeline, `meshkit.py`)
- Linux x86-64, 2 cores
