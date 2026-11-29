# marble-table-games (game template)

One engine for "pick your colour" marble games on a flat felt table, with three complete games: **curling** (eight marbles take turns rolling at a painted target and knock each other around; the one closest to the centre wins), **pool** (a white cue marble breaks a rack of eight and keeps potting until one coloured marble is left on the table) and **mini golf** (every colour putts once past a wooden wall at a hole; the first marble in wins). Real physics decides every game, and it renders on the CPU with `../marble-raytrace-kit`: no Blender, no GPU.

![preview](preview.png)

**Used in:** three Shorts made for Marble Pop on Nov 28 2026 (batch 3 of the Monetization Buffer Plan). Verified on a 2-core cloud session, each rendered from this folder with an empty build folder:
- **Curling** (seed 142, "Closest to the Center Wins"; 21.80 s, 654 frames, 1080×1920, 30 fps): five lead changes and two knock-aways; the last shot (cyan) knocks green away and purple wins, 1.95 radii from the centre against yellow's 2.83. `PREVIEW=1` stills of every stage were looked at first. The full build took 5.4 minutes (set, bake, lighting table, frames, mux, thumbnail); the mp4 measures −13.1 LUFS with a −1.0 dBFS true peak, and the thumbnail is frame 474, as the last shot rolls in.
- **Pool** (`EPISODE=pool`, seed 139, "Last Marble on the Table Wins"; 21.83 s, 655 frames): 10 shots; the break pots red and yellow, two shots miss on the way, and the final two (pink and cyan) take three shots; cyan wins. Full build 3.6 minutes. The raw soundtrack is quiet (−15.8 LUFS), and at the kit's +2.8 dB the AAC encode peaked at +0.5 dBFS, so `tame_peaks()` muxed it again with a limiter at 0.80: −14.3 LUFS, −0.9 dBFS. Thumbnail frame 46 (the rack as the break hits it).
- **Golf** (`EPISODE=golf`, seed 143, "First Marble in the Hole Wins"; 21.53 s, 646 frames): red, blue and green each get a SO CLOSE!, and orange holes it on putt 6. Full build 3.2 minutes; `tame_peaks()` took the +1.2 dBFS true peak down with a limiter at 0.70: −14.3 LUFS, −1.2 dBFS. Thumbnail frame 510 (orange about to drop).
- Calling `tame_peaks()` again on the first muxes reproduces the delivered pool and golf audio streams exactly (same MD5), and curling (−1.0 dBFS) is left as the kit muxed it.
- `sim.py --search` ranked 400 curling games in about 4 s, 300 pool games in 8 s and 400 golf games in 1.5 s.

## How it works
1. **The table.** `table.py` builds the set as triangles for the kit's `meshtrace`: the felt top at `FELT_Y`, wooden rails and a wooden base on the floor, plus what each game needs: pool cuts six round holes into the felt (a Delaunay triangulation with the pocket circles removed) with a dark cup under each; golf adds wooden blocks (`BUMPERS`), one hole and a flag just behind it; curling adds a separate button disc in the middle of the house, so it can glow. `bake.py` paints wood grain on the rails and blocks, boards on the floor, a felt texture, and for curling the house (blue, white and red rings with thin dark edges, the tee line and the centre line), for golf a paler tee mat.
2. **Physics.** `sim.py` (numba, 4 kHz, in the table's plane): soft-sphere marbles with rolling resistance and drag, bouncing off the rails, the blocks and each other, and dropping into a pocket when their centre passes within `POCKET_R` of it (golf: only if slower than `POCKET_MAX_V`, so a putt that's too hard skips over). `advance()` runs until everything has stopped, and the game logic decides the next shot between runs:
   - curling: each colour in turn rolls in from below the frame, aimed at the button with a sideways and a lengthwise error (`AIM_SIGMA`, `DIST_SIGMA`);
   - pool: `choose_shot()` aims the cue with the ghost-ball method at the easiest pot (clear paths for both marbles, cut angle under `MAX_CUT`), with an aiming error (`AIM_ERR_DEG`) and enough speed for the object marble to reach the pocket; a safety shot when nothing is on, and a scratch puts the cue back on the head spot;
   - golf: each colour putts from the tee at the hole with an aiming error and a random extra distance (`PUTT_SPARE`); marbles that stop stay on the course; the first marble to drop ends the game.
3. **Picking a game.** `python3 sim.py --search a-b` plays seeds and ranks them: curling by lead changes, knock-aways, a last shot that changes the winner and a close finish; pool by a game of 8-11 shots with a break that pots one or two, a few misses and a final duel of two or three shots; golf by a late hole-in-one after several near misses.
4. **Timeline.** `timeline.py` plays the physics at real speed while anything rolls, fast-forwards (`FAST`) while the table is still, slows down before each pool shot (for the aim line), and plays the last curling shot's impact and the golf winner's drop in slow motion. Pocketed marbles slide to the pocket's centre and sink. It also writes the cues for text and sound.
5. **Frames.** The kit's compositor paints the marbles on the traced set (lighting from a `meshtrace env` table on a 0.5-radius grid over the felt). Curling's button glows in the leader's colour. `overlays.py` draws the title, the colour chips (the current shooter's chip grows a white ring; pool crosses out potted colours), the status line (PICK YOUR COLOR!, `<COLOUR>'S TURN`/`'S PUTT`, LAST SHOT!, `<COLOUR> IS OUT!`, DOUBLE KNOCKOUT!, SCRATCH!, FINAL 2!, HOLE IN ONE!), labels next to marbles (NEW LEADER!, KNOCKED AWAY!, SO CLOSE!), a small crown over curling's current leader, pool's dotted aim line, curling's measuring ring that grows from the button to the winner, and the winner box, crown (`../crown-icon`) and confetti.
6. **Sound.** `audio.py` builds the soundtrack from the same events with `../battle-audio`: rolling on felt, clacks, rail knocks, a quiet suspense pulse, and the game cues (a chord for each new leader, an impact for a knock-away, the cue strike, pocket plonks, an "aww" for a near miss, a riser for the last shot and the measuring ring, the fanfare with claps and a happy loop for the winner). `pipeline.mux` sets it to −13 LUFS.

