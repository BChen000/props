# urashima

Urashima Taro (Fedora Fables, Dec 5 2026), in The Pearl Vase's no-outline look. Urashima Taro: Japanese folktale (told since the Nihon Shoki, 8th century), retold for Fedora Fables in the Pearl Vase "(no outline)" look. A young fisherman saves a turtle, which carries him to the sea princess's palace. After three days he goes home with a box he must never open, and finds that three hundred years have passed. He opens it, and a white cloud turns him into an old man: the box was holding his years.

![preview](preview.png)

**Used in:** made for Fedora Fables (Dec 5 2026), with the YouTube title "He Visited the Sea for Three Days. 300 Years Passed.". Nothing was re-run when this line was added.

**Title:** He Visited the Sea for Three Days. 300 Years Passed.

**Description:**

A young fisherman saves a turtle, and it carries him to a palace at the bottom of the sea. Three days later he goes home with a small box he must never open.

Based on the Japanese folktale of Urashima Taro.

#shorts #folklore #japanesefolklore #mythology

**Narration:** GJ's ElevenLabs read, `narration.mp3`. `../myth-kit/ext_voice.py` times the scenes and captions to it with the Zipformer recognizer from `kids-songs/shorts-studio/models`.

## Files
- `README.md`: this file
- `build.py`: Builds this cut-out ball-head episode from scratch: narration -> word captions -> sound -> 3D picture -> one mp4 (1080x1920, 30 fps, AAC 192k).
- `look.py`: This episode's look: ../myth-kit/myth_look.py (the Pearl Vase "(no outline)" look). Import it before anything that imports the kit's stage.
- `narration.mp3`: GJ's ElevenLabs read
- `preview.png`: the preview above
- `scenes.py`: Urashima Taro: one scene per narration line in the no-outline look, cut on the caption beats.
- `story.py`: Urashima Taro: Japanese folktale (told since the Nihon Shoki, 8th century), retold for Fedora Fables in the Pearl Vase "(no outline)" look. A young fisherman saves a turtle, which carries him to the sea princess's …

## Reuse
Run `./setup.sh stickman-stories` from the repo root once, then `python build.py` in this folder (`--stills` for one frame per scene). Output: `out/urashima.mp4` and `out/thumb.png`.

## Gotchas
None recorded when this prop was added; add any you run into.

## What it can't do
Not recorded when this prop was added.

## Dependencies (tested)
Installed by `./setup.sh stickman-stories` (the `../ballhead-toon` stack, through `../myth-kit`); versions weren't recorded for this episode.
