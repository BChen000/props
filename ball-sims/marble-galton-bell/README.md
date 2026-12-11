# marble-galton-bell (explainer template)

One command for an explainer Short with no words that shows where the bell curve comes from: a Galton board. One white marble drops alone and its path is drawn in gold as a fair coin sends it left or right at each of 8 rows of pegs; then 110 marbles pour through, every peg glowing brighter the more marbles hit it (each row against its own busiest peg, so Pascal's triangle lights up), the bins fill in rainbow colours by bin, and at the end a gold bell curve fitted to the piles sweeps in over them. It renders on the CPU with `../marble-raytrace-kit`, with no Blender and no GPU. Built from `../marble-peg-board` (its board, tracer pipeline and sound), with a new board, motion and overlay.

![preview](preview.png)

**Used in:** Marble Pop's binomial-distribution explainer, made Dec 10 2026 when GJ asked for a Short about "binomial distribution or something statistic like in marbles" so the channel's videos give viewers something to learn. Verified on a 2-core cloud session, from this folder:
- `python3 sim.py --search 1-300` ranked seeds by how close their piles come to the binomial counts for 110 marbles (in about a second: the coin flips are just numpy). Seed 275 is shipped: piles 1 4 14 23 30 22 12 3 1, against 0.4 3.4 12.0 24.1 30.1 24.1 12.0 3.4 0.4 expected.
- `PREVIEW=1 python3 make_video.py --stills 45,250,520,760,1065` traced the half-size board and wrote the stills; they were looked at (the first marble's gold path, the glowing triangle, rainbow piles, the curve over them).
- Full build, `python3 make_video.py`: 15.5 min on 2 cores (the board trace, then two workers). 35.53 s, 1,066 frames, 1080×1920 at 30 fps, −13 LUFS; the thumbnail is frame 1065. Four frames from the mp4 were looked at; no frame has any words.

## How it works
1. **The board** (`scene.py`, boxes for the kit's `boxtrace`): a navy back board, white rails and bin walls, a hopper, and 36 silver diamond pegs in a Galton triangle (row r has r + 1 pegs, half a bin to either side of the peg above), over 9 bins. Each peg has its own object id, so it can glow on its own.
2. **Motion** (`sim.py`): not a physics sim. A seeded fair coin per row decides left or right, and the marble hops from peg to peg on exact parabolas (`HOP_T` each, the first marble slower), so the piles are truly binomial and no two marbles can tangle. After the last row it drops onto its pile, two marbles to a layer, with two small settling bounces. The output has the same format as the peg board's physics (positions at 120 Hz, an event log of peg hits, landings and knocks, each marble's bin), so the rest of the pipeline reads it unchanged.
   - An earlier try with the peg board's real physics on a triangle of pegs gave flat-topped piles with a dip in the middle bin (marbles carried their sideways speed over two rows, and full bins capped the peak), however the damping, drag and noise were tuned. Kept for the record; the coin flips are what makes it an honest bell.
3. **Frames** (`make_video.py`): the compositor paints the marbles onto the traced board and flashes each peg as it's hit; the overlay adds the first marble's trail (fades out as the pour starts), the peg heat glow and, after the last landing, the curve: a normal curve with the piles' own mean and spread, scaled to their heights, swept in left to right over `CURVE_SWEEP` and gently pulsing. Marbles are coloured by the bin they end in, so the piles make a rainbow bell; the first marble is white.
4. **Sound** (`audio.py`): every peg hit rings a bell pitched by row (high at the top), landings clunk, settling bounces click, and a fanfare chord with a sparkle run comes in with the curve. Mixed to −13 LUFS.

## Files
| file | what |
|---|---|
| `settings.py` | **every setting**: board, colours, motion, camera, overlay, sound |
| `scene.py` | the board as boxes, the camera, the peg triangle, `project()` |
| `sim.py` | coin flips → exact hops → the record; `--search a-b` ranks seeds by closeness to the binomial counts |
| `make_video.py` | the pipeline and the wordless overlay (trail, peg heat, curve); also `--stills`, `--thumb-only`, `--thumb-frame`, `--max-frames`, `PREVIEW=1` |
| `audio.py` | peg bells, landings, clicks and the curve's fanfare |
| `style.json` | every value, plus the YouTube copy |
| `preview.png` | four moments of the video |

## Reuse
```bash
./setup.sh ball-sims
python3 sim.py --search 1-300                         # seeds ranked by how close they come to the bell
PREVIEW=1 python3 make_video.py --stills 45,520,1065  # half-size board and stills in build_preview/
python3 make_video.py                                 # -> build/Marble_Galton_Board_Bell_Curve.mp4 + build/thumbnail.png
```
- **More rows or bins:** `ROWS` rows need `ROWS + 1` bins (`BINS`); raise `BIN_H` if the middle pile would overflow (about `LAYER_DY` per two marbles).
- **A lopsided board** (a biased coin, for a skewed distribution): change `flips()` in `sim.py`; the curve fits whatever the piles do.
- **Copy:** title `Why Do Marbles Always Make This Shape? 🔔`; description `110 marbles, 8 coin-flip bounces each, and the same bell curve every time. 🔔` / `Which bin would YOUR marble land in? Pick in the comments 🔴🟠🟡🟢🔵🟣` / `Made by Marble Pop with our own 3D animation` / `#marbles #bellcurve #galtonboard #satisfying #math`. The thumbnail is the last frame (the curve over the piles), no text.

## Gotchas
- **The hops are scripted, not simulated:** marbles never touch each other in the air because every marble keeps its own timing; don't raise `RATE` far past 5 a second, or two marbles can reach the same peg within a hop of each other and overlap.
- **The trail only draws frames where the first marble is visible;** before it spawns its recorded position is (0, 0), which would draw a line from the floor.
- The board is cached by scene hash in `build/` (about 2 min to trace at full size on 2 cores).

## What it can't do
- No numbers, labels or formula on screen (Marble Pop's no-words rule): the light on the pegs and the curve carry the idea.
- One fixed camera; the board doesn't move.

## Dependencies (tested)
- Python 3.13.18, numpy 2.5.3, Pillow 13.0.0; ffmpeg with libx264 and AAC; gcc (the kit's `boxtrace`)
- `../marble-raytrace-kit` (tracer, compositor, bells, pipeline)
- Linux x86-64, 2 cores
