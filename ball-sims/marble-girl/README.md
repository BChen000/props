# marble-girl (rigged 3D character)

The marble girl from GJ's lofi stream art (`../marble-grand-prix/assets/girl/marble_girl_4x.png`) as a rigged 3D character for Blender 4.0, built entirely from code. She has an indigo glossy bob with blunt bangs and a top bun with a pink tie, teal headphones with pink caps, a mustard hoodie with cream drawstrings and a blue marble patch, joggers and sneakers. Her face is a smooth vinyl-figure oval with soft round cheeks and chin, with the features painted on like the art: bold closed lash curves with two lashes at the outer corner, a small nose, a tiny smile and pink blush. Arms are IK, fingers are FK, and three integer sliders pick her painted eyes and mouth, so she can talk (14 mouth shapes) and react (6 eye states). `lofi_room.py` builds her purple lofi bedroom around her, and EEVEE Legacy renders her on a 2-core CPU at about 13 s per 864×1536 frame.

![preview](preview.png)

**Used in:** "Why Does Everything Cost More?" (Marble Pop, Dec 2026; `../marble-girl-econ`): she explains inflation to the camera, lip-synced to her voice, and presents, points, snaps, holds a marble and waves using `poses.py`. GJ's notes on earlier versions:
- A 2D face was rejected ("why are you doing 2D?").
- A GL-rendered 3D face with big eyes was rejected ("looks ass").
- What he asked for was "the same style as the picture": painted features on a smooth 3D head.
- Then (Dec 2): her face was too wide, her eyes not thick enough, her forehead bulged and her body was "way too wide to the original". The first fix narrowed the whole face and the hole in her hair, and he answered "her face is not either of these".
- What matched the art was rendering her from the art's angle (`ref_shot.py`) and comparing the two side by side. GJ: "getting there but her face is still a bit too angular", so the jaw and chin were rounded too. The final version has these changes:
  - the face is an oval, widest at the cheekbones, with a full, round jaw and a soft chin
  - the bob is slimmer and its opening follows the face's own outline, so the hair sits close behind the cheeks instead of boxing the face in
  - bigger, bolder eyes and a smaller nose
  - the mouth is lower, the bun is bigger, the neck is shorter and the skin is warmer
  - the shoulders, arms and hands are slimmer

Verified on a 2-core cloud session (Blender 4.0.2 from apt), from a fresh clone of this branch:
- `face_atlas.py` ran in 4 s.
- `girl_geo.py` built the 22 parts in 66 s.
- `build_girl.py` assembled the rig in 2 s: 57 bones, 22 meshes, 311,096 triangles, the face sliders `eye_L`, `eye_R` and `mouth`, and IK controls `hand_ik.L/R` and `elbow_pole.L/R`. All of it matched the build behind the video exactly (identical arrays and atlas).
- `face_shots.py` (3 close-ups, 99 s) and `ref_shot.py` (66 s) rendered the preview's images pixel for pixel, with another render sharing the cores.

## How she's built
1. **Shapes.** `parts.py` describes every organic part as signed distance fields in numpy (`sdf.py`: ellipsoids, capsules, cones and boxes, smooth-unioned in order, then subtractions, intersections and surface detail). The head is an oval face with soft cheeks, a round jaw and chin and a small nose. The bob is a solid with the face opening cut out: the opening follows the face's outline (`face_outline()`), and the fringe ends in pointed clumps. Fine groove clumps run over the hair. The hoodie has sloping shoulders, a hood bunched round the neck and folds at the elbows, and the hands have three-bone fingers and a thumb. The hard parts (headphones, drawstrings, ribbed cuffs and waistband, the patch) are parametric meshes (`meshes.py`).
2. **Meshes.** `girl_geo.py` meshes each shape with marching cubes (1 mm voxels for the head), decimates it (`fast_simplification`) and smooths it. Skin weights come from the same primitives, by how close each vertex lies to each bone's primitives. It adds ambient occlusion from the union of all fields, base colours (the blush is mixed into the skin), front-projected UVs for the painted features, and a hair tangent for the strands. Each part is written as `build/geo/<part>.npz`, plus `manifest.json`. No Blender is needed for this step.
3. **Face.** `face_atlas.py` paints the features with skia in 1024-px cells: `build/face/eyes.png` (6 states) and `mouths.png` (14 shapes).
4. **Rig.** `build_girl.py` (Blender 4.0) builds the armature, binds the meshes and builds the materials:
   - skin with subsurface scattering
   - hair with a strand bump and a clear coat
   - fabric with sheen and a weave bump
   - plastic for the headphones
   - the face decals: drivers carry the `face` bone's sliders into the head material, which shows that cell of each atlas.

   It saves `build/marble_girl.blend`.

