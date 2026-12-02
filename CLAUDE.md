# BChen000/props

Reusable props for GJ's animated YouTube Shorts: the code, settings and styles behind past videos. New videos start from parts that already work and match each channel's look.
- Read this file first.
- Open a prop's README only for props you're going to use.
- Each README says what the prop made, how to run it, its gotchas and what it can't do.

## Working from this repo
1. **Find props:** pick the props for your channel from the index below.
2. **Set up once per session:** run `./setup.sh <channel>`. It installs the Python packages, downloads fonts, models and (for Wildlore) the asset pack, and checks Blender and ffmpeg. Use `--check` to only report.
   - Installs don't survive a long pause in a session, so rerun it after one.
3. **Build:** make the new video in its own work folder, importing props by path. If one video needs a prop changed, copy the prop there and keep the repo version general.
4. **Give back:** when the video is done, add any new reusable piece as a prop (skill: `add-props-to-repo`), then run `python update_index.py` and open a PR.

## Channels
- **`animal-docs/`: Wildlore.** Sincere, NatGeo-style Blender documentaries about fictional species: vertical 1080×1920 at 24 fps, an older British narrator, played straight.
  - Three working stacks:
    - **The Blue Raspberry** (Blender 4.0 EEVEE, 3D sets): `wildlore-blender-kit`, `wildlore-narrator`, `wildlore-episode-pipeline` and `wildlore-title`.
    - **The Two Dragons** (bpy 5.3 Cycles creatures over painted 2D backdrops, fastest on a CPU): `dragons`, `wildlore-2d-comp`, `creature-sfx` and the complete `two-dragons-episode`.
    - **The Baby Griffin** (bpy 5.3 Cycles creatures in a full 3D set, rendered as plate + base + crops; about 7 h for 2½ min on 2 cores): `griffin`, `cliff-nest-set`, `crop-plate-renderer` and the complete `baby-griffin-episode`.
  - Narration reads at normal speed (GJ rejected a 1.34× read as too sped up). Check it with `shared/narration-check`.
  - Skill: `wildlore-episode`.
  - Every description that uses the kit's asset pack ends with the credit line from `wildlore-blender-kit/ASSET_LICENSES.md`, because the bee and the bark are CC BY 4.0.
