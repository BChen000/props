# butter-squishy

One command for a 3D butter squishy cracking Short: a jumbo butter-stick squishy (a soft, slow-rising filling under a brittle wax coat printed SALTED / 4OZ. / BUTTER / NET WT. (113 G) in blue) lies on an oak board under warm out-of-focus fairy lights, and broad invisible thumb and palm pads squash it slowly and deeply. The coat cracks into about 40 big plates that stay glued on with a visible crack, ride the squish, then peel off and slide down beside the stick. `HANDS=1` draws procedural hands doing the same moves. All the sound is synthesized from the simulation: wax cracks, pre-crack crackles, a sticky honey/slime-style squelch, game-style pops, shard ticks on the wood and a quiet felt-piano bed. GJ asked for Minecraft sounds, but the Minecraft client jar has no sound files, so these are original look-alikes. A 21 s video takes about 1 h 40 min on 2 cloud cores.

![preview](preview.png)

**Used in:** GJ's butter squishy cracking Short (Dec 2026; handless, 21.0 s, 630 frames, 1080×1920, 30 fps), modelled on real "butter squishy ASMR" clips (soft wax / glass / plaster coats). Every frame and sound in it came from this code: plates 9 min, render 85 min on 2 cloud cores. The hands version was checked on four full-quality frames against the handless one (top row of the preview vs bottom row): handless won, because the hands hide the cracks and read as clay. A full hands video hasn't been rendered. Every script was also run again from a fresh copy at 270×480: the sim, geometry and soundtrack came out bit-for-bit the same.

