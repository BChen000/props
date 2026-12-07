# wawel

The Dragon Under the Hill (Fedora Fables, Dec 6 2026), in The Pearl Vase's no-outline look. The Polish legend of the Wawel Dragon. A dragon in the cave under the king's castle eats the town's cattle, then the sheep, and every knight sent in; princes fail too. A shoemaker's apprentice stuffs a sheepskin with sulfur and leaves it at the cave at dawn. The dragon swallows it, drinks half the river and bursts. He marries the princess, and the cave is still under Wawel Hill in Kraków, with a metal dragon outside that breathes real fire.

![preview](preview.png)

**Used in:** made for Fedora Fables (Dec 6 2026), with the YouTube title "A Shoemaker Killed a Dragon With One Sheep". Nothing was re-run when this line was added.

**Title:** A Shoemaker Killed a Dragon With One Sheep

**Description:**

Knights and princes all failed against the dragon of Wawel Hill. A shoemaker's apprentice beat it with a needle and thread.

Based on the Polish legend of the Wawel Dragon.

#shorts #legend #folklore #dragon

**Narration:** GJ's ElevenLabs read, `narration.mp3`. `../myth-kit/ext_voice.py` times the scenes and captions to it.

**Sets and props (scenes.py):** Wawel Hill with the castle on top (`../ballhead-toon/castle3d.py`, scaled), the cave mouth, the river (its level drops), the town square with a stage, the pasture. Props: `dragon` (mouth, belly swell, wing flap, fiery glow, `metal=True` for the bronze statue), `horse` and `rider`, `cow`, `sheep` (`stuffed=True`), `sulfur_sack`, `needle`, `sheepskin`.

## Files
- `README.md`: this file
- `build.py`: Builds this cut-out ball-head episode from scratch: narration -> word captions -> sound -> 3D picture -> one mp4 (1080x1920, 30 fps, AAC 192k).
- `look.py`: This episode's look: ../myth-kit/myth_look.py (the Pearl Vase "(no outline)" look). Import it before anything that imports the kit's stage.
- `narration.mp3`: GJ's ElevenLabs read
- `preview.png`: the preview above
- `scenes.py`: The Dragon Under the Hill (the Wawel Dragon): one scene per narration line in the no-outline look.
- `story.py`: The Dragon Under the Hill: Polish legend of the Wawel Dragon (Smok Wawelski; told in Wincenty Kadlubek's chronicle, c. 1200, and the shoemaker's version since the 16th century), retold for Fedora Fables in the Pearl …

## Reuse
Run `./setup.sh stickman-stories` from the repo root once, then `python build.py` in this folder (`--stills` for one frame per scene). Output: `out/wawel.mp4` and `out/thumb.png`.

## Gotchas
None recorded when this prop was added; add any you run into.

## What it can't do
Not recorded when this prop was added.

## Dependencies (tested)
Installed by `./setup.sh stickman-stories` (the `../ballhead-toon` stack, through `../myth-kit`); versions weren't recorded for this episode.