- **`ball-sims/`: Marble Pop** (formerly Fun House 67). "Pick your colour" ball and marble simulation Shorts.
  - Two looks: `style-kit` (cairo, Poppins) and `neon-kit` (skia, DejaVu).
  - Complete video templates (times on a 2-core cloud session):

    | Template | Short | Run | Time |
    |---|---|---|---|
    | `ability-battle-template` | POWER BALLS | `python make_video.py` | ~1 min |
    | `sword-roulette` | Sword Roulette | `bash build.sh` | |
    | `ring-escape` | Ring Escape | `search.py` -> `sim.py` -> `build.py` | seed search ~10 min |
    | `xylophone-song-template` | marble xylophone (Twinkle, 40 marbles) | `python3 make_video.py twinkle` | ~20 min first, ~10 min per song |
    | `cloth-faces` | 1 Face vs 1,000,000 Faces Blanket | `HERO=duck ./make_video.sh` (`--bpy`) | ~2.5 h |
    | `glass-shatter` | 1 KG vs 1,000 KG ball smashing glass | `./make_video.sh` (`--bpy`) | ~2 h |
    | `marble-song-battle` | Naughty or Nice? marble song battle; Fire or Ice?: `EPISODE=fire-or-ice` | `./make_video.sh` (Blender 4.0) | ~1 h 50 min |
    | `marble-stairs-song` | 3D rainbow staircase (Twinkle, Jingle Bells, Mary Had a Little Lamb, Old MacDonald, Frère Jacques, Joy to the World, Silent Night) | `python3 make_video.py twinkle` | ~8.5 min first, ~5.5 min per song |
    | `marble-spiral-round` | 3D spiral round (Row Row Row Your Boat) | `python3 make_video.py row-row-row` | ~7 min first, ~3.5 min after |
    | `marble-twin-stairs` | 3D twin staircases (Ode to Joy; Canon in D as a real canon, back stairs one phrase behind); studio colour per song (`hue`) | `python3 make_video.py ode-to-joy` | ~6.5 min first, ~4 min after |
    | `marble-funnel-drain` | Last Marble Left WINS (480 chrome marbles drain into a hole; glossy 3D, zooms, loop); episode 2: `EPISODE=ep2`, all marbles in team colours: `EPISODE=ep2-teams`; episode 3 (purple/orange/pink/cyan teams): `EPISODE=ep3`; episode 4, eight teams of 60: `EPISODE=ep4` (`MORE_OUT_AT`); new races: `pick_race.py` | `python3 make_video.py` | ~19 min |
    | `marble-run-picture` | Wooden marble run that ends in a picture (130 marbles wind down carved blocks and push into a gold, white and red heart on a felt mat); new colours: `EPISODE`; a gift box coloured by region (red box, gold ribbon and bow): `EPISODE=present` | `python3 make_video.py` | ~22 min first, ~16 min after |
    | `marble-hide-seek` | Marble Hide and Seek (a googly-eyed seeker finds five of six hiders; the one at the tower wins); who hides where: `HIDE_AT` in an `EPISODE` | `python3 make_video.py` | ~8 min first, ~3 min after |
    | `marble-spin-dish` | Last One Spinning Wins (8 marbles in a wooden dish, pegs light up, the hole glows, slow-mo close-up of the last drop); new races: `sim.py --search`, then `SEED` | `python3 make_video.py` | ~4.5 min first, ~1.5 min after |
    | `marble-balance` | 30 Glass vs 10 Steel balance (glass shelf vs steel zigzag, the lead changes 7 times, the 10th steel ball tips it); new matchups: `EPISODE` + `schedule.py` | `python3 make_video.py` | ~30 min first, ~3.5 min after |
    | `marble-peg-board` | Which Bin Wins? (72 marbles bounce through 44 brass pegs into 7 bins, live counts, crown; real physics picks the winner); new races: `sim.py --search` | `python3 make_video.py` | ~25 min, measured while other renders shared the cores; half-size stills in under a minute |
    | `marble-hourglass` | Which Color Falls Last? (144 marbles in six colours pour through a wooden hourglass, counters tick down, colours go OUT, the last colour up top wins); new races: `sim.py --search`, then `SEED` | `python3 make_video.py` | ~36 min, measured while a Blender render shared the cores; half-size stills in under a minute |
  - YouTube copy: titles short and easy for young kids, built on suspense or what's unique; descriptions are a one-line premise, a "Pick your … in the comments" line with coloured circles, `Made with …` and a few hashtags; thumbnails have no text unless GJ asks (his best Shorts had none).
