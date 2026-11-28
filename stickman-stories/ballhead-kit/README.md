# ballhead-kit

The 3D-looking ball-head people, props, sets, word captions, music and renderer of the ball-head Shorts, drawn with skia-python at 1080×1920 and 30 fps, with no Blender and no GPU.

**For new episodes use `../ballhead-3d`:** the references turned out to be real 3D. GJ asked for the style to be perfected (Nov 28, 2026), and `ballhead-3d` matches them frame by frame. This 2D kit stays for quick drafts: it renders about 10 times faster.

The look copies two reference Shorts GJ sent (Nov 2026), a business story and a railroad history explainer, without their people, brands or logos:
- **People:** big white sphere heads with a toon outline and simple ink faces; a bean-shaped body in one plain outfit; thin black stick arms and legs with ball hands and feet.
- **Hats and heads:** bowler, flat cap (striped or plain), top hat, crown, labelled hard hat or cap, beanie; an angry head turns purple and steams.
- **Sets:** sunny 2.5D streets and rooms with soft shading, depth-of-field blur, glow and neon.
- **Format:** quick narration, one-or-two-word captions popping in as they're spoken, no title card, a small zoom punch-in at every cut.

![preview](preview.png)

**Used in:** the demo The Lemon King (`../lemon-king`, Nov 2026; 34.96 s, rendered in 98 s on 2 cores). It was rebuilt from a fresh clone of this repo (see its README). `python ballhead_kit.py` redraws `preview.png`.

## Files
- `ballhead_kit.py`: the module. The settings at the top hold the ink, head, torso, arm and leg sizes, the caption size and place, the cut punch-in and the end fade; `EXPR` maps each expression to eyes, brows and mouth.
  - **People:** `ball()`, plus `crown()` (just a crown, to drop onto a head), `steam()`, `sweat()`, `ball_shade()` (any shaded sphere).
  - **Props:** `lemon`, `coin` (spins with `edge`), `cup`, `box3d` (any box with lit top and shaded side), `crate`, `stand` (a market stall with an awning, sign and price), `neon`, `sign`, `jar`, `piggy` (breaks with `broken`), `cart`, `shelf`, `throne`, `tree`, `house`, `chart`.
  - **Sets and camera:** `sky`, `clouds`, `street`, `dof()` (blur what's drawn inside), `backdrop()` (draw a static layer once and reuse it), `keys()` (camera keyframes).
  - **Captions and rendering:** `chunk_captions()`, `word_caption()`, `draw_frame()`, `render()`; `concat_and_mux()` comes from storytime-kit.
- `sound.py`: the music bed (C–G–Am–F at 112 BPM: marimba-like plucks, soft bass, snaps, shaker), ducked under the voice, a whoosh on every cut, effects (`pop`, `ding`, `cash`, plus storytime-music's), and the mix to −14 LUFS. `python sound.py --bed 20 bed.wav` auditions the bed.
- `style.json`: the look as values.
- `preview.png`: the 16 faces, six looks (one per hat), and the props.

## Reuse
Start a new episode by copying `../lemon-king` and replacing `story.py` (the lines, voice, cues) and `scenes.py` (one draw function per shot). Its `build.py` does narration → captions → sound → picture → mp4.
```python
import sys; sys.path.insert(0, "props/stickman-stories/ballhead-kit")
from ballhead_kit import *

ENGINEER = dict(top='#E2B82A', outfit='vest', hat='bowler', hair='#5A3A24', mustache='walrus', chain=True)

def canyon(c, t, x):                       # t: seconds into the scene; x.T / x.E: each line's start and end
    sky(c, '#4E9AE0', '#F2D0A0', 1200)
    backdrop(c, ('cliffs',), lambda cc: rect(cc, -500, 900, W + 1000, 1500, '#C8643A'))   # static and slow: cache it
    mad = t > x.T[0] + 1.2
    ball(c, 540, 1700, 1.4, ENGINEER, expr='mad' if mad else 'determined', look=(0.3, 0), t=t)

SCENES = {'canyon': dict(draw=canyon, cam=(1.0, 1.06, 540, 1200))}
```
- **`ball(c, x, y, s, L, arms, expr, look, t, walk, sit, hold, tilt, alpha, seed, rim, shadow)`:**
  - **Size:** the feet are at (x, y); a person is about 600·s px to the top of the head, the head 208·s px across.
  - **Arms:** `arms=(screen-left, screen-right)`, each an angle from straight down (90 out, 180 up, negative across the body) or an (upper, lower) pair.
  - **Face:** `look=(x, y)` turns the face on the sphere; the features slide and foreshorten.
  - **Returns:** `head`, `top`, `hand_l`, `hand_r` and `hip` in the caller's coordinates.
- **Captions:** `chunk_captions(tl, narration_wav)` splits each spoken line into one- or two-word chunks. Each phrase break goes to the silent gap nearest where the syllable count puts it, then each phrase's time is shared by syllables. `build.py` prints them into `out/timeline.json`; use their starts for beats inside a line.
- **Pace:** `build.py` uses Kokoro `am_puck` at speed 0.82 (about 200 words a minute) and short gaps between lines (0.18 s after a sentence). Change `VOICE` in `story.py`.

## Gotchas
- **Cache every blurred background with `backdrop()`.** A full-screen `dof()` layer costs about 170 ms a frame. Cached, a street frame takes 25–30 ms and the demo renders at about 11 frames a second.
- **Keys must change when the drawing does.** `backdrop()` keeps images for the whole process under their key; a scene that draws a different street with the same key gets the old one.
- **Kokoro speed isn't linear per voice.** `am_puck` at 1.08 read at about 245 words a minute; 0.82 gives about 200. Measure words per minute after changing the voice.
- **Captions with symbols:** "50¢" and "$2" are timed as two syllables; spell numbers out in captions where the beat matters.
- **The hard hat and cap labels are short words.** Long labels shrink; about six letters fit.

## What it can't do
- **Real 3D:** it's 2D drawing with shading. There's no lighting from the scene, no perspective on the people and no real camera moves around objects; profile views are faked with `look`.
- **Real people and logos:** the references showed real CEOs and company logos. This kit has none, and stories should use made-up people and companies.
- **Lip sync:** mouths move with `talk`, not with the words.

## Dependencies (tested)
- `../../kids-songs/storytime-kit` (canvas, text, scene timing, encoding) and `../../kids-songs/storytime-music` (effects), imported by path.
- Python 3.13.18, skia-python 144.1, numpy 2.5.3, scipy 1.18.1, soundfile 0.14.0, pillow 12.3.0
- ffmpeg 6.1.1 with libx264 and the built-in AAC encoder; DejaVu 2.37 fonts, fetched by `setup.sh`

Everything is drawn from code and every sound is synthesized. No photos, logos or third-party assets are used.
