# marble-music-box (music machine)

One command for a Marble Pop music-machine Short: the Marble Music Box, a music box whose song is written in marbles. A big pale drum with brass ridges between eight lanes turns on a walnut case; marbles roll out of a hopper under the Marble Pop jar, down eight lanes onto the top of the drum, ride round the front, and each one flicks its rainbow comb tooth (long teeth low, short teeth high) exactly on its note, then drops off into the case. The tooth lights up in its colour and throws off a ring of light. Because the drum turns at one speed, the marbles on it are the score scrolling past. No words on screen. It renders on the CPU with `../marble-raytrace-kit`, with no Blender and no GPU, and is built on the pipeline of `../marble-bell-cannon`.

![preview](preview.png)

It varies the other music machines on purpose: marbles riding a turning drum instead of flying (bell cannon), rolling down a ray (jukebox) or popping up (calliope, pipe organ); a plucked music-box comb sound; a running accompaniment, so a note sounds on every eighth; a deep teal studio.

**Used in:** "This Music Box Runs on Marbles 🎶" (Marble Pop, made Dec 10 2026, when GJ asked for "another type of marble machine video"). Verified on a 2-core cloud session, from this folder:
- `python3 timeline.py`: 98 notes (the verse of The First Noel and its accompaniment), 1,074 frames (35.80 s), at most 26 marbles in sight at once, 0 frames where two marbles touch.
- `python3 draft_set.py 270 480 9 16 build/draft.png` (5 s) for the set, then `MARBLE_RES=540x960 BUILD_DIR=build/draft SAMPLES=9,16 python3 make_video.py --stills 30,400,800,1000`; the stills were looked at.
- Full build, `python3 make_video.py`: 12.8 min on 2 cores (the set trace, the timeline, 2,205 marble-lighting positions, then two workers). 35.80 s, 1,074 frames, 1080×1920 at 30 fps, −13 LUFS; the thumbnail is frame 497. Four frames from the mp4 were looked at; no frame has any words.

## How it works
1. **The set** (`scene.py`): a walnut stage; a walnut case under the drum whose front wall hides the marbles that drop in; the drum (radius 5) along x with nine brass ridges between the lanes, brass end plates and an axle in two walnut posts; the comb, one tooth per lane, its tip just inside the passing marbles at `TH_PLUCK` and sloping down toward the camera to a brass root on a walnut riser (tooth length falls from 7.4 for C5 to 4.4 for C6); an eight-lane chute down from a hopper at the back; the Marble Pop jar (`marble_jar` from `../../shared/3d-models`) on the hopper. Each tooth has its own object id, so it lights up on its own.
2. **The song** (`timeline.py`): The First Noel (English traditional, first printed 1823; public domain), the verse in C in 3/4, one beat per eighth note at 190 bpm. On every eighth where the melody holds, the accompaniment plays a chord tone, never the pitch of the beat before or after, so marbles in one lane always have room. Soft bass under each bar.
3. **The marbles**: each note's marble starts inside the hopper, rolls down its lane at the drum's own speed (`V`), rides the drum from `TH_IN` to `TH_PLUCK` (the note) and on to `TH_OUT`, where it lets go on a real ballistic arc into the case. Notes before the video starts are planned at negative times, so frame 0 already shows a loaded drum and the first note sounds at 0.8 s.
4. **Sound** (`make_video.py`): a synthesized music-box tooth per note, an octave above the written melody (a bright fundamental, the cantilever's inharmonic 5.4× and 8.9× overtones and a pluck), accompaniment at 55 %, a soft sine bass, the drum's ratchet ticking every eighth, and a last chord with all eight teeth lit.
5. **Frames**: the compositor paints the marbles on the traced set (they hide behind the case and the hopper by depth); a tooth glows on its note and throws off a ring of light at its tip.

## Files
| file | what |
|---|---|
| `scene.py` | **the set's settings** (pitches, tooth colours and lengths, lanes, drum, angles, chute, jar, camera, studio colour) and its mesh, with part marks |
| `timeline.py` | **the song** (`first_noel()`), the accompaniment, the marbles' paths → `build/<res>/timeline.json`, `marbles.npz`; run it alone for the touch check |
| `make_video.py` | music-box synth and sound, glows and rings, frames in two workers, mux at −13 LUFS, thumbnail; also `--stills`, `--thumb-frame`, `--no-thumb`, `--remux` |
| `draft_set.py` | the empty set at low resolution |
| `style.json` | the shipped values and the YouTube copy |
| `preview.png` | four moments of the video |

## Reuse
```bash
./setup.sh ball-sims
python3 timeline.py                                     # notes, most marbles in sight, a touch check
python3 draft_set.py 270 480 9 16 build/draft.png       # the empty set, in seconds
MARBLE_RES=540x960 BUILD_DIR=build/draft SAMPLES=9,16 python3 make_video.py --stills 30,400,800,1000
python3 make_video.py                                   # -> build/1080x1920/Marble_Music_Box.mp4 + thumbnail.png
```
Settings from the environment: `HUE` (−35), `SAT`, `BRIGHT` (the studio), `CAM_TX`, `CAM_TY`, `CAM_AZ`, `CAM_EL`, `CAM_DIST`, `CAM_SY`, `WORKERS` (2), `CRF` (17), `SAMPLES` ("36,49") and `MARBLE_RES`.

**A new song:** write it like `first_noel()` with every note in `PITCHES` (C5 to C6, one lane each), or change `PITCHES` and `TINE_SRGB`. Two notes in one lane need at least 2.05 / `V` seconds between them (0.47 s at the shipped speed), so check with `python3 timeline.py`; raise `V` for faster repeats (the ride then gets shorter).

**Copy** (Marble Pop rules in the repo's `CLAUDE.md`): title `This Music Box Runs on Marbles 🎶`; description `Every note of The First Noel is a marble flicking a rainbow tooth 🎶` / `Which tooth is your favorite? Pick in the comments 🔴🟠🟡🟢🔵🟣` / `Made by Marble Pop with our own 3D animation` / `#marbles #marblemusic #musicbox #satisfying #christmas`. The thumbnail is the second-half frame with the most marbles on the drum and in the lanes (`pick_thumb_frame()`), with no text.

## Gotchas
- **The drum never visibly turns:** it's smooth and traced once; the marbles riding it show the motion. Painted marks on the drum would sit still and give it away.
- **The lanes hand over with a small kink:** the chute runs downhill and the drum's surface at `TH_IN` is still climbing to the top, so a marble changes direction there. Moving `TH_IN` nearer 0 softens it but shortens the visible score.
- **A marble passes a hair through its tooth's tip** at the note (the tip is 0.45 inside its surface): that's the flick, and the glow and ring cover it.
- The set is cached by scene file and mesh hash in `build/<res>/`.

## What it can't do
- Teeth don't bend; they glow and ring.
- The marbles don't come back to the jar: they drop into the case, and the hopper is fed out of sight.
- One fixed camera.

## Dependencies (tested)
- Python 3.13.18, numpy 2.5.3, scipy, Pillow 13.0.0
- gcc with OpenMP (the kit compiles `meshtrace`), ffmpeg with libx264 and AAC
- `../marble-raytrace-kit` (tracer, compositor, bells, pipeline, `meshkit.py`) and `../../shared/3d-models` (the jar)
- Linux x86-64, 2 cores
