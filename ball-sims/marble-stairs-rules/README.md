# marble-stairs-rules (game template)

One command for a Short on the classic 8-step rainbow staircase where every round follows a rule: steps disappear, marbles get bigger, everything gets faster, the marbles never stop, their number doubles, they take the steps' colours, they look for their own colour, or they knock the snow off. One episode has two staircases and the marbles swap between them. Same stairs, same angle and same one-landing-per-note music as `../marble-stairs-song`, with a story on top that builds until the last second. No words on screen.

![preview](preview.png)

**Used in:** four Marble Pop Shorts (Dec 15 2026). GJ asked for "4 more variations alter the original rainbow staircase":
- `vanish`: *London Bridge Is Falling Down* (his best video's song), and the steps do fall down. Each round's last marble lands on the step that goes next; it drops into the floor behind the marble, and the next round leaps the gap. One marble on 8 steps, then 2 on 7, 3 on 6, 4 on 5, 5 on 4, 6 on 3 and 9 in a row over one giant gap from red to purple; then all six steps shoot back up. Original blue-gray studio. 126 bpm, 61 beats.
- `bigger`: *God Rest Ye Merry, Gentlemen*, with marbles from radius 0.55 to 4.2 (the classic one is 1.0). Every size plays its notes lower, down three octaves, and big ones thump and shake the picture. The giant ends with a 2.5-beat jump into the tray and throws everybody out of it. No chute: the marbles fall from the sky. Teal studio. 152 bpm, 77 beats.
- `faster`: *The Sailor's Hornpipe* (the tune orchestras race through faster and faster): 8 rounds of 16 beats, from 0.36 s a step to 0.11 s. The marbles start to shine and pull comet tails that grow with the speed, until the stairs are one rainbow of light. 57 marbles, midnight studio, 128 beats.
- `nonstop`: Bach's *Jesu, Joy of Man's Desiring*: down the front of the steps, a bounce off a white step at the bottom, back UP the back of the steps, a bounce at the top, and round again. A lap is 18 beats (two of Bach's bars); marbles drop in until all 18 places are full, then everybody jumps at once and lands on the last chord. Pink studio, no chute or tray, a closer camera. 200 bpm, 93 beats.
- Verified on a 2-core cloud session: `--check` passes for all four (every beat plays its written note); half-size stills of every round were looked at; contact sheets and thumbnails of all four finished mp4s too: 32.8 s, 34.4 s, 30.4 s and 31.4 s, −13.0 to −13.1 LUFS. Nobody has listened to them yet.
- Fixed along the way: the first `vanish` showed faint rectangles on the floor where steps had been, because a missing step lets more sky light onto the floor than the window covered (resting states are now traced in full and the windows feathered); the last rounds of `faster` flickered about 9 times a second, so fast rounds now glow steadily (2.3 % of the picture still changes that often, mostly the marbles themselves); the lanes of `nonstop` are 2.06 from the middle, so marbles pass at the turns without touching; and the pile in the tray swallowed the giant's landing in `bigger`, hence `blast`.
- The compositor's new options leave older videos alone: stills of `twinkle`, `skip-to-my-lou`, `swan-lake` and `jolly-good-fellow` are pixel-identical to the ones from the code before them.

And five more (Dec 17 2026), when GJ asked for "another double staircase variation" and "regular rainbow staircase variations":
- `swap`: *Chopsticks* (Euphemia Allen, 1877) on **two staircases** of 12 steps, the second one's rainbow running the other way. Every hop is a jump across to the other stairs: front to back ducks low (1.0 above the step), back to front flies high (4.1), so a pair crosses in mid-air without touching (the closest two marbles get on the stairs is checked: they never touch). Rounds of 1, 2, 4 and 16 pairs, so the last one is two streams woven through each other. The pair plays the waltz's two notes, one each (`song["second"]`). Warm marbles start in front, cool ones at the back. Mint studio, nearly head-on. 168 bpm, 72 beats.
- `doubling`: *The Ants Go Marching* (When Johnny Comes Marching Home, 1863): 1, 2, 4, 8, 16, 32 marbles, two by two from the second round on. A bigger tray holds all 63. Pink studio. 200 bpm, 91 beats.
- `paint`: *Take Me Out to the Ball Game* (1908): white marbles that take the colour of every step they touch (`paint`), so a full staircase is a rainbow of marbles. They all leave the last step purple, the tray fills up purple, and on the last chord two rainbows run through it. Peach studio. 176 bpm, 90 beats.
- `home`: *Oh Where, Oh Where Has My Little Dog Gone* (1864): every marble hops down until it finds the step of its own colour, bounces to its place and stays, with a chime. Eight search one after the other, eight come two beats apart, and the last eight drop in one a beat, purple first and red last, so they all get home on the same beat: the final note. Then a wave of jumps runs up the stairs on a C major scale. Lavender studio, no tray. 138 bpm, 62 beats.
- `snowfall`: *We Three Kings* (1857) with sleigh bells, on a staircase buried in snow, in falling snow, between block pines. The first marble knocks the snow off step by step and the rainbow comes out; later landings kick up a little powder. 192 bpm, 93 beats.
- The melodies were checked note by note against published transcriptions (folktunefinder.com 51366, 13077 and 49797, and for Little Dog 171603 plus a harmonica tab on harmonica.ru); *Chopsticks* was written from memory of the well-known two-finger piece.
- Verified on a 2-core cloud session: `--check` passes for all five, half-size stills of every round were looked at before the full renders, and contact sheets and thumbnails of the finished mp4s after them. `swap` 29.0 s, `doubling` 30.5 s, `paint` 34.4 s, `home` 30.6 s and `snowfall` 32.5 s, −13.0 to −13.1 LUFS, 11 to 15 minutes each. `snowfall` was rendered with `STATIC_SAMPLES=36,49`. Nobody has listened to them yet.
- The older episodes are unchanged: `vanish`, `bigger`, `faster` and `nonstop` give a byte-identical timeline, marble paths and soundtrack, and two draft stills each of `nonstop` and `bigger` are byte-identical.

Three more (Dec 25 2026), when GJ asked for the classic staircase "at different angles and gimmick variations":
- `invisible`: Bizet's *Habanera* on steps nobody can see. A step shows itself only while it's hit (`shown(t)` in the plan, drawn by `ghost.py`, which blends the full set with one traced without steps); more marbles hold more of it, and the last round keeps it all lit. Floating steps, no pillars, seen low from the front corner. 176 bpm, 72 beats.
- `trampoline`: Bizet's *Toreador Song*. Step 4 is a trampoline that throws every marble over three steps, higher every round until they leave the picture. A landing can have its own `high` (a fourth value). Beats with everybody in the air play softly (`silent_ok`). Cyan studio, low camera. 176 bpm, 68 beats.
- `rewind`: Beethoven's *Für Elise*, down the stairs until the tray is full, then the whole video, sound included, runs backwards at twice the speed (`rewind=2` in the plan) and ends on its first frame, so it loops. Green studio, seen from behind and above. 240 bpm, 72 beats.
- The tunes were written from memory of the well-known pieces and not checked against a score.
- Verified on a 2-core cloud session: contact sheets and thumbnails of the three finished mp4s were looked at: 28.0 s, 26.5 s and 30.0 s, all −13.0 LUFS, 4 to 10 minutes each (`invisible` traces two sets). `rewind`'s last frame matches its first to within compression noise. `nonstop`, `swap` and `paint` still write identical timelines, marble paths and soundtracks. Nobody has listened to the new ones yet.

YouTube copy is in `style.json`.

## Files
| file | what |
|---|---|
| `make_video.py` | the whole pipeline: static set → poses of moving steps → choreography and tray physics → music → frames in 2 workers → mp4 at −13 LUFS → thumbnail |
| `episodes/*.py` | one file per Short: tempo (`BPM`), studio (`LOOK`), camera and tray (`ENV`), tune, and `plan()`, which lists every marble's landings |
| `engine.py` | `Marble` (landings, size, colour, how it enters and leaves), exact hops of any length up or down, `Clock` (beats to video time, so a song can change speed), numba tray physics for spheres of any size, and the giant's `blast` |
| `moving_set.py` | steps that sink into the floor and come back: every frame of a move is path-traced, but only the window it touches |
| `ghost.py` | steps that show and hide: blends the full set with the bare one, step by step |
| `snow.py` | falling snow in front of and behind everything, powder puffs, and a set that changes state at given times (the snow on a step) |
| `music.py` | hits → melody, bass, chords and sparkles, octave shifts by size, thumps, scrapes, whoops; `check()` compares the result with the written notes |
| `style.json` | the values of each episode, and the YouTube copy |

## Reuse
```bash
./setup.sh ball-sims
cd ball-sims/marble-stairs-rules
python3 make_video.py vanish                 # or bigger, faster, nonstop, swap, doubling, paint, home, snowfall, invisible, trampoline, rewind
python3 make_video.py faster --check         # timeline and music only, in seconds
MARBLE_RES=540x960 STATIC_SAMPLES=9,16 BUILD_DIR=build/draft python3 make_video.py bigger --stills 290,876,960
LOOK=40,0.9,1 ... --stills 300               # try a studio colour (hue, saturation, brightness)
```
**A new rule:** copy the closest episode. `plan(S, engine)` returns the marbles and a `Clock`; optional keys:
- `moves`: `[dict(steps=[4], kind="drop", t0=seconds), dict(steps=[6, 5, 4], kind="rise", t0=..., gap=0.085)]`, in time order, never overlapping.
- `trail_s(t)` (tail length in seconds), `emit(t)` (how much the marbles shine), `shakes` `[(t, px)]`, `glow(hit)` (strength and decay of a step's light), `glow_boxes` and `glow_events` for extra glowing parts, `blast` (time, marble, speed).
- `paint`: per marble `[(time, sRGB), ...]`, colour changes that blend over `PAINT_S`.
- `puffs` `[(t, (x, y, z), half x, half z, how many, speed)]`: turns on the falling snow and adds bursts of powder. `states` `[(t, boxes, steps that change)]`: the set changes at that time; only the window round those steps is traced again.
- `elements`: the glowing steps, when they aren't the classic eight (`swap` has 24, each with its own z).
- `boxes`: what the marbles can hit at the end. Wrap the five tray boxes in `engine.tray_walls()` when the tray gets full, so nobody spills over the rim. `Marble(exit=(point, beats))` aims the last hop; fill the tray from the far end.
- A module-level `boxes(S, base)` changes the set (`base` is the classic one: steps, pillars, tray, chute).
- `song`: `melody` (one MIDI note per beat, −n holds n, 0 rests), `chords`, and optionally `shift(r)`, `weight(r)`, `level(beat)`, `thumps`, `scrapes`, `whoops`, `notes`, `second` (a second voice, note by note), `powder`, `sleigh`. The final chord is `"C"`, `"Am"` or `"Em"`.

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
