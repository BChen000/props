# marble-black-balls (game template)

One command for a "More Black Balls Every Round" Short in Marble Pop's 3D look: eight marbles roll in place on a treadmill of cream tiles that runs toward the camera between walnut rails. Black balls drop out of the sky (a soft shadow on the tiles warns where), smash a tile each and leave holes that ride the treadmill toward the marbles. The marbles dodge sideways, shoving each other; any marble over a hole drops through, pops out of its chute in the front of the platform and lands on its own pad, which lights up in its colour. Every round brings more black balls and turns the studio a new colour, until one marble is left: the treadmill stops, it rolls to the middle, gets the crown and confetti, the pads light up in a chase, and the last half second fades back into the first frame so it loops. No words on screen.

It's the 3D Marble Pop version of the 2D "MORE BLACK BALLS EVERY ROUND / Pick your color. Who survives?" format GJ sent (Dec 12 2026). The floor moves, so it doesn't use `../marble-raytrace-kit`'s static G-buffer: `render.c` is its own ray tracer, with the kit's studio, light, ACES tone curve, marble shading and team colours.

![preview](preview.png)

**Used in:** "More Black Balls Every Round ⚫ Who Survives?" for Marble Pop (made Dec 12 2026; 31.13 s, 934 frames, 1080×1920, 30 fps, −13 LUFS; seed 11, Pink wins; falls Yellow 3.17 s, Red 7.03 s, Teal 10.89 s, Green 14.75 s, Blue 20.09 s, Orange 22.89 s, Purple 27.17 s). Verified on a 2-core cloud session:
- `python3 make_video.py` rendered the 934 frames in two workers in 6.9 min (0.62–0.95 s a frame per worker; the last rounds are the slowest), muxed and wrote the thumbnail (frame 726). The static set takes about 30 s the first time.
- From a fresh checkout of this branch, `python3 sim.py` and `python3 make_video.py --stills 520,870` took 40 s: `timeline.json` is identical to the shipped one, both stills are pixel-identical to the ones made with the shipped build, and `sound.build` writes the same `music.wav` byte for byte.
- The last frame crossfades into the first (mean difference 1.6 / 255), so it loops.
- The set is also a 3D model: `3d/black-balls-treadmill.glb` (`python3 export_models.py black-balls-treadmill` in `../../shared/glb-export`, from `scene.boxes()`).

## How it works
1. **The game** (`sim.py`, about 6 s). The treadmill runs at `V_SCROLL`; holes live in floor coordinates (row, column), so they ride toward the marble line. Each round's `VOLLEYS` drop at fixed times; a volley's balls land at once on one to four rows two apart, at most `8 - alive - 1` holes a row. The marbles plan with a dynamic program over positions (order and spacing kept): holes arriving within `HARD` s are walls, later ones a nudge, a marble can't cross a hole that's about to arrive, and idle marbles settle onto tile centres. Each round's victim (`VICTIMS`) sees the hole aimed at it only `BLIND` s before it arrives. Every volley is played out ahead and re-drawn (`TRIES`) until exactly the scripted marble falls, so the story is the same every run. Two neighbouring holes count as one big hole.
2. **The static set, once** (`render.c static`, about 30 s on 2 cores). The rails, apron with its eight brass-ringed chutes, the shelf and pads, the pit plate, legs and studio floor are traced at 2160×3840 without the tiles: soft key-light shadows (`SAMPLES`), ambient occlusion, reflection visibility, the light each pad throws, and the same for the tile plane (y = 0). Cached by a hash of the scene and the source.
3. **Every frame** (`render.c frames`, about 0.65 s a frame on one core). Per 2×2 subsample: the tile plane decides tile, grout or hole; a hole is walked cell by cell through the tile slab to its walls, and below it the pit goes dark. Marbles and black balls are spheres lit like the kit's marbles (analytic soft shadows from the 11° light, a 96-ray ambient cube per sphere per frame, Blinn-Phong highlights, a reflected ray into tiles, rails and other marbles). Tile shards are turned boxes. Falling balls put a growing soft shadow under themselves. Pads glow with bloom. The studio palette is turned per round like `look.set_hue`.
4. **Overlays** (`make_video.py`): a soft edge flash in the colour of each marble that falls, a small shake on impacts, and for the winner a gold ring, `../crown-icon`, confetti and a gold edge; the last `LOOP_FADE` s crossfades into frame 0.
5. **Sound** (`sound.py`, with `../marble-raytrace-kit/bells.py`): the Can-can (Offenbach, Galop infernal, 1858, public domain) on mallet bells, 4.5 % faster every round, cut at the win; a whistle per volley, a thud and a tile crack per ball, a falling whoop and low bell per marble, a pop from its chute and a chime on its pad (each colour its own note), a whoosh at each studio change, the treadmill's rumble and row ticks, then the win run, chord, sparkle and a pad chase. Muxed at −13 LUFS by the kit's `pipeline.mux`.

