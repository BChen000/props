# gj-sounds

Every sound GJ has sent for the Shorts, in one folder: his ElevenLabs struggle effects (creaks, grunts, moans, shouts), the low blocky groan, the eight butter-squishy crackle clips and his four Bricksplained narration reads. `sounds.py` finds any of them by name, and `index.json` says what each one is, how long it is and where it was used. The index also points at the six Fedora Fables narrations, which stay with their props.

![preview](preview.png)

**Used in:**
- **The struggle set:** `../../blocksplained/fence-two-sum`, `tax-evasion` and `monty-hall`.
- **The groan:** `monty-hall`, after "he gets the piston" and after the wrong-door slam.
- **The crackles:** `../../ball-sims/butter-squishy`.
- **The reads:** the four Bricksplained Shorts, and as the voice references of `../gj-voice`.

Gathered Dec 6 2026, when GJ asked to "add all the sounds I sent". Verified:
- `python sounds.py --index` lists all 36 sounds with their lengths: 18 effects, 8 crackles, 4 reads and the 6 Fedora Fables reads.
- `sounds.load()` decoded every file in the preview, which was drawn from them.
- The effects are byte-identical copies of the files in `fence-two-sum/assets/sfx` and `monty-hall/assets/sfx`, and the crackles of `butter-squishy/assets/sounds`. Those props still use their own copies.

## Files
- `sfx/`: the struggle set, ElevenLabs effects as .ogg cuts:
  - `gj_creak1`–`4`
  - `gj_grunt1`–`3`
  - `gj_moan`, `gj_moan2`
  - `gj_shout1`–`5`
- `sfx/`: the groan, sent Dec 6 2026:
  - `gj_groan_original.mp3` is exactly as sent: two low groans, 3.03 s.
  - `gj_groan.ogg` holds both groans; `gj_groan1` (0.85 s) and `gj_groan2` (1.75 s) are each groan on its own.
- `sfx/butter/`: the butter-squishy clips, sent Dec 5 2026:
  - four ~1.5 s wax cracks (`generate_me_butter_s_*`)
  - four ~3 s crackle textures (`generate_me_more_but_*`)
- `reads/`: GJ's ElevenLabs narration reads, as sent:
  - `linked-list.mp3` (64 s)
  - `tax-fraud.mp3` (65 s)
  - `insider-trading.mp3` (99 s)
  - `monty-hall.mp3` (77 s, "cold, menacing")
- `sounds.py`:
  - `path(name)` and `load(name, sr)` (mono float32 through ffmpeg)
  - `names(kind)`, where kind is `struggle`, `groan`, `butter`, `read` or `fedora-read`
  - `--index` rebuilds `index.json`
- `index.json`: name, kind, file, seconds and a note for every sound.

## Reuse
```bash
python sounds.py                      # list everything
python sounds.py --index              # after adding a file (add its note to NOTES or READS first)
```
```python
import sys; sys.path.insert(0, '../../shared/gj-sounds'); import sounds
a, sr = sounds.load('gj_groan2', sr=48000)
for n in sounds.names('struggle'): print(n, sounds.path(n))
```
A three.js Short copies what it needs into its `snd/` from `get_assets.py`, as `monty-hall/get_assets.py` does.

## Gotchas
- **Keep the names:** the props' cue lists use these exact names (`gj_moan2`, `gj_shout3`…).
- **Use them where they mean something:** GJ wants the moans only on stuck, hot, scared or wrong moments (the hook, the piston, getting it wrong), not at random places.
- **The reads are references, not stems:** they're whole ElevenLabs takes with GJ's pauses. To reuse a line, cut it with `../narration-check` phrases.

## What it can't do
- **Nothing is synthesized here:** every sound is a file GJ made. For new voice lines, use `../gj-voice`.
- **The Fedora Fables reads aren't copied here,** only indexed: they stay with their props, so a moved prop breaks its entry. Rerun `--index` after moving one.

## Dependencies (tested)
Python 3.13 with numpy, and ffmpeg 6 (ffprobe for the index, ffmpeg for `load`). The files are GJ's own ElevenLabs output.
