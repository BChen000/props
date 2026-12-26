# marble-stairs-song (game template)

One command for a rainbow-staircase marble music Short, in the "Satisfying 3D Sims" format. Marbles roll out of a chute and hop down 8 glowing tiles, one tile per beat, and every hit plays the next note of the song. Rounds of 1, 2, 3, 5 and 8 marbles make the music fuller each time. Built on `../marble-raytrace-kit`.

![preview](preview.png)

**Used in:** the two staircase Shorts on Marble Pop (Nov 2026, uploaded as Fun House 67). The first, *Twinkle Twinkle Little Star*, broke the channel's view record (11.6k views within days, when no earlier Short had passed 1.3k); *Jingle Bells* followed. Both were rebuilt from this folder with `SPLIT=even WATERMARK="Fun House 67"`, and the default build ran from a fresh clone:
- `jingle-bells`:
  - The finished mp4's video and audio streams are bit-identical to the upload (same stream MD5).
  - Along the way, stills 600 and 920 matched the original renders pixel for pixel, the timeline and marble paths matched exactly, and `music.wav` matched byte for byte.
- `twinkle`:
  - The video stream is bit-identical to the upload.
  - The soundtrack is not. The upload used an earlier, shorter bell voice whose code wasn't kept, so the template plays the song with the later bell voice from the Jingle Bells video.
  - The notes, chords and timing are the upload's. They were read back from its audio by pitch tracking, and the G-vs-G7 choices by checking for D4 vs F4.
- Thumbnails: with `--thumb-title`, the automatically picked frames (769 and 897) match the uploads' clean thumbnails to within JPEG noise (43–44 dB PSNR). The default thumbnail is the same picture without the title, because the channel's thumbnails have no text unless GJ asks for it.

Three more songs were added in Nov 2026 and rendered from this folder with the default settings on a 2-core cloud session:
- `mary-lamb`: *Mary Had a Little Lamb*, two verses at 112.5 bpm (37.6 s, 1128 frames).
- `old-macdonald`: *Old MacDonald Had a Farm*, the verse three times without the "moo" part, then an 8-note run up to C7, at 120 bpm (31.27 s, 938 frames).
- `frere-jacques`: *Frère Jacques*, the whole round once, then its second half again, at 112.5 bpm (33.37 s, 1001 frames).

So that they don't look like the shipped videos or like each other, each new song has its own marble spacing in the early rounds, its own studio colour and its own marble colour order (`hue`, `sat`, `bright` and `marble_shift` in `songs.py`): Mary is rose pink, Old MacDonald sage green, and Frère Jacques a dark indigo night where the lit tiles stand out. For these three, `music.py`'s per-beat log was checked against `songs.py` (beat by beat, the melody voice is the written note), stills of the busiest beats were looked at before the full renders, and each mp4 measured −13.0 LUFS. `check_song.py` passes for all five songs. With the look settings left at their defaults, `twinkle`'s stills 600 and 920, timeline and marble paths are identical to those from the code before them.

`joy-to-the-world` (*Joy to the World*, Nov 2026) was added the same way: the verse with one syllable per beat at 112.5 bpm (35.47 s, 1064 frames), so round 1's lone marble plays the famous descending C6–C5 scale one stair per note. Its look is a Christmas red studio (`hue` 130, `sat` 1.7, `bright` 0.45) with a mint first marble (`marble_shift` 4). Verified on a 2-core cloud session: `check_song.py joy-to-the-world` passes all 60 beats, stills 75, 560, 860 and 1010 were looked at before the full render, the full build took 5.3 minutes (the stills run had already traced the main camera's set for the new look; the thumbnail camera's set is included), the mp4 measures −13.0 LUFS, and the automatic thumbnail is frame 865 with all 8 marbles on the stairs.

