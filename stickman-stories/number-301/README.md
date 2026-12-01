# number-301

The complete code behind Number 301 (Sticks & Stories, Nov 2026; 81.64 s, 2449 frames, 1080×1920, 30 fps), told in the hook-card layout of the "Dead on Paper" and "Ember" reference Shorts.

Tyler is the best caller in a phone-scam office that tricks grandparents into paying bail for a grandson "in trouble".
- After 300 grandparents in two years, call 301 is answered by his own grandma, Rose. She says his name, and sends the money anyway.
- She hugs him at her door, crying with relief. He can't tell her, so he quits, takes two jobs and slips cash into her mailbox every month for three years, "from the bank".
- After she dies he finds every envelope unopened in her nightstand, with a note: "I knew it was you, sweetheart. I paid anyway."

![preview](preview.png)

**Used in:** Number 301 (delivered to GJ, Nov 2026). `python build.py` from a fresh clone of this repo (6 min 29 s on 2 cores, including speaking the lines) rebuilt it exactly: the narration, the mix and the thumbnail were byte-identical to the delivered ones, and all 22 scenes and the final video had the same H.264 stream checksums.

## Files
- `story.py`: `TITLE`, `LAYOUT = 'card'`, `THUMB_T` and `THUMB_CAM`, the hook and the 52 short lines, the music preset (A minor organ) and level, and the sound-effect cues.
- `scenes.py`: one draw function per scene and the `SCENES` table (22 scenes, about one shot per one to five lines, like the references).
  - **Looks:** `TYLER`, `TYLER_HOOD`, `TYLER_KID`, `ROSE`, `ROSE_YOUNG`, `CALLERS`.
  - **Props:** `headset()`, `handset()` (a landline receiver at the ear), `monitor()`, `desk_phone()`, `photo_frame()` (Rose and Tyler as a boy), `envelope()`, `car_side()`, `house_front()`, `mailbox()`, `cash()`, `leaderboard()`.
  - **Sets:** `office_bg()` (day or night), `caller_row()` (a row of callers at desks), `rose_room()`, `rose_chair()`.
- `build.py`: the same file as `../couldnt-read/build.py`.
- `style.json`, `preview.png`: the episode's facts, and one frame from the middle of each of the 22 scenes.

## Reuse
```bash
cd stickman-stories/number-301
python build.py --stills      # out/stills.png
python build.py               # out/number_301.mp4 and out/thumb.png, about 4 min once the lines are spoken, 6.5 min from scratch
python build.py --thumb       # just the thumbnail
```
- **New episode in this layout:** copy this folder and replace `story.py` and `scenes.py`. The hook card covers y = 140–340 for the first 3.7 s; set each scene's `cap_y` clear of faces (this episode uses 500–1010).

## Gotchas
- **`--only` counts scenes in screen order from 0:** door1 0, floor 1, script 2, pitch 3, story 4, top 5, tally 6, night 7, rose 8, froze 9, send 10, hangup 11, balance 12, savings 13, drive 14, hug 15, quit 16, jobs 17, mailbox 18, photo 19, drawer 20, note 21.
- **The hug:** the people are front-view only, so Tyler is seen from behind, standing stiff, while Rose hugs him with her face over his shoulder. Side by side it read as pointing.
- **Captions that land on text:** the caption over the leaderboard was moved below it (the quit scene uses a two-value `cap_y` function).
- **The thumbnail reframes its shot:** `THUMB_CAM` holds the TOP CALLERS board, Tyler's shocked face in the headset and Rose's photo in one frame.
- **The month counter says "MONTH 36", not a date:** "DEC 36" read as a date.

## What it can't do
- One finished story; new stories need new draw functions. The office, Rose's room and the props carry over.
- It shows the scam only as a script and phone calls, with no real company or place.

## Dependencies (tested)
- The same as `../couldnt-read`: `../stick-kit` and the three `../../kids-songs/storytime-*` props, Python 3.13.18, skia-python 144.1, numpy 2.5.3, scipy 1.18.1, soundfile 0.14.0, pillow 12.3.0, kokoro-onnx 0.6.1, onnxruntime 1.29.0, ffmpeg 6.1.1, DejaVu 2.37 fonts and the Kokoro v1.0 int8 model.

Everything on screen is drawn from code and every sound is synthesized. No photos or third-party assets are used.
