# ballhead-toon

The ball-head Shorts in the look of GJ's cheese-and-pirates reference (Dec 1, 2026), which he called "the style I want you to use". It renders on a CPU with moderngl (OpenGL over EGL on Mesa llvmpipe), with no Blender, at about 1.2 to 2 s a 1080×1920 frame on a 2-core cloud session.
- **People:** real 3D toon people, not cut-outs: cream heads that shade to light blue underneath, black bar brows and pupils, pill-shaped bodies, pants with pale cuffs, thin black limbs and thick ink outlines.
- **Sets:** warm painted stone and wood under a deep blue sky with cel-shaded clouds.
- **Captions:** Komika Axis, one or two words at a time.
- **Cutting:** a new camera set-up on the caption beats, about every second.
- **Narration:** `voice.py`, GJ's pick of a Kokoro `am_eric`/`am_fenrir` blend (Dec 1). It runs on the full-precision model with misaki phonemes and speaks whole sentences. The model's own phoneme timings place each word, and a voice-over polish is applied at 48 kHz.

It is a fork of `../ballhead-3d` (the Nov 30 cut-out method), changed to match the new reference. `STYLE.md` lists what was measured on the reference, and `style.json` holds the numbers.

![preview](preview.png)

**Used in:** Castle Bees (`../castle-bees`, Dec 1 2026), the practice video copying the reference beat for beat with bees and knights. Every frame came from this kit.
- **Side by side with the reference:** the hero's close-up, the captain two-shot, the slap frame and the captions were each rendered next to the matching reference frame.
- **Measured against the reference:**
  - **Captions:** size, position, outline and shadow.
  - **Heads:** the cream and blue colours, which come through the tone map within one RGB step.
  - **Faces:** eye, brow and mouth positions, in head radii.
  - **Body proportions.**
  - **Narration:** pitch and pace.
- **Checked from a fresh clone of the branch:** `get_fonts.py` downloaded both fonts and their SHA-256 matched. `preview.py` then redrew `preview.png` byte-identical.
- **A second look, The Pearl Vase (`../pearl-vase`, Dec 1 2026):** GJ's dragon-jar reference ("There's a 2D people / stickmen and there's 3D stuff in the world"). The same kit draws the people as cut-outs with heavier outlines, takes the outlines off the set and switches to sans captions. Every frame of that episode came from this kit, switched by `../pearl-vase/look.py`.
- **The voice (Dec 1, after GJ said the voice was "what's still holding it back"):** GJ picked sample B from four 16 s samples of the opening. Plain `am_eric` moved through ~9 semitones; the blend sits at ~160 Hz and moves through ~11, like the reference's ~12. Whisper heard every line of the new narration as written, with two exceptions: it heard "knights" as its homophone "nights", and one line's 50 ms padding caught the start of the next word where the sentence runs on without a pause.

## Files
- **Rendering:**
  - `toon3d.py`: the renderer, as in `../ballhead-3d` plus three changes:
    - **Head key light:** heads take their own two-tone light, warm cream where a key from above and a little left falls and light blue elsewhere. `stage.HEAD_KEY` calibrates it.
    - **View-frustum culling:** big sets stay fast.
    - **Colour clamp:** colours are clamped before linearising, because MSAA can extrapolate vertex colours below 0, which made NaN pixels.
  - `post3d.py`: depth of field, bloom, filmic tone map, vignette, whip blur, fades (unchanged).
  - `stage.py`: the asset library, `shoot()` and the captions.
    - **`HEAD_KEY`:** the heads' light. Its colours were found by inverting the tone map, so a default head comes out (248, 228, 200) on top and (168, 195, 216) underneath in daylight.
    - **`head_key(env)`:** scales the head key for other lights.
    - **`LIGHT` presets:** adds `castle_day`, `castle_dawn`, `castle_night` and `cellar`.
    - **`caption()`:** white Komika Axis capitals with a thin black outline, a hard black shadow down and to the right, and a soft dark glow, centred at 66.6% of the height. Captions cut in at full size.
    - **The cut-out look** (the dragon-jar reference; `../pearl-vase/look.py` sets all of these):
      - **`CAP_LOOK = 'sans'`:** `caption()` hands over to `caption_sans()`: white Montserrat ExtraBold in the words' own case, a heavy black outline and a soft shadow, centred at 70.5% of the height, popping in over 3 frames (`SANS_*`).
      - **`LOOK_ENV`:** merged into every frame's light by `episode3d.py`. In it, `set_ink=0` drops the set's ink hulls (`shoot()`), `edge_amt=0` drops the edge lines (`toon3d.py`), and `ramp` sets the shading.
      - **`CUT_INK`:** the cut-out drawings' outline width, as a multiple (1.8 in the reference's look).
      - **`CUTOUTS=1`** in the environment before `stage` is imported makes every person a cut-out.
  - `episode3d.py`: scenes to frames and mp4s, as in `../ballhead-3d`. Its `X` also gives `x.W`: for each word of the scene's line, the start of the caption that shows it, so shots can cut on words (`beats()` in `castle-bees/scenes.py`).
