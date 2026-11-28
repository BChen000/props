# the-last-hour

The complete code behind The Last Hour (Story Time with Kenji, 3D rooms; 89.13 s, 2,674 frames, 1080×1920, 30 fps), built with `../shorts-studio` in the rooms of `../escape-room-set`.

Four friends, Kate, Ryan, Lena and Josh, book an escape room called The Last Hour. The voice in the speaker says to find the key and they all go home.
- **The clues:** a photo of the four taken that morning outside Kate's apartment, a letter Ryan never sent, and the diary page Lena burned. They turn on Josh, who booked the room, and the lights go red.
- **The mirror:** written on it in lipstick, "One of you doesn't belong here". They count five reflections; a smiling stranger stands behind Kate, and nobody is there when they spin around.
- **The exit:** the door opens ("Four of you may leave"), and the four run to the car. Then Kate gets a text from Josh: "Why did you guys leave me in here?" She looks in the rearview mirror, and Josh is in the back seat, smiling.
- **The ending:** back in the room, the speaker says "Sixty minutes, Josh. Find the key, and you go home."

![preview](preview.png)

**Used in:** The Last Hour, the first example story of matthewL687/shorts-studio-kenji (`examples/*41*`), merged here Nov 28, 2026.
- **Verified:** `python build.py` rebuilt the video in 164 s on a 2-core cloud session. The original repo's `make_video.py story41 layout41 escape_room` ran on the same machine, and every output was byte-identical: `voice.wav`, `shots.json`, `music.wav`, the 16 shot files and the final mp4.
- **Also checked:**
  - `--cast` and `--overlays` redrew all 19 sprites and 5 overlays byte-identical (Chrome 153).
  - `--only 3` re-rendered one shot in 9 s and left the final mp4 byte-identical.
  - `--stills` took about 2 s with the voice cached.

## Files
- `story.py`: `TITLE` (the hook card: "Four walked in..." / "but five were inside the escape room") and the 16 `SHOTS` as (narration, shot key, picture note).
- `layout.py`: each shot's room, characters, camera move, overlay, reflections and caption height.
- `cast.txt`: the 19 sprites: Kate, Ryan, Lena and Josh in smile, neutral, fear and stern, plus `ryan_point`, `josh_up`, `josh_grin`, `fifth_grin` (the stranger) and `kate_phone`.
- `overlays.py`: the five full-frame props: `clue1` (the pinned photo), `clue2` (the letter), `clue3` (the burned diary page), `text` (the phone) and `rearview` (Josh in the mirror).
- `assets/sprites/`, `assets/overlays/`: those, drawn (600×1000 and 1080×1920 PNGs).
- `build.py`: runs `../shorts-studio/make_video.py` with this folder's files, `../escape-room-set/assets` and the `sinister` music. Options: `--stills`, `--only`, `--cast`, `--overlays` and `--preview`. It's the same file as in `../the-wax-museum` apart from `NAME` and `SET`.
- `style.json`: the episode's facts: hook, length, shots, cast and music.
- `preview.png`: the middle frame of each of the 16 shots, then the cast with sprite names.

| # | shot | room | move | notes |
|---|---|---|---|---|
| 0 | lobby | lobby | push | the hook card is up for the first 3.6 s |
| 1 | speaker | speaker | tilt_up | |
| 2 | clue1 | wall | push | overlay `clue1` |
| 3–4 | clue2, clue3 | table | pan_r, pan_l | overlays, with Ryan and Lena afraid in the corner |
| 5 | accuse | wide | pan_r | `ryan_point` at Josh |
| 6 | red | redwide | shake | |
| 7 | mirror | mirror_text | push | |
| 8 | count | mirror | push | five reflections, no one in the room; caption at y 1560 |
| 9 | fifth | mirror | push_fast | Kate up close, the stranger behind her in the glass; caption at y 460 |
| 10 | spin | corner | whip | |
| 11 | door | door | push | |
| 12 | car | parking | pan_l | |
| 13 | text | parking | push | the lot dimmed to 0.45 under the phone; caption at y 1720 |
| 14 | rearview | parking | push_slow | the rearview overlay, not the `rearview` room; caption at y 1500 |
| 15 | ending | reddoor | shake | `josh_up`, alone |

## Reuse
```bash
./setup.sh kids-songs                  # from the repo root, once per session
cd kids-songs/the-last-hour
python build.py --stills               # speaks the 16 shots (a bit over a minute), then out/work/stills.png
python build.py                        # out/the_last_hour.mp4, about 1.5 min more on 2 cores
python build.py --only 9               # re-render the stranger shot only, then re-join
```
To make a new episode, follow "A new episode" in `../shorts-studio/README.md`. This one is the better template for reflections (`mirror=` entries and a mirror room), clue props on a table, and a phone screen.

## Gotchas
- **The stranger exists only in the mirror:** `fifth_grin` is listed under `mirror=` in the count and fifth shots, never under `chars`. In the fifth shot Kate is in both: big in the room and small in the reflection.
- **The count shot has nobody in the room** and five reflections, so the caption moves down to y 1560, below the mirror.
- **Spare pieces:**
  - The `dash` and `rearview` rooms aren't used; the rearview shot is the parking lot with the `rearview` overlay.
  - `josh_grin` and `kate_phone` are drawn but unused. The grin in the mirror is the overlay's own small Josh, drawn with `mini()`.
- **Captions as shipped:** the chunker split "The game | master spoke through" and "Why did you guys | leave | me in here?". To change them, see the Gotchas in `../shorts-studio`.

## What it can't do
- It's one finished story. A new story needs its own story, layout, cast and overlays; the rooms, characters and pipeline carry over.
- The friends never move within a shot. Reactions are cuts between sprites (smile, then fear).

## Dependencies (tested)
- `../shorts-studio` and `../escape-room-set`, imported by path, so keep the `kids-songs/` layout.
- Everything listed in `../shorts-studio/README.md` (Python 3.13.18, kokoro-onnx 0.6.1, sherpa-onnx 2.0.3, pillow 12.3.0, ffmpeg 6.1.1, Chrome only for `--cast` and `--overlays`).

Everything on screen is drawn or rendered from code and the music is synthesized. No photos or third-party assets are used.
