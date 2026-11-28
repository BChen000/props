# couldnt-read

The complete code behind Couldn't Read (Sticks & Stories, Nov 2026; 85.32 s, 2559 frames, 1080×1920, 30 fps), told in the title-bar layout of the "312" reference Short.

Danny reaches eighth grade unable to read and hides it with jokes, until the school librarian finds him holding a book upside down.
- Mrs. Rivera closes the door and asks if he wants to learn. They start from the alphabet after school, then comics, then short stories.
- A classmate tells the whole school; he almost quits, and she won't let him.
- Twelve years later his novel sells a million copies, and its first page reads "For Mrs. Rivera, who asked."

![preview](preview.png)

**Used in:** Couldn't Read (delivered to GJ, Nov 2026). `python build.py` from a fresh clone of this repo (5 min 41 s on 2 cores, including speaking the lines) rebuilt it exactly: the narration, the mix and the thumbnail were byte-identical to the delivered ones, and all 18 scenes and the final video had the same H.264 stream checksums.

## Files
- `story.py`: `TITLE`, `LAYOUT = 'bar'`, `THUMB_T`, the hook and the 28 lines as (scene, caption[, spoken text]), the music preset (C major organ) and level, and the sound-effect cues.
- `scenes.py`: one draw function per scene and the `SCENES` table (18 scenes).
  - **Looks:** `DANNY`, `DANNY_MAN`, `DAD`, `RIVERA`, `RIVERA_OLD`, `TEACHER`, `KIDS`.
  - **Shared sets:** `classroom()`, `library_bg()`, `bench()`, `report_card()`, `newspaper()`, `cover_art()` (the novel's cover).
- `build.py`: narration → mix → picture → mp4, the same file in all three story episodes. Options: `--stills`, `--frames`, `--only`, `--audio-only`, `--thumb`.
- `style.json`: the episode's facts: hook, layout, length, scenes, music, cues, thumbnail time.
- `preview.png`: one frame from the middle of each of the 18 scenes.

## Reuse
Run `../../setup.sh stickman-stories` once per session. Then:
```bash
cd stickman-stories/couldnt-read
python build.py --stills      # speaks the lines (about 2 min the first time), then out/stills.png
python build.py               # out/couldnt_read.mp4 and out/thumb.png, about 3.5 more minutes on 2 cores
python build.py --only 6      # re-render the library scene only, then re-join
```
- **Switch layout:** set `LAYOUT = 'card'` in `story.py` for the hook-card layout of `../number-301`. Then give every scene a `cap_y` clear of faces (this file's scenes only set the bar layout's low captions).
- **New episode in this layout:** copy this folder and replace `story.py` and `scenes.py`. In the bar layout only y = 250–1670 shows and the captions sit around y = 1458, so keep faces between y = 280 and 1330.

## Gotchas
- **`--only` counts scenes in screen order from 0:** class 0, page 1, fake 2, laugh 3, backrow 4, kitchen 5, library 6, door 7, ask 8, letters 9, comics 10, hallway 11, night 12, stack 13, writing 14, bookstore 15, reading 16, dedication 17.
- **Spoken text fixes the speech check found:**
  - "He read slower than a first grader. But he read." is spoken as "He red ... he red", or Kokoro reads it in the present tense.
  - The librarian was Mrs. Okafor at first; Whisper misheard the name every time, so she became Rivera.
  - "His D's turned into B's" was heard as "As these turn into bees"; the line is now "His grades started to climb."
- **Timing inside a line** (the door shutting at +2.7 s, A-B-C at +0, +0.26, +0.52) comes from `../../shared/narration-check` `check.py phrases`. If you change a line, re-run it and move the offsets.
- **The thumbnail is a full frame with no bars and no text:** `THUMB_T = 28.8` is the close-up of Danny holding the book upside down.

## What it can't do
- It's one finished story. The scenes are specific drawings, so a new story needs new draw functions; the kit, layouts and pipeline carry over.
- No lip sync: mouths move with the `talk` expressions, not the words.

## Dependencies (tested)
- `../stick-kit`, `../../kids-songs/storytime-kit`, `../../kids-songs/storytime-narrator` and `../../kids-songs/storytime-music`, imported by path, so keep the repo layout.
- Python 3.13.18, skia-python 144.1, numpy 2.5.3, scipy 1.18.1, soundfile 0.14.0, pillow 12.3.0, kokoro-onnx 0.6.1 with onnxruntime 1.29.0
- ffmpeg 6.1.1 with libx264 and the built-in AAC encoder
- DejaVu 2.37 fonts and the Kokoro v1.0 int8 model, fetched by `setup.sh` and not stored in the repo

Everything on screen is drawn from code and every sound is synthesized. No photos or third-party assets are used.