- **People:**
  - `people.py`: the reference's proportions in head radii.
    - **Body:** an upright pill torso ~0.68 R across.
    - **Pants:** pant-leg tubes that follow the legs and end in a pale rolled cuff.
    - **Legs and feet:** bare stick legs below the pants, little black oval feet.
    - **Builds:** `regular`, `slim`, `big`, `round`, `tall`, `coat` (long coat, no pants), `kid`, `short`.
    - **Extras:** a 3D sash with a knot and tails, a baseball `cap` with a darker band and the visor turned to the side, spiky hair `spikes`, `knight` and `general` helmets with feather plumes and cheek guards, and a `fedora` (an oval crown with a centre crease and two front pinches, a band in `hat_trim`, a snap brim: Kenji's hat in `../../kids-songs/kenji-channel-art`). The older hats are kept.
    - `look=dict(cutout=True)` brings back a `../ballhead-3d` cut-out.
  - `faces.py`: the face decals.
    - **Measured on the reference hero:** lid lines just below the middle of the head, half-oval pupils, thick arched bar brows, a small mouth, all in warm dark-brown ink.
    - **New styles:** `stung` (red bee-sting bumps), `drool`, and the `stubble` and `goatee` mustaches.
  - `outfits.py`: painted torsos. New ones are `open_vest` (an open vest over a drawn chest, gold buttons), `tabard` (a guard's mail and tabard with a crest), `plate` (a knight's plate under a tabard), `captain` and `robe` (a crossed collar, with an optional royal `sash`, `belt` and `hem` in `extra`). Torso textures run by height, so y = 0 is under the chin.
- **Sets and props:**
  - `castle3d.py`: a fairy-tale castle and its props.
    - **The castle:** the wall walk with merlons, two towers, a gate, stairs, a courtyard, a field with trees and hills, and snow for the night version.
    - **The cellar:** a hive cellar.
    - **Props:** `skep` hives, `crate` with `padlock`, `blanket`, `sword`, `sword_rack`, `ladder`, `horn`, `torch`, `lantern`, `banner`, `shelf`, `dipper`, `pancakes`.
    - **`crate(hollow=True)`:** real walls and a floor, so a hive can go inside (a `skep` up to `s=0.95` fits under the lid). The default crate is a solid block with a dark top.
    - **Placement helpers:** `crenel_xs()` gives the gaps where things sit on the battlements.
  - `fx3d.py`: the reference's effects.
    - **3D:** inked smoke `puffs` and swarms of `bees` (`swarm()` flies them).
    - **Sprites:** the white impact `star`, the yellow radial `burst` behind a hit, and flickering `flame`s.
    - **Particles in one mesh:** `snow`, `dust`, `sparks`.
  - `tex.py`: procedural textures. New ones are `toon_sky` (a deep-blue gradient and cel-shaded cumulus: day, dawn, night, storm), `straw` and `flagstones`.
  - `props3d.py`, `sets3d.py`, `geo.py`: as in `../ballhead-3d`.
- **Voice, words and sound:**
  - `voice.py`: the narrator.
    - **Model:** Kokoro v1.0 at full precision, not the int8 model Story Time uses. The phonemes come from misaki, the G2P Kokoro was trained on, instead of raw espeak.
    - **Voice:** `am_eric:0.5+am_fenrir:0.5` at speed 1.11, ~205 words a minute. A voice can be a name, a blend `a:0.6+b:0.4`, or `timbre|prosody` (one voice's decoder half with another's prosody half).
    - **Whole sentences:** lines that don't end a sentence are spoken with the lines after them, then cut apart again. The cut uses the model's duration output, which `kokoro()` adds to the ONNX graph as `duration`, so every word has a time.
    - **Delivery per line:** `(scene, caption, text, dict(speed=0.95, gap=0.5))` gives a line its own speed and the pause after it. A `gap` also ends the sentence, so a beat can split one sentence in two. `commas=0.3` (or a list, in order) sets the line's comma pauses.
    - **Delivery inside a sentence** (`PROSODY`, on by default; added after GJ's notes on The Pearl Vase, Dec 1). `delivery()` cuts Kokoro's graph at three tensors: the phoneme durations, the pitch curve (Hz, two points a 25 ms frame) and the energy curve. It edits them, and the decoder renders the result, so the pauses and pitch moves are the model's own voice:
      - **Commas pause:** every comma gets 0.2 s of real silence (0.28 s inside quotes), and a sentence end inside one clip gets 0.36 s. The vowel before decays over 50 ms, and the word after starts at normal strength.
      - **Yes/no questions rise:** a question that starts with an auxiliary ("Are your clams hungry again?") goes low on its last stressed syllable and then up ~10 semitones to the end. That vowel is 50 ms longer and stays voiced 75 ms longer. Wh-questions keep the model's fall.
      - **Exclamations peak:** a sentence ending in "!" goes up 1.5 semitones in quotes (1 in narration), and the stressed syllable of its last stressed word gets a short, sharp accent. The pitch rises into the vowel, peaks 50 ms into it, and falls 8 semitones by the end of the word's voicing.
        - **The peak:** 4 semitones over the syllable's own pitch (3 in narration) and at least 1 over the sentence's 85th percentile (0.5 in narration), but at most 7 over its median.
        - **Moving it:** `*word*` in the spoken text moves the accent ("the *fish* guy": compound stress).
      - **Statements end lower** (added for The Thump-Thump Road after GJ's notes, Dec 1: "try to end sentences with a lower tone instead of a higher tone if they are regular statements… Do not make sounds sound like moaning"). From a statement's last stressed syllable the pitch must fall at least 3 semitones; where Kokoro's own curve doesn't, that stretch becomes a smooth 5-semitone fall. A wh-question counts as a statement.
      - **No creak:** no voiced pitch goes under the larger of 85 Hz and the sentence's median less 8 semitones, where Kokoro's voice turns into a creaky groan. A low point with the voice still strong is lifted to that floor; one in a fading tail (the pitch sliding away under a final "s") is made unvoiced, so it ends in breath. This applies to every sentence.
      - **Pinning an older delivery:** `PROSODY_V2` is the delivery The Pearl Vase v2 was spoken with, before these two rules; its `story.py` sets `PROSODY = 'v2'`, so its narration doesn't change.
      - **Off:** `narrate(..., prosody=None)` (a story's `PROSODY = None`) is the plain model; Castle Bees v3 uses it, and its narration rebuilds sample-identical.
      - **Settings:** `PROSODY` holds every number above. The line cache is keyed on them and on `DELIVERY_REV`.
    - **Pronunciation:** the spoken text can force phonemes with misaki markup, e.g. `[close](/klˈOs/)`. `pronunciation_report(story)` lists every heteronym in the script (close, lead, live, read, wind and about 150 more) with the part of speech and phonemes it got; `castle-bees/build.py` writes it to `out/pronunciation.txt`.
    - **Polish:** at 48 kHz.
      - **Tone:** an 80 Hz high-pass, the vocoder's heavy fundamental turned down 5 dB at the voice's own pitch, -1.5 dB at 300 Hz and +2 dB at 3.5 kHz.
      - **Dynamics:** 2:1 compression (2–3 dB on vowels).
      - **Sibilance and air:** the 4.5–10 kHz band is set to the reference's level and de-essed, plus a touch of harmonics above the model's 12 kHz ceiling.
      - **Level:** -16 LUFS under a -1.5 dBFS look-ahead limiter.
    - `python voice.py --say "..." [--voice ...] [--speed ...] [--plain]` auditions a line, with the delivery controls unless `--plain`.
  - `get_voice.py`: downloads the full-precision model and voice pack (354 MB), pinned and SHA-256-checked. It reuses a checked copy in `KOKORO_DIR` or `/home/claude/models/kokoro`.
  - `words.py`: the reference's caption chunks. Captions show one word at a time; a short word rides with its neighbour ("FOR HIS", "THE OLDEST"), and two words spoken within 0.3 s share a caption. Words are timed by the narrator's word times when the timeline has them (`voice.py`), else by syllables.
  - `sound.py`: the music bed and effects.
    - **Bed:** a D-minor adventure groove at 96 BPM, mostly under 300 Hz and ~18 dB under the voice, like the reference's.
    - **Effects:** `slap`, `buzz`, `horn`, `lock`, `thud`, `rip`, `puff`, `wind`, `yell`, `boing`.
    - **Mix:** a whoosh on every cut (`cuts=`), and events timed in scene seconds (line index -1).
    - **Repeatable:** each effect's noise is seeded from its name with `zlib.crc32`, so a mix comes out the same on every run. It used Python's `hash()` until Dec 1, which changes every run.
  - `get_fonts.py`: downloads Komika Axis (captions) and Montserrat (labels), pinned and SHA-256-checked.

## Reuse
1. Run `python3 get_fonts.py` and `python3 get_voice.py` once (or `../../setup.sh stickman-stories`).
2. Copy `../castle-bees`, write a new `story.py` (lines, voice, events) and `scenes.py`. For the cut-out look, copy `../pearl-vase` instead.
3. Run `RES=540x960 python build.py --stills` and look at every shot before the full `python build.py`.
4. A contact sheet of the middle frame of every shot is the fastest check. The episode's README shows how.

The sets are built once per process and reused.

## Gotchas
- **The frame is tall:** horizontal FOV is about 0.56 of the vertical. At `fov=40` the frame is ~0.4 m wide for every metre of distance, so:
  - **Two-shots:** put people ~0.8–1.0 m apart, with the camera ~2.5–3 m away or at `fov` ~50.
  - **Close-ups:** keep everything inside a ~0.6 m wide window.
- **Cameras on the castle:** they must stay on the walk (between the parapet at `y = WALK[0]` and the inner wall) or out over the courtyard.
  - **At the foot of the wall:** the camera needs `y < -2.3`. The wall body and the gate are solid, and a camera inside them gives a flat brown frame.
- **People on the walk face the courtyard:** with the camera on the courtyard side (`inner()` / `imove()` in `castle-bees/scenes.py`), the battlements and sky stay behind them.
- **The battlements hide what sits in their gaps:** looking along the wall from the walk, the merlons cover the crenels. Show hives in the gaps from outside the wall or from above.
- **Purple heads:** `expr='mad'` turns the head purple, which the reference never does. Use `expr='angry'` with `mouth='teeth_grid'`, `'wail'` or `'laugh'`.
- **Finish with one `stage.Lib` before making the next:** rendering with a `Lib` made before the newest one draws nothing, with no error. `preview.py` makes three, one after another.
- **The `burst` is a billboard:** stand it 1–2 m behind the subject and make it 4.5–6 m across. Bigger, and the frame sees only its white centre.
- **Thin black parts with outlines (bees):** they need `ink_px` ~1.2, or the outline swallows them.
- **Key shots and sounds on words and shots, not caption numbers:** a new voice or speed changes how words pair into captions.
  - **Shots:** `beats()` in `castle-bees/scenes.py` takes word positions in the line.
  - **Sound effects:** `castle-bees/story.py` places them by shot.
- **Speak a sentence whole:** a sentence split over several caption lines and spoken line by line restarts its intonation at every line. `voice.py` speaks it whole and cuts it apart.
- **One-word shouts clip at speed 1.11:** "Now!" came out as "No". Give the line its own speed (0.9).
- **Heteronyms:** misaki picks between pronunciations by spaCy's part-of-speech tag, and the tag can be wrong. In "with the enemy that close", "close" was tagged as a verb and said like "close the door"; GJ caught it.
  - Read `out/pronunciation.txt` before every render.
  - Force the right pronunciation with `[word](/phonemes/)`.
  - Speech recognition can't catch these: it writes "close" either way.
- **Sell the beats** (GJ: "That's when he acts. He rips off the blanket." was "a bit too quick"). At ~205 wpm the narration runs on, so each dramatic beat needs its own pause and speed:
  - **Before a reveal:** a 0.5 s pause.
  - **Tension builds:** ~0.25 s after each step ("closer… and closer…").
  - **Character lines:** room around them, at 0.95.
  - **The punchline:** a 0.45 s pause before it, spoken at 0.95.
  - **Exclamations:** use "!".
- **Ellipses don't make pauses:** Kokoro reads "…" as a short break of only ~0.1 s. For a real pause, end the line there and give it a `gap`.
- **Commas need real silence** (GJ: "if this ever drops run has no pause"). At 1.11 Kokoro gives a comma one or two 25 ms frames.
  - **Lengthening the comma alone doesn't work:** the model fills the extra frames by holding the vowel ("Heyyy"). `delivery()` also takes the energy down to silence.
  - **The word after a pause:** it had been planned as a reduced word run on from the one before, so "it's" after "Hey," came out too weak and Whisper heard "Hate is". Its first vowel is now longer and at full strength.
- **Don't lift a whole exclamation** (GJ: "why does if this ever drops run sound like he is moaning?"). The first version raised the line 2.5 semitones and took back half of its fall, which put "If this ever drops, run!" about 6 semitones above his normal voice. It held "drops" on one high note and let "run" sink slowly from its peak. Keep the line at its own pitch and put the excitement in one short accent.
- **Questions and exclamations:** Kokoro ended "Are your clams hungry again?" on a fall (108 → 83 Hz), like a statement, and ran "guy! Are" together with 50 ms between them. Both are fixed by `PROSODY`; check new ones with a pitch track (`librosa.pyin`) as well as by ear.
- **Sarcasm isn't a question** (GJ: "Do not make sarcasm tone sound like real questions"). Keep the "?" in the caption and write a period in the spoken text: The Thump-Thump Road's boss says `"See. Even your gaps know you were wrong."` under the caption "See?". A yes/no question that starts with an auxiliary would get the rise.
- **Heteronyms in a new sentence shape:** misaki tagged "close" in "his gaps finally close." as the adjective (klˈOs). Read `out/pronunciation.txt` every time and force the verb with `[close](/klˈOz/)`.
- **"..." is three tokens:** misaki writes an ellipsis as three periods. `delivery()` treats the run as one mark; when the code changes, bump `DELIVERY_REV` so cached lines are spoken again.
- **Reaching into a box:** stand the person close behind it and give the hands `('world', point)` targets. The arms reached half a metre from the shoulder with no lean.
  - **Lean direction:** a negative `lean` tips the body forward (`-0.2` puts the head 0.13 m further over the box).
  - **Positive lean tips it back,** and swings what hangs below the hips (sash ends) forward, through the box wall.

## What it can't do
- **No real lying poses:** lying is a standing pose rotated onto its front, and a sprawl over a crate is a kneeling lean. A person can't lift their head while lying on their front.
- **Small crowds:** about 25 people a frame keeps renders under ~2 s. Far crowds would need impostors.
- **Painted hair:** hair is painted on the head, plus optional 3D spikes. There's no long or flowing 3D hair.
- **No cloth or physics:** the blanket and the plumes are rigid, and falling things follow hand-written arcs.
- **The sky doesn't move:** the clouds are painted into the sky texture.

## Dependencies (tested)
Python 3.13, moderngl 5.x on Mesa llvmpipe (EGL), skia-python, numpy, scipy, opencv-python, soundfile, Pillow and ffmpeg. The fonts come from `get_fonts.py`: Komika Axis is freeware by Apostrophic Labs that may be used as-is but not re-released, so it is downloaded, never committed.

The narration (`voice.py`) needs:
- **Model:** Kokoro v1.0 fp32 (Apache-2.0) from `get_voice.py`.
- **Synthesis and phonemes:** kokoro-onnx 0.6.1, onnxruntime 1.29, onnx 1.23, misaki 0.7.4, num2words 0.5.14, espeakng-loader 0.2.4 and phonemizer 3.6.
- **spaCy:** 3.8 with `en_core_web_sm` 3.8.0, from its GitHub release wheel.
- **Polish:** pedalboard 0.9.26 and pyloudnorm 0.2.0.

`../../setup.sh stickman-stories` installs them.
