# marble-red-light-green-light (game template)

One command for a Marble Red Light, Green Light Short: six marbles in six felt lanes roll toward a checkered finish while a big traffic light at the far end is green, and must freeze when it turns red. A marble still rolling once the others have stopped is caught: it flashes red, a buzzer goes off and it whooshes all the way back to its start pad. The first marble over the line wins. Jingle Bells plays only on green, and the frame's edges blush red on red. No words on screen: the light, the sounds and the flashes tell it. It renders on the CPU with `../marble-raytrace-kit`, with no Blender and no GPU.

`EPISODE=mountain-king` is episode 2, made to vary the format: eight marbles on a rainbow board at night (each lane felted in a dark shade of its marble's colour), white rails that glow green or red with the light, a start gantry over the finish with five round lamps that light up red one by one before the first green (F1 style, with a beep each), a closer camera, and In the Hall of the Mountain King, which gets faster every green. Pink is caught in round 1 and sent home, then comes back to win.

`EPISODE=yellow-light` is episode 3, "Red Light, Green Light… But There's a Yellow Light": a traffic light with three lamps, red, yellow and green. Yellow means slow down: the careful marbles brake to a crawl and the music (Camptown Races) drops to half speed; the rushers speed up to beat the red, can't stop in time and go back to the start. Round 2 has no yellow at all (a surprise red). Purple, who always slows down, wins by about 1.7 radii over Orange, who rushed the first yellow and was sent home. A cherry board with forest-green felt, six new marble colours (pink, blue, lime, orange, purple, teal) and a mint studio.

![preview](preview.png)

**Used in:** "Marble Red Light, Green Light 🚦 Who Makes It?" (Marble Pop experiment, Dec 2 2026; 26.43 s, 793 frames, 1080×1920, 30 fps, −13.0 LUFS, −1.2 dBFS peak; Blue is caught in round 1, Purple and Orange in round 3, Red while leading in round 4 and Green one roll from the line in round 5, so Yellow, never caught, wins). Verified on a 2-core cloud session, from a fresh clone of this branch:
- `python3 make_video.py --stills 40,440,700` path-traced the set, built the timeline, the marble lighting and the soundtrack, and made the stills in 170 s. The traced set, timeline, marble paths, marble lighting and soundtrack (the shipped one, with the three start beeps) are byte-identical to the shipped render's, and the three stills are pixel-identical to the same frames from it.
- The mesh is byte-identical to the one the video was traced from (the part marks added since don't change it).
- `python3 make_video.py` with the set cached took 104 s for the 793 frames in two workers, the mux and the thumbnail. Its decoded video and audio are identical to the shipped file's (same MD5), and its thumbnail is the shipped one, pixel for pixel.
- `python3 timeline.py` prints the rounds: who's caught where, and every marble's progress at the end of each green.
- The board and the light are also 3D models for games: `red_light_green_light` and `traffic_light` in `../../shared/3d-models`, built from this `scene.py`.

**Also used in:** "Red Light, Green Light… But It Gets Faster 🚦" (`EPISODE=mountain-king`, Marble Pop, made Dec 5 2026; 27.6 s, 828 frames, 1080×1920, 30 fps, −13.1 LUFS; Pink is caught in round 1, Orange and Teal in round 3, Blue while leading in round 4 (a 0.9 s green) and Yellow one roll from the line in round 5; Pink wins the last dash by almost a marble's width). Verified on a 2-core cloud session:
- `EPISODE=mountain-king python3 make_video.py` path-traced the set, built the timeline, marble lighting and soundtrack, rendered the 828 frames in two workers, muxed and made the thumbnail (frame 601, Yellow caught near the finish) in 5 min 0 s.
- With `EPISODE` unset, the episode-1 mesh and timeline are byte-identical to what they were before episode 2 was added (mesh SHA-256 prefix `8fa221d0b733b244`, `timeline.json` MD5 `33f6e83e5528d750e15830a2f486275d`).
- Episode 2's set is also a 3D model: `3d/red-light-green-light-2.glb` (`../../shared/glb-export`).

**Also used in:** "Red Light, Green Light… But There's a Yellow Light 🟡" (`EPISODE=yellow-light`, Marble Pop, made Dec 6 2026; 26.2 s, 786 frames, 1080×1920, 30 fps, −13.0 LUFS; Orange is caught rushing the round 1 yellow, Teal by the surprise red in round 2, Pink and Lime rushing the round 3 yellow, Blue rushing the round 4 yellow one stretch from the line, and Purple beats Orange in the last dash). Verified on a 2-core cloud session:
- `EPISODE=yellow-light python3 timeline.py` prints the rounds; the runner-up is 1.7 radii behind at the win and never crosses the line.
- `EPISODE=yellow-light python3 make_video.py --stills 60,110,128,385,540,640` path-traced the set and made the stills (green, yellow with Orange rushing, red with Orange still rolling, the double catch, Blue caught near the line, the last dash); they were looked at before the full render.
- `EPISODE=yellow-light python3 make_video.py` with the set cached rendered the 786 frames, muxed and made the thumbnail (frame 539, Blue caught near the finish under the red light) in 3 min 40 s while another render shared the cores.
- With `EPISODE` unset, the episode-1 mesh (SHA-256 prefix `8fa221d0b733b244`) and `timeline.json` (MD5 `33f6e83e5528d750e15830a2f486275d`) are still byte-identical to before episode 3 was added.

## How it works
1. **The set** (`scene.py`): a long wooden board with six navy felt lanes between rails, a start pad in each marble's colour, a white start line, a two-row checkered finish, a bumper, a traffic light at the far end (pole, black housing with a brass cap, two lamps with bezels and hoods) and the Marble Pop jar on a stand beside it. Each lamp, the finish's white squares and each start pad have their own object ids, so they light up on their own.
2. **Rounds** (`timeline.py`): `ROUNDS` lists each green and red time, how far each marble gets that round and who's caught; `solve_speed()` turns each distance into a top speed. On green, marbles speed up after their own small delay; on red they brake after their own reaction time (`REACT`). A caught marble reacts late (`LATE`), so it's visibly still rolling after the others freeze; it's caught once it stops, then rolls back to its pad before the next green. The last round runs until someone crosses (`S_FIN`); everyone else brakes and the winner rolls on to stop before the bumper. Checks stop it if a loser would cross the line.
3. **Light and sound** (`make_video.py`): the lamps glow while their light is on, and one fades 0.15 s before the other comes on, so they never look lit together. The frame's edges blush red on red; a caught marble gets two red rings and a blinking red disc; the winner gets a gold ring, the finish line glows, then the crown (`../crown-icon`) and confetti, with a warm edge glow. Sound: three start beeps, a go chime, Jingle Bells (public domain, `../marble-song-battle`) on mallet bells only while green, a falling blip and low bell on red, clock ticks while everyone holds still, a buzzer, a whoosh back and a thud on the pad for a caught marble, a felt rumble that follows the rolling, and a run, chord and sparkle for the win.

## Files
| file | what |
|---|---|
| `scene.py` | **the set's settings** (lanes, start, finish, light, jar, camera, studio colour) and its mesh, with part marks |
| `timeline.py` | **the rounds** (`ROUNDS`, `REACT`, `GO_DELAY`, speeds) → `build/<res>/timeline.json`, `marbles.npz`; `python3 timeline.py` prints them |
| `make_video.py` | sound, glows, red edges, rings, crown and confetti, frames in two workers, mux at −13 LUFS, thumbnail; also `--stills`, `--thumb-frame`, `--no-thumb`, `--remux` (new soundtrack, same frames) |
| `draft_set.py` | the empty set at low resolution |
| `style.json` | the shipped values, the rounds and the YouTube copy |
| `preview.png` | four moments of the shipped video |

## Reuse
```bash
./setup.sh ball-sims
python3 timeline.py                                     # the rounds: who's caught, everyone's progress
python3 draft_set.py 270 480 9 16 build/draft.png       # the empty set at 270x480, in seconds
python3 make_video.py --stills 40,440,700               # path-traces the set the first time (about 2 min)
python3 make_video.py                                   # -> build/1080x1920/Marble_Red_Light_Green_Light.mp4 + thumbnail.png
```
Settings from the environment: `EPISODE` (`jingle-bells`, the default, `mountain-king` or `yellow-light`), `HUE`, `SAT`, `BRIGHT`, `CAM_TY`, `CAM_TZ`, `CAM_EL`, `CAM_DIST`, `CAM_FOVY`, `CAM_SY` (lens shift), `WORKERS` (2), `CRF` (17), `SAMPLES` ("36,49") and `MARBLE_RES`. Each episode has its own defaults (episode 2: `HUE` 20, `SAT` 1.2, `BRIGHT` 0.40, a 21° lens from 172 units at 33°). Episode 2 builds into `build/mountain-king/<res>/` and writes `Marble_Red_Light_Green_Light_2.mp4`; episode 3 builds into `build/yellow-light/<res>/` and writes `Marble_Red_Light_Green_Light_3.mp4` (its own defaults: `HUE` −80, `SAT` 0.9, `BRIGHT` 0.85, the camera 10 up, 146 away).

**A new episode:** write new `ROUNDS` (a different winner, who's caught where, the greens and reds), run `python3 timeline.py` until the story reads right, then look at stills of the catches. The thumbnail is the moment Red is caught; pick another with `--thumb-frame`.

**Copy** (Marble Pop rules in the repo's `CLAUDE.md`): title `Marble Red Light, Green Light 🚦 Who Makes It?`; description `Roll on green, freeze on red. Any marble still rolling gets sent all the way back to the start. Who crosses the line first?` / `Pick your color in the comments 🔴🔵🟢🟡🟣🟠` / `#marbles #redlightgreenlight #satisfying #pickyourcolor` / `Made by Marble Pop with our own 3D animation`. The thumbnail (frame 437) is the red light with the leader caught near the finish, with no text.

Episode 2's copy: title `Red Light, Green Light… But It Gets Faster 🚦`; description `Roll on green, freeze on red. The music gets faster every round, and any marble still rolling goes back to the start.` / `Pick your color in the comments 🔴🟠🟡🟢🩵🔵🟣🩷` / `#marbles #redlightgreenlight #satisfying #pickyourcolor` / `Made by Marble Pop with our own 3D animation`. The thumbnail is the red light with Yellow caught one roll from the finish, with no text.

**Episode 2's pieces** (all switched by `EP2` in the three files): `build_mesh_ep2()` (lane felts, glowing rails `OID_RAIL`, the gantry and its lamps `OID_LAMP0..4`); its `ROUNDS` carry a `bpm` per green; `mountain_king()` in `make_video.py` is the melody (the theme's first four bars, twice, in A minor, with a pizzicato bass and off-beat chords), and the music picks up where it stopped on every green at that round's tempo.

Episode 3's copy: title `Red Light, Green Light… But There's a Yellow Light 🟡`; description `Green means go, yellow means slow down, red means freeze. Rush the yellow and you go back to the start.` / `Pick your color in the comments 🩷🔵🟢🟠🟣🩵` / `#marbles #redlightgreenlight #satisfying #pickyourcolor` / `Made by Marble Pop with our own 3D animation`. The thumbnail is the red light with Blue caught near the finish, with no text.

**Episode 3's pieces** (switched by `EP3`): the three-lamp light (`YELLOW_C`, `OID_YELLOW`, a taller `HOUSING_Y`), `ROUNDS` with a `yellow` time and the `rush` list per round (`YELLOW_SLOW` 0.30 and `RUSH` 1.30 of each marble's speed), and in `make_video.py` `camptown()` (Camptown Races, Stephen Foster, 1850, public domain, with an oom-pah bass) played through `music_clock()`, which runs the song at full speed on green and half speed on yellow, plus the yellow lamp's glow, amber edges, and a slowing "wah" and soft chime on every yellow.

## Gotchas
- **Keep the start and the catches out of the bottom of the frame**, where the Shorts title and buttons sit: the lens shift (`CAM_SY=-0.09`) lifts the start pads to about 75% of the frame's height.
- **A caught marble must be home before the next green.** `timeline.py` warns when a red is too short for the roll back (`RESET_V`).
- **The light is the game.** It's a traffic light, not a doll: the game is the old playground one, and the set borrows nothing from any show.
- **Same music, same day:** Musical Chairs (`../marble-musical-chairs`) also uses the music stopping as its cue. Don't post the two back to back.
- **The part marks** in `build_mesh()` are only for the 3D model; keep them when you change the set.
- **Episode 2's photo finish:** the others brake after the winner crosses, and `timeline.py` stops if a loser would roll over the line; keep the runner-up at least about 1.2 marble radii behind at the win (the final round's `v`).
- **Episode 2's lamps and rails** each have a red and a green glow on the same object; the lamps' red holds end 0.15 s before the green starts, as in episode 1.
- **Episode 3's rushers are caught by the red**, not the yellow: a rusher reacts late (`LATE`) to the red at its yellow speed, so `timeline.py` treats it like any caught marble. A rusher also needs a red long enough to roll home (`timeline.py` warns).

## What it can't do
- Marbles stay in their lanes, and there's no physics: catches and roll-backs are scripted.
- Nothing in the set moves (the lamps, pads and finish only glow), and the camera is fixed.
- The climax is at the far end of the board, where the marbles are smallest.

## Dependencies (tested)
- Python 3.13.18, numpy 2.5.3, scipy 1.18.1, Pillow 13.0.0, skia-python 144.1 (the crown)
- gcc with OpenMP (the kit compiles `meshtrace`), ffmpeg with libx264 and AAC
- `../marble-raytrace-kit`, `../marble-song-battle` (the Jingle Bells notes), `../crown-icon`, `../../shared/3d-models` (the jar)
- Linux x86-64, 2 cores
