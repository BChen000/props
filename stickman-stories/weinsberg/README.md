# weinsberg

The Women of Weinsberg (Fedora Fables, Dec 5 2026), in The Pearl Vase's no-outline look. The Women of Weinsberg: German legend (the siege of Weinsberg, 1140, told in the Royal Chronicle of Cologne), retold for Fedora Fables in the Pearl Vase "(no outline)" look. A starving castle surrenders to an angry king, who lets only the women leave with whatever they can carry on their backs. At dawn each one walks out carrying her husband, and the king keeps his word. The ending names the hill: the Hill of Faithful Wives.

![preview](preview.png)

**Used in:** made for Fedora Fables (Dec 5 2026), with the YouTube title "The Surrender That Tricked a King". Nothing was re-run when this line was added.

**Title:** The Surrender That Tricked a King

**Description:**

A starving castle surrenders, and the furious king promises the women one thing: they may leave with whatever they can carry on their backs. The next morning, the gates open.

Based on the German legend of the Women of Weinsberg, from the siege of 1140.

#shorts #history #legend #folklore

**Narration:** GJ's ElevenLabs read, `narration.mp3`. `../myth-kit/ext_voice.py` times the scenes and captions to it with the Zipformer recognizer from `kids-songs/shorts-studio/models`.

## Files
- `README.md`: this file
- `build.py`: Builds this cut-out ball-head episode from scratch: narration -> word captions -> sound -> 3D picture -> one mp4 (1080x1920, 30 fps, AAC 192k).
- `look.py`: This episode's look: ../myth-kit/myth_look.py (the Pearl Vase "(no outline)" look). Import it before anything that imports the kit's stage.
- `narration.mp3`: GJ's ElevenLabs read
- `preview.png`: the preview above
- `scenes.py`: The Women of Weinsberg: one scene per narration line in the no-outline look, cut on the caption beats.
- `story.py`: The Women of Weinsberg: German legend (the siege of Weinsberg, 1140, told in the Royal Chronicle of Cologne), retold for Fedora Fables in the Pearl Vase "(no outline)" look. A starving castle surrenders to an angry …

## Reuse
Run `./setup.sh stickman-stories` from the repo root once, then `python build.py` in this folder (`--stills` for one frame per scene). Output: `out/weinsberg.mp4` and `out/thumb.png`.

## Gotchas
None recorded when this prop was added; add any you run into.

## What it can't do
Not recorded when this prop was added.

## Dependencies (tested)
Installed by `./setup.sh stickman-stories` (the `../ballhead-toon` stack, through `../myth-kit`); versions weren't recorded for this episode.
