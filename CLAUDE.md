# BChen000/props

Reusable props for GJ's animated YouTube Shorts: the code, settings and styles behind past videos. New videos start from parts that already work and match each channel's look.
- Read this file first.
- Open a prop's README only for props you're going to use.
- Each README says what the prop made, how to run it, its gotchas and what it can't do.

## Working from this repo
1. **Find props:** pick the props for your channel from the index below.
2. **Set up once per session:** run `./setup.sh <channel>` (or `./setup.sh cartoon-shorts` for `shared/cartoon-shorts`, `./setup.sh stickman-stories` for Sticks & Stories, `./setup.sh 3d-models` for `shared/3d-models`, `./setup.sh marble-girl` for the marble girl). It installs the Python packages, downloads fonts, models and (for Wildlore) the asset pack, and checks Blender and ffmpeg. Use `--check` to only report.
   - Installs don't survive a long pause in a session, so rerun it after one.
3. **Build:** make the new video in its own work folder, importing props by path. If one video needs a prop changed, copy the prop there and keep the repo version general.
4. **Give back:** when the video is done, add any new reusable piece as a prop (skill: `add-props-to-repo`), then run `python update_index.py` and `python shrink_previews.py` (it needs pngquant), and open a PR.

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
  - Complete video templates (times on a 2-core cloud session). `NO_WORDS=1` takes every word off the screen in `marble-hide-seek`, `marble-run-picture`, `marble-spin-dish`, `marble-hourglass`, `marble-twin-stairs` and `face-marble-race`:

    | Template | Short | Run | Time |
    |---|---|---|---|
    | `ability-battle-template` | POWER BALLS | `python make_video.py` | ~1 min |
    | `sword-roulette` | Sword Roulette | `bash build.sh` | |
    | `ring-escape` | Ring Escape | `search.py` -> `sim.py` -> `build.py` | seed search ~10 min |
    | `xylophone-song-template` | marble xylophone (Twinkle, 40 marbles) | `python3 make_video.py twinkle` | ~20 min first, ~10 min per song |
    | `cloth-faces` | 1 Face vs 1,000,000 Faces Blanket | `HERO=duck ./make_video.sh` (`--bpy`) | ~2.5 h |
    | `glass-shatter` | 1 KG vs 1,000 KG ball smashing glass | `./make_video.sh` (`--bpy`) | ~2 h |
    | `butter-squishy` | 3D butter squishy cracking ASMR: a SALTED BUTTER stick squashed, pinched and pulled by invisible pads; its wax coat cracks into ~40 rigid pieces that break and drop beside it; sound from GJ's own crackle clips at an ASMR level (`HANDS=1` adds procedural hands, which lost the side-by-side) | `./make_video.sh` (`--bpy`) | ~1 h 45 min |
    | `marble-song-battle` | Naughty or Nice? marble song battle; Fire or Ice?: `EPISODE=fire-or-ice` | `./make_video.sh` (Blender 4.0) | ~1 h 50 min |
    | `marble-stairs-song` | 3D rainbow staircase (Twinkle, Jingle Bells, Mary Had a Little Lamb, Old MacDonald, Frère Jacques, Joy to the World, Silent Night, This Old Man in eighth-note beats; the long-form's arrangements: Deck the Halls, We Wish You a Merry Christmas and three `-longform` keys); a song can have its own camera (`cam`) and no words (`words=False`, or `NO_WORDS=1` for any song): Yankee Doodle head-on, from the tray end up the stairs, so the marbles hop toward you (`yankee-doodle`); 16:9 with `MARBLE_CAM=wide` | `python3 make_video.py twinkle` | ~8.5 min first, ~5.5 min per song |
    | `marble-spiral-round` | 3D spiral round (Row Row Row Your Boat) | `python3 make_video.py row-row-row` | ~7 min first, ~3.5 min after |
    | `marble-twin-stairs` | 3D twin staircases (Ode to Joy; Canon in D as a real canon, back stairs one phrase behind; London Bridge, Für Elise, Happy Birthday, Good King Wenceslas, Frère Jacques; Jingle Bells with a harmony line; Deck the Halls with no words and its own camera); studio colour per song (`hue`), camera (`cam`) and `words=False`; 16:9 with `MARBLE_CAM=wide` | `python3 make_video.py ode-to-joy` | ~6.5 min first, ~4 min after |
    | `marble-triple-stairs` | Three staircases side by side, each playing its own line: *Three Blind Mice* as a real round, the tune starting on the front staircase and coming in on the middle and back ones four bars apart, all ending together (no words) | `python3 make_video.py three-blind-mice` | ~5 min to trace the set (101 boxes), ~5 min of frames |
    | `marble-stair-designs` | New staircase designs, no words on screen, and each round's first marble paints a new gradient down the stairs: the spiral staircase (24 wedge steps on pillars curving into a glass dish; *O Christmas Tree*, rounds of 1, 4, 13; sunset → aurora → rainbow from gold) and the zigzag staircase (hexagon tiles on hexagon columns, rows switching back toward the camera; *Pop Goes the Weasel* with a flash on every POP, rounds of 1, 4, 16; ice → candy → neon); the wide staircase (12 long steps on risers like a grand staircase; marbles that enter on the same beat ride side by side in a row and play the melody with its chord; *When the Saints Go Marching In*, one marble, rows of 3, rows of 5: `saints`) and the thin staircase (24 slats barely wider than a marble, each on one needle-thin rod, down to a glass jar; *Morning Mood*, night → dawn → sunrise: `morning-mood`); a new design is one module in `designs/`, rows need only `LAT` and `LAT_STEP`; Dec 10 2026, five more on `designs/pathbase.py` with new outlines in `designs/shapes.py`, each with a song new to the channel: the piano helix (32 ivory and ebony keys winding twice down a black pole, *Greensleeves*: `greensleeves`), the heart sweep (14 hearts in a U that comes up to the camera, *Jolly Old Saint Nicholas*: `jolly-old-st-nicholas`), the plank wave (16 pill planks on rods over one and a half waves, *Eine kleine Nachtmusik*: `eine-kleine`), the wooden terraces (16 rounded wooden blocks in four terraces, right to left, *The Entertainer*: `entertainer`) and the octagon S (22 octagons curving toward the camera, *Spring*: `spring`); Dec 12 2026, the pillar spiral matched to GJ's reference recording (15 square pillars with rainbow caps spiralling down around a dark square tray, seen steeply from above on a lavender floor, rounds of 1, 2, 3, 5 and 8, *Ding Dong! Merrily on High*: `ding-dong-merrily`) | `python3 make_video.py christmas-tree` | ~15 min (spiral) and ~12 min (zigzag), half of it two path traces of the set; ~20 min (wide) and ~15 min (thin); 8–15 min each for the Dec 10 designs; ~9 min (pillar spiral) |
    | `marble-funnel-drain` | Last Marble Left WINS (480 chrome marbles drain into a hole; glossy 3D, zooms, loop); episode 2: `EPISODE=ep2`, all marbles in team colours: `EPISODE=ep2-teams`; episode 3 (purple/orange/pink/cyan teams): `EPISODE=ep3`; episode 4, eight teams of 60: `EPISODE=ep4` (`MORE_OUT_AT`); episode 5, Red vs Green, two teams of 240: `EPISODE=ep5`; new races: `pick_race.py` | `python3 make_video.py` | ~19 min |
    | `marble-run-picture` | Wooden marble run that ends in a picture (130 marbles wind down carved blocks and push into a gold, white and red heart on a felt mat); new colours: `EPISODE`; a gift box coloured by region (red box, gold ribbon and bow): `EPISODE=present`; a Christmas tree on red felt (ornaments, trunk, and a gold star made by the last marbles): `EPISODE=tree`; a snowman face (coal eyes and smile, carrot nose, red hat with a pompom made by the last marbles; no words): `EPISODE=snowman` | `python3 make_video.py` | ~22 min first, ~16 min after |
    | `marble-hide-seek` | Marble Hide and Seek (a googly-eyed seeker finds five of six hiders; the one at the tower wins); who hides where: `HIDE_AT` in an `EPISODE`; "behind you", where the winner creeps up behind the seeker and stays at its back the whole search (no words): `EPISODE=behind`; "in plain sight", where green sits in the open coloured like the felt and the seeker looks right past it, with a tiptoe tune of our own and a peach room (no words): `EPISODE=plain-sight` | `python3 make_video.py` | ~8 min first, ~3 min after |
    | `marble-spin-dish` | Last One Spinning Wins (8 marbles in a wooden dish, pegs light up, the hole glows, slow-mo close-up of the last drop); five pegs in a ring (no words): `EPISODE=five-pegs`; new races: `sim.py --search`, then `SEED` | `python3 make_video.py` | ~4.5 min first, ~1.5 min after |
    | `marble-balance` | 30 Glass vs 10 Steel balance (glass shelf vs steel zigzag, the lead changes 7 times, the 10th steel ball tips it); new matchups: `EPISODE` + `schedule.py` | `python3 make_video.py` | ~30 min first, ~3.5 min after |
    | `marble-peg-board` | Which Bin Wins? (72 marbles bounce through 44 brass pegs into 7 bins, live counts, crown; real physics picks the winner); new races: `sim.py --search` | `python3 make_video.py` | ~25 min, measured while other renders shared the cores; half-size stills in under a minute |
    | `marble-hourglass` | Which Color Falls Last? (144 marbles in six colours pour through a wooden hourglass, counters tick down, colours go OUT, the last colour up top wins); Christmas colours on a green board, the winner as a crowned marble (no words): `EPISODE=xmas`; new races: `sim.py --search`, then `SEED` | `python3 make_video.py` | ~36 min, measured while a Blender render shared the cores; half-size stills in under a minute |
    | `longform-compilation` | full-screen 16:9 long-form "Guess the Marble Song": 14 songs re-rendered at 16:9 + 7 reframed Shorts as 20 game rounds and a bonus | `python3 build.py --render-wide` | ~1.5 h of 16:9 renders, then ~25 min |
    | `marble-olympics` | Marble Olympics: 500-sub long-form special, 1920×1080 (5 events from the templates above, standings, champion) | `python3 make_special.py` | ~25 min from a fresh clone (16 of them for the 500-marble final), ~4 min after |
    | `marble-table-games` | Felt-table games with real physics: Closest to the Center Wins (curling: 8 marbles take turns at a painted target, knock-aways, a measuring ring), Last Marble on the Table Wins (`EPISODE=pool`: a cue marble pots until one colour is left) and First Marble in the Hole Wins (`EPISODE=golf`: one putt each past a wooden wall); new games: `sim.py --search`, then `SEED` | `python3 make_video.py` | ~3–6 min |
    | `marble-grand-prix` | Marble F1 Grand Prix: 1K-sub long-form special, 1920×1080, 7:39 (16 marbles, 16 laps on a path-traced track in the marble girl's bedroom, close-ups cut against far views, leaderboard and mini-map, an original synthesized score, a last-hill twist, the marble girl end card) | `./make_video.sh` | ~3 h to path-trace 28 cameras, then ~45 min for the race shots (production times) |
    | `marble-sorting-algorithms` | Long-form, 16:9, 6:29: Sorting Marbles 9 Different Ways (16 rainbow marbles in brass cups, the same shuffle sorted by Bubble, Quick, Insertion, Merge, Selection, Heap, Cocktail Shaker, Shell and Radix, every step the same time so it's a fair race; each marble plays its own note; merge and radix use a front shelf; Blender-rendered brass title cards are the only text; teaser open and a Bogo Sort bonus cut by `edit.py`) | `python3 cards.py`, `python3 make_video.py`, `BONUS=bogo ...`, `python3 edit.py` | ~1.5 h |
    | `marble-girl-econ` | Why Does Everything Cost More? (Marble Girl explains inflation with a jar of marbles and six lollipops: she talks to the camera, lip-synced, in her lofi bedroom; real marble physics; Blender 4.0 EEVEE) | `python3 make_video.py` (`./setup.sh marble-girl`) | ~1 h 45 min |
    | `face-marble-race` | Which face wins the Jupiter marble race? (5 face-wrapped marbles race down a ribbon in space: timer, running-order column, jet streams, photo finish under an arch, podium, thumbnails and YouTube copy); your faces in `faces/`, new races: `sim.py --search`, then `SEED` | `./make_video.sh` | ~2.5 min on 4 cores |
    | `jupiter-marble-race` | Which face wins the Jupiter marble race? (face marbles, 3 laps on a ribbon track around Jupiter, timer and face chips, jet-stream captions, photo finish, podium; your faces in `faces/`, gitignored); Marble Pop's no-caption rules: `EPISODE=marble-pop` | `python3 make_video.py` | ~4 min at `RES=540x960` |
    | `marble-jukebox` | Music machine: the Marble Jukebox (a red coin marble starts it, then every note is a marble from the jar that rides a glowing ray, strikes one of nine glockenspiel bars and rides a lift tube back up; Minuet in G; no words on screen); a new song in `timeline.py`, a new studio colour with `HUE` | `python3 make_video.py` | ~11 min first, ~5.5 min after |
    | `marble-musical-chairs` | Marble Musical Chairs (six marbles circle a felt ring while Turkish March plays on bells; when it stops they race for five glowing cups, the one left out rolls to the bench and a cup goes dark; five rounds, a crown; no words on screen) | `python3 make_video.py` | ~7.5 min first, ~2.5 min after |
    | `marble-red-light-green-light` | Marble Red Light, Green Light (six lanes and a traffic light: roll on green while Jingle Bells plays, freeze on red; a marble still rolling flashes red and goes back to its start pad; first over the checkered line wins; no words on screen); new games: `ROUNDS` in `timeline.py`; episode 2, "Red Light, Green Light… But It Gets Faster" (eight marbles on rainbow lanes, rails that glow green or red, a five-lamp start gantry, In the Hall of the Mountain King faster every green, Pink comes back from round 1 to win): `EPISODE=mountain-king`; episode 3, "Red Light, Green Light… But There's a Yellow Light" (a three-lamp light: on yellow the careful marbles crawl and Camptown Races plays at half speed, the rushers speed up and get caught by the red; a surprise red with no yellow; Purple, who always slows down, wins): `EPISODE=yellow-light` | `python3 make_video.py` | ~4.5 min first, ~1.7 min after; episode 2 ~5 min; episode 3 ~3.5 min with the set cached |
    | `marble-falling-sort` | Falling marbles, "128 Marbles Find Their Color" (a brass fountain throws marbles into eight gradient columns of an arched walnut rack, row by row and faster and faster, a harp note per landing and the column lights up; the full block drops through two vanishing shelves; no words on screen) | `python3 make_video.py` | ~20 min (shared cores) |
    | `marble-pipe-organ` | Music machine: the Marble Pipe Organ (eight rainbow pipes blow a marble out of the top on every note of Auld Lang Syne, and the marbles arc into the Marble Pop jar, which fills up; a synthesized pipe organ; no words on screen) | `python3 make_video.py` | ~10.5 min (shared cores) |
    | `marble-bell-cannon` | Music machine: the Marble Bell Cannon (a brass cannon fires a marble into one of eight hanging handbells on every note of Carol of the Bells; the jar sits on the arch; handbell synth; no words on screen) | `python3 make_video.py` | ~3.5 min first, ~1.5 min after |
    | `marble-calliope` | Music machine: the Marble Calliope (a red-and-gold circus wagon with eight brass steam whistles; each keeps its own marble in a cup on its crown, and every note's puff of steam pops that marble up, high for long notes, a bounce for quick ones; the whistle lights up and steams; *Daisy Bell* as a quick waltz with an oom-pah-pah; a run up all eight whistles and a last chord that throws every marble up; no words on screen) | `python3 make_video.py` | ~3 min to trace the set, ~8 min of frames (shared cores) |
    | `marble-pythagoras` | Explainer with no words: Pythagoras with marbles (3 x 3 red and 4 x 4 blue marbles on the sides of a right triangle hop into the 5 x 5 square and fill it exactly, the red block in its corner and the blue ones round it; the rims pulse red, blue, gold) | `python3 make_video.py` | ~7.5 min first, ~5 min after |
    | `marble-states-of-matter` | Explainer with no words: solid, liquid, gas (57 rainbow marbles in a glass tank on a heater; real particle physics melts their crystal into a puddle, boils it into a tank of flying marbles and freezes it back with the colours mixed; the coil glows orange then ice blue, a thermometer rises and falls, the music speeds up with the heat); new runs: `SIM_SEED` | `python3 make_video.py` | ~26 min |
    | `marble-chords` | Explainer with no words: chords with marbles (red, yellow and blue marbles on a 17-key keyboard; keys glow under the marbles and the keys between them glow softly, so you count 4 + 3 for a major chord and 3 + 4 for a minor one; major warms the edges, minor cools them; the shape moves to F, G, A minor and back as broken chords) | `python3 make_video.py` | ~3 min to trace the keyboard, ~4 min of frames |
    | `marble-galton-bell` | Explainer with no words: the bell curve on a Galton board (one white marble's path drawn in gold through 8 rows of coin-flip bounces, then 110 marbles; pegs glow by how often they're hit, so Pascal's triangle lights up; rainbow piles by bin, then a gold bell curve fitted to them sweeps in); real seeded coin flips, exact hops; new boards: `sim.py --search`, then `SEED` | `python3 make_video.py` | ~15.5 min |
    | `marble-music-box` | Music machine: the Marble Music Box (marbles roll from a hopper under the jar down eight lanes onto a turning drum, ride round the front and flick rainbow comb teeth, long teeth low, short teeth high, on every note of *The First Noel* with a running accompaniment; the drum is the scrolling score; music-box synth; no words on screen) | `python3 make_video.py` | ~13 min |
    | `marble-black-balls` | More Black Balls Every Round (8 marbles roll in place on a treadmill of cream tiles; black balls drop in volleys, more every round, and smash holes that ride toward them; the marbles dodge, fallers pop out of a chute onto their glowing pad, the studio changes colour every round, crown and confetti, loops; the Can-can on bells; no words on screen); its own CPU ray tracer `render.c`, since the floor moves; new stories: `VICTIMS`, `VOLLEYS`, `SEED` | `python3 make_video.py` | ~30 s to trace the set, ~7 min of frames |
    | `marble-void-stairs` | Marbles falling into the void (GJ's copy of a viral dreamcore Blender format): glossy marbles burst out of glowing doors in a teal shaft with clouds, cascade down floating wooden flights with cable railings and fall into a dark void; the camera follows, looks straight down, dives through the dark to a T where warm and cool marbles merge (seen from above), dives again, faces a last door that sprays marbles at the lens, then flips to look up and falls backward into the dark. A moving camera with no Blender: C physics (1,790 marbles) and a C ray tracer with baked set light; *Gymnopédie No. 1* on a music box plus clatter from every impact; no words on screen | `python3 make_video.py` | ~26 s sim, ~22 min of frames |
    | `marble-loop-path` | "Where does it loop?" (Dec 12 2026, a ray-traced 3D remake of a 2D-looking reference GJ sent): a glossy gold marble hops along a winding path of glass tiles in space, every landing plays the next note of *Korobeiniki* and lights its tile from the impact point, tile height follows the pitch, and the 15 s video loops seamlessly (camera, tiles, streaks and reverb tails all wrap); its own C ray tracer with a moving camera; no words on screen | `python3 make_video.py` | ~13 min (draft `RES=540x960 SPP=1` ~40 s) |
  - **Marble Girl explains** (Dec 2026): `marble-girl` is the marble girl from GJ's lofi art as a rigged 3D character for Blender 4.0 (IK arms, FK fingers, painted eyes and mouth picked by three sliders, her lofi bedroom). GJ's notes: "the same style as the picture". That means an oval face with a round, soft jaw and chin ("too angular" was the last note), thick eye lines, no bulging forehead and a slim body like the original. Judge her against the art from the art's angle (`ref_shot.py`), not from the front. `marble-girl-econ` is the first episode (inflation); copy it for a new concept.
  - Livestreams (16:9, streamed from GJ's Mac): `marble-spiral-loop` (a 24 s music-box loop and a bell mix), `marble-live-streams` (three streams built from finished Shorts, plus `streams.sh`, which runs all three at once and stops them at 11 h) and `marble-stairs-loops` (endless staircase loops whose marbles play public-domain medleys, plus a table-driven `streams.sh`). `marble-drop-live` is Marble Drop HQ, the interactive stream: chat drops named marbles down a path-traced peg board, live on the Mac.
    - Most live views come from the Shorts feed, which shows only the middle 9:16 strip of the stream: keep that strip a clean, full scene and put panels outside it.
  - 3D models for new sets: `shared/3d-models` has a wooden marble-run kit as .glb files. Its rails, curves, spirals, a loop, a funnel and carved blocks snap together with `assemble()` and `blocks()`. It also has marbles in the team colours and game pieces (pegs, bins, a bell, a seesaw, a finish arch, the rainbow stairs), and the sets of the jukebox, musical chairs and red light, green light Shorts as models for games, with the parts that light up and anchors where the marbles go. `blender_import.py` loads them into Blender, and `models3d.adapters.write_meshtrace` hands them to `marble-raytrace-kit`'s path tracer.
  - YouTube copy: titles short and easy for young kids, built on suspense or what's unique; descriptions are a one-line premise, a "Pick your … in the comments" line with coloured circles, `Made with …` and a few hashtags; thumbnails have no text unless GJ asks (his best Shorts had none).
    - Long-form specials are different: GJ wanted an F1/milestone title and a thumbnail with a short text hook ("SO CLOSE" and an arrow); he called the no-text one "too shorts like". See `marble-grand-prix`.
  - In Marble Pop videos, put no words on screen at all: no titles, captions, callouts, colour names, counter badges, scoreboards, timer pills, chips or tabs, and no AI host voice. GJ (Dec 2 2026): "sell the format through imagery and sounds, not text bubbles and tabs". The set, glows, a crown on the winner, confetti and sound have to show the game; thumbnails have no text either. The one exception GJ chose: the marble girl talks in her own explainer Shorts (`marble-girl-econ`), still with no words on screen.
  - Don't make behind-the-scenes Shorts: the first one got 1.3K views, near the bottom of every format (Dec 2026).
- **`blocksplained/`: Bricksplained** (Dec 2026; GJ's Rabbit Tales channel, first rebranded as Blocksplained and renamed Bricksplained on Dec 6). The folder keeps its old name. Science, history, philosophy and economics explained in Minecraft: vertical 1080×1920 at 30 fps, three.js scenes rendered in headless Chrome with the game's own textures, skins, font and sounds, which `get_assets.py` copies from GJ's game files every session (never committed).
  - `minecraft-market` is the first Short, "Supply and Demand in Minecraft" (43 s): a village market with a real price simulation, expressive rigged villagers and players, 12 camera shots and 1–3 word captions. Copy it for a new topic. About 5.5 min to render on 2 cores as two parallel halves.
  - `minecraft-inflation` is the second Short, "Inflation in Minecraft" (44 s), made because GJ found a reskin of the market "80% the same": a desert village and bakery, a first-person emerald cave (pickaxe, cracking, drops, XP, hotbar, toast), the game's villager trade screen and name tags, a day/night time-lapse, bloom and a colour grade, block wipes and a note-block soundtrack. Each new Short should look this different from the last. About 11 min to render on 2 cores as two halves.
  - `minecraft-gdp` is the third Short, "GDP in Minecraft" (44 s): a snowy taiga town, the game's chest screen (items turn into emerald values), a scoreboard sidebar of GDP by year, an advancement toast, houses that build themselves in a time-lapse, an axe upgrade on the hotbar, a piston sugar-cane farm and a bread tooltip for the real-vs-nominal trap. About 14 min to render on 2 cores as two halves.
  - **Voice:** GJ published it with his own ElevenLabs read (`place_elevenlabs.py` puts each line on its beat and times the captions). The offline fallback is `shared/gj-voice` (Dec 6): GJ's narrator cloned from his own reads with Pocket TTS, as close to him as his reads are to each other by two speaker models (the older `narration/` ballhead-toon voice scores 85 %); its read goes through `place_read.py` like his mp3. ElevenLabs reads can end lines on a rise too: measure with Praat and fix only those lines with `minecraft-inflation/narration/fix_el_endings.py`. GJ (Dec 5): "NEVER end sentences with a HIGHER pitch unless it is a QUESTION"; he wants natural, flowing, expressive delivery like ElevenLabs.
  - **YouTube copy:** titles "<Topic> in Minecraft"; a two-line description (a question, then "<topic>, explained in under a minute.") and `#minecraft #<topic> #<field> #blocksplained`; a question for viewers as the pinned comment; thumbnails with no text.
  - `channel-art`: the profile picture and the BLOCKSPLAINED banner (`NAME`/`TAGLINE` redraw them).
  - `mascots`: Blockrates and Sussy Steve, and the channel art in use: the BRICKSPLAINED banner and the profile picture (`NAME_A=BLOCK` draws the old banner).
  - `block-buster`: the Block Buster, a new character on buff Steve's body (measured from GJ's reference: `node render.mjs ref` draws him at its scale) with Sussy Steve's head and maid outfit, carrying a sticky piston with an end rod. A rig for the three.js Shorts that `pose()` drives, with a torso that bends at the hips, elbows, knees, wrists, jointed fingers and arm IK.
  - `block-buster-slam`: his summoning scene (6.4 s, no words): five hand signs, a one-hand ground slam into a kneeling battle stance (pixel crack web, block ripple, debris, gust) and two wither skeleton horses in netherite armour, red and blue eyes, summoned in smoke. The horses are Minecraft's own horse model read from the client. About 4 min to render on 2 cores as two halves.
  - `anvil-linked-list`: "Reverse a Linked List in Minecraft" (70 s), the Block Buster's first story: the summon, he draws his piston, a grey flash-forward of the stakes (Sussy Steve gets "busted down"), then Sussy Steve wedged between two anvils reverses a chain of hoppers (PREV/CURRENT/NEXT tags, Save, Flip, Step) to open his hideout as the Block Buster rides past. GJ's ElevenLabs read. About 20 min to render on 2 cores as two halves.
  - `tax-evasion`: "Tax Fraud in Minecraft" (67 s): the hook is Sussy Steve doing `mascot-dance`'s routine in an emerald shower ("Sussy Steve just committed tax fraud!"), the stakes are the Block Buster's piston by sunrise, then taxes, fraud, evasion and avoidance in a cherry-blossom village (the trade screen, Steve's book vs the villagers' trade log, Al Capone), and at sunrise he's wedged in the iron bars with two sticky pistons pushing at him **from behind** (GJ: the consequence comes from behind, not in front) while he pays the Block Buster every emerald. Its motion helpers (constant-speed travel, distance-driven leg cycles, an integrated struggle phase) and a per-frame pop check keep the animation clean. GJ's ElevenLabs read. About 25 min to render on 2 cores as two halves.
  - `monty-hall`: "The Monty Hall Problem in Minecraft" (78 s, GJ's ElevenLabs read): a Nether game show where Sussy Steve is wedged between two magma blocks, struggling the whole time (sizzle smoke, embers, sweat), one of three doors hides the lever that frees him and two hide creepers ("pick a creeper, and he gets the piston"); the Block Buster looms behind him with his piston, then hosts and blasts doors open with it, Blockrates says always switch, a grey what-if shows staying going wrong (a sticky piston with an end rod clunks into Steve from behind and the Block Buster slams it home, grunts and moans), then a wall of a hundred doors. About 25 min to render on 2 cores as two halves.
  - `insider-trading`: "Insider Trading in Minecraft" (101 s), the first Short with Blockrates as the presenter and no Sussy Steve: from the stage of a quartz-and-gold trading hall he explains how Senator Goldblock, a made-up rich old politician (GJ: "rich old politicians should be the insider traders"; original skins, no party), hears about a secret council deal, buys Deepslate Mining Company shares for ten Minecoins (our own pixel coin with an M), sells at fifty, tips his golf buddy, and ends up in a cell. It covers the STOCK Act and the penalties. Five sets in one scene (hall, deepslate mine, council chamber, golf green, cell), a live price board and a generic `motion_check.mjs`. GJ's ElevenLabs read. About 30 min to render on 2 cores as two halves.
  - **Sussy Steve stories:** he is always physically stuck between two objects (the oak fence, head-first in the washing machine, two anvils) and gets out with Blockrates' hints. Blockrates is said like Socrates: spell it "Blockruh-teez" in ElevenLabs scripts.
  - `mascot-dance` (Dec 6 2026): Sussy Steve dancing a trend routine on the beat (8.4 s loop, no words, no sound: the trend sound goes on in the Shorts editor). Its rig bends elbows and knees with IK feet and hands, and its night set is drawn in code, so it needs no game files. A new trend is a new `SEQ` of poses and its `BPM`; about 2 min to render on 2 cores as two halves.
- **`kids-songs/`: Story Time with Kenji** (formerly Rabbit Rhymes, now for adults). Short stories with a sinister twist, in the style of Zack D. Films: vertical 1080×1920 at 30 fps, flat 2D drawings in skia-python, a calm American narrator with one caption per spoken line, and a slow organ melody underneath.
  - Start from `storytime-kit`, `storytime-narrator` and `storytime-music`.
  - Complete video templates: `the-locksmith` and `the-hero`. Copy one for a new episode and run `python build.py`: 5–6 min from scratch on a 2-core cloud session (about 2.5 min to speak the lines, then 2–3 min of picture).
  - **3D episodes** (low-poly, flat-shaded): `dead-internet-theory` is the complete template (a faceless hooded man in a fedora, an evidence-board room, a phone farm, a 3D chart, a night city). The character is `hooded-man`; the renderer is `shared/lowpoly-gl`, about 1 s a frame at 1080×1920 on 2 cores, where Blender 5.3's EEVEE and Cycles took 41–44 s on a simpler test scene. A 67 s episode renders in about 31 min. Same narrator, music engine and captions as the 2D episodes.
    - Two more complete templates: `area-51` (a desert airbase at dusk and night, a saucer hangar, a gate with a crowd; it ends with a beam-up) and `birds-arent-real` (a daytime street with crowds holding placards, pigeons, a car and a billboard; it ends with a robot pigeon on his hat). Their set pieces are in `lowpoly-sets`.
    - Ten conspiracy templates on one shared engine, `conspiracy-kit` (the room, ready-made room shots, the render/caption/encode engine, synthesized effects, ten organ keys, ship, plane, tree, terrain and sky builders): `hat-man`, `dyatlov-pass`, `hollow-moon`, `tunguska`, `bermuda-triangle`, `titanic-switch`, `philadelphia-experiment`, `mkultra`, `dancing-plague` and `phantom-time`. Each rendered in 20–27 min on 2 cores as two parallel halves (`render --part 0/2` and `1/2`). Copy the closest one for a new episode; `conspiracy-kit/README.md` has the steps. Each episode's README has its YouTube title, description and no-text thumbnail.
    - Outdoor settings: `lowpoly-world` builds a whole world from a biome (snow, forest, meadow, desert, the Moon, the sea), a time of day, weather (snow, rain, dust, fog, lightning), a village or a city skyline, and crowds in era palettes. Each shot gets a finished frame from `W.frame(...)`.
    - More set pieces: `shared/3d-models` has a detective's office (desk, banker's lamp, typewriter, evidence board, blinds, door, crime-scene tape, chalk outline…), a street, a home and nature. `models3d.adapters.lowpoly_parts(model, smooth=False)` puts them in `lowpoly-gl` with flat-shaded faces (finer than the episodes' low-poly sets).
  - **3D rooms + cartoon characters** (merged from matthewL687/shorts-studio-kenji): pre-rendered Blender rooms with flat, outlined "big head" characters on top, 1–3 word captions timed to each word, and a piano bed. The pipeline is `shorts-studio`, and the rooms are in `escape-room-set` and `wax-museum-set`.
    - Complete templates: `the-last-hour` and `the-wax-museum`. Copy one and run `python build.py`: under 3 min from scratch on 2 cores, because the rooms are reused. A new room takes about 1.5 min to render (`./setup.sh kids-songs --bpy`).
    - The voice is the fp32 Kokoro model at speed 1.04, one take per shot, so it sounds slightly different from `storytime-narrator`.
- **`stickman-stories/`: Sticks & Stories** (new channel, Nov 2026; GJ hasn't confirmed the name). Story Shorts in two looks, with made-up people and companies only (no real people, logos or brands):
  - **Stickman stories**, in the look of the reference Shorts "312 out of 312", "Dead on Paper" and "Ember": big round heads on stick legs in warm lamp-lit rooms, with Story Time's narrator and organ music.
    - Start from `stick-kit` and copy an episode: `couldnt-read` for the title-bar layout (the hook stays in a black bar on top, whole-sentence captions low), or `number-301` / `pico` for the hook-card layout (short phrase captions, a new shot every few lines).
    - `python build.py` takes 5.5–7 min from scratch on a 2-core cloud session (about 2 min of that speaks the lines); `LAYOUT` in story.py switches the layout.
  - **Ball-head format** ("an aesthetic to copy; different ideas, same format"): white ball heads, one-to-three-word captions, quick narration, no title card. They're posted on **Fedora Fables**, GJ's new channel for them. On Dec 2, 2026 he posted The Thump-Thump Road, The Pearl Vase and Castle Bees there.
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
    - **Myth Shorts in the no-outline look** (Dec 4, 2026): `ten-suns` (China), `blue-jackal` (India, Panchatantra) and `giant-king` (Norse) share `myth-kit`: the no-outline look, a cast of animals, gods and giants of our own, camera helpers and the narrator. Copy one and run `python build.py` (25–40 min on 2 cores).
      - Six more on the same kit: `anansi`, `urashima` and `weinsberg` (Dec 5) and `ibycus`, `tenali` and `wawel` (Dec 6). Each README has its YouTube title and description.
      - **GJ's voice note** (Dec 4): make our own unique voice and never end a sentence high ("it sounds like a question or moan"). `myth-kit/narrator.py` is that voice: a michael/fenrir/puck blend that shapes pitch only on the sounds the decoder actually voices, so every statement lands low and exclamations fall after their accent. Check with `myth-kit/prosody_check.py` and `shared/narration-check`.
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
    - **Channel art** (Dec 2, 2026): `kids-songs/kenji-channel-art`, which sits in kids-songs because GJ first asked for it as Story Time with Kenji art. Kenji, a ball-head in the hooded man's fedora holding a glowing storybook, is drawn over a Blender library at night.
      - It makes two profile pictures (Kenji, and a logo: his fedora on a storybook) and the "Fedora Fables" banner. `--title` draws another name.
      - `python library.py` renders the plates once (~30 min on 2 cores); `python make_art.py` then takes ~10 s.
  - `channel-art`: the profile picture and banner (`--name` redraws them).
- **`shared/cartoon-shorts`: motivational Shorts and five cartoon looks** (for a new channel GJ is testing, and for any channel).
  - It renders narrated, captioned 1080×1920 Shorts at 30 fps in skia-python, with no Blender: `python make_short.py <episode>`.
  - **Motivational Shorts:** a white bean person against a red-rimmed shadow, with red handwriting, DAY counters and gold captions. `--style stick` redraws any of them with stick figures.
    - Six episodes: `five_more_minutes`, `one_more_video`, `when_im_ready`, `two_paths`, `one_percent`, `future_you`.
    - They run 27–57 s and take about 1–3.5 min each to render on 2 cores.
  - **Five cartoon looks,** each with six props (`cast.py`, `cast_props.py`): what-if, palace, castle, desert and pill.
    - Reels `look_whatif` … `look_pill`: 14 s each, about 37 s to render, no narration.
    - Narrated Shorts in these looks use the `story` voice and the `punch`, `outline` or `karaoke` captions.
  - Check every spoken line with `check_lines.py` (offline Whisper) and reword the misses. Thumbnails have no text, and the bean person is bald.
  - `shared/stickman-style` is the bare black stick figure on a painted island ("What if you were stranded on a tiny island?").
  - Setup: `./setup.sh cartoon-shorts`. Skill: `cartoon-short`.
- **`shared/`**: tools for any channel. `narration-check` checks a voice-over against its script and lists phrase timings for cutting. `gj-voice` speaks any text in GJ's Bricksplained narrator, offline (Pocket TTS cloned from his ElevenLabs reads, rising statement endings bent down, `check_voice.py` to score a take; ~1 min for a 75 s script on 2 cores; `./setup.sh gj-voice`). `gj-sounds` holds every sound GJ sent (struggle creaks, grunts, moans and shouts, the low groan, the butter crackles, his narration reads) with `sounds.py` to find them by name. `lowpoly-gl` renders flat-shaded low-poly 3D scenes on a CPU in about 1 s a 1080×1920 frame. `minecraft-cake-bridge-wide` is a 16:9 Three.js Minecraft shot with sun shadows (Steve carries 5 cakes over a plank bridge, 5 s) that reads every texture from GJ's Minecraft `.jar` and exports the MP4 in the page; `node render.js <jar>` renders it headless in ~2.5 min. `minecraft-creeper-wall` is a 13.5 s 16:9 Blender story (bpy 5.3 Cycles): a creeper sneaks up on Steve at sunset, he walls it off, it explodes, he peeks over the rubble with a thumbs up; rigged Steve and creeper with the game's skin UVs, block-fragment physics and the game's sounds, all read from GJ's jar and `objects` (`python3 make_video.py <jar> <objects> <index>`, ~85 min on 2 cores, drafts in 3.5 min). `minecraft-shinobi-fight` is a 13.5 s 16:9 Blender ninja fight (bpy 5.3 Cycles): Shinobi Steve vs Akatsuki Steve with hand signs, taijutsu, kunai and karambit, earth/water vs fire/lightning jutsu, toad vs fire-wolf summons and a dragon clash, all from GJ's jar and `objects` (`python3 make_video.py <jar> <objects> <index>`, ~2.5 h on 2 cores). `glb-export` saves the existing 3D props (creatures, the hooded man, vehicles, marble sets) as `.glb` models in their own `3d/` folders.
  - `3d-models`: 123 procedural 3D models (marble-run kit, Marble Pop game pieces and the sets of three game Shorts for games, detective's office, street, home, nature, rewards) as .glb files for Blender, with adapters for lowpoly-gl and the marble path tracer. They're in metres, Z up, with movable parts and named anchors; `MODELS.md` lists every model and `./setup.sh 3d-models` installs what they need.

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

### ball-sims/ (81)
- `ability-battle-template`: POWER BALLS game template
- `ability-fighters`: POWER BALLS fighters and ability visuals
- `ability-sfx`: POWER BALLS sound set (synthesized)
- `arena-board`: The game board for the ball-sim Shorts.
- `battle-audio`: The channel's one sound kit, synthesized with numpy and scipy.
- `battle-fx`: The fight juice
- `battle-overlays`: intro, knockout, final blow and winner overlays
- `battle-screen-layout`: 1080x1920 battle screen (board)
- `butter-squishy`: One command for a 3D butter squishy cracking Short: a jumbo butter-stick squishy (a soft, slow-rising filling under a brittle wax coat printed SALTED / 4OZ.
- `cloth-faces`: Blender cloth Shorts in the "1 Face vs 1,000,000 Faces Blanket" format.
- `color-chips`: The scoreboard row under the title: six chips, 156×66 px each, starting at x=42 with 168 px spacing, at y=285.
- `crown-icon`: The gold crown of the Marble Pop Shorts: three points, a vertical gold gradient, a dark-gold outline, a band, red-blue-red jewels and an optional soft glow.
- `edm-battle-bed`: 128 BPM battle music bed, tape stop and victory fanfare
- `escape-rings`: The Ring Escape board: 10 concentric neon rings, each with a rotating gap.
- `face-marble-race`: One command for a "Which face wins the Jupiter marble race?" Short: five marbles, each wrapped in a face, race down a ribbon track through space (MARBLE_POP=1: Marble Pop's Space Race).
- `fighter-cards`: POWER BALLS scoreboard
- `glass-shatter`: Steel ball vs glass Shorts in the "1 KG vs 1,000 KG" format.
- `glockenspiel-sounds`: The whole soundtrack of the marble xylophone Shorts, synthesized from scratch with no samples.
- `glossy-ball`: The ball character: a glossy sphere with a white rim, a soft drop shadow and a specular highlight.
- `impact-fx`: particles, rings, damage numbers, shake and flash
- `jupiter-marble-race`: One command for a "Which face wins the Jupiter marble race?" Short: five face marbles race 3 laps on a ribbon track that winds around a banded Jupiter.
- `longform-compilation`: One command turns Marble Pop's music templates and vertical Shorts into a full-screen 16:9 long-form "Guess the Marble Song" game video.
- `marble-balance`: One command for a "30 GLASS vs 10 STEEL — WHICH SIDE WINS?" balance Short: red glass marbles roll in along a shelf on the left, steel balls come down a wooden zigzag on the right, both drop …
- `marble-bell-cannon`: One command for a Marble Pop music-machine Short: the Marble Bell Cannon, a brass cannon on a walnut drum that plays Carol of the Bells by firing marbles into eight rainbow handbells …
- `marble-black-balls`: One command for a "More Black Balls Every Round" Short in Marble Pop's 3D look: eight marbles roll in place on a treadmill of cream tiles that runs toward the camera between walnut rails.
- `marble-calliope`: One command for a Marble Pop music-machine Short: the Marble Calliope, a red-and-gold circus wagon with eight brass steam whistles on top, each holding its own marble in a little cup on its …
- `marble-chords`: One command for an explainer Short that shows how chords work with marbles and no words: three marbles on a walnut keyboard of 17 keys (C4 to E5), red on the root, yellow on the third and …
- `marble-counter`: The pop-in round counter from the 40 marbles video: "×1", "×2", "×3", "×4", then a rainbow "×40!" in the top-left corner.
- `marble-drop-live`: Marble Drop HQ, an interactive 16:9 YouTube livestream where chat drops marbles down a path-traced maple peg board, live on a Mac: viewers type in chat and a glossy marble with their name …
- `marble-drop-sim`: Rigid-body physics for marbles dropped onto xylophone-ramp.
- `marble-falling-sort`: One command for a falling-marbles Short in a new rack: 128 marbles in eight gradient colours (magenta through the warm colours to blue) are thrown one by one from a brass fountain at the …
- `marble-funnel-drain`: The complete code behind the Marble Pop Short "Last Marble Left WINS 🕳️ Pick Your Color" (Nov 2026; 30.8 s, 924 frames, 1080×1920, 30 fps), a glossy 3D marble drain rendered on the CPU with …
- `marble-galton-bell`: One command for an explainer Short with no words that shows where the bell curve comes from: a Galton board.
- `marble-girl-econ`: The complete code behind the first Marble Girl explainer Short, where the marble girl (../marble-girl) explains inflation with a jar of marbles and six lollipops (Marble Pop, Dec 2026; 36.9 …
- `marble-girl`: The marble girl from GJ's lofi stream art (../marble-grand-prix/assets/girl/marble_girl_4x.png) as a rigged 3D character for Blender 4.0, built entirely from code.
- `marble-grand-prix`: The complete code behind Marble Pop's 1K-subscriber special "Marble F1 Grand Prix: A Finish Nobody Saw Coming" (Dec 2026; 7:39, 1920×1080, 30 fps): 16 patterned marbles race 16 F1-style …
- `marble-hide-seek`: One command for a 3D marble hide-and-seek Short: six marbles race off to hide around a wooden playground on a green felt mat while a white seeker with big googly eyes counts down against a …
- `marble-hourglass`: One command for a "Which color falls last?" Short: 144 glossy marbles in six colours fill the top half of a tall wooden hourglass in rainbow patches, a red pin slides out of the neck after …
- `marble-jukebox`: One command for a Marble Pop music-machine Short: the Marble Jukebox, an arched wooden jukebox that runs on marbles.
- `marble-live-streams`: Three 16:9 YouTube livestreams built from finished marble Shorts, plus the script that runs all three at once from a Mac and ends each one after 11 hours.
- `marble-loop-path`: One command for a "Where does it loop?" Short: a glossy gold marble hops along a winding path of glass tiles floating in space, every landing plays the next note of the song and lights its …
- `marble-milestone-post`: A square post image of glossy team-colour marbles spelling a number on the lacquered hardwood funnel board of ../marble-funnel-drain, rendered with that prop's ray-caster, made for Marble …
- `marble-music-box`: One command for a Marble Pop music-machine Short: the Marble Music Box, a music box whose song is written in marbles.
- `marble-musical-chairs`: One command for a Marble Musical Chairs Short: six marbles circle a felt ring on a round wooden table while Turkish March plays on bells, and when the music cuts they dash for the glowing …
- `marble-olympics`: The long-form "Marble Olympics" special for Marble Pop's 500 subscribers (Nov 2026; 5:56, 1920×1080, 30 fps): red, blue, green and yellow play five events made from the repo's game …
- `marble-peg-board`: One command for a peg-board challenge Short where viewers pick the bin that gets the most marbles: 72 glossy marbles drop one by one from a hopper at the top of an upright maple board …
- `marble-pipe-organ`: One command for a Marble Pop music-machine Short: the Marble Pipe Organ, eight rainbow organ pipes on a walnut wind chest that play Auld Lang Syne by blowing marbles.
- `marble-plate-compositor`: A fast renderer for glossy and metal marbles on a Blender set.
- `marble-pythagoras`: One command for an explainer Short that shows the Pythagorean theorem with marbles and no words: a walnut board with a right triangle in the middle (sides 3, 4 and 5 marbles long, a brass …
- `marble-raytrace-kit`: The rendering and sound engine of the 3D marble music Shorts: C path tracers render the set once, and numpy paints the marbles onto it frame by frame, with no Blender and no GPU.
- `marble-red-light-green-light`: One command for a Marble Red Light, Green Light Short: six marbles in six felt lanes roll toward a checkered finish while a big traffic light at the far end is green, and must freeze when …
- `marble-run-picture`: One command for a wooden marble run Short that ends in a picture: 130 glossy marbles roll off a rail, wind down a staircase of carved wooden blocks (U-turns, a wave piece, a meander and …
- `marble-song-battle`: Blender marble-music Shorts in the "X or Y?" song-battle format (modeled on the viral "Backrooms or Dreamcore?" marble videos).
- `marble-sorting-algorithms`: One command for a 16:9 long-form where 16 rainbow marbles are sorted by nine algorithms in a row: Bubble, Cocktail Shaker, Selection, Insertion, Shell, Heap, Merge, Quick and Radix.
- `marble-spin-dish`: One command for a "Last One Spinning Wins" Short: eight marbles spin around a turned wooden dish, bounce off the rim, three walnut pegs and each other, slow down and spiral in, and drop …
- `marble-spiral-loop`: A seamless landscape marble loop for a 24/7 YouTube livestream background, with its own music: marbles roll in along a rail at the top left, spiral down the rainbow helix of …
- `marble-spiral-round`: One command for a spiral marble music Short: marbles roll down a rainbow helix around a pole, and each colored segment plays its own note as a marble rolls onto it.
- `marble-stair-designs`: One command for a staircase marble music Short in a new staircase design (a spiral, a zigzag, a wide or a thin staircase), where marbles hop down the steps one beat apart, every hit plays …
- `marble-stairs-loops`: Two endless 16:9 marble-music loops for 24/7 YouTube livestreams, built from the staircase Shorts.
- `marble-stairs-song`: One command for a rainbow-staircase marble music Short, in the "Satisfying 3D Sims" format.
- `marble-states-of-matter`: One command for an explainer Short that shows solid, liquid and gas with marbles and no words: 57 rainbow marbles stand in for molecules in a thin glass tank on a walnut heater, and a real …
- `marble-table-games`: One engine for "pick your colour" marble games on a flat felt table, with three complete games: curling (eight marbles take turns rolling at a painted target and knock each other around …
- `marble-triple-stairs`: One command for a triple-staircase marble music Short: three rainbow staircases of 16 tiles side by side, each playing its own line, one tile per beat, ending in one wide tray.
- `marble-twin-stairs`: One command for a twin-staircase marble music Short: two rainbow staircases of 16 tiles side by side.
- `marble-void-stairs`: One command for a dreamcore "marbles falling into the void" Short with a moving camera: glossy marbles burst out of glowing white doors in a tall teal shaft with clouds on the walls, roll …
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
- `wax-keyboard-squishy`: One command for a 3D wax keyboard squishy Short: a 60%-style keyboard squishy (mint keycaps, dark-chocolate modifier keys, a tan waffle-textured case) on a white desk, after GJ's reference …
- `winner-card`: The winner reveal
- `xylophone-ramp`: The 3D set from the marble xylophone Shorts: a 22-bar aluminum glockenspiel ramp on red felt and wooden rails, a black stand, a coiled seagrass basket that catches the marbles, a gray …
- `xylophone-song-template`: One command for a whole marble-xylophone Short.

### blocksplained/ (15)
- `anvil-linked-list`: The complete code behind "Reverse a Linked List in Minecraft" (Bricksplained, Dec 2026; 70.4 s, 2,112 frames, 1080×1920, 30 fps), a three.js story Short in which the Block Buster summons his horses and draws his piston, and Sussy Steve, wedged between two anvils, has to reverse a linked list of hoppers to open his hideout before the Block Buster finds him.
- `block-buster-slam`: The Block Buster's summoning scene: five hand signs, a one-hand ground slam into a battle stance, and two armored wither skeleton horses summoned in smoke (6.4 s, 1080×1920, 30 fps, no words).
- `block-buster`: The Block Buster, Bricksplained's buff Sussy Steve, carrying a sticky piston with an end rod.
- `channel-art`: The Blocksplained profile picture (800×800) and banner (2560×1440), rendered in the minecraft-market village with the game's own textures and font.
- `fence-two-sum`: The complete code behind "Two Sum in Minecraft", the fifth Blocksplained Short (Dec 2026; 56.7 s, 1,701 frames, 1080×1920, 30 fps), a three.js story Short in which Sussy Steve is wedged in an oak fence and gets out by solving LeetCode's Two Sum with Blockrates' hints.
- `insider-trading`: The complete code behind "Insider Trading in Minecraft" (Bricksplained, Dec 2026; 100.6 s, 3,018 frames, 1080×1920, 30 fps), a three.js explainer Short presented by Blockrates from the stage of a trading hall, in which Senator Goldblock, a made-up politician, hears about a secret council deal, buys shares of the Deepslate Mining Company for ten Minecoins, sells them at fifty, tips off his golf buddy, and ends up in a cell.
- `mascot-dance`: A dance-trend clip in three.js where Sussy Steve (or any 64×64 skin) does GJ's reference routine on the beat under a streetlight at night (Dec 2026; 8.4 s, 252 frames, 1080×1920, 30 fps), ending on its opening pose so it loops.
- `mascots`: Blocksplained's two mascots, Blockrates and Sussy Steve, plus the channel banner and profile picture that show them.
- `minecraft-gdp`: The complete code behind "GDP in Minecraft", the third Blocksplained Short (Dec 2026; 44.0 s, 1,320 frames, 1080×1920, 30 fps), a three.js Minecraft explainer in a snowy taiga town with the game's chest, scoreboard, toast, tooltip and hotbar GUIs.
- `minecraft-inflation`: The complete code behind "Inflation in Minecraft", the second Blocksplained Short (Dec 2026; 44.0 s, 1,320 frames, 1080×1920, 30 fps), a three.js Minecraft explainer in a desert village and a first-person emerald cave, with the game's own GUI and GJ's ElevenLabs narrator.
- `minecraft-market`: The complete code behind "Supply and Demand in Minecraft", the first Blocksplained Short (Dec 2026; 43.0 s, 1,290 frames, 1080×1920, 30 fps), a three.js Minecraft village explainer with a real price simulation and an ElevenLabs narrator.
- `monty-hall`: The complete code behind "The Monty Hall Problem in Minecraft" (Bricksplained, Dec 2026; 78.5 s, 2,354 frames, 1080×1920, 30 fps), a three.js story Short in a Nether game show: Sussy Steve is wedged between two magma blocks, one of three doors hides the lever that frees him and two hide creepers, the Block Buster looms behind him with his piston, then hosts the game and blasts doors open with it, and Blockrates explains why you should always switch, with a wall of a hundred doors.
- `steve-creeper-blender`: Steve turns around, panics, and throws up a cobblestone wall between himself and a creeper that has crept up behind him.
- `tax-evasion`: The complete code behind "Tax Fraud in Minecraft" (Bricksplained, Dec 2026; 66.9 s, 2,008 frames, 1080×1920, 30 fps), a three.js explainer Short that opens on Sussy Steve dancing in an emerald shower ("Sussy Steve just committed tax fraud!"), explains taxes, fraud, evasion and avoidance in a cherry-blossom village, and ends with him wedged in the iron bars at sunrise, pistons pushing at him from behind, paying every last emerald to the Block Buster.
- `washing-machine-puzzle`: The complete code behind "The Burning Rope Puzzle in Minecraft", the fourth Blocksplained Short (Dec 2026; 54.2 s, 1,626 frames, 1080×1920, 30 fps), a three.js story Short in which Sussy Steve is stuck head-first in a washing machine and Blockrates helps him solve a Green Book brain teaser.

### kids-songs/ (28)
- `area-51`: The complete code behind "Area 51 Was Real… The Aliens Weren't" (Story Time with Kenji, Nov 2026; 65.99 s, 1,979 frames, 1080×1920, 30 fps).
- `bermuda-triangle`: The complete code behind "6 Planes Vanished in the Bermuda Triangle…" (Story Time with Kenji, Nov 2026; 58.89 s, 1,766 frames, 1080×1920, 30 fps).
- `birds-arent-real`: The complete code behind "Birds Aren't Real… Supposedly" (Story Time with Kenji, Nov 2026; 55.5 s, 1,665 frames, 1080×1920, 30 fps).
- `conspiracy-kit`: The shared engine of the 3D Story Time with Kenji conspiracy Shorts: the evidence-board room, ready-made room shots, the render, caption and encode engine, synthesized sound effects and …
- `dancing-plague`: The complete code behind "In 1518, 400 People Couldn't Stop Dancing…" (Story Time with Kenji, Nov 2026; 56.06 s, 1,681 frames, 1080×1920, 30 fps).
- `dead-internet-theory`: The complete code behind "The Internet Died in 2016… and Nobody Noticed" (Story Time with Kenji, Nov 2026; 67.38 s, 2,021 frames, 1080×1920, 30 fps).
- `dyatlov-pass`: The complete code behind "9 Hikers Cut Their Way Out of Their Tent…" (Story Time with Kenji, Nov 2026; 64.72 s, 1,941 frames, 1080×1920, 30 fps).
- `escape-room-set`: The 14 Blender rooms of The Last Hour, pre-rendered at 1080×1920 for ../shorts-studio.
- `hat-man`: The complete code behind "Strangers Keep Seeing the Same Man…" (Story Time with Kenji, Nov 2026; 54.42 s, 1,632 frames, 1080×1920, 30 fps).
- `hollow-moon`: The complete code behind "The Moon Rang Like a Bell for an Hour…" (Story Time with Kenji, Nov 2026; 54.10 s, 1,623 frames, 1080×1920, 30 fps).
- `hooded-man`: The low-poly hooded man from The Dead Internet Theory: a faceless faceted mannequin head, a grey fedora with a dark band, a black hoodie with the hood down around his neck and two …
- `kenji-channel-art`: The profile pictures and banner of Fedora Fables, GJ's channel for the ball-head Shorts (../../stickman-stories, Dec 2026): Kenji, the channel's storyteller, drawn flat with heavy outlines …
- `lowpoly-sets`: Reusable low-poly set pieces for the 3D Story Time with Kenji episodes, built with numpy and ../../shared/lowpoly-gl/meshkit.py and rendered with ../../shared/lowpoly-gl.
- `lowpoly-world`: Ready-made outdoor worlds for the low-poly 3D Story Time with Kenji episodes, so a new episode picks its setting instead of building one.
- `mkultra`: The complete code behind "The CIA Secretly Drugged Americans… This One's Real" (Story Time with Kenji, Nov 2026; 57.33 s, 1,720 frames, 1080×1920, 30 fps).
- `phantom-time`: The complete code behind "It's Not 2026… It's 1729" (Story Time with Kenji, Nov 2026; 57.00 s, 1,710 frames, 1080×1920, 30 fps).
- `philadelphia-experiment`: The complete code behind "The Navy Made a Warship Vanish… Supposedly" (Story Time with Kenji, Nov 2026; 60.37 s, 1,811 frames, 1080×1920, 30 fps).
- `shorts-studio`: The pipeline behind the 3D-rooms Story Time with Kenji Shorts: Blender rooms rendered once, outlined cartoon characters on top, a Kokoro narrator with word-timed captions and a piano bed.
- `storytime-kit`: The flat 2D look of the Story Time with Kenji Shorts, drawn with skia-python at 1080×1920 and 30 fps.
- `storytime-music`: The Story Time with Kenji soundtrack, synthesized with numpy and scipy from no samples.
- `storytime-narrator`: The Story Time with Kenji voice: a calm American male narrator made offline with Kokoro v1.0 (int8 ONNX), using the voice am_michael at speed 1.0.
- `the-hero`: The complete code behind The Hero (Story Time with Kenji, Nov 2026; 81.93 s, 2458 frames, 1080×1920, 30 fps).
- `the-last-hour`: The complete code behind The Last Hour (Story Time with Kenji, 3D rooms; 89.13 s, 2,674 frames, 1080×1920, 30 fps), built with ../shorts-studio in the rooms of ../escape-room-set.
- `the-locksmith`: The complete code behind The Locksmith (Story Time with Kenji, Nov 2026; 77.73 s, 2332 frames, 1080×1920, 30 fps).
- `the-wax-museum`: The complete code behind The Wax Museum (Story Time with Kenji, 3D rooms; 86.97 s, 2,609 frames, 1080×1920, 30 fps), built with ../shorts-studio in the rooms of ../wax-museum-set.
- `titanic-switch`: The complete code behind "The Titanic Never Sank… Supposedly" (Story Time with Kenji, Nov 2026; 54.53 s, 1,636 frames, 1080×1920, 30 fps).
- `tunguska`: The complete code behind "Something Exploded Over Siberia… and Left No Crater" (Story Time with Kenji, Nov 2026; 65.57 s, 1,967 frames, 1080×1920, 30 fps).
- `wax-museum-set`: The 9 Blender rooms of The Wax Museum, pre-rendered at 1080×1920 for ../shorts-studio.

### shared/ (19)
- `3d-models`: 123 procedural 3D models as .glb files that Blender imports directly: a wooden marble-run kit and Marble Pop game pieces, the sets of three Marble Pop game Shorts (the Marble Jukebox …
- `cartoon-shorts`: One engine for narrated, captioned vertical cartoon Shorts (1080×1920, 30 fps) in seven looks: the motivational white bean and stick figure, and five cartoon looks with six props each.
- `gj-sounds`: Every sound GJ has sent for the Shorts, in one folder: his ElevenLabs struggle effects (creaks, grunts, moans, shouts), the low blocky groan, the eight butter-squishy crackle clips and his …
- `gj-voice`: GJ's Bricksplained narrator, offline: say.py clones the voice of GJ's own ElevenLabs reads with Pocket TTS (Kyutai's 100M-parameter model, int8 ONNX through sherpa-onnx, on the CPU), one …
- `glb-export`: Builds the repo's 3D props and saves each one as a .glb (binary glTF) in the prop's own 3d/ folder, so people can turn the models around in the props dashboard or open them in any glTF …
- `lowpoly-gl`: A small OpenGL 3.3 renderer for flat-shaded low-poly 3D scenes that runs headless on a CPU (moderngl over EGL, on Mesa's llvmpipe), at about 1 s a frame for 1080×1920 including the post …
- `minecraft-cake-bridge-wide`: A 5-second 16:9 Three.js Minecraft animation of Steve carrying a wobbling tower of 5 cakes across a 1-block oak plank bridge over a ravine, with every texture and the skin read from a …
- `minecraft-cake-bridge`: A 5-second vertical Minecraft animation in three.js: Steve carries a tower of 5 cakes across a one-block oak plank bridge over a river canyon, peeks around the cakes at the drop halfway …
- `minecraft-creeper-blast-alt`: A second take on ../minecraft-creeper-blast, built separately from the same prompt: a 13 s, 16:9 Blender (bpy 5.3, Cycles) animation of Minecraft's Steve and a creeper at sunset: the …
- `minecraft-creeper-blast`: A 13-second 16:9 Blender (bpy 5.3, Cycles) Minecraft animation: Steve stands in a blocky field at sunset, a creeper sneaks up behind him, he turns just in time, panics, builds a cobblestone …
- `minecraft-creeper-wall`: A 13.5-second 16:9 Minecraft story animation in Blender (bpy 5.3, Cycles): at sunset a creeper sneaks up behind Steve, he turns just in time, panics and slams down a cobblestone wall, the …
- `minecraft-shinobi-fight`: A 13.5-second 16:9 Minecraft ninja fight in Blender (bpy 5.3, Cycles).
- `minecraft-steve-cakes-high`: A 5-second three.js Minecraft scene: Steve carries a wobbling tower of 5 cakes across a one-block oak plank bridge over a ravine with animated water, rendered at 1920×1080 and 30 fps.
- `minecraft-steve-cakes-low`: A 5-second three.js Minecraft clip: Steve carries a stack of five cakes across a one-block oak-plank bridge over animated water, between two grass islands, with the camera following from …
- `minecraft-steve-cakes-max`: A 5-second 16:9 Minecraft animation rendered in Three.js with the game's own textures: Steve carries a stack of 5 cakes across a 1-block oak plank bridge over a ravine, the stack tips …
- `minecraft-steve-cakes`: A 5-second Three.js Minecraft animation: Steve walks across a one-block-wide oak plank bridge over a water channel, holding a stack of five cakes, with a camera that follows him from the …
- `narration-check`: Checks a narration track against its script with offline speech recognition, and finds where every phrase falls so you can cut picture to the words.
- `prompt-comparison-video`: A 16:9 "same prompt, several AI runs" comparison video built from the runs' finished clips: a title card, the test, the prompt word for word, all runs side by side, each run "with sound" …
- `stickman-style`: A bare black stick figure in a detailed, painted-looking island world, told as a "what if" survival Short: "What if you were stranded on a tiny island?", in five scenes and 14.47 s.

### stickman-stories/ (23)
- `anansi`: Anansi Buys the Stories (Fedora Fables, Dec 5 2026), in The Pearl Vase's no-outline look.
- `ballhead-3d`: The ball-head Shorts the references' way: flat-drawn ball-head people (ink faces and outlines, painted shading) standing in lit 3D sets as cut-outs, with depth of field, a moving camera and …
- `ballhead-kit`: The 3D-looking ball-head people, props, sets, word captions, music and renderer of the ball-head Shorts, drawn with skia-python at 1080×1920 and 30 fps, with no Blender and no GPU.
- `ballhead-toon`: The ball-head Shorts in the look of GJ's cheese-and-pirates reference (Dec 1, 2026), which he called "the style I want you to use".
- `blue-jackal`: The complete code behind The Blue Jackal (Fedora Fables, Dec 4 2026; 72.6 s, 33 lines, 1080×1920, 30 fps), a Panchatantra fable from India in The Pearl Vase's no-outline look.
- `castle-bees`: The complete code behind Castle Bees (Dec 1 2026; 73.6 s, 2,208 frames, 1080×1920, 30 fps).
- `channel-art`: The Sticks & Stories profile picture (800×800) and banner (2560×1440), drawn with skia-python in the channel's look (../stick-kit): stick-legged people with big round heads under warm lamp …
- `couldnt-read`: The complete code behind Couldn't Read (Sticks & Stories, Nov 2026; 85.32 s, 2559 frames, 1080×1920, 30 fps), told in the title-bar layout of the "312" reference Short.
- `giant-king`: The complete code behind The Giant King (Fedora Fables, Dec 4 2026; 74.0 s, 28 lines, 1080×1920, 30 fps), a Norse myth in The Pearl Vase's no-outline look.
- `ibycus`: The Cranes of Ibycus (Fedora Fables, Dec 6 2026), in The Pearl Vase's no-outline look.
- `lemon-king-3d`: The complete code behind The Lemon King in the 3D ball-head look (Nov 2026; 34.96 s, 1046 frames, 1080×1920, 30 fps), made with ../ballhead-3d: flat-drawn people standing in 3D sets as …
- `lemon-king`: The complete code behind The Lemon King (ball-head format demo, Nov 2026; 34.96 s, 1046 frames, 1080×1920, 30 fps), told in the second person like the reference Shorts.
- `myth-kit`: This folder is shared by the Fedora Fables myth Shorts: ../ten-suns, ../blue-jackal and ../giant-king.
- `number-301`: The complete code behind Number 301 (Sticks & Stories, Nov 2026; 81.64 s, 2449 frames, 1080×1920, 30 fps), told in the hook-card layout of the "Dead on Paper" and "Ember" reference Shorts.
- `pearl-vase`: The complete code behind The Pearl Vase (Dec 1 2026; version 2: 72.1 s, 2,161 frames, 1080×1920, 30 fps).
- `pico`: The complete code behind Pico (Sticks & Stories, Nov 2026; 84.75 s, 2542 frames, 1080×1920, 30 fps), in the hook-card layout.
- `stick-kit`: The stick-legged people, animals, lighting and set pieces of the Sticks & Stories story Shorts, drawn with skia-python at 1080×1920 and 30 fps on top of ../../kids-songs/storytime-kit.
- `ten-suns`: The complete code behind The Ten Suns (Fedora Fables, Dec 4 2026; 73.4 s, 33 lines, 1080×1920, 30 fps), a Chinese myth in The Pearl Vase's no-outline look.
- `tenali`: The Thieves Who Watered the Garden (Fedora Fables, Dec 6 2026), in The Pearl Vase's no-outline look.
- `thump-road`: The complete code behind The Thump-Thump Road (Dec 2 2026; 72.3 s, 2,169 frames, 1080×1920, 30 fps).
- `urashima`: Urashima Taro (Fedora Fables, Dec 5 2026), in The Pearl Vase's no-outline look.
- `wawel`: The Dragon Under the Hill (Fedora Fables, Dec 6 2026), in The Pearl Vase's no-outline look.
- `weinsberg`: The Women of Weinsberg (Fedora Fables, Dec 5 2026), in The Pearl Vase's no-outline look.
<!-- index:end -->

## Rules for props
- **Layout:** `<channel>/<prop-name>/`, lowercase with dashes. Each prop folder holds:
  - runnable code with a settings block at the top, holding the shipped values
  - `style.json`
  - `README.md`
  - `preview.png`
  - `assets/`, only if needed
  - `3d/`, only for 3D props: `.glb` models made with `shared/glb-export`
- **README sections:** a summary, the preview image, `**Used in:**` (with what was verified), `## Files`, `## Reuse`, `## Gotchas`, `## What it can't do`, `## Dependencies (tested)`.
- **`docs/`** is the people's dashboard on GitHub Pages. It reads the repo live, so skip it while working and don't edit it when adding props.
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

## Autopilot
`autopilot/` runs Marble Pop 3D and Bricksplained by itself: twice a day `.github/workflows/autopilot.yml` makes a batch of 7 Marble Pop Shorts with Claude Code (mostly staircase variations, each with its own song, tiles, tile shape, colour, orientation and camera; plus popular repeats and a new explainer), and each morning a report and one Bricksplained Short, into a review queue of draft releases that the owners approve in Nova's Autopilot app (or that it uploads by itself, a set time apart, for a channel on Autopilot). Each channel's **Make on schedule** switch in Nova turns its scheduled Shorts off. See `autopilot/README.md`. When Autopilot runs you, follow `autopilot/brief/` along with this file.

## Skills in this repo
`.claude/skills/` holds skills that load once a session attaches this repo:
- `wildlore-episode`: the full Wildlore workflow, from script and voice to shots, sound, review, thumbnail, title and description.
- `add-props-to-repo`: packaging reusable props from a finished video and opening a PR.
- `cartoon-short`: a narrated cartoon Short from `shared/cartoon-shorts`, in any of its looks (lit bean, stick, what-if, palace, castle, desert, pill).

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
