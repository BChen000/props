# castle-bees

The complete code behind Castle Bees (Dec 1 2026; 73.6 s, 2,208 frames, 1080×1920, 30 fps). It's a practice video made to copy GJ's cheese-and-pirates reference as closely as possible, beat for beat, with bees and knights in place of cheese and pirates.

Enemy knights march on the castle. While everyone grabs a sword, one guard carries beehives up the wall. Then he picks the oldest hives, locks the biggest in a crate nobody may touch and slaps a hungry guard's hand. That night he lies on the crate through a blizzard to keep the bees warm. In the morning he waits until he can see the knights' mustaches, and every hive drops at once. Warm, old, packed hives: the bees crawl through every gap in the armour, and with the enemy that close, not a single one misses.

![preview](preview.png)

**Used in:** the practice video sent to GJ on Dec 1 2026 for his notes on the style.
- **GJ's notes on the first cut:** "THIS IS ALMOST PERFECT", but the voice was "what's still holding it back", and a hive clipped into the crate. Version 2 (the code here) answers both:
  - **Voice:** GJ picked sample B (`am_eric` + `am_fenrir`) from four 16 s samples of the opening. `../ballhead-toon/voice.py` speaks it.
  - **Crate:** the shot now lowers the hive into a hollow crate.
- **GJ's notes on version 2:** "That's when he acts. He rips off the blanket." was "a bit too quick", "check your tones to really sell the emotion", and "close" at the end was said in the wrong sense. Version 3 (the code here) fixes all three:
  - **"close":** forced with `[close](/klˈOs/)`. `out/pronunciation.txt` now lists every heteronym before a render.
  - **The beats:** each gets its own pause and speed. See the comments in `story.py`.
- **How it was checked:**
  - **Shots:** every shot was looked at on a contact sheet of shot middles at 270×480, and the key frames side by side with the reference. The new crate shot was checked in stills from the camera and from the side.
  - **Narration:** Whisper heard every line as written, with two exceptions. It heard "knights" as "nights". And where a sentence runs on into the next line without a pause, one line's 50 ms check padding caught the start of the next word.
  - **Cuts:** the shot cuts land on the same words as in version 1.
- **The render (version 3):** 57 minutes on 2 cores (1.0–2.0 s a frame, 1.6 on average). In version 2, fixing the crate shot took two more re-renders of that scene, at 3 minutes each (`--only 8`).
- **Checked from a fresh clone of the branch:** the narration came out sample-identical to the delivered one, with an identical timeline (lines, word times and captions). `out/pronunciation.txt` and three 1080×1920 frames were byte-identical to the working copy's. The frames were at 6.0 s, at 47.3 s (the blanket rip) and at 72.3 s (the punchline).

## Files
- `story.py`: the 28 narration lines (scene, caption[, what is said, dict(speed, gap)]), the voice (`am_eric:0.5+am_fenrir:0.5` at 1.11), the music level, the sound effects by shot, the thumbnail frame (scene, seconds into it; `THUMB_CAPTION` keeps its caption) and the YouTube title and description (`YOUTUBE`).
  - **The dramatic beats:** their own speeds and pauses. "That's when he acts." is said at 0.95 with 0.5 s after it, there's a beat after each "closer", "Now!" is at 0.9, and the punchline is at 0.95 after a 0.45 s pause.
  - **The forced pronunciations:** `[close](/klˈOs/)`.
  - **Scenes with several lines:** `closer`, `acts` and `end` are split into lines so they can pause. Their shots still cut on the same words.
  - **`PROSODY = None`:** v3 was spoken before `../ballhead-toon/voice.py` got its delivery controls (real comma pauses, rising questions, lifted exclamations). With it off, the narration still rebuilds sample-identical to v3's (checked after the change).
- `scenes.py`: one scene per line, with 2–5 shots each. `beats(x, *words)` cuts on word positions in the line (each at the start of the caption showing that word), so the cuts follow any voice.
  - **The cast:** the hero in a yellow "B" cap, the captain, the guards, the knights and their general.
  - **Camera helpers:** `inner()` / `imove()` put the camera on the courtyard side of the wall walk.
  - **Crowds and props:** `army()` lays out ranks of knights; `hives_on_wall()`, `torches()` and `hugging_hero()` place the rest.
- `build.py`: narration (`../ballhead-toon/voice.py`) → reference-style captions → cut times (a whoosh on each) → sound effects placed by shot → mix → picture → mp4 + thumbnail. It writes the transcript to `out/script.txt` (for `../../shared/narration-check`) and every heteronym's pronunciation to `out/pronunciation.txt`.
  - `--stills`, `--frames t1,t2`, `--only k`, `--audio-only`, `--thumb`.
  - `RES=540x960` renders drafts at half size.

## Reuse
1. Copy the folder.
2. Write new lines in `story.py`.
3. Rewrite the scenes for the new story, keeping the helpers.
4. Run `python build.py --audio-only` first: it prints each line's timing and every heteronym. `out/timeline.json` has every word's time, and the shots cut on word positions.
   - Read `out/pronunciation.txt`.
   - Run `../../shared/narration-check` on `out/script.txt`.
   - Listen to `out/mix.wav` for pace before the hour-long render. Give each dramatic beat a pause and a speed.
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
