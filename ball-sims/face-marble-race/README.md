# face-marble-race

One command for a "Which face wins the Jupiter marble race?" Short: five marbles, each wrapped in a face, race down a ribbon track through space. The race is real physics with a seeded photo finish, and the Short has a timer and progress bar, a live running-order column, jet-stream boosts with a ticker line, a finish arch, a podium card and a synthesized soundtrack. It renders on the CPU with numpy and skia-python, with no Blender and no GPU.
- **Built from the reference Short** "Who Wins the Jupiter Marble Race?" (65.9 s, 1080×1920, 30 fps). The layout, palette and shots were measured from its frames (`style.json`): a dark violet road with orange-red centre dashes, a cream wall along the left edge, a starfield with small moons, chase cameras with the wall running corner to corner, a white jet-stream glow, a cream arch at the line, and the podium card.
- **The faces are yours:** drop one image per racer into `faces/` (gitignored), named after the racer. With no `faces/` folder it draws five built-in cartoon faces with made-up names, so the repo never holds photos of real people.
- **The race** (`sim.py`): gravity down a long descending ribbon with hills, air drag, slipstream, each marble's own wandering form, random jet streams, marble-on-marble bumps, a lean toward the wall, and passing moves out into the open road. `sim.py --search` ranks seeds by how close the finish is and how many times the lead changes. The shipped seed 35 has 9 lead changes, and the winner beats second place by 0.05 s.
- **The picture:**
  - `scene.py` draws the ribbon, wall, dashes and arch as flat-shaded quads with skia, back to front along the track.
  - Each marble is ray-cast per pixel in numpy, with an exact anti-aliased silhouette, the face wrapped around the sphere and turning as it rolls, glassy specular and fresnel, and a soft shadow.
  - `camera.py` plans the cuts: grid, pack, lead and side cameras, then a finish camera that chases the leader in and stops short of the arch.
  - `hud.py` draws the timer pill, ticker, rank column, intro card (with a procedural banded planet) and podium card.

![preview](preview.png)

**Used in:** a demo Short made from the reference video for Marble Pop (Dec 2026; 64.7 s, 1,940 frames, 1080×1920, 30 fps), with the built-in cartoon faces. Verified in a 4-core cloud session, running from this folder:
- `python3 make_video.py` ran end to end (sim, render, sound, mux) in 2.5 min (151 s on 4 workers) and wrote `build/face_marble_race.mp4` (64.7 s, −14.8 LUFS by ffmpeg ebur128). Stills take 0.1–0.7 s a frame; a `RES=540x960` draft took 58 s from a clean copy; expect roughly double these times on a 2-core session.
- `sim.py --search 60` took about 40 s and ranked seed 35 first. Running `sim.py` twice wrote identical `build/race.npz` arrays.
- `audio.py` takes about 3 s.
- `get_fonts.py` downloads Chakra Petch and checks its hashes.
- `faces/` loading was tested with three non-square test images (cartoon faces, `1_Tester A.png` …): names came from the filenames, and the intro card, rank column and race all used them. Photos of real people were not tried.
- `MID_TEXT=1` was checked on stills (2, GO!, "Photo finish...").

## Files
| file | what |
|---|---|
| `settings.py` | **every knob** (env-overridable): resolution, title/planet, timeline lengths, seed, physics, palette, `MID_TEXT` |
| `faces.py` | loads `faces/` (name from the filename, optional `1_` order prefix) or draws the built-in cartoon faces; `python3 faces.py` writes a contact sheet |
| `track.py` | the ribbon: bends and hills from `TRACK_SEED`, rolled frames, the cross-section (road, side, curved wall, lip) |
| `sim.py` | race physics, seed search, rolling orientations → `build/race.npz` |
| `camera.py` | the shot list and camera rigs (`RIGS`, `CYCLE`) |
| `scene.py` | the 3D renderer: sky, ribbon, dashes, arch, marbles, shadows, jet-stream glow |
| `hud.py` | timer, ticker, rank column, mid-screen text, intro card, planet, podium card |
| `audio.py` | the synthesized music and effects, −14 LUFS |
| `make_video.py` | the timeline, stills, parallel render into H.264 parts, concat, mux |
| `get_fonts.py` | Chakra Petch (OFL), pinned and hash-checked |

## Reuse
```bash
./setup.sh ball-sims                       # from the repo root: packages + fonts (incl. Chakra Petch)
cd ball-sims/face-marble-race
python3 make_video.py --still 1,3.5,12,30,53.4,57   # look first (needs build/race.npz: run python3 sim.py once)
python3 make_video.py                      # the whole Short -> build/face_marble_race.mp4
RES=540x960 python3 make_video.py          # half-size draft
```
**New faces:** put `faces/1_Name One.jpg`, `faces/2_Name Two.png`, … (any count from 2 to 6 fits the cards), then run `python3 sim.py --search 60`, set `SEED` to a top seed and run `make_video.py`. The race depends on the number of racers, so always search again after changing it.

**New planet or wording:** `PLANET=Saturn`, or `TITLE`, `WIN_LINE` and `BOOST_LINE` in `settings.py`. **A new track:** `TRACK_SEED` (then search seeds again). **The reference's mid-screen words** (3-2-1, GO!, "Photo finish..."): `MID_TEXT=1`.

## Gotchas
- **Marble Pop's rule is no words in the middle of the screen**, so `MID_TEXT` is off by default. The countdown and GO then show in the timer pill instead. The reference Short had them mid-screen.
- **Faces of real people:** never commit them (`faces/` is gitignored), and only use faces you have the right to use.
- **Painter's order is by distance along the track, not by depth.** That keeps dashes on the road and marbles on top of it. It would break if the track came back around in front of itself, which this generator doesn't do (bends of 50–150 units, mostly alternating).
- **The race and the cuts change together:** `camera.py` builds its shots from the race (the finish camera starts 1.4 s before the winner). A new seed needs no hand edits, but look at stills around the finish.
- **`sim.py` and the faces must agree on the racer count.** `make_video.py` stops with a message if they don't.
- **Parts are re-rendered from scratch on each full run** (the parts folder is cleared, because a new race invalidates them).
- **Fonts:** if Chakra Petch is missing, `hud.py` stops and tells you to run `get_fonts.py`.

## What it can't do
- One kind of track (a single ribbon with a left wall). No loops, jumps, tubes or forks.
- Faces are wrapped on the sphere, not projected, so they pinch toward the poles like the reference's. There are no expressions or reactions.
- No narration or captions.
- Two to six racers fit the intro grid and rank column. More would need a new layout.

## Dependencies (tested)
- Python 3.13.18, numpy 2.5.3, scipy, opencv-python 5.0.0 (`cv2.remap`), skia-python 144.1 (needs `libegl1` on Debian/Ubuntu), Pillow, soundfile, pyloudnorm
- ffmpeg with libx264 and the built-in AAC encoder
- Chakra Petch from `get_fonts.py` (google/fonts @ 83c62e3, SIL OFL 1.1)
- Linux x86-64, 4 cores, 16 GB (it uses well under 2 GB)
