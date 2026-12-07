# prompt-comparison-video

A 16:9 "same prompt, several AI runs" comparison video built from the runs' finished clips: a title card, the test, the prompt word for word, all runs side by side, each run "with sound" next to its stats (effort, tokens, cost, time, measured loudness), the numbers, what I saw and which one wins, over a blurred frame of one run, with an original note block lofi track and a matching thumbnail.

![preview](preview.png)

**Used in:** GJ's Soft Matter video "Same Prompt, 4 Models: Claude Haiku, Sonnet, Opus and Fable Make a Minecraft Animation" (Dec 6 2026; 2:05.8, 1920×1080, 30 fps), comparing four runs of the Steve vs creeper prompt on effort low: Haiku 5.5 (`../../blocksplained/steve-creeper-blender`), Sonnet 5.5 (`../minecraft-creeper-blast-alt`), Opus 5.5 (`../minecraft-creeper-blast`) and Fable 5.2 (`../minecraft-creeper-wall`). The format follows a "Same prompt, 3 AI runs" video GJ sent as the reference. Verified from this folder on a 2-core cloud session with the four delivered clips, GJ's `objects.zip` and asset index `34.json`, and no `fonts/` (system Anton + Liberation Sans): `build.py` rebuilt the video in 1 min 14 s with its H.264 and AAC streams bit-identical to the delivered file, and `thumbnail.py` rebuilt the delivered thumbnail pixel for pixel. `get_fonts.py` fetched both fonts and `--stills` rendered every text scene with them. Not run on GJ's Mac.

## Files
- `comparison.json`: everything that changes between videos: the title lines, the test bullets, the prompt (one string per paragraph), the effort, one entry per run (name, colour, tokens, cost, time, LUFS, clip file, frames shown, the prop that made it, and where its thumbnail strip sits), what I saw, the footnotes, the wins card, the background frame, the scene lengths and the thumbnail text.
- `build.py`: the whole video. Settings at the top (`W`, `H`, `FPS`, `CRF`, `JOBS`, `MUSIC_GAIN`, the background blur and tint, the colours); `CONFIG`, `CLIPS`, `OUT`, `BUILD` and `FONTS` can be set from the environment. Each scene is its own MP4 in `build/` (text scenes drawn with Pillow and piped to ffmpeg, the clip and side-by-side scenes composited by ffmpeg), rendered `JOBS` at a time and joined with `-c copy`; finished scenes are skipped (`FORCE=1` redoes them). `--stills` writes one PNG per text scene to `out/stills/`.
- `music.py`: the soundtrack engine. `render(seconds, sections, snd_dir)` plays an original Fmaj7–Em7–Dm7–Cmaj7 loop at 84 BPM on the note block samples (pling keys, harp arpeggio, bass, bell tune, bass drum/snare/hat), with a low-pass and a noise-tail reverb. `build.py` turns layers on by bar: keys and harp from the start, drums and bell from bar 4, all off under the clips, back for the numbers, one last chord.
- `get_sounds.py`: copies the eight note block samples out of GJ's `objects` (folder or zip, looked up by hash, so `<hash>.ogx` names from a Mac zip work) into `build/snd/`.
- `get_fonts.py`: downloads Anton and Arimo into `fonts/` from google/fonts at a pinned commit and checks SHA-256.
- `thumbnail.py`: the 1280×720 thumbnail: an orange top bar with the hook, one strip per run at the same moment, the model names outlined at the bottom.
- `style.json`: the shipped values.

## Reuse
```bash
cd shared/prompt-comparison-video
pip install numpy scipy pillow            # and ffmpeg
python3 get_fonts.py                      # or rely on system Anton + Liberation Sans
C=/path/to/clips; O=/path/to/objects.zip; I=/path/to/34.json   # objects can also be the assets/objects folder
python3 build.py $C $O $I --stills        # check every text scene first (~10 s)
python3 build.py $C $O $I                 # out/<name>.mp4, about 1-2 min on 2 cores
python3 thumbnail.py $C                   # out/<name> thumbnail.jpg
python3 music.py build/snd 30             # out/music_demo.wav, every layer on
```
For a new comparison, copy `comparison.json`, put the new clips in one folder, fill in each run's stats and `frames` (how many frames of the clip to show at 30 fps; a shorter clip holds its last frame), rewrite "what I saw" from watching the clips, and run with `CONFIG=my.json`. Pick each thumbnail strip with `t`, `cx`, `cy` and `zoom`: look at a few frames of each clip at the same story beat first.

On the Mac the sound files are in `~/Library/Application Support/minecraft/assets/objects` and `assets/indexes/<n>.json`.

## Gotchas
- The runs' clips and Minecraft's sounds are never committed: GJ attaches the clips and `objects` each time. The preview is a sheet of the finished video's frames.
- GJ's notes on this format (Dec 6 2026): no "AI signals" such as little legends or pill labels in the edit; mark costs as estimates once, in the numbers footnote, not on every card; cite his own machine, a 14-inch MacBook Pro (Apple M3, 8 GB), as the rendering device, not an RTX card; check costs against the API list prices before putting them on screen (the run that reported about $10 for Fable 5.2 low came out at about $5).
- Costs were worked out from Claude API list prices with most input read from the prompt cache: Haiku 5.5 $0.10/$0.50 per million input/output tokens, Sonnet 5.5 $2/$10, Opus 5.5 $4/$20, Fable 5.2 $8/$40.
- The LUFS on each panel is the clip's integrated loudness (`ffmpeg -af ebur128`); measure new clips and put the numbers in the config.
- The music fades out over the 0.6 s before the first WITH SOUND card; the AAC encoder carries even tiny differences in the mix into later frames, so keep the envelope as it is when comparing against an old render.
- Scenes are rendered as separate processes; the background frame is written once before they start, because parallel writes of it broke a run.

## What it can't do
- The side-by-side scene is a fixed 2×2 grid, so it fits exactly four runs; three or five need new positions in `SIDE_POS`.
- The text doesn't reflow for long lines: a title or bullet much wider than the shipped ones runs off the frame (check `--stills`).
- It doesn't add a voice-over or captions.
- "What I saw" is written by hand from watching the clips; nothing is analysed automatically.

## Dependencies (tested)
Python 3.13.18, numpy 2.5.3, scipy 1.18.1, Pillow 13.0.0, ffmpeg 6.1.1; Anton and Arimo from google/fonts commit 5026800 (or system Anton and Liberation Sans 2.1.5); GJ's Minecraft 26.3 `objects` with asset index 34.
