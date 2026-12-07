# Steve vs creeper (Blender)

Steve turns around, panics, and throws up a cobblestone wall between himself and a creeper that has crept up behind him. The creeper swells, flashes white and explodes. The wall breaks into 42 flying block fragments and leaves a small crater. Steve peeks over the rubble, gives a thumbs up, and the camera zooms in on him.

8 seconds, 24 fps, 960×540 test size (the full scene was rendered at this size). Built in Blender 5.3 (bpy as a Python module, Cycles on the CPU) from blocky meshes that use the game's own skin and block textures.

![preview](preview.png)

**Used in:** verified on a 2-core cloud session: textures copied from the user's jar, stills at 480×270 and 960×540 rendered, and the full 192-frame render plus sound encode completed (about 36 min at 960×540, 24 samples).

## Files
- `get_assets.py`: copies six textures from your Minecraft client `.jar` (set `MC_JAR`). Optionally copies the explosion and hiss sounds from the asset index (`MC_INDEX`, `MC_OBJECTS_ZIP`) and converts them to WAV. Nothing from Mojang is committed.
- `scene.py`: the whole scene. The settings block at the top holds the shipped values, and `STEVE_TEX` / `STEVE_OUT` override paths.
- `encode.sh`: muxes `out/frames` into `out/steve_creeper.mp4` with the sounds placed at the frame times.
- `style.json`: the look and the beat timings.

## Reuse
- Copy `scene.py` and change the keyframe frames directly (Steve's turn at 40–52, the wall pops in `wall_order`, the blast at 92). The creeper path is in its keyframe loop.
- Blocky characters: `skin_part()` builds any 64×64 or 64×32 skin from its box sizes (`(u, v, w, h, d)`) with a pivot, so limbs rotate at the joints.
- Ballistic debris: the fragment loop integrates gravity and bounces at 4 substeps a frame and keys the result.

## Gotchas
- Run `get_assets.py` once per machine. `scene.py` fails if `assets/textures` is missing.
- The creeper is mostly hidden behind Steve for the first half, so the wall and the blast do most of the visible work.
- Final zoom: the camera moves round to Steve's front (the way he now faces) so his face is in shot. The last frames are very close.
- Denoising is on. Test stills at 24 samples take about 10 s each.

## What it can't do
- No audio is rendered by Blender; `encode.sh` adds the sounds afterwards and needs `ffmpeg`.
- Not a true thumbs up: the raised fist with the arm straight up is an approximation.
- Creeper and Steve are simplified boxes in the game's proportions, not the game's own models (the creeper's body and leg sizes are approximate).

## Dependencies (tested)
- Python 3.13, `bpy==5.3.0` (`pip install bpy==5.3.0`), 2 CPU cores, about 8 GB RAM
- `ffmpeg` for `encode.sh`
- A Minecraft client `.jar` (yours) and, for sound, the asset index and `objects.zip`
