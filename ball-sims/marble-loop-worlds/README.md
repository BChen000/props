# marble-loop-worlds

Twenty worlds for the "Where does it loop?" Short, one command each: a glossy marble hops along a path, every landing plays the next note of a famous song and changes its tile, and the video loops seamlessly. It keeps what made `../marble-loop-path` work (one marble, a path you can see ahead, one note per landing, no visible loop point) and gives every video its own place, song, tile shape, marble and one big new idea. Made from GJ's request on Dec 29 2026 after the original got 65K views on Facebook and was #1 and #3 of 15 on Instagram and TikTok: "Create 5 variations of this".

![preview](preview.png)

| `EPISODE` | World | Song | The new idea |
|---|---|---|---|
| `lava` | over a lava sea | *In the Hall of the Mountain King* | the path spirals down one full turn per loop, so the marble goes down forever; the hot hexagons freeze when it lands |
| `clouds` | sunset over clouds | *Für Elise* | bright daylight, clear glass discs that fill with colour, 12 s |
| `aurora` | frozen lake under northern lights | *Canon in D* | two marbles; the running tune passes from one to the other halfway and their lanes cross |
| `synthwave` | retro sun and neon grid | *Can-Can* | no path ahead: each tile flies in just in time and drops away after; chrome marble |
| `ocean` | sunlit sea floor | *Turkish March* | the whole path is lit and the marble steals each bar's colour, 12 s |
| `stars` | cotton-candy clouds | *Korobeiniki* | the colour thief again, on rounded candy stars |
| `hearts` | lilac dusk, giant moon over water | *Moonlight Sonata* | glass hearts fill with pink and little hearts fly up |
| `bubbles` | blue sky above white clouds | *Eine kleine Nachtmusik* | the path is soap bubbles; every landing pops one |
| `gold` | tropical sea | *Symphony No. 40* | white marble slabs turn to polished gold |
| `bloom` | spring lake, hills, cherry trees | *Prelude in C* | buds open into flowers, 64 landings |
| `diamond` | lagoon with green islands | *Badinerie* | black coal bars crack into cut diamond |
| `thief` | teal sea at golden hour | *Caprice No. 24* | the whole path is gold; the marble drinks it and leaves bare stone |
| `paint` | teal sea under a rainbow | *Symphony No. 5* | white bars burst into colour, with splats and drips; the marble carries the next colour |
| `ice` | teal lake under a glacier | *Winter* | wooden planks freeze, and frost spreads over the water round them |
| `jelly` | teal sea, pink clouds | *Les Toréadors* | granite bars turn to jelly that squashes and wobbles |
| `fireworks` | night sea at the end of sunset | *Auld Lang Syne* | every landing sends up a firework, mirrored in the water (New Year's Eve) |
| `fruit` | teal sea, green hills | *La Cucaracha* | white bars turn into slices of six fruits, with a splash of juice |
| `molten` | teal sea under a volcano | *Toccata and Fugue in D minor* | white stone turns to lava with drifting crust, embers and steam |
| `shatter` | teal sea, crystal peaks | *Summer* (Vivaldi) | rainbow glass bars break into tumbling pieces; chrome marble |
| `butterfly` | teal sea, pink hills | *Spring* (Vivaldi) | every bar dissolves into butterflies that fly along with the marble |

## What worked (Instagram, read Dec 31 2026, 9 am ET)
| Video | Views | Age | Setting | Tiles | Tune |
|---|---|---|---|---|---|
| `gold` | 137K | 1-2 days | bright teal water | pale flat slabs turn to gold | fast Mozart, minor |
| `ocean` | 85.7K | 1-2 days | bright teal water | bright flat bars, colour stolen | fast Mozart, minor |
| `paint` | 43K | 3 h | teal sea | white flat bars burst into colour | Beethoven's 5th |
| `ice` | 29.7K | 3 h | teal lake | wood turns to ice | *Winter* |
| `stars`, `diamond`, `thief`, `bloom`, `clouds`, `bubbles` | 25.3K, 24.5K, 23.9K, 23.8K, 23.3K, 23.3K | 3 h to 2 days | bright | | |
| `jelly` | 19.4K | 3 h | teal sea | granite turns to jelly | *Les Toréadors* |
| `hearts` | 1,934 | 1-2 days | lilac dusk | glass hearts | *Moonlight Sonata* |
| `aurora`, `synthwave`, `lava` | 168, 163, 151 | 1-2 days | dark, 15 s | | |

- The recipe that gets out of the test batch: a bright 12 s loop with one marble and the whole path in view (11 of 12; the three dark 15 s ones all stopped under 170). Length and brightness always moved together, so which one matters isn't separated.
- The three highest (`gold`, `ocean`, `paint`) have bright teal water, flat rectangular bars and a strong change of colour under every landing. Three videos are a hint, not proof.
- The three experiments in other styles that went up beside the Dec 31 five (`../marble-style-remixes`) had 1.2K to 1.7K after the same three hours, so keep the hopping path when views matter.
- Likes don't predict it: `bubbles` had the best rate (0.92% of views) and stopped at 23K, `gold` had 0.35%.

**Used in:** twenty Marble Pop Shorts (the first ten posted Dec 30 2026, the next five Dec 31, the last five made Dec 31). Checked with `check.py` on the first five finished files: the step from the last frame to the first is within the range of its neighbouring frames, the marble and camera after one loop match the start exactly, the soundtrack has no step at the seam, and loudness is -13.0 to -13.1 LUFS. The note check finds 45 of 47 landings starting their own note in `synthwave`, 35 of 35 in `clouds`, 49 of 50 in `lava` and 38 of 38 in `ocean`; in `aurora` it separates only 60 of 72, because two marbles play overlapping notes at once. The second five pass the same checks (every loop step within its neighbours, -13.0 to -13.1 LUFS; repeated notes that still ring are the only landings the note check can't separate). The third five pass too (loop steps within or level with their neighbours, -13.0 LUFS): all 48 notes of `diamond` and all 47 of `jelly` start on their own; `ice` (44 of 60), `thief` (40 of 44) and `paint` (31 of 48) repeat pitches while they still ring, and there the weakest note is 0.44 to 0.62 of the typical level. Badinerie's notes were written from memory, not checked against a score. The fourth five: `fireworks`, `fruit`, `molten`, `shatter` and `butterfly` loop within or level with their neighbouring steps at -13.0 to -13.1 LUFS, and their weakest note is 0.55 (`molten`) to 0.87 (`fruit`) of the typical level. *Spring* was checked against Mutopia's score, *Summer* and the Toccata too; *La Cucaracha* was written from memory. Full renders took 9 min (`butterfly`, alone on 2 cores) to 53 (`shatter`, sharing them; its see-through pieces are slow). The sound was measured, not listened to. Full renders of the third five took 13 min (`paint`), 22 (`diamond`), 23 (`thief`, `jelly`) and 39 (`ice`), most of it while another render shared the cores. The second five's full renders took 5 min (`bubbles`), 8 (`stars`), 9 (`gold`), 12 (`hearts`) and 14 (`bloom`). For the first five, full renders took 11 min (`clouds`), 13 min (`lava`), 15 min (`synthwave`), 22 min (`ocean`) and 26 min (`aurora`) on 2 cores, including painting the sky.

## Files
| file | what |
|---|---|
| `episodes.py` | the twenty worlds: song, path, tiles, palette, marble, camera, light, particles, tracer settings |
| `settings.py` | canvas, `EPISODE`, `RES`, `SPP`, `OUT` |
| `choreo.py` | timeline, paths (winding, spiral, crossing lanes), marble flight, camera, tile states, particles; writes the frame records. Run it alone to check that an episode loops |
| `loopworld.c` | the ray tracer: boxes, discs, hexagons, rounded slabs, hearts, stars, flowers and soap bubbles at any angle, see-through glass, polished metal, tiles that change material (coal, wood, granite or porcelain into diamond, paint, ice, jelly, fruit or lava), bars that break into pieces or dissolve, frost on water, fireworks mirrored in the sea, butterflies, steam, embers, colour spreading or being sucked out, one or two marbles (glossy or chrome), floors (black ice, neon grid, sand with caustics, open water), retro sun, stars, streaks, bubbles, petals, droplets, glints, little hearts, bloom |
| `skies.py` | the twenty sky textures |
| `music.py` | the twenty looping soundtracks and their synthesized instruments |
| `make_video.py` | one command: sky, records, frames, soundtrack, mux; `--sound` keeps a finished picture and only redoes the music |
| `stills.py` | chosen frames as PNG |
| `check.py` | checks a finished video: loop step, each landing's note, loudness, specs |
| `style.json` | looks, sounds, titles |

## Reuse
```bash
EPISODE=ocean python3 make_video.py                     # build/ocean/Marble_Where_Does_It_Loop_Color_Thief.mp4
EPISODE=ocean RES=540x960 SPP=1 SKYW=2048 python3 make_video.py   # draft in 1-3 min
EPISODE=ocean RES=540x960 SPP=4 python3 stills.py 0 62 200        # look first
EPISODE=ocean python3 check.py
```
- **New song:** a list of `(midi, units)` per landing, rests folded into the note before; `unit` is the seconds per unit, and the loop must be a whole number of frames. Give new pitches a colour in `palette` and write a `band_<episode>` in `music.py`.
- **New world:** copy an episode, paint a sky in `skies.py`, pick a floor (`FLOOR` 0 none, 1 ice, 2 grid, 3 sand, 4 open water) and a palette that contrasts with both the background and the marble.
- **New material:** `BEFORE` (1 coal, 2 wood, 3 granite, 4 porcelain) and `AFTER` (1 diamond, 2 wet paint, 3 ice, 4 jelly, 5 fruit, 6 coloured glass, 7 lava, 8 dissolves) in `world`; a new one is a branch in `shade_skin()`. `teal(...)` in `episodes.py` is the sea the last ten share.
- **New marble behaviour:** the `marble` list: `[colour]`, `["steal"]`, `["paint"]` (carries the next tile's colour) or `[colour, metal]` (the metal floods up on every landing and drains).
- **New tile behaviour:** `anim` in `tile_record()`: `still`, `flyin`, `steal`, `pop`, `bloom`, `jelly`, `shatter`; `fx` adds `fireworks`, `butterflies`, `lava` or `splash` at every landing; `metal=1` makes the lit part metal; `burst` throws droplets, petals, glints or hearts out of every landing. `burst` with `suck=True` pulls the drops into the marble. Make it depend only on the time since (or before) the landing and it will loop.

## Gotchas
- The same pitch struck again while it still rings can cancel itself (the first jelly and ice soundtracks each had two notes at a tenth of their level). `in_phase=True` starts every landing of a pitch on one phase, less than 4 ms away, and stops the old ring when its bar is struck again; it's on for the last ten only, so the older soundtracks stay as posted. After a change to a tune, look at how even the notes are, not only at the note check.
- A gold marble under a blue sky turns olive, because the reflection is tinted twice; `shade_marble` takes most of the colour out of what gold reflects.
- Anything that moves with time in the tracer must come back after one loop: water ripples move in small circles (`PHASE`), because sliding the noise along jumps at the seam. Check drafts for the seam before a full render.
- Fireworks: keep the light of each burst small and dim while its sparks are still bunched up, or the whole sky flashes white several times a second.
- The camera moves at 20 units a second, so anything thrown up by a landing is gone in half a second unless it flies forward too: the butterflies first dropped out of the bottom of the picture.
- Short notes matter for a tune people know: *Spring* first had its quick D-C at full length and limped. A unit of a sixteenth fixed it.
- Bright skies wash out easily: `deepen()` in `skies.py` takes them to the 50-66% the hits had.
- In `aurora`, a tile that would hide the other lane's marble fades to clear glass (`smooth_clearing`). Coloured see-through ice wasn't enough: pink behind cyan turns grey.
- Everything periodic needs whole cycles per loop. `choreo.py` checks the marble, the camera and the particle box.
- `helix()` only loops with exactly one full turn per loop, because the sky has to come back to the same place.
- In `aurora` both marbles need the same speed along the path (`hop` exponent 1.0), and at each crossing the marble with the quick notes must be the lower one, or they touch. `choreo.py` prints how close they get.
- A floor fades into `HAZE`, and the sky is painted the same colour at the horizon; change both together (they share the value).
- Sky textures are painted once per episode (1-3 min at 4096 wide) and repainted when their function changes.
- Mirrored tiles in the ice and the grid come from per-block lists with a margin; much rougher ripples would need a bigger margin.

## What it can't do
- One bounce of reflections, no refraction, no marble-on-marble contact.
- The sky doesn't move (the aurora is still), and nothing is motion-blurred.
- No words on screen (Marble Pop rule).

## Dependencies (tested)
- Python 3.13, numpy, scipy, Pillow (stills); gcc 13.3 with OpenMP; ffmpeg 6.1.1 with libx264 and AAC
- `../marble-raytrace-kit/bells.py`