## Files
- `settings.py`: everything shipped: butter size and lattice, material and crack thresholds, coat, camera, render quality, thumbnail framing. `HANDS`, `BUTTER_BUILD`, `RES` (e.g. `540x960` for drafts) and `SPP` come from the environment.
- `label.py`: the wrapper print as one texture atlas: SALTED / 4OZ. / BUTTER / NET WT. (113 G) in blue on the top, front and back (Liberation Sans Narrow Bold from the system; GJ asked for the words, so this prop is an exception to Marble Pop's no-text rule)
- `geom.py`: the simulation lattice (46×13×13 hex cells, rounded corners, 5 tets a cell), its boundary quads, two Catmull-Clark levels as one sparse matrix (render surface = `S2 @ boundary nodes`), the coat cut into 175 Voronoi shards with straight-ish noisy crack lines, and a per-shard operator that smooths each crack line (junctions fixed) so crack edges aren't serrated and both sides of a crack stay watertight
- `hands.py`: a right-hand skeleton (left = mirror), forward kinematics, the press / poke / relax poses, and the capsules the butter collides with
- `squeeze.py` (`CHOREO=squeeze`, the default): v2's moves, broad invisible pads that press, hold and back out; idle pads are switched off so they can't sweep loose plates
- `choreo.py` (`CHOREO=choreo`): v1's fingertip moves as hand keyframes (pose, rotation, an anchor put on a target point); `fingers(t)` returns every hand capsule
- `sim.py` (numba): the XPBD soft body (edge + tet-volume constraints, plastic edges, slow rise), shard cracking (non-rigid misfit of the surface under each shard, localized to touching fingers), cracked shards riding the surface by a Kabsch fit, free shards as XPBD rigid bodies against the board, a heightfield of settled shards, the butter (spatial hash) and the fingers; writes `build/sim.npz` with every frame and the crack/release/landing events
- `handmesh.py`: the hand as a smooth SDF blend, marching cubes, simplification, dual-quaternion skinning, nails, skin material; `Hands` poses both hands in Blender
- `scene.py` (Blender): board, table, fairy lights, lights, camera, the butter mesh and the shards mesh (one mesh, posed in numpy every frame, per-corner custom normals so the intact coat has no seams)
- `lut.py`: Blender's AgX view baked into a 33³ LUT, so numpy-composited plate pixels match Cycles' PNGs
- `plates.py`: the static set rendered once, sharp and at f/2.2, blended by depth so only things behind the butter go soft
- `render.py`: each frame in two passes like `../glass-shatter`: a 1/6-size shadow-catcher pass multiplies the plate, then a 0.7-size render of only the box around the butter and shards (static pixels come from the plate through `../glass-shatter/bgemit.py`), pasted in where it differs
- `run_render.py`: two single-thread workers (even/odd frames), Blender restarted every 40 frames, finished frames skipped
- `audio_samples.py` + `assets/sounds/`: the shipped soundtrack, from GJ's own clips (see Sound below); `audio.py`: the older all-synthesized soundtrack; `encode.py`: mp4 + sound; `thumb.py`: no-text thumbnail
- `quickview.py`: fast low-res Cycles contact sheets of the sim (`--hands 1`, `--caps 1` shows the capsules, `--dof 1`); `posecheck.py`: three-view plots of the hand capsules at given times
- `make_video.sh`: everything above in order

## Reuse
Set up once with `./setup.sh ball-sims --bpy` from the repo root. Then:
```bash
./make_video.sh                       # handless, ~1 h 40 min on 2 cores
HANDS=1 ./make_video.sh               # with hands (frames render ~40% slower)
RES=270x480 ./make_video.sh           # a fast draft of the whole pipeline
```
Step by step:
```bash
python3 label.py && python3 geom.py && python3 handmesh.py
python3 sim.py                                         # ~1 min
python3 quickview.py --frames 60,230,500 --res 270     # look at it cheaply first
python3 lut.py && python3 plates.py 96                 # ~10 min
python3 render.py -- --list 62,230,510                 # check a few full frames
python3 audio.py && python3 run_render.py && python3 encode.py && python3 thumb.py   # render ~85 min
```
- New moves: edit `keyframes()` in `choreo.py` (`press_at`, `poke_at`, `retreat`), check them with `python3 posecheck.py build/pose.png 2.2,6.8`, and keep anything but the intended fingertips out of the butter.
- Pacing: the crack count per 1.5 s window is the thing to tune. `CRACK_EPS`, `NEAR_D`, `FAR_MULT` and `SIDE_TOUGH` in `settings.py` decide how much of the coat each press takes.
- Another squishy: change `BL, BW, BH` and the lattice counts, the print in `label.py` and the colours in `scene.py`. A wax / glass / plaster series is a matter of the coat shader and `COAT_T`.
- Don't edit the scripts while `run_render.py` runs: every chunk restarts Blender and re-imports them.

**YouTube copy (v3, Dec 5 2026):**
- Title: `Cracking a Salted Butter Squishy 🧈`
- Description: `A jumbo butter squishy with a crunchy wax shell gets squished, stretched and cracked 🧈` / `Which crack was the most satisfying? 👇` / `Made with Blender` / `#asmr #satisfying #squishy #butter`
- Thumbnail: `python3 thumb.py` (frame 70, zoom 1.7: the front still reads SALTED BUTTER while the top cracks).

**Sound (v3):** `audio_samples.py` builds the track only from GJ's own crackle clips, which ship in `assets/sounds` (eight mp3s he generated and sent on Dec 5 2026: four ~1.5 s cracks `generate_me_butter_s_*`, four ~3 s crackle textures `generate_me_more_but_*`; `BUTTER_SOUNDS` points elsewhere): his short clips on the cracks, slices of his long clips on every third crack and under the pressing and pulling, and clicks cut from the clips' tails for pieces that come loose or land, plus a very quiet felt piano. GJ's notes: no wind or sizzle (synthesized noise and click layers are gone), and it's ASMR, not loud. Clips keep their own levels, the highs are softened slightly (−5 dB above 8 kHz), and the mix sits at −29 LUFS with peaks at −8 dBFS. `audio.py` is the older all-synthesized track.

## Gotchas
- **GJ's notes on v1 (Dec 5): "it violently flakes, not squishes and cracks".** v1 used fingertip pokes, 175 small shards that popped off with a kick, and a coat that cracked almost all at once. v2 fixes all three. It squashes with broad pads (a 60% pinch), uses about 50 big plates, and keeps cracked plates glued on (state 4: the rim pulls back 0.9 mm and the plate lifts 0.25 mm). Plates come loose at the surface's own speed. Cracks are paced across the clip (`PACE_*`, `CRACK_GAP`, one a frame). Compare with the reference clips before rendering.
- Glued plates bent far crumple like paper; `PEEL_EPS = 0.075` lets them come loose before that shows.
- One Gauss-Seidel pass per substep can't hold a 47-node-long stiff body up against full gravity: it sagged 8% in a second and the plastic edges locked the sag in. The filling uses 1.2 m/s² (`G_SOFT`); shards use 9.81.
- A hand capsule sweeping through the butter fast (a retreat keyframe at the wrong height) blew the sim up. Pushes are clamped to 1.5 mm a substep and speeds to 0.6 m/s, but check new poses with `posecheck.py`.
- The filling is incompressible, so one press bulges every face a little. Without localizing cracks to touching fingers (`NEAR_D`, `FAR_MULT`) the whole coat cracked within 2 s.
- Each shard's own normals showed every future crack as a seam on the intact coat. `scene.Butter.pose` sets per-corner custom normals from the smooth surface (walls stay flat).
- Shard edges follow the 0.9 mm level-2 grid and looked serrated until the crack lines were smoothed; the print's UVs come from the smoothed rest positions too, or its lines step at every crack.
- Mostly-clear wax (44% transparent) denoised into grain at 6 spp. The wax is 10% clear and coloured pale butter-cream instead, which also renders faster.
- The procedural wood is expensive per sample; the per-frame passes swap the board and table for plain proxies (the plate already has the grain).
- `world_to_camera_view` and `matrix_world` need `bpy.context.view_layer.update()` after building the camera.
- pedalboard's `Limiter` adds makeup gain (its threshold comes out at 0 dBFS); `audio.py` uses its own look-ahead brickwall.
- `normals_split_custom_set` must be called after `mesh.update()` each frame.

## What it can't do
- Shards don't hit each other in the air; settled shards become a heightfield that later ones land on.
- The fingers are kinematic: the butter can't push them back, and they don't slide on it.
- Shards never break into smaller pieces, and the filling has no self-collision.
- The camera can't move (the set is a plate).
- The hands have smooth clay-like skin (no creases), sit where the cracks happen, and add ~40% render time.

## Dependencies (tested)
- Blender 5.3.0 as a Python module (bpy), Python 3.13.18
- numpy 2.5.3, scipy 1.18.1, numba 0.68.1, scikit-image 0.26.0, fast-simplification 0.2.0, Pillow 13.0.0, OpenEXR 3.5.5
- soundfile 0.14.0, pedalboard 0.9.26, pyloudnorm 0.2.0, matplotlib (quick plots only)
- ffmpeg 6.1.1
- `../glass-shatter/bgemit.py` (window-mapped plate emission)
