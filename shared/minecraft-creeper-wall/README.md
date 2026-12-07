# minecraft-creeper-wall

A 13.5-second 16:9 Minecraft story animation in Blender (bpy 5.3, Cycles): at sunset a creeper sneaks up behind Steve, he turns just in time, panics and slams down a cobblestone wall, the creeper flashes, swells and explodes, the wall shatters into flying blocks and leaves a crater, and Steve peeks over the rubble and gives a thumbs up as the camera pushes in.

![preview](preview.png)

**Used in:** GJ's Steve-vs-creeper Blender test (Dec 6 2026; 405 frames, 1280×720, 30 fps, with the game's own sound effects). Verified from this folder with GJ's `26.3` client jar, his `objects.zip` and asset index `34.json` on a 2-core cloud session: `make_video.py` at `SCALE=25 SAMPLES=4` wrote a 405-frame, 13.50 s H.264 + AAC MP4 in 3.5 min; frames 180 and 404 rendered at full size are pixel-identical to the delivered video's, and `mix_audio.py`'s track is sample-identical to the delivered one. The full-size render was done once, before packaging (about 85 min). Not run on GJ's Mac.

## Files
- `make_video.py`: one command for everything below; `STILLS=...` renders only those frames.
- `get_assets.py`: copies the 40-odd textures from the jar and 24 sounds from `objects` (looked up by name in the asset index, read by hash) into `build/`, tints the grayscale grass and leaves, builds the explosion and smoke sprite strips, and draws Steve's seven extra faces (alert, panic, blink, two side glances, happy, wink) by editing his own 8×8 face.
- `build_scene.py`: builds the whole scene from code and saves `build/scene.blend` with the textures packed. Settings at the top: `RES`, `FPS`, `SAMPLES`, the first frame of each shot and `FUSE`. It holds:
  - `mc_box()`: a Minecraft cuboid with the game's skin UV layout, so any 64×64 skin or mob texture maps correctly
  - Steve with elbows, knees, a thumb, a held block and swappable faces, posed with `P(frame, aR=(fwd, out, twist), fR=bend, lR=…, to=…, hd=…, hp=…, root=…)`; `hp=('auto', lean)` drops the hips so bent legs stay on the ground
  - the creeper (body, head, four legs), `cwalk()` for its tiptoe steps, and the white flash as one keyed `Flash` value in its material
  - a blocky terrain with hills, trees, grass tufts, flowers and blocky clouds, plus a second copy with the crater that swaps in on the explosion frame
  - the wall blocks popping in, 102 block fragments with baked bounce physics, six rubble chunks, and camera-facing explosion, smoke and flash sprites from the game's particle textures
  - six cameras bound to timeline markers, a camera shake, a sunset sky, the square sun, a fill light for the last shot and the blast light
- `render.py`: renders `build/frames/fNNNN.png`, skipping finished frames; `render.py 1-405 -1` walks backwards so two copies share the work.
- `mix_audio.py`: places footsteps, the fuse, nine block placements, the explosion, debris landings, a pop and the level-up chime from `build/events.json`.
- `style.json`: the shipped values.

## Reuse
```bash
cd shared/minecraft-creeper-wall
pip install bpy==5.3.0 pillow            # or ./setup.sh animal-docs --bpy
J=/path/to/26.3.jar; O=/path/to/objects.zip; I=/path/to/34.json    # objects can also be the folder
STILLS=40,100,183,222,326,404 SCALE=50 python3 make_video.py $J $O $I   # look at stills first (~30 s)
SCALE=25 SAMPLES=4 python3 make_video.py $J $O $I                        # draft video, 3.5 min
python3 make_video.py $J $O $I                                           # full video, ~85 min on 2 cores
```
On the Mac the files are in `~/Library/Application Support/minecraft/`: `versions/<v>/<v>.jar`, `assets/objects` and `assets/indexes/<n>.json`. Open `build/scene.blend` in Blender 5.x to scrub or change the animation by hand.

For a new story, copy the folder and rewrite the pose lists (`P(...)`, `cwalk(...)`), the camera keys (`cam(...)`) and the shot frames; the rigs, set, sprites and fragment physics stay.

## Gotchas
- Minecraft's textures and sounds are never committed: GJ attaches the jar, `objects.zip` and the index each time. The preview is a sheet of rendered frames.
- EEVEE is unusable in a cloud session (160–195 s a frame on software GL); Cycles at 8 samples with the denoiser takes about 13 s a frame.
- The sky is brighter for lighting than it looks to the camera (a Light Path switch), or the sunset washes out to pale pink.
- The sun lamp comes from a different direction than the visible sun square, so faces toward the side cameras are lit; the last shot is backlit and needs the fill light.
- Trees on the line from the action toward the sun lamp put everything in shade: long sunset shadows reach about 28 blocks.
- Arms use `ZYX` rotation (twist, then out, then forward), so raised arms spread outward and `twist` turns the elbow's bend inward (hands on hips, hands over head).
- Things appear and vanish by keying scale to 0.0001 on the frame before, not with visibility keys.
- The sprites turn to the camera through the `cam_proxy` empty, which is baked from the active camera every frame; rebake it (the loop in the sprites section) after moving cameras.
- Grass tufts are kept away from the crater and the low creeper camera, which otherwise sits inside one.
- Two render workers on 2 cores are no faster than one with both threads; they only make a stopped render easy to resume.

## What it can't do
- Only this one story at 16:9; no vertical framing, no music and no voice.
- Steve's wide skin and the creeper only; no other mobs, items or armour, and no bendy limbs (elbows and knees are two boxes).
- The hand that grabs the rubble before the peek is hidden behind the blocks.
- No motion blur or depth of field.
- The low sample count can shimmer a little in the grass.

## Dependencies (tested)
Python 3.13, bpy 5.3.0 (Cycles, OpenImageDenoise), Pillow, ffmpeg 6+ with libx264; Minecraft Java 26.3 client jar, `objects` and asset index 34.
