# marble-stair-designs (game template)

One command for a staircase marble music Short in a new staircase design (a spiral, a zigzag, a wide or a thin staircase), where marbles hop down the steps one beat apart, every hit plays the next note of the song, each round brings more marbles, and the first marble of every round paints a new gradient down the stairs. There are no words on screen. Built on `../marble-raytrace-kit` (its mesh path tracer, compositor and bells).

![preview](preview.png)

**Used in:** made for Marble Pop on Dec 5 2026, when GJ asked for new staircase designs that change the tile shape and thickness, the spirality, the camera angle, the song, the number of marbles and the gradient (not starting from red), and then for "the gradient change as the video progresses". His notes on the first drafts shaped them: floating thin hexagons and a Christmas-tree spiral of pie slices "didn't read as stairs", so both designs stand every tile on a dark pillar like the hit staircase, with tiles that glow all the time.
- `christmas-tree`: *O Christmas Tree* on the **spiral staircase**. 24 chunky wedge steps (0.85 thick, the old tiles were 0.7) on wedge pillars wind 276° round a circle, from the back right, round the back and the left, down to the front; marbles drop out of a tube onto the top step and leap from the bottom step into a glass dish in the middle. Rounds of 1, 4 and 13 marbles (18). Gradients: sunset, then aurora, then a rainbow that starts at gold. Deep teal studio, camera 33° up from the front.
- `pop-goes-the-weasel`: *Pop Goes the Weasel* on the **zigzag staircase**. 24 hexagon tiles on hexagon columns in four rows of six that switch back and forth, each row one lane nearer the camera; a chute feeds the back row from the left and a clear glass trough at the front catches the marbles, filling from its right end. Rounds of 1, 4 and 16 marbles (21). Every tile flashes and a cork "pop" sounds on each "POP!". Gradients: ice, then candy, then neon. Dark plum studio, camera 25° up.

