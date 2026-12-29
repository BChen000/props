# marble-funnel-drain (game template)

The complete code behind the Marble Pop Short **"Last Marble Left WINS 🕳️ Pick Your Color"** (Nov 2026; 30.8 s, 924 frames, 1080×1920, 30 fps), a glossy 3D marble drain rendered on the CPU with no Blender and no GPU. The episode plays out like this:
- 0–1.4 s: a low close-up as 480 chrome marbles flood across a lacquered hardwood board, in slow motion.
- By 3.2 s the camera has pulled back to an angled overview. The flood sweeps down the left side, along the bottom and up into a spiral around a funnel with a hole in the middle.
- 7–12 s: the camera swoops down to a low close-up with depth of field. The four coloured marbles (red, blue, green, yellow) roll past in focus, in slow motion.
- 12–21 s: a slow push-in as the disk drains and shrinks to a ring of marbles circling the rim. Yellow drops out at 18.0 s.
- 22–29.6 s: a close-up at the hole in slow motion. Red drops at 26.3 s, then blue at 27.5 s, and green, the last marble on the board, wins at 29.3 s. A chime plays for each colour that drops out, and a short arpeggio for the winner.
- The camera then glides back to the opening shot over the empty board, so frame 0 follows the last frame seamlessly.

**Marble Olympics Grand Final** (`EPISODE=olympics500`, Nov 2026, for the 500-subscriber special in `../marble-olympics`; 30.77 s, 923 frames): 500 marbles instead of 480, one per subscriber, in red, blue, green and yellow teams of 125. The race is seed 12 of the 500-marble seeds 1–26, recorded in `assets/drain500_seed12.npz`. The last three marbles drain at 21.81, 22.77 and 24.70 s, so the last two circle the hole for almost 2 s. `TEAM_SEED` 18 leaves the finalists even, 5/5/5 at 17 s and 3/3/3 when the camera arrives. Green goes out at 15.8 s, then red, then yellow, and blue wins at 29.27 s video. Its sims and renders go to `build/olympics500/`. It rendered in 18.0 minutes on a 2-core session.

The physics really decides the order the marbles drain in. Every marble is identical; the colours are given afterwards, from the drain order (see **Gotchas**).

![preview](preview.png)

**Used in:** the "Last Marble Left WINS" Short made for Marble Pop (Nov 2026, delivered as `last_marble_wins_v3.mp4`). Verified on a 2-core cloud session, running from this folder:
- `python sim.py --compare` re-simulates seed 3 and gets arrays bit-identical to `assets/drain_seed3.npz` (positions, states, events, drain times).
- `--stills 0,300,600,720` (opening, low close-up, push-in, finale) match the frames rendered for the delivered video pixel for pixel, and match the delivered mp4 itself to 41–43 dB PSNR (H.264 noise).
- `--thumb-only` matches the delivered thumbnail pixel for pixel. `audio.py` reproduces the delivered soundtrack WAV sample for sample.
- `python make_video.py --max-frames 60` builds a 2-second test video end to end (two workers, concat, soundtrack, mux).
- `python make_video.py` with the shipped settings rebuilt `build/marble_funnel_drain.mp4` byte-identical to the delivered file (same MD5 for the whole file, 82,965,910 bytes) in 18.9 minutes, and `build/thumbnail.jpg` byte-identical to the delivered thumbnail.

**Episode 2** (`EPISODE=ep2`, Nov 2026, delivered as `last_marble_wins_ep2.mp4`; 29.6 s, 888 frames, −14.0 LUFS): the race of seed 7. Green drops out 4th at 18.0 s, then in the finale yellow (26.2 s), red (27.2 s) and blue, the winner (28.1 s). The video was rendered in 18.5 minutes from a copy of this folder with the same settings. In this folder, verified on the same 2-core session:
- `EPISODE=ep2 python sim.py --compare` re-simulates seed 7 bit-identical to `assets/drain_seed7.npz`.
- `--info` gives the same places and times, and `--stills 0,300,760` and `--thumb-only` match the delivered video's frames and thumbnail pixel for pixel. `audio.py` reproduces its soundtrack WAV sample for sample.
- Without `EPISODE`, `--info` still describes episode 1 exactly as before.

