# marble-sorting-algorithms (long-form template)

One command for a 16:9 long-form where 16 rainbow marbles are sorted by nine algorithms in a row: Bubble, Cocktail Shaker, Selection, Insertion, Shell, Heap, Merge, Quick and Radix. The marbles sit in brass cups on a walnut rack in front of the Marble Pop jar. Every comparison bobs the two marbles and plays their notes (a marble's pitch is its value), swaps arc over each other, merge and radix sort use a front shelf of spare cups (radix's are four bins of four), quick sort's pivot stays lifted, and each finished sort gets a check sweep up the rainbow. Every algorithm sorts the same shuffle and every step takes the same time, so it's a fair race you can hear: Bubble takes about 42 s and Quick about 17 s. The only text is each algorithm's title card, path-traced in Blender: the name in beveled brass letters on a walnut plinth with its running time inlaid, and the 16 marbles in front in the starting order. It renders on the CPU with `../marble-raytrace-kit` (the rack) and bpy 5.3 Cycles (the cards).

![preview](preview.png)

**Used in:** Marble Pop's sorting-algorithms long-form (Dec 10 2026), which GJ asked for as an "educational" and "valuable" video, with as little on-screen text as possible and any text "rendered in Blender or somehow to make it not look like AI slop". Verified on a 2-core cloud session, from this folder:
- `python3 algos.py`: all nine algorithms sort five different shuffles correctly; the shipped shuffle (`SEED=3`) takes 173 steps for Bubble down to 61 for Quick.
- `python3 timeline.py`: 10,723 frames (5:57), the step counts and times per algorithm; frames where two marbles touch are listed (left: about 5 frames in two shuffles, far behind the rack).
- Half-size stills (`MARBLE_RES=960x540 BUILD_DIR=build/draft SAMPLES=9,16 python3 make_video.py --stills ...`) across the video and draft cards (`python3 cards.py --only bubble --samples 16 --res 960x540`) were looked at.
- Full build: `python3 cards.py` (bubble at 32 samples, the rest at 20; about 2 min a card on 2 cores), `python3 make_video.py` 74.7 min (10,723 frames in two workers), `BONUS=bogo BUILD_DIR=build/bogo python3 make_video.py` about 6 min with the trace copied in, then `python3 edit.py` 1.8 min: a 6:29 final with chapters. Frames from both renders and the final cut were looked at.

