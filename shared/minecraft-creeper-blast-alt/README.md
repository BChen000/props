# minecraft-creeper-blast-alt

A second take on ../minecraft-creeper-blast, built separately from the same prompt: a 13 s, 16:9 Blender (bpy 5.3, Cycles) animation of Minecraft's Steve and a creeper at sunset: the creeper sneaks up, Steve spins round and panics, builds a cobblestone wall, the creeper flashes, swells and explodes, the wall shatters into 48 chunks that settle as rubble, a crater appears, and Steve peeks over the rubble, gives a thumbs up and the camera zooms in on his face.

![preview](preview.png)

**Used in:** the Dec 6 2026 request "Animate this scene in blender". Verified from a fresh clone: textures, scene build, two test frames (1 and 170, 480x270, 4 samples) and the audio mix. The full 312 frames at 960x540 were rendered earlier from the same code (about 70 min on 2 cores, 12-17 s a frame).

## Files
- `prep_textures.py`: pulls and tints the textures, Steve and creeper skins from a Minecraft client `.jar`.
- `build.py`: builds the whole scene and all animation (terrain, plants, trees, Steve and creeper rigs, wall, explosion FX, camera) and saves `out/scene.blend`. Lighting and look are env settings (`SUNAZ`, `SUNEL`, `SUNE`, `FILL`, `EXPO`, ...).
- `render.py`: renders frames, `-- <dir> <frames like 1-312,5> <samples> <percent>`, `RX`/`RY` size, `SKIP=1` resumes.
- `audio.py`: mixes the sound track from the game's sounds (asset index JSON plus `objects/` folder).
- `make_video.sh`: runs everything and encodes the MP4.

## Reuse
```bash
JAR=client.jar ASSET_INDEX=index.json OBJECTS_DIR=objects ./make_video.sh
RX=480 RY=270 SAMPLES=6 FRAMES=1-312 JAR=client.jar ./make_video.sh   # draft, no sound
```
Change the story in the keyframe lists in `build.py` (Steve, creeper, `place_t`, `E_FRAME`, camera `cam_keys`).

## Gotchas
- The creeper stops 1.3 blocks from the wall and the camera sits at x of about 0.5: closer, the wall hid the creeper from the camera.
- The sky is a code gradient keyed to direction z = sin(elevation), not Blender's Nishita sky (it rendered washed out and renamed properties in 5.x).
- Steve's face overlays (eyes, brows, mouth, smile, thumb) are separate scaled boxes; the skin has no hat or jacket layers.
- The `.blend` is not committed, since it packs Mojang textures.

## What it can't do
No physics sim: debris arcs are scripted. Fixed 16:9; no vertical version.

## Dependencies (tested)
`pip install bpy==5.3 pillow numpy`, ffmpeg, a Minecraft client jar (not included), and optionally its asset index and `objects/` for sound.
