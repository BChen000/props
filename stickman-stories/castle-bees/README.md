# castle-bees

The complete code behind Castle Bees (Dec 1 2026; 71.2 s, 2,136 frames, 1080×1920, 30 fps). It's a practice video made to copy GJ's cheese-and-pirates reference as closely as possible, beat for beat, with bees and knights in place of cheese and pirates.

Enemy knights march on the castle. While everyone grabs a sword, one guard carries beehives up the wall. Then he picks the oldest hives, locks the biggest in a crate nobody may touch and slaps a hungry guard's hand. That night he lies on the crate through a blizzard to keep the bees warm. In the morning he waits until he can see the knights' mustaches, and every hive drops at once. Warm, old, packed hives: the bees crawl through every gap in the armour, and with the enemy that close, not a single one misses.

![preview](preview.png)

**Used in:** the practice video sent to GJ on Dec 1 2026 for his notes on the style.
- **How it was checked:** every shot was looked at on a contact sheet of shot middles at 270×480, and the key frames side by side with the reference.
- **The render:** 56 minutes on 2 cores (1.2–2.0 s a frame), plus 2 minutes to redo one shot whose camera had ended up inside the stairs.
- **Checked from a fresh clone of the branch:** `build.py --frames 6.0,25.0` spoke the narration from scratch, byte-identical to the delivered one, with an identical timeline. Both 1080×1920 frames were byte-identical to the same frames from the working copy.

## Files
- `story.py`: the 24 narration lines (scene, caption), the voice (`am_eric` at 1.06), the music level, the timed sound effects and the thumbnail frame.
- `scenes.py`: one scene per line, with 2–5 shots each on the caption beats.
  - **The cast:** the hero in a yellow "B" cap, the captain, the guards, the knights and their general.
  - **Camera helpers:** `inner()` / `imove()` put the camera on the courtyard side of the wall walk.
  - **Crowds and props:** `army()` lays out ranks of knights; `hives_on_wall()`, `torches()` and `hugging_hero()` place the rest.
- `build.py`: narration → reference-style captions → cut times (a whoosh on each) → mix → picture → mp4 + thumbnail.
  - `--stills`, `--frames t1,t2`, `--only k`, `--audio-only`, `--thumb`.
  - `RES=540x960` renders drafts at half size.

## Reuse
1. Copy the folder.
2. Write new lines in `story.py`.
3. Rewrite the scenes for the new story, keeping the helpers.
4. Run `python build.py --audio-only` first: it prints each line's timing, and `out/timeline.json` has the caption beats the shots cut on.
5. Check every shot before the full render. Render the middle frame of each shot at 270×480 into one sheet: a frame per cut, found by stepping each scene's `draw()` and watching its `cut` clock restart, as `cut_times()` in `build.py` does.

## Gotchas
- **Read the kit's gotchas first:** `../ballhead-toon/README.md` covers the tall frame, cameras inside the wall, the battlements hiding the gaps and purple `mad` heads. They cost most of the fixes here.
- **One scene's set is built per process:** the night scenes use `castle(lib, night=True)` (snow on the battlements). The one night flashback inside a day scene (`why`) passes `env=night_env()` over the day set.

## What it can't do
- **Lying poses:** the hero lying on the crate is a standing pose rotated onto its front, so his face is hidden. Close-ups use a kneeling sprawl over the crate instead.
- **Falling hives:** they don't break apart. A puff and a swarm cover the hit.

## Dependencies (tested)
Those of `../ballhead-toon` (run its `get_fonts.py` once), plus `../../kids-songs/storytime-narrator` (Kokoro v1.0 models via its `get_models.py`) and `../ballhead-kit` (caption timing helpers).