## How it works
1. **The algorithms** (`algos.py`): each is plain Python on a list that logs what a viewer should see: compare, swap, move down to the shelf, move back up, look at a digit, lift or drop the pivot, the range being worked on, and "this cup is final".
2. **The timeline** (`timeline.py`): the marbles rain into the rack in the starting order; then, per algorithm, a title card, a shuffle back to the same starting order (every marble flies in its own depth lane), the steps one after another, and a check sweep. Marbles rise out of their cup before moving sideways, and leave the row toward the shelf before crossing it, so they never pass through each other. Cups glow when they're compared or land a marble; the range a merge or quick sort is working on glows softly.
3. **The rack** (`scene.py`): the beam with 16 gold cups, a front shelf with 16 silver cups and brass bin dividers, the walnut table and the Marble Pop jar (`../../shared/3d-models`), traced once; the marbles are composited per frame with depth.
4. **The cards** (`cards.py`, bpy 5.3 Cycles): Montserrat ExtraBold (an 800-weight instance of the kit's variable font, made with fontTools), extruded and beveled, in brass on a walnut plinth sized to the name, the Big-O inlaid in cream on the plinth's face, the marbles in front with a shallow depth of field, a warm key, a cool rim and a soft top light. The video fades each card in over the rack and pushes in slowly; the same scene with a two-line question is the thumbnail.
5. **Sound** (`make_video.py`): every marble has its own note on a C major pentatonic scale (value 0 lowest); comparisons are soft, swaps and landings brighter, the check sweep runs up the scale and ends on a chord; a whoosh for every shuffle and a soft chime for every card.
6. **Chapters**: `build/<res>/chapters.txt` has a YouTube chapter list from the timeline.
7. **The final cut** (`edit.py`, ffmpeg only): GJ's rule for this one was engagement and retention first, "undersell and overdeliver". It opens on 7.6 s of teaser (quick sort's pivot, merge sort's shelf, radix's bins, heap sort's long swaps, a check sweep and its chord), then the rain-in and Bubble Sort, then slow and fast sorts alternating (Quick right after Bubble), and ends on a bonus the title doesn't promise: Bogo Sort (`BONUS=bogo`), shuffle after shuffle checked left to right until the first marble out of order buzzes, faster and faster, until one lands sorted. `build/final/chapters.txt` has its chapters.

## Files
| file | what |
|---|---|
| `algos.py` | the nine algorithms as step logs (`ALGOS`: key, name, Big-O, function); run it to check them |
| `timeline.py` | **the timing settings** and the whole video's marble paths, glows and sound events → `timeline.json`, `marbles.npz`; run it for the step counts and the touch check |
| `scene.py` | **the rack's settings** (cup spacing, rows, colours, camera, studio colour) and its mesh |
| `cards.py` | the Blender title cards and thumbnail → `build/cards/` |
| `make_video.py` | trace, timeline, marble lighting, sound, frames in two workers with the cards faded in, mux at −13 LUFS, chapters, thumbnail; also `--stills`, `--remux` |
| `edit.py` | the first cut, with no words: teaser, the order for retention, the bonus, chapters |
| `texts.py` | the on-screen words as Blender-rendered brass sprites (headlines, algorithm labels, stopwatch characters) and the RESULTS board |
| `final.py` | **the shipped cut**: THE GOAL / 9 WAYS TO SORT IT / WHICH IS FASTEST? hook, each sort with its name and a brass stopwatch that stops and flashes when the row is sorted, the RESULTS board, the Bogo bonus; chapters |
| `draft_set.py` | the empty rack at low resolution |
| `style.json` | the shipped values and the YouTube copy |

## Reuse
```bash
./setup.sh ball-sims --bpy                  # bpy 5.3 for the cards (fontTools is used for the font instance)
python3 algos.py                            # every algorithm sorts every test shuffle
python3 timeline.py                         # step counts, times, chapter starts, touch check
python3 cards.py                            # ~2-6 min a card at 1920x1080 on 2 cores
python3 make_video.py                       # -> build/1920x1080/Marble_Sorting_Algorithms.mp4 + chapters.txt + thumbnail.png
BONUS=bogo BUILD_DIR=build/bogo python3 make_video.py   # the bonus clip (copy build/1920x1080/g_* in to skip the trace)
python3 texts.py && python3 final.py        # -> build/final/Marble_Sorting_Algorithms_final.mp4 + chapters.txt (6:32, about 4 min)
ONLY=bubble,quick python3 make_video.py     # a short cut with just those algorithms
MARBLE_RES=960x540 BUILD_DIR=build/draft SAMPLES=9,16 python3 make_video.py --stills 300,1500
```
- **A new algorithm:** write it in `algos.py` with the same ops and add it to `ALGOS`; anything that needs extra memory can use the front shelf (`down`, `up`). Render its card with `python3 cards.py --only <key>`.
- **More marbles:** `N` in `scene.py` (radix sort's bins expect `N` to be a power of 4: 16 or 64); the frame is sized for 16.
- **Copy:** title `Sorting Marbles 9 Different Ways` (undersold: the bonus is a tenth); description: a premise line, `Which sort did you think would win? Tell us in the comments 🔴🟠🟡🟢🔵🟣`, the chapter list from `chapters.txt`, `Made by Marble Pop with our own 3D animation`, `#marbles #sortingalgorithms #computerscience #satisfying #learn`. The thumbnail is the Blender card with "WHICH SORT / IS FASTEST?".

- **Words** (GJ after the first cut: "add some good (not AI looking) text at the start … keep it not verbose"): every word is real 3D brass from Blender with a soft shadow, never flat type: a three-beat hook, the algorithm's name top left, a stopwatch top right, the results board.

## Gotchas
- **Run `cards.py` before `make_video.py`:** a missing card leaves its algorithm without a title (the video still renders, with a warning).
- **Equal step times make it a fair race, not a benchmark:** merge sort moves every marble down and up again, so with 16 marbles it takes about as long as insertion sort on screen even though it's O(n log n); that's true of small inputs, and it's why the card shows the running time.
- **The shuffle lanes reach 22 units toward the camera:** the marbles fly big past the lens for a moment; narrower lanes (`bz` in `Plan.shuffle`) make them touch.
- The rack trace is cached by scene and mesh hash in `build/<res>/`; changing the camera or `HUE` traces it again.

## What it can't do
- One fixed camera on the rack; the cards are stills with a slow push-in.
- No counters or labels on the rack (Marble Pop's no-words rule); the Big-O is only on the cards.

## Dependencies (tested)
- Python 3.13.18, numpy 2.5.3, scipy, Pillow 13.0.0, fontTools 4.67.0, bpy 5.3.0 (Cycles on the CPU)
- gcc with OpenMP (the kit's `meshtrace`), ffmpeg with libx264 and AAC
- `../marble-raytrace-kit` and `../../shared/3d-models` (the jar)
- Linux x86-64, 2 cores
