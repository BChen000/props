# face-marble-race

One command for a "Which face wins the Jupiter marble race?" Short: five marbles, each wrapped in a face, race down a ribbon track through space (`MARBLE_POP=1`: Marble Pop's Space Race). The race is real physics with a seeded photo finish, and the Short has a timer and progress bar, a live running-order column, jet-stream boosts with a ticker line, a finish arch, a podium card and a synthesized soundtrack, plus the thumbnails and the YouTube title and description. It renders on the CPU with numpy and skia-python, with no Blender and no GPU.
- **Built from the reference Short** "Who Wins the Jupiter Marble Race?" (65.9 s, 1080×1920, 30 fps). The layout, palette and shots were measured from its frames (`style.json`): a dark violet road with orange-red centre dashes, a cream wall along the left edge, a starfield with small moons, chase cameras with the wall running corner to corner, a white jet-stream glow, a cream arch at the line, and the podium card.
- **The faces are yours:** drop one image per racer into `faces/` (gitignored), named after the racer. With no `faces/` folder it draws five built-in cartoon faces with made-up names, so the repo never holds photos of real people.
- **The race** (`sim.py`): gravity down a long descending ribbon with hills, air drag, slipstream, each marble's own wandering form, random jet streams, marble-on-marble bumps, a lean toward the wall, and passing moves out into the open road. `sim.py --search` ranks seeds by how close the finish is and how many times the lead changes. The shipped seed 35: Otto Blaze leads early, the lead changes 8 times, and Ivy Quill's last jet stream (45.9 s) takes her from 3rd to the front; she beats Juno Hart by 0.05 s. `race_report.py` prints the whole race: running order every 5 s, every lead change, every jet stream, and the finish with gaps.
- **The picture:**
  - `scene.py` draws the ribbon, wall, dashes and arch as flat-shaded quads with skia, back to front along the track.
  - Each marble is ray-cast per pixel in numpy, with an exact anti-aliased silhouette, the face wrapped around the sphere and turning as it rolls, glassy specular and fresnel, and a soft shadow.
  - `camera.py` plans the cuts: grid, pack, lead and side cameras, then a finish camera that chases the leader in and stops short of the arch.
  - `hud.py` draws the timer pill, ticker, rank column, intro card (with a procedural banded planet) and podium card.
- **Marble Pop's Space Race** (`MARBLE_POP=1`, Dec 2026): the same race with six of `../marble-grand-prix`'s patterned team marbles instead of faces (`GP_TEAMS`: Pop Marble, Ocean Wave, Lime Fizz, Golden Nugget, Grape Soda and Blaze, rendered with that prop's `pattern_fast()` and metal shading), and no words on screen (`NO_WORDS`): no title, names, clock, ticker, running order, place numbers or times. The intro shows the marbles over the planet, the race tells itself, and the podium has a crown (`../crown-icon`) over the winner and the rest of the field in a row. The preset also shortens the intro (2.0 s), the track (finish at 1200) and the podium (4.5 s), uses race seed 30, and masters the mix to −13 LUFS with a two-pass ffmpeg loudnorm (`LOUDNESS`). Each value can still be set on its own.
- **The package around the video:** `thumbnail.py` makes a no-text thumbnail from the start grid (every face turned to the camera), a "WHO WINS?" version and a sheet of photo-finish frames; `youtube_copy.py` writes `build/copy.txt` with the title and a spoiler-free description in Marble Pop's style ("Pick your face in the comments" with a coloured circle per racer). `make_video.sh` runs every step in order.

![preview](preview.png)

**Used in:**
- "Which Marble Wins the Space Race? 🪐" (`MARBLE_POP=1`) on Marble Pop (Dec 2 2026; 50.8 s, 1,525 frames, 1080×1920, 30 fps; Blaze wins by 0.04 s; −13.0 LUFS). From a fresh clone of this branch, `MARBLE_POP=1 ./make_video.sh` ran every step (fonts, race, report, video, mastering, thumbnails, copy) in 3 min 39 s on 2 cores, and the mp4 and `build/thumbnail.jpg` are byte-identical to the posted ones (same MD5). Without `MARBLE_POP`, `sim.py` still writes the seed-35 race byte for byte.
- A demo Short made from the reference video for Marble Pop (Dec 2026; 64.7 s, 1,940 frames, 1080×1920, 30 fps), with the built-in cartoon faces. Verified in a 4-core cloud session, running from this folder:
- `./make_video.sh` ran every step from a clean copy of the repo in 157 s: fonts, race, report, video, thumbnails and copy. Its video stream decodes to the same MD5 as the earlier `make_video.py` render.
- `python3 make_video.py` ran end to end (sim, render, sound, mux) in 2.5 min (151 s on 4 workers) and wrote `build/face_marble_race.mp4` (64.7 s, −14.8 LUFS by ffmpeg ebur128). Stills take 0.1–0.7 s a frame; a `RES=540x960` draft took 58 s from a clean copy; expect roughly double these times on a 2-core session.
- `sim.py --search 60` took about 40 s and ranked seed 35 first. Running `sim.py` twice wrote identical `build/race.npz` arrays.
- `audio.py` takes about 3 s. `race_report.py`, `thumbnail.py` (about 10 s) and `youtube_copy.py` wrote their files; the thumbnails were checked by eye.
- `get_fonts.py` downloads Chakra Petch and checks its hashes.
- `faces/` loading was tested with three non-square test images (cartoon faces, `1_Tester A.png` …): names came from the filenames, and the intro card, rank column and race all used them. Photos of real people were not tried.
- `MID_TEXT=1` was checked on stills (2, GO!, "Photo finish...").

## Files
| file | what |
|---|---|
| `settings.py` | **every knob** (env-overridable): resolution, title/planet, timeline lengths, seed, physics, palette, `MID_TEXT`, and the `MARBLE_POP` preset (`GP_TEAMS`, `NO_WORDS`, `LOUDNESS`) |
| `faces.py` | loads `faces/` (name from the filename, optional `1_` order prefix) or draws the built-in cartoon faces, or with `MARBLE_POP` the Grand Prix team marbles; `python3 faces.py` writes a contact sheet |
| `track.py` | the ribbon: bends and hills from `TRACK_SEED`, rolled frames, the cross-section (road, side, curved wall, lip) |
| `sim.py` | race physics, seed search, rolling orientations → `build/race.npz` |
| `camera.py` | the shot list and camera rigs (`RIGS`, `CYCLE`) |
| `scene.py` | the 3D renderer: sky, ribbon, dashes, arch, marbles, shadows, jet-stream glow |
| `hud.py` | timer, ticker, rank column, mid-screen text, intro card, planet, podium card |
| `audio.py` | the synthesized music and effects, −14 LUFS |
| `make_video.py` | the timeline, stills, parallel render into H.264 parts, concat, mux, and the `LOUDNESS` master |
| `race_report.py` | the race as text: order every 5 s, lead changes, jet streams, finish gaps → `build/race_report.txt` |
| `thumbnail.py` | `build/thumbnail.jpg` (grid, no text), `build/thumbnail_text.jpg` ("WHO WINS?"), `build/thumb_candidates.jpg`; `THUMB_SHOT=finish` for the photo finish |
| `youtube_copy.py` | `build/copy.txt`: title, description, pick-your-face lines, hashtags (`TITLE_COPY`, `MADE_WITH`, `TAGS`) |
| `make_video.sh` | **every step in order**: fonts, race, report, video, thumbnails, copy |
| `get_fonts.py` | Chakra Petch (OFL), pinned and hash-checked |

## Reuse
```bash
./setup.sh ball-sims                       # from the repo root: packages + fonts (incl. Chakra Petch)
cd ball-sims/face-marble-race
./make_video.sh                            # everything -> build/ (video, thumbnails, copy.txt, race report)
# or step by step
python3 sim.py && python3 race_report.py   # the race, and what happens in it
python3 make_video.py --still 1,3.5,12,30,53.4,57   # look first
python3 make_video.py --no-sim             # the whole Short -> build/face_marble_race.mp4
RES=540x960 python3 make_video.py          # half-size draft
MARBLE_POP=1 ./make_video.sh               # Marble Pop's Space Race: team marbles, no words, -13 LUFS
python3 thumbnail.py && python3 youtube_copy.py    # thumbnails and YouTube copy
```
**New faces:** put `faces/1_Name One.jpg`, `faces/2_Name Two.png`, … (any count from 2 to 6 fits the cards), then run `python3 sim.py --search 60`, set `SEED` to a top seed and run `make_video.py`. The race depends on the number of racers, so always search again after changing it.

**Marble Pop races:** `MARBLE_POP=1` with other `GP_TEAMS` (indices into `../marble-grand-prix/marbles.py`'s `TEAMS`, two to six of them), then `MARBLE_POP=1 python3 sim.py --search 60` and `SEED`. Marble Pop's copy names the marbles by their team names, as in the description below.

**New planet or wording:** `PLANET=Saturn`, or `TITLE`, `WIN_LINE` and `BOOST_LINE` in `settings.py`. **A new track:** `TRACK_SEED` (then search seeds again). **The reference's mid-screen words** (3-2-1, GO!, "Photo finish..."): `MID_TEXT=1`.

The Space Race went out as title `Which Marble Wins the Space Race? 🪐`; description `Six Marble Pop marbles race down a road through space. Who crosses the line first?` / `Pick your marble in the comments 👇` / `🔴 Pop Marble` `🔵 Ocean Wave` `🟢 Lime Fizz` `🟡 Golden Nugget` `🟣 Grape Soda` `🟠 Blaze` (one per line) / `#marblerace #marbles #space #satisfying` / `Made by Marble Pop with our own 3D physics simulation`, with `build/thumbnail.jpg` (the start grid, no text). `youtube_copy.py` still writes the face race's copy.

## Gotchas
- **Marble Pop's rule is no words in the middle of the screen**, so `MID_TEXT` is off by default. The countdown and GO then show in the timer pill instead. The reference Short had them mid-screen. Since Dec 2 2026 Marble Pop Shorts have no words on screen at all: use `NO_WORDS=1` (on with `MARBLE_POP=1`), which also drops the timer pill, the ticker and the running-order column.
- **`audio.py` mixes to −14 LUFS** (pyloudnorm), which ffmpeg measures at about −14.8. `LOUDNESS=-13` (on with `MARBLE_POP=1`) adds a two-pass loudnorm in linear mode, a plain gain, after the mux.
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
- The Grand Prix team marbles come from `../marble-grand-prix` (it has to be next to this folder); with `MARBLE_POP` there are no faces at all.
- Two to six racers fit the intro grid and rank column. More would need a new layout.

## Dependencies (tested)
- Python 3.13.18, numpy 2.5.3, scipy, opencv-python 5.0.0 (`cv2.remap`), skia-python 144.1 (needs `libegl1` on Debian/Ubuntu), Pillow, soundfile, pyloudnorm
- ffmpeg with libx264 and the built-in AAC encoder
- Chakra Petch from `get_fonts.py` (google/fonts @ 83c62e3, SIL OFL 1.1)
- Linux x86-64, 4 cores, 16 GB (it uses well under 2 GB)
