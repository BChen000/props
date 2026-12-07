# ibycus

The Cranes of Ibycus (Fedora Fables, Dec 6 2026), in The Pearl Vase's no-outline look. Ancient Greek legend (the poet Ibycus of Rhegium, 6th century BC; told by Plutarch and the Suda, later Schiller's ballad). Robbers kill the poet on a lonely forest road to Corinth while cranes fly overhead, and he calls the cranes his witnesses. Weeks later, in the crowded open-air theater, a flock of cranes flies over and one robber laughs, "The witnesses of Ibycus." Nobody had been told about the cranes; the crowd turns around, and the two are taken and confess.

![preview](preview.png)

**Used in:** made for Fedora Fables (Dec 6 2026), with the YouTube title "Birds Solved His Murder". Nothing was re-run when this line was added.

**Title:** Birds Solved His Murder

**Description:**

A poet is murdered on an empty road, and the only witnesses are birds. Weeks later, the killers sit in a crowded theater.

Based on the ancient Greek legend of Ibycus, later made famous by Schiller's ballad.

#shorts #history #greekmythology #legend

**Narration:** GJ's ElevenLabs read, `narration.mp3`. `../myth-kit/ext_voice.py` times the scenes and captions to it.

**Sets and props (scenes.py):** the forest road (day, dusk, misty morning), the agora of Corinth with a temple of Apollo, and the open-air theater (14 stone tiers, a stage building with columns, a far crowd of simple shapes behind the seated cut-out people). Props: `lyre`, `club`, `spear`, `sack`, and `crane` / `flock` (a V of flapping cranes).

## Files
- `README.md`: this file
- `build.py`: Builds this cut-out ball-head episode from scratch: narration -> word captions -> sound -> 3D picture -> one mp4 (1080x1920, 30 fps, AAC 192k).
- `look.py`: This episode's look: ../myth-kit/myth_look.py (the Pearl Vase "(no outline)" look). Import it before anything that imports the kit's stage.
- `narration.mp3`: GJ's ElevenLabs read
- `preview.png`: the preview above
- `scenes.py`: The Cranes of Ibycus: one scene per narration line in the no-outline look, cut on the caption beats.
- `story.py`: The Cranes of Ibycus: ancient Greek legend (the poet Ibycus of Rhegium, 6th century BC; told by Plutarch and the Suda, later in Schiller's ballad), retold for Fedora Fables in the Pearl Vase "(no outline)" look. …

## Reuse
Run `./setup.sh stickman-stories` from the repo root once, then `python build.py` in this folder (`--stills` for one frame per scene). Output: `out/ibycus.mp4` and `out/thumb.png`.

## Gotchas
None recorded when this prop was added; add any you run into.

## What it can't do
Not recorded when this prop was added.

## Dependencies (tested)
Installed by `./setup.sh stickman-stories` (the `../ballhead-toon` stack, through `../myth-kit`); versions weren't recorded for this episode.
