# marble-musical-chairs (game template)

One command for a Marble Musical Chairs Short: six marbles circle a felt ring on a round wooden table while Turkish March plays on bells, and when the music cuts they dash for the glowing cups in the middle. The marble left without a cup bounces off a taken one and rolls out through a gap in the rim, down a ramp to the bench, a cup goes dark, and the rest climb out for the next round. After five rounds the last marble seated gets the crown. There are no words on screen: the cups, the music stopping, falling notes and the bench tell it. It renders on the CPU with `../marble-raytrace-kit`, with no Blender and no GPU.

![preview](preview.png)

**Used in:** "Marble Musical Chairs 🎶 Who Gets the Last Seat?" (Marble Pop experiment, Dec 2 2026; 37.7 s, 1,131 frames, 1080×1920, 30 fps, −13.0 LUFS, −1.5 dBFS peak; out in order Blue, Purple, Green, Yellow, Orange, so Red wins). Verified on a 2-core cloud session, from a fresh clone of this branch:
- `python3 make_video.py --stills 124,700,1100` path-traced the set, built the timeline, the marble lighting and the soundtrack, and made the stills in 324 s (while another render shared the cores). The traced set, timeline, marble paths, marble lighting and soundtrack are byte-identical to the shipped render's. The stills are pixel-identical to the same frames from it, and frame 124 is the shipped thumbnail, pixel for pixel.
- The mesh is byte-identical to the one the video was traced from (the part marks added since don't change it).
- `python3 make_video.py` with the set cached took 143 s for the 1,131 frames in two workers, the mux and the thumbnail (while another render shared the cores). Its soundtrack and thumbnail are identical to the shipped ones. The shipped file was encoded as one part (`WORKERS=1`) and this run as two, so the lossy video differs only by encoding: 58.2 dB PSNR against it on average.
- The table is also a 3D model for games: `musical_chairs_table` in `../../shared/3d-models`, built from this `scene.py`.

## How it works
1. **The set** (`scene.py`): a round wooden table with a green felt ring, a rim that opens toward the camera (78°–102°), five cream cups in a ring round a brass music post with a dome, a felt ramp from the gap down to a felt bench, and the Marble Pop jar on a stand behind the table (`marble_jar` from `../../shared/3d-models`). Each cup and the dome has its own object id, so it lights up on its own.
2. **Rounds** (`timeline.py`): while the music plays (`PLAY_S`), the marbles circle the ring at even spacing. When it stops, the marbles are matched to the lit cups the cheapest way (summed angles, plus a little luck from `SEED`), and whoever is left over is out: the others dash for their cups, and the one left over goes for the nearest cup, finds it taken, bounces off it, runs round the ring to the gap and rolls down the ramp to its bench slot; bench slots fill from the ends inward so nobody crosses. `REMOVE` says which cup goes dark after each round. Paths are timed, not simulated, and each round restarts from the cups' angles so no path crosses the post.
3. **Sound and light** (`make_video.py`): Turkish March (public domain) on mallet bells, gated so it's heard only while the marbles circle; a falling sweep when it stops; a knock and a soft bell as each marble lands in a cup; a knock and three falling bell notes for the marble left out, and a thud when it reaches the bench; a low bell when a cup goes dark; a sparkle run and a chord for the winner. The cups glow while they're free and flash when taken, the dome pulses with the music, and the winner gets the crown (`../crown-icon`) and confetti.

## Files
| file | what |
|---|---|
| `scene.py` | **the set's settings** (table, ring, rim gap, cups, post, bench, jar, camera, studio colour) and its mesh, with part marks |
| `timeline.py` | **the rounds** (`TEAM`, `PLAY_S`, `REMOVE`, `SEED`, speeds) and the marbles' paths → `build/<res>/timeline.json`, `marbles.npz` |
| `make_video.py` | sound, glows, crown and confetti, frames in two workers, mux at −13 LUFS, thumbnail; also `--stills`, `--thumb-frame`, `--no-thumb` |
| `draft_set.py` | the empty set at low resolution |
| `style.json` | the shipped values and the YouTube copy |
| `preview.png` | four moments of the shipped video |

## Reuse
```bash
./setup.sh ball-sims
python3 draft_set.py 270 480 9 16 build/draft.png       # the empty set at 270x480, in seconds
python3 make_video.py --stills 124,700,1100             # path-traces the set the first time
python3 make_video.py                                   # -> build/1080x1920/Marble_Musical_Chairs.mp4 + thumbnail.png
```
Settings from the environment: `HUE`, `SAT`, `BRIGHT`, `CAM_AZ`, `CAM_EL`, `CAM_DIST`, `WORKERS` (2), `CRF` (17), `SAMPLES` ("49,64") and `MARBLE_RES`.

**A new episode:** change `SEED` (the luck in who gets a seat, so the order marbles go out), the music times (`PLAY_S`), which cups go dark (`REMOVE`) and the studio colour (`HUE`), then look at stills of each round's dash before rendering.

**Copy** (Marble Pop rules in the repo's `CLAUDE.md`): title `Marble Musical Chairs 🎶 Who Gets the Last Seat?`; description `When the music stops, every marble races for a cup. One gets left out each round.` / `Pick your marble in the comments 🔴🔵🟢🟡🟣🟠` / `#marbles #musicalchairs #satisfying #pickyourcolor` / `Made by Marble Pop with our own 3D animation`. The thumbnail (frame 124) is all six marbles on the ring round five glowing cups, with no text.

## Gotchas
- **Look for teleports.** `Path.at()` walks a marble's segments from the last one back, because hold segments overlap. Walking them forward made marbles jump.
- **The reset between rounds** is 0.8 s; shorter left a gap where marbles stood still.
- **The marble that's out** runs round the ring to the gap, then dashes out. A straight line to the gap cut through cups.
- **Same music, same day:** Red Light, Green Light (`../marble-red-light-green-light`) also uses the music stopping as its cue. Don't post the two back to back.
- **The part marks** in `build_mesh()` are only for the 3D model; keep them when you change the set.

## What it can't do
- Five cups and six marbles are built into the layout (`N_CUPS`, `TEAM`); more marbles need a bigger ring and a new camera.
- Nothing in the set moves (the cups and dome only glow), and the camera is fixed.
- No physics: the bounce off a taken cup is a timed path.

## Dependencies (tested)
- Python 3.13.18, numpy 2.5.3, scipy 1.18.1, Pillow 13.0.0, skia-python 144.1 (the crown)
- gcc with OpenMP (the kit compiles `meshtrace`), ffmpeg with libx264 and AAC
- `../marble-raytrace-kit`, `../marble-song-battle` (the Turkish March notes), `../crown-icon`, `../../shared/3d-models` (the jar)
- Linux x86-64, 2 cores
