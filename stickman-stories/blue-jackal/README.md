# blue-jackal

The complete code behind The Blue Jackal (Fedora Fables, Dec 4 2026; 72.6 s, 33 lines, 1080×1920, 30 fps), a Panchatantra fable from India in The Pearl Vase's no-outline look.

A skinny jackal running from the town dogs lands in a vat of blue dye. Back in the jungle nobody has seen a blue animal, so he says the gods made him king, and the lion, tiger and elephant serve him. He chases every other jackal out so none can smell what he is. At the full moon his old pack howls, he can't hold it in and howls back, and he flees leaving blue footprints: you can change your color, but not who you are.

![preview](preview.png)

**Used in:** made for Fedora Fables (Dec 4 2026), with the YouTube title "The Jackal Who Turned Blue and Became King. **Thumbnail:** the crowned blue jackal grinning, caption "jackal." (`THUMB_T = ('blue', 0.9)`). **Render:** about 40 min on 2 cores (the jungle is the slowest set).". Nothing was re-run when this line was added.

**Title:** The Jackal Who Turned Blue and Became King. **Thumbnail:** the crowned blue jackal grinning, caption "jackal." (`THUMB_T = ('blue', 0.9)`). **Render:** about 40 min on 2 cores (the jungle is the slowest set).

## Files
- `README.md`: this file
- `build.py`: Builds this cut-out ball-head episode from scratch: narration -> word captions -> sound -> 3D picture -> one mp4 (1080x1920, 30 fps, AAC 192k).
- `look.py`: This episode's look: ../myth-kit/myth_look.py (the Pearl Vase "(no outline)" look). Import it before anything that imports the kit's stage.
- `preview.png`: the preview above
- `scenes.py`: The Blue Jackal: one scene per narration line, cut like The Pearl Vase (a new set-up every 1-2 s on the caption beats, slow push-ins and drifts) in its no-outline look, with the ball-head animals of …
- `story.py`: The Blue Jackal: an Indian fable from the Panchatantra (about 200 BC), retold for Fedora Fables in the Pearl Vase "(no outline)" look. A skinny jackal steals scraps in town, the dogs chase him into a dyer's vat, and …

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
