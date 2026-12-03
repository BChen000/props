# marble-girl-econ (episode template)

The complete code behind the first Marble Girl explainer Short, where the marble girl (`../marble-girl`) explains inflation with a jar of marbles and six lollipops (Marble Pop, Dec 2026; 36.9 s, 885 frames, 1080×1920, 24 fps). It is posted as "Why Does Everything Cost More? 🫙", the first of a new format: she sits at her lofi desk and talks to the camera, lip-synced to her own voice. The town's money is a jar of 30 marbles and the town's stuff is six lollipops, so a lollipop costs five marbles: the glass price tube holds five. Someone makes 30 more marbles, which rain into the jar with real physics. The lollipops don't change, five more marbles drop into the price tube, and she explains inflation. Blender 4.0 EEVEE renders it on a 2-core CPU in about 1 h 45 min; the voice is offline Kokoro and the soundtrack is synthesized.

![preview](preview.png)

**Used in:** "Why Does Everything Cost More? 🫙" made for Marble Pop (Dec 2, 2026). GJ asked for "a new type of marble video: Marble girl ... explains concepts in economics with marble jars" and picked inflation and a talking girl. Her voice is an exception to Marble Pop's no-AI-host-voice rule that GJ chose for this format; there are still no captions or words on screen.

Verified on a 2-core cloud session (Blender 4.0.2 from apt). From a fresh clone of this branch, every step reproduced the delivered build exactly:
- the rig (`../marble-girl`)
- her voice: `timeline.json`, and `narration.wav` sample for sample
- the physics: `sim.npz`, 886 frames, 70 marbles, 200 clacks
- the soundtrack
- a full-size still at 6.0 s, pixel-identical to frame 144 of the render

Times, measured while the full render shared the cores:
- voice 102 s
- physics 37 s
- two full-size stills 49 s
- soundtrack 4 s
- the render: 473 frames at about 13 s each

The delivered mp4 runs 36.9 s (885 frames, 1080×1920, 24 fps). It's H.264 tagged BT.709 with AAC sound at −14.4 LUFS integrated and −1.7 dBFS peak (ffmpeg's ebur128). The thumbnail is `build/thumb.png`: she lifts the full jar and grins, with no text.

After the video was posted, GJ asked whether the thumbs on the thumbnail looked natural. They didn't, so `../marble-girl/poses.py` got a thumb `swing`: pointing, pinching and snapping hands now tuck the thumb in. The thumbnail was re-rendered with it, but the posted video was rendered before the fix. A fresh render matches the posted video except in shots where her hand points, pinches or snaps.

## How it works
1. **Script.** `episode.py` has her 13 lines with the pause after each, and the YouTube copy.
2. **Voice.** `voice_girl.py` speaks each line with Kokoro v1.0 (full precision, misaki phonemes, the delivery controls of `../../stickman-stories/ballhead-toon/voice.py`). The voice is `af_heart:0.75+af_bella:0.25` at speed 1.0. It keeps every phoneme's start and end for lip sync and writes `build/voice/narration.wav` (48 kHz) and `timeline.json`.
3. **Desk and events.** `layout.py` puts the jar, the lollipop stand, the price tube, the notebook and the lamp on the desk. It also holds the two physics events, set from the line times: the pour after line 5 and the five price marbles between lines 8 and 9.
4. **Physics.** `sim.py` (pybullet, 20 substeps a frame) settles 30 marbles in the jar and 5 in the tube, then rains in 30 more and drops in 5 more. It records every marble's position and spin per frame, plus each clack (frame, strength, jar or tube) for the sound.
5. **Animation and render.** `animate.py` opens the rig, seats her and builds the room (`../marble-girl/lofi_room.py`) and the props: an open glass jar whose glass reads at any size, swirl lollipops on a wooden stand, and a test tube on a wooden base.
   - **Poses:** her body blends between named poses on `BEATS` (smootherstep), with breathing and a small head bob while she talks.
   - **Face:** `EYE_TRACK` and `REST_MOUTH` set her painted eyes and resting mouth; while she speaks, her mouth follows the phonemes (`settings.VISEME`, each shape held at least 2 frames).
   - **Cameras:** five cameras cut on `SHOTS`, each pushing in a little.
   - **Frames:** she's rendered on twos, with every frame rendered while marbles fall and on every cut: 473 renders for 885 frames.
6. **Sound.** `audio.py` builds the soundtrack from scratch: a 76 BPM lofi bed (FM electric piano, round bass, brushed drums, vinyl crackle) ducked 45% under her voice, a glass clink for each clack, a sparkle as the new marbles appear, a finger snap and a little chime when the price goes up. It's normalised to −14 LUFS.
7. **Video.** `assemble.py` holds each rendered frame until the next one, scales 864×1536 up to 1080×1920 (Lanczos), encodes H.264 tagged BT.709 and muxes the sound.
8. **Thumbnail.** `animate.py --thumb` renders a full-size still with no text: she lifts the full jar in both hands and grins. Her fingers wrap its front edges and her thumbs run up its sides (`hold`).

