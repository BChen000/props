# tax-evasion: The complete code behind "Tax Fraud in Minecraft" (Bricksplained, Dec 2026; 66.9 s, 2,008 frames, 1080×1920, 30 fps), a three.js explainer Short that opens on Sussy Steve dancing in an emerald shower ("Sussy Steve just committed tax fraud!"), explains taxes, fraud, evasion and avoidance in a cherry-blossom village, and ends with him wedged in the iron bars at sunrise, pistons pushing at him from behind, paying every last emerald to the Block Buster.

![preview](preview.png)

**Used in:** Bricksplained, Dec 6 2026. GJ's direction: the hook is Sussy Steve committing tax evasion, then the concept explained around it, using the Sussy Steve dance from `../mascot-dance`; then "sussy Steve just committed tax fraud, and if he doesn't pay up he gets the piston… you need to create stakes"; when Steve gets stuck between the iron bars, "we should see the pistons as a consequence", and "the pistons should be extended and coming toward from behind not in front of him". He asked for clean animation, dynamic movement and expressive movements, especially the part of the dance where he moves left and right, which he wanted at the start. He also asked for more of his moans at the start and in the middle (the ones at the end were "timed and used perfectly"), then placed them: whenever tax fraud is mentioned (the hook too), on "he gets the piston", on fraud and evasion and on the numbers that don't match, and not at random places such as the trade or paying the villagers. And he asked for an end rod on the pistons when they extend. GJ voiced the script in ElevenLabs (Blockrates spelled Blockruh-teez). Verified: stills of every shot, a pop check of every frame (no part of a character jumps inside a shot, apart from the fast moves meant as fast: the Block Buster's swings and the dive into the bars), the full render as two halves (about 1.4 s a frame each on 2 cores, about 25 min), `mix.py` (−16.6 LUFS, −1 dBFS); from a fresh clone, `get_assets.py`, `fix_el_endings.py` and `place_read.py` on GJ's read, `render.mjs info`, stills and `mix.py`.

What happens (video seconds, on GJ's read):
- **0–2.9, the hook:** Sussy Steve does `../mascot-dance`'s routine at 136 BPM in the village square while emeralds rain down, starting at its side-to-side groove (beat 10, `HOOK_BEAT`), then the shoulder flip, the groove again and the rise: "Sussy Steve just committed tax fraud!"
- **2.9–6.3, the stakes:** outside the iron bars at sunset, the Block Buster in silhouette raises his piston; PAY BY SUNRISE; it fires at the camera on "piston".
- **6.3–17.7, the tax:** Steve trades diamonds at the toolsmith's stall (the game's trade screen: 2 diamonds → 60 emeralds); one emerald out of every ten (the tax row) drops into the village tax chest; what it pays for: an iron golem walking at the camera, the lanterns, the paths.
- **17.7–25.5, the cheat:** 6 OWED; inside his house, his book says he earned 20 while 40 emeralds pour through a trapdoor into a chest under the floor; he pays two (PAID 2 of 6) and does a little groove.
- **25.5–37.8, the words:** cards with stamps: FRAUD (lying), EVASION (hiding), CRIME on both, then AVOIDANCE (rules) with a green LEGAL stamp.
- **37.8–51.3, caught:** Blockrates walks to the lectern and checks the books: the villagers' Trade Log says 60, Steve's Book says 20, a slashed equals sign; the golem turns to Steve; THE DAILY BLOCK, 1931: AL CAPONE GOES TO PRISON FOR TAX EVASION.
- **51.3–56.2, the bill:** 6 − 2 = 4, + FINE; Steve sweats; the sun comes up and he bolts.
- **56.2–59.6, the bars:** the camera chases him into the sunrise; he dives at a gap in the iron bars and sticks at the hips, kicking; from inside the village, two sticky pistons rise behind him and push toward his back end one clunk at a time, each with a glowing end rod on its sticky face (GJ: from behind, extended, with an end rod).
- **59.6–63.6, the Block Buster** walks in behind the pistons out of the sunrise and raises his piston; Steve pays every last emerald over his shoulder in a stream into the Block Buster's hand ("Advancement Made! Paid Your Taxes"); on "last emerald" the strike comes down and stops just short, and the pistons give a last shove.
- **63.6–66.9:** "Looks like he found a new tax bracket": still stuck, Steve dances from the waist up on the beat, Blockrates joins in, the title TAX BRACKET drops in, notes.

