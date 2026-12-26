# marble-ride-cam (complete video)

Marble cam: the camera rides down a long rainbow staircase in the clouds with one gold marble. It starts beside it, chases it from behind, circles it in the spiral, looks back up at everybody who joined, and lifts over a bowl of 210 marbles at the end. Every hop is one note of Offenbach's Can-can and it keeps getting faster. No words on screen, no Blender: it uses the moving-camera ray tracer of `../marble-christmas-special`.

![preview](preview.png)

**Used in:** "Ride the Rainbow Stairs WITH the Marble 🌈☁️" (Marble Pop, made Dec 25 2026; 22.43 s, 673 frames, 1080×1920, 30 fps, 64 steps, 22 riders). Verified on a 2-core cloud session: `render` plus `thumb` took 4 min 18 s, over a minute of it baking the light. Stills, then a contact sheet of the finished file, were looked at: −13.1 LUFS, −3.8 dBFS peak. The camera turns at most 131° a second. Nobody has listened to it yet.

## Files
| file | what |
|---|---|
| `ride.py` | everything: settings, path, riders, bowl physics, camera, sound, render |
| `style.json` | the shipped values and the YouTube copy |

## Reuse
```bash
apt-get update && apt-get install -y ispc libembree-dev libtbb-dev     # once per session
bash ../marble-christmas-special/build.sh
python3 ride.py pv 1,150,340,490     # stills -> build/tmp/ride.png
python3 ride.py audio                # sound only
python3 ride.py render               # -> build/out/final/ride.mp4
python3 ride.py thumb                # -> build/thumbnail.png
```
- **A new route:** `TURN` is how much the path turns at each step, in degrees. `N` steps need `N` notes in `TUNE`.
- **A new camera:** each `CAM` key is a beat, an offset from the gold marble (along the path, to the side, up), how far ahead it looks and the field of view. Keys are eased, so three or four beats between two is enough.
- **Who joins:** `JOIN` lists a beat and how many steps ahead (+) or behind (−) of the gold marble.

## Gotchas
- **Riders behind the gold marble fill the frame** while the camera chases it from behind. They join only once it swings round (beat 30 on). The script prints how close a rider gets to the lens; under about 0.6 m it blocks the picture.
- **A low chase camera sees only the steps' tops.** It needs to be about 2 m up to see the staircase curve ahead.
- Preview frames count from 1.
- Clouds are kept away from the camera's whole path, so a new route needs no hand placing.

## What it can't do
- The riders follow scripted hops; only the bowl is physics.
- Riders are never checked against each other: keep their places in `JOIN` different.

## Dependencies (tested)
- Python 3.13, numpy, scipy; ispc, Embree and TBB; gcc; ffmpeg
- `../marble-christmas-special`, `../marble-raytrace-kit` (bells)
- Linux x86-64, 2 cores
