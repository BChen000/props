# philadelphia-experiment

The complete code behind "The Navy Made a Warship Vanish… Supposedly" (Story Time with Kenji, Nov 2026; 60.37 s, 1,811 frames, 1080×1920, 30 fps). It's a 3D low-poly conspiracy Short, one of ten built on `../conspiracy-kit` in the format of `../dead-internet-theory` and `../area-51`.
- **Story:** the USS Eldridge (DE-173) at a Philadelphia dock at night, a green fog, the ship flickering out in a green flash, popping in at Norfolk at dawn and vanishing again, a sailor stuck waist-deep in the deck, the letter signed "Carlos Allende", a 1955 UFO book, the deck log ("Philadelphia: never"), then degaussing: the ship's magnetic field as glowing loops, a moored mine below the hull, orange cables lighting up and the field shrinking away.
- **Twist ending:** after "It's just a story." a green glow fills the room, his head glitches apart, he vanishes, and he comes back stuck half-way out of the evidence board.
- **3D throughout:** rendered with `../../shared/lowpoly-gl` on a CPU. The room, the room shots, the engine, the effects and the ship, tree and sky builders come from `../conspiracy-kit`; the man is `../hooded-man`.
- **The channel's sound and text:** the voice is `../storytime-narrator` (am_michael), the music is `../storytime-music` in A minor, and the captions come from `../storytime-kit`.

![preview](preview.png)

**Used in:** The Navy Made a Warship Vanish… Supposedly, Story Time with Kenji, Nov 2026 (delivered as `philadelphia_experiment.mp4`).
- **Render time:** 20.8 min for the 1,811 frames, as two parallel halves (`render --part 0/2` and `1/2`) on a 2-core cloud session that was also building other episodes, then about 2 min for the final encode (109 MB at CRF 21, -14.7 LUFS integrated).
- **Verified from this folder:** the delivered video was built here, end to end: `build_all.py` (92 mesh parts, 38,019 triangles, 15 textures), `make_video.py narrate`, `make_audio.py`, `make_video.py render` (all 9 scenes), `final`, `preview` and `thumb.py`.
- **From a fresh clone of the branch:** after `./setup.sh kids-songs` (which fetched the fonts and the Kokoro model; bpy was already installed): `build_all.py` gave identical meshes and textures; `make_audio.py`, with the delivered narration copied in, gave a byte-identical mix; `render norfolk` gave a scene file byte-identical to the delivered `s03.mp4`.

## YouTube copy
- **Title:** The Navy Made a Warship Vanish… Supposedly
- **Description:** The legend says that in 1943 the Navy made the USS Eldridge invisible, teleported it, and left sailors stuck in the steel. Here's where the story really came from. #philadelphiaexperiment #navy #ww2 #conspiracytheory #shorts
- **Thumbnail:** `build/thumb_a.png` from `thumb.py`: him stuck half-way out of the evidence board. No text.

## Files
- `story.py`: the 30 caption lines, as (scene, caption[, spoken text]).
- `layout.py`: where everything sits: the room, the dock at Philadelphia (`DOCK`) and at Norfolk (`NORF`), the deck (`DECK`) and the open sea (`OPEN`). It also holds the board items, pins and strings, the lamp and the desk.
- `textures.py`: the board papers (the ship photo, the Allende letter, the UFO book, the deck log, the date, a route map, sticky notes), the hull number 173 (RGBA), the CRT magnetometer trace and the phone feed. All drawn with Pillow.
- `build_sets.py`: a destroyer escort (grey hull, red bottom, hull number, deck lights, two degaussing loops, the dipole field loops), the dock (quay, sheds, a portal crane, lamps, bollards, a far shore with lights), the deck (plates, rivets, bulkhead, door, lamp, gun, rail, two sailors) and the sea surface seen from below with a moored mine.
- `build_all.py`: textures, then `../hooded-man`, then the sets, into `build/assets.npz` (needs bpy).
- `shots.py`: one function per scene (9 scenes). `flicker()` stutters the ship out; `field_item()` scales the field loops about the ship's centre; the stuck man is `man.items` with his root inside the wall and a 45-degree lean.
- `make_video.py`: the episode's settings for `../conspiracy-kit/kit_engine.py` (`TAIL_EXTRA` = 3.2 s of silence after the last line for the twist, `REMAP`, `PAUSES`, the cut dip and the end fade) and its commands: `narrate`, `times`, `stills`, `render`, `final`, `preview`.
- `make_audio.py`: the A minor organ (`a-minor`), the effect cues, mixed at −14 LUFS by `../conspiracy-kit/kit_sfx.py`.
- `thumb.py`: three no-text thumbnail candidates; `a` is the pick.
- `paths.py`: puts `../conspiracy-kit` (and through it the sibling props) on `sys.path`.
- `style.json`: the episode's facts: timing, scenes, music and sources.
- `3d/warship.glb`: the destroyer escort from `ship()` as a glTF model, with its lights and degaussing coils glowing (no field lines or hull number), for the dashboard's 3D view and any glTF viewer. Rebuild it with `python3 ../../shared/glb-export/export_models.py warship`.

## Reuse
```bash
./setup.sh kids-songs --bpy                 # from the repo root (also fetches ../conspiracy-kit's fonts)
cd kids-songs/philadelphia-experiment
python3 build_all.py                        # textures + meshes -> build/assets.npz
python3 make_video.py narrate               # build/voice/, about 2.5 min
python3 make_video.py stills scenes         # one full-size still per scene -> build/stills_sheet.png
python3 make_audio.py                       # build/mix.wav
python3 make_video.py render                # build/scenes/s00.mp4 ...
python3 make_video.py final                 # build/philadelphia_experiment.mp4 (BT.709, tagged, CRF 21)
python3 make_video.py preview               # redraws preview.png from the finished video
python3 thumb.py                            # build/thumb_a.png, thumb_b.png, thumb_c.png
```
- **Faster:** `render --part 0/2` and `render --part 1/2` in two processes, then a plain `render` to fill any gaps.
- **One scene again:** `render <scene>` re-renders it (a plain `render` skips scene files that exist), then `final`.
- **A new episode:** see `../conspiracy-kit/README.md`.

## Gotchas
- **Underwater** frames were black below the hull until the env's `bg` was set to the fog colour (nothing else is drawn there).
- **The stuck sailor** was washed out by a green light half a metre away; it's further and dimmer now.
- **Norfolk at dawn** was washed out; exposure and fog came down and the camera moved to the water side.
- **Facts** were checked on Nov 28, 2026; the sources are in `style.json`.

## What it can't do
- No lip sync (he has no face) and no walking; he turns, gestures and leans.
- Each set is far from the others, so there are no camera moves between them, only cuts.
- No transparency except additive glows, beams and motes; no reflections or global illumination.

## Dependencies (tested)
- Python 3.13.18, bpy 5.3.0 (assets only), moderngl 5.13.0 on Mesa 25.2.8 llvmpipe, numpy 2.5.3, opencv-python-headless 5.0.0.93, pillow 12.3.0, skia-python 144.1, scipy 1.18.1, soundfile 0.14.0, kokoro-onnx 0.6.1 with onnxruntime 1.29.0
- ffmpeg 6.1.1 with libx264 and the `loudnorm` filter
- Fonts from `../conspiracy-kit/get_fonts.py` (Apache 2.0 and SIL OFL 1.1), plus DejaVu from `../storytime-kit/get_fonts.py`
