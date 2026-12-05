# minecraft-steve-cakes-low

A 5-second three.js Minecraft clip: Steve carries a stack of five cakes across a one-block oak-plank bridge over animated water, between two grass islands, with the camera following from the side. Every texture is pulled at build time from your own Minecraft client jar, so no Mojang assets are stored in this repo.

![preview](preview.png)

**Used in:** GJ's "same prompt, 5 effort levels" Minecraft test videos (Dec 2026), as the low-effort run. Siblings: `../minecraft-steve-cakes` (medium) and `../minecraft-steve-cakes-high` (high).
- Verified from this folder with the 26.3 client jar: `python build.py <jar>` writes the self-contained HTML; `python render.py <jar>` writes a 1280×720, 30 fps, 150-frame, 5.000 s MP4 in about 24 s on 2 cores.
- Frames match the original render except for about 0.6% of pixels, because the cakes' small twist is now fixed instead of random.

## Files
- `scene.html`: the scene template. `SETTINGS` at the top holds length, cake count, bridge size, walk path, step rate, arm angle, colours and camera. `go(t)` draws the frame at time `t` (used by the renderer); without `?render` it loops live.
- `build.py`: reads 8 textures from the jar (Steve's wide skin, cake top/side/bottom, oak planks, grass top, dirt, water) and writes `out/steve_cake_bridge.html` with them inlined as base64. three.js 0.160 loads from unpkg (`THREE_URL` overrides).
- `render.py`: builds a render copy against a local three.js (npm), serves it, steps `go(t)` frame by frame in headless Chrome (SwiftShader) and encodes with ffmpeg.
- `style.json`: colours, lights, camera and proportions.

## Reuse
```bash
cd shared/minecraft-steve-cakes
python build.py /path/to/minecraft-client.jar      # -> out/steve_cake_bridge.html (open in a browser)
python render.py /path/to/minecraft-client.jar     # -> out/steve_cake_bridge.mp4
RES=1080x1920 python render.py <jar>               # vertical Short
PREVIEW_FRAME=1.33 python render.py <jar>          # one still -> out/frames/f0000.png
```
The client jar lives in `.minecraft/versions/<version>/<version>.jar`. Change cakes, timing or camera in `SETTINGS` in `scene.html`.

## Gotchas
- Grass and water textures are greyscale in the jar; the tints in `SETTINGS` colour them.
- `cake_side.png` is transparent around the edges; the UVs crop to its 14×8 pixel cake, or the see-through parts render black.
- The water texture is a 32-frame strip; the scene steps through it at 10 fps.
- Chrome blocks WebGL textures from `file://` images, which is why textures are inlined, and the renderer serves over local HTTP.
- `render.py` needs `pip install playwright`, Chrome or Chromium (`CHROME=` to point at one) and ffmpeg.

## What it can't do
- No sound, no Minecraft lighting engine or shadows, and Steve's outer skin layer (hat, jacket) isn't drawn.
- The top and bottom faces of Steve's body parts may be rotated against real Minecraft.
- One fixed scene; a new action means editing `draw()`.

## Dependencies (tested)
- Python 3, playwright 1.x with Google Chrome (SwiftShader WebGL), ffmpeg, npm (three 0.160.0)
- Minecraft Java client jar 26.3