**Episode 2 in team colours** (`EPISODE=ep2-teams`, delivered as `last_marble_wins_ep2_colors.mp4`; 29.6 s, 888 frames, −14.0 LUFS) is GJ's follow-up: the same race, but all 480 marbles are red, blue, yellow or green, 120 each, and a colour is out when its last marble drops (`TEAM_COLOURS`). Green goes at 18.0 s, then yellow (26.2 s) and red (27.2 s), and blue's last marble wins (28.1 s). It rendered in 20.6 minutes from a copy of this folder. In this folder, `--info`, `--stills 0,300,760`, `--thumb-only` and `audio.py` match it exactly, and episode 2's stills and thumbnail are unchanged by the team-colour code.

**Episode 3** (`EPISODE=ep3`, Nov 2026, delivered as `last_color_left_wins_ep3.mp4`; 31.6 s, 947 frames, −14.0 LUFS): another team-colour Short, in new colours so it doesn't look like episode 2. The teams are purple, orange, pink and cyan, and the race is seed 30. `pick_race.py races` chose it from seeds 1–40, and `pick_race.py teams` chose `TEAM_SEED` 19 for a neck-and-neck finish. Pink goes out at 18.0 s, then cyan (26.8 s) and orange (28.3 s), and purple wins (30.1 s).
- It was rendered from this folder in 17.7 minutes.
- This race's soundtrack is quieter (−15.4 LUFS at the shipped level), so the episode sets `VOLUME_DB` to −1.1 dB. The delivered file was re-muxed at that level with `make_video.py`'s own mux command.
- `sim.py --compare` re-simulates seed 30 bit-identical to `assets/drain_seed30.npz`.
- Episodes 1, 2 and 2-teams still give the same places with `--info`.

**Episode 4** (`EPISODE=ep4`, Nov 28 2026, delivered as `last_color_left_wins_ep4.mp4`; 30.8 s, 924 frames, −14.1 LUFS) has eight teams of 60 instead of four, in all eight `PALETTE` colours, so colours keep dropping out through the push-in. The race is seed 26: `pick_race.py races 1-28` passed it with the last three marbles 1.17 s apart and 19 marbles still in play at 17 s. Places 5–8 come from the new `MORE_OUT_AT` list, and each is the marble draining closest to its time, the way `FOURTH_OUT_AT` works for 4th. With equal teams, the n-th colour from the bottom needs 60 marbles drained by its own drop, so the drops are at 7.5 s (8th), 9.0, 10.4, 11.8 and 13.2 s (4th). `TEAM_SEED` 9 (from `pick_race.py teams 1-30`) gives a 7/5/7 crowd at 17 s and 3/3/3 when the camera reaches the hole. Pink drops out at 8.8 s (video), then yellow, cyan, red and purple by 16.1 s, green at 26.0 s and orange at 27.6 s, and blue wins at 29.3 s. `LOSER_BELLS` gained notes for 5th to 8th; 2nd to 4th keep theirs.
- Verified on a 2-core cloud session: all eight teams have 60 marbles, stills 0, 270, 470, 700 and 860 were looked at before the full render, and the full render took 32.9 minutes while three other renders shared the CPU.
- Without `MORE_OUT_AT`, episode 1's `--info` (places, marbles and times) is the same as before this change.
- To make it reproducible, the race ships in `assets/drain_seed26.npz`.

**Episode 5, Red vs Green** (`EPISODE=ep5`, Nov 28 2026, delivered as `last_color_left_wins_ep5.mp4`; 31.9 s, 957 frames, −14.0 LUFS) is a two-team duel for Christmas: `PLACES` has just two colours, so `TEAM_COLOURS` splits all 480 marbles into 240 red and 240 green, and the runner-up's colour is out when its last marble drops. The race is seed 44, the best of `pick_race.py races 31-62` for a crowd: the last three marbles drain at 23.16, 24.49 and 26.13 s, with 20 marbles left at 17 s and 10 when the camera reaches the hole. `pick_race.py teams 1-40` chose `TEAM_SEED` 2: 10/10 at 17 s, 5/5 when the camera reaches the hole, and the last nine marbles alternate R R G R G R G R G, so the finale is a one-on-one at the hole. Red's last marble drops at 28.09 s (video) and green wins at 30.43 s.
- The camera keys and speed points are computed in `episodes/ep5.py` from the race's last drains (`_T3`, `_T1`), the same way episodes 1 and 3 were timed by hand: the camera reaches the hole 2.91 s before the third-last drop and holds until 0.21 s after the last.
- Verified on a 2-core cloud session: stills 0, 280, 470, 700, 860 and 915 were looked at before the full render, which took 17.7 minutes. The soundtrack is quieter than episode 1's, so the episode sets `VOLUME_DB` to −1.8 dB; the delivered file was re-muxed at that level with `make_video.py`'s own mux command and measures −14.0 LUFS.
- `EPISODE=ep5 python3 sim.py --compare` re-simulates seed 44 identical to the shipped `assets/drain_seed44.npz`.

