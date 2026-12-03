# thump-road

The complete code behind The Thump-Thump Road (Dec 2 2026; 72.3 s, 2,169 frames, 1080×1920, 30 fps). It copies the style and format of GJ's third reference, a screen recording of a railroad story Short, with roads and cars in place of rails and trains. GJ asked for:
- **A very high-quality 3D background, made in Blender:** every background here is a Cycles render (bpy 5.3 on the CPU) of a set built from code: a red sandstone canyon, two highways on its ledges, a desert town and an office.
- **People that read as distinctly 2D, with outlines:** the cut-out look of `../pearl-vase` (`look.py`): flat drawings with heavy outlines, drawn over each plate from the same camera, with soft contact shadows and the plates' sun.
- **A careful voice:** sarcasm never said as a real question, statements ending lower, and nothing that sounds like moaning. `../ballhead-toon/voice.py`'s delivery now does the last two for every story; the sarcastic "See?" is spoken as "See.".

The story keeps the reference's beats. A young engineer cuts a finger-wide gap into his brand-new highway every fifteen feet, and his boss goes purple. The rival company pours one long, smooth road, finishes first and takes every car, while his road goes thump-thump and the papers call it the Thump-Thump Road. Then summer comes: his gaps shrink (a coin fits in May, barely a sheet of paper in July) and his boss gloats, until on the hottest day his gaps close, slab touching slab, and the perfect highway bursts up into a ramp right as a car drives onto it. The people, the town and both companies are made up.

![preview](preview.png)

**Used in:** The Thump-Thump Road, sent to GJ on Dec 2 2026 (72.30 s, 2,169 frames, H.264 + AAC, -14.0 LUFS integrated, measured on the file).
- **How it was checked:**
  - **Shots:** every shot, on contact sheets of shot middles at 270×480 over quick draft plates, then frames of every scene at full size on the final plates. Fixed from those:
    - **The canyon:** the first aerial showed only one wall, and the look over the edge showed only haze. The canyon also ended in a wall at the end of the road, and the rock's repeating bands read as stripes.
    - **The gap:** it read as a grey step until the close-ups looked into the sun and the joint filler went in. The far slab's layer had covered the gap with its own front face.
    - **The cars:** a layer cut off at the plate's edge, the riders' legs hanging under the car, the windscreen frame across their faces, and a pale patch of shadow-catcher veil travelling with the car.
    - **Small things:** the fork's signs had their words inside the boards, the newspaper's masthead ran off the page, and the engineer was out of frame on the planks.
  - **Narration** (spoken before the pictures, in the same session): Whisper (`../../shared/narration-check`) heard every line as written in context. `out/pronunciation.txt` lists "perfect" twice (the adjective) and "close" (forced to the verb).
  - **Pitch** (librosa pyin on the final narration): "*wrecking*" peaks at 244 Hz and "highway!" falls to 94 Hz. The sarcastic "See." falls from 197 to 140 Hz, and "wrong." ends at 82 Hz from 113.
- **Checked from a fresh clone of the branch:**
  - **The sound:** the narration and the mix came out sample-identical to the delivered ones. The timeline (lines, word times and captions), `out/pronunciation.txt`, `out/script.txt` and the cut times were byte-identical.
  - **The picture:** five 1080×1920 frames (at 6.2, 21.3, 33.3, 44.9 and 71.6 s), rendered over the delivered plates, were byte-identical. The town banner plate, rendered again, was pixel-identical.
  - **The other episodes:** The Pearl Vase's narration (pinned to `'v2'`) and Castle Bees' (delivery off) rebuilt sample-identical. The Pearl Vase's mix still matches the audio of the delivered version 2.
- **The render:** the plates took about 2 h on 2 cores: 29 plates at 1.5–6 min each (most 3.5–4.5 min) and 6 layers at 0.7–3 min. The picture took about 16 min, 0.06–0.85 s a frame (people cost most). Both were measured while the other ran on the same cores.

