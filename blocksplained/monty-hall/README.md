# monty-hall: The complete code behind "The Monty Hall Problem in Minecraft" (Bricksplained, Dec 2026; 82.8 s on the draft voice, 1080×1920, 30 fps), a three.js story Short in a Nether game show: Sussy Steve is wedged between two magma blocks, one of three doors hides the lever that frees him and two hide creepers, the Block Buster looms behind him with his piston, then hosts the game and blasts doors open with it, and Blockrates explains why you should always switch, with a wall of a hundred doors.

![preview](preview.png)

**Used in:** Bricksplained, Dec 6 2026. GJ's brief: "another sussy Steve video… This time I give creative freedom", then "remember the piston and moaning", "piston creates stakes", for the stakes line "if he can't get out, he gets the piston", and "moans and grunts when he gets it wrong and the piston and end rod should be behind sussy Steve, blockbuster too if he's there". Verified: stills of every shot, a pop check of every frame (no part of a character jumps inside a shot apart from the moves meant as fast: the Block Buster's piston strikes and blasts, and Steve's cheer when he's freed), the full render with the draft voice as two halves (about 1.2 s a frame each on 2 cores, about 25 min, then the wrong-door span re-rendered and spliced in), `mix.py` (−15.9 LUFS, −1 dBFS); from a fresh clone, `get_assets.py`, `narrate.py` (the same `words.json`, byte for byte), `render.mjs info`, stills and `mix.py`.

What happens (video seconds, on the draft voice):
- **0–6.3, the hook:** Sussy Steve, bent over and wedged at the hips between two glowing magma pillars, kicks and sweats; the camera pulls back over his shoulder to the three numbered doors across a lava moat.
- **6.3–19.2, the stakes:** 1 LEVER vs 2 CREEPERS; "Pick a creeper, and he can't get out. And if he can't get out, he gets the piston.": a slow push-in on the Block Buster towering behind Steve, piston up (creeper = piston panel); it fires at Steve's back end on "piston" (shout and moan). Steve points at door 1 (STEVE'S PICK).
- **19.2–25.9, the host:** the Block Buster walks to the doors and blasts door 3 open with his piston: a hissing, swelling creeper (moan).
- **25.9–35.1, the deal:** KEEP 1 or SWITCH 2, the piston pointing at each door in turn; Steve shrugs at a "50/50?" thought.
- **35.1–55.8, Blockrates** walks on: ALWAYS SWITCH stamp; 1/3 over each door, a 2/3 bracket over doors 2 and 3, door 3 shut and blasted again ("he always shows a creeper"), the bracket slides onto door 2.
- **55.8–58.0, what if he stays (in grey):** on "Staying wins one time in three", door 1 bursts open on a creeper (STAY), then a sticky piston with an end rod rises behind Steve and clunks into his back end three times (a grunt on each), and the Block Buster, standing behind it, slams it home with his own piston (shout, moan). GJ: when he gets it wrong, moans and grunts, with the piston and end rod behind him and the Block Buster too. A flash brings the colour back for "Switching wins two times in three" (STAY 1/3 vs SWITCH 2/3).
- **60.5–73.1, a hundred doors:** a purple "imagine" tint, a 20 × 5 wall of doors with Steve wedged in front, PICK on one door; the Block Buster blasts 98 doors open in a wave (piston after piston, a moan), leaving one other door shut; 1/100 vs 99/100.
- **73.1–78.7, the switch:** Steve points at door 2; the Block Buster blasts it open: the lever on a gold block ("Advancement Made! Always Switch"); the lever flips, the magma pillars sink, Steve pops upright and cheers (moan of relief); the title MONTY HALL PROBLEM.
- **78.7–82.8, the gag:** he walks forward straight onto another magma block in the floor, hops and flails (shout, moan) while the Block Buster facepalms.

