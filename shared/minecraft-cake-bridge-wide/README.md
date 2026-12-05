# minecraft-cake-bridge-wide

A 5-second 16:9 Three.js Minecraft animation of Steve carrying a wobbling tower of 5 cakes across a 1-block oak plank bridge over a ravine, with every texture and the skin read from a Minecraft Java `.jar` at run time.

![preview](preview.png)

**Used in:** GJ's "same prompt, 5 effort levels" Steve-and-cakes test (Dec 2026); the vertical, unlit run of the same prompt is `../minecraft-cake-bridge`. Unlike that one, this run is 16:9 with sun shadows and a ravine, and exports the MP4 inside the page. Verified from this folder with GJ's `26.3` client jar: `render.js` wrote a 1920×1080, 30 fps, 150-frame, 5.00 s H.264 MP4 in 136 s on a 2-core cloud session (SwiftShader), matching the delivered video at 41.9 dB PSNR; `STILLS=0.3,2.6,4.9` wrote the three stills. Not yet run on GJ's Mac: there the page should render the same file in seconds on the GPU.

## Files
- `cake-bridge.html`: the whole animation in one page. Drop a `.jar` (or a resource-pack `.zip`) on it; it reads the zip in the browser (`DecompressionStream`), tints grass/leaves/water like plains, builds the world with instanced blocks, Steve from the skin's UV layout, and encodes the MP4 with WebCodecs. Timing, path, camera and wobble settings are the constants at the top of the script (`W H FPS DUR`, `XS XE TA TD0 TD1`, `STRIDE`, `LEG_SWING`).
- `render.js`: headless render in a cloud session. Serves three.js and mp4-muxer from `node_modules`, uploads the jar, clicks Render and saves `out/steve-cake-bridge.mp4`; `STILLS=t1,t2,...` saves full-size JPEG stills instead.
- `style.json`: the shipped values.
- `package.json`: three 0.170.0, mp4-muxer 5.2.2, puppeteer-core.

## Reuse
```bash
cd shared/minecraft-cake-bridge-wide && npm install
STILLS=0.3,2.6,4.9 node render.js /path/to/26.3.jar   # look at stills first (~20 s)
node render.js /path/to/26.3.jar                       # full 5 s MP4, ~2.5 min on 2 cores
```
On the Mac: open `cake-bridge.html` in Chrome and drop `~/Library/Application Support/minecraft/versions/<v>/<v>.jar` on it (⌘⇧G in the picker).
`window.renderAt(t)` draws any moment, for stills or a new camera.

## Gotchas
- Minecraft textures are never committed: GJ attaches his jar (or links his Mac) each time. The preview is a frame grab of the render.
- Textures are found by path suffix, so 1.13+ (`block/…`) and older (`blocks/…`, `entity/steve.png`, 64×32 skins) both load; a missing one is named in the drop box.
- Grass top, grass side overlay, leaves and water are grayscale in the jar and must be tinted (`GRASS`, `FOLIAGE`, `WATER`).
- The page loads three.js and mp4-muxer from jsDelivr; `render.js` maps those URLs to `node_modules` because the cloud shell can't reach the CDN.
- `preserveDrawingBuffer: true` is needed for `VideoFrame(canvas)` and the stills.
- Browsers without H.264 WebCodecs fall back to a real-time MediaRecorder capture (WebM in Firefox).
- WebCodecs output isn't byte-identical between runs; compare by PSNR.

## What it can't do
- Only this one shot: no cuts, sound, other mobs or items, and only Steve's wide skin (no slim arms).
- No vertical 9:16 option yet (change `W`/`H` and the camera's `fov`/distance).
- Bedrock packs use other names and `.tga` leaves, so they don't load.

## Dependencies (tested)
Node 22, npm 10, three 0.170.0, mp4-muxer 5.2.2, puppeteer-core 23, Google Chrome for Testing 158 (headless, SwiftShader), ffmpeg/ffprobe to check the output.
