# ballhead-3d

The real-3D version of the ball-head Shorts: toon-shaded ball-head people with ink faces and outlines in lit 3D sets, with sun shadows, depth of field, a moving camera and the references' word captions. It renders on a CPU with moderngl (OpenGL 3.3 over EGL on Mesa llvmpipe) at about 1 s a 1080×1920 frame on a 2-core cloud session, with no Blender.

It replaces `../ballhead-kit` (2D drawing that fakes depth) for this format: the reference Shorts are real 3D, and this kit was rebuilt by matching their frames side by side. `STYLE.md` lists what they do, measured from 8 recordings of 6 reference Shorts (Nov 28, 2026), and `style.json` holds the numbers.

![preview](preview.png)

**Used in:** The Lemon King 3D (`../lemon-king-3d`, Nov 2026), a remake of the 2D demo in this look; every frame came from this kit. `python preview.py` redraws `preview.png`: 16 faces, a line-up of 8 character types and 4 sets.
- **Checked from a fresh clone** of the branch, with `get_fonts.py` run there (re-run after the head and eye change):
  - `preview.py` redrew `preview.png` byte-identical, in 5 s.
  - `../lemon-king-3d/build.py --frames 6.6,33.5` spoke the narration from scratch: its narration and timeline were byte-identical to the delivered ones, and the two 1080×1920 frames were byte-identical to the same frames rendered before the commit.
- **Also checked by eye:** the references and this kit rendered the same kinds of shot side by side: the railroad pair, the guard close-up, the grinning boss.
- **Heads and eyes, Nov 28 (GJ: "less circular", eyes "a line above with a circle below"):** the heads became ovals and the eyes a lid line with a U-shaped pupil hanging from it. Both were measured on GJ's crop of the railroad engineer: the head is 10% wider than tall, and every face part was measured in head half-widths. A long-lens render of the engineer was then matched to the crop side by side, and so were the bowler man, the sheriff and the emperor against their reference frames.

## Files
- **Rendering:**
  - `toon3d.py`: the renderer.
    - **Passes:** sun shadow map, toon-shaded MSAA pass, inverted-hull ink outlines, equirectangular sky, sprites (alpha, multiply, additive), screen-space ink lines on set edges.
    - **Settings at the top:** MSAA, shadow map size, lamp count, ink colour, edge width.
  - `post3d.py`: depth of field and bloom (from `../../shared/lowpoly-gl/post.py`), a filmic tone map tuned bright and saturated, vignette, whip-pan motion blur, fades.
  - `stage.py`: the asset library, frame shooting and captions.
    - `Lib`: uploads meshes and textures once (faces, hair, outfits, hats, procedural textures, text).
    - `shoot()`: renders one frame.
    - `caption()`: the references' captions.
    - `LIGHT`: presets `sunny`, `desert`, `golden`, `night`, `office`, `store`, `warm_room`.
- **People:**
  - `people.py`: `Person(look).pose(lib, ...)`: body, head, hat, rubber-hose limbs by two-bone IK, puffs, sweat, Z's. Returns the items and anchor points (hands, head, top, mouth) for holding props.
  - `faces.py`: the face decals and painted hair. `HEAD_SHAPE` (the oval) and the face measurements are at the top; `EXPR` lists the expressions.
    - **Expressions:** 31 (`EXPR`), plus mustaches, beards, glasses, aviators, blush, tears.
    - **Hair styles:** `short`, `part`, `sides`, `bowl`, `buzz`, `curly`, `long`, `bob`, or none.
  - `outfits.py`: 19 outfits painted with ink details.
- **Sets and props:**
  - `props3d.py`: market, street, indoor and general props (listed in its docstring).
  - `sets3d.py`: `maple_street`, `bedroom`, `grocery`, `railroad`, `office`.
  - `tex.py`: procedural textures from code: skies, gravel, grass, asphalt, sidewalk, planks, bricks, stones, cinder blocks, tiles, carpet, ceiling, canyon strata, wire, and more.
  - `geo.py`: mesh builders: sphere, lathe, tube, box, rounded box, cylinder, torus, extrude, Bezier limbs.
