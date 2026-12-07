# ten-suns

The complete code behind The Ten Suns (Fedora Fables, Dec 4 2026; 73.4 s, 33 lines, 1080×1920, 30 fps), a Chinese myth in The Pearl Vase's no-outline look.

Ten sun brothers take turns crossing the sky until one morning all ten rise at once and scorch the land. The emperor sends for the greatest archer, who climbs the tallest mountain and shoots them down one by one; each sun falls as a three-legged golden crow. When he reaches for the last arrow it's gone: the emperor slipped it out, because without one sun the world would freeze. That's why there's one sun, and why it hides behind the mountains every evening.

![preview](preview.png)

**Used in:** made for Fedora Fables (Dec 4 2026), with the YouTube title "Why the Sky Only Has One Sun. **Thumbnail:** the archer drawing his bow under the suns, caption "bow." (`THUMB_T = ('climb', 2.32)`). **Render:** about 25 min on 2 cores.". Nothing was re-run when this line was added.

**Title:** Why the Sky Only Has One Sun. **Thumbnail:** the archer drawing his bow under the suns, caption "bow." (`THUMB_T = ('climb', 2.32)`). **Render:** about 25 min on 2 cores.

## Files
- `README.md`: this file
- `build.py`: Builds this cut-out ball-head episode from scratch: narration -> word captions -> sound -> 3D picture -> one mp4 (1080x1920, 30 fps, AAC 192k).
- `look.py`: This episode's look: ../myth-kit/myth_look.py (the Pearl Vase "(no outline)" look). Import it before anything that imports the kit's stage.
- `preview.png`: the preview above
- `scenes.py`: The Ten Suns: one scene per narration line, cut like The Pearl Vase (a new set-up every 1-2 s on the caption beats, slow push-ins and drifts) in its no-outline look.
- `story.py`: The Ten Suns: Chinese myth (Hou Yi and the ten suns, told since the Huainanzi, 2nd century BC), retold for Fedora Fables in the Pearl Vase "(no outline)" look. Ten sun brothers take turns crossing the sky until one …

## Reuse
Run `./setup.sh stickman-stories` from the repo root once, then `pip install praat-parselmouth` (the narrator needs it). Then run `python build.py` in this folder. `python build.py --thumb` writes `out/thumb.png`.
- **Shared parts:** the look, cast, cameras and narrator live in `../myth-kit` (see its README); the renderer is `../ballhead-toon`.
- **Before a render:** speak the narration alone (`python ../myth-kit/narrate_only.py .`, about a minute), then check it by pitch (`python ../myth-kit/prosody_check.py . --plot`) and by speech recognition (`shared/narration-check`).
- **GJ's notes that shaped it** (Dec 4 2026): stories from mythology and folklore of different places, with a build-up to the ending so viewers keep watching; characters of our own; no voice that "moans". After an ElevenLabs example he asked for our own unique voice that ends every sentence low, never high like a question. That voice is `../myth-kit/narrator.py`.
- **YouTube copy:** `YOUTUBE` in `story.py`. GJ asked for real descriptions for these three (a two-line premise without the twist, the myth it's based on, hashtags), not the title repeated.

## Gotchas
None recorded when this prop was added; add any you run into.

## What it can't do
Not recorded when this prop was added.

## Dependencies (tested)
Installed by `./setup.sh stickman-stories` (the `../ballhead-toon` stack, through `../myth-kit`); versions weren't recorded for this episode.
