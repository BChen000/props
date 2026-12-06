# anvil-linked-list: The complete code behind "Reverse a Linked List in Minecraft" (Bricksplained, Dec 2026; 70.4 s, 2,112 frames, 1080×1920, 30 fps), a three.js story Short in which the Block Buster summons his horses and draws his piston, and Sussy Steve, wedged between two anvils, has to reverse a linked list of hoppers to open his hideout before the Block Buster finds him.

![preview](preview.png)

**Used in:** Bricksplained, Dec 6 2026, built from `../block-buster-slam` (the summon, kept as it is) and `../fence-two-sum` (the stuck rig, captions, tags, chat, toast, mix). GJ's direction: the Block Buster grabs the stone part of his piston and draws it out; then "The Block Buster is coming for Sussy Steve"; Sussy Steve is stuck again, **physically stuck between two objects** like in the fence or the washing machine, and must reverse a linked list as the only way to hide; he struggles until Blockrates gives a hint; the stakes: he'd get the piston, "busted down by the Block Buster"; very expressive and dynamic, to hook viewers; Blockrates said like Socrates. GJ voiced the script in ElevenLabs, then asked for the flash-forward attack to come from behind. He tried more moaning throughout and preferred the first version's amount, plus about two moans when the Block Buster finds him and one of relief once Steve is hidden. Verified: stills of every shot, the full render as two halves (about 1.1 s a frame each on 2 cores, about 20 min), `mix.py` (−16.8 LUFS, −1 dBFS); from a fresh clone, `get_assets.py`, `fix_el_endings.py` and `place_read.py` on GJ's read (sample-identical audio, identical `caps.json`), `render.mjs info`, six stills across the Short (pixel-identical to the working copy's) and `mix.py` (sample-identical).

What happens (video seconds):
- **0–4.4, the summon:** `../block-buster-slam` frame for frame: hand signs, the one-hand slam, two wither skeleton horses.
- **4.4–8.1, the draw:** he reaches over his right shoulder, grips the sticky piston by its stone part (the back weapon is swapped for `../block-buster`'s grip hand at the frame the hands meet), draws it up over his head and holds it out as he rises; the horses rear. "The Block Buster is coming for Sussy Steve": the camera pushes in low and the piston fires at the camera on "coming".
- **8.1–13.54, the flash-forward** (grey, sepia, scan lines; the hideout hill is hidden so there's room behind him): "If he finds him…" he stomps in **behind** the stuck Steve (GJ: attack from the back), who looks back over his shoulder, kicking and moaning; "Steve gets the piston" he raises it; "busted down" he brings it down on Steve's back (flash, sub thump, dust), black.
- **13.54–23.4:** Sussy Steve wedged at the hips between two anvils, kicking (his own face, `Sussy Steve` tag); "Again." punch-in; ANVIL tags; the hideout behind him (HIDEOUT), its iron door LOCKED under a dark redstone lamp; the chain of hoppers in front of him.
- **23.4–29.5, the linked list:** values 3, 7, 1 and HEAD pop up, yellow arrows draw hopper to hopper and on to a barrier icon (null); LINKED LIST; "reverse it" shows the reversed arrows as a dashed preview (REVERSE IT).
- **29.5–37.0, the mistake:** he slaps the first hopper round to point back at null, the 3 → 7 arrow snaps, hoppers 7 and 1 sink into the ground as red ghosts with "?", a red X, panic, ??? over his head; the hoofbeats: the Block Buster and both horses gallop along the ridge and rear; the ground shakes.
- **37.0–49.7, the hints:** "Then" rewinds the chain (a cool flash, sparkles); Blockrates walks over: hint one (chat), hint two puts up PREV on null, CURRENT on 3 and NEXT on 7 on "came from", "are" and "next"; "Steve gets it" with notes.
- **50.7–58.9, Save, Flip, Step** ×3: SAVE / FLIP / STEP pop at the top on each word, NEXT hops on, his arm stretches to slap the current hopper round (green arrow back), PREV and CURRENT hop forward; the current hopper has a glowing outline.
- **58.9–66.1, the escape:** HEAD flies to the last hopper, the lamp lights, "Advancement Made! List Reversed", the door sinks into the floor, the anvils tip over, he pops free, turns and dives in, the door comes back up as the Block Buster gallops past with the piston held out like a lance.
- **66.1–70.4:** inside, back against the door, he slides down: "No piston today. Safe." Outside, the Block Buster on his horse turns his head to the camera on "For now", raises the piston, the horse rears, cut to black on a stomp.

## Files
- `index.html`: the whole Short.
  - **Act A** is `../block-buster-slam/index.html` up to its sound cues, verbatim except its length (`DUR_A`), a named `RenderPass` (`RP`, so the page can switch scenes) and a handle on the piston on his back (`backW`).
  - **Settings** (after act A): `B` holds every story beat in video seconds (placed on GJ's read); `HIP`/`LEAN` where Steve is wedged; `ANV` the anvils; `HOP` the hoppers' places and values; `NULLX`; `DOOR`; `RIDGE_Z`; `STRUG` the struggle bursts; `FF` where the Block Buster stands in the flash-forward.
  - **The draw:** `poseDraw()`; `setup` works out once where his hand meets the piston on his back (`GRABQ`, `GRABW`) so stills can be rendered in any order. `addPistonArm()`/`extend()` make the sticky piston fire (its face and end rod push out on an arm).
  - **The Block Buster in act B:** `poseFF()` (stomp, raise, strike), `rideOn()` (seated on a horse's saddle, legs astride), `lance()`, `gallop()`, `poseHorseRear()`, `stillHorse()`, `horseGlow()`; `poseBB_B()` places them for the ridge, the ride past and the last stare.
  - **Sussy Steve:** `stuckPose()` (from `../fence-two-sum`: pivot about the hips, legs kicking behind), `reach()` (an arm aims at a hopper and stretches to it), `cheer()`, the pop-out, dive and the slide down inside the door.
  - **The list:** `hopperRot()`/`hopperLift()` (flips), `ghostK()` (the lost hoppers), `ptrAt()`/`ptrXY()` (PREV, CURRENT, NEXT over time), `links()` (what each hopper points at), `updHoppers()` (also the door, the lamp and the anvils).
  - **Overlay:** the game's font, `captions()`, `tag()`, `arrow3()` (a 3D arc projected flat with a pixel arrowhead), `chainGUI()` (only in the shots that show the chain: `GUISHOT`), `chat()`, `toast()`, `title()`.
  - `camB()`/`camA2()` hold the cameras, `env()` the grade per shot, `buildCues()` the sounds (GJ's moans and grunts from `../fence-two-sum/assets/sfx`).
- `narration/phrases.json`: GJ's read split at its pauses, with start and end times (`../../shared/narration-check` `phrases`).
- `narration/place_read.py`: puts the read in at 5.2 s (−16 LUFS) and writes `caps.json` from `PHRASES` (the script's words per phrase, with caption colours).
- `narration/fix_el_endings.py` + `narration/place_sp.py`: give statement endings that rose a falling shape (Praat PSOLA), by phrase number.
- `mix.py`: voice + a note-block score in D minor that follows the story (menace, hush, groove, GUI chimes, stop, gallop, bells, drive, a bright D major for the door) + the game's sounds at `out/cues.json` + sub thumps, limited at −1 dBFS.
- `render.mjs`: `info`, `stills`, `video`, `thumb`; it serves `blocksplained/` so the page can import `../block-buster/block_buster.js`.
- `get_assets.py`: the summon's and the fence Short's texture and sound lists plus a few (anvil landing, gallops, barrier icon, iron door, redstone lamp), copied from GJ's game files (never committed), GJ's struggle effects from `../fence-two-sum/assets/sfx`, the two skins from `../mascots/assets`, and three.js r170.

## Reuse
```bash
python get_assets.py --jar 26_3.jar --index 34.json --objects objects.zip
pip install librosa pyloudnorm praat-parselmouth soundfile sherpa-onnx
# GJ's read: split it at its pauses (once), fix rising statement endings, place it and write the captions
python ../../shared/narration-check/check.py phrases el.wav --timeline tl.json --out narration/phrases.json   # tl.json: {"lines":[{"start":0,"end":<len>}]}
python narration/fix_el_endings.py el.wav el_fixed.wav 8,15,30,32,33,34,35,42
python narration/place_read.py el_fixed.wav
node render.mjs info && python mix.py
node render.mjs stills 5.3,11.75,17.5,25.0,52.3,61.9,69.0
node render.mjs video 0 1056 out/p1.mp4 & node render.mjs video 1056 2112 out/p2.mp4   # then concat and mux out/mix.wav
THUMB='{"t":...,"p":[..],"l":[..],"fov":..}' node render.mjs thumb
```
For a new read, run `phrases` on it, keep `narration/phrases.json` in step with `PHRASES` in `place_read.py` (one entry per phrase), and move the beats in `B` to the new word times (`out/words.json` lists them).

**YouTube copy:** title "Reverse a Linked List in Minecraft"; description "Can you reverse a chain of hoppers without losing the rest of it? 🔗 / Reversing a linked list, explained in about a minute." + `#minecraft #linkedlist #coding #bricksplained`; pinned comment "Which pointer would you save first? 🧠"; thumbnail with no text.

## Gotchas
- **Two scenes, one rig:** the Block Buster and the horses are moved into whichever scene the frame needs; act A resets their places every frame (`resetA()`), so stills can be rendered in any order.
- **Hand meets piston:** the swap from the piston on his back to the one in his hand happens at `B.grab`; if you change his kneel or the back weapon's place, `setup` recomputes the meeting point, but check a still just before and after `B.grab`.
- **9:16 is narrow:** the wide shot of the chain sits 8 blocks back to keep both nulls in frame; with more hoppers, move `NULLX` and the wide camera (`GUIP`) back.
- **Steve's face close-ups** have to look over the hoppers (camera y ≈ 1.8); lower, the hopper rims cross the frame.
- **Rendering stills out of order** is safe, but the particles are emitted from a fixed list (`emittersB()`), so new beats need new emitters.
- `fix_el_endings.py` lowers the last voiced word of a phrase: list only statement endings, never the commas in the middle of a sentence ("To open the door,", "where you are,").

## What it can't do
- No lip sync; Steve's face is his own skin, so his panic is in his body, the shakes and the struggle sounds.
- The arrows and tags are drawn over the picture (they don't go behind things).
- The Block Buster's grip on the piston is the grip hand from `../block-buster`: it can't let go of it mid-shot.

## Dependencies (tested)
Node 22 + Playwright + Chrome (SwiftShader), three.js 0.170.0, ffmpeg; Python 3 with numpy, scipy, soundfile, pyloudnorm, praat-parselmouth; `../../shared/narration-check` (sherpa-onnx, Whisper small.en) for the phrase times.
