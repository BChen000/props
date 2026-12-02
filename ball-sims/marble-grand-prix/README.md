# marble-grand-prix

The complete code behind Marble Pop's 1K-subscriber special "Marble F1 Grand Prix: A Finish Nobody Saw Coming" (Dec 2026; 7:39, 1920×1080, 30 fps): 16 patterned marbles race 16 F1-style laps of a path-traced track on the rug of the Marble Pop girl's bedroom, with a scripted-by-physics twist on the last hill.
- **The race is real physics** (`sim.py`, numba): rolling with spin, marble-on-marble and wall collisions, banking, a lift tube back to the top. `final_race.py` picks the race (seed 483) and the twist: on the final lap the leader, Golden Nugget, clips the Last Chance kerb, stalls 4 units short of the line on Summit Hill and rolls back; Ocean Wave wins, Bumblebee knocks Golden Nugget over for 3rd, and the Pop marble rescues a stuck Bubblegum.
- **The look:** `gptrace.c` path-traces each of 28 fixed cameras once (G-buffers at 2880×1620), `textures.py` paints the floor, rug, trackside boards and poster into them, and `gpcomp.py` paints the marbles onto them frame by frame with spin blur, shadows and reflections. A virtual camera pans and zooms inside each canvas.
- **The edit** (`director.py`, `plan.py`) alternates close-ups and far-away views on purpose: telephoto cameras above the road looking back at the marbles, then the whole circuit small in the bedroom. It also forces the finale's shots, keeps a live leaderboard and mini-map at the edges, and puts every pre-race cut on the beat.
- **The music is original and synthesized** (`synth.py`, `score.py`): FM electric piano, supersaw pads, a drum kit made from noise and oscillators, convolution reverb and sidechain. The track starts on frame 0 and drops as Golden Nugget takes the lead. It changes key for the final lap, cuts on the kerb strike, tape-stops when Golden Nugget stalls, hits when Ocean Wave wins, goes dreamy for the replay and ends lofi on the end card. `audio2.py` adds the race sounds and sets −14 LUFS.
- **The end card** is GJ's own lofi "marble girl" stream art, cleaned and upscaled 4× (`tools/`), brought to life with a camera move, twinkling stars, lamp light with dust, and steam (`girlscene.py`). She is also on two trackside boards and the bedroom poster.

![preview](preview.png)

