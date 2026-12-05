# washing-machine-puzzle: The complete code behind "The Burning Rope Puzzle in Minecraft", the fourth Blocksplained Short (Dec 2026; 54.2 s, 1,626 frames, 1080×1920, 30 fps), a three.js story Short in which Sussy Steve is stuck head-first in a washing machine and Blockrates helps him solve a Green Book brain teaser.

![preview](preview.png)

Sussy Steve is stuck! The Short opens inside the drum on his face, then cuts outside to his legs kicking out of the door. A sepia "Earlier..." flashback shows him diving in. The washer's display flashes and a book screen gives the puzzle: two ropes each burn for an hour, unevenly; time 45 minutes. His wrong guess (burn 3/4 of a rope) burns against a clock HUD to 50 min and a red X. The drum fills with water, Blockrates walks over and gives two hints in chat, and the ropes show both: both ends meet at 30 min (off-centre, because the rope is uneven), then the full answer (rope 1 both ends + rope 2 one end; light rope 2's other end at 30; it ends at 45). A gush of water shoots Steve out, with an "Advancement Made! Brain Teaser Solved" toast and a ROPE PUZZLE title.

**Used in:** Blocksplained, Dec 5 2026. The first story-style Blocksplained Short (the mascots act it out) instead of an explainer. GJ's direction: start on "Sussy Steve is stuck!", Steve stuck like a real photo (legs out of a front-loader, Blockrates outside), a scene from inside the machine at the start, visuals elaborate and expressive. Verified: full render as two halves (~0.86 s a frame each on 2 cores, ~12 min), stills of every shot, `mix.py` (−16.9 LUFS, −1 dBFS), GJ's ElevenLabs read placed with every line's text checked by `shared/narration-check say`.

## Files
- `index.html`: the whole Short. Settings at the top: `DOOR`, `RACK`/`ROPEX`/rope heights, `WIPES`, shot cuts `T`, rope lighting times `WRONG`/`HINT`/`ANS`.
  - **Puzzle maths:** `tau(s)` is the uneven burn time from the bottom; `ropeState()` gives each rope's burnt intervals and flame fronts at any time; `clockMin()` the minutes. Fronts meet where `tau = 1/2`, not at the middle.
  - **Store:** `buildStore()` (washer fronts drawn pixel by pixel in `washerFront()`, open door with a hole, drum, water box, puddle, display, rope rack); `buildRopes()`/`updRopes()` (56 instanced segments per rope, char near fronts, fire sprites from `block/fire_0`, point lights).
  - **Cast:** `poseSteve()` (flashback run + dive, stuck pose = root pitched −90° with yaw π so the face points down, frantic kicking, escape arc and landing), `poseBlk()` (walk in, hint gestures, flint and steel).
  - **GUI:** `book()`, `timerHUD()`, `chat()`, `redX()`, `toast()`, `tags()`, `earlier()`.
  - **Time warp:** `warp.json` maps video time to the animation's own (Kokoro-scratch) time, line start and end anchors, so the whole animation follows GJ's read. Captions use real time (from `caps.json`).
- `get_assets.py`: game textures and sounds (adds washer, rope, book, bubble, splash, fire, iron-door and splash sounds) plus the two mascot skins from `../mascots/assets/`.
- `narration/narrate.py`: the 15-line script and offline scratch voice (word times used for the warp). `narration/place_sp.py`: spans of GJ's read per line.
- `place_elevenlabs.py`: places GJ's read at its natural pacing (+0.3 s) and writes `out/vo_el.wav`, `out/words_el.json` and `caps.json`.
- `mix.py`: voice + note-block soundtrack + cues, all mapped through `warp.json`.

## Reuse
```bash
./setup.sh stickman-stories; pip install librosa pyloudnorm praat-parselmouth onnx
python get_assets.py --jar 26_3.jar --index 34.json --objects objects.zip
python narration/narrate.py                       # scratch voice + out/narration/words.json
ffmpeg -i el.mp3 -ac 1 -ar 48000 el/el.wav; python place_elevenlabs.py el/el.wav --pauses   # refill narration/place_sp.py
python narration/fix_el_endings.py el/el.wav el/el_fixed.wav 1,11,12   # only lines that rise
python place_elevenlabs.py el/el_fixed.wav        # then rebuild warp.json (line start/end of words.json vs out/words_el.json)
node render.mjs info && VO=out/vo_el.wav python mix.py
node render.mjs video 0 813 out/p1.mp4 & node render.mjs video 813 1626 out/p2.mp4   # concat + mux out/mix.wav
THUMB='{"t":28.0,"pos":[1.7,1.5,2.6],"tgt":[-0.9,1.1,-1.3],"fov":60}' node render.mjs thumb
```
**YouTube copy:** title "The Burning Rope Puzzle in Minecraft"; description "Can you time 45 minutes with two uneven ropes? 🔥 / A classic brain teaser, explained in under a minute." + `#minecraft #brainteaser #puzzle #blocksplained`; pinned comment "Could you have gotten Steve out without Blockrates' hints? 🧺".

## Gotchas
- **Inside the drum** there is only ~1.2 blocks to the back cap: the shot turns Steve's head (`hp −1.45`) toward a camera at the cap with a 86–92° lens.
- **Fire lights blow out** the white washers: rope point lights stay at 1.6 and the fire sprite colour near 1.
- **Rope shots** need the camera ~4.4 blocks back with fov 46 or the rack posts fill the frame.
- **ElevenLabs reads run long:** place them at natural pacing and warp the animation rather than squeezing the voice onto old beats.
- The scratch voice's `narrate.py` must be rerun before building `warp.json` (it supplies the old-time anchors).

## What it can't do
- No lip sync or faces that change; the drum doesn't spin while Steve is in it.
- Flames on two ends of one rope are lit at once by Blockrates standing in one place.

## Dependencies (tested)
Node 22 + Playwright + Chrome (SwiftShader), three.js 0.170.0, ffmpeg; Python 3.13 with numpy, scipy, soundfile, pyloudnorm, librosa, praat-parselmouth; offline narrator from `../../stickman-stories/ballhead-toon`.
