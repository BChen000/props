# pearl-vase

The complete code behind The Pearl Vase (Dec 1 2026; version 2: 72.1 s, 2,161 frames, 1080×1920, 30 fps). It copies the style and format of GJ's dragon-jar reference, a screen recording of an earthquake-detector story Short ("do one in this style/format… There's a 2D people / stickmen and there's 3D stuff in the world"):
- **People:** flat 2D drawings with heavy outlines (ball heads, stick legs, robes), standing in the 3D world as cut-outs.
- **The world:** soft-shaded 3D with no outlines: a great hall in gold and red, a castle, a grassy hill, a moonlit gate, a cut-away of the vase and of the ground.
- **Captions:** white Montserrat ExtraBold in the words' own case, one or two words at a time, at 70% of the height.
- **Cutting:** a new set-up every 1–2 s on the caption beats, with slow push-ins and drifts.

The story follows the reference's beats with new things in it. An inventor brings the king a giant copper vase with eight golden fish round it, each holding a pearl over a clam, and warns him to run if a pearl ever drops. The court laughs. A pearl drops and nothing happens, so the king throws him out of the city, vase and all. He lives alone on a hill until one night all eight pearls drop at once. The guards laugh him away from the gate, and by morning the castle is rubble. Inside the vase, a pendulum pushes a rod when the ground trembles: one pearl means a quake far away; all eight mean the biggest quake in the kingdom's history, right under their feet. The king, the inventor and the kingdom are made up.

![preview](preview.png)

**Used in:** The Pearl Vase, sent to GJ on Dec 1 2026.
- **GJ's notes on version 1, all about the voice:**
  - "If this ever drops, run" had no pause at the comma.
  - "Hey, it's the fish guy!" should sound like an exclamation.
  - The question ("Are your clams hungry again?") had no rise in pitch.
  - "the biggest earthquake in history was right [pause] between their feet is unnatural" (the line said "beneath").
- **Version 2 (the code here):**
  - **The narrator:** it now has delivery controls (`PROSODY` in `../ballhead-toon/voice.py`). Every comma gets real silence, questions rise, and exclamations lift and peak; `*fish*` puts the guard's peak on "FISH guy".
  - **The ending:** it is now two sentences: "All eight meant the biggest earthquake in the kingdom's history. And it was right under their feet."
  - **GJ's note on the first sample of version 2:** "why does if this ever drops run sound like he is moaning?" The exclamation setting had lifted the whole line about 6 semitones above his normal voice, held "drops" on one high note and let "run" sink slowly from its peak. Exclamations now keep the line at its own pitch, with one short, sharp accent; a second sample went to GJ before the render.
  - **Measured in the final narration:**
    - **Comma pauses:** 170–300 ms of silence, the longest between "guy!" and "Are" (version 1: 50–125 ms between the words, and 50 ms between "guy!" and "Are").
    - **The question:** "again?" rises from 103 to 202 Hz (11.6 semitones), where version 1 fell from 108 to 83 Hz.
    - **The exclamations:** "fish" peaks at 223 Hz and "guy" falls from 180 to 112 Hz. "run!" goes 189 → 210 → 132 Hz, where version 1 fell from 115 to 79 Hz. Line 1's median pitch is 141 Hz (version 1: 126 Hz).
- **How it was checked:**
  - **Shots:** all 54 shots, looked at on contact sheets of shot middles at 270×480 (`--stills` gives one frame a scene). The cameras inside the vase, on the wall walk and in the far shot were fixed from those sheets, and so were the wide court shots and which way the inventor faced.
  - **Narration (version 2):** Whisper heard every line as written, with three exceptions that aren't errors:
    - It heard "eight" as "ate".
    - Where a sentence runs on into the next line, one line's 50 ms padding caught the next word.
    - On the line cut out of its sentence, it heard "kicked the" as "kick the". On the whole sentence, cut from the same track, it heard it as written, and the same goes for "warned the".
  - **Heteronyms:** `out/pronunciation.txt` lists "mouth" twice, both said as the noun.
- **The render (version 2):** 39 minutes on 2 cores for the picture (1.08 s a frame on average, 0.8–1.5 s by scene). Version 1 took 41 minutes for the picture (1.2 s a frame on average, 0.8–1.7 s by scene). Narration, captions and mix from scratch took another 71 s in version 1 and 92 s in version 2, which runs the model up to three times a clip.
- **Checked from a fresh clone of the branch (version 2):** the narration came out sample-identical to the delivered one. The timeline (lines, word times and captions), `out/pronunciation.txt`, the cut times, the mix and three 1080×1920 frames (at 5.4 s, 45.9 s and 70.5 s) were byte-identical to the working copy's. Castle Bees' narration, with the delivery controls off, also rebuilt sample-identical to v3's.
- **The sound effects:** a fresh-clone check of version 1 showed that `../ballhead-toon/sound.py` seeded the thud's and the wind's noise from Python's `hash()`, which changes every run. It now uses `zlib.crc32`, and the mix repeats exactly. Version 2 was mixed after the fix.

