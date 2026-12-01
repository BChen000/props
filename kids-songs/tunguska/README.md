# tunguska

The complete code behind "Something Exploded Over Siberia… and Left No Crater" (Story Time with Kenji, Nov 2026; 65.57 s, 1,967 frames, 1080×1920, 30 fps). It's a 3D low-poly conspiracy Short, one of ten built on `../conspiracy-kit` in the format of `../dead-internet-theory` and `../area-51`.
- **Story:** dawn over the taiga, a fireball almost as bright as the Sun, the forest falling in the shockwave, an aerial pass over 80 million flattened trees, the night sky glowing over an observatory in Ireland, the 1927 expedition finding the trees pointing away from one spot, the stickies (an alien ship? a black hole? antimatter?), a space rock bursting miles up, and Chelyabinsk in 2013.
- **Twist ending:** after "It's been 118 years." a light grows in the window behind him until the room whites out.
- **3D throughout:** rendered with `../../shared/lowpoly-gl` on a CPU. The room, the room shots, the engine, the effects and the ship, tree and sky builders come from `../conspiracy-kit`; the man is `../hooded-man`.
- **The channel's sound and text:** the voice is `../storytime-narrator` (am_michael), the music is `../storytime-music` in B-flat minor, and the captions come from `../storytime-kit`.

![preview](preview.png)

**Used in:** Something Exploded Over Siberia… and Left No Crater, Story Time with Kenji, Nov 2026 (delivered as `tunguska.mp4`).
- **Render time:** 24.4 min for the 1,967 frames, as two parallel halves (`render --part 0/2` and `1/2`) on a 2-core cloud session that was also building other episodes, then about 2 min for the final encode (127 MB at CRF 21, -14.6 LUFS integrated).
- **Verified from this folder:** the delivered video was built here, end to end: `build_all.py` (83 mesh parts, 230,797 triangles, 16 textures), `make_video.py narrate`, `make_audio.py`, `make_video.py render` (all 10 scenes), `final`, `preview` and `thumb.py`.
- **From a fresh clone of the branch:** after `./setup.sh kids-songs` (which fetched the fonts and the Kokoro model; bpy was already installed): `build_all.py` gave identical meshes and textures; `make_audio.py`, with the delivered narration copied in, gave a byte-identical mix; `render aerial` gave a scene file byte-identical to the delivered `s03.mp4`.

## YouTube copy
- **Title:** Something Exploded Over Siberia… and Left No Crater
- **Description:** In 1908 a blast flattened 80 million trees across 800 square miles of Siberia, and nobody found a crater. Aliens? A black hole? Here's what scientists think. #tunguska #space #asteroid #mystery #shorts
- **Thumbnail:** `build/thumb_a.png` from `thumb.py`: the fireball streaking over the taiga at dawn. No text.

## Files
- `story.py`: the 29 caption lines, as (scene, caption[, spoken text]).
- `layout.py`: where everything sits: the room, the taiga 3 km away (`TAIGA`) with the blast point and the flattened forest (`BLAST`, `FLAT`), and Ireland (`IRELAND`). It also holds the board items, pins and strings, the lamp and the desk.
- `textures.py`: the board papers and the newspaper the astronomer reads. All drawn with Pillow.
- `build_sets.py`: the taiga heightfield with about 1,700 low trees, the fireball sky, the rock; the scorched fallen forest (3,000 trunks, snags, a ring of standing trees, Kulik); the Irish hill, observatory and dome, the reader and his newspaper, and stars.
- `build_all.py`: textures, then `../hooded-man`, then the sets, into `build/assets.npz` (needs bpy).
- `shots.py`: one function per scene (10 scenes). `faller_mesh` builds the trees falling in the blast as one dynamic mesh; `s_truth` bursts the rock with shock motes and a ground ring.
- `make_video.py`: the episode's settings for `../conspiracy-kit/kit_engine.py` (`TAIL_EXTRA` = 2.8 s of silence after the last line for the twist, `REMAP`, `PAUSES`, the cut dip and the end fade) and its commands: `narrate`, `times`, `stills`, `render`, `final`, `preview`.
- `make_audio.py`: the B-flat minor organ (`bb-minor`), the effect cues, mixed at −14 LUFS by `../conspiracy-kit/kit_sfx.py`.
- `thumb.py`: three no-text thumbnail candidates; `a` is the pick.
- `paths.py`: puts `../conspiracy-kit` (and through it the sibling props) on `sys.path`.
- `style.json`: the episode's facts: timing, scenes, music and sources.

## Reuse
```bash
./setup.sh kids-songs --bpy                 # from the repo root (also fetches ../conspiracy-kit's fonts)
cd kids-songs/tunguska
python3 build_all.py                        # textures + meshes -> build/assets.npz
python3 make_video.py narrate               # build/voice/, about 2.5 min
python3 make_video.py stills scenes         # one full-size still per scene -> build/stills_sheet.png
python3 make_audio.py                       # build/mix.wav
python3 make_video.py render                # build/scenes/s00.mp4 ...
python3 make_video.py final                 # build/tunguska.mp4 (BT.709, tagged, CRF 21)
python3 make_video.py preview               # redraws preview.png from the finished video
python3 thumb.py                            # build/thumb_a.png, thumb_b.png, thumb_c.png
```
- **Faster:** `render --part 0/2` and `render --part 1/2` in two processes, then a plain `render` to fill any gaps.
- **One scene again:** `render <scene>` re-renders it (a plain `render` skips scene files that exist), then `final`.
- **A new episode:** see `../conspiracy-kit/README.md`.

## Gotchas
- **Triangles:** the first taiga had 614k triangles; trimming the far trees cut the scene to 176k with no visible loss.
- **The flattened forest** first had 3,000 trunks spread over 5.5 km², which read as scratches from the air. It now has 8,500, packed within 1 km of the centre (231k triangles for the whole episode), the cameras fly lower, and the aerial and expedition shots were re-rendered (`render aerial kulik`, then `final`).
- **Fog** washed out the wide shots and was lowered.
- **The Ireland shot** was reframed after the first stills.
- **Facts** were checked on Nov 28, 2026; the sources are in `style.json`.

## What it can't do
- No lip sync (he has no face) and no walking; he turns, gestures and leans.
- Each set is far from the others, so there are no camera moves between them, only cuts.
- No transparency except additive glows, beams and motes; no reflections or global illumination.

## Dependencies (tested)
- Python 3.13.18, bpy 5.3.0 (assets only), moderngl 5.13.0 on Mesa 25.2.8 llvmpipe, numpy 2.5.3, opencv-python-headless 5.0.0.93, pillow 12.3.0, skia-python 144.1, scipy 1.18.1, soundfile 0.14.0, kokoro-onnx 0.6.1 with onnxruntime 1.29.0
- ffmpeg 6.1.1 with libx264 and the `loudnorm` filter
- Fonts from `../conspiracy-kit/get_fonts.py` (Apache 2.0 and SIL OFL 1.1), plus DejaVu from `../storytime-kit/get_fonts.py`
