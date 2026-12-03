# bermuda-triangle

The complete code behind "6 Planes Vanished in the Bermuda Triangle…" (Story Time with Kenji, Nov 2026; 58.89 s, 1,766 frames, 1080×1920, 30 fps). It's a 3D low-poly conspiracy Short, one of ten built on `../conspiracy-kit` in the format of `../dead-internet-theory` and `../area-51`.
- **Story:** the triangle map, five Avenger torpedo bombers over the sea, a brass compass on his desk spinning, the formation flying into a storm wall, a Mariner flying boat fading into the dusk, "6 planes, 27 men", the stickies (aliens? Atlantis? a magnetic vortex?), freighters and tankers in a busy sea with a storm rolling in, the lead bomber dropping out of the night sky, a flash of fire on the horizon seen from a tanker, and the Coast Guard's own words.
- **Twist ending:** after "Just water." the compass spins, lightning flashes, and the camera pulls out of the room to show it floating alone on a stormy ocean.
- **3D throughout:** rendered with `../../shared/lowpoly-gl` on a CPU. The room, the room shots, the engine, the effects and the ship, tree and sky builders come from `../conspiracy-kit`; the man is `../hooded-man`.
- **The channel's sound and text:** the voice is `../storytime-narrator` (am_michael), the music is `../storytime-music` in C-sharp minor, and the captions come from `../storytime-kit`.

![preview](preview.png)

**Used in:** 6 Planes Vanished in the Bermuda Triangle…, Story Time with Kenji, Nov 2026 (delivered as `bermuda_triangle.mp4`).
- **Render time:** 24.7 min for the 1,766 frames, as two parallel halves (`render --part 0/2` and `1/2`) on a 2-core cloud session that was also building other episodes, then about 2 min for the final encode (114 MB at CRF 21, -14.8 LUFS integrated).
- **Verified from this folder:** the delivered video was built here, end to end: `build_all.py` (89 mesh parts, 42,733 triangles, 17 textures), `make_video.py narrate`, `make_audio.py`, `make_video.py render` (all 13 scenes), `final`, `preview` and `thumb.py`.
- **From a fresh clone of the branch:** after `./setup.sh kids-songs` (which fetched the fonts and the Kokoro model; bpy was already installed): `build_all.py` gave identical meshes and textures; `make_audio.py`, with the delivered narration copied in, gave a byte-identical mix; `render compass` gave a scene file byte-identical to the delivered `s03.mp4`.

## YouTube copy
- **Title:** 6 Planes Vanished in the Bermuda Triangle…
- **Description:** December 5, 1945: five Navy bombers vanished off Florida. Then the plane sent to find them vanished too. Here's what really happened. #bermudatriangle #flight19 #mystery #ocean #shorts
- **Thumbnail:** `build/thumb_b.png` from `thumb.py`: the brass compass on his desk, needle spinning. No text.

## Files
- `story.py`: the 28 caption lines, as (scene, caption[, spoken text]).
- `layout.py`: where everything sits: the room (with a compass on the desk, `COMPASS_LOCAL`) and the open sea 3 km away (`SEA`). It also holds the board items, pins and strings, the lamp and the desk.
- `textures.py`: the triangle map, the Coast Guard card, "6 planes / 27 men", the Flight 19 photo, the date, the shipping card, the compass face and the CRT radar. All drawn with Pillow.
- `build_sets.py`: the compass, an outer shell for the room (for the pull-out), day, storm, dusk and night skies, stars, clouds, the storm wall, the Avenger, the Mariner, freighters, a tanker and lightning bolts.
- `build_all.py`: textures, then `../hooded-man`, then the sets, into `build/assets.npz` (needs bpy).
- `shots.py`: one function per scene (13 scenes). `ocean()` rebuilds the sea around the camera every frame (`kit_vehicles.ocean_mesh`); `formation()` flies the five bombers.
- `make_video.py`: the episode's settings for `../conspiracy-kit/kit_engine.py` (`TAIL_EXTRA` = 3.4 s of silence after the last line for the twist, `REMAP`, `PAUSES`, the cut dip and the end fade) and its commands: `narrate`, `times`, `stills`, `render`, `final`, `preview`.
- `make_audio.py`: the C-sharp minor organ (`cs-minor`), the effect cues, mixed at −14 LUFS by `../conspiracy-kit/kit_sfx.py`.
- `thumb.py`: three no-text thumbnail candidates; `b` is the pick.
- `paths.py`: puts `../conspiracy-kit` (and through it the sibling props) on `sys.path`.
- `style.json`: the episode's facts: timing, scenes, music and sources.
- `3d/avenger.glb`: the Avenger torpedo bomber in this episode's colours as a glTF model, for the dashboard's 3D view and any glTF viewer. Rebuild it with `python3 ../../shared/glb-export/export_models.py avenger`.

## Reuse
```bash
./setup.sh kids-songs --bpy                 # from the repo root (also fetches ../conspiracy-kit's fonts)
cd kids-songs/bermuda-triangle
python3 build_all.py                        # textures + meshes -> build/assets.npz
python3 make_video.py narrate               # build/voice/, about 2.5 min
python3 make_video.py stills scenes         # one full-size still per scene -> build/stills_sheet.png
python3 make_audio.py                       # build/mix.wav
python3 make_video.py render                # build/scenes/s00.mp4 ...
python3 make_video.py final                 # build/bermuda_triangle.mp4 (BT.709, tagged, CRF 21)
python3 make_video.py preview               # redraws preview.png from the finished video
python3 thumb.py                            # build/thumb_a.png, thumb_b.png, thumb_c.png
```
- **Faster:** `render --part 0/2` and `render --part 1/2` in two processes, then a plain `render` to fill any gaps.
- **One scene again:** `render <scene>` re-renders it (a plain `render` skips scene files that exist), then `final`.
- **A new episode:** see `../conspiracy-kit/README.md`.

## Gotchas
- **The Coast Guard card** first paraphrased the Coast Guard; it now carries their exact words.
- **Propeller discs** read as grey plates on the planes and were taken out.
- **The ending sea** was too dark to read under the room; it's brighter, with lightning every 0.9 s.
- **Facts** were checked on Nov 28, 2026; the sources are in `style.json`.

## What it can't do
- No lip sync (he has no face) and no walking; he turns, gestures and leans.
- Each set is far from the others, so there are no camera moves between them, only cuts.
- No transparency except additive glows, beams and motes; no reflections or global illumination.

## Dependencies (tested)
- Python 3.13.18, bpy 5.3.0 (assets only), moderngl 5.13.0 on Mesa 25.2.8 llvmpipe, numpy 2.5.3, opencv-python-headless 5.0.0.93, pillow 12.3.0, skia-python 144.1, scipy 1.18.1, soundfile 0.14.0, kokoro-onnx 0.6.1 with onnxruntime 1.29.0
- ffmpeg 6.1.1 with libx264 and the `loudnorm` filter
- Fonts from `../conspiracy-kit/get_fonts.py` (Apache 2.0 and SIL OFL 1.1), plus DejaVu from `../storytime-kit/get_fonts.py`