`silent-night` (*Silent Night*, Nov 28 2026) is the first song in 6/8: one beat per eighth note at 150 bpm (a dotted quarter of 50), 72 beats, 31.43 s, 943 frames. The dotted rhythms are evened out to eighths (G A G E), and long notes are holds, so they sparkle an octave up. To fit 72 beats, round 4 spreads its five marbles over offsets 0, 2, 5, 8 and 11. The look is a candlelight-gold studio (`hue` 172, `sat` 1.4, `bright` 0.42) with a royal-blue first marble (`marble_shift` 11). Verified on a 2-core cloud session: `check_song.py silent-night` passes all 72 beats, stills 120, 520, 800 and 900 were looked at before the full render, the full build took about 5 minutes after the stills run (which had traced the main camera's set for the new look), the mp4 measures −13.0 LUFS, and the automatic thumbnail is frame 793.

`yankee-doodle` (*Yankee Doodle*, Dec 6 2026) is the first staircase Short from a new angle and with no words on screen: the camera looks **head-on**, from the tray end up the stairs at the chute (`cam` in `songs.py`: 86° round, 28° up, 72 away), so the marbles hop straight toward the viewer and pile into the tray in front. GJ asked for "classic marble staircase at a different angle". The verse twice in C at 120 bpm (one beat a quarter note) and a 3-note rise, 67 beats; rounds of 1, 2, 3, 5 and 8 marbles with the second and third rounds spread 4 beats apart; a mint studio (`hue` −70, `sat` 1.1) and an orange first marble (`marble_shift` 3); `words=False` drops the round titles and the watermark. A song with its own `cam` makes its thumbnail from that camera (no separate thumbnail trace). Verified on a 2-core cloud session: six cameras and five studio colours were tried with `preview_look.py` (`CAM_AZ`, `CAM_EL`, `CAM_DIST`, `CAM_TARGET`, `CAM_FOVY` now come from the environment), `check_song.py yankee-doodle` passes all 67 beats, stills 100, 420, 760 and 960 were looked at, the full build took about 13 minutes while another render shared the cores (36.77 s, 1,103 frames, −13.0 LUFS), and the automatic thumbnail is frame 916. Songs without `cam` or `words` render as before.

**Long-form arrangements** (Nov 2026): the 16:9 rounds of `../longform-compilation` used their own arrangements of three tunes that also have posted Shorts above, so those keep `-longform` keys: `mary-lamb-longform`, `old-macdonald-longform` and `joy-to-the-world-longform`, next to `deck-the-halls` and `merry-christmas`. All five were written from the public-domain tunes, one note per beat, not pitch-tracked from recordings. They were rendered under their old keys (`mary-lamb`, `old-macdonald`, `joy-to-the-world`) before the two branches were merged; the key only names the build folder.
- `joy-to-the-world-longform`: the never-posted bonus round of the long-form. It reuses Jingle Bells' rounds and entry offsets with a 64-beat melody whose first round is the hymn's falling scale, one note per tile as the first marble rolls down. Rendered with `WATERMARK="" python3 make_video.py joy-to-the-world --no-thumb`: 1128 frames, 37.6 s, music −11.1 LUFS gained to −13; stills 300 and 850 were checked by eye.
- **16:9 versions** for the full-screen long-form: `twinkle`, `mary-lamb-longform`, `old-macdonald-longform`, `jingle-bells`, `deck-the-halls`, `merry-christmas` and `joy-to-the-world-longform`, rendered with `MARBLE_RES=1920x1080 MARBLE_CAM=wide BUILD_DIR=build_wide WATERMARK=""`. Each came out 1920×1080 with its video and audio streams the same length (968 to 1256 frames), and the rounds were checked by eye in the long-form's segments. From a fresh clone, `--stills 300` of the long-form Mary at 16:9 gave the same scene hash and a byte-identical timeline, and the still matches frame 300 of the render to 42.2 dB PSNR (H.264 noise). The close 16:9 thumbnail camera (`widethumb`) made the long-form's staircase thumbnail.

`this-old-man` (*This Old Man*, Nov 28 2026) is the first song with one beat per eighth note in 4/4, because its "knick-knack paddywhack" bars move in eighths: quarter notes are a strike plus a hold, half notes a strike plus three holds, at 168 bpm (a quarter note of 84), 72 beats, 28.07 s, 842 frames. The verse is followed by an 8-beat coda that climbs from G5 to a high C. The rounds spread their marbles over offsets 0/5, 0/4/8 and 0/3/6/9/12 so the early rounds don't look like the other songs. The look is an apricot studio (`hue` 150, `sat` 1.2) with a cyan first marble (`marble_shift` 8). Verified on a 2-core cloud session: `check_song.py this-old-man` passes all 72 beats, stills 60, 300, 560 and 760 were looked at before the full render, the full build took 6.5 minutes after the stills run (which had traced the main camera's set for the new look; the thumbnail camera's set is included), the mp4 measures −13.0 LUFS, and the automatic thumbnail is frame 708.

**Dec 13 2026: more tiles and marble rain.** GJ asked for the old staircase "with the variables changed", seen from the same angle (the shipped 55° round, 24° up; only the distance and target move so a longer staircase fits):
- `oh-susanna`: *Oh! Susanna* (Foster, 1848) on a **16-tile** staircase (`tiles=16, dx=2.6, dy=1.9`: the rainbow is spread over all 16 tiles) into a bigger tray (`tray=(11, 6)`), lavender studio (`hue` 40). One marble plays the first line alone down all 16 tiles, then 4, then 16 marbles, one on every tile at once. 126 bpm, 69 beats, 35.97 s.
- `itsy-bitsy-spider`: *The Itsy Bitsy Spider* on the shipped 8 tiles, but after the first marble from the chute it **rains marbles** (`rain`): each one falls from above the frame onto any tile, lands on a beat and hops down from there, light at first and then a downpour (54 marbles, `phases` of 0.4, 0.85 and 1.5 drops a beat). No drop outlives the melody, two drops on the same diagonal keep 2.3 apart across the tile, and every beat gets at least one hit, so the tune is complete. A bigger tray (`tray=(13, 6.5)`), sage studio. 132 bpm, 56 beats, 28.43 s.
- Verified on a 2-core cloud session: half-size draft stills of both were looked at across every round; full builds took about 8 min each while other renders shared the cores, and both measure −13.0/−13.1 LUFS. With these changes `twinkle`'s timeline and marble paths are byte-identical to before (same MD5), and songs without the new keys render as before.
- New song keys: `tiles`, `dx`, `dy` (a longer staircase; `scene.py` reads `MARBLE_TILES`, `MARBLE_DX`, `MARBLE_DY`), `tray` (inner length, half width) and `rain` (see `timeline.rain_entries`).

**Dec 14 2026: seven variations of the classic staircase.** GJ asked for more classic staircases with one thing changed each: two new camera angles, the rainbow the other way round, and three new marble materials. All seven have no words on screen and a song new to the channel:
- `clementine`: *Oh My Darling, Clementine* from **ground level** (`cam`: 32° round, 7° up, a 34° lens), so the stairs tower over the camera. Peach studio, 138 bpm, 65 beats.
- `my-bonnie`: *My Bonnie Lies Over the Ocean* from **straight above** (`cam`: 34° round, 62° up), in 3/4 at 150 bpm, 99 beats.
- `michael-row`: *Michael, Row the Boat Ashore* on the **reversed rainbow** (`reverse=True`: purple at the top, red at the bottom; `scene.py` reads `MARBLE_TILES_REVERSE`). Aqua studio, 126 bpm, 82 beats.
- `swan-lake`: *Swan Lake* (Act 2 theme, in A minor) with **glass marbles** (`mat="glass"`): clear marbles that show the set behind them upside down, with three coloured cat's-eye vanes inside that turn as they roll, lighter shadows. 150 bpm (eighth notes), 72 beats.
- `skip-to-my-lou`: *Skip to My Lou* with **neon marbles** (`mat="neon"`, `marble_srgb`: ten fluorescent colours): the marbles glow from inside and throw a coloured halo on the stairs. Dark magenta studio, 168 bpm, 65 beats.
- `westminster-chimes`: the **Westminster chimes** striking midnight, **glow in the dark** (`mat="glow"`, `dim=0.10`: the lights go out; `glow_decay=0.55`: a step keeps glowing a moment after a hit; `marble_srgb`: phosphor colours). 132 bpm, 84 beats: the five changes through the hour, then twelve strikes.
- New song keys: `reverse`, `mat` (plastic, glass, neon, glow; drawn by `../marble-raytrace-kit/compositor.py`), `dim`, `glow_decay`, `marble_srgb`; new chords `Am`, `Dm`, `E7`, `D7`. Songs without them render as before.
- Verified on a 2-core cloud session: six cameras were tried with `preview_look.py`, `check_song.py` passes for all six, stills of three moments of each were looked at (the first glow-in-the-dark stills were washed out, so its halos and emission were turned down), and the full builds ran one after another in this folder after the stills had traced their sets, 3.5–6 min each: `michael-row` 42.2 s, `clementine` 31.1 s, `my-bonnie` 42.2 s, `swan-lake` 31.4 s, `skip-to-my-lou` 25.6 s, `westminster-chimes` 41.2 s. The automatic thumbnails were looked at and kept. With these changes `twinkle`'s still 600 is pixel-identical to the one from the code before them.

**Dec 15 2026: 24 tiles.** GJ asked for the "extra long marble staircase vid again but change the amount of tiles maybe make it longer" (`oh-susanna` had 26K views by then):
- `round-the-mountain`: *She'll Be Coming 'Round the Mountain* on a **24-tile** staircase (`tiles=24, dx=2.35, dy=2.1`), steeper than the 16-tile one so it fills the tall frame from top to bottom at the same camera angle. One marble, then 4, then 24, one on every tile at once (29 marbles). Plum studio (`hue` 75, `bright` 0.65). 170 bpm, 101 beats, 37.97 s. The melody is from the ABC of folktunefinder.com tune 188474, moved to C, with two "toot toot" notes in the long holds.
- New camera key `CAM_FOG` (in `cam`): where the fog starts. A camera past 160 sees the set through the fog and the tiles wash out; the 24-tile camera stands at 188 with the fog at 240.
- `check_song.py` now builds a longer staircase's timeline with its own `tiles`, and `STATIC_SAMPLES=9,16` makes quick drafts here too.
- Verified on a 2-core cloud session: seven looks and framings were tried with `preview_look.py`, `check_song.py round-the-mountain` passes all 101 beats, half-size stills of every round were looked at, and the full build took about 11 min while previews shared the cores (−13.0 LUFS). The automatic thumbnail, frame 837, has a marble on every tile.

**Dec 23 2026: five more classic staircases.** GJ asked for "5 more videos… the classic marble staircase style, and you changed a few variables". Each has its own number, size and colours of tiles, studio, camera, marble count and song (all new to the channel), and no words on screen:
- `moonlight-sonata`: *Moonlight Sonata* (its triplets are already one note per beat) on **12 thin steps** in moonlight blues and violets, a night studio, seen from the other side (`cam` 124° round), so the stairs run right to left. Rounds of 1, 2, 4 and 12, 190 bpm, 32.4 s.
- `william-tell`: the *William Tell* gallop at **320 bpm** on **16 small sunset steps**, sky-blue studio. Rounds of 1, 2, 4 and 14, 26.7 s.
- `surprise-symphony`: Haydn's *Surprise* on 10 steps in a pink studio: single marbles tiptoe down until the famous bang on beat 62, when a marble lands on **every step at once** (`rain` with `bursts`). 37 marbles, 32.4 s.
- `prelude-in-c`: Bach's *Prelude in C* on **8 extra-wide candy steps**, cream studio, from high up on the other side. Each of the 8 steps is one note of the bar's figure. Rounds of 1, 3, 5 and 15, 28.5 s.
- `beethoven-fifth`: *Beethoven's Fifth* on **6 giant fire-coloured steps**, dark ember studio, low camera; marbles come in threes on the knocks. Rounds of 1, 2, 3, 5, 6 and 17, 31.5 s.
- New song keys: `step` (half depth, half width, thickness, pillar half width), `tile_srgb` (the stairs' own gradient, spread over the tiles), `vz` (sideways drift; lower it for narrow steps so marbles don't roll off), `rain.bursts` (beats when a marble lands on every free step), `accents` ({beat: loudness}), `finale="Am"`; new chord `Bb`.
- Verified on a 2-core cloud session: `check_song.py` passes for all five and `twinkle`; half-size stills were looked at before the renders, and eight frames of each finished file after. Stills, timelines and soundtracks of `twinkle`, `itsy-bitsy-spider` and `swan-lake` are identical with the code before and after. Full builds took 5–7 min each, −13.0 to −13.1 LUFS. The melodies were written from memory of the public-domain scores, not checked against a tune library, and nobody has listened to the soundtracks yet. Titles and descriptions are in `style.json`.

## Files
| file | what |
|---|---|
| `make_video.py` | the whole pipeline: static set → choreography → music → frames (2 workers) → mp4 at −13 LUFS → thumbnail |
| `songs.py` | the songs: melody (one note per beat), chords, rounds and when each marble leaves the chute, plus an optional look (studio colour, marble colour order), camera (`cam`) and `words=False` |
| `check_song.py` | checks a song's soundtrack against `songs.py` beat by beat (melody, holds, rests, bass and chord tones), without listening |
| `preview_look.py` | a 540×960 preview of a studio colour (`hue`, `sat`, `bright`) without marbles, in a few seconds |
| `scene.py` | the set: 8 tiles, pillars, chute with feeder tube, tray; hop physics from the BPM; main and thumbnail cameras, plus 16:9 `wide` and `widethumb` |
| `timeline.py` | exact hops (a parabola per beat) + tray physics at 1/1200 s; hits, impacts, round titles, finale |
| `music.py` | hits → melody, bass, chord tones and sparkles; tray clacks; finale chord and sparkle run |
| `style.json` | every value: videos, set, cameras, colors, physics, music rules, text |
| `preview.png` | four moments of `twinkle`: rounds of 1, 3, 5 and 8 marbles |
| `3d/rainbow-stairs.glb` | the set as a glTF model (tiles, pillars, tray and the last 14 units of the chute), for the dashboard's 3D view; rebuild with `python3 ../../shared/glb-export/export_models.py rainbow-stairs` |

## Reuse
```bash
./setup.sh ball-sims                       # or: pip install numpy scipy pillow && python3 ../marble-raytrace-kit/get_fonts.py
python3 make_video.py twinkle              # -> build/twinkle/Marble_Staircase_Twinkle.mp4 + thumbnail.png
python3 make_video.py jingle-bells         # -> build/jingle-bells/Marble_Staircase_Jingle_Bells.mp4 + thumbnail.png
python3 make_video.py mary-lamb            # also: old-macdonald, frere-jacques, joy-to-the-world, silent-night, this-old-man
python3 make_video.py yankee-doodle        # head-on camera, no words on screen
NO_WORDS=1 python3 make_video.py twinkle   # any song with no round titles and no watermark (Marble Pop's rule)
CAM_AZ=86 CAM_EL=28 CAM_DIST=72 CAM_TARGET=15,10.5,0 python3 preview_look.py -70 1.1   # try a camera on the empty set
python3 check_song.py mary-lamb            # every beat's voices vs songs.py (~4 s a song)
python3 preview_look.py 100 0.9            # or a song name: its studio colour -> build/look_previews/*.png
python3 make_video.py twinkle --stills 300,650,900    # PNG stills only, to check a change
python3 make_video.py twinkle --thumb-only --thumb-title --thumb-frame 769
# 16:9 (also: old-macdonald-longform, deck-the-halls, merry-christmas, joy-to-the-world-longform)
MARBLE_RES=1920x1080 MARBLE_CAM=wide BUILD_DIR=build_wide WATERMARK= python3 make_video.py mary-lamb-longform --no-thumb
MARBLE_RES=1920x1080 MARBLE_CAM=wide BUILD_DIR=build_thumb python3 make_video.py jingle-bells --thumb-only  # close camera
```
On a 2-core cloud session, *Jingle Bells* takes 5.4 minutes once the static sets are cached, nearly all of it rendering frames. The first run adds about 3 minutes to path-trace the set and the thumbnail camera's set; both are cached afterwards. `SPLIT=even WATERMARK="Fun House 67"` rebuilds the uploads exactly. By default the frames are split by estimated cost, which keeps both workers busy, and the watermark says Marble Pop.

**A new song:**
1. Add an entry to `SONGS` in `songs.py`:
   - `melody`: one MIDI note per beat. A negative number holds the previous note, and 0 is a rest.
   - `chords`: one chord per beat, from `VOICING`: C, F, G or G7.
   - `rounds`, and per round the beat `offsets` at which its marbles leave the chute.
   - Optionally `hue`, `sat`, `bright` and `marble_shift`, so the video doesn't look like the others: they recolour the studio (`../marble-raytrace-kit/look.py`'s `set_hue`) and pick the first marble's colour. The rainbow tiles keep their colours.