## Files
- `story.py`: the 28 narration lines (scene, caption[, what is said, dict(speed, gap, commas)]), the voice (`am_eric:0.5+am_fenrir:0.5` at 1.11), the music level, the sound effects by shot, the thumbnail frame (scene, seconds into it; `THUMB_CAPTION` keeps its caption) and the YouTube title and description (`YOUTUBE`). The narrator's delivery controls are on (the default).
  - **The dramatic beats:** "A month later, a pearl dropped… and nothing happened." pauses 0.4 s and slows to 1.0; "Then one night, a pearl dropped. Then a second. Then all eight at once!" steps at 1.0 with 0.3–0.4 s between; "By morning, the castle was nothing but rubble." has 0.45 s on each side; the last line, "And it was right under their feet.", comes 0.45 s after "…history." at 0.95.
  - **The guard's line:** spoken as `"Hey, it's the *fish* guy! Are your clams hungry again?"`. The stars put the exclamation's peak on "fish", the compound's stress.
- `look.py`: the reference's look on top of `../ballhead-toon`. Import it before anything that imports the kit's `stage`.
  - **People as drawings:** sets `CUTOUTS=1`, with outlines 1.8× the toon look's (`CUT_INK`).
  - **A soft set:** `set_ink=0` and `edge_amt=0` take the outlines and edge lines off the world, and a softer shading ramp.
  - **Captions:** `stage.CAP_LOOK = 'sans'`.
- `props.py`: the things and places, as numpy meshes (mesh names start with `pv_`).
  - **`vase()`:** the copper vase, eight golden fish round its shoulder and a clam under each. `drops={fish: time}` drops pearls with gravity, and each clam snaps shut 0.08 s after its pearl lands.
  - **`vase_inside()`:** the vase from inside: a heavy pendulum on a bar and eight push rods out to the fish.
  - **Places:** `hall()` (throne on a dais, curtains, columns, carpet, braziers), `banquet()`, `soup()`, `cart()`, `hill()` (trees, a tent, a fire ring, a bedroll), `rubble()`, `portcullis()` and `earth_block()` (the ground cut away under a little castle, with a glowing crack).
- `scenes.py`: one scene per line, with 1–3 shots each, cut on word positions (`beats(x, *words)`), as in `../castle-bees`.
  - **Lights:** `hall`, `moon`, `vase_in` and `underground`.
  - **The cast:** the inventor (beret, blue robe), the king (crown, purple robe with a sash, walrus mustache), three guards in red tabards and four courtiers in robes.
  - **Helpers:** `drift()` (a slow move round a target), `king_throne()`, `courtiers()`, `camp()`, `wall_guards()`, `gate_torches()`, `moon_for()` (a moon sprite placed in frame).
- `build.py`: as in `../castle-bees`, with the look switched on: narration → captions → cut times → sound effects by shot → mix → picture → mp4 + thumbnail.
  - `--stills`, `--frames t1,t2`, `--only k`, `--audio-only`, `--thumb`; `RES=540x960` for drafts.

## Reuse
1. Copy the folder (or `../castle-bees` plus `look.py`, for the same story machinery in this look).
2. Write new lines in `story.py`, then run `python build.py --audio-only`: it prints each line's timing and every heteronym.
   - Read `out/pronunciation.txt`.
   - Run `../../shared/narration-check` on `out/script.txt`. A word it flags on a line cut out of a run-on sentence may be fine: check the whole sentence before changing anything.
   - Listen to `out/mix.wav` for pace. Give each dramatic beat a pause and a speed.
3. Rewrite the scenes, keeping the helpers, and check a contact sheet of every shot before the hour-long render.

## Gotchas
- **`look.py` comes first:** the kit reads `CUTOUTS` when `stage` is imported. A script that imports `episode3d` or `stage` before `look` gets real 3D people, with no error.
- **Mesh names are one cache:** `lib.mesh(key, ...)` keeps the first mesh built under a key. The hill didn't show until its key changed from `hill`, which `castle3d.py` already uses for its distant hills. Prefix an episode's keys.
- **`C.castle()` returns `(items, info)`:** `_castle_items()` unwraps it.
- **Insides:** `geo.lathe()` normals face out. For the inside of the vase they are flipped, and the inside has no dome, so the camera can look down into it.
- **The tall frame and wide rooms:** at `fov` 40 the frame is only ~0.4 m wide per metre of distance. Wide shots of the court need the courtiers bunched (`courtiers(close=True)`), or they fall out of frame.
- **Trees near a camera path:** a tree canopy beside the lens reads as a big green ball. `RUN_PATH` keeps the night run down the hill clear of trees.
- **Check which way people face:** a drawing shows the side of the person the camera sees, so a yaw away from the camera shows their back. The inventor read from behind until the yaws and cameras were turned.

## What it can't do
- **People don't touch the set in depth:** each drawing sits at one depth, so a person can't be half behind a table edge or lean into the vase.
- **The quake isn't animated:** the castle cuts from standing to rubble, and the cut-away of the ground carries the punchline.
- **Pearls and clams:** pearls fall straight down and don't bounce. The clams snap shut.

## Dependencies (tested)
Those of `../ballhead-toon`, including its narrator: run its `get_fonts.py` and `get_voice.py` once, or `../../setup.sh stickman-stories`. Also `../ballhead-kit`, for the scene spans and the syllable caption timing that is the fallback. The sans captions use the Montserrat that `get_fonts.py` already downloads.
