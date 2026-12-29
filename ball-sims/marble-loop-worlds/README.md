# marble-loop-worlds

Five new worlds for the "Where does it loop?" Short, one command each: a glossy marble hops along a path, every landing plays the next note of a famous song and changes its tile, and the video loops seamlessly. It keeps what made `../marble-loop-path` work (one marble, a path you can see ahead, one note per landing, no visible loop point) and gives every video its own place, song, tile shape, marble and one big new idea. Made from GJ's request on Dec 29 2026 after the original got 65K views on Facebook and was #1 and #3 of 15 on Instagram and TikTok: "Create 5 variations of this".

![preview](preview.png)

| `EPISODE` | World | Song | The new idea |
|---|---|---|---|
| `lava` | over a lava sea | *In the Hall of the Mountain King* | the path spirals down one full turn per loop, so the marble goes down forever; the hot hexagons freeze when it lands |
| `clouds` | sunset over clouds | *Für Elise* | bright daylight, clear glass discs that fill with colour, 12 s |
| `aurora` | frozen lake under northern lights | *Canon in D* | two marbles; the running tune passes from one to the other halfway and their lanes cross |
| `synthwave` | retro sun and neon grid | *Can-Can* | no path ahead: each tile flies in just in time and drops away after; chrome marble |
| `ocean` | sunlit sea floor | *Turkish March* | the whole path is lit and the marble steals each bar's colour, 12 s |

**Used in:** the five Marble Pop Shorts above (Dec 29 2026, not yet posted when this was added). Checked with `check.py` on all five finished files: the step from the last frame to the first is within the range of its neighbouring frames, the marble and camera after one loop match the start exactly, the soundtrack has no step at the seam, and loudness is -13.0 to -13.1 LUFS. The note check finds 45 of 47 landings starting their own note in `synthwave`, 35 of 35 in `clouds`, 49 of 50 in `lava` and 38 of 38 in `ocean`; in `aurora` it separates only 60 of 72, because two marbles play overlapping notes at once. Full renders took 11 min (`clouds`), 13 min (`lava`), 15 min (`synthwave`), 22 min (`ocean`) and 26 min (`aurora`) on 2 cores, including painting the sky.

## Files
| file | what |
|---|---|
| `episodes.py` | the five worlds: song, path, tiles, palette, marble, camera, light, particles, tracer settings |
| `settings.py` | canvas, `EPISODE`, `RES`, `SPP`, `OUT` |
| `choreo.py` | timeline, paths (winding, spiral, crossing lanes), marble flight, camera, tile states, particles; writes the frame records. Run it alone to check that an episode loops |
| `loopworld.c` | the ray tracer: boxes, discs and hexagons at any angle, see-through glass, colour spreading or being sucked out, one or two marbles (glossy or chrome), floors (black ice, neon grid, sand with caustics), retro sun, stars, streaks, bubbles, bloom |
| `skies.py` | the five sky textures |
| `music.py` | the five looping soundtracks and their synthesized instruments |
| `make_video.py` | one command: sky, records, frames, soundtrack, mux |
| `stills.py` | chosen frames as PNG |
| `check.py` | checks a finished video: loop step, each landing's note, loudness, specs |
| `style.json` | looks, sounds, titles |

## Reuse
```bash
EPISODE=ocean python3 make_video.py                     # build/ocean/Marble_Where_Does_It_Loop_Color_Thief.mp4
EPISODE=ocean RES=540x960 SPP=1 SKYW=2048 python3 make_video.py   # draft in 1-3 min
EPISODE=ocean RES=540x960 SPP=4 python3 stills.py 0 62 200        # look first
EPISODE=ocean python3 check.py
```
- **New song:** a list of `(midi, units)` per landing, rests folded into the note before; `unit` is the seconds per unit, and the loop must be a whole number of frames. Give new pitches a colour in `palette` and write a `band_<episode>` in `music.py`.
- **New world:** copy an episode, paint a sky in `skies.py`, pick a floor (`FLOOR` 0 none, 1 ice, 2 grid, 3 sand) and a palette that contrasts with both the background and the marble.
- **New tile behaviour:** `anim` in `tile_record()`: `still`, `flyin`, `steal`. Make it depend only on the time since (or before) the landing and it will loop.

## Gotchas
- In `aurora`, a tile that would hide the other lane's marble fades to clear glass (`smooth_clearing`). Coloured see-through ice wasn't enough: pink behind cyan turns grey.
- Everything periodic needs whole cycles per loop. `choreo.py` checks the marble, the camera and the particle box.
- `helix()` only loops with exactly one full turn per loop, because the sky has to come back to the same place.
- In `aurora` both marbles need the same speed along the path (`hop` exponent 1.0), and at each crossing the marble with the quick notes must be the lower one, or they touch. `choreo.py` prints how close they get.
- A floor fades into `HAZE`, and the sky is painted the same colour at the horizon; change both together (they share the value).
- Sky textures are painted once per episode (1-3 min at 4096 wide) and repainted when their function changes.
- Mirrored tiles in the ice and the grid come from per-block lists with a margin; much rougher ripples would need a bigger margin.

## What it can't do
- One bounce of reflections, no refraction, no marble-on-marble contact.
- The sky doesn't move (the aurora is still), and nothing is motion-blurred.
- No words on screen (Marble Pop rule).

## Dependencies (tested)
- Python 3.13, numpy, scipy, Pillow (stills); gcc 13.3 with OpenMP; ffmpeg 6.1.1 with libx264 and AAC
- `../marble-raytrace-kit/bells.py`
