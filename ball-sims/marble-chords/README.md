# marble-chords (explainer with no words)

One command for an explainer Short that shows how chords work with marbles and no words: three marbles on a walnut keyboard of 17 keys (C4 to E5), red on the root, yellow on the third and blue on the fifth. A key glows in a marble's colour while the marble stands on it, and the keys between the marbles glow softly in the upper marble's colour, so the steps can be counted: 4 then 3 for a major chord, 3 then 4 for a minor one. Major chords warm the frame's edges and minor ones cool them. It renders on the CPU with `../marble-raytrace-kit`, with no Blender and no GPU.

![preview](preview.png)

**Used in:** made for Marble Pop on Dec 6 2026, when GJ asked for "1 educational video as well like chords explained". The story, 28.3 s:
1. Red drops onto C.
2. Yellow drops onto C♯ and hops up a key at a time to E (4 steps); C and E ring together.
3. Blue drops onto F and hops to G (3 more steps): C E G, a major chord.
4. Yellow steps down to E♭ (3 then 4): C minor, cool light. Then back up to E.
5. The shape moves: F A C, G B D (I, IV, V) ...
6. ... and a little song in broken chords, each marble bouncing on its key in turn: C, G, A minor (3 + 4 again), F, then a last C E G with a jump and a sparkle.

Verified on a 2-core cloud session:
- `python3 timeline.py` reports 0 frames where two marbles touch.
- `python3 make_video.py --stills 78,168,237,360,606,765` path-traced the keyboard (about 3 min) and made the stills; they were looked at for the counting trails (4 + 3, then 3 + 4), the minor chord's cool edges and the moving shape. The key glow was turned down after the first stills washed the marbles out (`OCC` 0.32, `TRAIL` 0.20).
- `python3 make_video.py` with the keyboard cached rendered the 848 frames in two workers, muxed and made the thumbnail (frame 173, the first C major chord with the trails lit) in 4 min: 28.27 s, −13.1 LUFS; eight frames across it were looked at.

## Files
| file | what |
|---|---|
| `scene.py` | **the keyboard's settings** (key range and sizes, marble colours, the rail and the jar, camera, studio colour), `key_x()`, `rest()` and the mesh, with part marks |
| `timeline.py` | **the script** (`script()`: drops, hops, bounces, jumps and the chord moments) → `build/<res>/timeline.json`, `marbles.npz`; `python3 timeline.py` checks that no marbles touch |
| `make_video.py` | key glows and counting trails, warm/cool edges, the final sparkle, bells and organ pads, frames in two workers, mux at −13 LUFS, thumbnail; also `--stills`, `--thumb-frame`, `--no-thumb`, `--remux` |
| `draft_set.py` | the empty keyboard at low resolution |
| `style.json` | the shipped values and the YouTube copy |
| `preview.png` | four moments of the video |

## Reuse
```bash
./setup.sh ball-sims
python3 timeline.py                                    # the script's chord moments, and a check that no marbles touch
python3 draft_set.py 270 480 9 16 build/draft.png      # the empty keyboard at 270x480, in seconds
python3 make_video.py --stills 168,237                 # path-traces the keyboard the first time (about 3 min)
python3 make_video.py                                  # -> build/1080x1920/Marble_Chords.mp4 + thumbnail.png
```
Settings from the environment: `HUE` (40), `SAT`, `BRIGHT` (the studio colour), `CAM_TX`, `CAM_TZ`, `CAM_AZ`, `CAM_EL` (50), `CAM_DIST` (104), `CAM_SY`, `WORKERS` (2), `CRF` (17), `SAMPLES` ("36,49") and `MARBLE_RES`.

**Another lesson** on the same keyboard (intervals, a scale, seventh chords): write a new `script()` from the same four actions (`drop`, `hop`, `bounce`, `jump`) and chord moments, and add the chord's pad to `PADS` in `make_video.py`. The trails always count the keys from the red marble up to the yellow one, and from the yellow one up to the blue one.

## Gotchas
- **Glows light the marbles too**: a bright key glow turns the marble on it pastel, so the keys under marbles glow at `OCC` (0.32 of the colour) and the trails at `TRAIL` (0.20).
- **A row of marbles that move together** must move in the same direction at the same time (the shape shifts), or their arcs cross; `timeline.py` counts touching frames.
- **Black keys are higher and further back**: a marble on a black key stands on its middle, one on a white key on its front, so hops between them move in depth too.

## What it can't do
- Keys don't press down; they only glow.
- Three marbles (a triad); more voices need more marble colours and trail rules.
- One fixed camera.

## Dependencies (tested)
- Python 3.13, numpy 2.5, scipy 1.18, Pillow 12.3
- gcc with OpenMP (the kit compiles `meshtrace`), ffmpeg with libx264 and AAC
- `../marble-raytrace-kit` (tracer, compositor, bells, pipeline, `meshkit.py`), `../../shared/3d-models` (the jar)
- Linux x86-64, 2 cores
