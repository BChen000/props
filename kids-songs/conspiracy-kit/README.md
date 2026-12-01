# conspiracy-kit

The shared engine of the 3D Story Time with Kenji conspiracy Shorts: the evidence-board room, ready-made room shots, the render, caption and encode engine, synthesized sound effects and organ keys, Pillow card helpers, and low-poly builders for ships, planes, trees, terrain and skies.
- **Ten episodes** are built on it, each a complete template: `../hat-man`, `../dyatlov-pass`, `../hollow-moon`, `../tunguska`, `../bermuda-triangle`, `../titanic-switch`, `../philadelphia-experiment`, `../mkultra`, `../dancing-plague` and `../phantom-time`.
- **Same look as** `../dead-internet-theory`, `../area-51` and `../birds-arent-real`: the faceless hooded man in the fedora (`../hooded-man`), his evidence-board room, flat-shaded low-poly sets rendered on a CPU by `../../shared/lowpoly-gl`, the am_michael narrator (`../storytime-narrator`), one caption per spoken line (`../storytime-kit`) and a minor-key organ that starts on frame 1 (`../storytime-music`).
- **What an episode adds** is only its own story, board layout, textures, sets, shots and sound cues; everything else lives here.

![preview](preview.png)

**Used in:** the ten conspiracy Shorts of Story Time with Kenji, Nov 2026 (see each episode's README for its render and checks). The preview shows each episode's chosen thumbnail.
- **Verified:** every episode was built, rendered and encoded with this kit in one session, and each episode's README lists what was re-checked from a fresh clone.

## Files
- `kitpaths.py`: puts the kit, `../hooded-man`, `../lowpoly-sets`, `../../shared/lowpoly-gl`, `../storytime-kit`, `../storytime-music` and `../storytime-narrator` on `sys.path`; `FONTS` is `CK_FONTS` or `fonts/`.
- `get_fonts.py`: Special Elite, Permanent Marker and Anton from google/fonts at a pinned commit, SHA-256 checked (`OUT` env or `CK_FONTS` to put them elsewhere).
- `kit_tex.py`: Pillow helpers for board papers: `paper`, `sticky`, `header_card`, `clipping` (invented mastheads only), `typed_doc` (lines or redaction bars, a rubber stamp, a red circle), `stamp_on`, `framed`, `sepia`, `gradient`, `scanlines`, `phone_feed`, `circle_mark`, `cross_mark`, and `F(name, size)` for the fonts.
- `kit_build.py`: `room(L, tex_dir)` builds the evidence-board room from an episode's `layout.py` (board, cork, cards with pins, strings, lamp, desk, CRT, keyboard, phone); `fx()` adds the `beam` cone and `quad` glow; `add_smooth_sky` and `add_glow_sky` (per-vertex gradient domes, a glow round a sun or a fireball), `add_stars`, `gable_roof` and `_put_raw` (triangles with per-vertex or per-triangle colours).
- `kit_shots.py`: the room's lights, dust motes and man, and ready-made shots: `shot_hook` (lamp flickers on), `shot_talk`, `shot_board` (push in on one card), `shot_board_pan`, `shot_board_lines` (one card per caption line), `shot_crt` (with a scrolling screen), `shot_phone`. Helpers: `cam`, `ease`/`eio`/`lerp`, `shake`, `jolt`, `billboard`, `spot`, `motes`, `rot_slerp`, `room_frame(..., tex_over, item_M, hide, bulb_col)`, `man_items`, `HAT_PARTS`/`hat_local` (to take his hat off), `without_man`, `sky`.
- `kit_engine.py`: `Episode(here, name, remap, pauses, tail_extra, cut_dip, end_fade)` runs an episode: `narrate`, `times`, `stills t… | scenes n`, `render [scene…] [--part k/n]`, `final` (joins the scenes, adds `build/mix.wav`, tags BT.709, CRF 21), `preview`. A shot may return `no_caption`, `cap_y`, `no_dip`, and `post_fn` (a function run on each finished frame, before the caption).
- `kit_sfx.py`: organ keys for `../storytime-music` (C, B, F, A, F-sharp, B-flat, C-sharp, D, E and G minor, root-third-fifth-third over eight chords) and synthesized effects (wind, rip, dong, rumble, blast, roar, tune, heartbeat, tick, bell, hum, zap, page, geiger, pen, crowd, glitch, drone, creak, splash_big, horn, swish, groan, drip, crackle), hooked into `music.sfx`; `mix_episode(ep, preset, music_db, events)` writes `build/mix.wav` at −14 LUFS. `python3 kit_sfx.py <effect> [seconds]` writes one to `out/`.
- `kit_sets.py`: `heightfield`, `noise2`, `conifer` (spruce or cedar), `scatter`, `ridge_tent` (with a cut), `logs`, `fallen_trunk`, `standing_snag`.
- `kit_vehicles.py`: `hull` (lofted ship hull), `liner` (four funnels), `warship` (destroyer escort), `cruiser` (ram bow), `freighter` (or tanker), `avenger` and `mariner` (1940s Navy planes), `propeller`, `mine`, `iceberg`, `bolt` (lightning), and a wave sea rebuilt each frame: `ocean_grid`, `ocean_z`, `ocean_mesh`.
- `kit_thumb.py`: `Thumbs` renders thumbnail candidates from an episode's shots (no captions) and writes `build/thumb_*.png` and a sheet.
- `style.json`: the room's constants, the organ keys and the episodes.

## Reuse
```bash
./setup.sh kids-songs --bpy                  # from the repo root: Kokoro, fonts (this kit's too), bpy
cp -r kids-songs/mkultra kids-songs/my-episode && cd kids-songs/my-episode && rm -rf build
# edit story.py (lines of 2-7 words), then:
python3 make_video.py narrate                # build/voice/
python3 make_video.py times                  # scene spans and their lines
# edit layout.py (board items), textures.py, build_sets.py, shots.py (one function per scene), make_audio.py (cues), thumb.py
python3 build_all.py                         # build/assets.npz
python3 make_video.py stills scenes          # check every scene before rendering
python3 make_audio.py                        # build/mix.wav
python3 make_video.py render --part 0/2 & python3 make_video.py render --part 1/2; wait
python3 make_video.py render                 # fills any gaps
python3 make_video.py final && python3 make_video.py preview && python3 thumb.py
```
- **Board cards** live in `layout.ITEMS` as `(x, z, rotation, height)` on a 2.6 × 1.6 m board; their textures are `build/tex/<name>.png`. Cards in `PIN_COL` get a pin; `STRINGS` may only join pinned cards.
- **Sets** go 3 km or more from the room (and from each other) so that nothing overlaps; each has its own sky dome.
- **Cutting inside a scene:** the episodes' `Sub` class makes a context for the lines from one line on, so a scene can start in 3D and finish on the board.

## YouTube copy
What the ten episodes used; each episode's README has its own title, description and thumbnail.
- **Title:** the claim plus a twist in 24 to 51 characters, often ending in "…" or "… Supposedly" ("The Titanic Never Sank… Supposedly"), or "This One's Real" when the theory is true.
- **Description:** one or two lines on the story, a question that invites comments ("Have you ever seen him?", "Yeti or avalanche?"), then five hashtags ending in `#shorts`.
- **Thumbnail:** one strong frame with no text, picked from the three candidates `thumb.py` renders.

## Gotchas
- **The portrait frame is narrow:** the horizontal field of view is about 0.56 of the vertical one. A card wider than about 0.33 × its distance is cropped, so wide cards need the camera further back.
- **Depth precision:** with the default near plane (0.02 m) and a far plane in kilometres, close surfaces z-fight. Outdoor shots set `c['near'] = 1.0` (0.3 m underwater).
- **RGBA textures** are only cut out with `tmode=3` (alpha test); otherwise the transparent pixels draw black.
- **Light falloff** is about 1/d², so a spot meant to light something 25 m away needs about 600 times the energy of one at 1 m.
- **Empty backgrounds:** a scene with no sky dome shows the env's `bg` colour (black by default); set it to the fog colour.
- **Effects with a length** are called as `fn(dur=…)`, because several take `seed` first.
- **The room's own mug** sits inside the CRT; an episode that shows coffee adds its own (see `../mkultra`).
- **Captions cover the lower third** (`cap_y` 1380 to 1520): a title along a card's bottom edge can end up under the caption. Check with `stills`, then aim lower on that card (`TRUTH_LIFT` in `../dancing-plague/shots.py`).
- **Two renders at once** keep both cores busy: `render --part 0/2` and `--part 1/2` take 0.6 to 1.3 s a frame each, depending on the set.

## What it can't do
- No transparency except additive glows, beams and motes; no reflections, refraction or global illumination.
- No lip sync (he has no face) and no walking; he turns, gestures, leans and dances in place.
- No physics: falling trees, shattering statues, water and dancers are all keyframed or procedural.

## Dependencies (tested)
- Python 3.13.18, bpy 5.3.0 (assets only), moderngl 5.13.0 on Mesa 25.2.8 llvmpipe, numpy 2.5.3, opencv-python-headless 5.0.0.93, pillow 12.3.0, skia-python 144.1, scipy 1.18.1, soundfile 0.14.0, kokoro-onnx 0.6.1 with onnxruntime 1.29.0
- ffmpeg 6.1.1 with libx264 and the `loudnorm` filter
- Fonts from `get_fonts.py` (Apache 2.0 and SIL OFL 1.1), plus DejaVu from `../storytime-kit/get_fonts.py`