## Files
| file | what |
|---|---|
| `settings.py` | **every setting**: the palette, joints, head and face layout (`HEAD`, `NOSE`, `BANGS_Z`, `FACE_OPENING`, `FACE`, `BLUSH`), hand size (`HAND_SCALE`), the eye and mouth state names, the phoneme → mouth map for lip sync |
| `sdf.py` | signed distance primitives, smooth booleans, marching cubes, skin weights, AO |
| `meshes.py` | swept tubes, lathes, ribbed rings, rounded-rectangle sweeps |
| `parts.py` | every body part (head, hair, headphones, hoodie, hands, pants, shoes, cuffs, drawstrings, patch) |
| `girl_geo.py` | meshes, weights, colours, AO, face UVs → `build/geo/` |
| `face_atlas.py` | the painted eyes and mouths → `build/face/` (`--sheet` also writes a contact sheet) |
| `build_girl.py` | the rigged `.blend` (Blender 4.0) |
| `face.py` | named expressions (`neutral`, `happy`, `joy`, `sleepy`, `surprised`, `curious`, `worried`, `smug`, `calm`) as eye + mouth pairs |
| `poses.py` | posing in world terms: `arm`, `elbow`, `hand` presets, `face`, `expression`, `spine`, `head`, `key` |
| `lofi_room.py` | her bedroom (wall, round window with a moon, shelf, poster, desk, teal lamp, jar, notebook, mug, speaker), the lights and the EEVEE look |
| `ref_shot.py` | the lofi pose at her desk, from the art's angle → `build/ref_shot.png` (compare her head with the art's) |
| `face_shots.py` | face close-ups in a row, one per expression → `build/face_shots.png` |
| `style.json` | the palette and proportions |
| `preview.png` | the lofi pose and three expressions |

## Reuse
```bash
./setup.sh marble-girl                       # packages, her voice model, Blender 4.0 + numpy + xvfb checks
python3 face_atlas.py --sheet                # build/face/ (a few seconds)
python3 girl_geo.py                          # build/geo/ (~70 s on 2 cores)
blender -b -P build_girl.py                  # build/marble_girl.blend (a few seconds)
xvfb-run -a blender -b -P ref_shot.py        # build/ref_shot.png: the lofi pose, 1280x720
xvfb-run -a blender -b -P face_shots.py -- neutral,happy,surprised,worried,wide+gasp
```
Pose her from a script (world space, metres, Z up; she faces −Y):
```python
import poses as PZ
rig = bpy.data.objects['MarbleGirl_rig']
PZ.arm(rig, 'R', wrist=(-0.15, -0.27, 0.79), fingers=(-0.25, -0.45, 0.85), palm=(-1, 0, 0.1))   # hand on a jar
PZ.elbow(rig, 'R', (-0.45, 0.20, 0.82))
PZ.hand(rig, 'R', 'cup')                     # relaxed, open, fist, point, pinch, cup, thumbs_up, snap, hold
PZ.face(rig, eye_L='happy', eye_R='happy', mouth='grin')   # or PZ.expression(rig, 'happy')
PZ.spine(rig, lean=4)
PZ.head(rig, nod=-3, tilt=7)
PZ.key(rig, frame)
```
- **Seat her** at a desk like `ref_shot.seat()`: root at z −0.19, thighs 88°, shins −92°, with a desktop at z 0.70.
- **Lip sync:** `settings.VISEME` maps misaki/espeak phonemes to mouth cells. See `../marble-girl-econ/animate.py` (`mouth_track`).
- **Change her look:** edit `settings.py` and rebuild the three steps, then compare `ref_shot.py` with the art at the same angle. The face's shape is set by `HEAD`: its `k_*` blends make it softer or sharper, and the hair opening follows it. the fringe by `BANGS_Z` and `FACE_OPENING['clump']`, the eyes by `FACE` and `face_atlas.closed(w=...)`, and the bob's size by `parts.hair_shape()`. The headphone cups find the hair's side by themselves.

