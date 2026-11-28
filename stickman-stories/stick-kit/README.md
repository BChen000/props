# stick-kit

The stick-legged people, animals, lighting and set pieces of the Sticks & Stories story Shorts, drawn with skia-python at 1080×1920 and 30 fps on top of `../../kids-songs/storytime-kit`. The look copies the three story Shorts GJ picked as references (Nov 2026):
- **People:** big round peach heads with dot eyes, short dark brows, a small mouth and blush; a cap of hair; a narrow block of a torso in one plain colour; tube arms with round hands; thin stick legs with small black shoes.
- **Outfits:** suit with a white V and tie, school blazer with a red bow, hoodie, cardigan, apron, dress, skirt, glasses, mustache, beard, cane.
- **Rooms:** flat colour with soft gradients, warm lamp cones, window light and a heavy vignette; background people can be blurred.

![preview](preview.png)

**Used in:** Couldn't Read, Number 301 and Pico (`../couldnt-read`, `../number-301`, `../pico`, Nov 2026), and the channel art (`../channel-art`). All four were rebuilt from a fresh clone of this repo (see their READMEs). `python stick_kit.py` redraws `preview.png`.

## Files
- `stick_kit.py`: the module. The settings at the top hold the skin tones, ink colour, head size and height, torso box, shoulder, arm and leg sizes.
  - **People:** `person()`. Its docstring lists every look key and expression.
  - **Animals:** `dog()` and `parrot()`.
  - **Light:** `cone()` (a lamp's light cone with a pool on the floor), `hanging_lamp()`, `window()` (optional light rays), `blurred()` (a context manager that blurs whatever is drawn inside it).
  - **Rooms and set pieces:** `room()`, `desk()`, `chalkboard()`, `bookshelf()`, `lockers()`, `armchair()` + `armchair_front()`, `rain()`, `calendar()`, `note()` (handwriting revealed word by word), `door()`, `clock()`.
  - **Props at the hands:** `held_book()` (with `arms=BOOK_ARMS`), `school_desk()` and `student()` (a pupil at a desk).
  - **Bubbles and the rest:** `bubble()` (speech or thought, with grey "words"), `sweat()`, `keys()` (camera keyframes).
- `style.json`: the look as values.
- `preview.png`: the twelve faces, seven looks (one per hair style), a pupil with a book, the dog, the parrot, a bubble and a clock.

## Reuse
```python
import sys; sys.path.insert(0, "props/stickman-stories/stick-kit")
from stick_kit import *          # also brings W, H, rect, text, ramp, ease ... from storytime-kit

DANNY = dict(skin=SKIN['tan'], hair='short', hair_col='#1E1712', top='#3E6FA8', hood=True, shoe='#E8E8E8')

def library(c, t, x):            # a scene for storytime-kit's renderer: t seconds in, x.T / x.E line times
    room(c, ('#6E5646', '#4A382E'), ('#7A5A42', '#4E3828'), floor_y=1320)
    bookshelf(c, -60, 380, 330, 940, rows=5)
    p = person(c, 300, 1600, 0.9, DANNY, sit=True, arms=BOOK_ARMS, expr='worried', t=t)
    held_book(c, p, 0.9, '#B8473A', title=('THE LOST', 'CITY'), upside=True)
```
- **`person(c, x, y, s, L, arms, walk, sit, expr, look, t, seed, hold, back, alpha, blink)`:**
  - **Size:** the feet are at (x, y), and a person is about 660·s px tall with a 72·s px head radius.
  - **Arms:** `arms=(screen-left, screen-right)`. Each is an angle from straight down (90 is straight out, 180 up, negative crosses the body) or an (upper, lower) pair for a bent arm.
  - **Pose:** `walk` is a phase in radians. `sit=True` sinks the body by 110 px onto short shins.
  - **Returns:** the hands, head and hip in the caller's coordinates, so props can be drawn at the hands under any camera.
- **Expressions:** neutral, smile, grin, sad, worried, angry, shock, smug, cry, sleep, talk, plus `<expr>_talk` (that face with a moving mouth).
- **Phone at the ear:** the arm spec `(100, -128)` puts that hand at the ear. Draw the handset after the person.
- **A whole episode:** copy `../number-301` (hook-card layout) or `../couldnt-read` (title-bar layout) and replace its `story.py` and `scenes.py`.

## Gotchas
- **Hands are in caller coordinates.** `person()` used to return device coordinates, which broke under a zoomed camera. Since Nov 2026 it returns `x + s·px`, and props drawn at `p['hand_r']` land in the hand whatever the camera does.
- **Arms are 250 px long.** A hand can't reach a point closer to the shoulder than the forearm allows, so some poses need an elbow out. Book-in-both-hands is `BOOK_ARMS`; arms folded on a desk hide behind a desk top drawn after the person.
- **The person draws its own contact shadow.** Seated people get it at their feet, so draw a bench or chair before the person and the desk after.
- **Blur is slow.** `blurred()` on a full-screen layer costs about 150 ms a frame. Use it on background layers only. The three story episodes rendered at 9–13 frames a second on 2 cores.

## What it can't do
- **Views:** front and back only. There are no profile views, so a hug is staged with one person seen from behind.
- **Hair:** no long flowing or animated hair; seven hair caps.
- **Hands:** round hands only. There are no fingers or gestures beyond arm angles.

## Dependencies (tested)
- `../../kids-songs/storytime-kit`, imported by path, so keep the repo layout.
- Python 3.13.18, skia-python 144.1, numpy 2.5.3, pillow 12.3.0
- DejaVu 2.37 fonts, fetched by `setup.sh` (`kids-songs/storytime-kit/get_fonts.py`)

Everything is drawn from code. No photos or third-party images are used.
