# hollow-moon

The complete code behind "The Moon Rang Like a Bell for an Hour…" (Story Time with Kenji, Nov 2026; 54.10 s, 1,623 frames, 1080×1920, 30 fps). It's a 3D low-poly conspiracy Short, one of ten built on `../conspiracy-kit` in the format of `../dead-internet-theory` and `../area-51`.
- **Story:** the Apollo 12 ascent stage leaving the Moon and being sent back down, the dust plume behind the seismometer, a CRT seismograph ringing for most of an hour, a 1970 clipping ("Is the Moon a spaceship?"), the Moon cut open to a hollow, gridded inside that rings, then the real answer: dry, shattered rock (glowing rings spreading over the craters) and the solid iron core found in 2011.
- **Twist ending:** after "Nothing at all." a huge bell DONG shakes the room and dust falls; then, on the Moon, a glowing hatch slides open.
- **3D throughout:** rendered with `../../shared/lowpoly-gl` on a CPU. The room, the room shots, the engine, the effects and the ship, tree and sky builders come from `../conspiracy-kit`; the man is `../hooded-man`.
- **The channel's sound and text:** the voice is `../storytime-narrator` (am_michael), the music is `../storytime-music` in F minor, and the captions come from `../storytime-kit`.

![preview](preview.png)

**Used in:** The Moon Rang Like a Bell for an Hour…, Story Time with Kenji, Nov 2026 (delivered as `hollow_moon.mp4`).
- **Render time:** 21.2 min for the 1,623 frames, as two parallel halves (`render --part 0/2` and `1/2`) on a 2-core cloud session that was also building other episodes, then about 2 min for the final encode (78 MB at CRF 21, -14.3 LUFS integrated).
- **Verified from this folder:** the delivered video was built here, end to end: `build_all.py` (89 mesh parts, 45,576 triangles, 16 textures), `make_video.py narrate`, `make_audio.py`, `make_video.py render` (all 9 scenes), `final`, `preview` and `thumb.py`.
- **From a fresh clone of the branch:** after `./setup.sh kids-songs` (which fetched the fonts and the Kokoro model; bpy was already installed): `build_all.py` gave identical meshes and textures; `make_audio.py`, with the delivered narration copied in, gave a byte-identical mix; `render core` gave a scene file byte-identical to the delivered `s07.mp4`.

## YouTube copy
- **Title:** The Moon Rang Like a Bell for an Hour…
- **Description:** In 1969 NASA crashed a lander into the Moon on purpose, and the Moon kept shaking for almost an hour. Is it hollow? Here's what scientists found. #moon #nasa #apollo #conspiracytheory #shorts
- **Thumbnail:** `build/thumb_a.png` from `thumb.py`: the Moon cut open, hollow and glowing inside. No text.

## Files
- `story.py`: the 28 caption lines, as (scene, caption[, spoken text]).
- `layout.py`: where everything sits: the room, the lunar surface 3 km away (`MOON`, the impact point and the seismometer) and space 3 km the other way (`SPACE`). It also holds the board items, pins and strings, the lamp and the desk.
- `textures.py`: the seismogram strip (3840 px, scrolled on the CRT), the seismogram print, the 1970 clipping, the lunar module photo, the Moon sketch, the core diagram and the date card. All drawn with Pillow.
- `build_sets.py`: cratered ground, the lander and its ascent stage, the seismometer, Earth; in space the whole Moon, the cut-away Moon with its gridded inside, struts, pods and core, the half Moon with its layers, stars and the hatch.
- `build_all.py`: textures, then `../hooded-man`, then the sets, into `build/assets.npz` (needs bpy).
- `shots.py`: one function per scene (9 scenes). `s_crash` flies the ascent stage down; `s_truth` spreads seismic rings over the ground; `s_end` shakes the room, then cuts to the hatch.
- `make_video.py`: the episode's settings for `../conspiracy-kit/kit_engine.py` (`TAIL_EXTRA` = 3.2 s of silence after the last line for the twist, `REMAP`, `PAUSES`, the cut dip and the end fade) and its commands: `narrate`, `times`, `stills`, `render`, `final`, `preview`.
- `make_audio.py`: the F minor organ (`f-minor`), the effect cues, mixed at −14 LUFS by `../conspiracy-kit/kit_sfx.py`.
- `thumb.py`: three no-text thumbnail candidates; `a` is the pick.
- `paths.py`: puts `../conspiracy-kit` (and through it the sibling props) on `sys.path`.
- `style.json`: the episode's facts: timing, scenes, music and sources.

## Reuse
```bash
./setup.sh kids-songs --bpy                 # from the repo root (also fetches ../conspiracy-kit's fonts)
cd kids-songs/hollow-moon
python3 build_all.py                        # textures + meshes -> build/assets.npz
python3 make_video.py narrate               # build/voice/, about 2.5 min
python3 make_video.py stills scenes         # one full-size still per scene -> build/stills_sheet.png
python3 make_audio.py                       # build/mix.wav
python3 make_video.py render                # build/scenes/s00.mp4 ...
python3 make_video.py final                 # build/hollow_moon.mp4 (BT.709, tagged, CRF 21)
python3 make_video.py preview               # redraws preview.png from the finished video
python3 thumb.py                            # build/thumb_a.png, thumb_b.png, thumb_c.png
```
- **Faster:** `render --part 0/2` and `render --part 1/2` in two processes, then a plain `render` to fill any gaps.
- **One scene again:** `render <scene>` re-renders it (a plain `render` skips scene files that exist), then `final`.
- **A new episode:** see `../conspiracy-kit/README.md`.

## Gotchas
- **Overexposed ground:** the first sun was too strong for the grey regolith.
- **The seismometer** was buried in the terrain until it was placed at ground height.
- **The core and hatch shots** were too close and were pulled back.
- **Facts** were checked on Nov 28, 2026; the sources are in `style.json`.

## What it can't do
- No lip sync (he has no face) and no walking; he turns, gestures and leans.
- Each set is far from the others, so there are no camera moves between them, only cuts.
- No transparency except additive glows, beams and motes; no reflections or global illumination.

## Dependencies (tested)
- Python 3.13.18, bpy 5.3.0 (assets only), moderngl 5.13.0 on Mesa 25.2.8 llvmpipe, numpy 2.5.3, opencv-python-headless 5.0.0.93, pillow 12.3.0, skia-python 144.1, scipy 1.18.1, soundfile 0.14.0, kokoro-onnx 0.6.1 with onnxruntime 1.29.0
- ffmpeg 6.1.1 with libx264 and the `loudnorm` filter
- Fonts from `../conspiracy-kit/get_fonts.py` (Apache 2.0 and SIL OFL 1.1), plus DejaVu from `../storytime-kit/get_fonts.py`