## Gotchas
- **Blender 4.0 or 4.1 only.** She's built for EEVEE Legacy; a `.blend` saved by Blender 5.x won't open in 4.0. Build with the same Blender that renders her. Ubuntu 24.04's apt Blender (4.0.2) runs on the system Python 3.12 and needs `apt-get install -y python3-numpy`.
- **EEVEE needs a display** on Linux: run renders through `xvfb-run -a`.
- **npz files, not pickles,** carry the geometry from `girl_geo.py` (numpy 2) into Blender (numpy 1.26), which can't load numpy 2 pickles.
- **The features are front-projected** onto the head (`uv_eye_L`, `uv_eye_R` mirrored, `uv_mouth`). They read well within about ±35° of head turn and stretch beyond that.
- **The fringe sits just above the eyes:** its clump tips are about 7 mm above the top of the lashes. With less room, her eyes vanished under the fringe whenever she looked down in a wide shot. Taller eye shapes or a camera well above her eye line still hide them, so keep cameras near her eye line when her eyes matter.
- **Judge her from the art's angle.** Front close-ups next to a 3/4 painting mislead: the first fixes were judged that way and missed.
- **Decal UVs come from loop vertex indices** in `build_girl.py`. Blender's `mesh.validate()` can drop degenerate faces, and reading UVs per vertex in face order then speckles the decals.
- **The hair is one rigid shell** on the head bone, and the headphones are rigid too. The hoodie has a CorrectiveSmooth modifier; raising the arms above the shoulders still pinches.
- **Hands and props:** IK only places the wrist, so check for clipping. In the inflation episode her resting left hand sits behind the lollipop stand.
- **Thumbs:** each preset's `swing` turns the thumb about its own pad axis. Negative tucks it across a fist or a pointing hand; without it the thumb stands out like a hitchhiker's. Positive lays it along the index side, as in `hold`, the two-handed jar grip. GJ spotted the stuck-out thumbs on the first thumbnail (Dec 2).
- **Renders** use 6 samples, soft shadows from only the key and lamp lights, no SSR, at 864×1536, upscaled to 1080×1920 (13 s a frame on 2 cores). At 1080×1920 with 8 samples it was about 40 s.

## What it can't do
- No facial deformation: the face is painted states only, with no in-between blinks or lip shapes beyond the 14.
- No cloth or hair simulation, and no leg IK (she's made to sit at a desk; the legs are FK).
- Not tested in Blender 5.x (EEVEE Next); the look was tuned for EEVEE Legacy.
- The bob, bun and headphones are fixed shapes: no other hairstyles or outfits without new `parts.py` code.

## Dependencies (tested)
- Blender 4.0.2 (Ubuntu apt) with python3-numpy 1.26.4 inside it, xvfb
- Python 3.13.18, numpy 2.5.3, scipy 1.18.1, scikit-image 0.26.0, fast-simplification 0.2.0, skia-python 144.1, Pillow 13.0.0
- Linux x86-64, 2 cores
