# fence-two-sum: The complete code behind "Two Sum in Minecraft", the fifth Blocksplained Short (Dec 2026; 56.7 s, 1,701 frames, 1080×1920, 30 fps), a three.js story Short in which Sussy Steve is wedged in an oak fence and gets out by solving LeetCode's Two Sum with Blockrates' hints.

![preview](preview.png)

Sussy Steve is stuck! The Short opens on his panic face (drawn onto his own skin) as he thrashes between the fence rails, then shows him from the side and from behind, legs kicking. A sign says SOLVE TWO SUM TO GET OUT, and "if he can't solve it, he gets the piston": the camera pans behind the fence to a sticky piston with an end rod on its face aimed at him (GJ's reference), which jabs (STICKY PISTON tag). It inches closer after each wrong answer and retracts when he solves it. A slot panel shows `nums = [4, 11, 2, 7, 15]`, `target = 9`. Wrong guess 1: the two smallest (4 + 2 = 6), red X, he struggles. Wrong guess 2: brute force, arcs over every pair until 2 + 7, then the check counter runs to 499,999,500,000 for a million numbers and "Time Limit Exceeded", he struggles again. Blockrates walks in: hint 1 (9 − 4 = 5, "4 needs a 5"), hint 2 (remember what you've seen). Steve cheers "A HASH MAP!" and walks the list with the hotbar selector: need, "seen? no", the emerald flies into a Hash Map panel… until 7 needs 2 and 2 is in the map: `return [2, 3]`. The top rail snaps, he pops out, "Advancement Made! Two Sum Solved", TWO SUM title.

**Used in:** Blocksplained, Dec 5 2026, built from `../washing-machine-puzzle` (same rigs, GUI, captions, wipes, mix). GJ's direction: start like the washing machine one ("Sussy Steve is stuck!"), Steve stuck in the fence like his reference picture (leaning out, panicked), struggling after each wrong answer, dynamic, expressive and fluid. Verified: stills of every shot, full render as two halves (~1 s a frame each on 2 cores, ~15 min), `mix.py` (−16.3 LUFS, −1 dBFS) with the offline scratch voice.

## Files
- `index.html`: the whole Short. Settings at the top: `NUMS`/`TARGET`, `HIP`/`LEAN` (where and how far forward he's wedged), rail heights, `STRUG` (struggle bursts: start, end, strength), `STEP` (hash-map walk beats), shot cuts `T`.
  - **Face:** Sussy Steve keeps his own skin face (GJ's note); `makeFaces()` still builds panic/strain/happy textures if a later Short wants them.
  - **Stuck rig:** `stuckPose()` pivots the root about the hips so the torso goes between the rails, counter-rotates the legs to dangle behind, lifts the head to the camera, and drives kicks, head shakes, roll/yaw wiggle and post-pushing arms from `strug(t)`. `fenceShake()` rattles the nearby posts and rails and throws the top rail on the escape.
  - **GUI:** `listPanel()`, `guessGUI()`, `bruteGUI()`, `needGUI()`, `mapGUI()` (chest-style slots, emeralds with stack counts, the hotbar selector as the pointer), `passTag()`, `chat()`, `toast()`.
- `get_assets.py`: adds grass, dirt path, trees, flowers and fence/wood/hurt/attack sounds to the washing-machine list.
- `narration/narrate.py`: the 16-line script and the offline scratch voice; `caps.json` comes from it.
- `warp.json`: video time → animation (scratch) time at every line's start and end in GJ's read.
- `narration/place_sp.py`: the read's speech spans per line, and `PISTON`, the extra line's spans.
- `narration/inplace_line.py`: puts the piston line into the placed read, adds its captions, writes `insert.json` (the video window that plays the piston pan; `renderAt` runs the struggle there at anim 6.4–8.8 s) and rebuilds `warp.json`. `narration/insert_line.py` splices a line into a read that lacks it (offline voice, or `LINE_WAV`).
- **Piston:** `buildPiston()` (sticky piston at z −2.55, end rod 0.95 long on the face, redstone torch on cobblestone beside it), `pistonExt(t)` (inches 0.2 then 0.42 of a block after the wrong answers, retracts at the answer), the orbit in `camAt` while `INS` is set; its pan sounds are added in video time by `mix.py` from `insert.json`. `narration/fix_el_endings.py` now also takes one span of a line (`13.0`).
- `narration/make_ahh.py`: Steve's struggle yells (`snd/ahh1–5.ogg`), offline Kokoro takes stretched, pitched to ~200–270 Hz and shaken; an original stand-in for the "ahhh" in GJ's reference clip, which came from another creator's video.
- `mix.py`: voice + note-block soundtrack by section + cues.

## Reuse
```bash
./setup.sh stickman-stories; pip install librosa pyloudnorm praat-parselmouth onnx
python get_assets.py --jar 26_3.jar --index 34.json --objects objects.zip
python narration/make_ahh.py
python narration/narrate.py && cp out/narration/caps.json caps.json
ffmpeg -i el.mp3 -ac 1 -ar 48000 el/el2.wav; python narration/fix_el_endings.py el/el2.wav el/el2_fixed.wav 8,11,13; python place_elevenlabs.py el/el2_fixed.wav
python narration/inplace_line.py el/el2_fixed.wav "If he can't solve it, he gets the piston." piston
node render.mjs info && VO=out/vo_el.wav python mix.py
node render.mjs video 0 850 out/p1.mp4 & node render.mjs video 850 1701 out/p2.mp4   # concat + mux out/mix.wav
THUMB='{"t":0.3,"pos":[1.0,1.3,2.5],"tgt":[0.5,0.95,0.6],"fov":52}' node render.mjs thumb
```
`warp.json` (built by `inplace_line.py`) comes from the line starts and ends in `out/narration/words.json` (scratch) and `out/words_el.json` (the read), plus the end at read end + 1.25 s → 56.5.

**YouTube copy:** title "Two Sum in Minecraft"; description "Can you find two numbers that add up to 9 in one pass? 💎 / Two Sum, explained in under a minute." + `#minecraft #leetcode #coding #blocksplained`; pinned comment "What's the first thing you'd try: sorting, brute force or a hash map? 🧠".

## Gotchas
- **Close-ups:** his head sits ~0.75 in front of the fence; cameras closer than z ≈ 2.1 end up inside it.
- **Struggle reads best in the close-ups:** the shake is scaled down in the wide GUI shots (`close` in `camAt`).
- Tall grass is kept out of a box around the fence gap and the sign, or it blocks the behind and sign shots.
- `STRUG` bursts over 0.5 switch to the panic/strain faces; keep calm stretches under 0.3.

- `fix_el_endings.py`'s last-word finder can grab the wrong word on long lines: check its before/after print (on the first read it misfired on lines 1 and 11).

## What it can't do
- No lip sync; faces are swapped textures, not blended.
- The hash map shows four slots (the walk stops at index 3).

## Dependencies (tested)
Node 22 + Playwright + Chrome (SwiftShader), three.js 0.170.0, ffmpeg; Python 3 with numpy, scipy, soundfile, pyloudnorm, librosa, praat-parselmouth; offline narrator from `../../stickman-stories/ballhead-toon`.
