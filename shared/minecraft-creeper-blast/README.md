# minecraft-creeper-blast

A 13-second 16:9 Blender (bpy 5.3, Cycles) Minecraft animation: Steve stands in a blocky field at sunset, a creeper sneaks up behind him, he turns just in time, panics, builds a cobblestone wall, the creeper flashes, swells and explodes, the wall shatters into flying blocks and leaves a crater, and Steve peeks over the rubble and gives a thumbs up as the camera zooms in. Textures and sounds come from GJ's own Minecraft files at build time, so none are stored here.

![preview](preview.png)

**Used in:** a one-off Steve vs creeper animation (Dec 2026).
- 13.0 s, 390 frames, 960×540, 30 fps, 10 samples; about 1 h 45 min on a 2-core cloud session (about 16 s a frame).
- Re-run from a fresh copy with the 26_3 jar, the asset index and objects.zip: frame 230 matched the original render pixel for pixel.

## Files
- `get_assets.py <client.jar> <asset index .json> <objects dir or objects.zip>`: copies 11 textures and 4 sounds (fuse, explode1, stone1, pop) into `build/assets/`. Handles objects stored with or without a `.ogx` suffix.
- `scene.py`: builds the whole scene and saves `build/creeper_scene.blend`. Terrain is one culled block mesh, trees, crossed-plane grass and flowers, a sunset gradient sky and a square sun. Steve and the creeper are boxes with the standard skin UV layout on empty pivots, keyframed with Bezier easing (anticipation, squash and stretch, overshoot). It also has the wall that pops in block by block, the creeper's white flash (a keyframed `flash` value node), a crater fill that vanishes, 70 ballistic debris cubes, blocky smoke, a blast light, camera cuts and shake. Timing constants are `F_TURN`, `F_WALL0`, `F_BOOM` and `F_PEEK`.
- `render.py`: `RES`, `SAMPLES`, `FRAMES=a-b` and `STILL=<frame>` (writes `out/still.jpg`). Skips finished frames, so a stopped render resumes.
- `make_video.sh`: builds, renders, mixes the sounds on their beats and writes `out/creeper_blast.mp4`.
- `style.json`: colours, lights, timings and camera shots.

## Reuse
```bash
cd shared/minecraft-creeper-blast
python3 get_assets.py <jar> <index.json> <objects.zip>
python3 scene.py
STILL=230 RES=480x270 python3 render.py     # quick look
./make_video.sh                             # full video, ~1 h 45 min on 2 cores
```

## Gotchas
- The grass top, grass plants and leaves are grayscale in the jar and are tinted in `scene.py` (`GT`).
- In bpy 5.3, find `ShaderNodeMix` sockets by identifier (`A_Color`, `B_Color`, `Result_Color`), not by index.
- EEVEE in bpy on a cloud CPU took 74 s for an empty frame, so this uses Cycles at low samples with denoising.
- Camera cuts are keyframes set to CONSTANT just before each cut frame. If you change shot frames, update the `cuts` list.
- Steve's crouch behind the rubble sinks his legs into the ground. It only works from the last shot's low angle.
- The sound delays in `make_video.sh` are in ms and follow the frame constants. Change both together.

## What it can't do
- There's no Steve hat layer, no real knee bends (each leg is one box) and no thumb finger: the thumb is a small box that scales in.
- The smoke is cubes rather than Minecraft's particle sprites, and there's no music.
- It's 16:9 only. For a Short, set `RES=1080x1920` and move the cameras.

## Dependencies (tested)
bpy 5.3.0 (pip), Python 3.13, ffmpeg, Pillow (only for previews); Minecraft 26_3 client jar.