## Files
| file | what |
|---|---|
| `settings.py` | **every setting**: team, tiles, set, camera, treadmill, planner, volleys per round, victims, seed, studio colour per round |
| `sim.py` | the game and the planner → `build/timeline.json`, `build/sim.npz`; `--search N` tries seeds |
| `render.c` | the ray tracer: `static` and `frames` modes |
| `make_video.py` | per-frame state (`build/frames.bin`), static pass, two render workers piped through the overlays into ffmpeg, mux, thumbnail; `--stills`, `--remux`, `--thumb-frame`, `--no-thumb` |
| `sound.py` | the soundtrack |
| `style.json` | the shipped values and the YouTube copy |
| `scene.py` | the set as boxes, for `../../shared/glb-export` |
| `3d/black-balls-treadmill.glb` | the set as a 3D model |
| `preview.png` | four moments of the shipped video |

## Reuse
```bash
./setup.sh ball-sims
python3 sim.py                       # the game: prints who falls when
python3 make_video.py --stills 97,334,742,840
python3 make_video.py                # -> build/Marble_More_Black_Balls.mp4 + thumbnail.png
```
- **A new episode:** change `VICTIMS` (the last colour not in it wins), `VOLLEYS` (balls per round), `SEED`, `ROUND_HUES`, `TEAM` or the music in `sound.py`, then run `python3 sim.py` until it prints seven falls in order (`score` not `None`). `python3 sim.py --search 40` lists seeds that work.
- Env: `SEED`, `VICTIMS`, `SAMPLES` (static key-light, ambient rays; `4,4` for quick drafts), `CAM_EL`, `CAM_DIST`, `CAM_FOVY`, `WORKERS` (2), `CRF` (17), `BUILD_DIR`.

## Gotchas
- `build/static.bin` is about 700 MB (21 float layers at 2160×3840), memory-mapped by both workers. It's in `build/`, which is gitignored.
- The frame record layout (`REC`, the `F_*` offsets) is defined twice, in `render.c` and `make_video.py`; change both together. At most 40 spheres, 40 drop shadows and 200 shards a frame.
- `-ffast-math`: keep `INF` finite (1e30) and don't divide by zero; `invdir()` guards ray directions.
- A volley that can't be re-drawn to the scripted outcome in `TRIES` keeps the least-bad draw, and the story drifts: run `sim.py` and read its list before rendering.
- The right-hand pads and rail sit under the Shorts buttons; the winner rolls to the middle for the crown.

## What it can't do
- The camera is fixed (shake is a 2D shift of the finished frame).
- The marbles stay on one line; they move only sideways, and their order never changes.
- Falls are judged by the marble's centre; there's no rigid-body physics.
- Marbles are plain glossy plastic; the black balls are the same model in black.

## Dependencies (tested)
- gcc with OpenMP, Python 3.13, numpy, scipy, Pillow, OpenCV (shake), skia-python (the crown), ffmpeg with libx264 and AAC
- `../marble-raytrace-kit` (`look.py`, `bells.py`, `pipeline.py`), `../crown-icon`
- Linux x86-64, 2 cores, 7 GB RAM