## Files
- `index.html`: the whole Short. Its parts, in order:
  - **Settings:** `TAXCHEST`, `LECTERN`, `STALL`, `HOUSE`, `HATCH` (the village square, +z faces the sunrise), `BARS_Z`, `GAP` (the iron bars and the gap he sticks in), `LANTERNS`, `BPM` (the dance's 136).
  - **Beats:** `at(phrase, n, end)` finds a phrase in `words.json`; `beats()` fills `B` (`L0`–`L17` line starts, `E0`–`E17` line ends and named words: `piston`, `sixty`, `hid`, `fraud2`, `evasion`, `legal`, `books`, `match`, `capone`, `four`, `sun`, `stuck`, `arrives`, `pays`, `last`, `bracket`…), so the picture follows whichever read is placed.
  - **World:** `buildVillage()` (grass, dirt paths, cherry trees with falling petals, lanterns, the tax chest on a plinth, the lectern, the stall, Steve's house with a liftable roof, the trapdoor and the chest under the floor, the iron bars with their gap), `makeChest()`, `makeItem()`.
  - **Rigs:** `makePlayer`/`pose` (Steve and Blockrates), `makeVillager(prof)`, `makeGolem`/`poseGolem` (the game's IronGolemModel boxes), the dance rig from `../mascot-dance` (`makeDancer`/`poseDancer`, IK feet and hands), the Block Buster from `../block-buster/block_buster.js` with `addPistonArm`, `extend`, `armTo`, `standPose`.
  - **Over time:** `poseSteve()` (dance, stall, owed, book, pour, groove, peek, caught, sweat, run, dive, `stuckPose()`, paying, flinch, the waist-up dance), `poseVil()`, `poseBlk()`, `poseGolemAt()`, `poseBB()`, the emerald and diamond flights (`planFlights`, `updFlights`), the pistons (`makeBlockPiston`, `updPistons`).
  - **Clean motion:** `trap()` (constant speed with short speed-up and slow-down) for the run, the golem's chase and the Block Buster's walk; leg cycles follow the distance covered (`pathDist`); `strugPh()` integrates the kick rate so the struggle never jumps when it eases; hands blend between fist and open (`mixC`).
  - **Look:** the sky shader and the day's phases (gold, sunset, day, evening, night, dawn), `env()` (lanterns, GUI dims, red pulses, the roof, chest lids), `camAt()` (every camera), particles.
  - **Overlay:** the game's font, captions (1–3 words), `tradeGUI`, `taxRow`, `owedGUI`, `bookGUI`, `paidGUI`, `cardsGUI`, `booksGUI`, `paperGUI`, `owesGUI`, `deadlineGUI`, the toast, the title; `buildCues()` (the sounds; GJ's moans only where he asked: right after "Sussy Steve just committed tax fraud!" (2.6 s), the piston firing on "he gets the piston" (5.4 s), after "…tax fraud." (27.7 s) and "…tax evasion." (30.6 s), the numbers that don't match (45.9 s), and the ones he liked at the end; none at random places, such as the trade or paying the villagers); `window.DBG` hands the rigs and pose functions to motion checks.
- `script.py`: the script GJ voiced (`LINES`: text, caption colours, pause after) and `SHOW` (caption spellings: Blockruh-teez → Blockrates).
- `narration/narrate.py`: the draft voice (`../../stickman-stories/ballhead-toon/voice.py` with `strict_endings.py`), so the picture can be timed before the real read.
- `narration/phrases.json`, `narration/place_sp.py`: GJ's read split at its pauses (30 phrases) and their spans.
- `narration/fix_el_endings.py`: gives the phrases listed a falling statement ending (Praat PSOLA).
- `narration/place_read.py`: matches the script's words to the phrases, spreads word times inside each phrase, writes `out/vo.wav` (−16 LUFS), `words.json`, `caps.json`, `timing.json`. `narration/capwords.py` makes the captions.
- `mix.py`: voice + a note-block score in D minor at 136 BPM whose sections are placed from `words.json` (dance groove, menace, bells, a sneaky pluck, GUI chimes, drive, ticking, a dead stop, menace, the dance again) + the game's sounds (`out/cues.json`) + sub thumps, limited at −1 dBFS.
- `render.mjs`: `info`, `stills`, `video`, `thumb` (the page served from `blocksplained/`).
- `motion_check.mjs`: the pop check. It poses every frame without drawing and lists each frame where part of a character jumps more than 0.3 m, or the whole character more than 0.25 m, in one frame, and whether the camera cut there.
- `get_assets.py`: the texture and sound lists of `../minecraft-inflation`, `../minecraft-gdp`, `../block-buster-slam` and `../fence-two-sum` plus this Short's (cherry, dirt path, lantern, trapdoor, iron bars, lectern, iron golem, chest, book GUI, villager GUI, emerald, diamond, bell, piston and trade sounds), copied from GJ's game files (never committed), GJ's struggle sounds from `../fence-two-sum/assets/sfx`, the skins from `../mascots/assets`, and three.js r170.

## Reuse
```bash
python get_assets.py --jar 26_3.jar --index 34.json --objects objects.zip
pip install pyloudnorm praat-parselmouth soundfile
# the read: split it at its pauses (once), fix rising statement endings, place it
python ../../shared/narration-check/check.py phrases el.wav --timeline tl.json --out narration/phrases.json   # tl.json: {"lines":[{"start":0,"end":<len>}]}
python narration/fix_el_endings.py el.wav el_fixed.wav 2,10,14,15
python narration/place_read.py el_fixed.wav
node render.mjs info && python mix.py
node motion_check.mjs                                  # pops: fix what isn't a cut or a move meant to be fast
node render.mjs stills 1.0,5.6,7.5,23.0,36.0,47.0,56.4,58.3,62.5,65.4
node render.mjs video 0 1004 out/p1.mp4 & node render.mjs video 1004 2008 out/p2.mp4   # then concat and mux out/mix.wav
THUMB='{"t":0.68,"p":[0.25,0.6,3.9],"l":[0,1.85,0.6],"fov":62}' node render.mjs thumb   # the hook dance under the emerald shower, no text
```
Before a read arrives, `python narration/narrate.py` makes a draft voice with the same outputs. A new topic: change `script.py`, the anchors in `beats()` and the GUI panels; the village, rigs and motion helpers carry over.

**YouTube copy:** title "Tax Fraud in Minecraft"; description "What happens when Sussy Steve hides his emeralds from the taxman? 💎 / Tax fraud, explained in about a minute." + `#minecraft #taxes #economics #bricksplained`; pinned comment "Fraud, evasion or avoidance: which one is legal? 🤔"; thumbnail with no text.

## Gotchas
- **Anchors match the first time a phrase is said:** "every trade" and "pays" come twice, so `beats()` uses `at('every trade', 2)` and `at('steve pays')`. A new script needs the same care.
- **Pistons with end rods reach about 1 m further:** they sit at `BARS_Z-3.7` so the rod tips stop just short of him; move them with `back` in `updPistons()`, and keep `BB_END` behind their bases.
- **The pistons only read from the side:** seen head-on through the bars they are a green wall, so the side shot from inside the village (`B.stuck+0.4` to `B.L16+0.35`) shows them pushing; the Block Buster stands behind them (`BB_END`), out of their way.
- **Rates times t make jumps:** never write a phase as `t*(rate that changes)`; integrate the rate (`strugPh`) or the limbs whip when it changes.
- **Panels in translated contexts:** use `bigTextC` (centred on x = 0); `bigText` centres on W/2.
- `fix_el_endings.py` takes phrase numbers counted from 0 over `phrases.json`; check rises with Praat before and after, and don't fix commas in the middle of a sentence.

## What it can't do
- No lip sync; faces are the skins, so the acting is in bodies, heads and timing.
- Panels and captions are drawn over the picture (they don't go behind things).
- The village is built for this story; other layouts need `buildVillage()` and the cameras moved together.

## Dependencies (tested)
Node 22 + Playwright + Chrome (SwiftShader), three.js 0.170.0, ffmpeg; Python 3 with numpy, scipy, soundfile, pyloudnorm, praat-parselmouth; `../../shared/narration-check` for the phrase times; `../../stickman-stories/ballhead-toon` for the draft voice.
