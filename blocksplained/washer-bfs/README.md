# washer-bfs: The complete code behind "Breadth-First Search in Minecraft" (Bricksplained, Dec 2026; 67.0 s, 2,010 frames, 1080×1920, 30 fps), a three.js story Short in which the Block Buster summons his horses and draws his piston, and Sussy Steve, wedged in a running washing machine at the start of a stone maze, has to find the lever that shuts it off with breadth-first search before the Block Buster finds him.

![preview](preview.png)

**Used in:** Bricksplained, Dec 7 2026, built from `../anvil-linked-list` (the summon, the draw, the flash-forward from behind, the stuck rig, the ride, the ending, captions, chat, toast, mix) with the washer from `../washing-machine-puzzle`. GJ's direction: "another sussy Steve short, he is stuck in another washing machine or something and has to do BFS to get out, if not he gets the punishment which is the piston (stakes)". Narrated with `../../shared/gj-voice` (`--ref linked --takes 2`), since GJ sent no ElevenLabs read. Verified: stills of every shot, the full render as two halves (~1.5 s a frame each on 2 cores, ~25 min), `mix.py` (−17.0 LUFS, −1 dBFS).

What happens (video seconds):
- **0–11.9:** the summon, the draw and the grey flash-forward, as in `../anvil-linked-list` (the Block Buster stomps in behind the washer).
- **11.9–22.3:** Sussy Steve wedged at the hips in the washer's door hole, leaning out over the maze; the washer rattles and its drum spins (WASHER, ON); THE MAZE, START, LEVER; a cutaway of the Block Buster galloping on the ridge.
- **22.3–30.0, depth-first:** red trails run down the right branch and the middle one to DEAD END each, a red X, ???, the hoofbeats.
- **30.0–42.3, the hints:** the trails wipe; Blockrates walks over: GO WIDE, the distance-1 and distance-2 rings pulse with their numbers, the QUEUE bar (S joins at the back, leaves from the front).
- **42.3–57.4, BFS:** BFS title, STEP 1–4 light layers 1–4 (each tile numbered with its distance, the queue holds the newest layer), then the wave fills layers 5–13; "There. The lever." (toast "Shortest Path Found"); the shortest path is drawn back gold from the lever.
- **57.4–67.0:** the lever clicks, a redstone pulse runs back down the path, the washer stops (OFF, steam), the hideout lamp lights and the door sinks, the washer slides aside, Steve pops free and dives in; the Block Buster rides past behind the maze; inside: "No piston today. Safe."; "For now."

## Files
- `index.html`: the whole Short. Settings after act A: `B` (beats, on the read), `HIP`/`LEAN`, `WSH` (washer), `MZ` (the maze rows; `S` start, `L` lever, row 0 next to Steve), `DFS1`/`DFS2` (his two wrong runs), `RZ` (where they ride past). The BFS runs once at load (`CELLS`, `LAYERS`, `PATH`); `layerT(k)` says when each layer lights, `pathT(i)` the path, `dfsT()` the runs. `cellState()` colours each tile over time; `updMaze()` drives the tiles, washer, lever, door and lamp; `mazeGUI()`/`queueBar()` the numbers, tags and the queue.
- `narration/lines.txt`: the script; `narration/phrases.json`: its sentence times from gj-voice's `.json`; `narration/place_read.py`: places the read at 5.2 s and writes `caps.json`.
- `mix.py`, `render.mjs`, `get_assets.py` (adds lever, smooth stone and a few sounds to `../anvil-linked-list`'s list): as in `../anvil-linked-list`.

## Reuse
```bash
python get_assets.py --jar 26_3.jar --index 34.json --objects objects.zip
(cd ../../shared/gj-voice && python say.py --lines ../../blocksplained/washer-bfs/narration/lines.txt --ref linked --takes 2 -o ../../blocksplained/washer-bfs/out/read.wav)
# phrases.json = [{"s":start,"e":end}] of out/read.json's sentences, one PHRASES entry each
python narration/place_read.py out/read.wav
node render.mjs info && python mix.py
node render.mjs video 0 1005 out/p1.mp4 & node render.mjs video 1005 2010 out/p2.mp4   # concat + mux out/mix.wav
```
A new maze: edit `MZ` (7 columns), pick dead-end runs for `DFS1`/`DFS2`, and check the layer count (`NL`) fits the wave's time.

**YouTube copy:** title "Breadth-First Search in Minecraft"; description "Can Sussy Steve find the lever before the Block Buster finds him? 🧺 / Breadth-first search, explained in about a minute." + `#minecraft #bfs #coding #bricksplained`; pinned comment "Would depth-first search ever find the shortest path? 🧠"; thumbnail with no text.

## Gotchas
- The overhead (`GUIP`) is 12.6 blocks up to fit 7 columns in 9:16; a wider maze needs it higher.
- Low cameras inside the maze must sit over open cells, above the 1-block walls.
- The washer is open front and back; his legs are inside the drum, so his kicking reads in the body shake, the rattle and the creaks.
