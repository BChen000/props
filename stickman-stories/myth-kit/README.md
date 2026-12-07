# myth-kit

This folder is shared by the Fedora Fables myth Shorts: `../ten-suns`, `../blue-jackal` and `../giant-king`. They are drawn in
The Pearl Vase "(no outline)" look, on the `../ballhead-toon` renderer.

![preview](preview.png)

**Used in:** every Fedora Fables myth Short: `../anansi`, `../blue-jackal`, `../giant-king`, `../ibycus`, `../ten-suns`, `../tenali`, `../urashima`, `../wawel`, `../weinsberg`. Nothing was re-run when this line was added.

## Files

| File | What it does |
|---|---|
| `myth_look.py` | The no-outline look: no ink on people or sets, white sans captions. Each episode's `look.py` imports it. |
| `mythcast.py` | The cast and props. Patches the kit with new hats and heads (monkey ears, jackal, lion mane, elephant, antlers, Norse helmet, sun rays...), muzzles, whiskers and fur, and adds `LOOKS` for every character. Helpers include `tail`, `sun_head`, `scorch_sky`, `bow`, `arrow`, `hammer`, `horn` and `cat`. |
| `shots.py` | Camera and staging helpers: `cam`, `move`, `beats` and `which`, which cut on narrated words. Also `pose`, which adds tails from `TAILS`. |
| `narrator.py` | The narrator voice (GJ, Dec 4). See below. |
| `narrate_only.py` | Speaks an episode's narration and times its captions without rendering: `python narrate_only.py ../ten-suns`. |
| `prosody_check.py` | Measures every narrated line and flags problems before a render: `python prosody_check.py ../ten-suns --plot`. See below. |
| `castsheet.py` | Draws a contact sheet of the characters. |

## The narrator

`story.py` uses it like this:

```python
import narrator
VOICE = narrator.VOICE          # ('am_michael:0.5+am_fenrir:0.3+am_puck:0.2', 1.08): a blend of our own
PROSODY = narrator.use()        # swaps in the delivery below
```

GJ's rule is that no line should sound like a question or a moan. Every sentence must land low, like the
ElevenLabs "Jon" read he gave as an example. Kokoro often whispers a line's last sounds ("-ch us" in "reach us!").
The kit's delivery shaped the pitch over those silent sounds, so its falls went unheard. What came through was the
rise into the accent.

`narrator.py` decodes each sentence once and uses Praat to find the sounds you can actually hear, then shapes the
pitch only on those:

- **Statements** glide down from the main accent to about 6 semitones under the sentence's median.
- **Exclamations** go high at once on the accented syllable, then fall.
- **Commas** may lift a little (at most 0.8 semitones), never like a question.
- **Yes/no questions** still rise.
- **Floor:** nothing goes under 72 Hz, where Kokoro starts to creak. Sounds that were unvoiced stay unvoiced. The
  kit voiced them at its floor, which put a low buzz under final "s" sounds.

All the settings are in `narrator.P`.

## Checks before a render

Measure the pitch:

```
python prosody_check.py ../<episode> --plot
```

Then check that every word is heard right:

```
python ../../shared/narration-check/check.py words ../<episode>/out/script.txt ../<episode>/out/narration.wav --timeline ../<episode>/out/timeline.json
```

What `prosody_check.py` flags:

| Flag | Meaning |
|---|---|
| `HIGHEND` | The line doesn't end low. |
| `RISE` | The end climbs. |
| `HOLD` | A high note is held too long. |
| `CREAK` | The pitch drops under the floor. |
| `NOPAUSE` | A comma has no pause. |
| `SLOW` / `FAST` | The words-per-minute rate is off. |
| `QFALL` | A yes/no question falls. |

It reads pitch with Praat's cross-correlation tracker, only on frames within 20 dB of the line's loud ones. A
breathy "-al" or "-le" ending ("jackal.", "jungle.") can still show up as a false 200 to 300 Hz. Its harmonics are
about 77 Hz apart, so the voice is really low there, and the check drops anything 9 or more semitones over the line.

Whisper can't tell sound-alike words apart (sun/son, two/to). Those aren't errors.

## Reuse
See the summary and `## Files` above.

## Gotchas
None recorded when this prop was added; add any you run into.

## What it can't do
Not recorded when this prop was added.

## Dependencies (tested)
Not recorded when this prop was added.
