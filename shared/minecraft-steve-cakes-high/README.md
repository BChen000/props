# minecraft-steve-cakes-high

A 5-second three.js Minecraft scene: Steve carries a wobbling tower of 5 cakes across a one-block oak plank bridge over a ravine with animated water, rendered at 1920×1080 and 30 fps. Every texture (Steve's skin, cake, planks, logs, leaves, grass, dirt, water) is read at build time from your own Minecraft client jar, so no Mojang files are stored here.

![preview](preview.png)

**Used in:** GJ's "same prompt, 5 effort levels" Minecraft test video (Dec 2026), as the high-effort run. The other runs of the same prompt are `../minecraft-steve-cakes` and `../minecraft-cake-bridge`.
- `build/steve_cakes.mp4`: 5.00 s, 150 frames, 1920×1080, H.264, from the 26.3 client jar.
- Re-run from a fresh clone before committing: `npm i`, `python build.py <26.3 jar>`, `node render.mjs` (about 1.5 min on 2 cores). The MP4 was byte-identical to the original render; `node render.mjs stills` was also run.

## Files
- `scene.html`: the whole scene, with `SETTINGS` at the top of the script (length, size, cake count, ravine size, walk start and end, sky, fog, trees, camera track).
  - Steve is built from box UVs on the 64×64 wide skin (head, body, arms, legs and their overlay layers).
  - `window.renderAt(t)` draws the frame at `t` seconds; with `?render=1` it doesn't loop, so frames can be filmed exactly.
  - Opened without `?render=1`, it loops live in a browser (three.js comes from jsDelivr).
- `build.py`: reads the textures from the jar, applies the grass, leaf and water tints, and writes `build/steve_cakes.html` with them embedded (one self-contained file, about 25 KB).
- `render.mjs`: films `build/steve_cakes.html` in headless Chrome and pipes JPEG frames (quality 92) into ffmpeg (libx264, CRF 18, veryfast); `stills` mode saves `build/still_<t>.jpg` instead.

## Reuse
```bash
cd shared/minecraft-steve-cakes-high
npm i                                         # three 0.170.0 + playwright
python build.py ~/.minecraft/versions/26.3/26.3.jar   # or MC_JAR=...; with no argument it picks the newest jar in ~/.minecraft/versions
node render.mjs stills                        # build/still_0.3.jpg, still_2.5.jpg, still_4.6.jpg (STILLS=1,2,3 to choose)
node render.mjs                               # build/steve_cakes.mp4 (FPS, DUR, HTML, OUT env overrides)
```
- **No Chrome download allowed** (cloud sessions): `CHROME=/usr/bin/google-chrome node render.mjs`.
- **A longer clip:** raise `SETTINGS.DUR` in `scene.html` and pass the same `DUR` to `render.mjs`.
- **More or fewer cakes:** `SETTINGS.CAKES`; the wobble scales to the top cake.

## Gotchas
- **Use the client jar** (`versions/<v>/<v>.jar`), not the server jar: only the client has the textures.
- **WebGL needs SwiftShader headless:** `render.mjs` launches Chrome with `--use-angle=swiftshader --enable-unsafe-swiftshader`; without it the canvas is blank.
- **three.js is served locally while filming:** `render.mjs` answers the jsDelivr request with `node_modules/three`, so renders work offline and match the version pinned here.
- **Water is animated by frame:** the jar's `water_still.png` is a 16×512 strip of 32 frames, copied one frame at a time into a 16×16 canvas texture (12 frames a second).
- **Grass top, leaves and water are grey in the jar** and need the biome tints in `build.py`; `grass_block_side.png` is already coloured.

## What it can't do
- Steve's arms are fixed in the carrying pose: no swinging, waving or other actions.
- One set (the ravine and bridge) and one camera move; a new shot means editing `scene.html`.
- No sound, no text, no other mobs or players, and no slim (Alex) arms.
- It can't run without a Minecraft jar: the textures are never committed (Mojang's assets).

## Dependencies (tested)
- **Node and packages:** Node 22.23.5, three 0.170.0, playwright 1.65.2, with Google Chrome as the browser (`CHROME`).
- **Python and packages:** Python 3.13.18, Pillow 13.0.0.
- **Tools:** ffmpeg 6.1.1, Google Chrome.
- **Minecraft:** the 26.3 client jar.
