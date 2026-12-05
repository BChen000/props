# minecraft-steve-cakes

A 5-second Three.js Minecraft animation: Steve walks across a one-block-wide oak plank bridge over a water channel, holding a stack of five cakes, with a camera that follows him from the side. All textures come from GJ's own Minecraft client jar at build time, so none are stored here.

![preview](preview.png)

**Used in:** the "same prompt, 5 effort levels" Minecraft test video (Dec 2026), as the medium-effort run.
- `out/steve_cakes.mp4`: 5.0 s, 150 frames, 1280×720, 30 fps; rendered in about 20 s on a 2-core cloud session.
- Re-run from a fresh clone with the 26_3 client jar: the frame at 2.5 s matched the original render pixel for pixel.

## Files
- `get_textures.py`: copies the 9 textures (Steve's skin, cake top, side and bottom, oak planks, animated water, grass top, dirt, stone) out of a Minecraft client jar into `build/tex/`.
- `scene.js`: the whole scene. Steve is built from boxes with the standard 64×64 skin UV layout (head and hat layer, body, arms and legs on pivots); cakes are 14×8×14 px boxes; the water steps through its 32 animation frames at 10 fps. `renderAt(t)` draws the frame at time `t`.
- `build.py`: settings block at the top (`W`, `H`, `DUR`, `CAKES`, from the environment); writes a single self-contained `out/steve_cakes.html` with Three.js and the textures inlined, which loops the animation live in any browser.
- `render.py`: opens that page in headless Chrome (SwiftShader), captures every frame at exact times and encodes `out/steve_cakes.mp4` with ffmpeg. `STILL=<seconds>` writes one frame to `out/still.png` instead.
- `style.json`: sizes, colours, tints, motion and camera values.

## Reuse
```bash
cd shared/minecraft-steve-cakes
npm install                                     # three@0.160.0
python get_textures.py ~/Library/Application\ Support/minecraft/versions/<version>/<version>.jar
python build.py                                 # -> out/steve_cakes.html
STILL=2.5 python render.py                      # -> out/still.png
python render.py                                # -> out/steve_cakes.mp4
CAKES=8 DUR=6 python build.py && DUR=6 python render.py   # a taller stack, a longer walk
```

## Gotchas
- Five cakes stack above Steve's head and hide his face from the front, which is why the camera sits to his side.
- The cake textures have a 1-pixel transparent border; `scene.js` maps UVs to the inner 14 px, or black edges show.
- Grass and water textures are grayscale in the jar and are tinted in code (`style.json` → `tints`).
- `render.py` needs `DUR`, `W` and `H` to match what `build.py` was run with.

## What it can't do
- No grass block sides, shadows, sounds or other mobs; the banks show dirt on their sides.
- The walk is a simple sine swing, not Minecraft's exact animation.
- Textures from another version only work if the same file paths exist in its jar.

## Dependencies (tested)
- Python 3 with `playwright` (Python package) and Pillow for the preview
- Google Chrome (or Chromium) and ffmpeg
- Node/npm for `three@0.160.0`
- Minecraft client jar 26_3 (Mojang's textures, not redistributed here)
