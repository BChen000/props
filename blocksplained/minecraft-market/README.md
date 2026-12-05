# minecraft-market: The complete code behind "Supply and Demand in Minecraft", the first Blocksplained Short (Dec 2026; 43.0 s, 1,290 frames, 1080×1920, 30 fps), a three.js Minecraft village explainer with a real price simulation and an ElevenLabs narrator.

![preview](preview.png)

A farmer sells apples for 3 emeralds. A crowd of 11 buyers arrives and the price climbs to 7, buyers who won't pay that walk off (Steve too), two more farmers throw 24 apples onto the stall, the price falls, overshoots to 3 and settles at 4, a supply/demand graph shows where the curves cross, and Steve finally buys his apple.

**Used in:** "Supply and Demand in Minecraft" on GJ's Rabbit Tales channel, being rebranded as **Blocksplained** (Dec 5 2026). GJ chose the ElevenLabs version ("eleven labs is good!"). Verified from a fresh copy of this folder: `get_assets.py` on GJ's 26_3.jar / asset index 34 / objects.zip, `render.mjs info`, stills, `thumb` and a 60-frame video; `narration/narrate.py` (0 of 16 sentences ending high, 14/14 lines heard right by Whisper); `place_elevenlabs.py` rebuilt `caps.json` byte-identical to the published one; `mix.py`; the thumbnail matched the delivered one pixel for pixel. The full 1,290-frame render was done before packaging (two halves in parallel, ~0.5 s a frame each on 2 cores, ~5.5 min).

## Files
- `index.html`: the whole Short as one three.js page (r170, WebGL in headless Chrome on SwiftShader). Sections:
  - **World:** grass, dirt paths, the apple stall (log posts, a striped red/white wool awning, an "APPLES n 🟩" sign drawn on a canvas in the game font), five houses, 13 oak trees, a well, barrels and hay, 420 swaying flowers and grass tufts, drifting clouds, sun shadows and fog.
  - **Characters:** Minecraft player and villager models built from boxes with the game's UV layout (`boxUV`), rigged at the neck, shoulders and hips; villagers are composited from base + biome type + profession textures; chickens peck and wander.
  - **Animation:** keyframes with easing (`K`), anticipation (`antic`), overshoot (`back`), `hop()` with squash and stretch, walk cycles driven by distance walked, head looks, slumps, head shakes and nods.
  - **Simulation** (`runSim`): price discovery with momentum. Each buyer has a top price (`BUY`, Steve 5); demand is a smooth count of the present buyers who'd pay the price, supply is min(stock, 2.5 × price); the price accelerates by (demand − supply) with damping, so it overshoots like the real thing. Buyers leave (head shake, angry cloud) when the price passes their top and come back (hop, green sparkles) when it drops; their walks are planned from those events.
  - **Apples:** 24 thrown apples are ballistic with bounces (`buildApples`), and the stall's stock only goes up when one lands; those landings drive the camera shake and the pop sounds.
  - **Cameras** (`camAt`): 12 shots: crane-in, side tracking, over-the-shoulder, low angle at the charging crowd, orbit, punch-in, high angle, from behind the heap, dutch, the graph push, the buy two-shot and a crane-out; plus slight handheld drift.
  - **Overlay:** the game's bitmap font (`ascii.png`) with outline and shadow, the APPLE MARKET panel (price, apples, buyers with ▲/▼ flashes), 1–3 word captions from `caps.json` popping in with overshoot, the SUPPLY & DEMAND title and the graph (curves draw in, the dot replays the simulated price, FAIR PRICE!).
  - `window.CLEAN` hides the overlay, `window.TCAM` overrides the camera and `setSize()` changes the frame (used by `../channel-art`).
- `serve.mjs`: a tiny static server, so the page can load its textures.
- `render.mjs`: `info` (writes `out/cues.json`, the sound cues), `stills`, `thumb` and `video <from> <to> <out.mp4>` (JPEG screenshots piped into ffmpeg).
- `get_assets.py`: copies the textures, skins, font and 16 sounds out of GJ's own game files into `tex/` and `snd/`, and three.js into `three.module.js` (all gitignored).
- `caps.json`: the captions of the published (ElevenLabs) version.
- `narration/`: the offline narrator, if ElevenLabs isn't used:
  - `narrate.py`: the 14 lines (`L`: start time, text, caption colours), spoken whole by `../../stickman-stories/ballhead-toon/voice.py` with an `am_michael:0.5+am_fenrir:0.5` blend at speed 1.0 (about 122 Hz, closest to GJ's ElevenLabs "Narration" reference at about 115 Hz). It writes `out/narration/` (`vo.wav` polished at 48 kHz, `vo_raw.wav`, `words.json` with every word's time, `caps.json`).
  - `strict_endings.py`: GJ's rule, "NEVER end sentences with a HIGHER pitch unless it is a QUESTION". It replaces `voice._settle`: from the last stressed syllable to the last voiced frame the pitch falls smoothly, never rises, and ends at least 4 st under the sentence's median; exclamations are spoken as statements (captions keep the "!"). Then a closed loop renders the sentence, finds any frame where the rendered pitch (librosa pyin) still rises in that stretch, pushes those frames down and renders again (up to 4 times).
  - `ending_check.py`: every sentence's last word, from its peak: rise and end against the median (`HIGH` flags a failure).
