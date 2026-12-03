# marble-twin-stairs (game template)

One command for a twin-staircase marble music Short: two rainbow staircases of 16 tiles side by side. Marbles on the front staircase play the melody and those on the back one play the harmony, one tile per beat. There are rounds of 1, 2, 4 and 8 marbles, then everything lands in one tray. Built on `../marble-raytrace-kit`.

![preview](preview.png)

**Used in:** the twin-stairs Short *Ode to Joy* on Marble Pop (Nov 2026, uploaded as Fun House 67; 38.0 s, 1140 frames). It was rebuilt from this folder, and the default build ran from a fresh clone:
- The scene file and all 6 G-buffer files are byte-identical to the originals, and so are the timeline and the marble paths.
- Stills 40, 300, 840, 1062 and 1139 are pixel-identical to the original renders, and `music.wav` is byte-identical.
- With `SPLIT=even WATERMARK="Fun House 67"`, the finished mp4's video and audio streams are bit-identical to the upload (same stream MD5).
- The default thumbnail (frame 916) is the upload's thumbnail picture. With `--thumb-title` it matches it to within JPEG noise (41 dB PSNR); the default leaves the title off, because the channel's thumbnails have no text unless GJ asks.
- **16:9 versions** for the full-screen long-form (`../longform-compilation`, Nov 2026): `ode-to-joy`, `london-bridge`, `fur-elise`, `happy-birthday`, `good-king` and `frere-jacques`, rendered with `MARBLE_RES=1920x1080 MARBLE_CAM=wide BUILD_DIR=build_wide WATERMARK=""`. Each came out 1920×1080 with video and audio the same length (1140 frames; 1200 for `frere-jacques`), and the rounds were checked by eye in the long-form's segments. The five new songs were written from the public-domain tunes, not pitch-tracked. Their back lanes come from the chords through `harmonize()`, except *Frère Jacques*, whose back lane sings the round itself, 8 beats behind and an octave down. The close 16:9 camera (`MARBLE_CAM=widethumb`) made the long-form's twin-stairs thumbnail.

`canon-in-d` (Pachelbel's *Canon in D*, played in C, Nov 28 2026) is a real canon: the back lane plays the front lane's line one 16-beat phrase later. One beat is an eighth note at 132 bpm: 68 beats, 34.70 s, 1041 frames. Round 1 is the first line alone; from round 2 the back stairs echo it while the front stairs play the next line, over the ground bass C G Am Em F C F G (two beats per chord, so one cycle per phrase). For that, `VOICING` gained Am, Em and F, and a song can now set `hue`, `sat` and `bright` like the staircase template: they recolour the studio, and each look's static set is cached as `build/g_hue…` with its own scene file. The look is lavender (`hue` 60, `sat` 0.8, `bright` 0.6). Verified on a 2-core cloud session: stills 100, 500, 750 and 850 were looked at, the full build took about 5 minutes after the stills run (which traced the new look's set in about 2.5 minutes), the mp4 measures −13.1 LUFS, and the automatic thumbnail is frame 837. A song without `hue` still writes `build/scene.txt` and `build/g`, as before.

`jingle-bells` (*Jingle Bells*, the chorus twice in C, Nov 28 2026) brings the staircase template's melody to the twin stairs with a harmony line for the back stairs, mostly a third or sixth below the tune: 126 bpm, 68 beats, 36.27 s, 1088 frames. This template has no rests (a 0 in a line would play MIDI note 0), so the end of each phrase is held instead. The look is a pine-green studio (`hue` −120, `sat` 1.3, `bright` 0.5). Verified on a 2-core cloud session: stills 120, 420, 760 and 960 were looked at before the full render, the stills run (which traced the new look's set) and the full build took 6.3 minutes together, the mp4 measures −13.0 LUFS, and the automatic thumbnail is frame 875.