- **`kids-songs/`: Story Time with Kenji** (formerly Rabbit Rhymes, now for adults). Short stories with a sinister twist, in the style of Zack D. Films: vertical 1080×1920 at 30 fps, flat 2D drawings in skia-python, a calm American narrator with one caption per spoken line, and a slow organ melody underneath.
  - Start from `storytime-kit`, `storytime-narrator` and `storytime-music`.
  - Complete video templates: `the-locksmith` and `the-hero`. Copy one for a new episode and run `python build.py`: 5–6 min from scratch on a 2-core cloud session (about 2.5 min to speak the lines, then 2–3 min of picture).
  - **3D episodes** (low-poly, flat-shaded): `dead-internet-theory` is the complete template (a faceless hooded man in a fedora, an evidence-board room, a phone farm, a 3D chart, a night city). The character is `hooded-man`; the renderer is `shared/lowpoly-gl`, about 1 s a frame at 1080×1920 on 2 cores, where Blender 5.3's EEVEE and Cycles took 41–44 s on a simpler test scene. A 67 s episode renders in about 31 min. Same narrator, music engine and captions as the 2D episodes.
    - Two more complete templates: `area-51` (a desert airbase at dusk and night, a saucer hangar, a gate with a crowd; it ends with a beam-up) and `birds-arent-real` (a daytime street with crowds holding placards, pigeons, a car and a billboard; it ends with a robot pigeon on his hat). Their set pieces are in `lowpoly-sets`.
  - **Channel art in the ball-head look** (Dec 2, 2026): `kenji-channel-art`. Kenji, a ball-head in the hooded man's fedora holding a glowing storybook, is drawn over a Blender library at night.
    - It makes two profile pictures (Kenji, and a logo: his fedora on a storybook) and the banner.
    - `--title` puts any name on the banner. GJ is starting a new channel, so the name is open: "Fedora Fables" was suggested.
    - `python library.py` renders the plates once (~30 min on 2 cores); `python make_art.py` then takes ~10 s.
