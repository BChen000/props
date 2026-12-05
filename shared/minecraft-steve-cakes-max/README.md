# minecraft-steve-cakes-max

A 5-second 16:9 Minecraft animation rendered in Three.js with the game's own textures: Steve carries a stack of 5 cakes across a 1-block oak plank bridge over a ravine, the stack tips forward halfway, he stops, leans back and looks up, then finishes crossing. Textures are read from your own Minecraft client jar at build time; none are stored in this repo.

![preview](preview.png)

**Used in:** GJ's "same prompt, 5 effort levels" Minecraft test video (Dec 2026), as the max-effort run. Siblings from the other runs: `../minecraft-steve-cakes-low`, `../minecraft-steve-cakes` (medium), `../minecraft-steve-cakes-high`, `../minecraft-cake-bridge` and `../minecraft-cake-bridge-wide` (extra).
- **Verified:** `MC_JAR=<26.3 jar> python3 make_video.py` from this folder rebuilt the delivered 1920×1080, 30 fps, 150-frame video exactly (PSNR inf against the original) in about 40 s on a 2-core cloud session.
- **Preview:** frames at 0.4 s, 2.07 s (wobble), 2.6 s and 4.7 s.

## Files
- `make_video.py`: settings at the top (env overrides `MC_JAR`, `OUT`, `THREE_VER`, `FPS`, `DUR`, `CRF`). Extracts and tints the textures from the jar (grass and leaf colours from the jar's colormaps), embeds them in `build/scene.html`, installs three.js into `build/` once, then renders.
- `scene_template.html`: the whole scene: voxel terrain with Minecraft face shading and ambient occlusion, ravine with animated water, trees, plants, sky, clouds, Steve's player model with skin UVs (overlay layers included), the cake stack, the walk cycle, wobble and camera. `?capture` stops the live loop; `window.__render(t)` draws time `t` and returns a JPEG.
- `capture.cjs`: serves the page to headless Chrome (Playwright, SwiftShader WebGL), routes the jsDelivr three.js imports to the local copy, and pipes frames into ffmpeg (`.part.mp4`, renamed on success).
- `style.json`: the look, model pivots, timings and camera.

## Reuse
```bash
MC_JAR=~/.minecraft/versions/26.3/26.3.jar python3 make_video.py          # build/steve_cakes_bridge.mp4
MC_JAR=... python3 make_video.py stills 0.4 2.08 4.7                       # build/still_<t>.jpg
MC_JAR=... python3 make_video.py html                                      # build/scene.html, plays live in a browser
```
- New story: change `speed`, `wob` and `update(t)` at the bottom of `scene_template.html`; the world is built by `set(x, y, z, type)` calls above it.
- Different held block: swap the cake textures and the `texBox` rects in the cake loop.

## Gotchas
- Never commit the jar, extracted textures or `build/scene.html` (it embeds the textures): Mojang's assets aren't ours to redistribute. Rendered videos and screenshots are fine to post.
- `scene.html` loads three.js from jsDelivr, so the live page needs internet; the renderer serves it locally.
- Colour management is off and output is linear on purpose, so shading multiplies sRGB values like Minecraft does.
- Look at stills first: an early side camera at eye level made the 1-block bridge read as a wall; the shipped camera sits 3 blocks up, ahead and to the side.
- Steve's face is hidden by the stack except when he looks up; that's the joke.

## What it can't do
- No sound (the client jar has none; sounds live in the launcher's assets folder).
- Duration and resolution are fixed in the template (`DUR`, `W`, `H`); `DUR` in the env only changes how many frames are captured.
- Only the plains biome colours and the default Steve skin; no block lighting, shadows beyond the entity blob, or Minecraft's fancy 3D clouds.

## Dependencies (tested)
- Python 3 with Pillow; Node 22; three 0.187.0 (npm, auto-installed); Playwright 1.63 with Google Chrome for Testing 158; ffmpeg with libx264.
- Minecraft Java client jar 26.3 (any 1.19.3+ jar with `entity/player/wide/steve.png` should work).
