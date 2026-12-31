# marble-christmas-special (9 Christmas Shorts, the Christmas Backrooms and the marble ski race)

The renderer and all twelve videos of Marble Pop's Christmas special (Dec 25 2026): nine vertical Shorts (a staircase of presents, a candy-cane spiral, gingerbread rooftops, a spinning peppermint, a snow globe, an advent house, a snowflake drawn by skaters, a tree that marbles decorate, and the classic rainbow staircase lighting up a MERRY CHRISTMAS sign) and three 16:9 long videos (the Christmas Backrooms, nine rooms that fill with marbles, an eight-marble ski race down a mountain, and the first eight Shorts joined in widescreen). The camera moves freely in every one, with no Blender and no GPU: an ISPC + Embree ray tracer with baked light draws a 1080×1920 or 1920×1080 frame in about 0.4–0.8 s on two cores. No words on screen, except the sign in `merry`, which GJ asked for. `scenes/post.py` makes the community post picture for the batch.

![preview](preview.png)

**Used in:** the Marble Pop Christmas batch. Verified numbers are at the end.

## The videos
| `make_video.py` name | what happens | song |
|---|---|---|
| `presents` | 26 marbles bounce down a mountain of wrapped presents | Joy to the World |
| `spiral` | candy-cane steps wind round a lit tree and light up | God Rest Ye Merry, Gentlemen |
| `gingerbread` | red roof vs green roof, into a mug of cocoa | Up on the Housetop |
| `peppermint` | 120 marbles on a peppermint that spins faster, last color left wins | Carol of the Bells |
| `globe` | 1, 10, 100, 1,000 marbles poured into a snow globe | Dance of the Sugar Plum Fairy |
| `advent` | 12 doors, twice the marbles behind each (4,095 in all) | The Twelve Days of Christmas |
| `skaters` | 12 marbles in Santa hats draw a glowing snowflake on ice | The First Noel |
| `tree` | 153 marbles bounce off toy drums and hang themselves on a bare tree; the last is the star | O Christmas Tree |
| `merry` | the classic rainbow staircase in the snow: 14 ornaments hop down it in the rhythm of the tune, each one sends up a spark that lights a letter of a neon MERRY CHRISTMAS sign, then 21 more flood the stairs | We Wish You a Merry Christmas |
| `backrooms` (16:9, 4:15) | nine rooms fill with marbles; the last one buries the camera | nine carols, muffled at first and clear at the end |
| `ski` (16:9, 4:04) | eight marbles in bobble hats race down 12 stretches | a ten-carol medley |
| `all8` (16:9, 4:05) | the eight Shorts re-rendered in full widescreen and joined with crossfades | each one's own |

## How it works
1. **Scene** (`scenes/xlib.py`): a numpy mesh kit with set pieces: `tree`, `gift`, `garland`, `snowman`, `cabin`, `wreath`, `candy_cane`, `mound`, `star5`, and materials with procedural textures (candy stripes, wrapping papers, Backrooms wallpaper, carpet, ceiling tiles, snow, ice, brick, planks, gingerbread, knit).
2. **Light** (`engine/`): lamps, sky and bounce light are baked per vertex, in up to four groups that can dim over time (`gains.f32`: flickering tubes, string lights coming on). The sun's shadows, marble shadows, reflections, glass, stars, aurora and snowfall are per frame. The bake is cached in `build/jobs/NN` until the set changes.
3. **Physics** (`scenes/sim.c`, `simlib.py`): soft-sphere marbles against boxes, capsules, balls, cones, tubes, height fields and moving parts, cached in `build/simcache`. `sim2.c` is the same with a guide for races: it keeps each marble near its target speed along the course and pulls the pack together.
4. **Scene API** (`scenes/cr.py`): `start`, `finish_mesh`, `animate`, `world`, `light`, `marbles`, `snowfall`, `camera`, `save`, `preview`, `render`. `common.py` imports everything a scene needs.
5. **Frames** go to ffmpeg in 90-frame chunks, so a stopped render picks up where it was. Sound is synthesized (`xaud.py`, on `../marble-raytrace-kit/bells.py`).

## Files
| file | what |
|---|---|
| `make_video.py` | one command per video |
| `build.sh` | compiles the renderer and both physics programs |
| `engine/render.ispc`, `engine/host.cpp` | the ray tracer |
| `scenes/s01.py` … `s09.py` | the Shorts, in the table's order |
| `scenes/sign.py` | the neon MERRY CHRISTMAS sign: stroke letters, board, string lights, stars; `letters()` and `sign()` put it in any scene |
| `scenes/post.py` | the square community post: twelve glass ornaments under the sign, each holding a picture you pass in, with number tags |
| `scenes/backrooms.py`, `backrooms_sound.py` | the nine rooms (`room1` … `room9`) and their sound |
| `scenes/course.py` | the ski run: centreline, snow surface, obstacles, race physics, seed search |
| `scenes/ski.py`, `ski_sound.py` | the 12 stretches (`z1` … `z12`), hats, cameras, finish, and the medley |
| `scenes/all_eight.py` | joins the widescreen Shorts and prints the chapters |
| `scenes/music_tools.py`, `hop.py`, `paths.py` | shared helpers |