- **Episodes:** `episode3d.py` has `render(tl, scenes, outdir)`, the same interface as `../ballhead-kit`, so an episode's `build.py` swaps one import. It also has camera helpers (`dolly`, `orbit`, `shake`, `shot`), the cut punch-in and the end fade.
- **Other files:** `get_fonts.py` (Montserrat, pinned and hash-checked), `STYLE.md`, `style.json`, `preview.py`.

## Reuse
```bash
./setup.sh stickman-stories          # moderngl, skia, Kokoro, ffmpeg check; then:
python3 stickman-stories/ballhead-3d/get_fonts.py
cp -r stickman-stories/lemon-king-3d stickman-stories/my-episode   # then edit story.py and scenes.py
cd stickman-stories/my-episode && python3 build.py
```
- **A scene:** `SCENES[name] = dict(set=lambda lib: sets3d.maple_street(lib), draw=fn)`.
  - `fn(lib, t, x, st)` returns `dict(items=..., cam=..., post=dict(dof=4.0), cut=since)`.
  - **Arguments:** `t` is scene seconds; `x.T`, `x.E` and `x.C` are line starts, line ends and caption starts.
  - **Pacing:** cut on caption starts with `shot([0, x.C[2]], t)` to keep the references' 1 to 1.5 s pace.
- **Look first:** render stills before a full build:

  ```bash
  RES=540x960 python3 -c "import episode3d; episode3d.render(tl, SCENES, None, frames_at=[...])"
  ```
