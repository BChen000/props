# ballhead-3d

The ball-head Shorts the references' way: flat-drawn ball-head people (ink faces and outlines, painted shading) standing in lit 3D sets as cut-outs, with depth of field, a moving camera and the references' word captions. It renders on a CPU with moderngl (OpenGL 4.5 core over EGL on Mesa llvmpipe) at about 1.1 to 1.5 s a 1080×1920 frame on a 2-core cloud session, with no Blender.

The method, from frame-by-frame analysis of the references (Nov 30, 2026):
- **People are 2D drawings in a 3D world.** Each person is drawn flat with a level orthographic camera into an atlas, with a fixed upper-left "studio" light, ink outlines and no shadows. The drawing then stands in the set as a screen-facing card at the depth of its feet.
- **What the card gets from the set:** it's sized by distance and hidden by anything in front of it. It also takes the scene's light as a tint, so night scenes and lamps darken or warm people.
- **What it doesn't get:** it casts no shadow and never changes with the camera's height: a high camera still sees people straight-on.
- **Inside a shot, the drawing stays the same.** People are drawn as seen from the shot's first camera direction, so a camera move slides and scales them like cards.

It replaces `../ballhead-kit` (2D drawing that fakes depth) for this format. `STYLE.md` lists what the references do, measured from 8 recordings of 6 reference Shorts (Nov 28 and 30, 2026), and `style.json` holds the numbers.

![preview](preview.png)