## Reuse
```bash
apt-get install -y ispc libembree-dev libtbb-dev     # once per session
python3 make_video.py globe preview                  # stills in build/tmp/
python3 make_video.py globe                          # build/out/final/05.mp4
python3 make_video.py backrooms                      # renders each room, then joins them
cd scenes && python3 backrooms.py 3 pv 60,400,790    # frames of one room
cd scenes && python3 ski.py 9 pv .1,.5,.9            # moments of one stretch, as fractions
cd scenes && python3 course.py 0 16                  # try 16 races; put the one you like in ski.SEED
```
- **A new Backrooms room:** write a `roomN()` like the others (`shell`, `panel`, `hole`, `pour`, `lit_tree`, `door`), then `go(camera, look, fov)`.
- **A new race:** change the course in `course.py` (`amp`, `om`, `HW`, `SL`, `JUMPS`, `obstacles()`), then the pictures in `ski.py`. `RACER` and `HAT` set the marbles.
- **A new Short:** copy the closest `sNN.py`.
- **Another tune on the staircase:** in `s09.py`, `TUNE` is a list of (note, quarter notes) and every marble lands on every note onset, so the stairs move in the song's own rhythm instead of one hop per beat. `R1` … `R5` are the notes each marble starts on; a marble covers eight notes, so leave no gap. Set the chords in `bars`.
- **Another word on the sign:** add its letters to `GL` in `sign.py` as strokes on a one-unit-tall grid, change the words in `letters()`, and keep one marble per letter in `s09.py`.
- **A community post:** `cd scenes && SIZE=2160 python3 post.py out.png pic1.jpg:.5,.5,1 … pic12.jpg` (each picture may carry a crop: centre x, centre y, size).
- **Any Short in widescreen:** `WIDE=1,0,0 python3 s08.py render` (camera distance, lift, extra field of view) writes `build/out/wide/08.mp4`. `WIDE` and `EX` in `common.py` let a scene add ground, walls and props that vertical never shows; `s08.py` builds a wider living room with them.

## Gotchas
- Lathe profiles run upward for outward normals; a reversed one bakes dark.
- Glass must be inside `m.begin()` / `m.end()`, or it blocks the baked light.
- Build moving parts where they stand in the scene and animate them with offsets. Parts built at the origin are baked in whatever is there, which is usually the dark.
- Fixed parts that light up later (the sign's letters) need their own `m.glow()` index; they count as dark in the bake, and a lamp in a light group carries their light onto the scene.
- Never scale a part to zero to hide it: move it to z = −60.
- Side cameras need a clear view, so `Zone.keep` leaves trees and crowds out of their way.
- Stretches of the ski run have 0.8–1.6 million vertices and take 1–4 min to bake. The rooms take 2–20 s.
- For other scenes (used by `../marble-style-remixes`): `extra=dict(dynkey=14)` traces the sun's shadows per pixel, moving parts included, instead of using the baked ones; texture 19 is a beach and shallow sea in one surface (`uv.x` is the sand's height over the water, `p` is loop seconds and loop metres); `skymode=2` is a summer sky; a marble kind with a pattern and a glow glows in its pattern's colours.
- Also for other scenes: marble pattern 7 is clear glass that refracts, with a tinted shadow and a bright spot in it, and pattern 6 is rainbow bands; texture 20 is carved beech (`p` is fineness and the length after which it repeats), 21 a colour-banded wall with light rings, 23 a track that lights up bit by bit (both read `tex.f32`), 24 a round rug; a material whose slot 23 is above 0 takes on its vertex colour from the middle outwards, `glow` holding the seconds since the hit; `skymode=3` is a white studio with windows; `focus.f32` (distance in focus, blur beyond, blur in front, per frame) adds depth of field.
- `render.ispc` is compiled for AVX-512 where the CPU has it, otherwise AVX2 (`ISA=…` overrides).

## What it can't do
- No motion blur or depth of field.
- Baked light doesn't react to moving objects; marbles and moving parts only cast sun shadows and contact shadows.
- The race is steered by the guide, so don't describe it as free physics.

## Dependencies (tested)
- Ubuntu 24.04, Python 3.13, numpy, scipy, OpenCV, ffmpeg; `ispc` 1.22, Embree 4.3, oneTBB 2021.11, g++. No GPU, no Blender.
- Needs its siblings `../marble-raytrace-kit` (bells), `../marble-stairs-song`, `../marble-stair-designs` and `../marble-music-box` (song data).

## Verified (Dec 25 2026, 2-core cloud session)
- All nine Shorts, both long videos and the widescreen cut were rendered with this code and decode without errors.
- From a clean copy of these files, `make_video.py presents` made the whole Short in 11 min. Its sound is identical to the shipped file; its frames differ by 2.3/255 on average, because the light bake was fixed after that Short was rendered.
- From the same copy, every other Short, one Backrooms room, one ski stretch and one widescreen scene rendered a test frame, and `course.py` gave the shipped race exactly (Peppermint first in 231.17 s, second 0.03 s later).
- `merry` was added the same evening: 30.3 s, 905 frames, −12.9 LUFS, about 9 min to render. From a clean copy its sound is identical to the shipped file and four preview frames show the same picture; `spiral` still renders after the engine change (fixed glowing parts are dark in the bake). `post.py` made the 2160×2160 post in 1.5 min and ran from the clean copy at 720.
- Render times: Shorts 7–14 min each, Backrooms rooms 6–11 min each, ski stretches 3–8 min each.
