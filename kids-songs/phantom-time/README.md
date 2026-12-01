# phantom-time

The complete code behind "It's Not 2026… It's 1729" (Story Time with Kenji, Nov 2026; 57.00 s, 1,710 frames, 1080×1920, 30 fps). It's a 3D low-poly conspiracy Short, one of ten built on `../conspiracy-kit` in the format of `../dead-internet-theory` and `../area-51`.
- **Story:** a 1991 clipping and a timeline with 614 to 911 crossed out, an emperor and a pope on thrones under ANNO DOMINI M, Charlemagne's statue shattering on "Invented.", a monk writing by candlelight ("614 + 297"), the empty centuries and the 1582 calendar, Halley's comet crossing a medieval night sky three times, a Tang pagoda at dusk, Tang China lined up against the gap, and an oak stump's rings.
- **Twist ending:** after "It really is 2026." the camera pushes into the board's 2026 calendar, the page flips to 1729, the bulb turns to candle flicker, a bell tolls, and he turns to look.
- **3D throughout:** rendered with `../../shared/lowpoly-gl` on a CPU. The room, the room shots, the engine, the effects and the ship, tree and sky builders come from `../conspiracy-kit`; the man is `../hooded-man`.
- **The channel's sound and text:** the voice is `../storytime-narrator` (am_michael), the music is `../storytime-music` in G minor, and the captions come from `../storytime-kit`.

![preview](preview.png)

**Used in:** It's Not 2026… It's 1729, Story Time with Kenji, Nov 2026 (delivered as `phantom_time.mp4`).
- **Render time:** 22.8 min for the 1,710 frames, as two parallel halves (`render --part 0/2` and `1/2`) on a 2-core cloud session that was also building other episodes, then about 2 min for the final encode (111 MB at CRF 21, -14.7 LUFS integrated).
- **Verified from this folder:** the delivered video was built here, end to end: `build_all.py` (91 mesh parts, 51,171 triangles, 17 textures), `make_video.py narrate`, `make_audio.py`, `make_video.py render` (all 10 scenes), `final`, `preview` and `thumb.py`.
- **From a fresh clone of the branch:** after `./setup.sh kids-songs` (which fetched the fonts and the Kokoro model; bpy was already installed): `build_all.py` gave identical meshes and textures; `make_audio.py`, with the delivered narration copied in, gave a byte-identical mix; `render end` gave a scene file byte-identical to the delivered `s09.mp4`.

## YouTube copy
- **Title:** It's Not 2026… It's 1729
- **Description:** A 1991 theory says 297 years of the Middle Ages never happened, which would make this year 1729. Here's what the sky, China and tree rings say. #history #middleages #phantomtime #conspiracytheory #shorts
- **Thumbnail:** `build/thumb_a.png` from `thumb.py`: him at his board beside the calendar that now reads 1729. No text.

## Files
- `story.py`: the 25 caption lines, as (scene, caption[, spoken text]).
- `layout.py`: where everything sits: the room (the calendar is `p_year`), the hall (`HALL`), the courtyard (`COURT`), the scriptorium (`SCRIPT`), the town (`TOWN`), the pagoda (`PAGODA`) and the stump (`STUMP`). It also holds the board items, pins and strings, the lamp and the desk.
- `textures.py`: the board papers (the 1991 clipping, the timeline, the 2026 calendar and its 1729 page, the empty centuries, the 1582 calendar, Tang vs. the gap, sticky notes), the plaque, the open book, the tree rings, the CRT star chart and the phone feed. All drawn with Pillow.
- `build_sets.py`: the throne hall (columns, banners, candles, thrones, an emperor and a pope), the courtyard and the statue, the scriptorium (desk, book, candle, shelves, a monk), the town under the stars, the seven-tier pagoda and gate, and the stump in a clearing.
- `build_all.py`: textures, then `../hooded-man`, then the sets, into `build/assets.npz` (needs bpy).
- `shots.py`: one function per scene (10 scenes). `s_statue` shatters the statue with `man.explode` plus gravity; `comet_adds()` draws the comet from glows and two beam cones; `s_end` flips the card with `item_M` and `tex_over`.
- `make_video.py`: the episode's settings for `../conspiracy-kit/kit_engine.py` (`TAIL_EXTRA` = 2.6 s of silence after the last line for the twist, `REMAP`, `PAUSES`, the cut dip and the end fade) and its commands: `narrate`, `times`, `stills`, `render`, `final`, `preview`.
- `make_audio.py`: the G minor organ (`g-minor`), the effect cues, mixed at −14 LUFS by `../conspiracy-kit/kit_sfx.py`.
- `thumb.py`: three no-text thumbnail candidates; `a` is the pick.
- `paths.py`: puts `../conspiracy-kit` (and through it the sibling props) on `sys.path`.
- `style.json`: the episode's facts: timing, scenes, music and sources.

## Reuse
```bash
./setup.sh kids-songs --bpy                 # from the repo root (also fetches ../conspiracy-kit's fonts)
cd kids-songs/phantom-time
python3 build_all.py                        # textures + meshes -> build/assets.npz
python3 make_video.py narrate               # build/voice/, about 2.5 min
python3 make_video.py stills scenes         # one full-size still per scene -> build/stills_sheet.png
python3 make_audio.py                       # build/mix.wav
python3 make_video.py render                # build/scenes/s00.mp4 ...
python3 make_video.py final                 # build/phantom_time.mp4 (BT.709, tagged, CRF 21)
python3 make_video.py preview               # redraws preview.png from the finished video
python3 thumb.py                            # build/thumb_a.png, thumb_b.png, thumb_c.png
```
- **Faster:** `render --part 0/2` and `render --part 1/2` in two processes, then a plain `render` to fill any gaps.
- **One scene again:** `render <scene>` re-renders it (a plain `render` skips scene files that exist), then `final`.
- **A new episode:** see `../conspiracy-kit/README.md`.

## Gotchas
- **The timeline card** is wider than the portrait frame at the clipping's distance, so the camera eases out to 1.75 m for it.
- **The comet's** first pass was off the side of the frame (the portrait frame is narrow).
- **The calendar** first flipped before the camera got there; the push now starts with "It really is 2026." and the flip follows the line.
- **Facts** were checked on Nov 28, 2026; the sources are in `style.json`.

## What it can't do
- No lip sync (he has no face) and no walking; he turns, gestures and leans.
- Each set is far from the others, so there are no camera moves between them, only cuts.
- No transparency except additive glows, beams and motes; no reflections or global illumination.

## Dependencies (tested)
- Python 3.13.18, bpy 5.3.0 (assets only), moderngl 5.13.0 on Mesa 25.2.8 llvmpipe, numpy 2.5.3, opencv-python-headless 5.0.0.93, pillow 12.3.0, skia-python 144.1, scipy 1.18.1, soundfile 0.14.0, kokoro-onnx 0.6.1 with onnxruntime 1.29.0
- ffmpeg 6.1.1 with libx264 and the `loudnorm` filter
- Fonts from `../conspiracy-kit/get_fonts.py` (Apache 2.0 and SIL OFL 1.1), plus DejaVu from `../storytime-kit/get_fonts.py`
