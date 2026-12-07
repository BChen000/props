# ibycus

The Cranes of Ibycus (Fedora Fables, Dec 6 2026), in The Pearl Vase's no-outline look. Ancient Greek legend (the poet Ibycus of Rhegium, 6th century BC; told by Plutarch and the Suda, later Schiller's ballad). Robbers kill the poet on a lonely forest road to Corinth while cranes fly overhead, and he calls the cranes his witnesses. Weeks later, in the crowded open-air theater, a flock of cranes flies over and one robber laughs, "The witnesses of Ibycus." Nobody had been told about the cranes; the crowd turns around, and the two are taken and confess.

![preview](preview.png)

**Title:** Birds Solved His Murder

**Description:**

A poet is murdered on an empty road, and the only witnesses are birds. Weeks later, the killers sit in a crowded theater.

Based on the ancient Greek legend of Ibycus, later made famous by Schiller's ballad.

#shorts #history #greekmythology #legend

**Narration:** GJ's ElevenLabs read, `narration.mp3`. `../myth-kit/ext_voice.py` times the scenes and captions to it.

**Sets and props (scenes.py):** the forest road (day, dusk, misty morning), the agora of Corinth with a temple of Apollo, and the open-air theater (14 stone tiers, a stage building with columns, a far crowd of simple shapes behind the seated cut-out people). Props: `lyre`, `club`, `spear`, `sack`, and `crane` / `flock` (a V of flapping cranes).

**How to make it:** run `./setup.sh stickman-stories` from the repo root once, then `python build.py` in this folder (`--stills` for one frame per scene). Output: `out/ibycus.mp4` and `out/thumb.png`.
