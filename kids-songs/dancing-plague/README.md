# dancing-plague

The complete code behind "In 1518, 400 People Couldn't Stop Dancing…" (Story Time with Kenji, Nov 2026; 56.06 s, 1,681 frames, 1080×1920, 30 fps). It's a 3D low-poly conspiracy Short, one of ten built on `../conspiracy-kit` in the format of `../dead-internet-theory` and `../area-51`.
- **Story:** a sunny Strasbourg street of half-timbered houses with the cathedral beyond, a woman in red stepping out and dancing alone while days and nights race past, the square filling with dancers by day and by torchlight, the physician card ("hot blood"), a stage with a drummer, a piper and a fiddler, dancers collapsing at dusk, the stickies (a curse? moldy bread?), famine, disease and fear, the curse of Saint Vitus, and the dancers standing still at a hillside chapel.
- **Twist ending:** after "It can't happen again." his foot starts tapping, the fiddle tune creeps back, and he dances, arms up, spinning, and can't stop.
- **3D throughout:** rendered with `../../shared/lowpoly-gl` on a CPU. The room, the room shots, the engine, the effects and the ship, tree and sky builders come from `../conspiracy-kit`; the man is `../hooded-man`.
- **The channel's sound and text:** the voice is `../storytime-narrator` (am_michael), the music is `../storytime-music` in E minor, and the captions come from `../storytime-kit`.

![preview](preview.png)

**Used in:** In 1518, 400 People Couldn't Stop Dancing…, Story Time with Kenji, Nov 2026 (delivered as `dancing_plague.mp4`).
- **Render time:** 22.2 min for the 1,681 frames, as two parallel halves (`render --part 0/2` and `1/2`) on a 2-core cloud session that was also building other episodes, then about 2 min for the final encode (108 MB at CRF 21, -14.7 LUFS integrated).
- **Verified from this folder:** the delivered video was built here, end to end: `build_all.py` (99 mesh parts, 69,547 triangles, 14 textures), `make_video.py narrate`, `make_audio.py`, `make_video.py render` (all 10 scenes), `final`, `preview` and `thumb.py`.
- **From a fresh clone of the branch:** after `./setup.sh kids-songs` (which fetched the fonts and the Kokoro model; bpy was already installed): `build_all.py` gave identical meshes and textures; `make_audio.py`, with the delivered narration copied in, gave a byte-identical mix; `render truth` gave a scene file byte-identical to the delivered `s07.mp4`.

## YouTube copy
- **Title:** In 1518, 400 People Couldn't Stop Dancing…
- **Description:** July 1518, Strasbourg: one woman started dancing in the street. Within a month about 400 people had joined her, and some reportedly died. What really happened? #history #dancingplague #strasbourg #mystery #shorts
- **Thumbnail:** `build/thumb_b.png` from `thumb.py`: the torchlit square at night, packed with dancers. No text.

## Files
- `story.py`: the 31 caption lines, as (scene, caption[, spoken text]).
- `layout.py`: where everything sits: the room, Strasbourg 3 km away (`CITY`, the square at `SQUARE`, the stage at `STAGE`) and the shrine (`SHRINE`). It also holds the board items, pins and strings, the lamp and the desk.
- `textures.py`: the board papers (a Strasbourg engraving, the physician, famine/disease/fear, Saint Vitus, July 1518, sticky notes), the CRT chronicle page and the phone feed. All drawn with Pillow.
- `build_sets.py`: the street and square (jettied half-timbered houses with timber frames and steep gables, cobbles, a well, torches, the stage), the cathedral's nave, tower and spire, eight townspeople in two poses each, the woman in red, three musicians, and the hillside chapel with candles, rocks and pines.
- `build_all.py`: textures, then `../hooded-man`, then the sets, into `build/assets.npz` (needs bpy).
- `shots.py`: one function per scene (10 scenes). `dancer()` animates a person by swapping arms-down and arms-up meshes, with bob, sway and spin; `crowd()` scatters them; `s_end` drives the man's dance with `man.items`.
- `make_video.py`: the episode's settings for `../conspiracy-kit/kit_engine.py` (`TAIL_EXTRA` = 3.4 s of silence after the last line for the twist, `REMAP`, `PAUSES`, the cut dip and the end fade) and its commands: `narrate`, `times`, `stills`, `render`, `final`, `preview`.
- `make_audio.py`: the E minor organ (`e-minor`), the effect cues, mixed at −14 LUFS by `../conspiracy-kit/kit_sfx.py`.
- `thumb.py`: three no-text thumbnail candidates; `b` is the pick.
- `paths.py`: puts `../conspiracy-kit` (and through it the sibling props) on `sys.path`.
- `style.json`: the episode's facts: timing, scenes, music and sources.

## Reuse
```bash
./setup.sh kids-songs --bpy                 # from the repo root (also fetches ../conspiracy-kit's fonts)
cd kids-songs/dancing-plague
python3 build_all.py                        # textures + meshes -> build/assets.npz
python3 make_video.py narrate               # build/voice/, about 2.5 min
python3 make_video.py stills scenes         # one full-size still per scene -> build/stills_sheet.png
python3 make_audio.py                       # build/mix.wav
python3 make_video.py render                # build/scenes/s00.mp4 ...
python3 make_video.py final                 # build/dancing_plague.mp4 (BT.709, tagged, CRF 21)
python3 make_video.py preview               # redraws preview.png from the finished video
python3 thumb.py                            # build/thumb_a.png, thumb_b.png, thumb_c.png
```
- **Faster:** `render --part 0/2` and `render --part 1/2` in two processes, then a plain `render` to fill any gaps.
- **One scene again:** `render <scene>` re-renders it (a plain `render` skips scene files that exist), then `final`.
- **A new episode:** see `../conspiracy-kit/README.md`.

## Gotchas
- **The houses** first faced away from the street (the rotation's sign), showing blank backs.
- **Haze:** the first day fog washed everything out; it's a quarter as dense now.
- **The orbit** round the woman went inside the houses; it now stays in the street.
- **The collapse** didn't read in the crowd, so one dancer falls right in front of the camera.
- **The caption** covered SAINT VITUS at the bottom of its card, so `s_truth` aims lower on that card (`TRUTH_LIFT`); check a card's bottom line against the caption with `stills` before a full render.
- **Facts** were checked on Nov 28, 2026; the sources are in `style.json`.

## What it can't do
- No lip sync (he has no face) and no walking; he turns, gestures and leans.
- Each set is far from the others, so there are no camera moves between them, only cuts.
- No transparency except additive glows, beams and motes; no reflections or global illumination.

## Dependencies (tested)
- Python 3.13.18, bpy 5.3.0 (assets only), moderngl 5.13.0 on Mesa 25.2.8 llvmpipe, numpy 2.5.3, opencv-python-headless 5.0.0.93, pillow 12.3.0, skia-python 144.1, scipy 1.18.1, soundfile 0.14.0, kokoro-onnx 0.6.1 with onnxruntime 1.29.0
- ffmpeg 6.1.1 with libx264 and the `loudnorm` filter
- Fonts from `../conspiracy-kit/get_fonts.py` (Apache 2.0 and SIL OFL 1.1), plus DejaVu from `../storytime-kit/get_fonts.py`
