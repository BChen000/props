# marble-triple-stairs (game template)

One command for a triple-staircase marble music Short: three rainbow staircases of 16 tiles side by side, each playing its own line, one tile per beat, ending in one wide tray. The shipped song is *Three Blind Mice* as a real round: the tune starts on the front staircase, the middle one comes in four bars later with the same tune, the back one four bars after that, and all three finish together. No words on screen. Made from `../marble-twin-stairs` (a third lane, per-lane lines) and built on `../marble-raytrace-kit`.

![preview](preview.png)

**Used in:** made for Marble Pop on Dec 6 2026, when GJ asked for staircase videos that "change something up", such as a "triple marble staircase". `three-blind-mice`: 180 bpm (one beat = an eighth note in 6/8), 96 beats, 20 marbles, a twilight-violet studio (`hue` 20, `sat` 1.3, `bright` 0.45) and a camera 24° up from the front-right. Verified on a 2-core cloud session:
- `python3 make_video.py three-blind-mice --stills 150,360,600,840` path-traced the set (about 5 min: 101 boxes, so slower than the twin stairs' 2.5 min) and made the stills; they were looked at for one, two and three lanes playing and the crowded last bars.
- `python3 make_video.py three-blind-mice` with the set cached rendered the 1,055 frames in two workers (4 min 45 s), muxed and made the thumbnail (frame 886, the crowded end) in about 5 min 20 s: 35.17 s, −13.1 LUFS. Eight frames across it were looked at.
- From `timeline.json`, every lane has a marble on every beat of its voice and none outside it (front lane beats 0–95, middle 24–95, back 48–95).

## How the round works
Each lane has its own line (`lines[lane][beat]` in `songs.py`). A marble crosses its lane's 16 tiles in 16 beats, so one marble every 16 beats keeps a lane's line going without a gap. Voice 1 (front lane) sings A B C A, voice 2 (middle) enters on beat 24 with A B C, voice 3 (back) on beat 48 with A B, and the three end on beat 96. In the last four bars two extra marbles on every lane add the chord's bass and middle tones.

## Files
| file | what |
|---|---|
| `make_video.py` | the whole pipeline: static set → choreography → music → frames (2 workers) → mp4 at −13 LUFS → thumbnail |
| `songs.py` | the songs: one line per lane (one MIDI note per beat), chords, the marbles as (lane, beat) per round, look and camera |
| `scene.py` | the set: 3 × 16 tiles in three rainbows a third of the colour wheel apart, pillars, a wide tray; hop physics from the BPM; the camera (`CAM_TARGET`, `CAM_AZ`, `CAM_EL`, `CAM_DIST`, `CAM_FOVY` from the environment) |
| `timeline.py` | drop-in, exact hops (a parabola per beat), tray physics at 1/1200 s; hits and impacts |
| `music.py` | each lane's lowest marble plays its line (front lane brightest), more marbles on a lane add bass and chord tones; clacks; finale chord |
| `draft_set.py` | the empty set at 360×640 in a few seconds, to try a camera or studio colour |
| `style.json` | the shipped values |
| `preview.png` | four moments: one, two and three lanes playing, and the crowded end |

## Reuse
```bash
./setup.sh ball-sims
python3 draft_set.py three-blind-mice build/draft.png          # the empty set with the song's look and camera
python3 make_video.py three-blind-mice --stills 150,600         # PNG stills only
python3 make_video.py three-blind-mice                         # -> build/three-blind-mice/Marble_Triple_Stairs_Three_Blind_Mice.mp4 + thumbnail.png
```
**A new song:** add an entry to `SONGS`: `lines` (three lists, back lane first, one note per beat; a negative number holds the note), `chords` (one per beat, from `VOICING`), `rounds` (a list of rounds, each a list of `(lane, beat)`), `bpm`, and optionally `hue`/`sat`/`bright` and `cam`. A round needs `max beat + 16` beats; `make_video.py` warns if a line is shorter. For a melody with harmony and bass instead of a round, give each lane its own part and enter the lanes together.

## Gotchas
- **No words by default** (`NO_WORDS` defaults to 1 here): no round titles, no watermark.
- **The front lane is on the left of the frame** with the default camera (the camera looks from +x, +z), and it's the one nearest the camera.
- **Marbles drop in from above the top tile** (`DROP_T`, `DROP_V` in `timeline.py`), so they enter from the top of the frame, a little left of their lane.
- **Rests:** like the twin stairs, there are no rests (a 0 would play MIDI note 0): hold the previous note instead. Beats before a lane's first marble are never played, so fill them with any held note.
- **The static trace takes about 5 minutes** (the box tracer tests every box, and there are 101), cached per look in `build/g_hue…`.
- Don't commit `build/`.

## What it can't do
- Exactly 3 lanes of 16 tiles; the tray and the pans are set up for that.
- One fixed camera, no camera move, no tempo change.
- Chords: C, G, G7 and F (add more to `VOICING`).

## Dependencies (tested)
- Python 3.13, numpy 2.5, scipy 1.18, Pillow 12.3
- gcc 13.3 with OpenMP (builds `../marble-raytrace-kit/boxtrace.c`)
- ffmpeg 6.1 with libx264 and the built-in AAC encoder
- `../marble-raytrace-kit`
- Linux x86-64, 2 cores
