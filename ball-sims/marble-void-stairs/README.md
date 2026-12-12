# marble-void-stairs (marbles falling into the void)

One command for a dreamcore "marbles falling into the void" Short with a moving camera: glossy marbles burst out of glowing white doors in a tall teal shaft with clouds on the walls, roll down floating wooden flights with black cable railings, spill from flight to flight and fall into a dark void. The camera follows the cascade, tilts to look straight down the shaft, dives through the dark to a lower section where warm and cool marbles pour out of two facing doors and merge on a T of stairs (seen from straight above), then dives past the stairs, turns to face one last door that sprays marbles at the lens, flips to look up and falls backward into the dark while the light at the top shrinks away. No words on screen. It's GJ's copy of a viral Blender format (his reference screen recording, Dec 12 2026), built from scratch: a C physics sim and a C ray tracer, with no Blender and no GPU.

![preview](preview.png)

**Used in:** "1,000 Marbles Fall Into the Void 🕳️" (Marble Pop, made Dec 12 2026; 25.5 s, 765 frames, 1080×1920, 30 fps, −13.1 LUFS, 1,790 marbles). Verified on a 2-core cloud session:
- The sim took 26 s; the bake 4 s; the frames 22 min in 13 chunks of 60 (0.6–1 s a frame, and up to 8 s for the motion-blurred ones); the sound 7 s.
- From a fresh copy of these files, `make_video.py sim` gives a byte-identical `pos.bin` and `events.bin`, `audio.py` a byte-identical `audio.wav`, and `make_video.py still 4.0 20.2` byte-identical frames. A finished video frame differs from its still by 2.0/255 on average (H.264).
- `make_video.py preview` renders the whole video at 540×960 in about 4 min.

## How it works
1. **The set** (`scene.py`, settings in `settings.py`): a square shaft 5 m wide. Section A is four flights that spiral down the walls (north, east, south, west), each starting from a landing and ending in mid-air above the next landing, with two doors feeding it. Section B, 58 m lower, is two doors facing each other whose short flights meet on a middle landing, and one flight that goes on and ends over the void. The last door is alone in the void below. Treads lean forward 4° and landings 4° toward their exit, so the stairs drain instead of parking marbles. Every piece is a box (wood steps, plaster undersides, stringers, door recesses and casings) or a capsule (posts, handrails, cables); `build/scene.txt` lists them for both C programs.
2. **Physics** (`sim.c`): about 1,800 marbles as soft spheres with spin (spring, damper and Coulomb friction, 3,000 steps a second) against the boxes, capsules and the four walls, which have holes where the doors are. Each door emits marbles from inside its recess at a burst rate and then a steady rate. It writes every marble's position for every frame, plus every impact (time, speed, material, place) for the sound. About 25 s on 2 cores.
3. **The void trick**: light is a function of height (`LIGHT_PROFILE`): section A is lit, a band below it is black, section B is lit again, then black. Section A's marbles are deleted inside the black band (`kill`), so none land on section B, and section B's light only comes on while the camera dives (`LIGHT_B_ON`), so the shaft looks bottomless when you first look down it.
4. **Rendering** (`render.c`): the set's soft key shadows and ambient occlusion are baked once into lightmaps (every box face and wall, 3 cm texels, about 5 s). Each frame, rays hit the walls (analytic, with cloud decals and door holes), a BVH of the set and a BVH of the marbles. Marbles get analytic soft shadows and occlusion from each other, light from the set from a few rays per marble, a key highlight and a reflection of the shaft. Edges get 4 extra samples, fast moments get motion blur from 4 to 8 subframes, then bloom, vignette and ACES. Frames are noise-free.
5. **Camera** (`settings.CAMERA`): keys of time, position, yaw and pitch, interpolated without overshoot; pitch passes through ±90° without flipping, so it can look straight down, dive and then look straight up. After `CAM_ACCEL_FROM` it free-falls.
6. **Sound** (`audio.py`): one synthesized hit per impact from the sim (wood tok, wall thud, rail ting, marble click), loud by impact speed and distance to the camera and panned by screen side; a rolling bed that follows the clatter; Satie's *Gymnopédie No. 1* (1888, public domain) on a music box with a pad and bass; a pop and a sparkle for each door, whooshes for the dives, a low boom when section B lights up, and at the end the music slows down and goes muffled as the camera falls. Normalized to −13 LUFS.