**Used in:** The Lemon King 3D (`../lemon-king-3d`, Nov 2026), a remake of the 2D demo in this look; every frame came from this kit. `python preview.py` redraws `preview.png`: 16 faces, a line-up of 8 character types and 4 sets.
- **Cut-outs, Nov 30 (GJ: switch to the references' method):**
  - **Side by side with the references:** the high-angle railroad shot (straight-on, no shadow, like theirs).
  - **Test scenes:** four scene lights (sunny, golden, night with and without a warm lamp, office), people sitting on a bench, a desk in front of someone, overlapping people, a walker.
  - **The demo:** every scene of the Lemon King, re-rendered.
- **Checked from a fresh clone** of the branch, with `get_fonts.py` run there (re-run after the cut-out change, Nov 30):
  - `preview.py` redrew `preview.png` byte-identical, in 9 s.
  - `../lemon-king-3d/build.py --frames 6.6,33.5` spoke the narration from scratch: its narration and timeline were byte-identical to the delivered ones, and the two 1080×1920 frames were byte-identical to the same frames rendered before the commit.
- **Also checked by eye:** the references and this kit rendered the same kinds of shot side by side: the railroad pair, the guard close-up, the grinning boss.
- **Heads and eyes, Nov 28 (GJ: "less circular", eyes "a line above with a circle below"):** the heads became ovals and the eyes a lid line with a U-shaped pupil hanging from it. Both were measured on GJ's crop of the railroad engineer: the head is 10% wider than tall, and every face part was measured in head half-widths. A long-lens render of the engineer was then matched to the crop side by side, and so were the bowler man, the sheriff and the emperor against their reference frames.

## Files
- **Rendering:**
  - `toon3d.py`: the renderer.
    - **Passes:**
      - **Cut-out atlas:** each person drawn flat into its own rectangle.
      - **Set:** sun shadow map, toon-shaded MSAA pass, inverted-hull ink outlines.
      - **Cut-out cards:** depth-tested, coverage from the drawing's alpha.
      - **Then:** equirectangular sky, sprites (alpha, multiply, additive), screen-space ink lines on set edges.
    - **Settings at the top:** MSAA, shadow map size, lamp count, ink colour, edge width, atlas size.
  - `post3d.py`: depth of field and bloom (from `../../shared/lowpoly-gl/post.py`), a filmic tone map tuned bright and saturated, vignette, whip-pan motion blur, fades. Cut-out people take only `CARD_DOF` (25%) of the blur their distance would give, so people in the background stay sharp, as in the references.
  - `stage.py`: the asset library, frame shooting and captions.
    - `Lib`: uploads meshes and textures once (faces, hair, outfits, hats, procedural textures, text).
    - `shoot()`: renders one frame. It splits off each person's items (tagged by `Person.pose`) and plans their cut-outs with `plan_cutouts()`: which part of the drawing is on screen, at what resolution, where the card stands and in what light.
    - **Cut-out settings at the top:** the drawings' light (`CUT_SUN`, `CUT_LIGHT`), how far a card stands in front of the feet (`CUT_BIAS`, `CUT_BIAS_SIT`), supersampling (`CUT_SS`).
    - `attach(items, anchors)`: puts props into a person's drawing (in a hand, on the head).
    - `caption()`: the references' captions.
    - `LIGHT`: presets `sunny`, `desert`, `golden`, `night`, `office`, `store`, `warm_room`.
- **People:**
  - `people.py`: `Person(look).pose(lib, ...)`: body, head, hat, rubber-hose limbs by two-bone IK, puffs, sweat, Z's. Returns the items, tagged as one cut-out, and anchor points (hands, head, top, mouth, `cut`) for holding props.
  - `faces.py`: the face decals and painted hair. `HEAD_SHAPE` (the oval) and the face measurements are at the top; `EXPR` lists the expressions.
    - **Expressions:** 31 (`EXPR`), plus mustaches, beards, glasses, aviators, blush, tears.
    - **Hair styles:** `short`, `part`, `sides`, `bowl`, `buzz`, `curly`, `long`, `bob`, or none.
  - `outfits.py`: 19 outfits painted with ink details.
- **Sets and props:**
  - `props3d.py`: market, street, indoor and general props (listed in its docstring).
  - `sets3d.py`: `maple_street`, `bedroom`, `grocery`, `railroad`, `office`.
  - `tex.py`: procedural textures from code: skies, gravel, grass, asphalt, sidewalk, planks, bricks, stones, cinder blocks, tiles, carpet, ceiling, canyon strata, wire, and more.
  - `geo.py`: mesh builders: sphere, lathe, tube, box, rounded box, cylinder, torus, extrude, Bezier limbs.
- **Episodes:** `episode3d.py` has `render(tl, scenes, outdir)`, the same interface as `../ballhead-kit`, so an episode's `build.py` swaps one import. It also has camera helpers (`dolly`, `orbit`, `shake`, `shot`), the cut punch-in and the end fade. It draws people from each shot's first camera direction (`shot_view`); a shot dict's `view` overrides it.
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
  items += stage.attach(props3d.lemon(lib, geo.T(*a['hand_r'])), a)     # held: drawn into his cut-out
  ```
  - **Cut-outs:** every pose is one. Anything a person holds or wears goes in with `stage.attach(prop_items, a)`; set pieces don't.
    - `Person(..., cutout=False)` keeps a person in real 3D.
    - `CUTOUTS=0 python3 build.py` renders everyone in real 3D (the look before Nov 30).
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
- **Attach what people hold:** a prop placed at a hand anchor but not attached stays in the 3D set. On a high or low camera the drawing's hand isn't where the 3D hand is, so the prop floats off. `stage.attach` it.
- **Cards stand 0.15 m in front of the feet** (0.4 m when sitting), so the floor and a chair's seat never cut into them. A counter less than that in front of someone won't hide their legs; move them back a little.
- **People don't turn with the camera inside a shot:** they're drawn from the shot's first camera direction, like the references' cards. To show someone from another side, cut to a new shot, change their `yaw`, or pass `view=` in the shot dict.
- **Scene light tints people:** `stage.people_light` scales the drawings by the scene's sun and ambient against `sunny`, plus lamps near the head. `env['people_light'] = (r, g, b)` sets it by hand.
- **Big drawings share one 2560 px atlas:** when several close-ups don't fit, they're all drawn a little smaller (the edges soften slightly).
- **Framing:** with a vertical FOV of 40°, a person needs 2 to 2.5 m of camera distance for a medium shot and about 1.6 m for a close-up. Closer than that cuts off the hat, which the references never do.
- **The head is an oval:** `faces.HEAD_SHAPE` scales the head's matrix, so hats, labels, tufts and buns attached to it get the same squash and still fit. The face texture is drawn stretched by the inverse, so it lands undistorted.
- **Hair textures have no anisotropic filtering:** on llvmpipe it left a dotted seam down the back of every head.
- **Fonts:** run `get_fonts.py` for the caption font. Without it, captions fall back to a system Montserrat, then to DejaVu Sans Bold.
- **Vertex stride:** every vertex array keeps the 44-byte stride. Dropping the trailing padding broke the outline and shadow passes once: outlines came out as giant shapes.
- **Text quads:** sign and label quads use `tmode=3` (alpha cut-out). Blended text shows the quad's base colour as a box behind the letters.
- **Ink colours:** they are sRGB values and are made linear in the shaders. A value passed as linear makes grey outlines.
- **Static set items:** `episode3d` builds each set once per process, keyed by its set function. Make per-frame changes in `draw`, not in the set.
- **Arms and legs are one mesh per pose, made fresh each frame:** `Lib.limb_key()` numbers them within a frame and `shoot()` starts again, so the same Person can be posed twice in a frame. Pose people for the frame you're shooting, not earlier: their limb meshes are reused by the next frame. (Keys made from Python ids used to collide when a loop made and dropped Person objects, and one person lost their arms and legs.)
- **Sun shadows only fall near the camera target:** the shadow map covers a 6 m radius around it (`LIGHT[...]['shadow']['radius']`). Raise the radius for wide shots, at the cost of softer shadows.
- **Sets need walls:** the screen is black wherever no geometry is drawn and the set has no sky (`sky=None`).

## What it can't do
- **Lighting:** no global illumination, reflections or refraction. The light is one sun with soft PCF shadows, sky and ground ambient and up to 4 lamps. There's no volumetric light (the references' god rays). People never receive shadows (the references' don't either).
- **Characters:** no skinned meshes; they're rigid parts, IK tubes and textured decals, drawn flat. No lip sync: mouths flap with `talk=True`. No hand-drawn alternate poses per angle: a turn slides the face round the head.
- **Sets:** the stylized-realistic sets of some references (dense 3D grass, photo-like trees, armies of hundreds) are beyond a 2-core CPU budget. Trees are leafy toon blobs and grass is a texture.
- **The painted-backdrop look:** the seismoscope reference's painted 2D backdrops aren't built in. A painted image can go on a big unlit quad behind the set.
- **Real people and logos:** none. Stories should use made-up people and companies.

## Dependencies (tested)
- Python 3.13.18, moderngl 5.13.0 on Mesa 25.2.8 llvmpipe (EGL, OpenGL 4.5 core; the card shader needs GLSL 4.00 for `gl_SampleMask`), numpy 2.5.3, opencv-python-headless 5.0.0.93, skia-python 144.1, pillow 12.3.0
- `../../shared/lowpoly-gl/post.py` (depth of field, bloom, ACES) imported by path; `../../kids-songs/storytime-kit` for the timeline helpers and encoding; ffmpeg 6.1.1 with libx264
- Montserrat (OFL), fetched by `get_fonts.py`
