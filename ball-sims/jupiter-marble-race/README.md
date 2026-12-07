# jupiter-marble-race (game template)

One command for a "Which face wins the Jupiter marble race?" Short: five face marbles race 3 laps on a ribbon track that winds around a banded Jupiter. The Short opens on a face picker card and a 3-2-1-GO! countdown. During the race, a timer pill with a progress bar sits at the top, a column of face chips on the left shows the race order, and captions read "X catches the jet stream" when a marble gets a speed boost. There's a wide "3 laps around Jupiter" shot, a head-on shot, a slow-motion "Photo finish..." under the finish arch and a podium card with times and gaps. It rebuilds the look of a reference Short GJ sent (Dec 2026). It renders on the CPU with `../../shared/lowpoly-gl` and skia: no Blender, no GPU.

![preview](preview.png)

**Used in:** not in a posted video yet; built Dec 1, 2026 from GJ's reference ("Who Wins the Jupiter Marble Race?", 65.9 s, 1080×1920). Verified on a 2-core cloud session from this folder, with the built-in cartoon racers and seed 7:
- `RES=540x960 python3 make_video.py` rendered the whole Short (1,744 frames, 58.1 s, Lady Luna wins by 0.014 s) and its soundtrack in 3 min 51 s (−1.1 dBFS peak, −23.1 dB mean).
- `python3 make_video.py --stills 0.8,17,23.5,56` made four full-size stills (the preview above) in a few seconds.
- `python3 sim.py --search 1-40` ranked 40 races in 23 s.

## How it works
1. **Racers** (`faces.py`): any images in `faces/` become racers (the file name becomes the name, `_` → space, and a `1-` order prefix is dropped). Each image is cropped square. Wrapped round a marble, the face covers the front half and a mirrored copy covers the back, like the reference. With no images, five original cartoon faces are drawn in skia.
2. **The set** (`geo.py`, `textures.py`): the track is one closed curve around the planet: radius 9.8 with 3- and 7-lobe wobble, 2.6 units of rise and fall and gentle banking, about 71 units a lap. It's swept into a dark road with orange centre dashes and beige side ribbons, plus an underside. Jupiter is an equirectangular texture made in numpy: warped belts, pale poles and a red spot. There are also three moons, a finish arch at s = 0 and a starfield projected from fixed directions, so it moves with the camera.
3. **The race** (`sim.py`): this isn't rigid-body physics. Speeds wander smoothly. Jet-stream zones (two a lap) give a ramped boost to marbles that catch them. A marble right behind another gets a small slipstream, and trailers get a little catch-up, so the finish stays close. Marbles change lanes to keep out of each other. `--search` ranks seeds by a photo finish and lead changes.
4. **Shots** (`make_video.py`): the picker card over the wide shot, the countdown on the grid, then a chase camera that follows the leader (smoothed). The wide orbit shot runs at `WIDE_AT` and the head-on shot at `FRONT_AT`. The finish camera looks back through the arch, with the last 1.2 s before the win slowed to 0.45×. Then the podium card. The key light follows the camera from over its left shoulder, so the planet's near side is always lit.
5. **Overlays and sound** (`hud.py`, `audio.py`): everything in the screenshots above; a synthesized pad, rumble, countdown beeps, a GO chord, jet-stream whooshes, a heartbeat under the photo finish and a podium fanfare.

## Files
| file | what |
|---|---|
| `settings.py` | **every setting**: racers, race tuning, set sizes and colours, timeline, text; `EPISODE=<name>` runs `episodes/<name>.py` after it |
| `geo.py` | `Track` (curve, frames, meshes, arch), smooth-shaded grid meshes, the sphere, `marble_matrix` (rolling) |
| `textures.py` | Jupiter's bands, moon textures, the face wrap |
| `faces.py` | racers from `faces/` or the cartoon faces; `python3 faces.py` writes `build/faces.png` |
| `sim.py` | the race, `--search a-b` |
| `hud.py` | timer, chips, captions, countdown, titles, picker card, podium card |
| `audio.py` | the soundtrack |
| `make_video.py` | the whole pipeline; `--stills t1,t2` (video seconds), `--max-frames n` |
| `episodes/marble-pop.py` | Marble Pop's house rules: no captions or shot titles |
| `style.json` | the values above in one place |

## Reuse
```bash
./setup.sh ball-sims && pip install moderngl      # numpy, opencv, skia-python, Pillow; Poppins via ../style-kit/get_fonts.py
cd ball-sims/jupiter-marble-race
python3 make_video.py --stills 0.8,4,17,56        # check the look first (build/stills/)
RES=540x960 python3 make_video.py                 # half-size draft, ~4 min
python3 make_video.py                             # -> build/Jupiter_Marble_Race.mp4 + build/thumbnail.png (no text)
python3 sim.py --search 1-300                     # then SEED=<n> for a closer race
```
- **Your own faces:** drop 2–8 images into `faces/` (e.g. `1-Case_Baker.jpg`). `faces/` is gitignored: never commit photos of real people (repo rule).
- **Another planet:** change `PLANET_NAME`, the palette in `textures.jupiter()` and `COL_*` in an episode file.
- **Longer or shorter race:** `LAPS` and `BASE_SPEED` (race seconds ≈ `LAPS × 71.3 / BASE_SPEED`).
- **Marble Pop:** `EPISODE=marble-pop` drops the captions and shot titles (the channel's rule since Dec 2026). The countdown stays in the top third (`BIG_Y`), not the middle.

## Gotchas
- **Stills take video seconds, the shot settings take race seconds.** The race starts `T_PICK + T_COUNT` (4.0 s) into the video.
- **Cameras must stay on the road.** A camera offset wider than half the road (0.62) puts it outside a side ribbon, and the frame fills with beige wall. The first fly-by camera did that.
- **A fixed sun leaves the planet dark** from most chase angles: the planet sits just outside the chase camera's narrow 9:16 view, and the side you do see is unlit. That's why the key light follows the camera.
- **The chase camera follows the leader**, so the back of the pack can pass right under the lens when the field spreads out. Lower `SPEED_JITTER` or raise the catch-up in `sim.py` for a tighter pack.
- **Fontconfig warns** about `reset-dirs` on this image. It's harmless.

## What it can't do
- No real collisions: marbles avoid each other by changing lanes, so they never bump or knock each other off.
- The track is one fixed shape per lap (no branching, jumps or tubes). Change the curve in `Track.__init__`.
- Faces are stretched round the sphere like the reference, not projected as a decal, so they pinch at the poles.
- No commentary voice or music bed (Marble Pop doesn't use a host voice).

## Dependencies (tested)
- Python 3.13, numpy, opencv-python-headless, skia-python, Pillow, moderngl 5.13 over EGL (Mesa llvmpipe), ffmpeg with libx264
- Font: Poppins (`../style-kit/get_fonts.py`)
