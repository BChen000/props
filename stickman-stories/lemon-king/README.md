# lemon-king

The complete code behind The Lemon King (ball-head format demo, Nov 2026; 34.96 s, 1046 frames, 1080×1920, 30 fps), told in the second person like the reference Shorts.

You're nine and run the best lemonade stand on Maple Street, until Kevin opens a cheaper, flashier one across the street.
- Your line is gone, but you don't lower your price. You break your piggy bank and buy every lemon in the grocery store.
- The next morning Kevin runs out, and the store's sold out. Kevin turns purple and buys his lemons from you, two dollars each.
- By the end of summer every stand on Maple Street buys from you, and you're the Lemon King.

![preview](preview.png)

**Used in:** the ball-head format demo delivered to GJ (Nov 2026). `python build.py` from a fresh clone of this repo (2 min 41 s on 2 cores, including speaking the lines) rebuilt it exactly: the narration, the mix and the thumbnail were byte-identical to the delivered ones, and all 16 scenes and the final video had the same H.264 stream checksums.

## Files
- `story.py`: `TITLE`, `THUMB_T`, `VOICE` (Kokoro voice and speed), the 16 lines, `MUSIC_DB` and the sound-effect cues.
- `scenes.py`: one draw function per shot and the `SCENES` table (16 scenes).
  - **Looks:** `YOU` (green cap labelled YOU), `KEVIN` (red cap labelled KEVIN), `KIDS`, `CLERK`.
  - **Sets:** `maple_bg()` (sky, cached blurred houses and trees, street; `far='kevin'` adds his stand and its crowd), `store_bg()`, `room_bg()`.
- `build.py`: narration → word captions → sound → picture → mp4. Options: `--stills`, `--frames`, `--only`, `--audio-only`, `--thumb`.
- `style.json`, `preview.png`: the episode's facts, and one frame from the middle of each of the 16 scenes.

## Reuse
Run `../../setup.sh stickman-stories` once per session. Then:
```bash
cd stickman-stories/lemon-king
python build.py --audio-only   # speaks the lines (about 1 min the first time), times the captions, mixes
python build.py --stills       # out/stills.png
python build.py                # out/lemon_king.mp4 and out/thumb.png, about 1.5 more minutes on 2 cores
```
- **New idea, same format:** copy this folder, then write `story.py` (one sentence or phrase per line, second person works well) and one draw function per shot in `scenes.py`. Run `--audio-only` first, and read `out/timeline.json` for the caption starts to time beats inside a line.

## Gotchas
- **`--only` counts scenes in screen order from 0:** you 0, stand 1, line 2, kevin 3, neon 4, empty 5, think 6, piggy 7, store 8, out 9, soldout 10, buy 11, price 12, summer 13, kid 14, king 15.
- **Heads must clear the awning.** `stand()` puts its awning 620·s px up, so a person of the same size behind the counter shows from the chest up.
- **Beats inside lines** (the coin drop on "a cup.", the neon on "sign.", "Empty." at +1.36 s, the crown on "Lemon King.") are caption starts from `out/timeline.json`. If the narration changes, re-read them.

## What it can't do
- One finished demo; new ideas need new draw functions. The kit, street, store and stand carry over.

## Dependencies (tested)
- `../ballhead-kit`, `../../kids-songs/storytime-kit`, `../../kids-songs/storytime-narrator` and `../../kids-songs/storytime-music`, imported by path.
- Python 3.13.18, skia-python 144.1, numpy 2.5.3, scipy 1.18.1, soundfile 0.14.0, pillow 12.3.0, kokoro-onnx 0.6.1 with onnxruntime 1.29.0
- ffmpeg 6.1.1; DejaVu 2.37 fonts and the Kokoro v1.0 int8 model, fetched by `setup.sh`

Everything on screen is drawn from code and every sound is synthesized. No photos, logos or third-party assets are used.
