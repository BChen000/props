# escape-room-set

The 14 Blender rooms of The Last Hour, pre-rendered at 1080×1920 for `../shorts-studio`.
- **The parlour** (nine cameras): red walls with gold trim, a checkered floor and rug, a mirror, a bookshelf, a chest, a ceiling speaker and a glowing clock. It's lit warm or red, with the door shut or open onto light, and the mirror blank or written on.
- **Other scenes:** the neon lobby, a candlelit tabletop, a night parking lot with a car, and the car's interior.

![preview](preview.png)

**Used in:** The Last Hour (`../the-last-hour`), which uses 12 of the 14 rooms; `dash` and `rearview` are spare. Merged from matthewL687/shorts-studio-kenji, where the rooms were `props/sets/escape_room/`.
- **Verified, Nov 28, 2026:**
  - `python build_set.py lobby` with bpy 5.3.0 re-rendered the lobby pixel-identical to `assets/lobby.png` (all four channels), in 77 s on 2 cores.
  - Drafts of `mirror` and `rearview` at `RES=540x960 SAMPLES=8` took 22 s for both.
  - The other 13 full-size rooms weren't re-rendered.
- **Fixed while merging:** `export_rect` read the camera before Blender had applied its aim, so the rectangles it wrote were off the screen. Re-running the original script gave `mirror.json` x −0.79…1.18, y −2.43…1.81, which would break both mirror shots.
  - The shipped `mirror.json` is hand-tuned and is kept.
  - `rearview.json` was the off-screen output, and is replaced with the corrected computation.
  - `build_set.py` now calls `view_layer.update()` first, and doesn't overwrite a rectangle that exists.

## Files
- `build_set.py`:
  - **Scenes:** `room()` (the parlour: red, door_open, mirror_text and speaker switches), `lobby()`, `table_close()`, `parking()` and `car_interior()`.
  - **Cameras:** the `SCN` table gives each room a scene and a camera (location, target, lens in mm, roll in degrees).
  - **`export_rect()`:** writes a mirror's on-screen rectangle.
  - **Settings:** `RES`, `SAMPLES` and `SET_OUT`, from the environment.
- `assets/*.png`: the 14 rooms, 1080×1920 RGBA (opaque).
- `assets/mirror.json`: where reflections go in the `mirror` room, as fractions of the frame: x 0.305–0.68, y 0.32–0.66. It's hand-tuned to sit just inside the mirror's frame; the glass's computed bounding box is x 0.295–0.701, y 0.316–0.665.
- `assets/rearview.json`: the same for the `rearview` room: the bounding box of the tilted glass, x 0.229–0.785, y 0.448–0.550. Tighten it by hand before using it.
- `preview.py`: draws `preview.png` from `assets/`, without Blender.
- `style.json`: every room's scene, camera and description, the render settings and the palette.

| room | shows |
|---|---|
| `lobby` | the neon lobby: "THE LAST HOUR / ESCAPE ROOM" in pink and blue, three posters, a counter |
| `speaker` | the parlour's ceiling corner with the speaker and its red LED; warm, clock at 60:00 |
| `wall` | the bookshelf wall, close; warm |
| `table` | a candlelit tabletop, for overlays (papers, photos) |
| `wide` | the whole parlour; warm |
| `redwide` | the parlour from the other side; red, clock at 10:00 |
| `mirror_text` | the mirror straight on with "ONE OF YOU / DOESN'T BELONG / HERE" in glowing lipstick; red |
| `mirror` | the blank mirror, for reflections; red |
| `corner` | the corner with the speaker and the chest; red |
| `door` | the door swung open onto bright light; warm |
| `reddoor` | the shut door; red |
| `parking` | a night parking lot: "THE LAST HOUR" on the building, a blue car under a street lamp, stars |
| `dash` | inside the car: the dashboard and windshield, from behind the front seats |
| `rearview` | inside the car, close on the rearview mirror |

## Reuse
```bash
./setup.sh kids-songs --bpy                          # from the repo root: adds bpy 5.3
cd kids-songs/escape-room-set
python build_set.py --list                           # the room names
RES=540x960 SAMPLES=8 python build_set.py mirror     # a draft into out/, about 11 s a room
python build_set.py lobby redwide                    # full size into assets/, about 80 s a room on 2 cores
python preview.py                                    # redraws preview.png
```
- **In a layout:** `bg='redwide'`, with `SET` in the episode's `build.py` pointing here, or `escape-room` as the set on the `make_video.py` command line.
- **A new room in this set:** add a scene function or switch, and a camera to `SCN`. Render it, look at it, and commit the PNG.

## Gotchas
- **Drafts can't replace the shipped rooms:** any `RES` or `SAMPLES` other than 1080x1920 at 14 writes to `out/`. `SET_OUT` overrides the folder.
- **Mirror rectangles are kept once they exist.** Delete a `<room>.json` to take the computed box. That box is axis-aligned around glass that the camera's roll tilts, so it spills a little past the frame.
- **Sprites in a mirror are reflections only:** the Last Hour's stranger (`fifth_grin`) appears only in `mirror=` entries, never in `chars`.
- **Text in the rooms** (the neon signs, the clock, the lipstick) is extruded Blender text in its built-in font.
- **Only `mirror` takes reflections.** The mirror is on the back wall, so `wide`, `redwide` and `corner` show it too, but only the `mirror` room has a rectangle (`rearview` has one for the car mirror).

## What it can't do
- **Still images:** there are no animated lights, flicker or moving doors. Every change means a re-render.
- **Fixed cameras:** each room has one camera. A new angle needs a new `SCN` entry and a render.
- **Portrait only:** the rooms are composed for 1080×1920.

## Dependencies (tested)
- bpy 5.3.0 (Blender as a Python module, Cycles on the CPU) with Python 3.13.18, and `../shorts-studio/lib3d.py`
- pillow 12.3.0 for `preview.py`

The rooms are built entirely from primitives and materials in code. No textures, models or other third-party assets are used.
