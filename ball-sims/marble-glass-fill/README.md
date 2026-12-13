# marble-glass-fill (game template)

One command for a "how many marbles fit in a glass?" Short: a row of six clear glasses on a lilac studio floor, and each one is filled by a pour of smaller marbles than the last: 8, then 60, 500, 2,500, 6,000 and 12,000. As each glass fills, a chime plays and the camera slides right to the next empty glass; the video ends on an empty seventh glass. The pours are real soft-sphere physics (`sim.c`), and the frames come from a C ray tracer (`render.c`). It needs no Blender and no GPU, and puts no words on screen.

![preview](preview.png)

**Used in:** made for Marble Pop on Dec 13 2026 from a screen recording GJ sent of a viral Short ("6th do this style"). In that video, blue glasses fill with 7, 106, 770, 4,120 and 11,500 marbles under a big counter. GJ's standing rule is to always change some variable from the thing you copy, so this one has six glasses with other counts, a lilac studio instead of blue and ten marble colours instead of six. Marble Pop's no-words rule also takes the counter off (`../../CLAUDE.md`).

Verified on a 2-core cloud session (while other renders shared the cores):
- All six pours run to the end: every marble is poured, and the highest one stops just under the rim (2.59–2.62 against a rim of 2.70). The 12,000-marble pour takes about 4 min of CPU, and all six together about 10 min.
- Stills of every glass were checked at full size (`make_video.py stills ...`) before the full render: each pour, the slides between glasses and the empty glass at the end.
- The full render took about 70 min for 1,014 frames (33.8 s) in two workers, about 3 s a frame while other renders shared the cores at first; the mp4 measures −13.8 LUFS, and ten frames across it were looked at.

## Files
| file | what |
|---|---|
| `make_video.py` | **every setting** (counts, pour times, glass, studio, light, camera, timing) and the whole run: sims (cached per glass), timing plan, render in 60-frame chunks (resumes), sound, mux at −14 LUFS, thumbnail; also `sim`, `stills T…`, `preview` |
| `sim.c` | one glass's pour: soft spheres (spring, damper, Coulomb-limited tangential damping) in a cylinder, spawned in a falling stream that waits while its spawn point is taken; writes every frame and every impact |
| `render.c` | the ray tracer: marbles in a uniform grid per glass (swept by their motion blur), glass as clear Fresnel sheets with studio softbox reflections, analytic soft floor shadows from each glass's filled column, short-range occlusion and soft shadows between marbles, adaptive anti-aliasing, motion blur where marbles fall |
| `audio.py` | a clack per impact (pitched by marble size), glass clinks, a pour rush, a chime per full glass (climbing), whooshes for the slides, a quiet music-box arpeggio |

## Reuse
```bash
python3 make_video.py                 # everything -> build/out/Marble_Glass_Fill.mp4 + build/out/thumbnail.png
python3 make_video.py sim             # only the pours (cached per glass in build/sims/)
python3 make_video.py stills 6.6 30   # full-size stills at these video times -> build/stills/
python3 make_video.py preview         # the whole video at a third of the size, no sound
```
A new episode changes `COUNTS` (and `POUR_S`, the seconds each pour is spread over), `STUDIO`, `COLOURS` or the glass size in the settings block. The marble radius is solved from the count so that a full glass reaches `FILL_TOP`. Big marbles in a narrow glass pack loosely, so they get their own `PACKING`: tune it until `sim` reports the highest marble just under the rim (`HG`).

## Gotchas
- **Sims are cached by a key of their settings** (count, radius, stream, pour time, spawn height, gravity, settle), not by `sim.c`'s code. Delete `build/sims/` after changing `sim.c`.
- **A dense pour can't spawn faster than its stream has room for.** A spawn waits while a falling marble is in its spot, so 12,000 marbles take about 4.8 s even with `POUR_S` at 4.6. The plan uses the sim's real length.
- **Contact stiffness** is set per glass from the weight of a full column and from the landing speed (at most 15 % of a radius of overlap, capped at ω = 1000 so the 12,000 pour stays affordable). Below that cap, big marbles visibly sink into each other on impact.
- **Big marbles fill many pixels**, so they get more shadow and occlusion rays (`nsm` in `render.c`); with one ray they look grainy.
- **The glass doesn't bend light.** It's drawn as clear sheets that reflect the studio, which reads as glass in motion but isn't refraction.
- Floor shadows come from each glass's filled column as a solid cylinder, not from single marbles, which can't be seen through the glass anyway.
- Don't commit `build/` (sims, segments, the mp4).

## What it can't do
- Glasses are plain cylinders, all the same size. Marbles are glossy plastic, one size per glass.
- The camera only slides along the row; it has no other moves.
- There's no counter. Marble Pop shows no words, so the count is only in the YouTube copy.

## Dependencies (tested)
- gcc 13.3.0 with OpenMP, Python 3.13 with numpy, scipy, Pillow
- ffmpeg 6.1.1 with libx264
- `../marble-raytrace-kit/bells.py` for the bells and reverb
- Linux x86-64, 2 cores
