# pico

The complete code behind Pico (Sticks & Stories, Nov 2026; 84.75 s, 2542 frames, 1080×1920, 30 fps), in the hook-card layout.

A gray parrot at the Oak Street animal shelter repeats the same ten digits every day.
- Nobody knows where he came from: he flew into a schoolyard in a thunderstorm. The staff think it's noise, since parrots copy microwaves, car alarms and ringtones.
- A new volunteer, Maya, writes the digits down every day, then dials them. An old man, Harold, answers and starts crying.
- His wife taught Pico their number "just in case". The week she died, Pico flew out an open window into a storm, and Harold called every shelter in three states for three years.
- When Harold walks in, Pico goes silent, then says "Hello, Harold." in his wife's voice, and never says the number again.

![preview](preview.png)

**Used in:** Pico (delivered to GJ, Nov 2026). `python build.py` from a fresh clone of this repo (6 min 54 s on 2 cores, including speaking the lines) rebuilt it exactly: the narration, the mix and the thumbnail were byte-identical to the delivered ones, and all 19 scenes and the final video had the same H.264 stream checksums.

## Files
- `story.py`: `TITLE`, `LAYOUT = 'card'`, `THUMB_T`, the hook and the 50 short lines, the music preset (F major organ), and the sound-effect cues. The digits line has spoken text ("Five, five, five... two, one, eight... four, four, seven, oh.") for its caption "555-218-4470.".
- `scenes.py`: one draw function per scene and the `SCENES` table (19 scenes).
  - **Looks:** `MAYA`, `HAROLD`, `HAROLD_YOUNG`, `WIFE`, `STAFF`. Pico is `stick_kit.parrot()`; `flying_parrot()` flaps.
  - **Props and sets:** `shelter_bg()` (cages with dogs and cats), `perch_stand()`, `say()` (a bubble with real text), `wall_phone()`, `handset()`, `cell_phone()`, `kitchen_bg()`, `lightning()`, `sepia()` (the flashback tint), `car_icon()`.
  - **`DIGIT_AT`:** when each digit is spoken, from `check.py phrases` ("555" at +0.0, "218" at +1.49, "4470" at +2.57 s into the line). The digits pop into the bubble on those beats.
- `build.py`: the same file as `../couldnt-read/build.py`.
- `style.json`, `preview.png`: the episode's facts, and one frame from the middle of each of the 19 scenes.

## Reuse
```bash
cd stickman-stories/pico
python build.py --stills && python build.py     # out/pico.mp4 and out/thumb.png, about 5 min once the lines are spoken, 7 min from scratch
```

## Gotchas
- **`--only` counts scenes in screen order from 0:** outside 0, perch 1, digits 2, unknown 3, schoolyard 4, staff 5, copies 6, volunteer 7, notebook 8, dial 9, harold 10, call 11, memory 12, window 13, search 14, drive 15, arrive 16, voice 17, home 18.
- **Bubbles covering faces:** the number bubble sits above Pico's head, so the captions in that scene go higher (`cap_y=520`).
- **555 numbers:** the phone number is a 555 number on purpose, so it can't be a real one.
- **The wife's "ghost" behind Pico** is drawn at 42 % opacity; behind the bubble it disappeared, so the bubble moved left.

## What it can't do
- One finished story; new stories need new draw functions. The shelter, kitchen and parrot carry over.
- Pico doesn't fly with real wing animation: `flying_parrot()` is a flat flapping shape.

## Dependencies (tested)
- The same as `../couldnt-read`: `../stick-kit` and the three `../../kids-songs/storytime-*` props, Python 3.13.18, skia-python 144.1, numpy 2.5.3, scipy 1.18.1, soundfile 0.14.0, pillow 12.3.0, kokoro-onnx 0.6.1, onnxruntime 1.29.0, ffmpeg 6.1.1, DejaVu 2.37 fonts and the Kokoro v1.0 int8 model.

Everything on screen is drawn from code and every sound is synthesized. No photos or third-party assets are used.
