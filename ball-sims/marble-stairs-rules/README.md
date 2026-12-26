# marble-stairs-rules (game template)

One command for a Short on the classic 8-step rainbow staircase where every round follows a rule: steps disappear, marbles get bigger, everything gets faster, or the marbles never stop. Same stairs, same angle and same one-landing-per-note music as `../marble-stairs-song`, with a story on top that builds until the last second. No words on screen.

![preview](preview.png)

**Used in:** four Marble Pop Shorts (Dec 15 2026). GJ asked for "4 more variations alter the original rainbow staircase":
- `vanish`: *London Bridge Is Falling Down* (his best video's song), and the steps do fall down. Each round's last marble lands on the step that goes next; it drops into the floor behind the marble, and the next round leaps the gap. One marble on 8 steps, then 2 on 7, 3 on 6, 4 on 5, 5 on 4, 6 on 3 and 9 in a row over one giant gap from red to purple; then all six steps shoot back up. Original blue-gray studio. 126 bpm, 61 beats.
- `bigger`: *God Rest Ye Merry, Gentlemen*, with marbles from radius 0.55 to 4.2 (the classic one is 1.0). Every size plays its notes lower, down three octaves, and big ones thump and shake the picture. The giant ends with a 2.5-beat jump into the tray and throws everybody out of it. No chute: the marbles fall from the sky. Teal studio. 152 bpm, 77 beats.
- `faster`: *The Sailor's Hornpipe* (the tune orchestras race through faster and faster): 8 rounds of 16 beats, from 0.36 s a step to 0.11 s. The marbles start to shine and pull comet tails that grow with the speed, until the stairs are one rainbow of light. 57 marbles, midnight studio, 128 beats.
- `nonstop`: Bach's *Jesu, Joy of Man's Desiring*: down the front of the steps, a bounce off a white step at the bottom, back UP the back of the steps, a bounce at the top, and round again. A lap is 18 beats (two of Bach's bars); marbles drop in until all 18 places are full, then everybody jumps at once and lands on the last chord. Pink studio, no chute or tray, a closer camera. 200 bpm, 93 beats.
- Verified on a 2-core cloud session: `--check` passes for all four (every beat plays its written note); half-size stills of every round were looked at; contact sheets and thumbnails of all four finished mp4s too: 32.8 s, 34.4 s, 30.4 s and 31.4 s, −13.0 to −13.1 LUFS. Nobody has listened to them yet.
- Fixed along the way: the first `vanish` showed faint rectangles on the floor where steps had been, because a missing step lets more sky light onto the floor than the window covered (resting states are now traced in full and the windows feathered); the last rounds of `faster` flickered about 9 times a second, so fast rounds now glow steadily (2.3 % of the picture still changes that often, mostly the marbles themselves); the lanes of `nonstop` are 2.06 from the middle, so marbles pass at the turns without touching; and the pile in the tray swallowed the giant's landing in `bigger`, hence `blast`.
- The compositor's new options leave older videos alone: stills of `twinkle`, `skip-to-my-lou`, `swan-lake` and `jolly-good-fellow` are pixel-identical to the ones from the code before them.

YouTube copy is in `style.json`.

## Files
| file | what |
|---|---|
| `make_video.py` | the whole pipeline: static set → poses of moving steps → choreography and tray physics → music → frames in 2 workers → mp4 at −13 LUFS → thumbnail |
| `episodes/*.py` | one file per Short: tempo (`BPM`), studio (`LOOK`), camera and tray (`ENV`), tune, and `plan()`, which lists every marble's landings |
| `engine.py` | `Marble` (landings, size, colour, how it enters and leaves), exact hops of any length up or down, `Clock` (beats to video time, so a song can change speed), numba tray physics for spheres of any size, and the giant's `blast` |
| `moving_set.py` | steps that sink into the floor and come back: every frame of a move is path-traced, but only the window it touches |
| `music.py` | hits → melody, bass, chords and sparkles, octave shifts by size, thumps, scrapes, whoops; `check()` compares the result with the written notes |
| `style.json` | the values of each episode, and the YouTube copy |

## Reuse
```bash
./setup.sh ball-sims
cd ball-sims/marble-stairs-rules
python3 make_video.py vanish                 # or bigger, faster, nonstop
python3 make_video.py faster --check         # timeline and music only, in seconds
MARBLE_RES=540x960 STATIC_SAMPLES=9,16 BUILD_DIR=build/draft python3 make_video.py bigger --stills 290,876,960
LOOK=40,0.9,1 ... --stills 300               # try a studio colour (hue, saturation, brightness)
```
**A new rule:** copy the closest episode. `plan(S, engine)` returns the marbles and a `Clock`; optional keys:
- `moves`: `[dict(steps=[4], kind="drop", t0=seconds), dict(steps=[6, 5, 4], kind="rise", t0=..., gap=0.085)]`, in time order, never overlapping.
- `trail_s(t)` (tail length in seconds), `emit(t)` (how much the marbles shine), `shakes` `[(t, px)]`, `glow(hit)` (strength and decay of a step's light), `glow_boxes` and `glow_events` for extra glowing parts, `blast` (time, marble, speed).
- A module-level `boxes(S, base)` changes the set (`base` is the classic one: steps, pillars, tray, chute).
- `song`: `melody` (one MIDI note per beat, −n holds n, 0 rests), `chords`, and optionally `shift(r)`, `weight(r)`, `level(beat)`, `thumps`, `scrapes`, `whoops`, `notes`.

Run `--check` first: it prints every beat where the melody voice doesn't play the written note, or where nothing lands.

## Gotchas
- **Episodes import `engine` inside `plan()`**, not at the top: importing it loads the scene, which reads the tempo and the studio colours once.
- **Everything moves in beat time.** `Clock` speeds up the whole world, tray included, so hops keep their shape at any speed.
- **Big marbles don't fit between the steps.** From radius 1.7 they sit on the edges of the steps around them (`step_center`), a little forward. Leave 2 beats between marbles bigger than 1.9, or they overlap.
- **Leaps:** up to 3 steps take one beat, longer ones two. `leap_apex()` sets how high they go.
- **Photosensitivity:** when every step is hit on every beat, a full-strength flash each time would flicker. `nonstop` fades its glows into a steady light as the laps fill up; do the same in a new dense episode.
- **`build/` is big while rendering:** `vanish` writes 117 poses, about 10 GB. They can be deleted afterwards.
- A worker renders its frames in order, because the moving set is patched from one pose to the next.

## What it can't do
- Steps only move straight up and down, and the chute and tray don't move.
- The moving frames are traced with fewer samples (9 key, 16 ambient), so they're slightly grainier than the still set.
- The camera doesn't move.

## Dependencies (tested)
- Python 3.13, numpy, scipy, Pillow, numba 0.68.1, opencv-python-headless (only for `shakes`)
- gcc with OpenMP, ffmpeg 6.1.1 with libx264
- `../marble-raytrace-kit` (tracer, compositor, bells) and `../marble-stairs-song` (`scene.py`, marble colours)
- Linux x86-64, 2 cores
