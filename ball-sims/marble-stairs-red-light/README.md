# marble-stairs-red-light (game template)

One command for a Red Light, Green Light Short on a wide rainbow staircase: six marbles hop down 14 steps toward a checkered landing while a big traffic light stands behind the top. On green every beat of the song is a hop; on red everybody has to stay on their step. A marble that hops once more is caught: its step flashes red and throws it all the way back to its pad. The first one on the checkers wins. No words on screen.

![preview](preview.png)

**Used in:** "Red Light, Green Light… But It's a Staircase 🚦" (Marble Pop, made Dec 25 2026; 27.47 s, 824 frames, 1080×1920, 30 fps; Blue is caught in round 1, Orange in round 2, Green and Purple together in round 3, Pink in round 4 and Yellow one step from the finish in round 5; Blue comes back and wins). Verified on a 2-core cloud session: the full command took 6 min 12 s with other work sharing the cores (most of it tracing the set) and 3 min 7 s with the set cached. A contact sheet of the finished file was looked at: −13.0 LUFS, −1.7 dBFS peak. Nobody has listened to it yet.

## How it works
1. **The set** (`scene.py`): the top landing with a pad in each marble's colour, 13 rainbow steps, the checkered landing, and the traffic light. Every step, pad and lamp is its own object, so it can glow.
2. **The rounds** (`timeline.py`): `ROUNDS` has one digit per marble per beat (0 stays, 1 is a step, 2 is two), the length of each red and who hops once more. Marbles stay in their lanes, so they never collide.
3. **Light and sound** (`make_video.py`): each landing lights its step and plays a note of *La Cucaracha*, one note a beat, only on green. Red cuts the music and blushes the frame's edges; a caught marble gets a buzz, a red flash and a whoosh back.

## Files
| file | what |
|---|---|
| `scene.py` | the set's settings (steps, colours, light, camera, studio colour) and its mesh |
| `timeline.py` | the rounds → `timeline.json`, `marbles.npz`; `python3 timeline.py` prints the story |
| `make_video.py` | sound, glows, frames in two workers, mux at −13 LUFS, thumbnail; also `--stills`, `--thumb-frame`, `--remux` |
| `style.json` | the shipped values and the YouTube copy |

## Reuse
```bash
./setup.sh ball-sims
python3 timeline.py                            # who's caught where, and everyone's step after each green
python3 make_video.py --stills 100,390,612     # traces the set the first time
python3 make_video.py                          # -> build/1080x1920/Marble_Stairs_Red_Light_Green_Light.mp4 + thumbnail.png
```
**A new episode:** write new `ROUNDS` until `timeline.py` reads right. A new studio colour is `HUE`, `SAT`, `BRIGHT`. The copy is in `style.json`.

## Gotchas
- **Steps' glow whitens the marble standing on it** if it's strong: hits glow at 0.38 and the finale at 0.6.
- A caught marble has to be home before the next green: `BACK_S` plus `CAUGHT_AFTER` must fit in `red`.
- The game is the old playground one, with a traffic light; the set borrows nothing from any show.

## What it can't do
- No physics: hops, catches and flights are scripted, and marbles stay in their lanes.
- The set and camera don't move.

## Dependencies (tested)
- Python 3.13, numpy, scipy, Pillow, skia-python (the crown); gcc with OpenMP; ffmpeg with libx264 and AAC
- `../marble-raytrace-kit`, `../crown-icon`
- Linux x86-64, 2 cores
