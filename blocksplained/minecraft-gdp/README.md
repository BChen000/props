# minecraft-gdp: The complete code behind "GDP in Minecraft", the third Blocksplained Short (Dec 2026; 44.0 s, 1,320 frames, 1080×1920, 30 fps), a three.js Minecraft explainer in a snowy taiga town with the game's chest, scoreboard, toast, tooltip and hotbar GUIs.

![preview](preview.png)

A snowy town fills its chest for a year (items from the farm, smithy, lumber yard, stall, lake and redstone farm fly in on sparkle trails). The chest screen turns every slot into its value in emeralds: GDP = 100. The town grows over a time-lapse (ten houses build themselves block by block, newcomers walk in) while a scoreboard sidebar counts Year 1–5 (100 → 136), and an "Advancement Made! Economic Growth" toast pops. Three engines of growth: more workers (villagers breed, two more farmers arrive), better tools (Steve chops a woodpile slowly with a wooden axe, then fast with an enchanted diamond axe; the hotbar switches), machines (a piston/observer sugar-cane farm with a water channel into a hopper). Then the trap: a bread tooltip goes from 1 to 2 emeralds and the chest's value doubles to 200 with the same items, and real growth is shown as more filled slots (Year 5: 136).

**Used in:** "GDP in Minecraft" (Blocksplained, Dec 5 2026). Made to look unlike `../minecraft-market` and `../minecraft-inflation`: new biome, palette, sets, GUIs and soundtrack. Verified: full 1,320-frame render (two halves in parallel, ~1.2 s a frame each on 2 cores, ~14 min), the offline scratch voice heard right by Whisper (`shared/narration-check say`, all 14 lines including "GDP"), `mix.py` (−16.4 LUFS, −1 dBFS), stills of every shot. Published with GJ's ElevenLabs read (Dec 5): spans in `narration/place_sp.py`, endings of lines 1, 2, 5, 7 and 8 fixed with `narration/fix_el_endings.py` (Praat: "even more." went from +11.4 to −3.4 st, "it all counts." +4.5 → −4.5, "faster." +5.5 → −2.5), placed with `place_elevenlabs.py` (Whisper heard every line), and the second half's events moved to his words (`T.bread2`, `T.real`, `T.outro`, tooltip, doubling, price tag, title).