**Episode 6, 480 colours** (`EPISODE=ep6`, Dec 13 2026, delivered as `last_color_left_wins_ep6_rainbow.mp4`; 30.17 s, 905 frames, −14.1 LUFS): GJ asked for the 136K-view format "but dont just have a few colors but make like 100s of different colors". `RAINBOW_COLOURS` gives every marble its own colour (`timeline.rainbow`: hues spread by the golden angle in four tiers, vivid, pastel, deep and soft, shuffled by `RAINBOW_SEED`), so the last marble left wins. The race is seed 46, the best of `pick_race.py races 45-58`: the last three marbles drain at 21.45, 22.73 and 24.13 s, with 15 marbles left at 17 s. The four place marbles still chime as they drop. Rendered in 36 min while other renders shared the cores; stills 20, 250, 320, 700 and 860 were looked at first, and the soundtrack was raised 0.7 dB to −14.1 LUFS. The race ships in `assets/drain_seed46.npz`; without `RAINBOW_COLOURS` nothing changes.

**Episode 7, 480 glass marbles** (`EPISODE=ep7-glass`, Dec 14 2026, delivered as `last_color_left_wins_ep7_glass.mp4`): GJ asked for "another one like this style but make it glass marbles". Like episode 6, every marble has its own colour (`RAINBOW_COLOURS`, `RAINBOW_SEED` 2) and the last marble left wins, but `GLASS_MARBLES` makes every marble tinted glass:
- Each ray that hits a marble splits into a Fresnel reflection and a refracted ray (index 1.5). The refracted ray crosses the marble, is tinted by the length of its path (Beer's law, so the rims are paler than the middle), and leaves the far side into the neighbours, the floor or the studio. The board and the other marbles show through each marble, upside down.
- Neighbours seen in a reflection, and marbles reflected in the lacquer, are glass too. A glass marble casts a lighter shadow tinted by its colour, with a small spot of focused, coloured light in the middle. The shadow map now has three channels (`dyn_maps` takes `bcol`).
- The settings are in `GLASS` in `settings.py`: `ior`, `tint_min`, `shadow`, `caustic`, `caustic_r`, `floor_refl` and `scatter`.
- The race is seed 60 from `pick_race.py races 59-74`: 17 marbles left at 17 s and 10 when the camera reaches the hole. 3rd place drains at 22.49 s and 2nd 0.70 s later; the last two then circle the hole alone for 2.67 s before the winner drops at 25.86 s (video 30.48 s). It ships in `assets/drain_seed60.npz`. The finale is timed as in episodes 5 and 6.
- Verified on a 2-core cloud session: stills 20, 150, 290, 560, 700 and 850 were looked at before the full render. The first stills showed the marbles' reflections in the lacquer as bright coloured discs, so `floor_refl` turned them down to 0.35, and the focused light was made smaller (`caustic_r` 0.16). The full render took 20.3 minutes (31.97 s, 959 frames). Its soundtrack measured −15.4 LUFS at the shipped level, so the episode sets `VOLUME_DB` to −1.1 dB; the delivered file was re-muxed at that level with `make_video.py`'s own mux command and measures −14.0 LUFS. With the glass code in place, `EPISODE=ep6 --stills 320` is pixel-identical to the one from the code before it.

**Episode 8, 480 cat's-eye marbles** (`EPISODE=ep8-catseye`, Dec 15 2026, delivered as `last_marble_wins_ep8_catseye.mp4`): GJ asked for "another with cats eye marble in the center". Every marble is clear glass with a cat's eye in its middle (`CATS_EYE`, on top of `GLASS_MARBLES` and `RAINBOW_COLOURS`), and the cores tumble as the marbles roll:
- **The core:** four blades (six in a fifth of the marbles) run along the marble's own axis, twisted, curled and tapering to a point. `render.cats_eye()` steps along the refracted ray inside the blades' ellipsoid and finds each crossing from a sign change, in eight finer steps near the axis, where a whole step could jump over two blades. The refraction magnifies the core as real glass does. Neighbours seen through or in a marble show their cores too; in the lacquer a core is a soft patch of colour.
- **Colours:** a vivid hue per marble, and for the second set of blades the same colour, a hue across the wheel, a neighbouring hue or white (`timeline.cats_eyes()`).
- **Rolling:** `timeline.roll_poses()` turns every marble without slipping along its recorded path and stores its pose 120 times a second.
- The settings are in `CATSEYE` in `settings.py`: `body`, `radius`, `half`, `twist`, `curl`, `gain` and `seed`. A `radius` of 0.74 filled the whole marble and read as a swirl marble; 0.46 leaves clear glass around the core. Keep blade counts even (an odd count would show a false blade where the angle wraps).
- The board is a lighter honey oak (`EARLY`, `LATE`, and the new `PORE` for the wood's dark pores), and `CLOSE` has less blur so the cores read.
- The race is seed 77 from `pick_race.py races 61-84`: the last three marbles drain at 22.74, 23.83 and 24.90 s, with 18 left at 17 s and 7 when the camera reaches the hole. It ships in `assets/drain_seed77.npz`.
- `Renderer.frame()` takes the poses as `cats=` (`Episode.cats_at(t)`); without it nothing changes. With this code `EPISODE=ep7-glass --stills 320` is identical to the one from the code before it.
- Verified on a 2-core cloud session: stills 20, 160, 290, 620 and 800 were looked at before the full render, and contact sheets of the finished mp4 after it. 30.43 s, 913 frames, −14.3 LUFS. The render took 37 min while other renders shared the cores; the slow-motion close-up is the slow part, at about 10 s a frame, so set `SPLIT_AT` earlier (about 300) to keep both workers busy.

**Episode 9, one gold marble** (`EPISODE=ep9-gold`, Dec 15 2026, delivered as `last_marble_wins_ep9_gold.mp4`): GJ said "make 3 more", and this one gives viewers a single marble to follow. 479 marbles are purple, one is solid gold, and the question is whether gold is the last one left (it is):
- **The race** is seed 169, the best of seeds 85 to 190 for this idea: the last marble out is number 0, the very first one through the opening shot, so gold leads the flood on frame 1. The last three drain at 22.25, 23.00 and 24.10 s. It ships in `assets/drain_seed169.npz`.
- **`GOLD_ONE`** in `settings.py` (off by default): `place` picks which finisher is gold (2 would make it lose by one), `crowd` the others' colour, `vary` their spread in brightness, `halo` the glow. Gold is `btype` -1 in `render.py`: a tinted mirror over some of its own colour. The glow marks it in the wide shots and fades out close up, where it fogged the neighbours.
- **`follow=(dx, dy, dz)`** in a shot makes the camera track the gold marble; the close-up uses it along the near edge of the swirl. The opening plays at 0.32 speed so gold is on screen long enough to be noticed.
- `SPLIT_AT` is 350, which splits the slow close-up between the two workers.
- YouTube copy: "Will the GOLD Marble Be Last? 👑" / "One gold marble. 479 purple ones. Don't lose it! 👀" / "Do you think gold makes it to the end? Comment YES or NO 👇" / "Made with a 3D physics simulation" / "#marbles #lastmarble #satisfying #simulation #3danimation". Don't give the ending away in the copy.
- Verified on a 2-core cloud session: stills 0, 20, 200, 350, 600 and 800 were looked at before the full render (25 minutes, part of it shared with another render), then contact sheets of the finished file: 30.2 s, 906 frames, −14.9 LUFS. Gold's glow first fogged the close-ups, so `halo` fades as the marble gets bigger on screen. Stills 320 and 760 of `ep7-glass` and `ep8-catseye` are identical to the ones from the code before `GOLD_ONE`.

**Episode 10, 1,000 marbles in 1,000 colours** (`EPISODE=ep10-1000`, Dec 17 2026, delivered as `last_marble_wins_ep10_1000.mp4`): GJ asked for "another variation of this style" and sent episode 6 (480 shiny marbles, every one its own colour, 184K views). This is the same marbles, wood and shots with about twice as many marbles:
- **A bigger crowd needs a bigger board**, so two things moved from constants into settings: `WORLD` (the area the board's height and wood maps cover) and `GRID` (the simulation's neighbour grid). Their defaults are the old values.
- **The hole is 2.7** instead of 2.2, so 1,000 marbles drain in the same 24 seconds. The marbles pour in through a wider, longer funnel for 4.2 s, and the camera stands further back (`MAIN` 178).
- **The race** is seed 3 of 1 to 18: the last three drain at 20.80, 22.30 and 23.83 s, with 22 marbles left when the camera reaches the hole. It ships in `assets/drain1000_seed3.npz` (15.7 MB).
- YouTube copy: "Last Marble Left with 1,000 Colors 🌈" / "1,000 marbles. 1,000 colors. Only one can be last 👀" / "Pick your color in the comments 🔴🟠🟡🟢🔵🟣" / "Made with a 3D physics simulation" / "#marbles #lastmarble #satisfying #simulation #3danimation".
- Verified on a 2-core cloud session: eight stills were looked at before the full render (26.4 minutes while drafts of other videos shared the cores), then a contact sheet of the finished file: 30.27 s, 908 frames, −14.0 LUFS. Stills 200 and 600 of `ep6` and `ep8-catseye` are byte-identical with the code before and after this change.

**Episodes 11, 12 and 13** (Dec 23 2026): GJ asked for "the marbles spiraling into a hole, make 3 of those", with a few variables changed in each.
- `EPISODE=ep11-candy`: six candy colours (`LILAC`, `MINT`, `BUBBLEGUM`, `SKY`, `LEMON`, `PEACH`), 80 marbles each, on a **pink board** (`LOOK` `EARLY` and `LATE`). Seed 212, `TEAM_SEED` 24. YouTube: "Last Color Left WINS 🍬 Candy Edition".
- `EPISODE=ep12-metal`: gold, silver, rose gold and blue titanium, 120 each, as **polished metal** (`METAL_MARBLES`: a mirror tinted by the marble's colour) on an **emerald board**, spiralling **the other way** (`MIRROR`) and seen from an angle. Seed 209, `TEAM_SEED` 17. YouTube: "Last Metal Left WINS 🥇 Gold, Silver, Rose or Blue?".
- `EPISODE=ep13-ribbon`: 600 marbles whose colours follow the order they pour in (`RAINBOW_ORDER`), so the flood is a **rainbow ribbon** round the hole, on a cream board seen from higher up. Hole 2.4, seed 3 of 1–16 (`assets/drain600_seed3.npz`). YouTube: "600 Marbles Make a RAINBOW 🌈 Last One Left WINS".
- Verified on a 2-core cloud session: stills were looked at before the renders (about 16 min each), then eight frames of each finished file: 29.8, 31.0 and 32.1 s, about −14 LUFS. Stills of `ep6` and `ep9-gold` are identical with the code before and after. Nobody has listened to the soundtracks yet.

**Episodes 14, 15 and 16** (Dec 25 2026): GJ asked for "3 spirals" with new gimmicks.
- `EPISODE=ep14-glow`: **lights out**. Six neon colours, 80 marbles each, glow on a midnight-blue board and throw their colour on it (`GLOW_MARBLES`, `GLOW`), seen low and from the side. Seed 231. YouTube: "Last Color GLOWING Wins 🌟 Pick Your Color".
- `EPISODE=ep15-infected`: **one infected marble**. 479 rainbow marbles (`healthy="rainbow"`: no greens, no dark ones) and one glowing green one; every touch can pass it on (`INFECT`: who starts, a seed, how long until a marble can infect others, the rate). `timeline.contacts()` finds the touches and `spread()` runs the infection, so the colours change with the race but never the race itself. 24 % are green at 8 s, 60 % at 12 s and 85 % at 17 s, and the last marble left is a healthy one, always hot pink. Seed 245, indigo board, seen from straight above. YouTube: "1 Green Marble Infects 479 Rainbow Marbles 😱 Who Survives?".
- Both were redone on Dec 29 2026, when GJ said they had to be (he didn't say why). In the first cut the glow marbles read as plastic, and the healthy marbles were all white and looked grey. A glow needs a hot core (`core`, `tight`), coloured pools of light on the board (`light`) and a bloom with a wide haze (`LOOK["WIDE"]`). `GLOW["cap"]` levels the light off where hundreds sit together, or the board bleaches white.
- `EPISODE=ep16-beach`: **beach balls** (`BEACH_BALLS`): every ball its own colour with white panels, so you can see them turn as they roll, on a turquoise board, with a camera that walks round the swirl. Seed 246. YouTube: "Last Beach Ball Left WINS 🏖️ Pick Your Color".
- Verified on a 2-core cloud session: about 17 min for `ep16-beach` alone, and 23 to 27 min for the other two while a second render shared the cores. Contact sheets of the finished files were looked at: 30.4, 30.7 and 28.5 s, −14.0 to −14.1 LUFS. One still each of `ep6` and `ep9-gold` is pixel-identical to the one from the code before. Nobody has listened to the soundtracks yet.
- Fixed along the way: `ep14-glow`'s board lit up again when the last marble fell (its ending was rendered again and spliced in), and a relative `BUILD_DIR` broke the final join (it's made absolute now).

## Files
| file | what |
|---|---|
| `settings.py` | **every setting**: physics and board, colours and how they're picked, look (lights, wood, exposure), camera shots and keys, slow motion, thumbnail, encoding |
| `sim.py` | deterministic physics (numba): soft-sphere marbles rolling on the board's height field, invisible rounded walls, the hole; writes positions at 120 Hz plus every impact for the sound |
| `render.py` | the renderer (numba): board ray-cast with a glossy lacquer that reflects the marbles, ray-traced chrome, metallic or glass marbles, soft shadows, motion blur, depth of field, bloom, ACES tone map |
| `timeline.py` | sim time ↔ video time (eased slow motion), the camera path between shots, marble positions per frame, which marbles get colours |
| `audio.py` | the soundtrack, synthesized from the simulation's impacts and drops: steel clicks, rolling noise, drops into the hole, whooshes on camera moves, chimes |
| `make_video.py` | the whole pipeline: frames in 2 workers → soundtrack → mux → thumbnail; also `--stills`, `--thumb-only`, `--info`, `--where`, `--max-frames`, `--style` |
| `assets/drain_seed3.npz` | the recorded race for seed 3 (6.8 MB), so it replays identically on any machine |
| `episodes/ep2.py` | episode 2 (`EPISODE=ep2`): only the settings that differ from episode 1 |
| `episodes/ep2-teams.py` | episode 2 in team colours (`EPISODE=ep2-teams`): ep2 plus `TEAM_COLOURS` |
| `assets/drain_seed7.npz` | the recorded race for seed 7, used by episode 2 (6.7 MB) |
| `episodes/ep3.py` | episode 3 (`EPISODE=ep3`): seed 30 in purple, orange, pink and cyan teams, purple wins |
| `assets/drain_seed30.npz` | the recorded race for seed 30, used by episode 3 (6.8 MB) |
| `episodes/ep4.py` | episode 4 (`EPISODE=ep4`): seed 26 with eight teams of 60 (all eight colours), blue wins |
| `assets/drain_seed26.npz` | the recorded race for seed 26, used by episode 4 |
| `episodes/olympics500.py` | the Marble Olympics Grand Final (`EPISODE=olympics500`): 500 marbles, seed 12, blue wins |
| `assets/drain500_seed12.npz` | the recorded 500-marble race for seed 12, used by the Olympics final (7.0 MB) |
| `episodes/ep5.py` | episode 5 (`EPISODE=ep5`): seed 44 as Red vs Green, two teams of 240, green wins; camera timing computed from the race |
| `assets/drain_seed44.npz` | the recorded race for seed 44, used by episode 5 |
| `episodes/ep7-glass.py` | episode 7 (`EPISODE=ep7-glass`): seed 60, 480 colours, every marble tinted glass |
| `assets/drain_seed60.npz` | the recorded race for seed 60, used by episode 7 |
| `episodes/ep8-catseye.py` | episode 8 (`EPISODE=ep8-catseye`): seed 77, clear glass marbles with cat's eyes inside |
| `assets/drain_seed77.npz` | the recorded race for seed 77, used by episode 8 |
| `episodes/ep9-gold.py` | episode 9 (`EPISODE=ep9-gold`): seed 169, one gold marble in a purple crowd |
| `assets/drain_seed169.npz` | the recorded race for seed 169, used by episode 9 |
| `episodes/ep10-1000.py` | episode 10 (`EPISODE=ep10-1000`): 1,000 marbles in 1,000 colours on a bigger board |
| `assets/drain1000_seed3.npz` | the recorded 1,000-marble race for seed 3, used by episode 10 |
| `pick_race.py` | ranks seeds for a new race (`races 1-40`) and team colourings for an episode (`teams 1-40`) |
| `style.json` | every value plus the episode facts (frames, places, out times), camera moves and the YouTube copy |
| `preview.png` | six moments: opening close-up, overview, low close-up, push-in, finale, last two |

## Reuse
```bash
./setup.sh ball-sims            # or: pip install numpy scipy numba opencv-python pillow (plus ffmpeg)
python3 make_video.py --info    # length, camera keys, when each colour drops out
python3 make_video.py --stills 0,300,600,720
python3 make_video.py           # -> build/marble_funnel_drain.mp4 + build/thumbnail.png/.jpg
EPISODE=ep2 python3 make_video.py   # episode 2 -> build/last_marble_wins_ep2.mp4 (use BUILD_DIR to keep both thumbnails)
EPISODE=ep3 python3 make_video.py   # episode 3 -> build/last_marble_wins_ep3.mp4
EPISODE=ep4 python3 make_video.py   # episode 4, eight teams -> build/last_color_left_wins_ep4.mp4
EPISODE=ep5 python3 make_video.py   # episode 5, Red vs Green -> build/last_color_left_wins_ep5.mp4
python3 pick_race.py races 1-40     # simulate and rank races for a new episode
EPISODE=ep3 python3 pick_race.py teams 1-40   # rank team colourings of an episode's race
```
A full build takes about 19 minutes on a 2-core cloud session. A fresh clone adds about 20 s to build the board's world maps, which are then cached in `build/cache/`. The slowest frames are the low close-up (about 3–5 s each); overview frames with a still camera take about 1 s.

**A new episode:** copy `episodes/ep2.py` to `episodes/<name>.py`, change it as below, and run everything with `EPISODE=<name>`. The episode file runs at the end of `settings.py`, so it only reassigns what differs.
1. Pick a new race: `python3 pick_race.py races 1-40` simulates any seed not yet in `build/` (about 10 s each) and ranks them. A good finale has the last three marbles dropping about a second apart, not together, and several marbles still circling the rim when the camera arrives; rows marked `*` pass. Then set `SEED` in the episode file. (The seeds in `assets/` are taken.)
2. Change `PLACES` for other colours or another order (up to all eight, with a sim time per extra place in `MORE_OUT_AT`): `PALETTE` has red, blue, green and yellow (episodes 1 and 2) and purple, orange, pink and cyan (episode 3). 4th place is the marble draining closest to `FOURTH_OUT_AT`; pick a time in the overview so that elimination is visible. For every marble in a team colour, set `TEAM_COLOURS = True` and pick a `TEAM_SEED` with `EPISODE=<name> python3 pick_race.py teams 1-40`: it prints how many marbles each finalist colour has left at 17 s, when the camera reaches the hole and 3 s before the end.
3. Aim the shots: `--where 7.8` prints where the coloured marbles are at a sim time. Move `SHOTS["CLOSE"]` (and the `KEYS` around it) to where they roll past, and point `THUMB` at a moment with several colours close together.
4. Move the finale with the race: `--info` prints when each colour drops out. Shift the last four `KEYS`, the `SPEED` points from 19.2 s on, and `T_END` so the camera reaches the hole about 2.9 s before 3rd place drops and holds until about 0.2 s after the winner drops, as in episode 1.
5. Render `--stills` of the busiest moments, then the full video (until the race is in `assets/`, add `USE_RECORDED_SIM=0`). To keep the race reproducible, copy `build/sim_seed<n>.npz` to `assets/drain_seed<n>.npz`.
6. Copy (Marble Pop style, see the repo's `CLAUDE.md`): title `Last Marble Left WINS 🕳️ Pick Your Color`; description `480 marbles swirl into one hole. The last color left wins!` / `Pick your color in the comments 🔴🔵🟢🟡` / `Made with a 3D physics simulation` / `#marbles #satisfying #3d #pickyourcolor #whowillwin`. The thumbnail has no text.

## Gotchas
- **The colours are assigned after the simulation.** The winner is whichever marble happens to drain last, 2nd and 3rd are the two before it, and 4th is picked by time. The race itself is real physics with identical marbles. With `TEAM_COLOURS`, each of those four is its team's last marble: a team's other marbles are drawn only from marbles that drain before it, so 4th place's team is all early drainers.
- **Team colours keep the render time.** With `TEAM_COLOURS`, coloured marbles blurred by more than 7 px take the same shortcut as chrome ones (see the depth-of-field gotcha), so the all-colour episode rendered in 20.6 minutes against 18.5 for the four-colour one.
- **Re-simulating on another machine can give a different race.** The sim is chaotic and numba's floating point can differ between CPUs. That's why the recorded race ships in `assets/` and is used by default (`USE_RECORDED_SIM=1`).
- **The finale depends on friction.** With `crr=8, gam=0.2` and a 2.05 hole, the last 20 marbles drop within 0.4 s and you can't see who's last. The shipped `crr=4, gam=0.15, RH=2.2` leaves about 40 marbles circling the rim and dropping one by one. Much lower friction (`crr=3, gam=0.1`) leaves stragglers orbiting for 15 s.
- **The hole is drawn smaller than the physics hole** (`LOOK["RH"]=2.05` vs `SIM["RH"]=2.2`). These are the shipped values, kept so the video reproduces; for a new video set them equal, as `episodes/ep2.py` does.
- **`--style` describes the selected episode.** It rewrites `style.json` from whatever `EPISODE` is set, so run it without `EPISODE` to keep the shipped description.
- **Keep the spawn band out of every shot.** Marbles appear at y 52.5–55.5; a shot that sees past y ≈ 51 on the board shows them popping in. The walls are invisible, so shots also shouldn't look past the board's edges, where no marble ever goes.
- **Camera elevation 29° or more.** The board ray-cast assumes rays steeper than the board's slopes, and grazing views can glitch at the funnel rim. Keep the top edge of the frame below the horizon too.
- **Depth of field cheats on blurry marbles.** Chrome marbles blurred by more than 7 px skip neighbour reflections and motion blur. That's invisible under the blur and roughly halves the close-up render time.
- **The opening is the loop point.** The last key must be the first shot (`OPEN`), and `T0` should be when the first marbles reach that shot's top edge. Then frame 0 continues the last frame.
- Don't commit `build/`: it holds the cache, stills, segments, the WAV and the mp4.

## What it can't do
- There's no on-screen text, winner card or end screen; this format has none. Use `../thumbnail-title` or `../winner-card` if you want them.
- One board shape with one hole. Marbles can't leave the surface (no jumps or ramps) except by falling into the hole.
- Glass marbles (`GLASS_MARBLES`) are all-or-nothing, and a glass marble's refracted ray sees its neighbours as glass only one bounce deep: the scene behind a second marble is traced straight through it, without bending.
- The camera can't roll or shake, and a held shot can't drift (the board ray-cast is cached only while the camera is still; a moving camera costs about 1 s more per frame).
- The board is only lit by the fixed studio set-up in `LOOK`: one key softbox, one fill strip and two accent strips.

## Dependencies (tested)
- Python 3.13.18, numpy 2.5.3, scipy 1.18.1, numba 0.68.1, opencv-python 5.0.0, Pillow 12.3.0
- ffmpeg 6.1.1 with libx264 and the built-in AAC encoder
- Linux x86-64, 2 cores
