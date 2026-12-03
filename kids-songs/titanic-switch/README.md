# titanic-switch

The complete code behind "The Titanic Never Sank… Supposedly" (Story Time with Kenji, Nov 2026; 54.53 s, 1,636 frames, 1080×1920, 30 fps). It's a 3D low-poly conspiracy Short, one of ten built on `../conspiracy-kit` in the format of `../dead-internet-theory` and `../area-51`.
- **Story:** two identical four-funnel liners side by side, HMS Hawke ramming the Olympic, "Olympic to blame", the two ships swapping places in a night harbour like a shell game, the liner going down at night with its lights on, a 1998 book, the Belfast gantry with "Yard No. 400" and "401", a submarine's lights finding "401" on a propeller blade on the sea floor, the insurance sheet (cost £1.5M, insured £1M) and the Olympic sailing into the sunset.
- **Twist ending:** after "Case closed." the hull groans, water floods the room past his chest, and his hat floats alone.
- **3D throughout:** rendered with `../../shared/lowpoly-gl` on a CPU. The room, the room shots, the engine, the effects and the ship, tree and sky builders come from `../conspiracy-kit`; the man is `../hooded-man`.
- **The channel's sound and text:** the voice is `../storytime-narrator` (am_michael), the music is `../storytime-music` in F-sharp minor, and the captions come from `../storytime-kit`.

![preview](preview.png)

**Used in:** The Titanic Never Sank… Supposedly, Story Time with Kenji, Nov 2026 (delivered as `titanic_switch.mp4`).
- **Render time:** 19.8 min for the 1,636 frames, as two parallel halves (`render --part 0/2` and `1/2`) on a 2-core cloud session that was also building other episodes, then about 2 min for the final encode (101 MB at CRF 21, -14.4 LUFS integrated).
- **Verified from this folder:** the delivered video was built here, end to end: `build_all.py` (108 mesh parts, 69,250 triangles, 17 textures), `make_video.py narrate`, `make_audio.py`, `make_video.py render` (all 11 scenes), `final`, `preview` and `thumb.py`.
- **From a fresh clone of the branch:** after `./setup.sh kids-songs` (which fetched the fonts and the Kokoro model; bpy was already installed): `build_all.py` gave identical meshes and textures; `make_audio.py`, with the delivered narration copied in, gave a byte-identical mix; `render prop` gave a scene file byte-identical to the delivered `s07.mp4`.

## YouTube copy
- **Title:** The Titanic Never Sank… Supposedly
- **Description:** One theory says the Titanic never sank and its twin, the Olympic, went down in an insurance scam. Then divers checked the propeller. #titanic #history #conspiracytheory #olympic #shorts
- **Thumbnail:** `build/thumb_b.png` from `thumb.py`: the liner going down at night with its lights on, a lifeboat lantern in front. No text.

