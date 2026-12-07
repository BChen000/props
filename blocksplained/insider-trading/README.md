# insider-trading: The complete code behind "Insider Trading in Minecraft" (Bricksplained, Dec 2026; 100.6 s, 3,018 frames, 1080×1920, 30 fps), a three.js explainer Short presented by Blockrates from the stage of a trading hall, in which Senator Goldblock, a made-up politician, hears about a secret council deal, buys shares of the Deepslate Mining Company for ten Minecoins, sells them at fifty, tips off his golf buddy, and ends up in a cell.

![preview](preview.png)

**Used in:** Bricksplained, Dec 6 2026.
- **GJ's direction:**
  - no Sussy Steve format; Blockrates is the main show;
  - "Blockrates explains insider trading using minecoins";
  - it starts with "insider trading explained using minecraft";
  - then "rich old politicians should be the insider traders", with reference skins of old men in suits, gold chains and shades.
- **The characters** are our own: original skins drawn in `make_skins.py`, made-up names and no party.
- **The Minecoin** is our own pixel coin (a gold disc with an M), drawn in code.
- **GJ voiced the senator version of the script in ElevenLabs.**
- **Verified:**
  - stills of every shot;
  - `motion_check.mjs` over every frame (the moves it still lists are the crowd's hops and cheers and the golfers' alarm, which are meant to be fast);
  - the full render as two halves, about 1.2 s a frame each on 2 cores, about 32 min;
  - `mix.py`: −16.65 LUFS, −1 dBFS.
- **From a fresh clone:** `get_assets.py`, `make_skins.py`, `fix_el_endings.py`, `place_read.py`, `render.mjs info`, stills and `mix.py`.