## Files
- `story.py`: the 26 narration lines (scene, caption[, what is said, dict(speed, gap)]), the voice (`am_eric:0.5+am_fenrir:0.5` at 1.11, the delivery controls on), the music level, the sound effects by shot (with the four thumps where his car's wheels cross the gaps), the thumbnail frame (`THUMB_CAPTION` keeps its caption) and the YouTube title and description (`YOUTUBE`).
  - **Said differently from the caption:** `"You're *wrecking* my highway!"` (the accent on "wrecking"), `"See. Even your gaps know you were wrong."` under "See?", and `[close](/klˈOz/)`, because misaki read "his gaps finally close." as the adjective.
- `shots.py`: the plates: one camera each (eye, target, vertical field of view), depth of field, a state of the set, objects to hide and layers to render alone. Pure Python, read by Blender and by the compositor.
  - **Overscan:** plates are 12% larger than the frame each way (1210×2150), so the compositor can push in and pan.
  - **The world:** metres, z up. His road runs along +Y at x 0 on the canyon's west ledge, with the drop on +X; the rival's road is 150 m across, on the east ledge; the town and the office are separate sets.
  - **States:** `pour`, `ribbon`, `sun` (the afternoon light) and `burst` for the rival's road; `may`, `july` and `shut` narrow the close-ups' gap (`GAP_STATE`).
- `blend_sets.py`: builds the sets in bpy and renders the plates: `python3 blend_sets.py` renders every plate or layer not on disk yet; `python3 blend_sets.py key1,key2` renders those again.
  - **The canyon:** heightfield walls with sandstone ledges, 4.5 km long so the roads fade into the haze both ways, and cliffs that step in as they drop to a V far below. Materials fade far and deep surfaces into the haze, so it has no bottom.
  - **Sandstone (`mat_rock`):** strata of every thickness from a noise read along the warped height, thin laminations, the odd bleached layer, dark desert-varnish streaks down the face and grime in the hollows.
  - **His road:** 15-ft slabs with a gap between each, dark joint filler just under the surface (so a gap reads black), yellow dashes, gravel shoulders, white guard posts and a rail. His site has cones, barrels, the concrete saw, a ROAD WORK barricade, planks and a shack with a calendar and a thermometer.
  - **The rival's road:** one piece of pale polished concrete with white curbs, red and white flags, an arch ("SMOOTHWAY HIGHWAY CO."), a ribbon for the opening, a cement mixer, a pour of wet concrete, and the burst: two slabs heaved up 15° into a ramp with rubble at its feet.
  - **Cars:** a 1930s open tourer (fenders, running boards, chrome grille with slats, whitewalls, a spare) with clear glass and no seat backs, so the 2D passengers show.
  - **The town and the office:** storefronts, a banner ("FIRST ROAD IN GETS EVERY CAR!"), a newsstand and a fork with two signs; a wood-panelled office with a desk and a big red button.
  - **Light:** a painted sky with clouds and one sun: morning from the east over his road and the town, a low afternoon sun from the west over the rival's road (`SUN`, `LIGHTS`).
  - **Layers:** a layer (a car, a slab) is rendered alone on a transparent film with the rest of the set still in the light (it shades, shadows and is reflected) but out of the picture. A car's layer catches its own shadow on the road (`catch`), so the shadow moves with it.
- `hybrid.py`: the compositor. Each frame is a plate pushed in and panned, the Blender layers moved by projecting their objects' new positions, the kit's 2D people drawn from the matching camera with contact shadows, 2D effects, a vignette and the captions.
- `scenes.py`: one scene per line, cut on word positions, with the people placed in world coordinates.
  - **The cars:** `s_glide` and `s_thump` bring the two cars towards the camera along the same framing, one smooth, one jolting at every gap (`thump_times()`, `jolt()`); `car_path()` takes the last car up the ramp and off it in slow motion.
  - **The gap:** `gap_layer(width)` slides the far slab towards the near one and lays the near slab over it again, for the shrinking and the closing; May, July and the closed gap are their own plates from the same camera.
  - **Lights for the people:** `canyon` (the morning sun) and `canyon_pm` (the afternoon sun), matched to Blender's sun, and `office`.
- `cast.py`: the people (the engineer in a yellow hard hat and teal vest, his boss in a bowler with a walrus mustache, the rival in a top hat, the crew, the pour crew, a newsboy, townsfolk, drivers) as `../ballhead-toon` looks.
- `fx2d.py`: 2D effects placed in the world: a newspaper, saw sparks, perspective cracks, concrete chips and debris, dust, sweat, a flash, heat shimmer, and birds wheeling over the canyon, paler the deeper they fly.
- `sfx.py`: the episode's own synthesized sounds, added to the kit's: a concrete saw, concrete groaning in the heat, a creak, an old engine, paper, a coin.
- `look.py`: the cut-out look, as in `../pearl-vase`.
- `build.py`: narration → captions → cut times → sound effects → mix → plates (rendered when missing) → picture → mp4 + thumbnail. `--stills`, `--frames t1,t2`, `--only k`, `--audio-only`, `--thumb`.

## Reuse
1. **New story, same sets:** write new lines in `story.py`, run `python build.py --audio-only`, read `out/pronunciation.txt`, run `../../shared/narration-check` on `out/script.txt` and listen to `out/mix.wav`.
2. **New shots:** add cameras to `shots.PLATES`, then draft them fast: `THUMP_OUT=/tmp/d PLATE_SCALE=0.3 PLATE_SAMPLES=8 python3 blend_sets.py key1,key2` (10–20 s a plate), and look at them composited with `THUMP_PLATES=/tmp/d/plates python build.py --frames t1,t2` (draft plates are blown up to the full plate size).
3. **New places:** add a builder to `BUILDERS` and its light to `LIGHTS`.
4. Render the full plates once (3.5–4.5 min each on 2 cores), then the picture.

## Gotchas
- **The tall frame is narrow:** at a vertical field of view of 40° the frame is 23° wide. A car 4.5 m long needs to be 10 m away to fit; a shot looking along a road sees only one wall, and the canyon's depth shows only from the air or over the edge.
- **Look at a gap against the light:** with the sun behind the camera, the far face of a 4 cm gap is lit and the gap reads as a grey step. These close-ups look towards the sun, and a dark joint filler sits just under the surface.
- **A layer rendered alone loses its occlusion:** the far slab rendered by itself showed its whole front face, sunlit, over the near slab. Layers now keep the rest of the set in the light but out of the picture (`visible_camera = False`), and the near slab is laid back over the moving far slab.
- **Render a moving car where it comes closest:** a layer is a 2D picture, so one rendered small and blown up blurs, and one partly outside the plate stays cut off. `CAR_THUMP`, `CAR_SMOOTH` and `CAR_FLY` are where each car is largest and whole.
- **Draft plates must match the cameras:** a draft rendered before a camera changed puts the moved layers and the people in the wrong place. Re-draft after any camera change.
- **`build.py --frames` renders missing plates:** without `THUMP_PLATES` it starts a full plate render in the background. With `THUMP_PLATES` set it only warns.
- **People in cars:** riders are 2D people standing on the car's floor (0.55 m up) and seated high (`sit=0.5`), and the car layer is drawn over them, so the body hides their legs. With their feet on the road, their stick legs showed under the car, where the layer is see-through. The windscreen is low so their heads clear its frame, the driver sits on the left, and seen from below a car hides its riders.
- **Haze is in the materials:** `_haze()` mixes every surface to the haze colour by distance and depth. New materials need it, or they stand out of the haze.

## What it can't do
- **People don't touch the set in depth:** each drawing sits at one depth, so nobody can step behind a car or lean on the desk.
- **The burst is a cut:** the road cuts from flat to heaved with a flash, dust and 2D debris; the slabs don't animate.
- **The cars are pictures:** they move, scale and tilt in 2D; their wheels don't turn and their pitch is drawn as a tilt.
- **No real water or concrete flow:** the pour is a still stream and a puddle.

## Dependencies (tested)
Those of `../ballhead-toon` (its narrator, fonts and sound) and `../ballhead-kit`, plus Blender 5.3 as a Python module (bpy 5.3.0, Cycles on the CPU): `../../setup.sh stickman-stories --bpy`. The Blender signs use Poppins Bold (else DejaVu Sans Bold) and the calendar DejaVu Serif Bold, from the system font folders when they're there; without them Blender uses its own font. The 2D newspaper uses DejaVu Serif Bold, or skia's default.