- `place_elevenlabs.py`: puts an ElevenLabs read on the video. `SP` lists the read's speech spans per line (`--pauses` prints the pauses of a new read), `TGT` the beat each line starts on; word times come from the Kokoro narration's, stretched onto each span. Writes `out/vo_el.wav` and `caps.json`.
- `mix.py`: voice + the note-block harp bed (from the game's harp sound, I–V–vi–IV at 112 BPM) + the game's sound effects at the cue times, ducked under the voice: `out/mix.wav`.

## Reuse
```bash
python get_assets.py --jar <client.jar> --index <assets/indexes/N.json> --objects <assets/objects or a zip>
node render.mjs info                              # out/cues.json
node render.mjs stills 8.0,17.0,21.0,35.6          # look first
node render.mjs video 0 645 out/p0.mp4 & node render.mjs video 645 1290 out/p1.mp4; wait
# voice: ElevenLabs (as published)…
python narration/narrate.py                        # also needed for its word times
python place_elevenlabs.py elevenlabs.mp3          # out/vo_el.wav + caps.json
# …or the offline narrator: cp out/narration/caps.json . && VO=out/narration/vo.wav python mix.py
python mix.py                                      # out/mix.wav
printf "file 'p0.mp4'\nfile 'p1.mp4'\n" > out/list.txt
ffmpeg -f concat -safe 0 -i out/list.txt -i out/mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -shortest out/short.mp4
node render.mjs thumb                              # out/thumb.jpg
```
Captions are drawn into the frames, so render the video after `caps.json` is final. For a new topic, keep the world, characters, overlay and cameras and rewrite the script, `runSim`/`animate` beats and `L`/`TGT`.

**YouTube copy GJ approved:** title "Supply and Demand in Minecraft" (the series format: "<Topic> in Minecraft"); description "Why do prices go up and down? 🍎 / Supply and demand, explained in under a minute." then `#minecraft #supplyanddemand #economics #blocksplained`; pinned comment "Would you pay 7 emeralds for one apple? 🍎"; thumbnail with no text (`render.mjs thumb`).

## Gotchas
- **Mojang's files are never committed.** `get_assets.py` pulls them from GJ's own game files each session. GJ's objects.zip names objects `<hash>.ogx`; a normal `assets/objects` folder works too.
- **The page must be served over http** (textures are drawn into canvases); `serve.mjs` does it, so don't open the file directly.
- **Captions are baked in:** a new voice means a new `caps.json` and a full re-render.
- **Narration windows are tight:** at the reference's ~180 wpm the 14 lines ran ~3 s past their beats; at speed 1.0 with a few trimmed words they fit. `narrate.py` prints OVER/SHIFT for lines that run into the next beat. GJ's ElevenLabs read is slower; placed line by line it lands up to 0.5 s late after 30 s, which was fine.
- **`ending_check.py` counts a rise *into* the last word's stressed syllable as normal** ("the price → DROPS"); only a rise after that syllable's peak breaks GJ's rule.
- **Whisper hears "way more" as "weigh more"** over music. They sound the same, so it's not a voice error.
- **Over-the-shoulder shots:** the tall frame is narrow; with Steve 2–3 m from the camera, keep 15°+ between him and the subject or he hides it.
- **The HTTP server, Chrome and renders stop a few minutes after a turn ends** in cloud sessions: run the two halves and wait for them in the same turn.

## What it can't do
- No lip sync or faces: Minecraft characters show feeling through body language only.
- Walks are planned from simulation events, not steered, so buyers can pass through each other.
- The thrown apples bounce toward fixed heap slots rather than piling with real contact physics.
- One set (the village market); a new topic needs new set pieces in `buildWorld`.

## Dependencies (tested)
Node 22 with Playwright 1.63 and Google Chrome (SwiftShader WebGL), three.js 0.170.0, ffmpeg; Python 3.13 with numpy, scipy, soundfile, pyloudnorm, librosa 0.11; for the offline narrator `../../stickman-stories/ballhead-toon` (`./setup.sh stickman-stories`: kokoro-onnx 0.6.1, misaki 0.7.4, full-precision Kokoro v1.0) and `../../shared/narration-check` (Whisper small.en int8, sherpa-onnx).