## Files
- `index.html`: the whole Short. Its parts, in order:
  - **Settings:** `DOOR_X` (`[2.4, 0, -2.4]`: door 1 is screen-left, because the cameras look down +z), `DOOR_Z`, `STUCK` (his hip pivot between the pillars), `BB_BEHIND`, `BB_DOORS`, `BLK_AT`, `W100` / `PICK100` / `SKIP100` (the hundred-door wall and the two doors left shut).
  - **Beats:** `at(phrase, n, end)` finds a phrase in `words.json`; `beats()` fills `B` (`L0`–`L17` line starts, `E0`–`E17` line ends and named words: `pick`, `piston`, `blasts`, `creeper1`, `deal`, `keep`, `switch1`, `fifty`, `always`, `onein3`, `shows`, `hundred`, `blasts2`, `ninety`, `switches`, `lever3`, `freeAt`, `magma2`…), so the picture follows whichever read is placed.
  - **World:** `buildStage()` (blackstone floor, netherrack and basalt walls, lava falls and a lava moat, crimson and warped doors in frames with numbered signs, alcoves with the creepers and the lever on a gold block, two magma pillars, a magma block in the floor, glowstone and soul lanterns), animated magma and lava (`animTex`), `makeCreeper()` from the game's 64×32 texture, `build100()`.
  - **Rigs:** `makePlayer`/`pose` (Steve and Blockrates), the Block Buster from `../block-buster/block_buster.js` with `addPistonArm`, `extend`, `armTo`, `standPose`.
  - **Over time:** `doorAng()` (every door: blasted open, shut again, blasted again), `updWorld()` (signs turning green or red, creeper hiss and swell, the lever, the sinking pillars, the hundred-door wave), `stuckPose()` + `armAct()` (wedged Steve: struggle, pointing, shrug, flinch), `freePose()` (upright, cheer, the walk onto the magma, hot hops), `poseBB()`, `poseBlk()`.
  - **What if he stays:** `makeBlockPiston()` (a sticky piston with an end rod, as in `../tax-evasion`), `updWrong()`, and wrappers round `updWorld`, `doorAng`, `poseBB`, `poseSteve` and `env` that take over inside `inWrong(t)` (from just before "staying" to just before "switching"): door 1 open, the piston clunking in (`clunkT`), the Block Buster's slam (`slamT`), Steve shoved and flinching, the grey grade and the two flashes.
  - **Clean motion:** `trap()` for walks, leg cycles from distance covered (`pathDist`), `strugPh()` integrates the kick rate, and when Steve is freed his root eases out of the stuck pose's place over 0.3 s instead of jumping.
  - **Look:** `env()` (hall vs hundred-door lighting, the purple tint, flashes, GUI dims), `camAt()` (every camera), particles (sweat, magma smoke, door puffs, lever sparkles).
  - **Overlay:** the game's font, captions (1–3 words), `behindGUI`, `stakesGUI`, door labels, `dealGUI`, `thoughtGUI`, the ALWAYS SWITCH stamp, `oddsGUI`, `verdictGUI`, `hundredGUI`, name tags, the toast, the title; `buildCues()` (the sounds; GJ's moans only where Steve is stuck, hot or scared: the hook, "he can't get out" and the piston, the creeper reveal, a creak while he decides it's fifty-fifty, grunts on every clunk of the wrong-door piston and a shout and moan on the slam, the ninety-eight doors, his release and the last magma block); `window.DBG` for motion checks.
