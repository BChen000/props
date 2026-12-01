# mkultra

The complete code behind "The CIA Secretly Drugged Americans… This One's Real" (Story Time with Kenji, Nov 2026; 57.33 s, 1,720 frames, 1080×1920, 30 fps). It's a 3D low-poly conspiracy Short, one of ten built on `../conspiracy-kit` in the format of `../dead-internet-theory` and `../area-51`.
- **Story:** the redacted MKULTRA sheet, a 1950s lab bench ending on a bottle labelled LSD-25, a dropper letting one drop fall into a cocktail and pulling back to a man at the bar, a safe-house photo, "30+ universities and institutions", a memo about an Army scientist and a New York hotel at night with one window open high up (no people shown), files burning in a barrel in 1973, archive lights flickering on in 1977 over a box of misfiled financial records, and the Senate hearing on the CRT.
- **Twist ending:** after "Enjoy your coffee." the camera goes to his mug, steam rising, then the picture melts: the colours rotate, the image waves and splits, and his faceless head leans in.
- **3D throughout:** rendered with `../../shared/lowpoly-gl` on a CPU. The room, the room shots, the engine, the effects and the ship, tree and sky builders come from `../conspiracy-kit`; the man is `../hooded-man`.
- **The channel's sound and text:** the voice is `../storytime-narrator` (am_michael), the music is `../storytime-music` in D minor, and the captions come from `../storytime-kit`.

![preview](preview.png)

**Used in:** The CIA Secretly Drugged Americans… This One's Real, Story Time with Kenji, Nov 2026 (delivered as `mkultra.mp4`).
- **Render time:** 23.9 min for the 1,720 frames, as two parallel halves (`render --part 0/2` and `1/2`) on a 2-core cloud session that was also building other episodes, then about 2 min for the final encode (118 MB at CRF 21, -14.7 LUFS integrated).
- **Verified from this folder:** the delivered video was built here, end to end: `build_all.py` (117 mesh parts, 33,343 triangles, 17 textures), `make_video.py narrate`, `make_audio.py`, `make_video.py render` (all 11 scenes), `final`, `preview` and `thumb.py`.
- **From a fresh clone of the branch:** after `./setup.sh kids-songs` (which fetched the fonts and the Kokoro model; bpy was already installed): `build_all.py` gave identical meshes and textures; `narrate` gave a byte-identical narration and timeline; `make_audio.py` gave a byte-identical mix; `render lsd` gave a scene file byte-identical to the delivered `s03.mp4`.

## YouTube copy
- **Title:** The CIA Secretly Drugged Americans… This One's Real
- **Description:** Project MKUltra: from 1953 the CIA tested LSD and other drugs on people who didn't know. In 1977 the Senate held hearings. It's all on the record. #mkultra #cia #history #truestory #shorts
- **Thumbnail:** `build/thumb_b.png` from `thumb.py`: the dropper over the cocktail, one drop just landed. No text.

## Files
- `story.py`: the 24 caption lines, as (scene, caption[, spoken text]).
- `layout.py`: where everything sits: the room (and the coffee mug, `MUG_LOCAL`), the lab (`LAB`), the bar (`BAR`, the glass at `GLASS`), the hotel (`HOTEL`, the open window at `OPEN_WIN`), the alley (`ALLEY`) and the archive (`ARCHIVE`). It also holds the board items, pins and strings, the lamp and the desk.
- `textures.py`: the board papers (the MKULTRA sheet, 1953, the safe-house photo, the universities list, the memo, sticky notes), the file-box labels, the LSD-25 label, the lab clock, the CRT hearing and the phone feed. All drawn with Pillow.
- `build_sets.py`: the lab (checkered floor, bench, bottles and flasks, a reel-to-reel, a clock, a fluorescent light), the bar (counter, backlit shelves, stools, lamps, four people, the glass, dropper and drop), the hotel street, the alley with the barrel and boxes, the archive aisle, and a white mug on the desk.
- `build_all.py`: textures, then `../hooded-man`, then the sets, into `build/assets.npz` (needs bpy).
- `shots.py`: one function per scene (11 scenes). `liquid_mesh()` ripples the cocktail after the drop; `curtain_mesh()` blows the curtain; `trip()` is the ending's per-frame image effect (`post_fn`).
- `make_video.py`: the episode's settings for `../conspiracy-kit/kit_engine.py` (`TAIL_EXTRA` = 3.4 s of silence after the last line for the twist, `REMAP`, `PAUSES`, the cut dip and the end fade) and its commands: `narrate`, `times`, `stills`, `render`, `final`, `preview`.
- `make_audio.py`: the D minor organ (`d-minor`), the effect cues, mixed at −14 LUFS by `../conspiracy-kit/kit_sfx.py`.
- `thumb.py`: three no-text thumbnail candidates; `b` is the pick.
- `paths.py`: puts `../conspiracy-kit` (and through it the sibling props) on `sys.path`.
- `style.json`: the episode's facts: timing, scenes, music and sources.

## Reuse
```bash
./setup.sh kids-songs --bpy                 # from the repo root (also fetches ../conspiracy-kit's fonts)
cd kids-songs/mkultra
python3 build_all.py                        # textures + meshes -> build/assets.npz
python3 make_video.py narrate               # build/voice/, about 2.5 min
python3 make_video.py stills scenes         # one full-size still per scene -> build/stills_sheet.png
python3 make_audio.py                       # build/mix.wav
python3 make_video.py render                # build/scenes/s00.mp4 ...
python3 make_video.py final                 # build/mkultra.mp4 (BT.709, tagged, CRF 21)
python3 make_video.py preview               # redraws preview.png from the finished video
python3 thumb.py                            # build/thumb_a.png, thumb_b.png, thumb_c.png
```
- **Faster:** `render --part 0/2` and `render --part 1/2` in two processes, then a plain `render` to fill any gaps.
- **One scene again:** `render <scene>` re-renders it (a plain `render` skips scene files that exist), then `final`.
- **A new episode:** see `../conspiracy-kit/README.md`.

## Gotchas
- **The room's mug** sits inside the CRT (it's at the desk's origin in `kit_build.room`), so this episode adds its own mug.
- **The trip** uses the engine's `post_fn` hook: a function the shot returns, run on each finished frame before the caption.
- **Caption:** "In 1973, the CIA's director" didn't match the spoken "the C.I.A. director"; `story.py` now says "the CIA director".
- **The pull-back** at the bar first ended on the back of a drinker's head; he moved beside the glass.
- **Facts** were checked on Nov 28, 2026; the sources are in `style.json`.

## What it can't do
- No lip sync (he has no face) and no walking; he turns, gestures and leans.
- Each set is far from the others, so there are no camera moves between them, only cuts.
- No transparency except additive glows, beams and motes; no reflections or global illumination.

## Dependencies (tested)
- Python 3.13.18, bpy 5.3.0 (assets only), moderngl 5.13.0 on Mesa 25.2.8 llvmpipe, numpy 2.5.3, opencv-python-headless 5.0.0.93, pillow 12.3.0, skia-python 144.1, scipy 1.18.1, soundfile 0.14.0, kokoro-onnx 0.6.1 with onnxruntime 1.29.0
- ffmpeg 6.1.1 with libx264 and the `loudnorm` filter
- Fonts from `../conspiracy-kit/get_fonts.py` (Apache 2.0 and SIL OFL 1.1), plus DejaVu from `../storytime-kit/get_fonts.py`
