# marble-red-light-green-light (game template)

One command for a Marble Red Light, Green Light Short: six marbles in six felt lanes roll toward a checkered finish while a big traffic light at the far end is green, and must freeze when it turns red. A marble still rolling once the others have stopped is caught: it flashes red, a buzzer goes off and it whooshes all the way back to its start pad. The first marble over the line wins. Jingle Bells plays only on green, and the frame's edges blush red on red. No words on screen: the light, the sounds and the flashes tell it. It renders on the CPU with `../marble-raytrace-kit`, with no Blender and no GPU.

![preview](preview.png)

**Used in:** "Marble Red Light, Green Light 🚦 Who Makes It?" (Marble Pop experiment, Dec 2 2026; 26.43 s, 793 frames, 1080×1920, 30 fps, −13.0 LUFS, −1.2 dBFS peak; Blue is caught in round 1, Purple and Orange in round 3, Red while leading in round 4 and Green one roll from the line in round 5, so Yellow, never caught, wins). Verified on a 2-core cloud session, from a fresh clone of this branch:
- `python3 make_video.py --stills 40,440,700` path-traced the set, built the timeline, the marble lighting and the soundtrack, and made the stills in 170 s. The traced set, timeline, marble paths, marble lighting and soundtrack (the shipped one, with the three start beeps) are byte-identical to the shipped render's, and the three stills are pixel-identical to the same frames from it.
- The mesh is byte-identical to the one the video was traced from (the part marks added since don't change it).
- `python3 make_video.py` with the set cached took 104 s for the 793 frames in two workers, the mux and the thumbnail. Its decoded video and audio are identical to the shipped file's (same MD5), and its thumbnail is the shipped one, pixel for pixel.
- `python3 timeline.py` prints the rounds: who's caught where, and every marble's progress at the end of each green.
- The board and the light are also 3D models for games: `red_light_green_light` and `traffic_light` in `../../shared/3d-models`, built from this `scene.py`.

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
Settings from the environment: `HUE`, `SAT`, `BRIGHT`, `CAM_TY`, `CAM_TZ`, `CAM_EL`, `CAM_DIST`, `CAM_SY` (lens shift), `WORKERS` (2), `CRF` (17), `SAMPLES` ("36,49") and `MARBLE_RES`.

**A new episode:** write new `ROUNDS` (a different winner, who's caught where, the greens and reds), run `python3 timeline.py` until the story reads right, then look at stills of the catches. The thumbnail is the moment Red is caught; pick another with `--thumb-frame`.

**Copy** (Marble Pop rules in the repo's `CLAUDE.md`): title `Marble Red Light, Green Light 🚦 Who Makes It?`; description `Roll on green, freeze on red. Any marble still rolling gets sent all the way back to the start. Who crosses the line first?` / `Pick your color in the comments 🔴🔵🟢🟡🟣🟠` / `#marbles #redlightgreenlight #satisfying #pickyourcolor` / `Made by Marble Pop with our own 3D animation`. The thumbnail (frame 437) is the red light with the leader caught near the finish, with no text.

## Gotchas
- **Keep the start and the catches out of the bottom of the frame**, where the Shorts title and buttons sit: the lens shift (`CAM_SY=-0.09`) lifts the start pads to about 75% of the frame's height.
- **A caught marble must be home before the next green.** `timeline.py` warns when a red is too short for the roll back (`RESET_V`).
- **The light is the game.** It's a traffic light, not a doll: the game is the old playground one, and the set borrows nothing from any show.
- **Same music, same day:** Musical Chairs (`../marble-musical-chairs`) also uses the music stopping as its cue. Don't post the two back to back.
- **The part marks** in `build_mesh()` are only for the 3D model; keep them when you change the set.

## What it can't do
- Marbles stay in their lanes, and there's no physics: catches and roll-backs are scripted.
- Nothing in the set moves (the lamps, pads and finish only glow), and the camera is fixed.
- The climax is at the far end of the board, where the marbles are smallest.

## Dependencies (tested)
- Python 3.13.18, numpy 2.5.3, scipy 1.18.1, Pillow 13.0.0, skia-python 144.1 (the crown)
- gcc with OpenMP (the kit compiles `meshtrace`), ffmpeg with libx264 and AAC
- `../marble-raytrace-kit`, `../marble-song-battle` (the Jingle Bells notes), `../crown-icon`, `../../shared/3d-models` (the jar)
- Linux x86-64, 2 cores
