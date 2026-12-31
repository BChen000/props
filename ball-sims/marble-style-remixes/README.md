# marble-style-remixes

Six seamless Marble Pop loops, each our own idea in the style of a clip GJ sent on Dec 31 2026: a toy race through a sunny room, a glass marble in a carved wooden track, a wall that plays music, a beach marble race, a wall toy and a wall of neon blocks. His ask: "the three should be styles that are very similar but not copies of these 3 vids. The vids I sent act as styles", then "here's 3 themes that I want you to try". Rendered with the mesh ray tracer of `../marble-christmas-special`, no Blender and no GPU. No words on screen.

![preview](preview.png)

| Script | Video | The style it follows | What's ours | Length |
|---|---|---|---|---|
| `toyrace.py` | six candy-striped marbles race down a white toy marble run and light it up as they go | a phone video that follows six coloured marbles through a plastic marble run in a living room | a run through an arch into the same room one storey lower, so it never ends; each note of *The Entertainer* lights the next stretch ahead of the leader; real knocks and overtaking, and all six lead at some point | 12 s |
| `woodglass.py` | a clear glass marble winds down a carved beech track | glass marbles rolling along a carved wooden serpentine on white tiles | one bend per note of *Ode to Joy*; a coloured chime plate waits outside each bend and tints the glass when it rings | 12 s |
| `musicwall.py` | a rainbow marble bounces off pads on a bright wall | a rainbow marble that plays a song on pads and rails along a red and purple wall | white pads take on each note's colour and leave a spot and a light ring on the wall; a shaft, a tunnel and rails; the *Can-can* | 12 s |
| `lagoon.py` | five glowing marbles race down a white track over a beach | chase-camera marble race on a white course laid over real rock, rainbow obstacles | a turquoise lagoon with umbrellas and rocks; bumpers, sliding bars and turnstiles; real physics cut into a loop, so the race never ends; our own marimba tune, every knock rings a note | 12 s |
| `walltoy.py` | one marble goes round a wall toy for ever | a perpetual marble machine on a board, plain colours, soft daylight, toy sounds | a candy-stripe screw lifts it, four chime bars, two paddle wheels, a drum and a slide | 9 s |
| `neon.py` | a glowing marble hops along dark blocks and switches on a sign in each one | a glowing marble on dark hanging blocks at dusk, each block lights up on its note, close swinging camera | eight neon signs, a colour per note, the lit storey stays on above you, candy-swirl marble, *Spanish Romance* | 12 s |

**Used in:** six Marble Pop loops made Dec 31 2026. The first three (`lagoon`, `walltoy`, `neon`) had 1,605, 1,709 and 1,213 views on Instagram three hours after posting, while the hopping-path loops posted beside them had 19K to 43K. So the second three keep what the hits share: something pale that takes on strong colour, a tune people know on every hit, and the way ahead in view (no results yet). Their loop steps are 6.9 against 6.4 to 7.0 next to it (`toyrace`), 12.6 against 10.5 to 12.4 (`woodglass`, where the marble changes colour on that very note) and 3.5 against 3.7 to 12.9 (`musicwall`), all at -13.0 to -13.1 LUFS with every melody note at 0.77 or more of the typical level. Full renders took 15 to 25 min on shared cores. The first three were checked with `check.py`: the loop step is 9.1 against 6.1 to 11.7 next to it (`neon`), 5.8 against 5.6 to 5.7 (`lagoon`) and 2.1 against 1.7 to 1.9 (`walltoy`, whose striped screw is the only thing that moves there); all three are 1080×1920 at -13.0 LUFS. From a clean copy the renderer builds and all three scenes render stills. The sound was measured, not listened to. Full renders took about 7 min (`neon`), 14 (`walltoy`) and 18 (`lagoon`) on 2 shared cores.

## Files
| file | what |
|---|---|
| `remix.py` | canvas, the renderer, helpers (`cut_sheet()` cuts a clean-edged hole in a sheet) and the finishing step (`pv`, `audio`, `render`) |
| `sound.py` | synthesized kalimba, harp, plucks, chime bars, wood, pads, `on_phase()` and `choke()` so repeated notes don't cancel each other, and `loop_mix()`, whose output loops |
| `toyrace.py`, `woodglass.py`, `musicwall.py`, `neon.py`, `walltoy.py`, `lagoon.py` | the six scenes, settings at the top |
| `toyrace_sim.py` | the toy run's track and the race on it: six discs in (along, across), pulled gently toward changing places in the pack, which settle into a race that repeats every lap |
| `lagoon_race.py`, `race.c` | the lagoon's course and its physics: thousands of loops are simulated, the 12 seconds that end closest to their start are kept, and the last 1.3 s are blended so they close exactly |
| `check.py` | checks a finished video: loop step, brightness, loudness, specs |
| `style.json` | looks, sounds, titles |

