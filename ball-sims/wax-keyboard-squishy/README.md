# wax-keyboard-squishy

One command for a 3D wax keyboard squishy Short: a 60%-style keyboard squishy (mint keycaps, dark-chocolate modifier keys, a tan waffle-textured case) on a white desk, after GJ's reference screen recording of a real one. Invisible pads press the keys one by one, slowly at first and then in quicker runs, and the space bar last. Each key dents into a crater and bulges a little at the sides. Its wax shell cracks into Voronoi plates (about 6 on a mint key and 11 on a dark key, so dark keys crack finer, like the reference) that pull apart, tilt and sink. Glossy teal goo bulges up through the cracks. The sound is GJ's own crackle clips from `../butter-squishy/assets/sounds` plus that Short's quiet felt piano. No words on screen.

![preview](preview.png)

**Used in:** GJ's wax keyboard squishy Short (Dec 2026; 22 s, 660 frames, 1080×1920, 30 fps, 16 spp). Every frame came from this code on 2 cloud cores, including a full 270×480 draft run of the whole pipeline (6 min).

## Files
- `settings.py`: layout rows (`ROWS`: width in key units, `M` mint / `D` dark), key size and taper, plate counts, crack gap / tilt / goo ooze, press depth and timing, camera, `RES`, `SPP`, `KB_BUILD` and `DURATION` from the environment
- `keys.py` (numpy only): each key's surface on a 1 mm grid (rounded, tapered box), shell faces cut into Voronoi plates with smoothed crack lines, `Key.pose(tau)`: goo vertices plus every plate's thick shell `tau` seconds into its press, and `crack_times()` for the sound
- `choreo.py`: the press order (`ORDER`, key indices row by row from the back), pacing and the final space-bar press
- `scene.py`: Blender: desk, case (boolean key well, procedural diagonal-waffle bump), goo and wax materials, key objects with per-corner custom normals, three area lights, camera with DOF
- `render.py`: `--plate` renders the full frame with every key intact; `--part i/2` renders, for each frame, only the boxes around the keys that are moving (overlapping boxes merged), so a frame costs seconds, not minutes
- `comp.py`: pastes the boxes onto the plate **in frame order** with feathered edges, so a finished key keeps its cracked look
- `audio.py`: crack clips on each plate's crack time, a crackle slice under each press, felt piano, −27 LUFS
- `encode.py`: mp4 with sound, and `thumb.png` (frame `THUMB_FRAME`, no text)
- `make_video.sh`: everything in order

## Reuse
```bash
./setup.sh ball-sims --bpy                 # from the repo root, once
./make_video.sh                            # ~1 h 45 min on 2 cores (estimate, about 15 s a frame)
KB_BUILD=/tmp/d RES=270x480 SPP=4 ./make_video.sh   # whole-pipeline draft in ~6 min
python3 render.py --still 330 s.png --threads 2      # one full frame to look at
```
- Another squishy keyboard: change `ROWS`, the colours in `scene.materials()` and `ORDER` in `choreo.py`.
- Another object made of squishy blocks (chocolate bar, tiles): `Key` is any rounded box; change its size and the layout.
- Delete `build/crops` after changing anything; render.py skips frames that already have a `.json`.

**YouTube copy:**
- Title: `Squishing a Wax Keyboard Squishy ⌨️`
- Description: `A mint and chocolate keyboard squishy with a crunchy wax shell, cracked one key at a time ⌨️` / `Which key was the most satisfying? 👇` / `Made with Blender` / `#asmr #satisfying #squishy #keyboard`

## Gotchas
- The crop trick needs every change to be inside a moving key's box. Anything that moves outside (a shadow, a falling piece) would get stuck in the composite, so plates never leave their key.
- The plate and crops must use the same `SPP` and seed, or the boxes show as patches. Delete `crops/plate.png` when `SPP` changes.
- Side bulge (`BULGE`) above ~0.25 pushes keys into their neighbours (the gap is 1.9 mm).
- Crack edges follow the 1 mm grid; `SMOOTH_ITERS` smooths them along the crack (junctions fixed) so they aren't stepped.

## What it can't do
- No hands, and the pads have no shadow. Plates never fall off or pile up, and the goo is not a fluid: it only bulges along the cracks.
- The camera can't move, because the composite assumes a fixed view.

## Dependencies (tested)
- Blender 5.3.0 as a Python module (bpy), Python 3.13
- numpy, scipy, Pillow, soundfile, pedalboard, pyloudnorm, ffmpeg
- `../butter-squishy/audio.py` and `../butter-squishy/assets/sounds` (GJ's clips)