## Files
| file | what |
|---|---|
| `episode.py` | her lines and pauses, the YouTube title and description |
| `layout.py` | desk positions, frame rate, the narration offset (`T_OFF`), the pour and price-drop times |
| `voice_girl.py` | her voice with per-phoneme timing → `build/voice/` |
| `sim.py` | marble physics → `build/sim.npz` |
| `animate.py` | **the staging**: `POSES`, `BEATS`, `EYE_TRACK`, `REST_MOUTH`, `SHOTS`, `CAMS`, `FULL_RATE`, `THUMB`; the props, glass, lip sync and render loop. `--stills t,...`, `--render`, `--thumb` |
| `animate_times.py` | the snap, sparkle and chime times for the sound, without Blender |
| `audio.py` | the soundtrack → `build/soundtrack.wav` |
| `assemble.py` | frames + sound → `out/marble_girl_inflation.mp4` (`--partial`: a preview of what has rendered) |
| `make_video.py` | the whole pipeline, skipping finished steps; `--stills`, `--preview` |
| `style.json` | every value, the beats and shots, the copy |
| `preview.png` | eight moments of the video |

## Reuse
```bash
./setup.sh marble-girl                              # packages, her voice model, Blender 4.0 checks
python3 make_video.py --stills 6,15.6,24.2,31       # builds the rig, voice and physics, then half-size stills
python3 make_video.py                               # -> out/marble_girl_inflation.mp4, build/thumb.png, out/youtube.txt
python3 make_video.py --preview                     # while it renders (in another shell): out/preview.mp4 so far
```
The render resumes where it stopped: frames already in `build/frames/` are skipped. Delete `build/frames/` after changing the rig, a pose or a camera.

**A new concept** (saving, interest, supply and demand…): copy this folder, then:
1. Write the lines and copy in `episode.py`, run `python3 voice_girl.py` and read the line times in `build/voice/timeline.json` (add `T_OFF`).
2. Move or replace the props in `layout.py` and `animate.build_props()`, and set the physics events (`POUR`, `TUBE_DROP`) between the right lines; `sim.py` is written for one jar and one tube.
3. Re-stage `BEATS`, `EYE_TRACK`, `REST_MOUTH` and `SHOTS` in `animate.py`. They're written against line times (`L(i, 0)` = line i starts), so small script edits carry over.
4. Check `--stills` at the busiest moments before `--render`.

**Copy** (Marble Pop rules in the repo's `CLAUDE.md`: a short kid-friendly title, a one-line premise, a "Pick your …" line with coloured circles, `Made with …`, a few hashtags; no text on the thumbnail):
- title: `Why Does Everything Cost More? 🫙`
- description: `Marble Girl explains inflation with a jar of marbles and six lollipops.` / `Pick your lollipop in the comments 🔴🟡🟢🔵🟣🟠` / `Made with Blender` / `#marbles #inflation #economics #shorts`

The circles match the six lollipops on her desk.

## Gotchas
- **Glass.** The jar and the tube are Transparent mixed with Glossy by facing angle, plus a faint cool rim glow (`mat_glass`). With a plain low alpha (0.05), the jar disappeared in the wide shot: the highlights fade with the alpha.
- **Narration offset.** The voice starts `T_OFF` (0.25 s) into the video. Line times in `timeline.json` are voice-relative; everything in `animate.py` and `audio.py` adds `T_OFF`.
- **Hand-set events.** `POUR` and `TUBE_DROP` in `layout.py` are fixed seconds. Re-time them if the lines change, then rerun `sim.py`.
- **Her bob covers her cheeks.** The surprised 'cheeks' pose frames her chin, not her cheeks; hands at cheek height would go through her hair.
- **Her resting left hand** sits behind the lollipop stand (visible as a cuff behind it in the price close-up).
- **The thumbnail moves the jar.** `THUMB['jar']` lifts the jar and its marbles into her hands for the still only, and `THUMB['pose']` holds it with the `hold` hands (fingers round the front, thumbs up the sides). Flat open hands beside the glass looked like she was hovering, with the thumbs sticking out.
- **On twos.** Her motion is on twos at 24 fps; falling marbles (`FULL_RATE`) and cuts are rendered on every frame so the physics stays smooth.
- **Render size.** 864×1536 at 6 samples is ~13 s a frame on 2 cores; 1080×1920 at 8 samples was ~40 s. `RES=432x768` for drafts.
- **Blender 4.0** with `xvfb-run` on Linux (`make_video.py` adds it when there's no display).

## What it can't do
- One episode's staging: a new concept needs new props, beats and shots (the steps above), and `sim.py` only knows a jar and a tube.
- Lip sync switches between 14 painted mouth shapes; there's no blending between them.
- No captions or on-screen text, by design (Marble Pop's rules).
- The marble she holds up in line 11 is a prop on her fingertips, not part of the physics.

## Dependencies (tested)
- Blender 4.0.2 (Ubuntu apt) with python3-numpy 1.26.4, xvfb, ffmpeg 6.1.1 (libx264, AAC)
- Python 3.13.18, numpy 2.5.3, scipy 1.18.1, pybullet 3.2.7, soundfile 0.14.0, pyloudnorm 0.2.0, Pillow 13.0.0
- her voice: kokoro-onnx 0.6.1, onnxruntime 1.29.0, onnx 1.23.2, misaki 0.7.4, spaCy 3.8.18 + en_core_web_sm 3.8.0, pedalboard 0.9.26; Kokoro v1.0 full precision (`../../stickman-stories/ballhead-toon/get_voice.py`)
- the rig's own dependencies (`../marble-girl`)
- Linux x86-64, 2 cores