2. The rounds play `sum(last offset + 8)` beats back to back. `make_video.py` warns if the melody is shorter than that. Run `check_song.py <song>` to confirm every beat plays what you wrote, and `preview_look.py` to try studio colours.
3. Render a few `--stills` first, then the full video.
4. Write the title and description by the channel's copy rules in the repo's `CLAUDE.md`. The default thumbnail is the busiest beat of the last round, with no text.

## Gotchas
- **The melody is per beat, not per note.** A long note is the note followed by negative copies of it. A marble that hits on a beat with no melody note left plays a high C.
- **One marble per beat from the chute.** Offsets in a round must all differ; two on the same beat would overlap on every tile.
- **The voices add up from the top tile down:** melody, bass, then 3 chord tones, then sparkles. Rounds with more marbles automatically sound fuller, so keep the important note on the marble highest up the stairs.
- **`MARBLE_BPM`** (default: the song's `bpm`) changes the hop physics: gravity is solved so each hop lasts exactly one beat. The hop's shape doesn't depend on the tempo, so the chute stays where it is and a new tempo reuses the cached static set (checked: 90, 112.5 and 120 bpm write the same scene file).
- **Same last round, same thumbnail.** In every song but `jingle-bells`, the last round is 8 marbles on consecutive beats (offsets 0–7). Its busiest beat, and so the automatic thumbnail, has a marble on every lit tile. Without its own `hue` and `marble_shift`, a song's thumbnail looks like Twinkle's except for the tray. To show a different moment, pass `--thumb-frame`.
- **The thumbnail camera** (`MARBLE_CAM=thumb`, closer, from more to the side) has its own static set in `build/thumb_g_*`. `make_video.py` runs it in a second process.
- **16:9:** `MARBLE_RES=1920x1080` (read by `../marble-raytrace-kit/look.py`) with `MARBLE_CAM=wide` frames the whole set for landscape, and the thumbnail step then uses the closer `widethumb` camera. `WIDE_FOVY`, `WIDE_AZ`, `WIDE_EL`, `WIDE_DIST` and `WIDE_TARGET` override either one. Give each camera its own `BUILD_DIR`: the set is cached per folder by scene hash, so a different camera in the same folder re-renders it (about 6 minutes at 16:9).
- Marble colors cycle after 19 marbles. The tray is sized for the 19 marbles of the shipped videos, so many more will crowd it.
- **Each look renders its own static sets.** A song with a new `hue`/`sat`/`bright` path-traces the set again for both cameras (about 1.5 min each, cached per look as `build/g_hue…` and `build/thumb_g_hue…`).
- Don't commit `build/`: it holds the G-buffers (about 450 MB per camera and look), the WAVs and the mp4s.

- **A song's camera** (`cam`) is set through the environment before `scene.py` is imported, and environment values win. The static set is cached per look in one `g…` folder, so a song with its own camera on a look another song uses re-traces it; give it its own look or `BUILD_DIR`.

## What it can't do
- A song's `tiles` sets the staircase length (8 by default, 24 at most so far); the camera has to be moved for it with `cam`, and past a distance of 160 the fog too (`CAM_FOG`).
- There's no pause between rounds, no tempo change within a video, and no camera move (one fixed camera per song).
- Only C-major voicings are defined (C, F, G, G7). Other keys need new `VOICING` entries.
- Marbles come from the chute, or with `rain` from above the frame, straight down onto a tile. For two staircases, use `../marble-twin-stairs`; for a round (canon), use `../marble-spiral-round`.
- It can't play back the Twinkle upload's original bell sound (see **Used in**).

## Dependencies (tested)
- Python 3.13.18, numpy 2.5.3, scipy 1.18.1, Pillow 12.3.0
- gcc 13.3.0 with OpenMP
- ffmpeg 6.1.1 with libx264 and the built-in AAC encoder
- `../marble-raytrace-kit`, including its Montserrat font (`get_fonts.py`)
- Linux x86-64, 2 cores
