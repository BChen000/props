# lemon-king-3d

The complete code behind The Lemon King in the 3D ball-head look (Nov 2026; 34.96 s, 1046 frames, 1080×1920, 30 fps), made with `../ballhead-3d`: flat-drawn people standing in 3D sets as cut-outs, the references' method. It's the same story, voice, captions and sound as the 2D demo `../lemon-king`; only the picture changed.

You're nine and run the best lemonade stand on Maple Street, until Kevin opens a cheaper, flashier one across the street. You don't lower your price: you break your piggy bank and buy every lemon in the grocery store. Kevin runs out, buys his lemons from you at two dollars each, and by the end of summer you're the Lemon King.

![preview](preview.png)

**Used in:** the 3D ball-head demo delivered to GJ (Nov 28, 2026), rendered with `python build.py` on a 2-core cloud session: 19 min with the lines already spoken (about 1.1 s a frame), plus 2.6 min to redo two scenes with `--only 8,15`. It was re-rendered the same day with the oval heads and line-over-U eyes (18.7 min with the lines already spoken). On Nov 30 it was re-rendered again with cut-out people (24.5 min with the lines already spoken, about 1.4 s a frame). `preview.png` is one frame from the middle of each of the 16 scenes.
- **Checked from a fresh clone** of the branch, again after the cut-out re-render: `python build.py --frames 6.6,33.5` spoke all 16 lines from scratch in about a minute. The narration and `timeline.json` were byte-identical to the delivered build's, and both frames were byte-identical to the same frames rendered in the working copy. The full 19-minute build wasn't repeated there.

## Files
- `story.py`: the 16 lines, the voice (Kokoro `am_puck` at 0.82, about 200 words a minute), the music level and the sound cues. It's a copy of `../lemon-king/story.py`.
- `scenes.py`: one draw function per scene and the `SCENES` table.
  - **Sets:** Maple Street, the bedroom and the grocery store, from `../ballhead-3d/sets3d.py`.
  - **Looks:** `YOU` (green cap labelled YOU), `KEVIN` (red cap labelled KEVIN) and six `KIDS`.
  - **Helpers:** `our_stand()` and `kevin_stand()` dress the two stalls; `push()` is the camera.
  - **Pace:** most scenes cut once or twice on caption starts, so a new set-up lands every 1 to 1.5 s, like the references.
- `build.py`: narration → word captions → sound → 3D picture → mp4. The options are as in `../lemon-king`: `--stills`, `--frames`, `--only`, `--audio-only`, `--thumb`.
- `style.json`: the episode's facts. `preview.png`: one frame per scene.

## Reuse
```bash
./setup.sh stickman-stories                      # once per session (also fetches the caption font)
cd stickman-stories/lemon-king-3d
python3 build.py --audio-only                    # speaks the lines, times the captions, mixes (about 1 min the first time)
RES=540x960 python3 build.py --frames 2,12,30    # half-size stills of the beats you care about, about 0.6 s each
python3 build.py                                 # out/lemon_king.mp4 and out/thumb.png, about 25 min on 2 cores
```
- **New idea, same look:** copy this folder.
  - Write `story.py`: one sentence or phrase per line, second person works well.
  - Write one draw function per scene in `scenes.py`, from the sets and props in `../ballhead-3d`.
  - Read `out/timeline.json` for caption starts, and cut on them.

## Gotchas
- **Camera distance:** keep it at 2 m or more for medium shots, and aim the camera at the head, not the chest. The first draft cropped heads in half the scenes.
- **Kids behind counters:** the stall's counter is 0.52 m. Kids behind it are posed at `scale=1.12` so they show from the chest up.
- **Blocked shots:** the near houses sit at y = -14, so the lawn in front of the stand (y > -7) is clear. Keep cameras out of the fences, posts and lamp poles: an over-the-shoulder shot from behind the stand has to pass between its posts.
- **Held props are attached:** the cup, hammer, lemon, coins, crates and crown go in with `attach(..., a)`, so they're drawn into their owner's cut-out and stay in the hand on any camera.
- **The crown covers the cap's label:** once the crown lands in the last scene, the scene swaps `YOU` for `YOU_CROWNED`, the same look without the label, so the word doesn't peek out under the crown.
- **`--only` counts scenes in screen order from 0:** you 0, stand 1, line 2, kevin 3, neon 4, empty 5, think 6, piggy 7, store 8, out 9, soldout 10, buy 11, price 12, summer 13, kid 14, king 15.

## What it can't do
- It's one finished demo. New ideas need new draw functions; the people, props, sets and camera helpers carry over.

## Dependencies (tested)
- `../ballhead-3d` (the picture), `../ballhead-kit` (word captions and sound), `../../kids-songs/storytime-narrator` and `../../kids-songs/storytime-music`, imported by path.
- Python 3.13.18, moderngl 5.13.0 on Mesa llvmpipe, skia-python 144.1, numpy 2.5.3, scipy 1.18.1, soundfile 0.14.0, pillow 12.3.0, kokoro-onnx 0.6.1 with onnxruntime 1.29.0
- ffmpeg 6.1.1. Montserrat, the Kokoro v1.0 int8 model and the DejaVu fonts are fetched by `setup.sh`.

Everything on screen is built from code and every sound is synthesized. No photos, logos or third-party assets are used.
