# marble-pipe-organ (music machine)

One command for a Marble Pop music-machine Short: the Marble Pipe Organ, eight rainbow organ pipes on a walnut wind chest that play Auld Lang Syne by blowing marbles. On every note a marble pops out of the top of its pipe with a puff of air while the pipe lights up in its colour and sounds; the marble flies over in an arc and drops into the Marble Pop jar on a brass stand behind the pipes, which fills up as the song plays (56 notes, 56 marbles). It's the second music machine after `../marble-jukebox` and varies it on purpose: a different machine (pipes that throw marbles instead of marbles that strike bars), a different sound (a synthesized pipe organ instead of bells), a song with a jar that fills, and a golden studio. No words on screen. It renders on the CPU with `../marble-raytrace-kit`, with no Blender and no GPU.

![preview](preview.png)

**Used in:** "This Organ Plays With Marbles 🎶" (Marble Pop, made Dec 5 2026; 35.47 s, 1,064 frames, 1080×1920, 30 fps, −13.0 LUFS; 56 notes and marbles). Verified on a 2-core cloud session:
- `python3 make_video.py` path-traced the set, built the timeline, the marble lighting and the soundtrack, rendered the frames in two workers, muxed and made the thumbnail (frame 534) in 10 min 35 s, while other work shared the cores (the set's trace took 1 min 45 s of that).
- `python3 timeline.py` reports 0 frames where two marbles touch (closest flight 2.02 radii apart): each throw takes the lowest arc at which it never touches an earlier one.
- The organ is also a 3D model: `3d/pipe-organ.glb`, written by `../../shared/glb-export` (`python3 export_models.py pipe-organ`).

## How it works
1. **The set** (`scene.py`): a plinth, a walnut console with eight panels, the wind chest with brass rails, eight pipes (a cone toe, a round body in the pipe's colour, a dark mouth with a brass lip on the front, a brass band, an open top with a dark inside) from 25 units long (C4) down to 12.3 (F5), and an open glass jar on a brass column and tray behind them. Each pipe and each mouth has its own object id, so it lights up on its own.
2. **The song** (`timeline.py`): Auld Lang Syne (a traditional Scottish air, public domain), verse and chorus in F major at ♩=126, with its chords. It uses only C4, D4, F4, G4, A4, C5, D5 and F5, one pipe each.
3. **The marbles**: each note's marble leaves its pipe on the note, rises straight for 0.1 s, then drifts over the jar while it's above the rim and drops straight down onto the pile. The pile is built ahead of time (each marble settles on the ones before it, on the far side of the jar from the last one), so marbles land in the order they were played and the jar fills from the bottom; 56 marbles fill it to about two thirds. A throw that would touch an earlier one arcs higher (`LAYER_DY`).
4. **Sound** (`make_video.py`): additive organ tones with two slightly detuned ranks: a principal stop for the melody (with a breathy chiff), a soft flute an octave up, flute chords and a 16-foot pedal bass; a puff of air for every marble blown out, a clink as it lands in the jar, a long final chord and a sparkle when the last marble lands (`../marble-raytrace-kit/bells.py` mixes and masters at −13 LUFS).
5. **Frames**: the pipe and its mouth glow while it sounds, a ring of air puffs out of the pipe's top, and the pipes sweep at the end.

## Files
| file | what |
|---|---|
| `scene.py` | **the set's settings** (pitches, pipe colours and sizes, wind chest, jar, camera, studio colour) and its mesh, with part marks |
| `timeline.py` | **the song** (`auld_lang_syne()`), the jar's pile and the marbles' paths → `build/<res>/timeline.json`, `marbles.npz` |
| `make_video.py` | organ synth and sound, glows, air puffs, frames in two workers, mux at −13 LUFS, thumbnail; also `--stills`, `--thumb-frame`, `--no-thumb`, `--remux` |
| `draft_set.py` | the empty set at low resolution |
| `style.json` | the shipped values and the YouTube copy |
| `preview.png` | four moments of the video |
| `3d/pipe-organ.glb` | the organ as a 3D model |

## Reuse
```bash
./setup.sh ball-sims
python3 timeline.py                                     # the marbles' flights: a check that none touch, the pile's height
python3 draft_set.py 270 480 9 16 build/draft.png       # the empty set at 270x480, in seconds
MARBLE_RES=540x960 SAMPLES=16,25 python3 make_video.py --stills 200,600,950   # half-size stills, under a minute
python3 make_video.py                                   # -> build/1080x1920/Marble_Pipe_Organ.mp4 + thumbnail.png
```
Settings from the environment: `HUE` (160), `SAT`, `BRIGHT` (the studio colour), `CAM_TY`, `CAM_AZ`, `CAM_EL`, `CAM_DIST`, `CAM_SY`, `WORKERS` (2), `CRF` (17), `SAMPLES` ("36,49") and `MARBLE_RES`.

**A new song:** write it like `auld_lang_syne()` (notes as `(beat, midi, beats)` and chords as `(beat, name, beats)`) with every note in `PITCHES`, or change `PITCHES` (and `PIPE_SRGB`); the pipe lengths follow the pitches. Add any new chord to `CHORDS` and `ROOTS` in `make_video.py`. A song with more notes fills the jar higher (about 85 marbles fill it).

**Copy** (Marble Pop rules in the repo's `CLAUDE.md`): title `This Organ Plays With Marbles 🎶`; description `Every note blows a marble out of its pipe and into the jar. Song: Auld Lang Syne.` / `Which pipe is your favorite? Pick in the comments 🔴🟠🟡🟢🩵🔵🟣` / `#marbles #marblemusic #satisfying #organ` / `Made by Marble Pop with our own 3D animation`. The thumbnail is a frame late in the song with marbles in the air and the jar half full, with no text.

## Gotchas
- **The jar's floor is above the middle pipes' tops** and behind them; a longer middle pipe would poke into it.
- **Marbles never hop on the pile:** a hop would push into the marble that lands on it next.
- **Notes outside `PITCHES`** have no pipe: `timeline.py` stops with a `ValueError`.
- **The set is cached** by the scene file and mesh hash in `build/<res>/`; changing `HUE` or the mesh traces it again.

## What it can't do
- Nothing in the set moves: the pipes and mouths glow, the air puffs are drawn on top.
- The marbles follow timed paths (animation, not physics); the pile is planned, not simulated.
- One fixed camera.

## Dependencies (tested)
- Python 3.13.18, numpy 2.5.3, scipy 1.18.1, Pillow 13.0.0
- gcc with OpenMP (the kit compiles `meshtrace`), ffmpeg with libx264 and AAC
- `../marble-raytrace-kit` (tracer, compositor, bells, pipeline, `meshkit.py`)
- Linux x86-64, 2 cores
