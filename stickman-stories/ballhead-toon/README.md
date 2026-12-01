# ballhead-toon

The ball-head Shorts in the look of GJ's cheese-and-pirates reference (Dec 1, 2026), which he called "the style I want you to use". It renders on a CPU with moderngl (OpenGL over EGL on Mesa llvmpipe), with no Blender, at about 1.2 to 2 s a 1080×1920 frame on a 2-core cloud session.
- **People:** real 3D toon people, not cut-outs: cream heads that shade to light blue underneath, black bar brows and pupils, pill-shaped bodies, pants with pale cuffs, thin black limbs and thick ink outlines.
- **Sets:** warm painted stone and wood under a deep blue sky with cel-shaded clouds.
- **Captions:** Komika Axis, one or two words at a time.
- **Cutting:** a new camera set-up on the caption beats, about every second.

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
  - `episode3d.py`: scenes to frames and mp4s (unchanged from `../ballhead-3d`).
- **People:**
  - `people.py`: the reference's proportions in head radii.
    - **Body:** an upright pill torso ~0.68 R across.
    - **Pants:** pant-leg tubes that follow the legs and end in a pale rolled cuff.
    - **Legs and feet:** bare stick legs below the pants, little black oval feet.
    - **Builds:** `regular`, `slim`, `big`, `round`, `tall`, `coat` (long coat, no pants), `kid`, `short`.
    - **Extras:** a 3D sash with a knot and tails, a baseball `cap` with a darker band and the visor turned to the side, spiky hair `spikes`, `knight` and `general` helmets with feather plumes and cheek guards. The older hats are kept.
    - `look=dict(cutout=True)` brings back a `../ballhead-3d` cut-out.
  - `faces.py`: the face decals.
    - **Measured on the reference hero:** lid lines just below the middle of the head, half-oval pupils, thick arched bar brows, a small mouth, all in warm dark-brown ink.
    - **New styles:** `stung` (red bee-sting bumps), `drool`, and the `stubble` and `goatee` mustaches.
  - `outfits.py`: painted torsos. New ones are `open_vest` (an open vest over a drawn chest, gold buttons), `tabard` (a guard's mail and tabard with a crest), `plate` (a knight's plate under a tabard) and `captain`. Torso textures run by height, so y = 0 is under the chin.
- **Sets and props:**
  - `castle3d.py`: a fairy-tale castle and its props.
    - **The castle:** the wall walk with merlons, two towers, a gate, stairs, a courtyard, a field with trees and hills, and snow for the night version.
    - **The cellar:** a hive cellar.
    - **Props:** `skep` hives, `crate` with `padlock`, `blanket`, `sword`, `sword_rack`, `ladder`, `horn`, `torch`, `lantern`, `banner`, `shelf`, `dipper`, `pancakes`.
    - **Placement helpers:** `crenel_xs()` gives the gaps where things sit on the battlements.
  - `fx3d.py`: the reference's effects.
    - **3D:** inked smoke `puffs` and swarms of `bees` (`swarm()` flies them).
    - **Sprites:** the white impact `star`, the yellow radial `burst` behind a hit, and flickering `flame`s.
    - **Particles in one mesh:** `snow`, `dust`, `sparks`.
  - `tex.py`: procedural textures. New ones are `toon_sky` (a deep-blue gradient and cel-shaded cumulus: day, dawn, night, storm), `straw` and `flagstones`.
  - `props3d.py`, `sets3d.py`, `geo.py`: as in `../ballhead-3d`.
- **Words and sound:**
  - `words.py`: the reference's caption chunks. Captions show one word at a time; a short word rides with its neighbour ("FOR HIS", "THE OLDEST"), and two words spoken within 0.3 s share a caption.
  - `sound.py`: the music bed and effects.
    - **Bed:** a D-minor adventure groove at 96 BPM, mostly under 300 Hz and ~18 dB under the voice, like the reference's.
    - **Effects:** `slap`, `buzz`, `horn`, `lock`, `thud`, `rip`, `puff`, `wind`, `yell`, `boing`.
    - **Mix:** a whoosh on every cut (`cuts=`), and events timed in scene seconds (line index -1).
  - `get_fonts.py`: downloads Komika Axis (captions) and Montserrat (labels), pinned and SHA-256-checked.

## Reuse
1. Run `python3 get_fonts.py` once.
2. Copy `../castle-bees`, write a new `story.py` (lines, voice, events) and `scenes.py`.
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

## What it can't do
- **No real lying poses:** lying is a standing pose rotated onto its front, and a sprawl over a crate is a kneeling lean. A person can't lift their head while lying on their front.
- **Small crowds:** about 25 people a frame keeps renders under ~2 s. Far crowds would need impostors.
- **Painted hair:** hair is painted on the head, plus optional 3D spikes. There's no long or flowing 3D hair.
- **No cloth or physics:** the blanket and the plumes are rigid, and falling things follow hand-written arcs.
- **The sky doesn't move:** the clouds are painted into the sky texture.

## Dependencies (tested)
Python 3.13, moderngl 5.x on Mesa llvmpipe (EGL), skia-python, numpy, scipy, opencv-python, soundfile, Pillow and ffmpeg. The narration comes from `../../kids-songs/storytime-narrator` (Kokoro v1.0 int8). The fonts come from `get_fonts.py`: Komika Axis is freeware by Apostrophic Labs that may be used as-is but not re-released, so it is downloaded, never committed.
