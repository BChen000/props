# marble-void-descent

The code behind "What's at the Bottom of the Marble Void?", the 5-minute 16:9 version of `../marble-void-stairs`: one gold marble falls through 13 rooms of a bottomless shaft, with a moving camera, moving set pieces and a tune per room. Every room has its own colours, set, trick and tune, until it reaches the bottom, whose floor opens and drops it into the first room again. No words on screen. It keeps the Short's method (a C physics sim and a C ray tracer with baked set light, no Blender, no GPU) and turns it into an engine for moving-camera marble rooms: moving set pieces, marbles of any size, glowing marbles, gravity that changes, slow motion, and a room builder in Python.

![preview](preview.png)

**Used in:** "What's at the Bottom of the Marble Void? 🕳️" (Marble Pop, made Dec 15 2026; 5:03, 9,094 frames, 1920×1080, 30 fps, −14 LUFS). Verified on the shipped file: it decodes with no errors, picture and sound are the same length, −14.0 LUFS with a −3.6 dB peak, frames from all 12 joins and full-size stills of every room were looked at, and the giant's landing and the flood gate are heard within 0.06 s of being seen. From a clean copy of this folder: the sims of `stairs`, `glow`, `slide`, `giant` and `bounce` came out byte-identical, `loop` rendered from nothing in 5 min 20 s and matches the shipped room (56 dB PSNR), and `audio.py` + `finish.py` over the shipped frames gave the same video and audio streams.

## The rooms
| room | what happens | tune |
|---|---|---|
| `stairs` | the Short's teal stairs, wider; the gold marble rolls off its own diving board | Gymnopédie No. 1 |
| `spiral` | 46 rainbow steps wind round a pole and the camera circles down with the marble | Bach, Prelude in C |
| `crossing` | four doors fill a funnel with a sorted four-colour mosaic, a trapdoor drops it, a second funnel holds it all mixed | Canon |
| `bounce` | 20 drum pads placed by the physics, so every row bounces on the beat; each hit plays a note | Haydn's Surprise |
| `glow` | night: neon marbles light the stairs | Sugar Plum Fairy |
| `slide` | the camera rides behind the gold marble down a banked slide | Can-can |
| `wheels` | five bucket wheels hand marbles down | Daisy Bell |
| `floating` | gravity goes to zero, the pile drifts up and swirls, gravity comes back and the deck opens | The Blue Danube |
| `giant` | a giant swirl marble lands in slow motion and rolls down after everyone | Mountain King |
| `flood` | a gate lifts and 3,309 marbles flood a grand staircase | Ode to Joy |
| `tunnel` | 30 doors burst one by one, on the beat, as the marble falls past | an original climb |
| `bottom` | 8,971 marbles at the bottom; the gold one lands; the floor opens | a swell, Gymnopédie on celesta |
| `loop` | the first room again from above, then the dark (time for an end screen) | Gymnopédie No. 1 |

## How it works
1. **A room** (`levels.py`) is one function that returns a `kit.Level`: the set (`flight`, `landing`, `spiral`, `funnel`, `wheel`, `plank`, `door`, `box`, `cap`), emitters, marble palettes, the look (wall colours, patterns, decals, light) and the camera.
2. **Physics** (`sim.c`): soft spheres with spin, any radius, against boxes, capsules, moving pieces (`mover.h`: spin, slide, hinge, swing) and the walls. Neighbour lists make 1,000 marbles cost about 10 s for 30 s of video, and the 8,971 of `bottom` about 4.5 min.
3. **The gold marble** is a real marble in the sim. It can be nudged along waypoints (`guide`), kept in a lane (`lane`), and the crowd parts around it when it falls (`part`), so the camera can see it.
4. **The joins.** Every room starts and ends with the camera 1.55 m above the gold marble, looking straight down, so the marble holds the same place on screen. A room's light comes up over its first 0.85 s (`light_keys`), its first frames are filled in backwards from the fall (`backfill`), and `finish.py` dissolves the last 12 frames of a room into the first 12 of the next (`XF`). Bare cuts looked like cuts: the crowd and the walls popped.
5. **Rendering** (`render.c`): the Short's ray tracer with 8-wide BVHs (AVX2), antialiasing that reuses shaded neighbours, lightmaps for the still set, moving pieces re-lit every frame, marbles that light what is around them, wall patterns and decals (cloud, star, heart, dot, moon, ring).
6. **Sound** (`songs.py`, `audio.py`): a tune per room written note by note, one hit for every marble impact in the sim, doors, falls and the big moments, mixed to −14 LUFS. Everything is synthesized and the tunes are public domain.

