# hat-man

The complete code behind "Strangers Keep Seeing the Same Man…" (Story Time with Kenji, Nov 2026; 54.42 s, 1,632 frames, 1080×1920, 30 fps). It's a 3D low-poly conspiracy Short, one of ten built on `../conspiracy-kit` in the format of `../dead-internet-theory` and `../area-51`.
- **Story:** the faceless hooded man in the fedora explains the Hat Man of sleep paralysis in his evidence-board room. It cuts to a dark bedroom with a moonlit window over the headboard, the sleeper's view of a figure in a fedora standing in the corner, the 8% statistic on a clipping, a CRT sleep chart, the dream seen from the bed, the names card (the Old Hag, kanashibari, the Hat Man) and the sightings online.
- **Twist ending:** after "Just go back to sleep." the camera is the sleeper again, and the figure in the corner is him: he steps to the bedside and leans in over the camera.
- **3D throughout:** rendered with `../../shared/lowpoly-gl` on a CPU. The room, the room shots, the engine, the effects and the ship, tree and sky builders come from `../conspiracy-kit`; the man is `../hooded-man`.
- **The channel's sound and text:** the voice is `../storytime-narrator` (am_michael), the music is `../storytime-music` in C minor, and the captions come from `../storytime-kit`.

![preview](preview.png)

**Used in:** Strangers Keep Seeing the Same Man…, Story Time with Kenji, Nov 2026 (delivered as `hat_man.mp4`).
- **Render time:** 26.6 min for the 1,632 frames, as two parallel halves (`render --part 0/2` and `1/2`) on a 2-core cloud session that was also building other episodes, then about 2 min for the final encode (112 MB at CRF 21, -14.4 LUFS integrated).
- **Verified from this folder:** the delivered video was built here, end to end: `build_all.py` (83 mesh parts, 8,883 triangles, 18 textures), `make_video.py narrate`, `make_audio.py`, `make_video.py render` (all 11 scenes), `final`, `preview` and `thumb.py`.
- **From a fresh clone of the branch:** after `./setup.sh kids-songs` (which fetched the fonts and the Kokoro model; bpy was already installed): `build_all.py` gave identical meshes and textures; `make_audio.py`, with the delivered narration copied in, gave a byte-identical mix; `render names` gave a scene file byte-identical to the delivered `s07.mp4`.

## YouTube copy
- **Title:** Strangers Keep Seeing the Same Man…
- **Description:** Why do people all over the world wake up frozen and see the same faceless man in a hat? Have you ever seen him? #hatman #sleepparalysis #creepy #conspiracytheory #shorts
- **Thumbnail:** `build/thumb_b.png` from `thumb.py`: the Hat Man standing in the corner of the dark bedroom, seen from the bed. No text.

## Files
- `story.py`: the 31 caption lines, as (scene, caption[, spoken text]).
- `layout.py`: where everything sits: the room at the origin and the bedroom 3 km away (`BEDROOM`), with the window above the headboard (`WINDOW`). It also holds the board items, pins and strings, the lamp and the desk.
- `textures.py`: the board papers (a 3:33 clock, a witness sketch, a witness note, the names card, the 8% clipping, a sightings map), the CRT sleep chart (hypnogram), the night sky outside the window, the clock face and the phone feed. All drawn with Pillow.
- `build_sets.py`: the room, and the bedroom: bed, nightstand and clock, door, the window above the headboard with moonlight through it.
- `build_all.py`: textures, then `../hooded-man`, then the sets, into `build/assets.npz` (needs bpy).
- `shots.py`: one function per scene (11 scenes). `hatman()` poses the figure in the bedroom; `pov_cam()` is the sleeper's eyes, with small saccades.
- `make_video.py`: the episode's settings for `../conspiracy-kit/kit_engine.py` (`TAIL_EXTRA` = 2.2 s of silence after the last line for the twist, `REMAP`, `PAUSES`, the cut dip and the end fade) and its commands: `narrate`, `times`, `stills`, `render`, `final`, `preview`.
- `make_audio.py`: the C minor organ (`c-minor`), the effect cues, mixed at −14 LUFS by `../conspiracy-kit/kit_sfx.py`.
- `thumb.py`: three no-text thumbnail candidates; `b` is the pick.
- `paths.py`: puts `../conspiracy-kit` (and through it the sibling props) on `sys.path`.
- `style.json`: the episode's facts: timing, scenes, music and sources.

## Reuse
```bash
./setup.sh kids-songs --bpy                 # from the repo root (also fetches ../conspiracy-kit's fonts)
cd kids-songs/hat-man
python3 build_all.py                        # textures + meshes -> build/assets.npz
python3 make_video.py narrate               # build/voice/, about 2.5 min
python3 make_video.py stills scenes         # one full-size still per scene -> build/stills_sheet.png
python3 make_audio.py                       # build/mix.wav
python3 make_video.py render                # build/scenes/s00.mp4 ...
python3 make_video.py final                 # build/hat_man.mp4 (BT.709, tagged, CRF 21)
python3 make_video.py preview               # redraws preview.png from the finished video
python3 thumb.py                            # build/thumb_a.png, thumb_b.png, thumb_c.png
```
- **Faster:** `render --part 0/2` and `render --part 1/2` in two processes, then a plain `render` to fill any gaps.
- **One scene again:** `render <scene>` re-renders it (a plain `render` skips scene files that exist), then `final`.
- **A new episode:** see `../conspiracy-kit/README.md`.

## Gotchas
- **Dark shots:** the first bedroom shots were unreadable. The window moved above the headboard, the bed shot became over-the-shoulder, the POV got gaze targets, and a soft face light was added.
- **Hidden card:** the 8% clipping sat behind him in the talk shots and moved to (-0.98, 1.90).
- **Names card:** at 0.8 m the map and the names card were wider than the portrait frame, so `names` was re-rendered at 1.1 m (`render names`, then `final`).
- **Facts** were checked on Nov 28, 2026; the sources are in `style.json`.

## What it can't do
- No lip sync (he has no face) and no walking; he turns, gestures and leans.
- Each set is far from the others, so there are no camera moves between them, only cuts.
- No transparency except additive glows, beams and motes; no reflections or global illumination.

## Dependencies (tested)
- Python 3.13.18, bpy 5.3.0 (assets only), moderngl 5.13.0 on Mesa 25.2.8 llvmpipe, numpy 2.5.3, opencv-python-headless 5.0.0.93, pillow 12.3.0, skia-python 144.1, scipy 1.18.1, soundfile 0.14.0, kokoro-onnx 0.6.1 with onnxruntime 1.29.0
- ffmpeg 6.1.1 with libx264 and the `loudnorm` filter
- Fonts from `../conspiracy-kit/get_fonts.py` (Apache 2.0 and SIL OFL 1.1), plus DejaVu from `../storytime-kit/get_fonts.py`
