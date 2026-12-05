# minecraft-inflation: The complete code behind "Inflation in Minecraft", the second Blocksplained Short (Dec 2026; 44.0 s, 1,320 frames, 1080×1920, 30 fps), a three.js Minecraft explainer in a desert village and a first-person emerald cave, with the game's own GUI and GJ's ElevenLabs narrator.

![preview](preview.png)

Bread costs 1 emerald and the baker bakes 10 loaves a day. Steve strikes an emerald mine (first person: pickaxe, block cracking, drops, XP, hotbar to ~300 emeralds, "Challenge Complete!" toast), spends the emeralds around the plaza (name tags 4 → 8 ×2), a queue buys out the bread in fast-forward, the trade screen shows OUT OF STOCK, the baker doubles the price (1 struck → 2), towers of emerald blocks, hay and gold show ×2 / ×1 / ×2, and Steve pays 2 for the same loaf at sunset.

**Used in:** "Inflation in Minecraft" (Blocksplained, Dec 5 2026). Built because GJ found the first version "80% the same" as `../minecraft-market`; everything visible is new (sets, cameras, GUI, look, music). Verified: full 1,320-frame render (two halves in parallel, ~1.0 s a frame each on 2 cores, ~11 min), `place_elevenlabs.py` on GJ's read (all 14 lines heard right by Whisper), `narration/fix_el_endings.py` (Praat: lines 6, 7, 9, 11 went from +7…+10 st endings to −3 st), `mix.py` (−16.8 LUFS, −1 dBFS), and from a fresh copy of this folder `get_assets.py`, `render.mjs info` and stills.

## Files
- `index.html`: the whole Short as one three.js page (r170 + `jsm/` postprocessing through an import map). Settings at the top: `CAVEX`, `PRICE0/PRICE1`, `LOAVES`, `SERVE0/SERVE_DT` (the bread rush), `WIPES`.
  - **Village:** `buildVillage()` (sand, sandstone paving, bakery with acacia counter, smoker, chimney, 11 desert houses, well, lamp-post torches, wheat farm, cacti, dead bushes, stepped dunes), `buildSky()` (gradient dome, stars, the game's sun and moon, clouds from `clouds.png`), `env()` (time of day by sun elevation `dayD()`/`PAL`, torch lights, bloom and grade per scene).
  - **Cave:** `buildCave()` (tunnel, chamber, emerald outcrop; `MINE` = blocks to break with times), `updCave()` (destroy-stage cracks, light ramp after the reveal), `planDrops()`/`updDrops()` (emerald items + XP orbs that fly to the player), `fpCam()`/`updFP()` (first-person camera; the pickaxe alone, like the game, with its swing).
  - **Items:** `makeItem()` extrudes any 16×16 item texture into voxels, like the game draws held and dropped items. Loaves on the counter face the camera.
  - **Story data:** `TRANS` (who pays whom in the plaza), `Q` (queue order), `SERVE`, `REMOVE`/`EPOCH` (loaves sold/restocked), towers (`towerH`, `blockDrop`).
  - **Overlay:** trade screen (`trade`, `tradeAt`), hotbar/XP/hearts (`hud`), toast, name tags (`tag`, fade near captions), clock icon during time-lapses, fast-forward icon, title drop, block wipes, captions from `caps.json`.
- `get_assets.py`: copies ~110 textures (blocks, items, particles, GUI sprites, clock frames, sun/moon/clouds), 49 sounds and three.js + `jsm/` from GJ's game files (all gitignored).
- `render.mjs`: `info` (out/cues.json), `stills t1,t2`, `video f0 f1 out.mp4`, `thumb` (`THUMB='{"t":..,"pos":..,"tgt":..,"fov":..}'`, `THUMB_OUT`).
- `place_elevenlabs.py`: puts GJ's ElevenLabs read on the beats (`SP` spans of the Dec 5 read, `NW` words per span, `TGT` beats), writes `out/vo_el.wav` and `caps.json`.
- `narration/narrate.py` (offline voice with `strict_endings.py`; also gives the word times the captions are built from), `ending_check.py`, `fix_el_endings.py` (see Gotchas).
- `mix.py`: voice + note-block soundtrack by section + the cue sounds: `out/mix.wav`.

## Reuse
```bash
python get_assets.py --jar <client.jar> --index <assets/indexes/N.json> --objects <objects dir or zip>
python narration/narrate.py                       # word times (+ offline voice)
python place_elevenlabs.py el/elevenlabs.mp3 --pauses   # new read: find spans, fill SP/NW
python narration/fix_el_endings.py el/el.wav el/el_fixed.wav 6,7,9,11   # only lines that rise
python place_elevenlabs.py el/el_fixed.wav        # out/vo_el.wav + caps.json
node render.mjs info && node render.mjs stills 1,7,12,20,26,29,34,38
node render.mjs video 0 660 out/p0.mp4 & node render.mjs video 660 1320 out/p1.mp4; wait
VO=out/vo_el.wav python mix.py
printf "file 'p0.mp4'\nfile 'p1.mp4'\n" > out/list.txt
ffmpeg -f concat -safe 0 -i out/list.txt -i out/mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -shortest out/short.mp4
node render.mjs thumb
```
For a new topic keep the engine (sky, items, GUI, first person, wipes) and swap the story data and cameras in `camAt()`.

**YouTube copy:** title "Inflation in Minecraft"; description "Why does everything cost more every year? 🍞 / Inflation, explained in under a minute." + `#minecraft #inflation #economics #blocksplained`; pinned comment "Would you rather have twice the emeralds, or cheaper bread? 🍞"; thumbnail with no text: the three towers from below (`render.mjs thumb`).

## Gotchas
- **ElevenLabs reads can end lines on a rise** (GJ's rule: never, unless it's a question). Measure with Praat (`parselmouth` pitch AC): pyin drops voicing on breathy tails and misreads them, and both trackers jump octaves on final creak (line 3 here looked like +13 st and is really a fall). Fix only real rises: `fix_el_endings.py` reshapes the last voiced word only; on a line that already fell (13) it pushed the tail into creak.
- **Captions are baked into frames:** a new read means a new `caps.json` and a full re-render; the audio fix alone doesn't change caption times.
- **Light count changes recompile shaders** once per configuration (village vs cave), so the first frame of each world is slow.
- **Cameras in the tall frame:** the plaza ring is an ellipse long in z so the high crane fits it; walk-in shots collide with ring members, so the plaza starts on the crane.
- **Upright loaves** read as bread; lying flat they read as brown discs.
- Mojang's files are never committed; the page must be served over http (`serve.mjs`).

## What it can't do
- No lip sync; villagers' feelings are body language. Walks are planned, not steered (exits can pass close to the camera).
- First person shows the tool only (as in the game), no arm.
- The towers are a picture of ×2, not a scaled chart.

## Dependencies (tested)
Node 22 + Playwright 1.63 + Google Chrome (SwiftShader), three.js 0.170.0 with examples/jsm postprocessing, ffmpeg; Python 3.13 with numpy, scipy, soundfile, pyloudnorm, librosa 0.11, praat-parselmouth 0.4.7; offline narrator via `../../stickman-stories/ballhead-toon` (`./setup.sh stickman-stories`) and `../../shared/narration-check`.