- `script.py`: the script (`LINES`: text, caption colours, pause after) and `SHOW` (Blockruh-teez → Blockrates).
- `narration/narrate.py`: the draft voice (`../../stickman-stories/ballhead-toon/voice.py` with `strict_endings.py`).
- `narration/fix_el_endings.py`, `narration/place_sp.py`, `narration/place_read.py`, `narration/capwords.py`: GJ's ElevenLabs read placed on the script (as in `../tax-evasion`); `NUM` in `place_read.py` maps the recognizer's digits (1, 2, 3, 50, 100, 98) to the script's words.
- `mix.py`: voice + a note-block score in D minor at 120 BPM whose sections are placed from `words.json` (menace, a ticking clock, a game-show groove, a drive for the blasts, a sneaky pluck, bells, GUI chimes, a hush, the drive again, a bright ending, a stop for the gag) + the game's sounds (`out/cues.json`) + sub thumps under the piston, both blasts, the lever and the last magma block, limited at −1 dBFS.
- `render.mjs`: `info`, `stills`, `video`, `thumb`, and `pos` (rig and camera positions at given times, for framing).
- `motion_check.mjs`: the pop check (every frame where part of a character jumps more than 0.3 m, or the whole character more than 0.25 m, and whether the camera cut there).
- `get_assets.py`: the texture and sound lists of `../minecraft-inflation`, `../minecraft-gdp`, `../block-buster-slam` and `../fence-two-sum` plus this Short's Nether blocks, doors, lever, creeper, lava and sounds (fizz, lava pops, fuse, creeper, Nether doors, explosions, the Nether ambience), copied from GJ's game files (never committed), GJ's struggle sounds, the skins from `../mascots/assets`, and three.js r170.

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
node render.mjs stills 1.0,13.0,22.5,26.0,33.5,47.5,66.0,72.5,76.5,80.5
node render.mjs video 0 1242 out/a.mp4 & node render.mjs video 1242 2483 out/b.mp4   # then concat and mux out/mix.wav
```
A new puzzle: change `script.py`, the anchors in `beats()`, the doors and the GUI panels; the Nether stage, the stuck pose, the Block Buster's blasts and the motion helpers carry over.

**YouTube copy:** title "The Monty Hall Problem in Minecraft"; description "Three doors. One lever. Two creepers. Should Sussy Steve switch? 🚪 / The Monty Hall problem, explained in about a minute." + `#minecraft #montyhall #probability #math #bricksplained`; pinned comment "Would you have switched? 🤔"; thumbnail with no text.

## Gotchas
- **+x is screen-left:** the main cameras look down +z, so door 1 sits at x = +2.4. Mirror every x (doors, the Block Buster, Blockrates, cameras, pointing directions) together, or the doors read 3 2 1.
- **Anchors match the first time a phrase is said:** "lever", "blasts", "picks" and "always" come more than once, so `beats()` uses `at('blasts', 2)`, `at('always switch')`, `at('always shows')`, and finds the lever of line 15 by line number.
- **Cameras behind Steve meet the Block Buster:** he stands at `BB_BEHIND` until line 3 and is 3 m tall, so over-the-shoulder shots go high and far back (`render.mjs pos` tells you where everyone is).
- **The wrong-door shot looks down Steve's back from high in front:** from behind, the 3 m Block Buster fills the frame; from low in front, the magma pillars hide the piston. `PBACK` puts the rod's tip at his back end when fully out.
- **The facepalm's hand direction passes through zero** if you lerp straight from down to up; it bulges forward on the way (`fpm`) so the IK arm doesn't flip.
- **Moans only where they mean something:** GJ asked for them on the stuck, hot and scared moments; add none under the math.

## What it can't do
- No real physics: the doors, the creepers and the hundred-door wave are keyed.
- The Block Buster teleports between his marks across cuts (behind Steve, the hundred-door wall, the doors); a shot that shows him walking needs its own `trap()` walk.
- The draft voice is offline Kokoro; the published read is GJ's ElevenLabs one, placed with `place_read.py`.

## Dependencies (tested)
three.js r170 (downloaded by `get_assets.py`), Google Chrome for Testing 158 with SwiftShader via Playwright, Node 22, Python 3.13 with numpy, scipy, soundfile, pyloudnorm, praat-parselmouth, kokoro-onnx (draft voice), ffmpeg 6. The game's textures and sounds come from GJ's own Minecraft files.