## Files
- `story.py`: the 24 caption lines, as (scene, caption[, spoken text]).
- `layout.py`: where everything sits: the room, the open sea 3 km east (`SEA`, and the night harbour 3 km north of it), Belfast 3 km west (`YARD`) and the sea floor 3 km north (`DEEP`). It also holds the board items, pins and strings, the lamp and the desk.
- `textures.py`: the board papers (the two sisters, "Olympic to blame" with a photo of the hole, the 1998 book, the insurance sheet, the date, sticky notes), the yard-number boards, the "401" stamped on the propeller (RGBA), the CRT sonar and the phone feed. All drawn with Pillow.
- `build_sets.py`: a liner (black hull and red bottom split at the waterline, lit portholes found by ray-casting the hull, three propellers, smoke from the three working funnels, the Hawke's hole), HMS Hawke, an iceberg, lifeboats, a harbour quay; the Belfast gantry, two hulls, scaffolding and sheds; the wreck's stern, rudder, a wing propeller, rusticles and debris on a seabed.
- `build_all.py`: textures, then `../hooded-man`, then the sets, into `build/assets.npz` (needs bpy).
- `shots.py`: one function per scene (11 scenes). `s_switch` and `s_hawke` cut from 3D to the board mid-scene (`Sub`); `flood_mesh()` is the rising water; the hat floats off his head (`HAT_PARTS`, `hat_local`).
- `make_video.py`: the episode's settings for `../conspiracy-kit/kit_engine.py` (`TAIL_EXTRA` = 3.4 s of silence after the last line for the twist, `REMAP`, `PAUSES`, the cut dip and the end fade) and its commands: `narrate`, `times`, `stills`, `render`, `final`, `preview`.
- `make_audio.py`: the F-sharp minor organ (`fs-minor`), the effect cues, mixed at −14 LUFS by `../conspiracy-kit/kit_sfx.py`.
- `thumb.py`: three no-text thumbnail candidates; `b` is the pick.
- `paths.py`: puts `../conspiracy-kit` (and through it the sibling props) on `sys.path`.
- `style.json`: the episode's facts: timing, scenes, music and sources.
- `3d/liner.glb`: the liner from `liner_parts()` as a glTF model (6,762 triangles; no smoke or gash), for the dashboard's 3D view and any glTF viewer. Rebuild it with `python3 ../../shared/glb-export/export_models.py liner`.

## Reuse
```bash
./setup.sh kids-songs --bpy                 # from the repo root (also fetches ../conspiracy-kit's fonts)
cd kids-songs/titanic-switch
python3 build_all.py                        # textures + meshes -> build/assets.npz
python3 make_video.py narrate               # build/voice/, about 2.5 min
python3 make_video.py stills scenes         # one full-size still per scene -> build/stills_sheet.png
python3 make_audio.py                       # build/mix.wav
python3 make_video.py render                # build/scenes/s00.mp4 ...
python3 make_video.py final                 # build/titanic_switch.mp4 (BT.709, tagged, CRF 21)
python3 make_video.py preview               # redraws preview.png from the finished video
python3 thumb.py                            # build/thumb_a.png, thumb_b.png, thumb_c.png
```
- **Faster:** `render --part 0/2` and `render --part 1/2` in two processes, then a plain `render` to fill any gaps.
- **One scene again:** `render <scene>` re-renders it (a plain `render` skips scene files that exist), then `final`.
- **A new episode:** see `../conspiracy-kit/README.md`.

## Gotchas
- **Z-fighting:** with the default near plane (0.02 m) and a 9 km far plane, the "401" decal flickered into the blade. Outdoor shots now use a 1 m near plane (0.3 m underwater) and the decal sits 5 cm off the blade.
- **RGBA decals** need `tmode=3` (alpha test); without it the transparent pixels draw as a dark rectangle.
- **Underwater lights** fall off with distance squared, so the submarine's spots scale their energy with the distance to the target.
- **Sun glare:** with the sun ahead of the camera the sea turned white in the Hawke shot; the sun now comes from behind.
- **Strings** may only join pinned cards (`PIN_COL`); a string to a sticky note raised `KeyError`.
- **Facts** were checked on Nov 28, 2026; the sources are in `style.json`.

## What it can't do
- No lip sync (he has no face) and no walking; he turns, gestures and leans.
- Each set is far from the others, so there are no camera moves between them, only cuts.
- No transparency except additive glows, beams and motes; no reflections or global illumination.

## Dependencies (tested)
- Python 3.13.18, bpy 5.3.0 (assets only), moderngl 5.13.0 on Mesa 25.2.8 llvmpipe, numpy 2.5.3, opencv-python-headless 5.0.0.93, pillow 12.3.0, skia-python 144.1, scipy 1.18.1, soundfile 0.14.0, kokoro-onnx 0.6.1 with onnxruntime 1.29.0
- ffmpeg 6.1.1 with libx264 and the `loudnorm` filter
- Fonts from `../conspiracy-kit/get_fonts.py` (Apache 2.0 and SIL OFL 1.1), plus DejaVu from `../storytime-kit/get_fonts.py`
