# marble-loop-path

One command for a "Where does it loop?" Short: a glossy gold marble hops along a winding path of glass tiles floating in space, every landing plays the next note of the song and lights its tile from the impact point outward, and the video loops seamlessly, so viewers can't tell where it starts. It's a ray-traced 3D remake of a 2D-looking format GJ sent (Dec 12 2026: "in this format, 3D instead of 2D, change a few colours"), rendered by a small C ray tracer with a moving camera, which the static-set `marble-raytrace-kit` can't do.

![preview](preview.png)

**Used in:** made for the Marble Pop Short "Can You Find Where It Loops? 🔁" (Dec 12 2026; by Dec 29 it had 65K views on Facebook and was #1 and #3 of 15 on Instagram and TikTok, and five follow-ups are in `../marble-loop-worlds`; 15.0 s, 450 frames, 1080×1920, 30 fps, *Korobeiniki*). Verified: the timeline's camera and marble at 15.0 s equal those at 0 s plus one path length, the last frame of the file steps into the first like any other frame (mean difference 7.6 against 7.4–8.4 for neighbouring frames), 36 of the 37 landings start their own note by a spectral check (the 37th repeats the note before it, which that check can't tell apart), the seam step of the soundtrack is no bigger than an ordinary sample step, and the finished file measures -13.1 LUFS. The full render took 12.7 min on 2 cores (9 samples).

## How it works
- **Song → path.** `SONG` is one `(midi, beats)` per landing; a rest is folded into the hop before it, so the phrase-end notes become the long, high jumps. Hop length and apex grow with the hop's duration, tile height follows the pitch (`PITCH_RISE`), and the sideways wander is a sum of sines with whole numbers of cycles per loop. Tile `k + N` is tile `k` moved one path length ahead, so the path never ends.
- **Camera.** It follows the marble's path smoothed with a gaussian wrapped around the loop (FFT on the drift-free path), so the smoothing is periodic too.
- **Tiles.** Unlit tiles are smoky glass with thin lavender edges. On a hit the tile dips and springs back, the colour spreads from the impact point with a bright front, and it flashes, then keeps a steady glow. Colours are by pitch: cool candy colours so the gold marble stands out on every one.
- **Render** (`loophop.c`). Boxes turned about z, bevelled normals, clear-coat reflections (one bounce), the marble's analytic soft shadow and contact shadow on the tiles, coloured light from lit tiles on the marble, a nebula sky texture (`sky.py`) plus procedural stars, fog into the sky, depth-tested motion streaks, bloom at quarter size, ACES. About 1.7 s a 1080×1920 frame at 9 samples on 2 cores.
- **Sound** (`music.py`). `../marble-raytrace-kit/bells.py`: a lead bell per landing, a spark an octave up on longer notes, a glassy tick, bass on beats 1 and 3, soft chord bells on 2 and 4. Each sound is made once and placed in three copies of the loop, and the third copy is kept, so reverb tails wrap round exactly. Loudness is a static gain to -13 LUFS (dynamic normalising would break the loop).

## Files
| file | what |
|---|---|
| `settings.py` | every setting: song, chords, path, light-up, colours, camera, streaks (`RES`, `SPP`, `OUT` env overrides) |
| `choreo.py` | timeline, path, marble flight, periodic camera, tile states, streak field; writes the per-frame records |
| `loophop.c` | the ray tracer: reads the records, writes RGB24 frames to stdout |
| `sky.py` | nebula sky texture (equirectangular, linear float) |
| `music.py` | the looping soundtrack |
| `make_video.py` | one command: sky, records, frames, soundtrack, mux |
| `stills.py` | render chosen frames to PNG (`python3 stills.py 0 31 270`) |
| `style.json` | the look, sound and encode values |

## Reuse
```bash
python3 make_video.py                       # build/Marble_Where_Does_It_Loop_Korobeiniki.mp4, ~13 min on 2 cores
RES=540x960 SPP=1 python3 make_video.py      # draft in ~40 s
python3 stills.py 0 31 270                   # check frames first
```
- **New song:** replace `SONG` (one note per landing, rests folded into the note before), `CHORDS` (one per bar) and `BPM`. The loop must be a whole number of frames: beats × 60 / BPM × 30. Add any new pitches to `PITCH_COLORS` and to `music.VOICING` for new chords.
- **New look:** `MARBLE`, `UNLIT`, `EDGE`, `PITCH_COLORS`, and the sky colours at the top of `sky.py`.
- **Path shape:** `SWAY` (whole cycles per loop keep it seamless), `PITCH_RISE`, `HOP_*`, `SLAB`.
- Thumbnail: `SPP=16 python3 stills.py 55` made this Short's (the marble over a fresh magenta tile, blue below, the dark path ahead; no text).

**YouTube copy** (Marble Pop rules in the repo's `CLAUDE.md`): title `Can You Find Where It Loops? 🔁`; description `A golden marble hops across glowing tiles in space, and every landing plays the next note of Korobeiniki (the Tetris song). Watch closely: where does it loop?` / `Pick your favorite tile color in the comments 🩷💜💙🩵💚` / `Made by Marble Pop with our own 3D animation` / `#marbles #satisfying #loop #marblemusic #tetris`.

## Gotchas
- Every periodic thing must have whole cycles per loop: the sway, the streak drift (`STREAK_DRIFT_LOOPS`) and the camera smoothing (done on the drift-free path). Anything else shows a jump at the loop point.
- Landings fall between frames, so the frame "at" a landing shows the marble a hair above the tile; the light-up starts on the next frame. That reads right at 30 fps.
- `MAX_SLABS` is 64 per frame; the tracer tests every tile for every ray (with a bounding-sphere reject), so render time grows with tiles in view.
- The tile glass is opaque (reflections only, no refraction).

## What it can't do
- One marble only, one bounce of reflections, no marble-on-marble anything.
- Tiles are boxes turned about z (no tilt, no rounded corners beyond the bevelled normals).
- No text on screen at all (Marble Pop rule); add any overlay after the tracer.

## Dependencies (tested)
- Python 3.13, numpy, scipy, Pillow (stills)
- gcc 13.3 with OpenMP (`-O3 -march=native -ffast-math -fopenmp`)
- ffmpeg 6.1.1 with libx264 and AAC
- `../marble-raytrace-kit/bells.py`
