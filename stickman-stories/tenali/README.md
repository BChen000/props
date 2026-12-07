# tenali

The Thieves Who Watered the Garden (Fedora Fables, Dec 6 2026), in The Pearl Vase's no-outline look. A folktale of Tenali Rama, court poet of Vijayanagara (16th century). In a drought, Tenali spots two thieves behind his bushes, tells his wife loudly that the jewels are going down the well, and drops in a chest of rocks. The thieves haul water all night, pouring it over his garden, and at sunrise find only rocks. "Thank you. I haven't been able to water that garden in weeks."

![preview](preview.png)

**Used in:** made for Fedora Fables (Dec 6 2026), with the YouTube title "He Tricked Thieves Into Doing His Chores". Nothing was re-run when this line was added.

**Title:** He Tricked Thieves Into Doing His Chores

**Description:**

During a drought, a famous trickster spots thieves hiding behind his house. He doesn't call the guards.

Based on a folktale about Tenali Rama, the court poet of Vijayanagara.

#shorts #folklore #india #story

**Narration:** GJ's ElevenLabs read, `narration.mp3`. `../myth-kit/ext_voice.py` times the scenes and captions to it.

**Sets and props (scenes.py):** the house and walled garden (by day, night and dawn), its deep well with a cut-away shaft you can look down, a lamp-lit room inside. Props: `well` (rope, wheel, water level), `bucket`, `chest` (hollow, opening lid, rocks), `garden(green, wet)` (plants that go from dry to green, wet patches).

## Files
- `README.md`: this file
- `build.py`: Builds this cut-out ball-head episode from scratch: narration -> word captions -> sound -> 3D picture -> one mp4 (1080x1920, 30 fps, AAC 192k).
- `look.py`: This episode's look: ../myth-kit/myth_look.py (the Pearl Vase "(no outline)" look). Import it before anything that imports the kit's stage.
- `narration.mp3`: GJ's ElevenLabs read
- `preview.png`: the preview above
- `scenes.py`: The Thieves Who Watered the Garden: one scene per narration line in the no-outline look, cut on the caption beats.
- `story.py`: The Thieves Who Watered the Garden: Indian folktale of Tenali Rama (Tenali Ramakrishna, poet at the Vijayanagara court of Krishnadevaraya, 16th century), retold for Fedora Fables in the Pearl Vase "(no outline)" …

## Reuse
Run `./setup.sh stickman-stories` from the repo root once, then `python build.py` in this folder (`--stills` for one frame per scene). Output: `out/tenali.mp4` and `out/thumb.png`.

## Gotchas
None recorded when this prop was added; add any you run into.

## What it can't do
Not recorded when this prop was added.

## Dependencies (tested)
Installed by `./setup.sh stickman-stories` (the `../ballhead-toon` stack, through `../myth-kit`); versions weren't recorded for this episode.
