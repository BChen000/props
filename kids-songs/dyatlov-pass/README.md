# dyatlov-pass

The complete code behind "9 Hikers Cut Their Way Out of Their Tent…" (Story Time with Kenji, Nov 2026; 64.72 s, 1,941 frames, 1080×1920, 30 fps). It's a 3D low-poly conspiracy Short, one of ten built on `../conspiracy-kit` in the format of `../dead-internet-theory` and `../area-51`.
- **Story:** a night slope on Kholat Syakhl ("Dead Mountain"), the tent cut open from the inside, footprints in socks running downhill into the forest, the cedar by a burned-out fire, the injury clipping ("like a car crash"), the radioactive clothes card, the stickies (a yeti? aliens? a weapons test?), the Soviet report ("a compelling natural force") and the 2021 study: a slab of snow sliding onto the tent, with the simulation on the CRT.
- **Twist ending:** after "Case closed." a slash tears open in the evidence board behind him, like the tent, and snow blows into the room.
- **3D throughout:** rendered with `../../shared/lowpoly-gl` on a CPU. The room, the room shots, the engine, the effects and the ship, tree and sky builders come from `../conspiracy-kit`; the man is `../hooded-man`.
- **The channel's sound and text:** the voice is `../storytime-narrator` (am_michael), the music is `../storytime-music` in B minor, and the captions come from `../storytime-kit`.

![preview](preview.png)

**Used in:** 9 Hikers Cut Their Way Out of Their Tent…, Story Time with Kenji, Nov 2026 (delivered as `dyatlov_pass.mp4`).
- **Render time:** 25.9 min for the 1,941 frames, as two parallel halves (`render --part 0/2` and `1/2`) on a 2-core cloud session that was also building other episodes, then about 2 min for the final encode (131 MB at CRF 21, -14.6 LUFS integrated).
- **Verified from this folder:** the delivered video was built here, end to end: `build_all.py` (78 mesh parts, 86,444 triangles, 16 textures), `make_video.py narrate`, `make_audio.py`, `make_video.py render` (all 12 scenes), `final`, `preview` and `thumb.py`.
- **From a fresh clone of the branch:** after `./setup.sh kids-songs` (which fetched the fonts and the Kokoro model; bpy was already installed): `build_all.py` gave identical meshes and textures; `make_audio.py`, with the delivered narration copied in, gave a byte-identical mix; `render cedar` gave a scene file byte-identical to the delivered `s04.mp4`.

## YouTube copy
- **Title:** 9 Hikers Cut Their Way Out of Their Tent…
- **Description:** In 1959, nine hikers fled their tent into minus 25 degrees on a mountain the locals call Dead Mountain. Scientists think they finally know why. Yeti or avalanche? #dyatlovpass #unsolved #mystery #creepy #shorts
- **Thumbnail:** `build/thumb_c.png` from `thumb.py`: footprints in the snow running downhill into the dark forest. No text.

## Files
- `story.py`: the 32 caption lines, as (scene, caption[, spoken text]).
- `layout.py`: where everything sits: the room, and the mountain 3 km away (`MOUNT`): the tent's slope, the forest below and the cedar (`CEDAR`). It also holds the board items, pins and strings, the lamp and the desk.
- `textures.py`: the route map, the tent photo, the injury clipping, the radiation card, the Soviet report stamped CASE CLOSED, the 2021 study print, the CRT simulation and the theory notes. All drawn with Pillow.
- `build_sets.py`: a snow heightfield (a 23-degree slope above the tent, gentler below), ridges, a night sky with stars, the cut tent with its flap, a drift, skis, the footprints, about 560 spruces, the cedar, logs, embers and ash, and the snow slab.
- `build_all.py`: textures, then `../hooded-man`, then the sets, into `build/assets.npz` (needs bpy).
- `shots.py`: one function per scene (12 scenes). `s_slab` slides the slab down onto the tent (the tent squashes); `s_end` tears the slit open in the board.
- `make_video.py`: the episode's settings for `../conspiracy-kit/kit_engine.py` (`TAIL_EXTRA` = 3.0 s of silence after the last line for the twist, `REMAP`, `PAUSES`, the cut dip and the end fade) and its commands: `narrate`, `times`, `stills`, `render`, `final`, `preview`.
- `make_audio.py`: the B minor organ (`b-minor`), the effect cues, mixed at −14 LUFS by `../conspiracy-kit/kit_sfx.py`.
- `thumb.py`: three no-text thumbnail candidates; `c` is the pick.
- `paths.py`: puts `../conspiracy-kit` (and through it the sibling props) on `sys.path`.
- `style.json`: the episode's facts: timing, scenes, music and sources.

## Reuse
```bash
./setup.sh kids-songs --bpy                 # from the repo root (also fetches ../conspiracy-kit's fonts)
cd kids-songs/dyatlov-pass
python3 build_all.py                        # textures + meshes -> build/assets.npz
python3 make_video.py narrate               # build/voice/, about 2.5 min
python3 make_video.py stills scenes         # one full-size still per scene -> build/stills_sheet.png
python3 make_audio.py                       # build/mix.wav
python3 make_video.py render                # build/scenes/s00.mp4 ...
python3 make_video.py final                 # build/dyatlov_pass.mp4 (BT.709, tagged, CRF 21)
python3 make_video.py preview               # redraws preview.png from the finished video
python3 thumb.py                            # build/thumb_a.png, thumb_b.png, thumb_c.png
```
- **Faster:** `render --part 0/2` and `render --part 1/2` in two processes, then a plain `render` to fill any gaps.
- **One scene again:** `render <scene>` re-renders it (a plain `render` skips scene files that exist), then `final`.
- **A new episode:** see `../conspiracy-kit/README.md`.

## Gotchas
- **The slit** started too big; it's a diagonal slash now.
- **The slab shot** was unreadable from close up; the camera now watches from far downhill.
- **The cedar shot** was blocked by a small spruce on the camera path and by the cedar's own branches. That tree is now skipped in `build_sets.py` (the random draws are kept, so no other tree moves) and the camera sits 0.45 m above the snow, under the branches. The scene was re-rendered (`render cedar`, then `final`).
- **Facts** were checked on Nov 28, 2026; the sources are in `style.json`.

## What it can't do
- No lip sync (he has no face) and no walking; he turns, gestures and leans.
- Each set is far from the others, so there are no camera moves between them, only cuts.
- No transparency except additive glows, beams and motes; no reflections or global illumination.

## Dependencies (tested)
- Python 3.13.18, bpy 5.3.0 (assets only), moderngl 5.13.0 on Mesa 25.2.8 llvmpipe, numpy 2.5.3, opencv-python-headless 5.0.0.93, pillow 12.3.0, skia-python 144.1, scipy 1.18.1, soundfile 0.14.0, kokoro-onnx 0.6.1 with onnxruntime 1.29.0
- ffmpeg 6.1.1 with libx264 and the `loudnorm` filter
- Fonts from `../conspiracy-kit/get_fonts.py` (Apache 2.0 and SIL OFL 1.1), plus DejaVu from `../storytime-kit/get_fonts.py`
