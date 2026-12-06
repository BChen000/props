# marble-calliope (music machine)

One command for a Marble Pop music-machine Short: the Marble Calliope, a red-and-gold circus wagon with eight brass steam whistles on top, each holding its own marble in a little cup on its crown, and the Marble Pop jar on a stand behind them. On every note of the song a puff of steam pops that whistle's marble straight up and it drops back into its cup: long notes throw it high, quick ones just bounce it. The whistle lights up (its band in the marble's colour, its bell a warm tint) and steam billows from its mouth while it sounds. At the end a run climbs all eight whistles and the last chord throws every marble up at once. It's the third music machine, made to vary the first two on purpose: `../marble-jukebox` (marbles strike bars) and `../marble-pipe-organ` (pipes throw marbles into a jar); here the marbles never leave, they bounce on steam. No words on screen. It renders on the CPU with `../marble-raytrace-kit`, with no Blender and no GPU.

![preview](preview.png)

**Used in:** made for Marble Pop on Dec 6 2026, when GJ asked for "another type of marble organ". The song is *Daisy Bell* (Harry Dacre, 1892, public domain): the first half of the chorus twice in C, the second time ending home on C, at a quick waltz of 192 bpm, then the run and the finale; 48 notes, 35.7 s. Verified on a 2-core cloud session:
- `python3 timeline.py` checks that every pop is back in its cup before the whistle's next note (pops from 0.5 to 8.3 marble radii high).
- `python3 make_video.py --stills 28,300,640,980` path-traced the set (about 3 min) and made the stills; they were looked at for a high pop, the glow and steam, and the finale with all eight marbles in the air.
- `python3 make_video.py` with the set cached rendered the 1,072 frames in two workers, muxed and made the thumbnail (frame 975, the finale with all eight marbles in the air) in 8 min 30 s while another trace shared the cores: 35.73 s, −13.0 LUFS; eight frames across it were looked at. A first run crashed on a steam puff exactly at the end of its life (`(1 − u)` a hair below zero); the age is now clamped.

## Files
| file | what |
|---|---|
| `scene.py` | **the set's settings** (pitches, marble colours, whistle sizes, wagon, jar, camera, studio colour) and its mesh, with part marks |
| `timeline.py` | **the song** (`daisy_bell()`: notes, chords, the finale), the pops → `build/<res>/timeline.json`, `marbles.npz` |
| `make_video.py` | calliope synth (a bright, breathy whistle with a wobble), the oom-pah-pah waltz, steam hiss and cup clinks; glows; steam puffs; frames in two workers; mux at −13 LUFS; thumbnail (the finale); also `--stills`, `--thumb-frame`, `--no-thumb`, `--remux` |
| `draft_set.py` | the empty set at low resolution |
| `style.json` | the shipped values and the YouTube copy |
| `preview.png` | four moments of the video |

## Reuse
```bash
./setup.sh ball-sims
python3 timeline.py                                    # the pops: a check that each lands before the next note
python3 draft_set.py 270 480 9 16 build/draft.png      # the empty set at 270x480, in seconds
python3 make_video.py --stills 28,640,980              # path-traces the set the first time (about 3 min)
python3 make_video.py                                  # -> build/1080x1920/Marble_Calliope.mp4 + thumbnail.png
```
Settings from the environment: `HUE` (−30), `SAT`, `BRIGHT` (the studio colour), `CAM_TY`, `CAM_AZ`, `CAM_EL`, `CAM_DIST`, `CAM_SY`, `WORKERS` (2), `CRF` (17), `SAMPLES` ("36,49") and `MARBLE_RES`.

**A new song:** write it like `daisy_bell()` (notes as `(beat, midi, beats)`, chords as `(beat, name, beats)` and the finale's beat) with every note in `PITCHES` (G4 to G5, white keys), or change `PITCHES` (the whistle sizes follow their order). Add any new chord to `CHORDS` and `ROOTS` in `make_video.py`; the accompaniment is a waltz (bass on the bar, chord on beats 2 and 3), so a song in 4/4 needs that loop changed.

## Gotchas
- **A whistle has one marble.** A pop must land before that whistle plays again, so quick repeated notes give tiny bounces (`MIN_FLIGHT` 0.2 s); `timeline.py` stops if one can't fit.
- **Steam is drawn on top** (soft white puffs, blurred), not path-traced; it sits in front of the whistles.
- **Strong glows wash out the brass**: the bell glow is a warm tint (22% of the marble's colour plus a little orange), and the coloured band carries the colour.
- **The jar is decoration** here (it's the full Marble Pop jar from `../../shared/3d-models`, with its lid); the marbles never go into it.

## What it can't do
- Nothing in the set moves; the whistles only glow.
- The marbles follow timed paths (animation, not physics), straight up and down.
- One fixed camera.

## Dependencies (tested)
- Python 3.13, numpy 2.5, scipy 1.18, Pillow 12.3
- gcc with OpenMP (the kit compiles `meshtrace`), ffmpeg with libx264 and AAC
- `../marble-raytrace-kit` (tracer, compositor, bells, pipeline, `meshkit.py`), `../../shared/3d-models` (the jar)
- Linux x86-64, 2 cores