## Files
| file | what |
|---|---|
| `settings.py` | **every setting** (the shipped curling values): table, marbles, physics, shots, timing, colours, camera, text; `EPISODE=<name>` runs `episodes/<name>.py` at its end |
| `episodes/pool.py` | the pool table (`EPISODE=pool`, builds in `build_pool/`) |
| `episodes/golf.py` | the mini-golf course (`EPISODE=golf`, builds in `build_golf/`) |
| `table.py` | the set as triangles → `build/mesh.bin` |
| `mesh.py` | the mesh container the kit's `meshtrace` reads (from `../marble-spin-dish`) |
| `scene.py` | camera, light and look in the form the kit's compositor reads; `python3 scene.py` prints where the table's corners land in the frame |
| `bake.py` | wood grain, floor boards, felt, curling's rings, golf's tee mat |
| `sim.py` | physics, the three games' shot logic, scores and `--search` |
| `timeline.py` | physics → frames: speed ramps, sinking into pockets, cues for text and sound |
| `overlays.py` | title, chips, status line, labels, crowns, aim line, measuring ring, winner box, confetti |
| `audio.py` | the soundtrack |
| `make_video.py` | the whole pipeline; also `--stills`, `--thumb-only`, `--thumb-frame`, `--max-frames`, `PREVIEW=1` |
| `style.json` | every value of the three games, plus their YouTube copy |
| `preview.png` | two moments of each game |

## Reuse
```bash
./setup.sh ball-sims                                    # numpy, scipy, numba, Pillow, skia-python, Montserrat
python3 sim.py --search 1-400                           # rank curling games (a second for 60), then SEED=<n>
PREVIEW=1 python3 make_video.py --stills 20,260,520     # half-size set and stills in build_preview/, ~20 s
python3 make_video.py                                   # curling -> build/Marble_Curling.mp4 + build/thumbnail.png/.jpg
EPISODE=pool python3 sim.py --search 1-300              # pool games
EPISODE=pool python3 make_video.py                      # -> build_pool/Marble_Pool.mp4
EPISODE=golf python3 sim.py --search 1-400              # golf games
EPISODE=golf python3 make_video.py                      # -> build_golf/Marble_Mini_Golf.mp4
python3 make_video.py --thumb-only --thumb-frame 400
```
A full build takes 3–6 minutes on a 2-core cloud session (curling 5.4, pool 3.6, golf 3.2), set tracing included; half-size `PREVIEW=1` stills take about 20 s.

**A new episode:** `SEED=<n>` with a seed from `--search` (look at a few `PREVIEW=1` stills first). For another table, put the changed values in `episodes/<name>.py`: the table (`X0`..`Z1`, `POCKETS`, `BUMPERS`), the shots (`AIM_SIGMA`, `AIM_ERR_DEG`, `TEE` ...), the colours and the camera; run `python3 scene.py` to see where the corners land, and give the episode its own `BUILD` so the cached sets don't collide.

## Gotchas
- **Curling needs accuracy for drama.** With wide aim (`AIM_SIGMA` 3.6) the marbles spread over the house and hardly touch; 1.5 sideways and 1.9 lengthwise gives about 9 clacks a game and knock-aways. Score many seeds: most games have the leader decided early.
- **Pool's racked marbles must not overlap.** The rack spacing grows with `RACK_JITTER`; overlapping soft spheres push each other apart violently and can pot a marble before the break (`score_pool` rejects that).
- **Pool's AI is good.** With an aiming error under 1.5° it pots on almost every shot and the game is over in 6 shots with no drama; 2.3° gives misses, mostly late.
- **The pocket test runs before the rails.** A marble rolling along a rail drops into a corner pocket before the rail can stop it; the pool table's pocket centres sit 1.45 radii inside the rails' corners (`_PI` in `episodes/pool.py`).
- **Golf's hole only takes slow marbles** (`POCKET_MAX_V`); without the limit almost every putt near the line drops and the first shooter wins.
- **One build folder per game.** The curling, pool and golf episodes cache their sets in `build/`, `build_pool/` and `build_golf/`.
- **Textured surfaces must stay gloss 0** (the bake multiplies the key and ambient layers), so the rails aren't shiny.
- **Render one video at a time** on a 2-core session: in earlier templates, a worker was killed for memory when three renders shared the cores.

## What it can't do
- The table is a rectangle in the felt plane: no slopes, ramps or jumps, and marbles never leave the felt except into a pocket (or off curling's open front).
- Blocks are axis-aligned boxes; the flag, the rails and the blocks never move (the set is traced once).
- No spin: marbles roll straight, there's no follow, draw or curl.
- One fixed camera; the marbles are glossy plastic, all one size (the kit's limits).
- Pool has no cue stick (the dotted aim line stands in for it) and no rules beyond "pot anything".

## Dependencies (tested)
- Python 3.13.18, numpy 2.5.3, scipy 1.18.1, numba 0.68.1, Pillow 12.3.0, skia-python 144.1 (for the crown)
- gcc 13.3.0 with OpenMP (the kit compiles `meshtrace`), ffmpeg 6.1.1 with libx264 and the built-in AAC encoder
- Montserrat (`../marble-raytrace-kit/get_fonts.py`, run by `./setup.sh ball-sims`)
- Linux x86-64, 2 cores
