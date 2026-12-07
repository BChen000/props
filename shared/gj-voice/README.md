# gj-voice

GJ's Bricksplained narrator, offline: `say.py` clones the voice of GJ's own ElevenLabs reads with Pocket TTS (Kyutai's 100M-parameter model, int8 ONNX through sherpa-onnx, on the CPU), one sentence at a time. Every statement that ends on a rise is bent down to a fall with Praat, and the sentences are joined with real pauses at −16 LUFS. On the Monty Hall script it reads as close to GJ's narrator as his own reads are to each other, by two speaker-recognition models, and a 75 s script takes about a minute on 2 cores.

![preview](preview.png)

**Used in:** made Dec 6 2026, when GJ asked for "a program or something that can reproduce the narration voice I've been sending you". The references are his four Bricksplained reads: Reverse a Linked List, Tax Fraud, Insider Trading and Monty Hall (`../gj-sounds/reads`). Verified on the Monty Hall script (`../../blocksplained/monty-hall/script.py`, 18 lines, 27 sentences):
- **Speed:** 75.0 s of speech in 56 s on 2 cores with `--takes 2`, and in 143 s with `--takes 3`.
- **Words (Whisper small.en):** every word comes back right except "Blockrates" ("Block Roteese"). The script's numbers come back as digits ("50/50", "98", "1 in 3").
- **Endings:** checked again on the finished file, no statement still rises; 2 of 27 were bent down.
- **Placed like an ElevenLabs read:** `check.py phrases` and the prop's `narration/place_read.py` placed all 218 words in 32 phrases, the same word count as GJ's read.
- **How close to GJ (`check_voice.py`):** with `--ref insider` the read scores 101 % of GJ, against 85 % for the Kokoro toon voice (`../../stickman-stories/ballhead-toon/voice.py`, am_eric + am_fenrir) on the same script. The other references score 97 % (linked), 88 % (tax) and 64 % (monty). `--takes 3` scored the same 101 % as one take.
- **Against GJ himself:** his own reads score 88–111 % against the centre they make (88 % is the Monty Hall read, whose "cold, menacing" delivery sits furthest from the others). These are in-sample, so the green bars are a little generous.
- **Earlier comparisons:** ZipVoice (sherpa-onnx's other cloning model) scored below Pocket TTS on the same references. The best single Kokoro voice (am_liam) scored below the toon blend on CAM++.

## Files
- `say.py`: the voice. The settings at the top:
  - `REF`: `insider`, the clone reference
  - `STEPS`: 5
  - `SPEED`: 1.0
  - `SEED`: 42
  - `PAUSE`: 0.38 s between sentences, 0.55 s between lines unless the script gives its own, 0.15 s lead-in, 0.4 s tail
  - `LUFS`: −16
  - `FALL`: the ending test and the bend
  - `RESPELL`: Blockrates and "Blockruh-teez" are said as "Block-ruh-teez", Pocket's closest to "Socrates"

  It writes the wav and a `.json` with every sentence's start, end and whether its ending was bent.
- `refs/`: the four reference clips (9–11 s each, 24 kHz FLAC), cut at pauses from GJ's reads:
  - `insider`: 0–11.35 s, "Insider trading explained using Minecraft… for 10 Minecoins."
  - `tax`: 20–32 s
  - `monty`: 0–9.2 s
  - `linked`: 20–32 s
- `check_voice.py`: scores any voice-over against the centre of GJ's four reads with two speaker models (WeSpeaker ResNet34 and 3D-Speaker CAM++). 100 % means as close as his own reads are to each other.
- `get_models.py`: downloads Pocket TTS (98 MB, SHA-256 pinned) and, with `--check`, the two speaker models (56 MB, pinned) from the k2-fsa/sherpa-onnx GitHub releases into `models/`.
- `style.json`: the settings and the scores above.

## Reuse
```bash
./setup.sh gj-voice                       # from the repo root: packages + models (or: python get_models.py --check)
python say.py "Sussy Steve is stuck again. Can he get out?"                      # -> out/say.wav
python say.py --script ../../blocksplained/monty-hall/script.py -o out/read.wav  # a whole Short, like GJ's mp3
python say.py --lines my_lines.txt --ref linked --takes 3 -o out/read.wav
python check_voice.py out/read.wav
```
A Bricksplained prop then uses the file exactly like GJ's ElevenLabs read:
```bash
python ../../shared/narration-check/check.py phrases out/read.wav --timeline tl.json --out narration/phrases.json
python narration/place_read.py out/read.wav       # tl.json: {"lines":[{"start":0,"end":<duration>}]}
```
- **Another delivery:** pass any clean 8–12 s clip of GJ's narrator as `--ref path.wav` (12 s is the most the model uses). Cut it at a pause, and score the result with `check_voice.py` before you keep it.
- **Another take of one line:** change `--seed`.

## Gotchas
- **It samples:** every seed is a slightly different take. Some takes say a name oddly (Whisper heard "Steve" as "Sieve" once in testing), so listen to names, or use `--takes 3` and check with `shared/narration-check`.
- **Questions keep their rise** (the line ends in `?`). Exclamations are treated as statements, so a rising "The lever!" is bent down too: GJ wants exclamations to fall after their accent.
- **The monty reference clones worst** (64 %): its "cold, menacing" read is the furthest from his usual narrator. For that mood, try `--ref monty` with a few seeds and score them.
- **Blockrates:** Pocket can't say it the way ElevenLabs does from "Blockruh-teez". `RESPELL` picks "Block-ruh-teez", the nearest of five spellings tried by ear-proxy (Whisper heard "Bloc-Ratiz").
- **Keep the references clean:** music, sound effects or a second voice in a reference leak into the clone.

## What it can't do
- No per-word emphasis or emotion tags like ElevenLabs v3. Delivery comes from the reference clip and the punctuation.
- **English only** (the model is English).
- **No word timings of its own:** use `shared/narration-check` and the prop's `place_read.py`, as with GJ's reads.
- **The score isn't a listening test:** it measures how alike the voices are to two speaker models. Listen before publishing.

## Dependencies (tested)
- **Python and packages:** Python 3.13, sherpa-onnx 2.0.3, numpy, scipy, soundfile, praat-parselmouth, pyloudnorm, ffmpeg 6 (for `check_voice.py` to read the mp3 reads).
- **Models:**
  - Pocket TTS int8 ONNX, `sherpa-onnx-pocket-tts-int8-2026-01-26`. Its weights are © Kyutai, CC BY 4.0 (https://github.com/kyutai-labs/pocket-tts), and the ONNX export is by KevinAHM, Apache-2.0.
  - WeSpeaker ResNet34-LM and 3D-Speaker CAM++, both trained on VoxCeleb, from the sherpa-onnx releases.
- **Reference clips:** cut from GJ's own ElevenLabs reads.
