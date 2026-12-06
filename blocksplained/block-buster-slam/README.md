# block-buster-slam: The Block Buster's summoning scene: five hand signs, a one-hand ground slam into a battle stance, and two armored wither skeleton horses summoned in smoke (6.4 s, 1080×1920, 30 fps, no words).

![preview](preview.png)

**Used in:** Bricksplained, Dec 6 2026, as a quick character scene for the Block Buster (`../block-buster`). GJ's direction: he gets down and slams a palm on the floor, getting ready for a battle stance, one-handed like his two summoning references; a bunch of hand signs first (his hand-sign chart); the slam summons two wither skeleton horses with glowing red and blue eyes, armored like his netherite-horse reference. Verified: stills of every beat, the full render (two halves in parallel, ~1.1–1.3 s a frame on 2 cores, about 4 min), `mix.py`; from a fresh clone, `get_assets.py`, five stills (pixel-identical to the working copy's), `render.mjs info` and `mix.py` (sample-identical).

What happens:
- **0–2.06 s, hand signs:** boar, dog, bird, monkey, ram (the summoning order), each snapping in with a clap and the enchanting table's glyphs rising pink round his hands; the camera cuts between two close angles and pushes in on the ram sign. The piston rides on his back so both hands are free.
- **2.06–2.32 s, the drop:** he crouches, winds his right hand up and drops onto one knee, slamming the palm down.
- **2.32 s, the slam:** a short flash and shake, a web of one-pixel cracks spreads from the palm (spokes and rings, like GJ's reference), the blocks round it pop up in a ripple, the game's block-breaking cracks, dust puffs, dirt and grass debris, the wind-burst gust and a shockwave ring; his left hand comes up as a fist guard.
- **2.42–2.8 s, the summon:** the cracks glow pink, two spokes run to pink summoning circles, then two clouds of the game's explosion puffs burst and the horses rear up out of them, land with a stomp and stand guard behind him, eyes glowing.

## Files
- `index.html`: the whole scene. Settings at the top: `T` (every beat), `C` (where the hands meet), `SLAM` (where the palm lands), `PINK`, `HORSE_SCALE`, `HORSES` (place, facing, eye colour, summon time, how high each rears).
  - **Hand signs:** `signs` holds each sign as where each palm sits (relative to `C`), which way the fingers point, which way the palm faces, and the finger curls. `goal()` turns that into a wrist target and hand orientation; `../block-buster`'s `armIK`, `handAim` and `curl` pose it. `SEQ` times them.
  - **The drop and stance:** `KB` keys his body height, lean, side tilt, hips, knees and head; the right hand's IK target is fixed on the ground, the left hand's guard is held in his torso's frame.
  - **The horses:** `makeHorse()` builds Minecraft's own horse model (`AbstractEquineModel`'s boxes, pivots and 30° neck and tail, read from the 26.3 client) with the skeleton horse texture tinted wither-black, a second, 0.1 px larger shell with the netherite horse armor (its gold trim darkened), and the eye pixels painted in the eye colour with an emissive map and a glow sprite.
  - **Effects:** `buildFX()` and `fx()`: glyphs, the crack web (a 16 px-per-block canvas drawn pixel by pixel as it spreads, plus an additive glow copy), the ripple (the ground is real instanced blocks), debris, dust, gust, ring, summoning circles, smoke, stomp dust, flash.
  - `shot()` holds the cameras; `cues` the sounds.
- `render.mjs`: `info` (sound cues), `stills`, `video`, `thumb`. It serves `blocksplained/` so the page can import `../block-buster/block_buster.js` and read `../mascots/assets/sussy_steve.png`.
- `mix.py`: the game's sounds at the cue times (claps, cloth, note-block hats and drums, a respawn-anchor charge, the mace's heavy ground smash, an explosion, a trident impact, dirt crunches, the wind burst, the trial spawner's ominous activation, the wither's spawn roar, skeleton-horse neighs, a horse landing and gallop, armor) and a synthesized sub thump under the slam and the summons; normalized to -14 LUFS, then soft-limited, so it lands at about -15 LUFS with peaks at -1.5 dBFS.
- `get_assets.py`: copies the textures and sounds from GJ's game files (never committed) and three.js r170.

## Reuse
```bash
python3 get_assets.py --jar 26_3.jar --index 34.json --objects objects.zip
node render.mjs stills 0.6,1.85,2.45,3.0,6.0
node render.mjs info && python3 mix.py
node render.mjs video 0 96 out/p1.mp4 & node render.mjs video 96 192 out/p2.mp4; wait
printf "file 'p1.mp4'\nfile 'p2.mp4'\n" > out/list.txt && ffmpeg -f concat -i out/list.txt -i out/mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -shortest out/block_buster_slam.mp4
```
A new sign: add it to `signs` (one hand; the other is mirrored unless given) and to `SEQ`. Other summons: swap `makeHorse()` for another model and keep the smoke and circles.

## Gotchas
- Hand-sign targets are in his standing body space: they assume he hasn't moved from the origin during the signs.
- The ripple lifts real ground blocks; it's switched off once the reveal shot starts so no block twitches in its foreground.
- The summon smoke is grey (`#cfcbd3`), not white, so bloom doesn't turn it into glowing blobs.
- The horses are dark by design; their shapes read thanks to the lifted bone tint (`20 + 0.36 l`). Darker, and they turn into silhouettes.
- The reveal is framed for the tall screen: the horses sit 3.9 blocks behind him and 2.2 to each side; wider and they leave the frame.

## What it can't do
- The fingers bend only towards the palm (no spreading), so the signs are close readings, not exact.
- The horses don't walk; they appear, rear, land and idle.

## Dependencies (tested)
Node 22 + Playwright + Chrome (SwiftShader), three.js 0.170.0, ffmpeg; Python 3 with numpy, soundfile, pyloudnorm.
