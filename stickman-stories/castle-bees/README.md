# castle-bees

The complete code behind Castle Bees (Dec 1 2026; 70.2 s, 2,105 frames, 1080×1920, 30 fps). It's a practice video made to copy GJ's cheese-and-pirates reference as closely as possible, beat for beat, with bees and knights in place of cheese and pirates.

Enemy knights march on the castle. While everyone grabs a sword, one guard carries beehives up the wall. Then he picks the oldest hives, locks the biggest in a crate nobody may touch and slaps a hungry guard's hand. That night he lies on the crate through a blizzard to keep the bees warm. In the morning he waits until he can see the knights' mustaches, and every hive drops at once. Warm, old, packed hives: the bees crawl through every gap in the armour, and with the enemy that close, not a single one misses.

![preview](preview.png)

**Used in:** the practice video sent to GJ on Dec 1 2026 for his notes on the style.
- **GJ's notes on the first cut:** "THIS IS ALMOST PERFECT", but the voice was "what's still holding it back", and a hive clipped into the crate. Version 2 (the code here) answers both:
  - **Voice:** GJ picked sample B (`am_eric` + `am_fenrir`) from four 16 s samples of the opening. `../ballhead-toon/voice.py` speaks it.
  - **Crate:** the shot now lowers the hive into a hollow crate.
- **How it was checked:**
  - **Shots:** every shot was looked at on a contact sheet of shot middles at 270×480, and the key frames side by side with the reference. The new crate shot was checked in stills from the camera and from the side.
  - **Narration:** Whisper heard every line as written, with two exceptions. It heard "knights" as "nights". And where a sentence runs on into the next line without a pause, one line's 50 ms check padding caught the start of the next word.
  - **Cuts:** the shot cuts land on the same words as in version 1.
- **The render:** 56 minutes on 2 cores (1.1–2.1 s a frame, 1.6 on average). Fixing the crate shot took two more re-renders of that scene, at 3 minutes each (`--only 8`).
- **Checked from a fresh clone of the branch:** the narration came out sample-identical to the delivered one, with an identical timeline (lines, word times and captions). Three 1080×1920 frames (6.0 s, 18.2 s in the new crate shot, and 25.0 s) were byte-identical to the working copy's.

## Files
- `story.py`: the 24 narration lines (scene, caption[, text, options]), the voice (`am_eric:0.5+am_fenrir:0.5` at 1.11; "Now!" at 0.9), the music level, the sound effects by shot and the thumbnail frame (scene, seconds into it).
- `scenes.py`: one scene per line, with 2–5 shots each. `beats(x, *words)` cuts on word positions in the line (each at the start of the caption showing that word), so the cuts follow any voice.
  - **The cast:** the hero in a yellow "B" cap, the captain, the guards, the knights and their general.
  - **Camera helpers:** `inner()` / `imove()` put the camera on the courtyard side of the wall walk.
  - **Crowds and props:** `army()` lays out ranks of knights; `hives_on_wall()`, `torches()` and `hugging_hero()` place the rest.
- `build.py`: narration (`../ballhead-toon/voice.py`) → reference-style captions → cut times (a whoosh on each) → sound effects placed by shot → mix → picture → mp4 + thumbnail.
  - `--stills`, `--frames t1,t2`, `--only k`, `--audio-only`, `--thumb`.
  - `RES=540x960` renders drafts at half size.

## Reuse
1. Copy the folder.
2. Write new lines in `story.py`.
3. Rewrite the scenes for the new story, keeping the helpers.
4. Run `python build.py --audio-only` first: it prints each line's timing. `out/timeline.json` has every word's time, and the shots cut on word positions.
5. Check every shot before the full render. Render the middle frame of each shot at 270×480 into one sheet: a frame per cut, found by stepping each scene's `draw()` and watching its `cut` clock restart, as `cut_times()` in `build.py` does.

## Gotchas
- **Read the kit's gotchas first:** `../ballhead-toon/README.md` covers the tall frame, cameras inside the wall, the battlements hiding the gaps and purple `mad` heads. They cost most of the fixes here.
- **Shots and sounds follow words, not caption numbers:**
  - **Why:** a new voice or speed changes which words share a caption.
  - **Shots:** `beats()` takes word positions.
  - **Sound effects:** `EVENTS` are (scene, shot, seconds into the shot, kind, gain). `build.py` turns them into scene times from the cuts.
- **One scene's set is built per process:** the night scenes use `castle(lib, night=True)` (snow on the battlements). The one night flashback inside a day scene (`why`) passes `env=night_env()` over the day set.

## What it can't do
- **Lying poses:** the hero lying on the crate is a standing pose rotated onto its front, so his face is hidden. Close-ups use a kneeling sprawl over the crate instead.
- **Falling hives:** they don't break apart. A puff and a swarm cover the hit.

## Dependencies (tested)
Those of `../ballhead-toon`, including its narrator: run its `get_fonts.py` and `get_voice.py` once, or `../../setup.sh stickman-stories`. Also `../ballhead-kit`, for the scene spans and the syllable caption timing that is the fallback.
