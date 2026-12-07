# minecraft-shinobi-fight

A 13.5-second 16:9 Minecraft ninja fight in Blender (bpy 5.3, Cycles). Shinobi Steve (green vest, headband, kunai) fights Akatsuki Steve (black cloak with red clouds, red eyes, karambit) in a grassy valley at dusk:
- **Taijutsu:** a blade clash and lock, a spinning sweep, an aerial spin kick, a 3-hit karambit combo, a palm strike that launches him, backflips.
- **Jutsu with hand signs:** an earth wall shattered by a fire ball, a water dragon that lightning runs through, a kunai block of the lightning hand, thrown kunai deflected, a line of earth spikes.
- **Summoning:** a giant toad vs a fire wolf that collide.
- **Finale:** a slow-motion mid-air clash, then a water dragon and a fire dragon meet in a steam blast, and the two are left facing off.

![preview](preview.png)

**Used in:** GJ's "prompt comparison" Minecraft test, the follow-up to Steve vs Creeper (Dec 6 2026; 405 frames, 1280×720, 30 fps, with the game's own sounds). Built and rendered from this folder with GJ's `26.3` client jar, `objects.zip` and asset index `34.json` on a 2-core cloud session. Not run on GJ's Mac.

## Files
- `make_video.py`: one command for everything below; `STILLS=...` renders only those frames.
- `get_assets.py`: copies the textures from the jar and about 150 sounds from `objects` (looked up by name in the asset index, read by hash) into `build/`. It also paints the two fighters' skins over Steve's own 64×64 skin (`shinobi.png`, `akatsuki.png`).
- `build_scene.py`: builds everything from code and saves `build/scene.blend`. It holds:
  - `Fighter`: Steve's rig (elbows, knees, hips that flip) with `P(frame, ...)` and `pose(frame, preset, ...)`. Spins and flips never unwind, because each new key takes the nearest equal angle.
  - `POSES` (rest, stance, crouch, sign, run, guard, tuck) and `SIGNS`, one hand pose per seal (tiger, serpent, dog, ram, horse, bird, boar, monkey, ox, hare). `signs()` plays a list of them with a chakra glow at the hands.
  - pixel weapons from character grids (`vox`, `KUNAI`, `KARAMBIT`)
  - jutsu builders:
    - `dragon()`: a block dragon that follows a spline, then bursts from head to tail into droplets and steam, or into fire
    - `fireball()`, `bolts()` (flickering lightning between any points per frame), `earth_wall()` + `shatter()`, `spikes()`, `crack_web()`
    - `smoke_burst()`, `fire_burst()`, `sparks()`, `debris()`, `dust_ring()`, `flash()`
  - `toad()` and `wolf()` summons, 16 cameras with shakes, and `EVENTS`, the sound cues
- `render.py`: renders `build/frames/fNNNN.png`, skipping finished frames; `render.py 1-405 -1` walks backwards so two copies share the work.
- `mix_audio.py`: places every sound cue from `build/events.json`.

## Reuse
```bash
pip install bpy==5.3.0 pillow
J=/path/to/26.3.jar; O=/path/to/objects.zip; I=/path/to/34.json
STILLS=41,139,186,336,384 SCALE=40 python3 make_video.py $J $O $I    # stills first (~3 s each at 40 %)
python3 make_video.py $J $O $I                                         # full video, about 2.5 h on 2 cores
```
A new fight is new `P`/`pose`/`signs` keys and new jutsu calls in the CHOREOGRAPHY section. A new skin is another painted copy in `get_assets.py`.

## Gotchas
- Glow materials under AgX: anything emissive and saturated that is also lit (base colour + specular) turns salmon-pink at dusk. `glow_mat` makes opaque glows emission-only. Keep fire emission around 1.
- Flash sprites wash out the whole frame above about 2 strength at 3 units wide; `flash()` halves the size it is given.
- Steam and summon smoke should live under about 25 frames or the next shot is grey.
- Grass tufts are kept out of the strip in front of the side cameras, or they fill the foreground.
- Lightning keys use CONSTANT interpolation so it flickers; everything else is Bezier.

## What it can't do
- One fight at 16:9 only; no music, no voice and no lip-sync.
- Hands are boxes, so the seals are told apart by arm angles and a glow, not fingers.
- The summons are simple box creatures with no rig beyond legs, a head and a tail.

## Dependencies (tested)
Python 3, bpy 5.3.0 (Cycles, OpenImageDenoise), Pillow, ffmpeg 6+ with libx264; Minecraft Java 26.3 client jar, `objects` and asset index 34.