What happens (video seconds, on GJ's read):
- **0–3.5, the hook:** Senator Goldblock throws Minecoins in the air under a price board that already reads DEEP 50 (+400%). Then Blockrates on the stage of the Block Exchange, with INSIDER TRADING dropping in letter by letter.
- **3.5–11.9, the company:** a dolly down a deepslate mine (rails, minecart, torches, miners with pickaxes, a glowing DEEPSLATE MINING CO. sign over a diamond vein). Then a card: one share = 10 Minecoins.
- **11.9–16.6, demand:** the crowd of villagers pushes up to the trading counter, waving; a price chart draws itself up.
- **16.6–25.8, the secret:**
  - the senator, introduced in the council chamber, straightens his tie (name tag);
  - MONDAY on a calendar;
  - "behind closed doors": the iron double doors swing shut;
  - the council votes with their arms up;
  - the deal (BUY EVERY DIAMOND) gets a TOP SECRET stamp.
- **25.8–31.8, the wait:** outside the closed doors, the week ticks from Monday to Friday, SECRET; in the hall, villagers with question marks.
- **31.8–36.9, the trade:** the senator tiptoes to the counter and pays: 1,000 SHARES × 10 = 10,000 Minecoins (coins fly to the clerk).
- **36.9–41.6, Friday:** the paper (THE DAILY BLOCK: COUNCIL BUYS EVERY DIAMOND), then the board jumps from 10 to 50 with a flash; the crowd cheers.
- **41.6–46.3, the profit:** another coin shower, with 10,000 → 50,000 and +40,000 PROFIT.
- **46.3–54.6, the definition and the question:** Blockrates points at the board (BUY/SELL + SECRET NEWS, SHH). Then "Why is that a crime?" in close-up, with a red "?".
- **54.6–61.7, the unfair game:** the villagers who sold hang their heads; the senator peeks through a spyglass while three players' cards flip face up (HE SAW THEM ALL).
- **61.7–68.7, the tip:** on a golf green, the senator whispers to his buddy (chat: "psst... buy DEEP before Friday"); GUILTY stamps over both heads.
- **68.7–78.2, the law:** a book page in the council chamber: LAWMAKERS, a NOT EXEMPT stamp, STOCK ACT 2012, REPORT TRADES WITHIN 45 DAYS.
- **78.2–83.4, getting caught:** the price board; a trades-by-day chart with one huge gold bar the day before the news, circled under a magnifier.
- **83.4–91.7, the penalties:** both men behind iron bars while three cards land: GIVE IT ALL BACK, FINES UP TO 3×, UP TO 20 YEARS (the Minecoins fly out of the cell).
- **91.7–100.6, the ending:** Blockrates' Socrates line, with a shrug on "nothing" and a point at the camera, and IT'S THE LAW drops in.

## Files
- `index.html`: the whole Short.
  - **Settings:** `HALL`, `MINE`, `COUNCIL`, `GOLF` and `CELL` (where each set stands; all five sit in one scene); `STAGE_Z`, `BOARD` and `COUNTER` (the hall); `P0` and `P1` (the share price before and after the news).
  - **Beats:** `at(phrase, n)` finds words in `words.json`; `beats()` fills `B`: line starts `L0`–`L15`, line ends `E0`–`E15`, and named words such as `piece`, `monday`, `closed`, `council`, `diamond`, `thousand`, `jumps`, `crime`, `peeked`, `tips`, `guilty`, `exempt`, `stock`, `d45`, `investigators`, `giving`, `fines`, `twenty`, `nothing` and `law`.
  - **Sets:** `buildHall()` (quartz floor with gold lines, red carpet, chiseled quartz pillars, a dark oak stage, a lectern, the price board in a gold frame, redstone lamps, the counter with coin stacks, sea lanterns, hanging lanterns), `buildMine()`, `buildCouncil()` (bookshelves, a three-block table with the deal paper and diamonds, iron double doors with an outside wall), `buildGolf()` and `buildCell()`.
  - **The Minecoin:** `makeCoinArt()` draws our own pixel coin (a gold disc with an M) as a texture; `makeCoin()` turns it into a 3D coin and `coinStack()` stacks them. It is also the GUI icon (`IMG.coin`).
  - **The board:** a canvas redrawn every frame by `drawBoard()`: ticker, price, change and a Monday-to-Friday chart with the cliff on Friday. `priceAt()` gives 50 in the hook, 10 until "jumps", then 50.
  - **Cast:**
    - the player and villager rigs from `../tax-evasion`;
    - `itemOn()`: 3D held items (pointer, spyglass, book, coins, golf club, pickaxe);
    - `KP()`: poses eased from keys;
    - `poseBlockrates()`, `poseSenator()` (coin shower, council, tiptoe, cheer, spyglass, whisper, writing, the cell), `poseBuddy()`, `poseCrowd()` (crowding, confusion, cheering, regret, the council vote, the miners) and `poseClerk()`;
    - `trap()` and the distance-driven leg cycles from `../tax-evasion` for clean walks.
  - **Look:**
    - `SETS`: the light, fog and exposure of each set;
    - `env()`: the flash on the jump, and dims under the GUI;
    - `camAt()`: every camera;
    - the Minecoin flights (`planFlights`) and particles.
  - **Overlay** (the game's font): `shareGUI`, `upGUI`, `weekGUI`, `dealGUI`, `buyGUI`, `newsGUI`, `jumpGUI`, `profitGUI`, `defGUI`, `cardsGUI`, `chatGUI`, `guiltyGUI`, `stockGUI` (on the game's book page), `probeGUI`, `penaltyGUI`, the titles and the captions.
  - **Also:** `buildCues()` (the game's sounds); `window.DBG` hands the rigs and `poseCast()` to `motion_check.mjs`.
- `make_skins.py`: draws the two politicians' 64×64 skins pixel by pixel into `tex/` (and `out/skins_preview.png`).
- `script.py`: the script GJ voiced (`LINES`: text, caption colours and pause after each line) and `SAY` (how the draft voice says "2012").
- `narration/`:
  - `narrate.py`: the draft voice;
  - `phrases.json` and `place_sp.py`: GJ's read split at its pauses (48 phrases);
  - `fix_el_endings.py`: statement endings that rose;
  - `place_read.py`: places the read and writes `words.json`, `caps.json` and `timing.json`; its `NUM` maps what speech recognition heard to the script's words ("10" to ten, "45" to forty-five, "mind" to mine);
  - `capwords.py`: the captions.
- `mix.py`: voice, plus a note-block score at 120 BPM whose sections follow `words.json`, plus the game's sounds, plus sub thumps (the jump, GUILTY, twenty years).
- `render.mjs`: `info`, `stills`, `video` and `thumb`.
- `motion_check.mjs`: the per-frame pop check (now generic: it reads `rigs` and `pose` from `window.DBG`).
- `get_assets.py`: copies the font, GUI, villagers, blocks (deepslate, quartz, gold, dark oak, redstone lamps, rails, torches, iron doors, iron bars) and sounds from GJ's game files, Blockrates from `../mascots/assets`, and three.js r170; then runs `make_skins.py`.

## Reuse
```bash
python get_assets.py --jar 26_3.jar --index 34.json --objects objects.zip
pip install pyloudnorm praat-parselmouth soundfile
python ../../shared/narration-check/check.py phrases el.wav --timeline tl.json --out narration/phrases.json   # tl.json: {"lines":[{"start":0,"end":<len>}]}
python narration/fix_el_endings.py el.wav el_fixed.wav 9,30,47       # phrase numbers whose statement ending rose
python narration/place_read.py el_fixed.wav
node render.mjs info && python mix.py
node motion_check.mjs
node render.mjs stills 1.5,7.5,19.0,24.5,35.0,39.8,59.5,66.8,72.0,84.5,99.5
node render.mjs video 0 1509 out/p1.mp4 & node render.mjs video 1509 3018 out/p2.mp4   # then concat and mux out/mix.wav
THUMB='{"t":0.9}' node render.mjs thumb    # the senator's coin shower from the hook's camera, no text
```
Before a read arrives, `python narration/narrate.py` makes a draft voice with the same outputs. For a new topic, change `script.py`, the anchors in `beats()`, the shots in `camAt()` and the panels; the five sets, the cast, the board and the coin carry over.

**YouTube copy:**
- **Title:** "Insider Trading in Minecraft".
- **Description:** "What if a senator knew the news before you did? 💰 / Insider trading, explained using Minecraft." plus `#minecraft #insidertrading #economics #bricksplained`.
- **Pinned comment:** "Would you have bought the shares if you heard the tip? 🤔"
- **Thumbnail:** no text.

## Gotchas
- **`H` is the frame height** (1920) in this page; the hall's coordinate helper is `HL(x, z)`.
- **Signs and panels inside blocks:** a plane placed inside a block row is hidden by those blocks (the mine sign lost the bottom of its letters until it moved in front of the vein).
- **The frame is narrow:** at 5–6 m a 9:16 camera sees only about ±1.8 m, so the council stands at ±1.75 m round a three-block table.
- **One set at a time:** every set is in the scene at once; `setAt(t)` moves the sun, fog and exposure to the set the camera is in, so keep it in step with `camAt()`.
- **The read:** GJ recorded the 99 s senator version, not the tightened ~70 s one; `script.py` holds what he said.

## What it can't do
- No lip sync; Blockrates and the senator act with arms, heads and timing.
- The GUI is drawn over the picture.
- The villagers can't hold items; the miners' pickaxes sit in front of their crossed arms.

## Dependencies (tested)
Node 22 + Playwright + Chrome (SwiftShader), three.js 0.170.0, ffmpeg; Python 3 with numpy, scipy, Pillow, soundfile, pyloudnorm, praat-parselmouth; `../../shared/narration-check` for the phrase times; `../../stickman-stories/ballhead-toon` for the draft voice.
