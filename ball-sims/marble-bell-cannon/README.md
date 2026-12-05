# marble-bell-cannon (music machine)

One command for a Marble Pop music-machine Short: the Marble Bell Cannon, a brass cannon on a walnut drum that plays Carol of the Bells by firing marbles into eight rainbow handbells hanging from a wooden arch. Each marble is fired so that it flies up into the mouth of its bell exactly on its note: the bell catches it, rings, lights up in its colour and throws off a ring of light, and the cannon gives a soft puff for every shot. The Marble Pop jar sits on top of the arch. It's a music machine that varies `../marble-jukebox` and `../marble-pipe-organ` on purpose: marbles flying up in arcs instead of rolling or falling, real-sounding handbells (a fundamental and a strong twelfth) instead of a glockenspiel, Carol of the Bells layered up over a falling bass, and a wine-red studio. No words on screen. It renders on the CPU with `../marble-raytrace-kit`, with no Blender and no GPU.

![preview](preview.png)

**Used in:** "This Cannon Plays Carol of the Bells 🔔" (Marble Pop, made Dec 5 2026; 22.57 s, 677 frames, 1080×1920, 30 fps, −13.0 LUFS; 108 notes and marbles). Verified on a 2-core cloud session:
- `python3 make_video.py` path-traced the set, built the timeline, the marble lighting and the soundtrack, rendered the frames in two workers, muxed and made the thumbnail (frame 440) in 3 min 37 s (the set's trace took 2 min 15 s of that).
- `python3 timeline.py` reports 0 frames where two marbles touch (closest flight 2.08 radii apart): notes whose marbles would leave the muzzle less than 0.075 s apart are strummed a hair apart (24 of 108), and a flight that would touch an earlier one swings out of the bells' plane and back (1 of 108).
- The set is also a 3D model: `3d/bell-cannon.glb`, written by `../../shared/glb-export` (`python3 export_models.py bell-cannon`).

## How it works
1. **The set** (`scene.py`): a walnut stage, a round drum with a brass rim, a brass cannon on a carriage with two wheels, a wooden arch with a brass inner rim, eight handbells (lathe profiles, one colour each, a dark inside) on ropes and brass hooks along a circle inside the arch, lowest note on the left, and the Marble Pop jar (`marble_jar` from `../../shared/3d-models`) on a brass tray on top of the arch. Each bell has its own object id, so it lights up on its own.
2. **The song** (`timeline.py`): Carol of the Bells (Shchedryk by Mykola Leontovych, 1914; the melody is public domain) in G minor at ♩=160 in 3/4: its four-note bell motif (B♭ A B♭ G) alone, then with its echo a third above, then with a falling high line (G F E♭ D), then all three, and a final G minor chord; deep bass bells fall G F E♭ D under it.
3. **The marbles**: each note's marble is fired on a real ballistic arc (straight in x, gravity in y) that would peak inside its bell; the note is the moment the marble's centre passes just inside the bell's mouth, still rising fast, so two notes on the same bell can follow close behind each other. The marble then disappears inside the bell. 108 notes, 108 marbles.
4. **Sound** (`make_video.py`): a synthesized handbell per note (partials at 1, 2, 3, 4.17, 5.43 and 6.8 times the note, the twelfth strong, longer rings for lower bells), the bass bells, a soft shot for every launch and a sparkle on the last chord.
5. **Frames**: a bell glows in its colour when it catches its marble and throws off a ring of light; a ring of smoke puffs out of the muzzle on every shot.

## Files
| file | what |
|---|---|
| `scene.py` | **the set's settings** (pitches, bell colours and sizes, the arch, cannon, jar, camera, studio colour) and its mesh, with part marks |
| `timeline.py` | **the song** (`carol_of_the_bells()`), the strumming and the marbles' arcs → `build/<res>/timeline.json`, `marbles.npz` |
| `make_video.py` | handbell synth and sound, glows, rings and puffs, frames in two workers, mux at −13 LUFS, thumbnail; also `--stills`, `--thumb-frame`, `--no-thumb`, `--remux` |
| `draft_set.py` | the empty set at low resolution |
| `style.json` | the shipped values and the YouTube copy |
| `preview.png` | four moments of the video |
| `3d/bell-cannon.glb` | the set as a 3D model |

## Reuse
```bash
./setup.sh ball-sims
python3 timeline.py                                     # the shots: strummed notes, most marbles in the air, a touch check
python3 draft_set.py 270 480 9 16 build/draft.png       # the empty set at 270x480, in seconds
MARBLE_RES=540x960 SAMPLES=16,25 python3 make_video.py --stills 150,330,520,640   # half-size stills, under a minute
python3 make_video.py                                   # -> build/1080x1920/Marble_Bell_Cannon.mp4 + thumbnail.png
```
Settings from the environment: `HUE` (80), `SAT`, `BRIGHT` (the studio colour), `CAM_TX`, `CAM_TY`, `CAM_AZ`, `CAM_EL`, `CAM_DIST`, `CAM_SY`, `WORKERS` (2), `CRF` (17), `SAMPLES` ("36,49") and `MARBLE_RES`.

**A new song:** write it like `carol_of_the_bells()` with every note in `PITCHES` (G minor, G4 to G5), or change `PITCHES` and `BELL_SRGB`; bell sizes follow their place on the arch. Fast runs on bells far apart are fine; many notes on the same bell within 0.1 s are not (the marbles would queue in the air).

**Copy** (Marble Pop rules in the repo's `CLAUDE.md`): title `This Cannon Plays Carol of the Bells 🔔`; description `Every note is a marble fired into a bell. Song: Carol of the Bells.` / `Which bell is your favorite? Pick in the comments 🔴🟠🟡🟢🔵🟣` / `#marbles #marblemusic #satisfying #carolofthebells` / `Made by Marble Pop with our own 3D animation`. The thumbnail is the frame in the last third with the most marbles in the air (`pick_thumb_frame()`; frame 440 here), with no text.

## Gotchas
- **The camera is a little above the bells:** that's what hides a caught marble behind the bell's walls. From below, you'd see marbles vanish in the mouths.
- **Strumming moves notes later** by up to a few hundredths of a second; `python3 timeline.py` says how many.
- **The set is cached** by the scene file and mesh hash in `build/<res>/`; changing `HUE` or the mesh traces it again (about 2¼ min on 2 cores at the shipped samples).

## What it can't do
- Nothing in the set moves: the bells don't swing (they glow), the cannon doesn't recoil (it puffs).
- The marbles never come back: they're caught by the bells and the cannon is fed from below, out of sight.
- One fixed camera.

## Dependencies (tested)
- Python 3.13.18, numpy 2.5.3, scipy 1.18.1, Pillow 13.0.0
- gcc with OpenMP (the kit compiles `meshtrace`), ffmpeg with libx264 and AAC
- `../marble-raytrace-kit` (tracer, compositor, bells, pipeline, `meshkit.py`) and `../../shared/3d-models` (the jar)
- Linux x86-64, 2 cores
