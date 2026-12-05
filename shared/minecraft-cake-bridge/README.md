# minecraft-cake-bridge

A 5-second vertical Minecraft animation in three.js: Steve carries a tower of 5 cakes across a one-block oak plank bridge over a river canyon, peeks around the cakes at the drop halfway, and steps onto the far cliff. Every texture comes from your own Minecraft client jar at build time, so no Mojang files live in this repo.

![preview](preview.png)

**Used in:** GJ's "same prompt, 5 effort levels" Minecraft test video (Dec 2026), as the extra-effort run. Verified from this folder on Dec 5 2026: `npm install`, `node build.js 26_3.jar`, then `stills` reproduced the shipped frame at t = 2.6 s pixel for pixel, and `video` wrote a 5.0 s 1080×1920 30 fps MP4 in 37 s on a 2-core cloud session.

## Files
- `template.html`: the whole scene. Settings at the top of the module (`DUR`, `Z_START`, `SPEED`, `OMEGA`, `CAKES`, `CAKE_SCALE`); `?dur=8` overrides the length. Voxel terrain with per-face Minecraft shading (top 1.0, N/S 0.8, E/W 0.6, bottom 0.5), biome tints, animated water, flowers, oak trees, flat clouds, sky dome and fog; Steve built from the 64×64 skin with overlay layers.
- `build.js`: pulls the 17 textures out of a Minecraft jar and inlines them, writing `out/steve_cake_bridge.html` (opens in any browser and loops live; three.js loads from unpkg).
- `render.js`: headless Chrome (SwiftShader) renders frames with `renderAt(t)` and pipes JPEGs into ffmpeg.
- `style.json`: resolution, camera, shading, tints, sky and Steve/cake numbers.

## Reuse
```bash
npm install
node build.js ~/Library/Application\ Support/minecraft/versions/26.3/26.3.jar   # or any client jar
node render.js out/steve_cake_bridge.html stills 0.5,2.6,4.6    # out/still_*.jpg
node render.js out/steve_cake_bridge.html video out/steve_cake_bridge.mp4
```
`DUR=8` with `?dur=8` in the page for a longer clip; `CHROME=/path/to/chrome` if Chrome is elsewhere.

## Gotchas
- Color management is off (`ColorManagement.enabled=false`, linear output, `NoColorSpace` textures) so face shading multiplies like the game does; turning it back on washes everything out.
- Grass top, short grass and leaves are grayscale in the jar and need the tints; `grass_block_side.png` is already green.
- The cakes touch Steve's face, so from the front his face is hidden; the mid-bridge head turn is what shows it.
- `water_still.png` is a 16×512 strip of 32 frames, redrawn into a 16×16 canvas each 0.1 s.
- The canyon must run far past the fog end (world is x ±84) or the camera sees its open end.

## What it can't do
- No real lighting, ambient occlusion or shadows besides the round entity shadow.
- No audio.
- One fixed scene and camera move; new shots mean editing `renderAt`.

## Dependencies (tested)
Node 22, three 0.170.0, playwright-core, Google Chrome for Testing 158, ffmpeg, `unzip`, a Minecraft Java client jar (26.3).
