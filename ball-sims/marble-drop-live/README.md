# marble-drop-live (livestream game)

Marble Drop HQ, an interactive 16:9 YouTube livestream where chat drops marbles down a path-traced maple peg board, live on a Mac: viewers type in chat and a glossy marble with their name falls from one of 9 spots, bounces down 13 rows of brass diamond pegs (each flashes the marble's colour and rings a bell) into bins worth 100, 30, 10, 5, 50, 5, 10, 30 and 100, and drains through the bin floor, so the board never clogs. Likes drop LIKE marbles, a Super Chat drops 10, a MARBLE RAIN falls every 10 minutes, and the board drops its own marbles when chat is quiet. The board is traced once with `../marble-raytrace-kit`, and the game paints the baked pieces at 30 fps: no Blender, no GPU.

![preview](preview.png)

**Used in:** the Marble Pop livestream "Marble Drop LIVE" (built Nov 28 2026, first streamed Dec 1 2026), as `marble_drop_hq.zip` for GJ's Mac. It replaced the first Marble Drop stream (a flat 2D board, then a Blender arcade cabinet), whose chat reached the game up to an hour late. Live on YouTube from GJ's MacBook Pro on Dec 1 2026:
- `h264_videotoolbox` held 30.0 fps (Terminal: 3,046 frames in 101.6 s).
- The chat reader found the broadcast and started reading chat about 30 s after the game started.
- Test drops typed in chat reached the board, and the stream ran on Ultra low-latency.

Verified on a 2-core cloud session:
- `trace.py` traced the board in 379 s and `bake.py` baked the plate, the front layer, 9 marbles, the shadow, `board.json` and 39 sounds in about 10 s. A fresh clone rebuilt the same assets: see the last bullet.
- Recording with libx264 in real time ran at 29.9 fps on the 2 cores (24 s with a marble rain). `--fast` runs 62–70 fps. A 5-minute `--fast` run with pretend chat (9,000 frames) held 69.9 fps, and memory stayed flat at 292 MB.
- `sim_test.py spots` (100 marbles per spot): from spot 5 the bins came out 0, 5, 11, 23, 20, 15, 13, 11 and 2 %. From spot 1, 18 % reach the 100 and 38 % the 30. Drops take about 6 s from the top to a bin.
- `sim_test.py crowd` (10 minutes, with a 30-marble rain every 30 s and a viewer every ~0.4 s): 2,064 marbles landed, none were lost, 8 unjam kicks fired, and the slowest drop took 7.8 s.
- A full stream against fake YouTube servers (chat, a Super Chat, likes, a viewer inside their cooldown, history from before the game, and a dropped RTMP connection) with ffmpeg 7.0.2: every rule held, the stream reconnected, and both parts had H.264 + AAC. The chat reader was also run against a server that closes its connection every 2–20 s, one that hangs a connection, and one that rejects a page token: every message arrived, none twice (numbers under **Gotchas**).
- From a fresh clone of this branch, `get_fonts.py`, `trace.py` (377 s) and `bake.py` rebuilt assets byte-identical to the delivered zip's: plate, front layer, sprites, shadow, `board.json` and sounds. Also from the clone:
  - `sim_test.py spots` and `crowd` gave the numbers above.
  - A 20 s real-time recording with pretend chat ran at 29.7 fps.
  - `thumbnail.py` ran, and so did `package.py`: 22.6 MB with the music.

## How it works
1. **The board** (`board.py`, `scene.py`): boxes for the kit's `boxtrace`. The board stands in the kit's blue studio, framed so it fills the middle 9:16 strip (x 671–1250 of 1920). It has a maple back board, walnut rails with 12 half-diamond bumps, a navy sign for the title, 98 brass diamond pegs, 9 bins with painted panels in their value's colour, floors that slope to a drain slot, and a plinth. `boxtrace.c` is the kit's tracer with room for 256 boxes (the board has 160).
2. **The bake** (`trace.py`, `bake.py`): it traces the board once at 3840×2160, then writes `build/assets/`:
   - `plate.png`: the board with no marbles, tone-mapped by the kit's compositor.
   - `front.png`: every part of the set in front of the marbles' plane (peg and wall faces, the plinth), as an RGBA layer drawn back over each marble. Marbles pass behind pegs and sink behind the plinth when they drain.
   - `marbles/<colour>.png` and `shadow.png`: one marble per colour and its soft key-light shadow plus contact shadow. They're shaded by the compositor on a plain-board trace, then split into a straight-alpha sprite and a multiply layer.
   - `board.json`: the board-plane-to-screen homography, plus the pegs, bins, bumps, sign and drop spots on screen.
   - `sounds.npz`: the kit's bells (pegs pitched by row, clunks, clicks, sparks, the jackpot chord) with reverb baked in.
3. **The game** (`marble_drop_hq.py` on the engine `marble_drop.py`):
   - Physics is pymunk, 8 substeps a frame.
   - Each frame draws the shadows (multiply), the sprites, the front layer around each marble, then the glows, names, popups, confetti and banners.
   - Panels and the sign are drawn into a cached background at most twice a second.
   - The engine handles chat rules, likes, Super Chats, house marbles, rain, scores, Terminal commands, music and streaming.
4. **Chat** (`chat_host.py`): YouTube's `liveChatMessages.streamList` over gRPC. YouTube closes these connections every so often. The reader reconnects at once from the page token, up to 120 times an hour (5 quota units each), and replaces a connection that's silent for 2 minutes. The game skips repeats and history, and logs every message in Terminal.

## Files
| file | what |
|---|---|
| `board.py` | the board's geometry and values, shared by the set, the bake and the physics; `BOARD_<NAME>` env overrides for trying layouts |
| `scene.py` | the board as boxes, the camera, `project()` |
| `boxtrace.c` | the kit's path tracer with room for 256 boxes |
| `trace.py` | traces the board once (cached by the scene's hash); `PREVIEW=1` for a quick half-size look |
| `bake.py` | plate, front layer, marbles, shadow, `board.json`, sounds → `build/assets/` |
| `marble_drop_hq.py` | the live game: settings at the top (physics, kicks, gains, bitrate, text), physics, drawing |
| `marble_drop.py` | the engine: chat rules, likes, scores, Terminal commands, music, ffmpeg output |
| `chat_host.py` | YouTube sign-in, quota, the streamList chat reader |
| `sim_test.py` | headless checks: `spots` (where each drop spot lands) and `crowd` (jams on a busy board) |
| `thumbnail.py` | the stream thumbnail: the board during a rain, no panels |
| `package.py` | `build/marble_drop_hq.zip`: everything the Mac needs |
| `style.json` | every look, physics, sound, encode and copy value |

## Reuse
```bash
python3 ../marble-raytrace-kit/get_fonts.py          # Montserrat (./setup.sh ball-sims runs it)
PREVIEW=1 python3 trace.py                           # a quick look at the board: build_preview/plate_preview.png
python3 trace.py && python3 bake.py                  # ~6.5 min on 2 cores, once
python3 sim_test.py spots && python3 sim_test.py crowd
python3 marble_drop_hq.py --record build/test.mp4 --seconds 60 --fake-chat --stills 10,40
python3 thumbnail.py                                 # build/thumbnail.jpg
MUSIC_FILE=/path/to/mix.m4a python3 package.py       # build/marble_drop_hq.zip
```
**On the streaming Mac:**
1. Unzip `marble_drop_hq.zip` on the Desktop.
2. Put the Google sign-in in the folder: `client_secret*.json` (OAuth desktop client, YouTube Data API) and, after the first run, `youtube_token.json`.
3. In Studio, schedule a stream on a stream key with Auto-start and Auto-stop, and set **Stream latency** to **Ultra low-latency**.
4. Run `python3 marble_drop_hq.py` and paste the key.

While it runs, type in its Terminal window: `red 5` drops a MOD marble (no points), `x10 blue` drops ten, `rain` starts a rain. Every setting at the top of `marble_drop_hq.py` and `marble_drop.py` takes an env override, `MARBLE_DROP_<NAME>`. For example, `MARBLE_DROP_VIDEO_BITRATE=4500k` on a slow upload.

**A new board:** change `board.py` (rows, spacing, values, bins) and `scene.py` (colours, camera), then re-run `trace.py` and `bake.py`. Re-check the spread with `sim_test.py spots` and jams with `crowd`. The bins should come out bell-shaped from the middle spots, and no lane should run straight down the rails.

**Copy** (Marble Pop rules in the repo's `CLAUDE.md`): the title is `🔴 Marble Drop LIVE: Type in Chat to Drop Your Marble!`. The description is:
- `Type anything in chat and your marble drops down the peg board. Can you hit the 100? 🎯`
- `Pick your color 🔴🟠🟡🟢🔵🟣 and a spot from 1 to 9 in the chat`
- `Made by Marble Pop with our own 3D physics simulation`
- `#marbles #plinko #live #satisfying`

The thumbnail (`thumbnail.py`) has no text but the board's own sign.

## Gotchas
- **Diamond pegs run marbles along the diagonals.**
  - With exact diamond shapes in pymunk, a marble slides off a 45° face and lands just past the next peg's tip, so it keeps going the same way. From the middle spot, about half went to each 100 bin, whatever the drag or bounce.
  - The physics now uses round pegs (radius 0.8, under the drawn diamonds) with almost no bounce. Every peg contact keeps 30 % of the marble's sideways speed and adds a fair-coin push of 5.5 radii/s left or right. That gives the bell curve above.
- **The rails are a fast lane to the 100s.**
  - Without help, a marble dropped at spot 1 slides down between the outer pegs and the rail: 100 % reached the 100 bin.
  - Bumps on the wall rows (half-diagonal 0.9) jammed marbles in pairs in the 2.6-wide gap. The bumps are now on the bin-centre rows (half-diagonal 1.8, a 4.2 gap that fits two marbles) and throw marbles back in at 16 radii/s.
  - Spots 1 and 9 sit 0.7 in from their bins' centres.
- **Jams still happen in a crowd** (two marbles arching over a gap). A marble that has hardly moved for 0.8 s gets a kick. After 3 kicks it passes through other marbles for 0.6 s, and after 12 s it pops with a puff.
- **macOS froze the stream at ~12 frames.** Python's buffered writes to the sound pipe held back 64 KB on macOS, and ffmpeg 7+ won't take more video until the sound arrives. `Output._audio` writes unbuffered. Test with ffmpeg 7 when you change the output.
- **Chat lag:**
  - The first reader allowed 12 reconnects an hour. YouTube closes `streamList` connections more often than that, so chat stalled for up to an hour.
  - The reader now reconnects at once, with a burst of 6 and then up to 120 an hour. An 11-hour stream stays under 10,000 quota units, even if YouTube closes the connection every 30 s.
  - Tests against a fake server: closing every 20 s, messages arrived with no delay. Closing every 2 s (worst case), the slowest took 26 s. A hung connection was replaced within 6 s at the test's 6 s setting (2 minutes shipped). A rejected page token re-read the history with no duplicates.
- **Ultra low-latency** in Studio is what makes a marble show up 2–5 s after typing. At Normal latency, viewers wait 15–60 s even when the game is instant.
  - Set it before you start the game. Studio greys the setting out once video arrives, and **Reuse settings** copies the old stream's latency.
  - If it's locked on Normal: stop the game, end the stream, reuse its settings, choose Ultra low-latency, then start the game again.
- **Sign-in files:** `client_secret*.json` and `youtube_token.json` can be copied from an older stream folder. If they're gone, download the OAuth client's JSON again from Google Cloud (APIs & Services → Credentials → the Desktop client → Download JSON). The first run then opens a browser to sign in.
- **The front layer** is a plane test (set surfaces in front of the marble centres' plane), not a per-marble depth test. It's right for marbles between pegs, but marble shadows never fall on pegs.
- **Running the game in the background** (`&`, or from a script) would stop it at its first read of the Terminal, because macOS and Linux stop background readers. It ignores SIGTTIN and only reads the Terminal when it's in the foreground.
- The bake shades marbles on a plain board (its own small trace), so marbles near the rails look as lit as those in the middle.

## What it can't do
- One fixed camera, 1920×1080 at 30 fps; the set is traced once.
- Marbles are one size, glossy plastic, and their spin isn't visible (the kit's limits).
- The physics pegs are round under the drawn diamonds, which can be up to 0.18 radii (2 px) off at a face.
- Music isn't in the repo: bring your own `mix.m4a` (the stream used GJ's lofi mix). Without it, only the bells play.
- Chat timing over a whole 11-hour stream isn't measured yet: the timings above come from fake servers. Live, watch the 10-minute status lines in Terminal for the slowest message.

## Dependencies (tested)
- Python 3.13.18, numpy 2.5.3, pymunk 7.4.0, skia-python 144.1, grpcio 1.85.4 (chat); bake only: scipy 1.18.1, Pillow 12.3.0
- gcc 13.3.0 with OpenMP (the tracer), ffmpeg 6.1.1 and 7.0.2 (both with libx264 and AAC)
- Montserrat from `../marble-raytrace-kit/get_fonts.py`
- Linux x86-64, 2 cores. On the Mac, the earlier Marble Drop ran with Python 3.14 (Anaconda) and `h264_videotoolbox`.