## Files
| file | what |
|---|---|
| `levels.py` | **every room**, and `ORDER` |
| `kit.py` | the room builder: set pieces, doors, emitters, look; writes `scene.txt` and `look.txt` |
| `make_video.py` | `sim`, `still`, `preview`, `frames` per room, and the camera (`Camera`) |
| `sim.c`, `render.c`, `mover.h` | physics, ray tracer, and the motion of moving pieces shared by both |
| `timeline.py` | the teaser shots and where every room starts |
| `songs.py`, `audio.py` | the tunes, and the whole soundtrack → `build/audio.wav` |
| `finish.py` | teaser + rooms + sound → `build/out/marble_void_descent.mp4`, chapters and YouTube copy |
| `thumbnail.py` | the thumbnail, with the hook HOW DEEP? and without |
| `tools.py` | `info`, `camera` and `seeds` checks for new rooms |
| `bounce_pads.json`, `bounce_time.json` | the fitted drum pads (delete both to fit them again) |
| `style.json` | the rooms, looks, tunes and YouTube copy |
| `preview.png` | a frame from each room |

## Reuse
```bash
python3 make_video.py sim                 # every room's physics (or name rooms: sim glow slide)
python3 make_video.py preview glow        # a room at 480x270, plus a contact sheet (build/glow/sheet.jpg)
python3 make_video.py still glow 6 13     # full-size stills
python3 make_video.py frames              # every room at 1920x1080; skips finished 60-frame chunks, so it resumes
python3 audio.py                          # the soundtrack (about 40 s)
python3 finish.py                         # joins everything
python3 thumbnail.py                      # needs the font: ../marble-raytrace-kit/get_fonts.py
```
**A new room:** write a function in `levels.py`, add it to `ORDER`, and give it a tune in `songs.py` and `audio.room_music`. Start it with `drop_hero`, end it with `exit_z`. Then `sim`, `tools.py info`, `preview`, look at the sheet, and fix the camera with `tools.py camera`.
**Another video from these rooms:** change `ORDER`, the palettes and the seeds. `tools.py seeds ROOM 1 9` finds runs where the gold marble leaves when you want.
**A Short from one room:** set `W, H = 1080, 1920` in `make_video.py` and give the room a wider `fov`.

## Gotchas
- Any change to a room's set, emitters, seed or to `sim.c` gives a different run: the gold marble leaves at another time and the room's length changes. Render the frames, then don't touch them; `finish.py` and `audio.py` read the lengths from the same sims.
- The gold marble needs help in crowds. Without `guide` it sat in a corner of `glow` for 20 s, and without a lane it fell off the front of the wheels.
- A marble pulled exactly along a waypoint divides by zero if it starts on it; `sim.c` guards this, keep the guard.
- Streams that share a lane collide where the path turns back. In `bounce` the rows leave the gold marble's lane empty.
- Overlapping boxes make ridges. Widening the slide's side panels by 3.5 cm threw the gold marble off it.
- Motion blur is either off or 5 subframes; 2 or 3 look like a double image.
- `-ffast-math` makes `isnan()` useless and can round the lightmap layout differently between builds, so sizes are taken with a small bias.
- The gold marble enters the sim a moment after the room starts. Without `backfill` it is missing from the first frame of every room.
- A full render took about 2 h on 2 cores while other work shared them, so look at `preview` sheets and stills first.
- Background jobs stop a few minutes after a chat turn ends: run `frames` in the background and poll it in the same turn.

## What it can't do
- Only boxes and capsules; no meshes, no glass.
- Only the giant marble shows its spin.
- Moving pieces don't darken the ambient light of the still set (they do cast shadows).
- Marbles don't reflect each other, and there is no depth of field.

## Dependencies (tested)
- gcc 13.3.0 with OpenMP, an x86-64 CPU with AVX2 and FMA
- Python 3.13.18, numpy 2.5.3, scipy 1.18.1, Pillow 12.3.0
- ffmpeg 6.1.1 with libx264 and the built-in AAC encoder
- Montserrat for the thumbnail, from `../marble-raytrace-kit/get_fonts.py`