- **People:**
  ```python
  from people import Person
  ENGINEER = Person(outfit='vest', top='#24907E', bottom='#4A3426', trim='#C8343A', hat='flatcap',
                    hat_col='#3C5A9A', hat_trim='#EEF2F6', hair='short', hair_col='#7A5232')
  items, a = ENGINEER.pose(lib, at=(0, 0), yaw=0.2, t=t, expr='smug', arms=('down', 'hip'), look=(0.1, 0.05))
  items += props3d.lemon(lib, geo.T(*a['hand_r']))
  ```
  - **The look:**
    - **Clothes:** `outfit`, `top`, `bottom`, `trim`, `extra` (outfit options such as `tie`, `badge`, `belt`, `number`, `pants_y`)
    - **Body and head:** `build` (`regular`, `slim`, `big`, `round`, `tall`, `kid`, `short`), `skin`
    - **Hair:** `hair`, `hair_col`, `tuft`, `bun`
    - **Hat:** `hat`, `hat_col`, `hat_trim`, `hat_tilt`, `label` (a word on the cap)
    - **Face:** `face` (`mustache`, `beard`, `glasses`, `aviators`, `blush`...)
    - **Hands and feet:** `gloves`, `shoes`
  - **Arms:** `down`, `hip`, `wave`, `point`, `point_up`, `up`, `cheer`, `hold`, `hold_high`, `chin`, `think`, `cross`, `fist`, `shrug`, `phone`, `reach`, `behind`, `face`, `head`, `swing` (walking).
    - Or give a target `(outward, forward, height)`, or `('world', (x, y, z))` to put a hand on something in the set.
  - **Legs:** `stand`, `wide`, `walk` (`walk=phase`), `run`, `sit` (`sit=seat height`), `kneel`, `jump`.
  - **Faces:** `expr=` takes a name from `faces.EXPR`.
    - **The lid line with the U pupil:** `neutral` (the references' deadpan), `bored`, `unimpressed`, `smug`, `smile`, `grin`, `smug_grin`, `angry`, `mad`, `determined`, `evil`, `sad`, `worried`, `talk`, `suspicious`, `side_eye`.
    - **Reactions:** `wide_grin`, `happy`, `joy`, `laugh`, `furious`, `shock`, `wide`, `nervous`, `scared`, `cry`, `laughcry`, `cool`, `starry`, `sleep`, `hypno`, `dead`, `dots`, `blank`.
    - `look=(x, y)` turns the head; `gaze=(x, y)` (each -1 to 1) slides the pupils under the lid lines.
    - A new look is one `EXPR` entry: eyes, brows (tilt, lift), mouth and options. The options are `open` (how far the U hangs), `tilt` (the lid lines), `gaze` and `pr` (pupil size).
  - **Effects:** `fx=('steam',)`, `('sweat',)` and `('zzz',)`. `expr='mad'` also turns the head purple.

## Gotchas
- **Framing:** with a vertical FOV of 40°, a person needs 2 to 2.5 m of camera distance for a medium shot and about 1.6 m for a close-up. Closer than that cuts off the hat, which the references never do.
- **Close cameras enlarge faces:** a camera 1 m from a head makes the face about 30% bigger against the outline than a long lens does. The face was measured on a long-lens reference shot, so compare with long lenses (3 m or more).
- **The head is an oval:** `faces.HEAD_SHAPE` scales the head's matrix, so hats, labels, tufts and buns attached to it get the same squash and still fit. The face texture is drawn stretched by the inverse, so it lands undistorted.
- **Hair textures have no anisotropic filtering:** on llvmpipe it left a dotted seam down the back of every head.
- **Fonts:** run `get_fonts.py` for the caption font. Without it, captions fall back to a system Montserrat, then to DejaVu Sans Bold.
- **Vertex stride:** every vertex array keeps the 44-byte stride. Dropping the trailing padding broke the outline and shadow passes once: outlines came out as giant shapes.
- **Text quads:** sign and label quads use `tmode=3` (alpha cut-out). Blended text shows the quad's base colour as a box behind the letters.
- **Ink colours:** they are sRGB values and are made linear in the shaders. A value passed as linear makes grey outlines.
- **Static set items:** `episode3d` builds each set once per process, keyed by its set function. Make per-frame changes in `draw`, not in the set.
- **One pose per Person per frame:** a Person's arms and legs are one dynamic mesh keyed by the Person. To show two copies of the same look in one frame, make two `Person` objects or pass different `slot=` values.
- **Sun shadows only fall near the camera target:** the shadow map covers a 6 m radius around it (`LIGHT[...]['shadow']['radius']`). Raise the radius for wide shots, at the cost of softer shadows.
- **Sets need walls:** the screen is black wherever no geometry is drawn and the set has no sky (`sky=None`).

## What it can't do
- **Lighting:** no global illumination, reflections or refraction. The light is one sun with soft PCF shadows, sky and ground ambient and up to 4 lamps. There's no volumetric light (the references' god rays).
- **Characters:** no skinned meshes; they're rigid parts, IK tubes and textured decals. No lip sync: mouths flap with `talk=True`.
- **Sets:** the stylized-realistic sets of some references (dense 3D grass, photo-like trees, armies of hundreds) are beyond a 2-core CPU budget. Trees are leafy toon blobs and grass is a texture.
- **The painted-backdrop look:** the seismoscope reference's painted 2D backdrops aren't built in. A painted image can go on a big unlit quad behind the set.
- **Real people and logos:** none. Stories should use made-up people and companies.

## Dependencies (tested)
- Python 3.13.18, moderngl 5.13.0 on Mesa 25.2.8 llvmpipe (EGL, OpenGL 4.5 core), numpy 2.5.3, opencv-python-headless 5.0.0.93, skia-python 144.1, pillow 12.3.0
- `../../shared/lowpoly-gl/post.py` (depth of field, bloom, ACES) imported by path; `../../kids-songs/storytime-kit` for the timeline helpers and encoding; ffmpeg 6.1.1 with libx264
- Montserrat (OFL), fetched by `get_fonts.py`