**Used in:** the Marble Pop 1K special (posted Dec 1 2026, https://youtu.be/TCpXmE_An5U), with `build/thumbnail_longform.jpg` as its thumbnail and the copy in `build/copy.txt`. Verified on a 2-core cloud session, running from this folder with the production G-buffers linked into `build/g` (re-tracing all 28 cameras from the clone was not repeated; in production they took 176–724 s each):
- `positions.py` (22 s) reproduces `build/race.npz` and `build/tour.npz` exactly (all 12 arrays each).
- `render_gbuf.py` writes byte-identical scene meshes (`build/set.bin`, `build/set_gate.bin`), compiles `gptrace`, and `cam_preview.py` renders low-res previews from it.
- `plan.py` (2.4 s) reproduces `build/plan.json` and `build/tower.npz` exactly.
- `render_video.py --still` at 8 moments (the opening, a team card, the lights, two race shots, the replay, the podium, the end card) matches the production frames pixel for pixel. A re-rendered part decodes to the same MD5 as the uploaded one.
- `score.py` (1.5 min) and `audio2.py` (15 s) reproduce `music.wav` and `soundtrack.wav` sample for sample (−14.0 LUFS).
- `finalize.py`, with the other parts linked from production, writes an mp4 whose video and audio streams have the same MD5 as the uploaded video.
- `thumbnail.py` writes both thumbnails byte-identical to the delivered ones.
- `tools/get_models.py` downloads and hash-checks the Real-ESRGAN models. `tools/girl_clean.py` and `tools/girl_upscale.py` (52 s) turn GJ's 628×344 screenshot back into `assets/girl/marble_girl_4x.png` pixel for pixel.

## Files
| file | what |
|---|---|
| `track.py` | the circuit: centre line from segments, banking, sections (tube, grid, launch, hairpin, esses, corkscrew, rainbow, bowl, chicane, underpass, lastchance, summit, pitlane), the finish on Summit Hill |
| `sim.py` | numba race physics: rolling with spin, collisions, walls, the lift tube, the scripted kerb kick, the pace marble |
| `final_race.py` | **the race settings**: laps, seed, kick, pace-marble release |
| `positions.py` | race + the pace marble's tour lap → per-frame positions, spin, events (`build/race.npz`, `build/tour.npz`) |
| `timing.py` | running order, gaps, laps, lead changes, overtakes, fastest laps |
| `analyze.py`, `twist.py`, `search.py`, `twist_search.py`, `race_report.py` | the seed and twist searches that found this race, and a lap-by-lap report |
| `marbles.py` | the 16 team marbles (+ the Pop marble): names, codes, patterns, icons |
| `set_mesh.py`, `scene.py` | the set as triangles (track, gantry, finish arch, supports, lift tube, boards, bedroom, jar) and **every camera** (`CLOSE_CAMS`, `FAR_CAMS`) |
| `gptrace.c`, `render_gbuf.py` | the path tracer and the per-camera G-buffer render (`SAMPLES=4,4`) |
| `textures.py`, `post_loop.py`, `envtab.py` | denoise + painted textures (boards 2 and 4 and the poster carry the girl), coverage tables, the marble lighting table |
| `gpcomp.py`, `frames.py` | marble painting on the G-buffer, the virtual-camera crop |
| `director.py` | camera coverage, `plan_rhythm` (the close/far pattern), the virtual camera |
| `plan.py` | **the timeline**: segments in whole bars of the music, tour, teams, grid, lights, race (forced finale shots), replay, podium, end card |
| `overlay.py` | leaderboard tower, mini-map, start lights (and unused banner/toast helpers) |
| `render_video.py` | one H.264 part per shot or 4-s chunk; team cards, podium with the classification on the left, the end card |
| `girlscene.py` | the marble girl end card (and an intro path that GJ rejected) |
| `synth.py`, `score.py` | the synth engine and the whole score, routed to ~10 buses |
| `audio2.py` | race sounds from the simulation, mix, −14 LUFS |
| `finalize.py` | joins the parts, muxes, writes `build/copy.txt` (title, description, chapters) |
| `thumbnail.py`, `thumb2.py` | both thumbnails, and a sheet of candidate frames |
| `cam_preview.py` | 640×360 one-sample previews of candidate cameras |
| `tools/` | `get_models.py`, `girl_clean.py`, `girl_upscale.py`: the end-card art from a screenshot |
| `assets/girl/marble_girl_4x.png` | GJ's lofi stream art, timestamp removed, Real-ESRGAN ×4 (2512×1376) |
| `make_video.sh` | every step in order |

## Reuse
```bash
./setup.sh ball-sims
cd ball-sims/marble-grand-prix
./make_video.sh                         # everything from scratch, ~4.5 h on 2 cores (path tracing ~3 h)
# or step by step
python3 positions.py                    # 22 s
python3 render_gbuf.py                  # 28 cameras, 3-9 min each; SAMPLES=1,1 for a fast draft
python3 envtab.py build/g/summit_side.txt
python3 post_loop.py --once
python3 plan.py
python3 render_video.py --still 2,40,150,452   # look at stills first
python3 render_video.py --workers 2     # ~45 min for the 3D shots
python3 score.py && python3 audio2.py
python3 finalize.py && python3 thumbnail.py
python3 cam_preview.py launch_head,wide_back   # try new camera positions before tracing them
```
**A new race on this track:** search seeds with `search.py`, then a twist with `twist_search.py`, and set `RS`, `SEED` and `KICK` in `final_race.py`. Then move the race-specific times:
- `T_FINAL_LAP` in `plan.py`. The music's bar length comes from it (160 bars from lights out).
- The forced finale shots and replay windows in `plan.py`.
- The event times in `score.py` (kerb strike, stall, win, rescue).
- `SIM_T` in `thumbnail.py`.

**A new end card:** clean the screenshot with `tools/girl_clean.py` (measure `PILL` again), upscale it with `tools/girl_upscale.py`, and point `GIRL_ART` at it.

## Gotchas
- **GJ's rules for this format:**
  - no small section tags or corner title pills
  - no captions and no AI host voice
  - never put words in the middle of the screen (no FINAL LAP, WINS or REPLAY banners)
  - the marble girl only on the end card (he rejected the still-image intro)
  - close-ups and far views should contrast
  - long-form copy wants an F1 or milestone title and a thumbnail with a short text hook: he called the no-text one "too shorts like"
- **Parts are named by segment index and frame range.** Any change that shifts a segment renames every later part and forces a full re-render. That's why `plan.py` keeps the removed intro's 3 lofi bars in its float timeline and subtracts 245 frames at the end: every segment keeps the exact frame lengths it was rendered with.
- **Pre-race segments are whole bars** (`BAR` = 1.8636 s, 160 bars from lights out to the final lap). Change their lengths in bars, or the cuts stop landing on the beat and lights out leaves the downbeat.
- **Memory:** 22 full-length stereo stems ran out of the 8 GB limit. `score.py` routes every instrument straight into ~10 buses with fixed gains (`ROUTE`, measured once), so new instruments need a `ROUTE` entry.
- **pedalboard's `Limiter` adds make-up gain to 0 dBFS**, so `score.py` and `audio2.py` use their own look-ahead limiter.
- **Close-up cameras see only 20–30 track units**, about a second of a marble. `plan_rhythm` lets a close-up follow any of the front-runners; `bowl_head`, `hairpin_head` and `rainbow_tail` still rarely qualify.
- **A virtual camera that starts on a small, fast marble whips** for its first frames. The opening uses a fixed push-in (`static_push`).
- **Race framing leans right** (`xbias`) so marbles stay clear of the leaderboard on the left.
- **The painted boards and poster are baked into the G-buffers** by `textures.py`, which deletes its float32 inputs. Changing a board's design means re-tracing that camera, or dividing out the old image (production did that once for the girl boards).

## What it can't do
- One track and one race. A new track means new `SEGS` in `track.py`, new cameras and about 3 h of path tracing.
- The marble girl is a still image with a camera move and light effects; she doesn't move. A rigged 3D version would be needed for reactions.
- No narration: the synthesized host and her booth were dropped at GJ's request.
- The score is written around this race's moments; a new race needs its event times moved (see Reuse) and its sections re-placed.
- CPU only: about 3 h to trace the cameras and 45 min to render the race on 2 cores.

## Dependencies (tested)
- Python 3.13.18, numpy 2.5.3, scipy 1.18.1, numba 0.68.1, opencv-python 5.0.0, Pillow 13.0.0, pycairo 1.29.2 (cairo 1.18.0), soundfile 0.14.0, pedalboard 0.9.26, pyloudnorm 0.2.0
- ncnn 1.0.20261020 (only for `tools/girl_upscale.py`), with the Real-ESRGAN x4plus model from `tools/get_models.py` (BSD-3-Clause, xinntao/Real-ESRGAN v0.2.5.0)
- gcc 13.3 with OpenMP (compiles `gptrace.c`), ffmpeg 6.1.1 with libx264 and the built-in AAC encoder
- Montserrat from `../marble-raytrace-kit/get_fonts.py` (run by `./setup.sh ball-sims`)
- Linux x86-64, 2 cores, 8 GB
