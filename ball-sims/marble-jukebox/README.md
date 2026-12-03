# marble-jukebox (music machine)

One command for a Marble Pop music-machine Short: the Marble Jukebox, an arched wooden jukebox that runs on marbles. A red coin marble drops in and the machine lights up. Then every note of the song is a marble from the jar on top: it falls through a clear tube into a brass record hub, shoots down the glowing ray of its note, drops through a funnel, strikes its glockenspiel bar on the beat, bounces into the trough and rides the clear lift tube back up to the jar. It's the first of the music machines that keep Marble Pop's music videos varied (GJ's references were gear and stomp machines). No words on screen: the machine, the lights and the bells tell it. It renders on the CPU with `../marble-raytrace-kit`, with no Blender and no GPU.

`bts.py` makes the behind-the-scenes Short from it, also with no words: the machine draws itself part by part as a glowing wireframe, turns into a clay model, takes on its colours, and then the coin drops and it plays. Marble Pop dropped behind-the-scenes Shorts after this one (1.3K views, see the repo's `CLAUDE.md`). It's kept for its pieces: the wireframe build-up from the part marks, the clay pass, and the fade into the finished render.

![preview](preview.png)

**Used in:** "This Jukebox Runs on Marbles 🎶" (Marble Pop, uploaded Dec 2 2026; Minuet in G, 29.4 s, 882 frames, 1080×1920, 30 fps, −13.0 LUFS, −1.9 dBFS peak). Verified on a 2-core cloud session, from a fresh clone of this branch:
- `python3 make_video.py --stills 120,400,800` path-traced the set and made the stills in 350 s (while another render shared the cores). The traced set, timeline, marble paths and marble lighting are byte-identical to the shipped render's, and the three stills are pixel-identical to the same frames from it.
- The mesh is byte-identical to the one the video was traced from (the part marks added since don't change it).
- `python3 make_video.py` with the set cached took 340 s for the 882 frames in two workers, the mux and the thumbnail (frame 594). Its decoded video and audio are identical to the uploaded file's (same MD5), and its thumbnail is the shipped one, pixel for pixel.
- The set is also a 3D model for games: `marble_jukebox` in `../../shared/3d-models`, built from this `scene.py` (see that README).

**Also used in:** "How We Built the Marble Jukebox 🔧" (`bts.py`, made Dec 2 2026; 19.4 s, 582 frames, 1080×1920, 30 fps, −13.0 LUFS). From a fresh clone on 2 cores, `python3 make_video.py` rebuilt the jukebox Short byte for byte in 9 min 44 s, and then `python3 bts.py` rebuilt the posted behind-the-scenes mp4 and its thumbnail byte for byte (same MD5) in 1 min 32 s. That run includes the levelling and the faded ending, which had been done by hand on the posted file.

## How it works
1. **The set** (`scene.py`): an arched cabinet on a plinth with a front trough, a rainbow neon arch (one tube per bar), nine rays fanning out from a brass record hub, a funnel at the end of each ray, nine glockenspiel bars tilted toward the camera on felt rails, a clear lift tube on the right, a return rail and the jar on a pedestal on top (the jar is `marble_jar` from `../../shared/3d-models`). Every bar, ray and neon tube has its own object id, so it can light up on its own. `M.mark()` splits the mesh into the parts that the 3D model uses.
2. **The score** (`timeline.py`): Minuet in G at ♩=116, its 16-bar melody on the bars F#4 to G5, a harmony note under the melody in bars 9–15 and a final chord. Each note becomes a marble whose whole trip is timed backwards from its strike: release, the drop into the hub, a short dwell, the ray (rolling at 5/7 g along the slope), the funnel, the strike, the bounce into the trough, a queue for the lift (0.17 s apart), the lift, the rail and the drop into the jar.
3. **Sound** (`music.py`): each strike rings a mallet bell (melody "lead", harmony "inner") panned by the bar's place, plus the coin's clink and power-up sparkle, a sparkle run on the last chord and soft clacks into the trough and the jar (`../marble-raytrace-kit/bells.py`, seeded).
4. **Frames** (`make_video.py`): the kit's compositor paints the marbles onto the traced set. Each strike flashes its bar, its ray and its neon tube (glow events), and the bars spill coloured light on the marbles passing over them.

## Files
| file | what |
|---|---|
| `scene.py` | **the set's settings** (bars and pitches, arch, hub, rays, trough, lift, jar, camera, studio colour) and its mesh, with part marks |
| `timeline.py` | **the song** (`minuet()`), the harmony and the marbles' paths → `build/<res>/timeline.json`, `marbles.npz` |
| `music.py` | the soundtrack from the strikes |
| `make_video.py` | the pipeline: set, timeline, marble lighting, sound, frames in two workers, mux at −13 LUFS, thumbnail; also `--stills`, `--thumb-frame`, `--no-thumb` |
| `draft_set.py` | the empty set at low resolution, to check a new set or studio colour in seconds |
| `bts.py` | the behind-the-scenes Short: wireframe build-up by part mark, clay pass, colour, then the finished Short's first 9 s; levelled to −13 LUFS and cut at 19.4 s with a short sound fade |
| `style.json` | the shipped values and the YouTube copy |
| `preview.png` | four moments of the shipped video |

## Reuse
```bash
./setup.sh ball-sims                                    # numpy, scipy, numba, Pillow, skia-python, ffmpeg checks
python3 draft_set.py 270 480 9 16 build/draft.png       # the empty set at 270x480, in seconds
python3 make_video.py --stills 120,400,800              # path-traces the set the first time, then stills
python3 make_video.py                                   # -> build/1080x1920/Marble_Jukebox_Minuet.mp4 + thumbnail.png
python3 bts.py                                          # after make_video.py -> build/bts/Marble_Jukebox_Behind_the_Scenes.mp4
```
Settings come from the environment: `HUE`, `SAT`, `BRIGHT` (the studio colour), `CAM_AZ`, `CAM_EL`, `CAM_DIST`, `WATERMARK` (default none), `WORKERS` (2), `CRF` (17), `SAMPLES` ("49,64": paths per pixel for the set's direct and ambient light) and `MARBLE_RES` (e.g. `540x960` for a draft).

**A new episode** (the plan wants a new song and a new studio colour each time): write the song in `timeline.py` like `minuet()` (notes as `("D5", 1)` with lengths in quarter notes, plus a chord per bar for the harmony) and pick a new `HUE`. The bars only play F#4, G4, A4, B4, C5, D5, E5, F#5 and G5 (G major), so pick songs that fit, or change `PITCHES` and `BAR_SRGB` in `scene.py`.

**Copy** (Marble Pop rules in the repo's `CLAUDE.md`): title `This Jukebox Runs on Marbles 🎶`; description `A red marble drops into the jukebox, and every note after that is a marble hitting a bar. Song: Minuet in G.` / `Which colour marble should go in next? Pick in the comments 🔴🟠🟡🟢🔵🟣` / `#marbles #marblemusic #satisfying #jukebox` / `Made by Marble Pop with our own 3D animation`. The thumbnail is a frame of the video with no text.

The behind-the-scenes Short went out as title `How We Built the Marble Jukebox 🔧`; description `From the first line to the first song: our marble jukebox, built piece by piece in 3D.` / `What should the jukebox play next? Tell us in the comments 🎶` / `#behindthescenes #3danimation #marbles` / `Made by Marble Pop with our own 3D animation`, with `build/bts/thumbnail.jpg` (the finished wireframe, no text).

## Gotchas
- **Marbles must never overlap.** Three fixes made that true for the Minuet: marbles are released inside the pedestal, out of sight, at least `MIN_GAP` (0.13 s) apart, and an early one waits longer in the hub; the hub is a big record (radius 6.2) so the marbles of a chord leave it on different rays; and the drop from the rail into the jar keeps the rail's speed (a projectile) so marbles don't stack up at its end. A new song with fast chords needs a look at stills of its busiest bars.
- **Notes outside the nine bars** aren't played: check that every note of a new song is in `PITCHES`.
- **The set is cached** by the scene file and mesh hash in `build/<res>/`; changing `HUE` or the mesh traces it again (about 5 min on 2 cores at the shipped samples).
- **The part marks** in `build_mesh()` split the set for the 3D model and for `bts.py`, which draws one mark after another (plinth, pillars, neon, rays, hub, bars, lift, jar). Keep them when you change the set.
- **`bts.py` needs the finished Short** in `build/<res>/` (or `BUILD_DIR`): its first frame is the coloured machine the clay fades into, and its first `RUN_S` seconds end the clip. It traces two more sets (the empty studio and the clay model) into `build/bts/`.

## What it can't do
- Nothing in the set moves: the bars, rays and neon flash, but the bars don't swing and the record doesn't turn (the set is traced once).
- One fixed camera.
- The marbles follow timed paths (animation, not physics), so a new song only works if its paths don't cross (see above).

## Dependencies (tested)
- Python 3.13.18, numpy 2.5.3, scipy 1.18.1, Pillow 13.0.0
- gcc with OpenMP (the kit compiles `meshtrace`), ffmpeg with libx264 and AAC
- `../marble-raytrace-kit` (tracer, compositor, bells, pipeline) and `../../shared/3d-models` (the jar)
- Linux x86-64, 2 cores