`deck-the-halls` (*Deck the Halls* in C, Dec 2 2026, posted on Marble Pop as "Deck the Halls on Two Marble Staircases 🎄") is the first twin-stairs Short with no words on screen and its own camera: 120 bpm, 68 beats, 38.0 s, 1140 frames, −13.0 LUFS. The tune is the A phrase twice, the B phrase ("Don we now our gay apparel" and the fa-la-las that climb through F♯) and the A phrase again, 18 notes each; the back stairs get `harmonize()` over the song's chords. The song sets `words=False` (no round titles, no watermark), its own studio colour (`hue` −28, `sat` 1.25, `bright` 0.55) and `cam`, a camera higher (30° instead of 17°), further back (168 instead of 140) and more from the front (58° instead of 72°) than the default. From a fresh clone of this branch, `WORKERS=1 python3 make_video.py deck-the-halls` (one worker, as the posted Short was rendered) traced the set and rebuilt the posted mp4 byte for byte (same MD5) in 5 min 43 s on 2 cores, and its `thumbnail.png` is the one the posted thumbnail was saved from (a quality-92 JPEG). The scene file for *Ode to Joy* is unchanged by the camera settings.

## Files
| file | what |
|---|---|
| `make_video.py` | the whole pipeline: static set → choreography → music → frames (2 workers) → mp4 at −13 LUFS → thumbnail |
| `songs.py` | the songs: melody and harmony (one note per beat), chords, and per round which lane each marble drops on and when; optional look (`hue`…), camera (`cam`) and `words=False`; `harmonize()` derives a harmony line from the chords |
| `scene.py` | the set: 2 × 16 tiles in two rainbows, pillars, tray; hop physics from the BPM; the camera (`CAM_TARGET`, `CAM_AZ`, `CAM_EL`, `CAM_DIST` from the environment), plus 16:9 `wide` and `widethumb` |
| `timeline.py` | drop-in, exact hops (a parabola per beat), tray physics at 1/1200 s; hits, impacts, round titles, finale |
| `music.py` | front-lane hits → melody and sparkles, back-lane hits → harmony, bass and chord tones; clacks; finale |
| `style.json` | every value: video facts, set, colors, camera, physics, music rules, text |
| `preview.png` | four moments: 1 marble, a melody + harmony pair, 4 marbles, 8 marbles |
| `3d/twin-stairs.glb` | the set as a glTF model (32 tiles, pillars and tray), for the dashboard's 3D view; rebuild with `python3 ../../shared/glb-export/export_models.py twin-stairs` |

## Reuse
```bash
./setup.sh ball-sims                        # or: pip install numpy scipy pillow && python3 ../marble-raytrace-kit/get_fonts.py
python3 make_video.py ode-to-joy            # -> build/ode-to-joy/Marble_Twin_Stairs_Ode_to_Joy.mp4 + thumbnail.png
python3 make_video.py canon-in-d            # -> build/canon-in-d/Marble_Twin_Stairs_Canon_in_D.mp4 (lavender studio)
python3 make_video.py jingle-bells          # -> build/jingle-bells/Marble_Twin_Stairs_Jingle_Bells.mp4 (pine green)
python3 make_video.py deck-the-halls        # -> build/deck-the-halls/Marble_Twin_Stairs_Deck_the_Halls.mp4 (no words; WORKERS=1 for the posted cut)
NO_WORDS=1 python3 make_video.py ode-to-joy # any song with no words on screen (Marble Pop's rule)
python3 make_video.py ode-to-joy --stills 300,840     # PNG stills only
python3 make_video.py ode-to-joy --thumb-only --thumb-title
# 16:9 (also: london-bridge, fur-elise, happy-birthday, good-king, frere-jacques)
MARBLE_RES=1920x1080 MARBLE_CAM=wide BUILD_DIR=build_wide WATERMARK= python3 make_video.py london-bridge --no-thumb
MARBLE_RES=1920x1080 MARBLE_CAM=widethumb BUILD_DIR=build_thumb python3 make_video.py ode-to-joy --thumb-only   # close camera
```
At 16:9 a song took about 3 minutes once the set was cached.
On a 2-core cloud session, *Ode to Joy* takes 3.9 minutes once the static set is cached; the first run adds about 2.5 minutes to path-trace it. `SPLIT=even WATERMARK="Fun House 67"` rebuilds the upload exactly. The defaults split the frames by estimated cost and use the Marble Pop watermark.