## Files
- `index.html`: the whole Short as one three.js page (r170 + `jsm/` postprocessing). Settings at the top: `CHEST`/`CHS`, `YEARS`, `WIPES` and the shot cuts `T`.
  - **Town:** `buildTown()` (snow ground, stone-brick plaza and paths, chest on a pedestal, lantern posts, year-1 houses from `houseBlocks()`, farm, smithy with anvil and blast furnaces, woodpile, red/white wool stall, redstone farm, spruce forest, terraced hills, frozen lake). `snowCap()` puts a snow layer on every block open to the sky.
  - **Growth:** `animHouse()` + `updBuild()`: houses that build themselves block by block (instanced, per-block pop-in by height). `GROW` lists the ten growth houses and their start times.
  - **Chest:** `chestModel()` builds the chest from `entity/chest/normal.png` (flipped like the game's model), lid hinge animated by `chestOpen()`.
  - **Redstone farm:** pistons (`PISTONS`, heads extend at `FIRE` times), observers, dust that lights up, canes that regrow (`caneH()`), cane items that drift down the channel (`updDrops()`).
  - **Items:** `stream()` sends items from `SRC` workplaces to the chest along arcs, with sparkle trails (`TRAILS`).
  - **GUI:** `chestGUI()` (generic_54 container, emerald conversion wave, value strip, tooltip, rows that fill), `sidebar()` (scoreboard), `toast()`, `hotbar()`, `clockIcon()`, name tags (`tags()`), title drop, block wipes, captions from `caps.json`.
  - **Time of day:** `dayD()` with `warpD()`, which spends 80 % of each time-lapse day in daylight so the growth stays readable.
  - **Snow:** 2,600 points around the camera (`updSnow()`).
- `get_assets.py`: copies ~170 textures, 70 sounds and three.js + `jsm/` from GJ's game files (all gitignored).
- `render.mjs`: `info`, `stills t1,t2` (`CLEAN=1` hides the overlay), `video f0 f1 out.mp4`, `thumb`.
- `narration/narrate.py`: the 14-line script, the offline scratch voice (ballhead-toon voice + `strict_endings.py`) and the word times the captions come from. "GDP" is spoken through a misaki pronunciation (`SAY`).
- `place_elevenlabs.py`: puts GJ's ElevenLabs read on the beats (`TGT`, `SP`, `NW` filled for his Dec 5 read; for a new read run `--pauses` and refill them, and `narration/place_sp.py`).
- `narration/fix_el_endings.py`: reshapes only the listed lines' last words so statements fall (spans from `narration/place_sp.py`).
- `mix.py`: voice + a winter note-block soundtrack (D major, 92 BPM, by section) + the cue sounds: `out/mix.wav`.

## Reuse
```bash
./setup.sh stickman-stories          # offline narrator; then: pip install librosa pyloudnorm praat-parselmouth
python get_assets.py --jar <client.jar> --index <assets/indexes/N.json> --objects <objects dir or zip>
python narration/narrate.py && cp out/narration/caps.json caps.json
node render.mjs info && node render.mjs stills 5.5,9.6,11.5,18.5,26,28.4,32,37.5
node render.mjs video 0 660 out/p0.mp4 & node render.mjs video 660 1320 out/p1.mp4; wait
VO=out/narration/vo.wav python mix.py
printf "file 'p0.mp4'\nfile 'p1.mp4'\n" > out/list.txt
ffmpeg -f concat -safe 0 -i out/list.txt -i out/mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -shortest out/short.mp4
CLEAN=1 node render.mjs stills 9.6     # the thumbnail (no text)
```
With GJ's ElevenLabs read: `ffmpeg -i el/el.mp3 -ac 1 -ar 48000 el/el.wav`, `python place_elevenlabs.py el/el.wav --pauses`, fill `SP`/`NW` (+ `narration/place_sp.py`), `python narration/fix_el_endings.py el/el.wav el/el_fixed.wav <rising lines>`, `python place_elevenlabs.py el/el_fixed.wav` (writes `out/vo_el.wav` + `caps.json`), re-render (captions are baked in), `VO=out/vo_el.wav python mix.py`.

**YouTube copy:** title "GDP in Minecraft"; description "How do you measure how rich a country is? 🌨️ / GDP and economic growth, explained in under a minute." + `#minecraft #gdp #economics #blocksplained`; pinned comment "What should your town build next to grow its GDP? ⛏️"; thumbnail with no text: the open town chest with items flying in (`CLEAN=1 node render.mjs stills 9.6`).

## Gotchas
- **Cameras in a town:** many first-try cameras ended inside roofs, stalls or lantern posts. Keep orbit radii clear of every house footprint (roofs overhang one block) and check stills of each shot's start and end.
- **Wide shots shrink items:** a 0.5-block item is invisible from 18 blocks away. Streamed items are 1.35 blocks with trails, and the year shot stays within ~12 blocks of the chest.
- **Snow on covered floors:** `snowCap()` must look up the whole column, not one block, or floors under roofs get snow.
- **Time-lapses at night** hide everything: `warpD()` keeps them mostly in daylight; nights also have a brighter palette than the desert Short.
- **Woodpile logs** lie along z so the camera sees log ends; along x they read as a flat wall.
- Mojang's files are never committed; the page must be served over http (`serve.mjs`).

## What it can't do
- No lip sync. Walks are planned, not steered.
- The chest numbers are a picture of GDP (made-up emerald values), not a simulation.
- Pistons and observers are animated directly, not real redstone logic.

## Dependencies (tested)
Node 22 + Playwright + Google Chrome (SwiftShader), three.js 0.170.0 with examples/jsm postprocessing, ffmpeg; Python 3.13 with numpy, scipy, soundfile, pyloudnorm, librosa 0.11; offline narrator via `../../stickman-stories/ballhead-toon` and `../minecraft-inflation`'s `strict_endings.py` (copied into `narration/`).
