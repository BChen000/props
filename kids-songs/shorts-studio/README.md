# shorts-studio

The pipeline behind the 3D-rooms Story Time with Kenji Shorts: Blender rooms rendered once, outlined cartoon characters on top, a Kokoro narrator with word-timed captions and a piano bed.
- **Look:** 1080×1920 at 30 fps. Each shot is one pre-rendered room with flat, outlined "big head" characters, an optional full-frame prop (a letter, a phone, a TV), one camera move and 1–3 word captions timed to the voice.
- **Fast:** the slow part is rendering rooms (about 1.5 min each), so they're kept. An episode that reuses a set builds in under 3 minutes on 2 cores.
- **Origin:** merged from [matthewL687/shorts-studio-kenji](https://github.com/matthewL687/shorts-studio-kenji) (commit 1b7008d) on Nov 28, 2026. Its rooms are now `../escape-room-set` and `../wax-museum-set`, and its two example stories are `../the-last-hour` and `../the-wax-museum`.

![preview](preview.png)

**Used in:** The Last Hour and The Wax Museum, the two example stories of shorts-studio-kenji.
- **Verified, Nov 28, 2026:** both episodes were built from this repo and from the original repo on the same machine. `voice.wav`, `shots.json`, `music.wav`, all 16 shot files and the final mp4 were byte-identical for both.
- **Build times:** 164 s and 155 s from scratch on a 2-core cloud session. Speaking the 16 shots takes a bit over a minute of that.
- **Also checked:**
  - Chrome 153 redrew all 37 character sprites and 8 overlays byte-identical to the shipped PNGs.
  - `--only 3` re-rendered one shot in 9 s, and the rebuilt mp4 was byte-identical.
  - `get_models.py` downloaded and hash-checked the models in 31 s.

## Files
- `make_video.py`: the one command, story + layout + set → mp4 (`make()` in code). Settings: the mix filter and the AAC encoder.
- `voice.py`: Kokoro v1.0 fp32, `am_michael` at speed 1.04. It speaks one take per shot, trims it and adds a 0.32 s gap.
  - **Word times:** the sherpa-onnx Zipformer recognizer transcribes the take, and difflib aligns its words to the script.
  - **Output:** `voice.wav` and `shots.json`.
  - **Also:** `--say` to audition a line.
- `captions.py`: groups the timed words into captions of at most 3 words and 17 characters. Run it on a `shots.json` to re-chunk without speaking again.
- `music.py`: the piano bed, synthesized: four chords, a low root every bar, an arpeggio every beat, a swell near the end. Moods: `sinister` (Dm C#m Bb Am), `tense` and `wholesome`.
- `compose.py`: the compositor. It scales the room 1.22× and applies the camera move (push, push_slow, push_fast, pan_l, pan_r, tilt_up, shake, whip).
  - **Characters** follow the zoom with 1.35× parallax and bob gently.
  - **Reflections** are drawn into a room's mirror rectangle.
  - **Text:** captions and the hook card on top.
  - **Output:** one mp4 per shot, or a contact sheet of stills.
  - **`check()`** lists every missing room, sprite, overlay or unknown move before anything renders.
- `chars.py`: the cast, as SVG. The `CHARS` table holds 12 characters' colours, hair and hats. There are six expressions, five poses, phone and flashlight props, and a wax version of everyone.
- `render_sprites.py`: draws the sprites listed in a cast file with headless Chrome (600×1000 PNGs).
- `studio.py`: shared helpers for loading story and layout files, finding fonts and set folders, drawing SVGs with Chrome (`render_svgs`), and contact sheets.
- `lib3d.py`: Blender helpers for the rooms: Cycles scene reset, materials, primitives, lights, an aimed camera, 3D text, render.
- `get_models.py`: downloads the Kokoro fp32 model and voice pack, and the four Zipformer files, into `models/`, checking SHA-256.
- `preview.py`: draws `preview.png`: a frame from each episode, the 12 characters, the expressions, and the poses and props.
- `style.json`: the look in numbers: voice, captions, hook card, camera moves, characters, music, rooms.

**Where the original files went:**

| shorts-studio-kenji | here |
|---|---|
| `pipeline/make_video.py`, `music.py`, `chars.py`, `render_sprites.py`, `lib3d.py` | same names in this folder |
| `pipeline/voice5.py` | `voice.py` (it caches the take; its own caption code was unused) |
| `pipeline/rechunk.py` | `captions.py` |
| `pipeline/build7.py` | `compose.py` |
| `pipeline/set_escape_room.py`, `set_wax_museum.py` | `../escape-room-set/build_set.py`, `../wax-museum-set/build_set.py` |
| `props/sets/<set>/` | `../<set>-set/assets/` |
| `examples/story41.py`, `layout41.py`, `spec41.txt`, `overlays41.py` + `props/sprites/escape_room/`, `props/overlays/escape_room/` | `../the-last-hour/` (`story.py`, `layout.py`, `cast.txt`, `overlays.py`, `assets/`) |
| the same for 42 / `wax_museum` | `../the-wax-museum/` |
| `catalog/*.jpg` | each prop's `preview.png` |
| `setup/setup.sh` | `get_models.py` and the kids-songs section of `../../setup.sh` |

## Reuse
```bash
./setup.sh kids-songs                     # from the repo root, once per session: packages, fonts, models, Chrome check
cd kids-songs/the-last-hour && python build.py     # a whole episode -> out/the_last_hour.mp4, under 3 min
```
**A new episode:**
1. Copy `../the-last-hour` (or `../the-wax-museum`) to a new folder in `kids-songs/`, and set `NAME`, `SET` and `MOOD` at the top of its `build.py`.
2. **`story.py`:** `TITLE = (hook, yellow subline)` and `SHOTS = [(narration, shot_key, picture_note), ...]`. One shot is 1–3 sentences, about 3–7 s spoken. The picture note isn't used by the pipeline; it says what the shot shows.
3. **`cast.txt`:** one sprite per line, `name kind expression pose [phone|flash] [wax]`. New characters go in `CHARS` in `chars.py` (skin, top, trim, legs, hair colours, a hair style, optional hat, glasses or beard). Then `python build.py --cast`.
4. **`overlays.py`:** full-frame props drawn as SVG; `mini()` puts a small character inside one. Then `python build.py --overlays`.
5. **`layout.py`:** an entry per shot key (fields below).
6. Check the framing with `python build.py --stills` (the middle frame of every shot, about 2 s once the voice exists), then run `python build.py`.

**A new set:** copy `../escape-room-set` or `../wax-museum-set`, change the rooms and cameras in `build_set.py`, run it once, and commit the PNGs.

**Without an episode folder:**
```bash
python make_video.py story.py layout.py escape-room out/ep.mp4 --sprites cast.txt --overlays overlays.py --mood tense
```
**Layout fields** (frame pixels are 1080×1920):

| field | what it does |
|---|---|
| `bg` | the room: a PNG name in the set's `assets/` |
| `chars` | `(sprite, x, feet_y, height, flip[, rotation])`; a feet_y past 1920 crops the legs for a close-up |
| `move` | `push`, `push_slow`, `push_fast`, `pan_l`, `pan_r`, `tilt_up`, `shake` or `whip` |
| `overlay` | a full-frame transparent prop from the episode's `assets/overlays/` |
| `mirror` | `(sprite, x, feet_y, height, flip)`, as fractions of the room's mirror rectangle (`<bg>.json`). Sprites listed here appear only in the reflection. |
| `capy` | the caption's centre y (default 1120), moved off faces and props |
| `gain` / `dim` | brighten the room, or blur and darken it under an overlay |

## Gotchas
- **The voice is cached as a whole:** `voice.key` fingerprints the lines and voice settings. Change any narration line and every shot is spoken again; picture edits reuse the take. The captions are re-chunked from the cached words on every run, so a change to `captions.py` shows up on the next build.
- **Caption splits:** the chunker sometimes splits a noun pair ("The game | master spoke through") or leaves one word alone ("Why did you guys | leave | me in here?"). Both are in the shipped episodes. Rephrase the line, or add the word to `FUNC` in `captions.py`.
- **Not the 2D narrator:** this is the fp32 Kokoro model at speed 1.04, with one take per shot. `../storytime-narrator` uses the int8 model at 1.0 with one take per caption, so the two styles sound slightly different.
- **Loudness:** `loudnorm` runs in one pass with a -14 LUFS target, but both shipped episodes measure about -16 LUFS. It also resamples, so the AAC track comes out at 96 kHz mono. Add `-ar 48000` to `AAC` in `make_video.py` if an upload needs 48 kHz.
- **The ending:** the mix ends with the narration (`amix duration=first`), so the music is cut 0.32 s after the last word rather than faded out.
- **Chrome draws the SVG text** in the overlays with system fonts (`DejaVu Serif` and `DejaVu Sans`). Without them installed, Chrome substitutes others; `../storytime-kit/get_fonts.py` installs them.
- **Overlay scripts take their output folder as an argument.** The original repo's `overlays41.py` wrote into `ov41/` in the current folder; that form doesn't work here.
- **Bobbing:** sprites whose name contains `wax` or `stare` stand still. Name waxworks and statues that way.
- **Mirror rectangles** (`<room>.json`, as fractions of the frame) are kept when they exist. The original export read the camera before Blender updated it, which gave rectangles off the screen. The shipped `mirror.json` is hand-tuned to sit inside the frame. See `../escape-room-set`.
- **Rooms are still images:** a camera move crops and zooms the render, so nothing inside the room has parallax; only the characters move against it.

## What it can't do
- **No acting:** no lip sync, walking or gestures within a shot. A character changes pose or expression only by swapping sprites between shots.
- **One move per shot:** each shot has one camera move, and shots cut with no transitions.
- **No sound effects:** just voice and music.
- **New places need Blender:** a new room means modelling it in `build_set.py` and rendering it (about 1.5 min a room at full size on 2 cores).
- **Voice:** English only as tuned. The voice has no emphasis control beyond punctuation.

## Dependencies (tested)
- Python 3.13.18, pillow 12.3.0, numpy 2.5.3, scipy 1.18.1, soundfile 0.14.0, kokoro-onnx 0.6.1 with onnxruntime 1.29.0, sherpa-onnx 2.0.3
- playwright 1.63.0 with Google Chrome for Testing 153.0.8010.12, for sprites and overlays
- bpy 5.3.0, only to render rooms
- ffmpeg 6.1.1 with libx264, `loudnorm` and the built-in AAC encoder
- DejaVu Sans Bold 2.37: a system font, or `../storytime-kit/get_fonts.py`
- Kokoro v1.0 fp32 and sherpa-onnx-zipformer-en-2023-06-26 (both Apache-2.0), from `get_models.py`, not stored in the repo

Everything on screen is drawn from code or rendered from Blender scenes in code, and the music is synthesized. No photos or third-party assets are used.