## Files
| file | what |
|---|---|
| `settings.py` | **every setting**: shaft, light profile, stairs, doors (times, rates, colours, kill heights), clouds, physics, look, camera keys, motion blur, thumbnail time |
| `scene.py` | builds the flights, landings, railings and door recesses → `build/scene.txt` |
| `sim.c` | the marble physics → `build/pos_raw.bin`, `events.bin`, `marbles.txt` |
| `render.c` | `render bake …` (lightmaps) and `render video …` (raw RGB frames on stdout) |
| `make_video.py` | the whole run, plus `still T…`, `preview`, `frames`, `sim`, `cam` |
| `audio.py` | the soundtrack → `build/audio.wav` |
| `style.json` | the shipped values and the YouTube copy |
| `preview.png` | eight moments of the video |

## Reuse
```bash
python3 make_video.py                     # everything → build/out/short.mp4 and build/out/thumbnail.jpg
python3 make_video.py sim                 # just the set and the physics (~25 s)
python3 make_video.py still 1.5 9 15.2 22 # full-size stills at these times → build/stills/
python3 make_video.py preview             # the whole video at 540x960 without sound → build/preview.mp4 (~4 min)
python3 make_video.py frames              # only the frames (skips finished 60-frame chunks, so it resumes)
python3 audio.py                          # only the sound
```
To make a new episode:
- Change door colours (`pal`: `rainbow`, `warm`, `cool` or a new list in `PALETTES`), times and rates in `DOORS`, the wall colour (`WALL_RGB`) and `CLOUDS`, then `still` a few busy moments.
- New stairs: `scene.build()` is plain Python. `flight(p0, d, l, n, sides)` makes `n` steps from the top edge `p0` along `d`; `landing(x0, x1, y0, y1, z_exit, exit_dir, rails)` makes a landing that leans toward its exit. Put each flight's end in mid-air above the next landing, about 0.75 m higher, and check where the marbles go with `sim` and the flow printout below.
- New camera: edit `CAMERA` and look at `preview`. Keep the camera at least 0.4 m from railings and marble streams; marbles closer than 0.34 m to the lens are left out.
- Check the flow after `sim`, for example how many marbles are on each section every second (see Gotchas).

**Copy for YouTube** (Marble Pop style: short, easy for kids, no text on the thumbnail):
- Title: `1,000 Marbles Fall Into the Void 🕳️`
- Description: `Marbles pour out of magic doors, roll down endless stairs… and fall into the void 🕳️` / `Pick your color in the comments 🔴🟠🟡🟢🔵🟣` / `Made with a homemade 3D marble sim` / `#marbles #satisfying #dreamcore #marblerun #asmr`
- Thumbnail: `build/out/thumbnail.jpg`, the T junction at `THUMB_T` with no text.

## Gotchas
- `render.c` is built with `-ffast-math`, which makes `isnan()` always false. Missing marbles are NaN in `pos.bin`, so the renderer tests the bit pattern (`bad()`) instead. Use the same flags for the bake and the render: the lightmap layout comes out a different size without them ("bake mismatch").
- The sim's static collision grid has to reach past the walls by more than the door depth (it's `S + 1.3`). With `S + 0.5`, marbles deep inside a door recess got no floor, sank into it and were shot out at 100 m/s.
- Marbles on flat treads stop for good; that's why treads and landings lean 4°. Without it about 470 marbles stayed on section A forever and section A's marbles came to rest on section B before its doors opened.
- Section A's spill lands all over the shaft below (one run: 331 marbles crossed z = −9.5 at every x and y). Putting section B lower than a black band and deleting section A's marbles inside the band is what keeps B's two teams pure.
- Motion blur is subframes, so a marble flying at the lens shows its highlight as dots when there are too few. The door burst at the lens uses 8 subframes with a 0.4-frame shutter.
- The bake is cached by a hash of `scene.txt`, `look.txt` and `render.c`; change any of them and it bakes again (about 5 s).
- Background jobs stop a few minutes after a chat turn ends: run `frames` in the background and poll it in the same turn; finished chunks are kept.

## What it can't do
- Marbles are one size and plain glossy colours (no swirls, glass or metal), and their spin isn't drawn.
- Marbles don't reflect each other, and there's no depth of field.
- Rails and cables aren't in the lightmaps: they get flat ambient light and no shadows.
- Only boxes and capsules: no curved stairs or meshes.
- The music is written note by note in `audio.py` (`mel`); a new song means writing its notes there.

## Dependencies (tested)
- gcc 13.3.0 with OpenMP (`-O3 -march=native -fopenmp -ffast-math`)
- Python 3.13.18, numpy 2.5.3, scipy 1.18.1, Pillow 12.3.0, OpenCV (only for the preview sheet)
- ffmpeg 6.1.1 with libx264 and the built-in AAC encoder
- Linux x86-64, 2 cores, no GPU