- **`stickman-stories/`: Sticks & Stories** (new channel, Nov 2026; GJ hasn't confirmed the name). Story Shorts in two looks, with made-up people and companies only (no real people, logos or brands):
  - **Stickman stories**, in the look of the reference Shorts "312 out of 312", "Dead on Paper" and "Ember": big round heads on stick legs in warm lamp-lit rooms, with Story Time's narrator and organ music.
    - Start from `stick-kit` and copy an episode: `couldnt-read` for the title-bar layout (the hook stays in a black bar on top, whole-sentence captions low), or `number-301` / `pico` for the hook-card layout (short phrase captions, a new shot every few lines).
    - `python build.py` takes 5.5–7 min from scratch on a 2-core cloud session (about 2 min of that speaks the lines); `LAYOUT` in story.py switches the layout.
  - **Ball-head format** ("an aesthetic to copy; different ideas, same format"): white ball heads, one-to-three-word captions, quick narration, no title card.
    - **Use `ballhead-toon`, GJ's cheese-and-pirates reference** (Dec 1, 2026; "this is the style I want you to use"): real 3D toon people (cream heads shading to light blue underneath, black bar brows and pupils, pill bodies, pants with pale cuffs, thick outlines) in warm painted 3D sets, Komika Axis captions one or two words at a time, third-person narration (`ballhead-toon/voice.py`: Kokoro's `am_eric` + `am_fenrir` blend at full precision, GJ's pick, ~205 wpm), a new camera set-up about every second. `ballhead-toon/STYLE.md` has the measurements.
      - Copy `castle-bees` (the practice video: bees vs knights, 74 s) and run `python build.py`: about 58 min on 2 cores (1.0–2.0 s a 1080×1920 frame; the narration takes about a minute of that).
      - Check a contact sheet of every shot at 270×480 first. The tall frame is narrow: two-shots need people ~0.9 m apart.
      - GJ's notes on the practice video (Dec 1): "almost perfect", but the voice was holding it back (now `voice.py`) and a hive clipped into the crate (now `crate(hollow=True)`).
      - **Then:** dramatic beats need their own pause and speed ("That's when he acts" was too quick), and pronunciations must be right ("that close" came out as the verb). Before any render:
        - read `out/pronunciation.txt`
        - run `shared/narration-check`
        - listen through `out/mix.wav` for pace
    - **The cut-out look, GJ's dragon-jar reference** (Dec 1, 2026; "There's a 2D people / stickmen and there's 3D stuff in the world"): the same kit, with drawn people (heavy outlines) standing in a soft-lit 3D world that has no outlines, and white Montserrat captions in the words' own case.
      - Copy `pearl-vase` (a king laughs off an inventor's earthquake vase, 72 s; its `look.py` switches the kit) and run `python build.py`: about 41 min on 2 cores (1.1 s a frame on average).
    - **GJ's voice notes on The Pearl Vase** (Dec 1): every comma needs a real pause, a question must rise, and an exclamation must sound like one. `voice.py`'s delivery controls (`PROSODY`, on by default) do all three. Check new questions and exclamations by pitch as well as by ear.
    - **The Blender-world look, GJ's railroad reference** (Dec 1, 2026, the third: "the background to be very high quality and there to be an outline for the characters, which should appear 2D… The background should be 3D in blender while the stick figures contrast by being distinctly 2D"): the cut-out look's outlined 2D people drawn over Cycles plates (bpy 5.3) of sets built from code.
      - Copy `thump-road` (a young engineer's gapped highway against a seamless rival road, 72 s), run `./setup.sh stickman-stories --bpy`, then `python build.py`. The 29 plates and 6 moving layers take about 2 h on 2 cores and are rendered once; the picture over them takes about 16 min.
      - Draft new cameras first (`PLATE_SCALE=0.3 PLATE_SAMPLES=8`, 10–20 s a plate) and look at composited frames before the full plates.
      - **GJ's voice notes for it** (Dec 1): sarcasm must never sound like a real question (keep the "?" in the caption, say it with a period), statements end lower, and nothing may sound like moaning. `voice.py` now ends every statement on a fall and keeps the voice out of creak.
    - The earlier attempts: `ballhead-3d` + `lemon-king-3d` (Nov 30, flat cut-out people in 3D sets) and `ballhead-kit` + `lemon-king` (2D, fast: 2.5 min for 35 s, fine for quick drafts).
    - **YouTube copy**, the way the reference channel (Ricks Clips) does it, from GJ's screenshots (Dec 2):
      - **Titles:** one curious line about the key object: "Why Perfect Railroads Don't Work", "The Ancient Jar That Warned an Empire", "How One Cart Stopped an Entire Army". Ours: "Why Perfect Highways Don't Work", "The Pearl Vase That Warned a Kingdom", "How Old Beehives Stopped an Entire Army".
      - **Description:** the title again, nothing else.
      - **Thumbnail:** a frame of the video with its caption word on it, showing the main characters and the key prop. In story.py, `THUMB_T` picks the frame, `THUMB_CAPTION = True` keeps the caption and `YOUTUBE` holds the title and description; `python build.py --thumb` writes `out/thumb.png`.
  - `channel-art`: the profile picture and banner (`--name` redraws them).
- **`shared/`**: tools for any channel. `narration-check` checks a voice-over against its script and lists phrase timings for cutting. `lowpoly-gl` renders flat-shaded low-poly 3D scenes on a CPU in about 1 s a 1080×1920 frame.

## Prop index
Generated by `python update_index.py` from each README; don't edit this list by hand.
<!-- index:start -->
### animal-docs/ (14)
- `baby-griffin-episode`: The complete code behind the Wildlore baby griffin Short ("Meet the Griffins: A Baby Griffin's First Flight", Nov 2026; 2:26.96, 1080×1920, 24 fps), from narration to the upload file.
- `blue-raspberry`: Two close-up stills of the Wildlore blue raspberry (Rubus cyanocarpus), built on ../wildlore-blender-kit
- `cliff-nest-set`: A mountain-cliff nest set for Blender 5.3 (bpy, Cycles): a rocky ledge on a sheer cliff, a lined stick nest with broken eggshells, and a cloud sea and jagged peaks under a physical sky.
- `creature-sfx`: Synthesized creature, fire and weather sound effects for Wildlore, made from noise, oscillators and filters with numpy and scipy (no samples, so no licences to track).
- `crop-plate-renderer`: A way to render Cycles shots on a 2-core cloud CPU fast enough for a 2½-minute Short.
- `dragons`: Two procedural, rigged dragons for Blender's Python module (bpy 5.3, Cycles), built for the Wildlore episode "The Two Dragons"
- `griffin`: A procedural griffin for Blender 5.3 (bpy as a Python module, Cycles on the CPU) at three ages: a downy chick, a juvenile and an adult.
- `robin`: A procedural European robin for Blender 4.0 (EEVEE Legacy), about 8 cm tall
- `two-dragons-episode`: The complete code behind the Wildlore Short "The Two Dragons" (Nov 2026; 2:53, 4,153 frames, 1080×1920, 24 fps).
- `wildlore-2d-comp`: The numpy and OpenCV compositor behind every frame of the Wildlore episode "The Two Dragons".
- `wildlore-blender-kit`: The Blender toolkit behind every shot of the Wildlore episode "The Blue Raspberry".
- `wildlore-episode-pipeline`: Everything after the shot renders for a Wildlore episode, as used for "The Blue Raspberry"
- `wildlore-narrator`: The Wildlore documentary voice: an older British male narrator, unhurried and warm, made offline with Kokoro v1.0 (ONNX).
- `wildlore-title`: The Wildlore Shorts thumbnail title, drawn over any 1080×1920 still.

### ball-sims/ (48)
- `ability-battle-template`: POWER BALLS game template
- `ability-fighters`: POWER BALLS fighters and ability visuals
- `ability-sfx`: POWER BALLS sound set (synthesized)
- `arena-board`: The game board for the ball-sim Shorts.
- `battle-audio`: The channel's one sound kit, synthesized with numpy and scipy.
- `battle-fx`: The fight juice
- `battle-overlays`: intro, knockout, final blow and winner overlays
- `battle-screen-layout`: 1080x1920 battle screen (board)
- `cloth-faces`: Blender cloth Shorts in the "1 Face vs 1,000,000 Faces Blanket" format.
- `color-chips`: The scoreboard row under the title: six chips, 156×66 px each, starting at x=42 with 168 px spacing, at y=285.
- `crown-icon`: The gold crown of the Marble Pop Shorts: three points, a vertical gold gradient, a dark-gold outline, a band, red-blue-red jewels and an optional soft glow.
- `edm-battle-bed`: 128 BPM battle music bed, tape stop and victory fanfare
- `escape-rings`: The Ring Escape board: 10 concentric neon rings, each with a rotating gap.
- `fighter-cards`: POWER BALLS scoreboard
- `glass-shatter`: Steel ball vs glass Shorts in the "1 KG vs 1,000 KG" format.
- `glockenspiel-sounds`: The whole soundtrack of the marble xylophone Shorts, synthesized from scratch with no samples.
- `glossy-ball`: The ball character: a glossy sphere with a white rim, a soft drop shadow and a specular highlight.
- `impact-fx`: particles, rings, damage numbers, shake and flash
- `marble-balance`: One command for a "30 GLASS vs 10 STEEL — WHICH SIDE WINS?" balance Short: red glass marbles roll in along a shelf on the left, steel balls come down a wooden zigzag on the right, both drop …
- `marble-counter`: The pop-in round counter from the 40 marbles video: "×1", "×2", "×3", "×4", then a rainbow "×40!" in the top-left corner.
- `marble-drop-sim`: Rigid-body physics for marbles dropped onto xylophone-ramp.
- `marble-funnel-drain`: The complete code behind the Marble Pop Short "Last Marble Left WINS 🕳️ Pick Your Color" (Nov 2026; 30.8 s, 924 frames, 1080×1920, 30 fps), a glossy 3D marble drain rendered on the CPU with …
- `marble-hide-seek`: One command for a 3D marble hide-and-seek Short: six marbles race off to hide around a wooden playground on a green felt mat while a white seeker with big googly eyes counts down against a …
- `marble-hourglass`: One command for a "Which color falls last?" Short: 144 glossy marbles in six colours fill the top half of a tall wooden hourglass in rainbow patches, a red pin slides out of the neck after …
- `marble-peg-board`: One command for a peg-board challenge Short where viewers pick the bin that gets the most marbles: 72 glossy marbles drop one by one from a hopper at the top of an upright maple board …
- `marble-plate-compositor`: A fast renderer for glossy and metal marbles on a Blender set.
- `marble-raytrace-kit`: The rendering and sound engine of the 3D marble music Shorts: C path tracers render the set once, and numpy paints the marbles onto it frame by frame, with no Blender and no GPU.
- `marble-run-picture`: One command for a wooden marble run Short that ends in a picture: 130 glossy marbles roll off a rail, wind down a staircase of carved wooden blocks (U-turns, a wave piece, a meander and …
- `marble-song-battle`: Blender marble-music Shorts in the "X or Y?" song-battle format (modeled on the viral "Backrooms or Dreamcore?" marble videos).
- `marble-spin-dish`: One command for a "Last One Spinning Wins" Short: eight marbles spin around a turned wooden dish, bounce off the rim, three walnut pegs and each other, slow down and spiral in, and drop …
- `marble-spiral-round`: One command for a spiral marble music Short: marbles roll down a rainbow helix around a pole, and each colored segment plays its own note as a marble rolls onto it.
- `marble-stairs-song`: One command for a rainbow-staircase marble music Short, in the "Satisfying 3D Sims" format.
- `marble-twin-stairs`: One command for a twin-staircase marble music Short: two rainbow staircases of 16 tiles side by side.
- `neon-fx`: The particle and camera effects of the navy-and-neon look, drawn with skia-python
- `neon-hud`: The on-screen overlay of the navy-and-neon look, drawn with skia-python
- `neon-kit`: The shared look of the navy-and-neon Marble Pop Shorts (Crown Clash, Ring Escape).
- `neon-marble`: The glossy marble of the navy-and-neon look, drawn with skia-python.
- `question-thumbnail`: A 1080×1920 Shorts thumbnail template with a big two-line question over a game scene.
- `ring-escape`: The complete code behind the Ring Escape Short (Marble Pop, Nov 2026, posted as "First Marble OUT Wins 👑 Pick Your Color"; 26.07 s, 782 frames, 1080×1920, 30 fps).
- `roulette-spinner`: The "one random ball gets it" intro.
- `style-kit`: The shared look of the Marble Pop (formerly Fun House 67) ball-sim Shorts.
- `subscribe-cta`: The end-screen call to action, with every time counted from the moment it appears
- `sword-roulette`: The complete code behind the Sword Roulette Short (Marble Pop, Nov 2026; 39.67 s, 1080×1920, 30 fps).
- `sword`: The sword that orbits a ball, in two variants
- `thumbnail-title`: Turns a rendered frame into a 1080×1920 Shorts thumbnail with title text, in one of two looks
- `winner-card`: The winner reveal
- `xylophone-ramp`: The 3D set from the marble xylophone Shorts: a 22-bar aluminum glockenspiel ramp on red felt and wooden rails, a black stand, a coiled seagrass basket that catches the marbles, a gray …
- `xylophone-song-template`: One command for a whole marble-xylophone Short.

### kids-songs/ (11)
- `area-51`: The complete code behind "Area 51 Was Real… The Aliens Weren't" (Story Time with Kenji, Nov 2026; 65.99 s, 1,979 frames, 1080×1920, 30 fps).
- `birds-arent-real`: The complete code behind "Birds Aren't Real… Supposedly" (Story Time with Kenji, Nov 2026; 55.5 s, 1,665 frames, 1080×1920, 30 fps).
- `dead-internet-theory`: The complete code behind "The Internet Died in 2016… and Nobody Noticed" (Story Time with Kenji, Nov 2026; 67.38 s, 2,021 frames, 1080×1920, 30 fps).
- `hooded-man`: The low-poly hooded man from The Dead Internet Theory: a faceless faceted mannequin head, a grey fedora with a dark band, a black hoodie with the hood down around his neck and two …
- `kenji-channel-art`: The Story Time with Kenji profile pictures and banner in the look of the channel's ball-head Shorts (Dec 2026): Kenji, the channel's storyteller, drawn flat with heavy outlines by …
- `lowpoly-sets`: Reusable low-poly set pieces for the 3D Story Time with Kenji episodes, built with numpy and ../../shared/lowpoly-gl/meshkit.py and rendered with ../../shared/lowpoly-gl.
- `storytime-kit`: The flat 2D look of the Story Time with Kenji Shorts, drawn with skia-python at 1080×1920 and 30 fps.
- `storytime-music`: The Story Time with Kenji soundtrack, synthesized with numpy and scipy from no samples.
- `storytime-narrator`: The Story Time with Kenji voice: a calm American male narrator made offline with Kokoro v1.0 (int8 ONNX), using the voice am_michael at speed 1.0.
- `the-hero`: The complete code behind The Hero (Story Time with Kenji, Nov 2026; 81.93 s, 2458 frames, 1080×1920, 30 fps).
- `the-locksmith`: The complete code behind The Locksmith (Story Time with Kenji, Nov 2026; 77.73 s, 2332 frames, 1080×1920, 30 fps).

### shared/ (2)
- `lowpoly-gl`: A small OpenGL 3.3 renderer for flat-shaded low-poly 3D scenes that runs headless on a CPU (moderngl over EGL, on Mesa's llvmpipe), at about 1 s a frame for 1080×1920 including the post …
- `narration-check`: Checks a narration track against its script with offline speech recognition, and finds where every phrase falls so you can cut picture to the words.

### stickman-stories/ (13)
- `ballhead-3d`: The ball-head Shorts the references' way: flat-drawn ball-head people (ink faces and outlines, painted shading) standing in lit 3D sets as cut-outs, with depth of field, a moving camera and …
- `ballhead-kit`: The 3D-looking ball-head people, props, sets, word captions, music and renderer of the ball-head Shorts, drawn with skia-python at 1080×1920 and 30 fps, with no Blender and no GPU.
- `ballhead-toon`: The ball-head Shorts in the look of GJ's cheese-and-pirates reference (Dec 1, 2026), which he called "the style I want you to use".
- `castle-bees`: The complete code behind Castle Bees (Dec 1 2026; 73.6 s, 2,208 frames, 1080×1920, 30 fps).
- `channel-art`: The Sticks & Stories profile picture (800×800) and banner (2560×1440), drawn with skia-python in the channel's look (../stick-kit): stick-legged people with big round heads under warm lamp …
- `couldnt-read`: The complete code behind Couldn't Read (Sticks & Stories, Nov 2026; 85.32 s, 2559 frames, 1080×1920, 30 fps), told in the title-bar layout of the "312" reference Short.
- `lemon-king-3d`: The complete code behind The Lemon King in the 3D ball-head look (Nov 2026; 34.96 s, 1046 frames, 1080×1920, 30 fps), made with ../ballhead-3d: flat-drawn people standing in 3D sets as …
- `lemon-king`: The complete code behind The Lemon King (ball-head format demo, Nov 2026; 34.96 s, 1046 frames, 1080×1920, 30 fps), told in the second person like the reference Shorts.
- `number-301`: The complete code behind Number 301 (Sticks & Stories, Nov 2026; 81.64 s, 2449 frames, 1080×1920, 30 fps), told in the hook-card layout of the "Dead on Paper" and "Ember" reference Shorts.
- `pearl-vase`: The complete code behind The Pearl Vase (Dec 1 2026; version 2: 72.1 s, 2,161 frames, 1080×1920, 30 fps).
- `pico`: The complete code behind Pico (Sticks & Stories, Nov 2026; 84.75 s, 2542 frames, 1080×1920, 30 fps), in the hook-card layout.
- `stick-kit`: The stick-legged people, animals, lighting and set pieces of the Sticks & Stories story Shorts, drawn with skia-python at 1080×1920 and 30 fps on top of ../../kids-songs/storytime-kit.
- `thump-road`: The complete code behind The Thump-Thump Road (Dec 2 2026; 72.3 s, 2,169 frames, 1080×1920, 30 fps).
<!-- index:end -->

## Rules for props
- **Layout:** `<channel>/<prop-name>/`, lowercase with dashes. Each prop folder holds:
  - runnable code with a settings block at the top, holding the shipped values
  - `style.json`
  - `README.md`
  - `preview.png`
  - `assets/`, only if needed
- **README sections:** a summary, the preview image, `**Used in:**` (with what was verified), `## Files`, `## Reuse`, `## Gotchas`, `## What it can't do`, `## Dependencies (tested)`.
- **Never commit:**
  - finished videos
  - font files: ship a `get_fonts.py`
  - model weights: ship a downloader
  - photos of real people
  - files over 25 MB
  - third-party assets of unclear licence: document them and their sources in the README instead
  - third-party assets of clear licence: ship a downloader that pins a commit and checks SHA-256 (see `animal-docs/wildlore-blender-kit/get_assets.py`)
- **Paths and outputs:** paths are relative to the script (`HERE = os.path.dirname(os.path.abspath(__file__))`) with env overrides. Outputs go to `out/` or `build/`, which are gitignored.
- **Testing:** test every script from a fresh clone before pushing, and only claim what was actually verified.

## Git (Claude sessions)
1. Attach the repo with `add_repo`: push access to contribute, read access to use. Clone it with `git clone --depth 1`.
2. Branch as `add-<topic>`, commit, then push with `git -c push.negotiate=true push -u origin add-<topic>`.
3. Open the PR with REST, because `gh pr create` fails here (GraphQL is blocked):
   ```bash
   gh api repos/BChen000/props/pulls -f title='...' -f head='add-<topic>' -f base='main' -F body=@body.md
   ```
4. GJ merges. Merge yourself only when asked: `gh api -X PUT repos/BChen000/props/pulls/<n>/merge`.

## Skills in this repo
`.claude/skills/` holds skills that load once a session attaches this repo:
- `wildlore-episode`: the full Wildlore workflow, from script and voice to shots, sound, review, thumbnail, title and description.
- `add-props-to-repo`: packaging reusable props from a finished video and opening a PR.

## Speed notes
- **Rendering is the bottleneck** in cloud sessions, which have 2 CPU cores and no GPU. Blender EEVEE runs about 10–25 s a frame for a forest shot. To save time:
  - draft at half size (`RES=540x960`)
  - look at stills of the busiest frames before a full render
  - queue shots and render them one at a time
- **Long renders:** run them in the background and poll them in the same turn; background jobs stop a few minutes after a turn ends. Most Blender props skip finished frames, so a stopped render resumes. Tell GJ the expected time before starting.
- **Low-poly 3D without Blender's renderers:** model with bpy (or numpy), render with `shared/lowpoly-gl` (moderngl over EGL). On a 2-core session it's about 0.5 s of render and 0.4 s of post per 1080×1920 frame.
- **Use a GPU when there is one:** if GJ's Mac is linked to the chat (Claude desktop app, + -> Add folder) or he runs Claude Code on it, render there; it's far faster than the cloud CPU.
- **Two Dragons stack:** `./setup.sh animal-docs --bpy` adds Blender 5.3 as a Python module. Animated dragon frames take 5–13 s each, and painted-backdrop compositing 0.2–1.7 s a frame.
- **Wildlore assets:** `./setup.sh animal-docs` downloads the HDRIs, textures and bee model into `/home/claude/assets` in a few seconds. That's 56 MB, fetched from their original GitHub repos and pinned and hash-checked by `animal-docs/wildlore-blender-kit/get_assets.py`. No asset pack from GJ is needed.