Two more designs were added on Dec 6 2026, when GJ asked for staircase videos that "change something up", such as a "wide marble staircase" or a "really thin marble staircase":
- `saints`: *When the Saints Go Marching In* on the **wide staircase**. 12 long steps, each 14.8 wide, on dark risers like a grand staircase, fed by a wide ramp and ending in a wide tray. Marbles that enter on the same beat ride side by side in a row (the design's `LAT` and `LAT_STEP`), so a row lands on one step together and plays the melody note with its chord (the lowest row plays the melody, bass and chord tones). One marble, then rows of 3 every 4 beats, then rows of 5 every 3 beats (43 marbles); every marble in a row shares a colour. Gradients: royal (gold to violet), mint, rainbow. Deep navy studio, camera 30° up from the front right. One beat is a quarter note at 132 bpm, 63 beats.
- `morning-mood`: *Morning Mood* (Grieg) on the **thin staircase**. 24 slats a quarter as thick as the old tiles and barely wider than a marble (2.6 across), each floating on one needle-thin rod, in one long straight line from high up down to a glass jar. Rounds of 1, 3 and 7 marbles; gradients night, dawn and sunrise, so the stairs brighten with the tune. Soft rose studio, camera 16° up looking down the line. One beat is an eighth note at 176 bpm, 96 beats.
- Since rows put several marbles on one tile on the same beat, a tile now flashes once per beat however many marbles hit it (the other designs never had two on one tile, so they render as before).
- Verified on a 2-core cloud session: cameras and studio colours were tried with `preview_set.py`, half-size drafts of both songs (`BUILD_DIR=build/draft MARBLE_RES=540x960 STATIC_SAMPLES=9,16`, under a minute each) were looked at across every round (the first wide draft showed rows washing out under five stacked tile flashes, hence the one-flash rule; the first thin camera cut the jar off), and `python3 check_song.py saints morning-mood` passes. Full builds in this folder:
  - `saints`: about 20 min (two traces of about 2.5 min each, then the frames). 32.30 s, 969 frames, 43 marbles, −13.0 LUFS; the automatic thumbnail is frame 696, rows of five on the stairs. It ran with `SPLIT=even`, which was the wrong choice here: the crowded last round all fell to one worker, which took 14 min while the other finished in under 5. Use the default balanced split for the wide staircase.
  - `morning-mood`: its two traces ran alongside another render (about 8 min), then 6 min 50 s of frames with `SPLIT=even`. 35.47 s, 1,064 frames, 11 marbles, −13.0 LUFS; the automatic thumbnail is frame 819.
  - Eight frames from each mp4 were looked at: the rows march down in their colours and fill the tray, and the thin stairs brighten round by round from night to sunrise, with the jar filling. No frame has any words.

Five more designs were added on Dec 10 2026, when GJ asked for five staircase Shorts with entirely new staircases ("change some variables like some of the recent vids") so the channel doesn't read as repeated content. Each changes the tile shape, the path, the camera, the studio colour, the gradients, the marble rounds and the song, and none of the songs had been used on the channel before. The four new path designs use `designs/pathbase.py`; the new outlines (rounded rectangles, pills, hearts, piano keys) are in `designs/shapes.py`.
- `greensleeves`: *Greensleeves* on the **piano helix** (`helix_piano`). 32 piano keys, alternately ivory and ebony, stick out of a black lacquer pole and wind down it twice, with no pillars; the tower stands tall in the frame from a low camera, into a jar at its foot. One marble, then 12 (13 marbles); gradients: piano keys, then ruby to violet. Wine studio. One beat is an eighth note at 180 bpm, 97 beats.
- `jolly-old-st-nicholas`: *Jolly Old Saint Nicholas* on the **heart sweep** (`heart_sweep`). 14 heart tiles on heart-shaped columns sweep in a wide U that comes right up to the camera and away again. Rounds of 1, 3 and 9 (13 marbles); peppermint (red and white), mint and pink, then gold. Deep Christmas red studio, camera 34° up, straight on. One beat is a quarter note at 116 bpm, 64 beats.
- `eine-kleine`: *Eine kleine Nachtmusik* on the **plank wave** (`pill_wave`). 16 pill-shaped planks, each on one thin rod, roll over one and a half waves as they step down toward the camera, so the marbles hop up over a crest and down again. Rounds of 1, 2, 4 and 10 (17 marbles); ocean, lime to teal, neon, ocean. Soft coral studio. One beat is an eighth note at 216 bpm, 117 beats.
- `entertainer`: *The Entertainer* on the **wooden terraces** (`wood_terraces`). 16 chunky rounded wooden blocks step down from right to left in four terraces of four (small steps, then a big drop), each terrace one step nearer the camera. Rounds of 1, 2, 3, 4 and 5 (15 marbles); wood, toy-box colours, rainbow, wood, toy box. Bright sky-blue studio. Its sixteenths are played one per beat at 208 bpm, 114 beats.
- `spring`: *Spring* (Vivaldi) on the **octagon S** (`octagon_s`). 22 octagons on octagon columns come down an S curve from far back right up to the camera, so the marbles grow as they hop toward you, into a jar in front. Rounds of 1, 4 and 19 (24 marbles); galaxy, ice, gold. Deep violet studio, camera 36° up, straight on. One beat is an eighth note at 196 bpm, 114 beats.
- Verified on a 2-core cloud session: cameras and studio colours were tried with `preview_set.py`, half-size drafts (`BUILD_DIR=build/draft MARBLE_RES=540x960 STATIC_SAMPLES=9,16 ... --stills`) of all five were looked at, and full builds ran one after another in this folder: `greensleeves` 12.7 min (35.00 s), `jolly-old-st-nicholas` 9.2 min (37.27 s), `eine-kleine` 10.2 min (34.73 s), `entertainer` 8.2 min (35.20 s), `spring` 14.7 min (37.37 s, run while other work shared the cores). Four frames from each mp4 were looked at; no frame has any words.

One more design was added on Dec 12 2026, from a screen recording GJ sent of a viral marble Short ("create us a new marble pop short style in this format. It should be at this specific angle and looks very similar"):
- `ding-dong-merrily`: *Ding Dong! Merrily on High* on the **pillar spiral** (`pillar_spiral`). 15 square pillars with rainbow caps (red to magenta, the reference's own cap colours) wind 1.2 turns inward and down around a dark square tray, from a tall red pillar at the back right (cap top 42.1) to a short magenta one beside the tray (7.5). The camera looks steeply down (66.6°) through a wide lens (62° high), so the tall pillars lean out toward the edges. Marbles fall onto the red cap out of the top of the frame, hop cap to cap and drop into the tray. Rounds of 1, 2, 3, 5 and 8 like the reference (19 marbles), one rainbow for every round, soft lavender studio with long, soft shadows to the left and a floor that lightens toward the bottom right. One beat is an eighth note at 190 bpm, 128 beats: the verse twice, then the Gloria.
  - **How it was matched:** the 15 cap centres, 14 pillar bases and the tray corners were measured on a frame of the recording, and a least-squares fit (camera azimuth, elevation, distance and field of view; spiral angle, step, radii and heights; tray size and place) put them within 3.4 px RMS at 1080×1920; the result was turned into the kit's units from the marbles' size in the tray (radius 1). In the finished render every cap is within 3 px of the reference and within 7 % of its area.
  - **Look:** the design brings its own key light (`LIGHT_FROM`, `LIGHT_ANG`, `SUN_SCALE`, `SKY_SCALE`, through its own `light_dir()` and `write_scene()`) and a `vignette()` with a diagonal floor ramp (`FLOOR_RAMP`); `CAP_SAT` saturates the caps and `BASE_GLOW` is low (0.18) so they read as flat colour like the reference's.
  - **Not copied from the reference:** its "1 MARBLE"… round titles and its watermark (Marble Pop has no words on screen), and its marbles popping into view beside the red pillar (ours fall in from above the frame).
  - Verified on a 2-core cloud session: six `preview_set.py` previews tuned the studio and light against the reference frame side by side; half-size draft stills (about 23 s) checked the entry drop, the hops, the drop into the tray and every round; `python3 check_song.py ding-dong-merrily` passes (128 beats). Full build, `python3 make_video.py ding-dong-merrily` with nothing cached: about 9 min (two traces of about 2 min each, then 3.6 min of frames). 42.97 s, 1,289 frames, 1080×1920 at 30 fps, 19 marbles, −13.0 LUFS; the automatic thumbnail is frame 1062 (the 8-marble round). Eight frames of the mp4 were looked at; no frame has any words.

Two more designs were added on Dec 13 2026, both with wood in place of the dark parts (every pillar, chute, post and jar disc pathbase draws dark is wood, through a swapped `look.DARK_LIN` in the design's `build_mesh`):
- `angels-we-have-heard`: *Angels We Have Heard on High* on the **facing staircases** (`facing_stairs`), from a viral Short GJ sent ("Two Marble Staircases Face Each Other"): five tall wooden pillars step down to the right at the back, the marble leaps forward onto five short ones in front, which step back down to the left into a glass dish on a wooden disc. Red and green caps, a wooden chute on two thin poles, navy studio. GJ's rule is to always change some variable from the thing you copy, so it has five pillars a row instead of the reference's four, caps that alternate red and green, and a new song. Rounds of 1, 2, 3, 5 and 10, 150 bpm, 80 beats, 35.2 s.
- `amazing-grace`: *Amazing Grace* on the **wooden rainbow staircase** (`wood_rainbow`): the classic rainbow staircase made of wood. 10 chunky rounded steps stained in the rainbow (less glossy than the plastic tiles: `STEP_GLOSS`, `STEP_ROUGH`) on maple pillars, a maple chute, and a glass jar on a maple disc. Warm cream studio, seen from the classic angle (55° round, 24° up). Rounds of 1, 2 and 8, 116 bpm, 49 beats, 29.5 s.
- Verified on a 2-core cloud session: `preview_set.py` for both sets (the facing stairs side by side with the reference), half-size draft stills of the entry, the leap between the rows, the dish and the last round (the first dish was too small and marbles spilled onto the floor, so it's now `JAR_R` 5.0), `python3 check_song.py angels-we-have-heard amazing-grace` passes, and both full builds measure −13.0 LUFS.


Verified on a 2-core cloud session (Dec 5 2026), from this folder:
- `python3 check_song.py christmas-tree pop-goes-the-weasel`: every one of the 96 beats of each song plays the written melody note, bass and chord tones.
- Half-size drafts (`BUILD_DIR=build/draft MARBLE_RES=540x960 STATIC_SAMPLES=9,16`, 37 s and 32 s each): stills across every round were looked at, showing each round's first marble repainting the stairs tile by tile, the POP flashes, the dish and the trough filling.
- Full builds, `python3 make_video.py <song>` in this folder with nothing cached:
  - `christmas-tree`: 15.0 min (two traces of 3.7 min each, a few seconds of timeline, lighting table and music, then 7.4 min of frames). 38.53 s, 1,156 frames, 1080×1920 at 30 fps, −13.0 LUFS with a −1.8 dBFS peak. The automatic thumbnail is frame 890, with all 13 marbles of the last round on the stairs.
  - `pop-goes-the-weasel`: 12.2 min (traces of 3.0 min each, then 6.0 min of frames). 29.73 s, 892 frames, −13.0 LUFS with a −1.2 dBFS peak. The automatic thumbnail is frame 670.
  - Eight frames from each mp4 were looked at: each round's white first marble repaints the stairs as it goes, the POP flashes run down the zigzag, the dish and the trough fill up, and no frame has any words.
- With the traces cached, `--thumb-only` took 10 s, and `preview_set.py zigzag --palettes ice,neon --look=0,0.25,0.3` at `MARBLE_RES=360x640` took 13 s. `../../shared/glb-export/export_models.py spiral-staircase zigzag-staircase` wrote both models.

## Files
| file | what |
|---|---|
| `make_video.py` | the whole pipeline: two static path traces (tiles white, tiles black) → choreography and catcher physics → marble lighting table → music → frames (2 workers) → mp4 at −13 LUFS → thumbnail |
| `songs.py` | the songs (one note per beat, chords, rounds, the beats that flash), each tied to a design |
| `designs/spiral_ring.py`, `designs/zigzag.py`, `designs/wide.py`, `designs/thin.py` | the first four designs: geometry, gradients (`PALETTES`, `ROUND_PALETTES`), feeder, catcher, camera, studio colour (`LOOK`), constant glow (`BASE_GLOW`); `wide.py` adds `LAT` and `LAT_STEP` for rows |
| `designs/pathbase.py`, `designs/shapes.py` | the shared body of the path designs (a design sets `T`, `tile_pos(k)`, `tile_shape(k, inset)` and its look, and calls `install(globals())`); tile outlines: rounded rectangles, pills, hearts, piano keys |
| `designs/star_stairs.py` … `designs/octagon_s.py` | the path designs of Dec 6 and Dec 10 (`helix_piano`, `heart_sweep`, `pill_wave`, `wood_terraces`, `octagon_s`) |
| `designs/pillar_spiral.py` | the pillar spiral (Dec 12): square pillars on a fitted spiral, a box tray catcher (`CATCHER` kind `box`), an entry drop from above the frame, and its own key light and floor ramp |
| `designs/__init__.py` | reads a design's `LOOK` before import, and the gradient helper |
| `choreo.py` | any tile path: exact hops (a parabola per beat between landing points), the feeder, rows of marbles side by side (`lateral()`, for designs with `LAT`), and the catcher sim (a ring or a box, with an optional tilt) at 1/1200 s |
| `palette.py` | tiles that change colour: rebuilds the tile pixels each frame from the white and black passes, so each round's gradient can be painted on by its first marble |
| `music.py` | hits → melody, bass, chord tones and sparkles (at most 8 voices), catcher clacks, the "pop", finale chord |
| `meshkit.py` | the meshes: beveled prisms (wedges, hexagons, stars), cylinders, rings, boxes, for `meshtrace` |
| `check_song.py` | checks a soundtrack against `songs.py` beat by beat, without listening |
| `preview_set.py` | the empty set as the video will look, one picture per gradient, in about 30 s |
| `style.json` | every value of both designs and songs |
| `3d/spiral-staircase.glb`, `3d/zigzag-staircase.glb` | the sets as glTF models; rebuild with `python3 ../../shared/glb-export/export_models.py spiral-staircase zigzag-staircase` |

## Reuse
```bash
./setup.sh ball-sims                         # numpy, scipy, pillow, ffmpeg, gcc (the kit's tracers)
python3 make_video.py christmas-tree         # -> build/christmas-tree/Marble_Spiral_Staircase_O_Christmas_Tree.mp4 + thumbnail.png
python3 make_video.py pop-goes-the-weasel    # -> build/pop-goes-the-weasel/Marble_Zigzag_Stairs_Pop_Goes_the_Weasel.mp4
python3 check_song.py christmas-tree pop-goes-the-weasel
python3 preview_set.py spiral_ring           # -> build/previews/spiral_ring.png, one panel per round's gradient
CAM_EL=40 python3 preview_set.py zigzag --palettes ice,neon --look=0,0.25,0.3 --tag test
# a fast half-size draft of a whole song's stills (about 40 s)
BUILD_DIR=build/draft MARBLE_RES=540x960 STATIC_SAMPLES=9,16 python3 make_video.py christmas-tree --stills 300,760
python3 make_video.py christmas-tree --thumb-only --thumb-frame 870
```

**A new song** on an existing design: add it to `SONGS` in `songs.py` with `design`, `bpm` (one beat is an eighth note in both songs), `melody` and `chords` (one per beat), `offsets` (the beat each marble lands on the top step, per round), `bar` and `pickup` (for downbeats), and optionally `flash_beats`. The rounds play `sum(last offset + 24)` beats; `make_video.py` warns if the melody is shorter. Run `check_song.py`, then `--stills`.

**Rows of marbles**: give a design `LAT` (a unit vector across the stairs) and `LAT_STEP` (the spacing), and give a round's offsets the same beat several times (`[0, 0, 0, 4, 4, 4]` is two rows of three): marbles that enter on the same beat ride side by side, centred on the path, and share a colour.

**A new design**: copy a module in `designs/`, add its name to `NAMES`, and keep the interface: `T`, `land(k)` (the marble centre landing on tile k), `tile_top(k)`, `exit_land()`, `feeder(t_to_land)`, `hidden(c)`, `CATCHER` (`kind` `ring` or `box`), `build_mesh(tile_alb=None)` with tile k's material on object id `OID_TILE0 + k`, `spill`, `pan`, `PALETTES`, `ROUND_PALETTES`, `BASE_GLOW`, `LOOK` and the camera. Hops need no other code: `choreo.py` solves gravity from the beat and the design's `HOP_APEX`, and any drop between landing points works (the zigzag's turns drop further than its steps).

## Gotchas
- **Two static traces per look.** The tiles are traced white (albedo 0.75) and black, and `palette.py` rebuilds them each frame as specular + diffuse × colour / 0.75, so highlights stay white and gradients are exact. Both traces are cached by hash in `build/<song>/gw_*` and `gb_*`; each is about 3–4 min at full size.
- **Gradients change only when a round starts.** Tile k takes round r's gradient when round r's first marble lands on it (`XFADE` 0.22 s, starting `LEAD` 0.05 s before the landing). Between those moments the tile pixels aren't touched, so frames cost the same as with fixed colours.
- **Every round's first marble is white** (each palette's marble list starts with white), so the painter is easy to follow. Later marbles take their round's colours.
- **Constant glow** is the compositor's own hold (`hold_level` = `BASE_GLOW`, 0.16) on every tile for the whole video, so it changes colour with the tiles and lights nearby marbles; hits add their flashes on top.
- **The spiral's top step sits under the drop tube.** The tube's mouth is 4 units above the top step (`DROP_H`), high enough for a marble hopping off the step to clear it; a lower mouth makes marbles pass through its rim.
- **Pillars limit spirality.** Every step stands on a pillar to the floor, so a spiral can't pass over itself: the ring spans 276°, and the zigzag's rows step toward the camera instead of stacking.
- **The zigzag trough tips a hair to the right** (`slope` in `CATCHER`, 4 units/s² along x, not drawn), so marbles roll to its right end and fill it from there instead of piling up under the last tile.
- A design's `LOOK` must reach `look.set_hue()` before the design module is imported (it copies the studio colours): `designs.look_of()` reads it from the source, and `make_video.py` and `preview_set.py` do this for you.
- **`SPLIT=even` renders faster here**, except for the wide staircase, where the rows make the last round much heavier than the rest. The kit's balanced split weighs frames by the marbles on screen, but the constant glow and the repaint give every frame a large fixed cost: in the first spiral build one worker took 442 s and the other 246 s.
- Don't commit `build/`: the G-buffers are about 450 MB per trace.

- **Wide rows and the tray**: 43 marbles fill the wide tray about two layers deep; more rows need a bigger `TRAY_X`.
- **Path designs have no pillars for overhangs:** `helix_piano` sets `PILLAR = "none"` and adds its pole in `extra_mesh`; a design whose path passes over itself needs that too.
- **A palette with as many keys as tiles** colours each tile exactly (`helix_piano`'s ivory and ebony keys, `heart_sweep`'s peppermint).
- **The thin staircase's jar** is narrow (radius 3.1): its 11 marbles end in two layers. Many more would stack high and bounce out over the rim.

## What it can't do
- No camera move: each design has one fixed camera (the static set is traced once).
- Tiles change colour only between gradients; they can't move or press down.
- Marbles are glossy plastic, all the same size. Glass is a single clear sheet (no refraction).
- Chords are C, F, G, G7, Dm, Am and C7 (add more to `VOICING` in `songs.py`).
- No words on screen at all (Marble Pop's rule); there's no round-title option.

## Dependencies (tested)
- Python 3.13, numpy 2.5, scipy 1.18, Pillow 12.3
- gcc 13.3 with OpenMP (builds `../marble-raytrace-kit/meshtrace.c`)
- ffmpeg 6.1 with libx264 and the built-in AAC encoder
- `../marble-raytrace-kit` (tracers, compositor, bells, pipeline)
- Linux x86-64, 2 cores
