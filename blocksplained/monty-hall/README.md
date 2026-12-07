# monty-hall: The complete code behind "The Monty Hall Problem in Minecraft" (Bricksplained, Dec 2026; 78.5 s, 2,354 frames, 1080×1920, 30 fps), a three.js story Short in a Nether game show: Sussy Steve is wedged between two magma blocks, one of three doors hides the lever that frees him and two hide creepers, the Block Buster looms behind him with his piston, then hosts the game and blasts doors open with it, and Blockrates explains why you should always switch, with a wall of a hundred doors.

![preview](preview.png)

**Used in:** Bricksplained, Dec 6 2026, with GJ's ElevenLabs read ("cold, menacing"). GJ's brief: "another sussy Steve video… This time I give creative freedom", then "remember the piston and moaning", "piston creates stakes", "moans and grunts when he gets it wrong and the piston and end rod should be behind sussy Steve, blockbuster too if he's there" and "make sure sussy Steve is struggling and that it's visible… have some particles". Verified: stills of every shot, a pop check of every frame (no part of a character jumps inside a shot apart from the moves meant as fast: the Block Buster's piston strikes and blasts, and Steve's cheer when he's freed), the read's statement endings measured with Praat (three that rose fixed: "creepers", "so it's fifty-fifty", "another magma block"; the questions keep their rise), the full render as two halves (about 1.1 s a frame each on 2 cores, about 22 min), `mix.py` (−16.7 LUFS, −1 dBFS); from a fresh clone, `get_assets.py`, `narrate.py` (the draft voice), `render.mjs info`, stills and `mix.py`.

What happens (video seconds, on GJ's read):
- **0–7.0, the hook:** Sussy Steve, bent over and wedged at the hips between two glowing magma blocks, kicks, sweats and sizzles; the camera pulls back over his shoulder to the three numbered doors across a lava moat.
- **7.0–18.0, the stakes:** 1 LEVER vs 2 CREEPERS; "Pick a creeper, and he gets the piston.": a slow push-in on the Block Buster towering behind Steve, piston up (creeper = piston panel); it fires at Steve's back end on "piston" (shout, then GJ's low groan). Steve points at door 1 (STEVE'S PICK).
- **18.0–23.7, the host:** the Block Buster walks to the doors and blasts door 3 open with his piston: a hissing, swelling creeper (shout).
- **23.7–35.2, the deal:** KEEP 1 or SWITCH 2, the piston pointing at each door in turn; Steve shrugs at a "50/50?" thought; Blockrates walks on: ALWAYS SWITCH.
- **35.2–51.3, the odds:** 1/3 over each door, a 2/3 bracket over doors 2 and 3, door 3 shut and blasted again ("he always shows a creeper"), the bracket slides onto door 2.
- **51.3–53.4, what if he stays (in grey):** on "Staying wins one time in three", door 1 bursts open on a creeper (STAY), then a sticky piston with an end rod rises behind Steve and clunks into his back end three times (a grunt on each), and the Block Buster, standing behind it, slams it home with his own piston (shout, groan). A flash brings the colour back for "Switching wins two times in three" (STAY 1/3 vs SWITCH 2/3).
- **55.9–67.8, a hundred doors:** a purple "imagine" tint, a 20 × 5 wall of doors with Steve wedged in front, PICK on one door; the Block Buster blasts 98 doors open in a wave (piston after piston, a moan), leaving one other door shut; 1/100 vs 99/100.
- **67.8–73.3, the switch:** Steve points at door 2; the Block Buster blasts it open: the lever on a gold block ("Advancement Made! Always Switch"); the lever flips, the magma blocks sink, Steve pops upright and cheers (moan of relief); the title MONTY HALL PROBLEM.
- **73.3–78.5, the gag:** he walks forward straight onto another magma block in the floor, hops and flails (shout, moan) while the Block Buster facepalms.

All the time he's stuck, the struggle shows: `strug()` never drops under half strength (harder at the piston, the creeper and the ninety-eight doors), and he gives off pale sizzle smoke and embers where his hips touch the magma, sweat off his head and an angry particle every few seconds.

## Files
- `index.html`: the whole Short. Its parts, in order:
  - **Settings:** `DOOR_X` (`[2.4, 0, -2.4]`: door 1 is screen-left, because the cameras look down +z), `DOOR_Z`, `STUCK` (his hip pivot between the magma blocks), `BB_BEHIND`, `BB_DOORS`, `BLK_AT`, `W100` / `PICK100` / `SKIP100` (the hundred-door wall and the two doors left shut).
  - **Beats:** `at(phrase, n, end)` finds a phrase in `words.json`; `beats()` fills `B` (`L0`–`L17` line starts, `E0`–`E17` line ends and named words: `pick`, `piston`, `blasts`, `creeper1`, `deal`, `keep`, `switch1`, `fifty`, `always`, `onein3`, `shows`, `hundred`, `blasts2`, `ninety`, `switches`, `lever3`, `freeAt`, `magma2`…), so the picture follows whichever read is placed.
  - **World:** `buildStage()` (blackstone floor, netherrack and basalt walls, lava falls and a lava moat, crimson and warped doors in frames with numbered signs, alcoves with the creepers and the lever on a gold block, two magma blocks, a magma block in the floor, glowstone and soul lanterns; the trap is two single magma blocks, low enough that his whole upper body shows from behind), animated magma and lava (`animTex`), `makeCreeper()` from the game's 64×32 texture, `build100()`.
  - **Rigs:** `makePlayer`/`pose` (Steve and Blockrates), the Block Buster from `../block-buster/block_buster.js` with `addPistonArm`, `extend`, `armTo`, `standPose`.
  - **Over time:** `doorAng()` (every door: blasted open, shut again, blasted again), `updWorld()` (signs turning green or red, creeper hiss and swell, the lever, the sinking magma blocks, the hundred-door wave), `stuckPose()` + `armAct()` (wedged Steve: struggle, pointing, shrug, flinch), `freePose()` (upright, cheer, the walk onto the magma, hot hops), `poseBB()`, `poseBlk()`.
  - **What if he stays:** `makeBlockPiston()` (a sticky piston with an end rod, as in `../tax-evasion`), `updWrong()`, and wrappers round `updWorld`, `doorAng`, `poseBB`, `poseSteve` and `env` that take over inside `inWrong(t)` (from just before "staying" to just before "switching"): door 1 open, the piston clunking in (`clunkT`), the Block Buster's slam (`slamT`), Steve shoved and flinching, the grey grade and the two flashes.
  - **Clean motion:** `trap()` for walks, leg cycles from distance covered (`pathDist`), `strugPh()` integrates the kick rate, and when Steve is freed his root eases out of the stuck pose's place over 0.3 s instead of jumping.
  - **Look:** `env()` (hall vs hundred-door lighting, the purple tint, flashes, GUI dims), `camAt()` (every camera), particles (the struggle's sweat, sizzle and angry puffs, magma smoke and embers, door puffs, lever sparkles).
  - **Overlay:** the game's font, captions (1–3 words), `behindGUI`, `stakesGUI`, door labels, `dealGUI`, `thoughtGUI`, the ALWAYS SWITCH stamp, `oddsGUI`, `verdictGUI`, `hundredGUI`, name tags, the toast, the title; `buildCues()` (the sounds; GJ's moans only where Steve is stuck, hot or scared: the hook, the piston (GJ's low groan from `assets/sfx`), the creeper reveal, a creak while he decides it's fifty-fifty, grunts on every clunk of the wrong-door piston and a shout and the groan on the slam, the ninety-eight doors, his release and the last magma block); `window.DBG` for motion checks.
- `script.py`: the script (`LINES`: text, caption colours, pause after) and `SHOW` (Blockruh-teez → Blockrates).
- `narration/narrate.py`: the draft voice (`../../stickman-stories/ballhead-toon/voice.py` with `strict_endings.py`).
- `narration/phrases.json`: GJ's read split at its pauses (`check.py phrases`), with the recognizer's slips corrected ("Blocrati", "StevePix1").
- `narration/fix_el_endings.py`, `narration/place_sp.py`, `narration/place_read.py`, `narration/capwords.py`: GJ's ElevenLabs read placed on the script (as in `../tax-evasion`); `NUM` in `place_read.py` maps the recognizer's digits (1, 2, 3, 50, 100, 98) to the script's words.
- `mix.py`: voice + a note-block score in D minor at 120 BPM whose sections are placed from `words.json` (menace, a ticking clock, a game-show groove, a drive for the blasts, a sneaky pluck, bells, GUI chimes, a hush, the drive again, a bright ending, a stop for the gag) + the game's sounds (`out/cues.json`) + sub thumps under the piston, both blasts, the lever and the last magma block, limited at −1 dBFS.
- `render.mjs`: `info`, `stills`, `video`, `thumb`, and `pos` (rig and camera positions at given times, for framing).
- `motion_check.mjs`: the pop check (every frame where part of a character jumps more than 0.3 m, or the whole character more than 0.25 m, and whether the camera cut there).
- `get_assets.py`: the texture and sound lists of `../minecraft-inflation`, `../minecraft-gdp`, `../block-buster-slam` and `../fence-two-sum` plus this Short's Nether blocks, doors, lever, creeper, lava and sounds (fizz, lava pops, fuse, creeper, Nether doors, explosions, the Nether ambience), copied from GJ's game files (never committed), GJ's struggle sounds (from `../fence-two-sum/assets/sfx`, plus his low blocky groan in `assets/sfx`, whole and split in two), the skins from `../mascots/assets`, and three.js r170.

## Reuse
```bash
python get_assets.py --jar 26_3.jar --index 34.json --objects objects.zip
pip install pyloudnorm praat-parselmouth soundfile
python narration/narrate.py                            # the draft voice (Kokoro from ../../stickman-stories/ballhead-toon/get_voice.py, or KOKORO_DIR): out/vo.wav, words.json, caps.json, timing.json
# or GJ's read: split it at its pauses (once), fix rising statement endings, place it
python ../../shared/narration-check/check.py phrases el.wav --timeline tl.json --out narration/phrases.json
python narration/fix_el_endings.py el.wav el_fixed.wav <phrases that rise>
python narration/place_read.py el_fixed.wav
node render.mjs info && python mix.py
node motion_check.mjs
node render.mjs stills 1.0,14.5,21.5,26.5,33.5,46.0,52.4,61.5,69.5,76.5
node render.mjs video 0 1177 out/a.mp4 & node render.mjs video 1177 2354 out/b.mp4   # then concat and mux out/mix.wav
```
**Community post image** (Dec 7 2026): `node render.mjs post` writes `out/post.png`, 1080×1080, in colour, from the wrong-door moment: Sussy Steve wedged between the magma blocks with a sticky piston behind him and the Block Buster looming over him with his piston raised. The shipped image:
```bash
POST='{"t":51.68,"ext":1.05,"look":0.3,"hideBlk":1,"shut":1,"bb":[0.35,-4.45],"p":[1.5,2.3,4.4],"l":[0.05,1.75,-2.4],"fov":62,"y":290,"exp":1.8}' node render.mjs post
```
The `POST` keys are:
- `t`: the time
- `p`, `l`, `fov`: the camera
- `ext`: how far the piston is out
- `look`: Steve looking back, from 0 to 1
- `hideBlk`: hides Blockrates
- `shut`: keeps door 1 shut
- `bb`: moves the Block Buster
- `y`: the top of the crop
- `exp`: the exposure

A new puzzle: change `script.py`, the anchors in `beats()`, the doors and the GUI panels; the Nether stage, the stuck pose, the Block Buster's blasts and the motion helpers carry over.

**YouTube copy:** title "The Monty Hall Problem in Minecraft"; description "Three doors. One lever. Two creepers. Should Sussy Steve switch? 🚪 / The Monty Hall problem, explained in about a minute." + `#minecraft #montyhall #probability #math #bricksplained`; pinned comment "Would you have switched? 🤔"; thumbnail with no text.

## Gotchas
- **+x is screen-left:** the main cameras look down +z, so door 1 sits at x = +2.4. Mirror every x (doors, the Block Buster, Blockrates, cameras, pointing directions) together, or the doors read 3 2 1.
- **Anchors match the first time a phrase is said:** "lever", "blasts", "picks" and "always" come more than once, so `beats()` uses `at('blasts', 2)`, `at('always switch')`, `at('always shows')`, and finds the lever of line 15 by line number.
- **Keep him visible:** with 2-block pillars only his legs showed from behind; single blocks and cameras that centre him make the struggle read. Captions sit at about y 1470, so keep his body above them in the wide shots.
- **Cameras behind Steve meet the Block Buster:** he stands at `BB_BEHIND` until line 3 and is 3 m tall, so over-the-shoulder shots go high and far back (`render.mjs pos` tells you where everyone is).
- **The wrong-door shot looks down Steve's back from high in front:** from behind, the 3 m Block Buster fills the frame; from low in front, the magma blocks hide the piston. `PBACK` puts the rod's tip at his back end when fully out.
- **The magma light sits low and in front** (`[0, 0.45, 1.4]`): at head height it burned Steve's face white once the pillars became single blocks; the Dec 6 render still has that glow on his face.
- **The facepalm's hand direction passes through zero** if you lerp straight from down to up; it bulges forward on the way (`fpm`) so the IK arm doesn't flip.
- **Moans only where they mean something:** GJ asked for them on the stuck, hot and scared moments; add none under the math.

## What it can't do
- No real physics: the doors, the creepers and the hundred-door wave are keyed.
- The Block Buster teleports between his marks across cuts (behind Steve, the hundred-door wall, the doors); a shot that shows him walking needs its own `trap()` walk.
- The draft voice is offline Kokoro; the published read is GJ's ElevenLabs one (not committed), placed with `place_read.py`.
- The particles of one kind share a material, so they fade together rather than each on its own.

## Dependencies (tested)
three.js r170 (downloaded by `get_assets.py`), Google Chrome for Testing 158 with SwiftShader via Playwright, Node 22, Python 3.13 with numpy, scipy, soundfile, pyloudnorm, praat-parselmouth, kokoro-onnx (draft voice), ffmpeg 6. The game's textures and sounds come from GJ's own Minecraft files.
