# anansi

Anansi Buys the Stories (Fedora Fables, Dec 5 2026), in The Pearl Vase's no-outline look. Anansi Buys the Stories: Ashanti folktale (Ghana, West Africa), retold for Fedora Fables in the Pearl Vase "(no outline)" look. Every story belongs to the Sky God, locked in a golden box. A tiny spider, Anansi, climbs up to buy them, and the price is the python, the leopard and the hornets. He tricks all three, climbs back up, and the Sky God opens the box. The ending: why West Africa's old stories are called spider stories.

![preview](preview.png)

**Used in:** made for Fedora Fables (Dec 5 2026), with the YouTube title "How a Spider Bought Every Story in the World". Nothing was re-run when this line was added.

**Title:** How a Spider Bought Every Story in the World

**Description:**

Every story in the world belongs to the Sky God, and kings have failed to buy them. Then a tiny spider climbs up and asks for the price.

Based on the Ashanti folktale of Anansi and the Sky God, from Ghana in West Africa.

#shorts #folklore #anansi #mythology

**Narration:** GJ's ElevenLabs read, `narration.mp3`. `../myth-kit/ext_voice.py` times the scenes and captions to it with the Zipformer recognizer from `kids-songs/shorts-studio/models`.

## Files
- `README.md`: this file
- `build.py`: Builds this cut-out ball-head episode from scratch: narration -> word captions -> sound -> 3D picture -> one mp4 (1080x1920, 30 fps, AAC 192k).
- `look.py`: This episode's look: ../myth-kit/myth_look.py (the Pearl Vase "(no outline)" look). Import it before anything that imports the kit's stage.
- `narration.mp3`: GJ's ElevenLabs read
- `preview.png`: the preview above
- `scenes.py`: Anansi Buys the Stories: one scene per narration line in the no-outline look, cut on the caption beats.
- `story.py`: Anansi Buys the Stories: Ashanti folktale (Ghana, West Africa), retold for Fedora Fables in the Pearl Vase "(no outline)" look. Every story belongs to the Sky God, locked in a golden box. A tiny spider, Anansi, …

## Reuse
Run `./setup.sh stickman-stories` from the repo root once, then `python build.py` in this folder (`--stills` for one frame per scene). Output: `out/anansi.mp4` and `out/thumb.png`.

## Gotchas
None recorded when this prop was added; add any you run into.

## What it can't do
Not recorded when this prop was added.

## Dependencies (tested)
Installed by `./setup.sh stickman-stories` (the `../ballhead-toon` stack, through `../myth-kit`); versions weren't recorded for this episode.