## Reuse
```bash
apt-get install -y ispc libembree-dev libtbb-dev         # once per session (apt-get update first)
bash ../marble-christmas-special/build.sh                # compiles the renderer
RES=540x960 AA=2 python3 neon.py pv 0,60,150,240         # stills in build/tmp/neon.png
python3 neon.py                                          # build/Marble_Neon_Wall.mp4
python3 check.py build/Marble_Neon_Wall.mp4
python3 neon.py render --sound                           # new music on the finished picture, seconds
```
- **Toy race, a new race:** `python3 toyrace_sim.py 60` lists seeds with how often the lead changes and how many marbles lead; then `SEED=52`. Keep `err` under 0.02, since that is how far off closing the lap is. New track: the pieces in `_build()`; the room moves by `D` per lap.
- **Glass in wood, a new song:** `SONG` is (pitch, quarters) and needs an even number of notes. `python3 woodglass.py plan` prints the tightest bend, which must stay wider than the groove.
- **Music wall, a new song:** `SONG` is (pitch, eighths, step to the next hit, kind). `python3 musicwall.py plan` draws the path and lists pads the marble would clip.
- **Neon, a new song:** `MEL` is one note per beat and must fill one turn (`N` blocks); each pitch needs a sign and colour in `SIGN`.
- **Neon, a new sign:** add its outline to `sign()`. Outlines are extruded from their centre, so split anything hollow into pieces, or use `strip()` as the moon does.
- **Wall toy, a new route:** the marble is choreographed in `marble(t)`: rides, throws (`arc()`, with the toy's gravity `G`) and slides, each starting where the last one ends. Put contacts on a 0.25 s grid and the sounds line up.
- **Lagoon, a new race:** other `seed` in `lagoon_race.pick()`; run `python3 lagoon_race.py` to see how well it closes and how often the lead changes. New obstacles: `BUMP`, `BARS`, `TURN` (give moving ones whole cycles per loop).

## Gotchas
- `lagoon_race.py` can't be called `course.py`: the Christmas scenes on the same path already have one.
- When a camera follows a pack past stacked track, check a contact sheet: two turns round a tower hid the marbles, one wide loop and a higher camera didn't. `toyrace.py` prints how much of the pack is in the picture.
- A queue that waits with `pgrep -f "x.py render"` finds its own command line and waits for ever; run the scenes one after another in a script.
- The loop point is where missing scenery shows. The toy race first had too few rooms ahead (the far arch opened on nothing at the end) and an unfurnished one behind (its wall lost a shadow), and the wood grain didn't repeat after a lap. `check.py`'s first number above its neighbours is the sign; then look at the last two and first two frames side by side.
- Everything has to repeat: the lagoon's sand, props and noise every `L` metres, the neon room every `DROP` metres, paddle wheels by a third of a turn, the screw by whole turns.
- Obstacles must never form a pocket. Pegs in the outer lane are set into the wall and the sliding bars lean downstream, otherwise a marble gets stuck for good.
- A white track burns out quickly: keep the sun near 2 and the sky at 0.4.
- In the neon room each sign's light sits behind its block, so the wall glows and the block's face stays dark.
- Sun shadows are traced per pixel here (`dynkey` in the renderer), because baked ones looked like steps on the toy's board and moving parts had none.
- *Spanish Romance* repeats notes three and four times: without `on_phase()` two of them came out at a third of their level.

## What it can't do
- No motion blur. Depth of field (`focus.f32`) is a blur of the finished picture by distance. Glass marbles refract once in and once out and don't show other glass inside them. Glowing signs light things only through a dozen point lights near the marble.
- The wall toy is choreography, not physics. The lagoon race is physics on a flat plane with a steady push that keeps the pack together, so don't call it a free race; the marbles don't hop.

## Dependencies (tested)
- Ubuntu 24.04, Python 3.13, numpy, scipy, OpenCV, ffmpeg 6.1; `ispc` 1.22, Embree 4.3, oneTBB, g++ and gcc 13. No GPU.
- Siblings: `../marble-christmas-special` (renderer, mesh kit) and `../marble-raytrace-kit` (bells, reverb).