**A new song:**
1. Add an entry to `SONGS` in `songs.py`:
   - `melody` and `harmony`: one MIDI note per beat each. A negative number holds the previous note.
   - `chords`: one chord per beat from `VOICING`: C, F, G, G7, Am, E or Em (add more there and in `CHORD_PCS`). `harmonize(melody, chords)` makes a harmony line: under each melody note, the highest chord tone 3 to 9 semitones below.
   - Optionally `hue`, `sat` and `bright`, so the video doesn't look like the others (see `../marble-raytrace-kit/look.py`'s `set_hue`).
   - Optionally `cam` (`{"CAM_TARGET": "x,y,z", "CAM_AZ": deg, "CAM_EL": deg, "CAM_DIST": d}`, the default being `26,10,0`, 72, 17 and 140) and `words=False` for Marble Pop's no-words rule. Try a camera first with the same variables in the environment and `--stills`.
   - `rounds`: a list of (lane, beat offset) per round. `MEL_LANE` is the front lane.
2. The rounds play `sum(max offset + 16)` beats back to back. `make_video.py` warns if the melody is shorter than that.
3. Render a few `--stills` first, then the full video.

## Gotchas
- **The two lines must fit 16-beat phrases.** A marble crosses one staircase in 16 beats, so a round with one marble per lane plays exactly 16 beats of melody and harmony together.
- **No rests.** `music.py` plays any value that isn't negative as a note, so a 0 in `melody` or `harmony` plays MIDI note 0. Hold the previous note (a negative number) where the song rests.
- **Several marbles on the same lane and beat** stack voices: octave sparkles on the melody lane, bass and chord tones on the harmony lane. Keep the line itself on the marble highest up the stairs.
- **`MARBLE_BPM`** (default: the song's `bpm`) changes the hop physics: gravity is solved so each hop lasts exactly one beat. A new tempo means a new static render.
- The thumbnail uses the video camera. By default it's the busiest beat of the last round, with no text.
- **No words:** `NO_WORDS=1`, or `words=False` in the song, drops the round titles and the watermark from the video. `timeline.json` still lists the titles, so `../longform-compilation` keeps its round timing.
- **A song's camera** is set through the environment before `scene.py` is imported, and environment values win, so `CAM_AZ=… python3 make_video.py deck-the-halls` tries another angle. The traced set is cached per look (`build/g_hue…`) and re-traced whenever the scene file changes, so switching cameras on one look re-traces it. `MARBLE_CAM=wide` and `widethumb` replace the song's camera.
- **16:9:** `MARBLE_RES=1920x1080` (read by `../marble-raytrace-kit/look.py`) with `MARBLE_CAM=wide` frames both staircases for landscape; `MARBLE_CAM=widethumb` is a closer 16:9 camera for thumbnails. `WIDE_FOVY`, `WIDE_AZ`, `WIDE_EL`, `WIDE_DIST` and `WIDE_TARGET` override either one. The set is cached per folder by scene hash and there's one set per folder, so give each camera its own `BUILD_DIR`.
- Don't commit `build/`: it holds the G-buffer (about 450 MB), the WAV and the mp4.

## What it can't do
- Exactly 2 lanes of 16 tiles. The camera, tray and pans are set up for that.
- There's no pause between rounds, no tempo change and no camera move (one fixed camera per song).
- Only C, G, Am, Em and F voicings are defined.
- The lane colors are two fixed rainbows (the back lane starts at red, the front lane half way round the color wheel).

## Dependencies (tested)
- Python 3.13.18, numpy 2.5.3, scipy 1.18.1, Pillow 12.3.0
- gcc 13.3.0 with OpenMP
- ffmpeg 6.1.1 with libx264 and the built-in AAC encoder
- `../marble-raytrace-kit`, including its Montserrat font (`get_fonts.py`)
- Linux x86-64, 2 cores
