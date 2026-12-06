# mascot-dance: A dance-trend clip in three.js where Sussy Steve (or any 64×64 skin) does GJ's reference routine on the beat under a streetlight at night (Dec 2026; 8.4 s, 252 frames, 1080×1920, 30 fps), ending on its opening pose so it loops.

![preview](preview.png)

The routine, on a 136 BPM grid (19 beats): a wide squat with his hands behind his head, bouncing on every beat; hands down to the chest; arms open into wings; a deep side swoop; a spring up into a V; the knee-up with hands on his head; a hop back into the wide stance for a groove (hip sway and dip on every beat); a hair flip with his right arm; one more groove beat, a V, and back into the hands-behind-head squat. The camera sits low and looks up, as in the reference, with a slow push that loops and a small zoom punch on the big hits.

**Used in:** GJ's request (Dec 6 2026) for Sussy Steve doing a dance trend from a screen recording of a "New Obsession" dance compilation, kept to 5–10 s. GJ added the sound himself and kept the clip as rendered (his finished file is 8.4 s, and its music beat-tracks at 136 BPM, the grid the moves are on). Verified: stills of every pose, a half-beat contact sheet, the full render as two halves (~0.96 s a frame each on 2 cores, about 2 min), the joined 8.4 s file, `thumb`, and `SKIN=../mascots/assets/blockrates.png` (Blockrates dances too).

## Files
- `index.html`: the whole clip. Settings at the top:
  - `SKIN` (or `?skin=`), `BPM`, `BEATS`, `ACCENTS` (camera punches), `CAM`.
  - `BASE` and `POSES`: the pose library, in skin pixels (16 px = 1 block). A pose sets the hip height and offset `P`, pelvis/torso/head rotations `PR`/`T`/`Hd`, foot targets `FL`/`FR` (root space), hand targets `HL`/`HR` (torso space, shoulders at [±6, 10, 0]), knee and elbow poles (where the joint points), and how much the hips `bounce` and `sway` on every beat.
  - `SEQ`: the routine as `[beat, pose, easing]`.
  - **Rig:** `makeDancer()` builds the player model from the skin with each arm and leg as a 12-segment box; `bendLimb()` bends it at the elbow (4 px below the shoulder pivot) or knee (6 px below the hip), rounded over ±1.6 px, and the sleeve/pants layer bends with it. `ik()` is a two-bone IK with a pole, so feet stay planted and hands land where the pose puts them.
  - **Layers:** `poseAt()` adds the beat dip (hips, head nod) and the sway (hips, torso counter-roll, shimmy, arm swing) to the keyed pose; `footAt()` lifts a foot in an arc when a key moves it more than 1.2 px.
  - **World:** every texture is drawn in code (asphalt, paint, curb, grass, leaves, bark, metal, lit windows, stars, a pixel moon), so it needs no game files.
  - **Lights:** a top spot with shadows, a light shaft and dust; a front key; pink and blue rims that pulse on the beat.
- `render.mjs`: `info`, `stills`, `sheet` (one frame per half beat), `video`, `thumb`; `SKIN=` swaps the skin.
- `serve.mjs`: a static server rooted at `blocksplained/`, so `../mascots/assets` is reachable.
- `get_three.py`: puts three.js r170 and its postprocessing modules in this folder (gitignored).

## Reuse
```bash
python3 get_three.py
node render.mjs sheet                                   # out/stills/sheet_*.jpg, check every half beat first
node render.mjs video 0 126 out/p1.mp4 & node render.mjs video 126 252 out/p2.mp4 & wait
printf "file 'p1.mp4'\nfile 'p2.mp4'\n" > out/list.txt
ffmpeg -f concat -safe 0 -i out/list.txt -c copy -movflags +faststart out/dance.mp4
THUMB='{"t":3.79}' node render.mjs thumb                # no-text thumbnail
SKIN=../mascots/assets/blockrates.png node render.mjs stills 1.77
```
A new trend: measure its tempo (`librosa.beat.beat_track` on the reference audio gave 136), set `BPM`, add poses to `POSES` and write the routine in `SEQ`. Frames = `BEATS × 60 / BPM × 30`.

The clip has no sound. Add the trend's sound in the Shorts editor (or Remix → Use this sound on the original), which also puts the Short on the sound's page. Beat 0 is at 0:00.

## Gotchas
- Minecraft arms are short (10 px from the shoulder pivot): hands can't reach the top of the head or cross above it. "Hands behind head" is hands at the back of the head with the elbows out, and "arms crossed overhead" reads as a V.
- Wide poses set the camera distance: the wings pose spans about 2.1 blocks, so in the 9:16 frame the camera stays at least 5.4 blocks away.
- Big torso rolls push him toward the frame edge: keep the swoop's hip shift at 1.5 px or less.
- Light intensities are physical (candela, decay 1.5): the first test at 260 blew out the white outfit; 40–46 is right at 6–7 blocks.
- A foot only stays planted if the leg (12 px) can reach it from the hip; a higher hip lifts it off the ground, which is how the hops work.
- Holes in the skin's overlay layer show the base layer when a limb bends: Sussy Steve's thighs show pink on the knee-up. That's in his skin.

## What it can't do
- No sound, captions or face animation (he keeps his skin's own face).
- The torso is rigid (no bend at the waist), and the hands are the ends of the arm boxes.
- One dancer; more need another `makeDancer()` and their own routine.

## Dependencies (tested)
Node 22, Playwright with Chrome (SwiftShader WebGL), three.js 0.170.0 (npm), ffmpeg; Python 3 for `get_three.py`.
