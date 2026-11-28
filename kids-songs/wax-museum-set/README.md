# wax-museum-set

The 9 Blender rooms of The Wax Museum, pre-rendered at 1080×1920 for `../shorts-studio`.
- **The gallery:** a long green hall with spotlit wax pedestals behind velvet ropes, gold-framed paintings, a chandelier and a back door. It's seen from four cameras and lit for night, dark or the back door.
- **Other rooms:** the curator's office, the guard's monitor booth, the back-room workshop, and the sunlit entrance.

![preview](preview.png)

**Used in:** The Wax Museum (`../the-wax-museum`), which uses 8 of the 9 rooms; `door` is spare. Merged from matthewL687/shorts-studio-kenji, where the rooms were `props/sets/wax_museum/`.
- **Verified, Nov 28, 2026:**
  - `python build_set.py gallery` with bpy 5.3.0 re-rendered the gallery in 94 s on 2 cores. It matched `assets/gallery.png` to within Cycles noise: mean difference 0.04/255, and 0.001 % of pixels off by more than 8/255.
  - The other 8 rooms weren't re-rendered.

## Files
- `build_set.py`:
  - **Scenes:** `gallery(mode)` (night, dark, door or morning), `office()`, `booth()`, `workshop()` and `entrance()`.
  - **Cameras:** the `SCN` table gives each room a scene and a camera (location, target, lens in mm, roll in degrees).
  - **Settings:** `RES`, `SAMPLES` and `SET_OUT`, from the environment.
- `assets/*.png`: the 9 rooms, 1080×1920 RGBA (opaque).
- `preview.py`: draws `preview.png` from `assets/`, without Blender.
- `style.json`: every room's scene, camera and description, the gallery lighting modes, the render settings and the palette.

| room | shows |
|---|---|
| `gallery` | down the gallery at night: pedestals both sides, the chandelier, the back door at the end |
| `pedestals` | across to the right-hand pedestals, night; figures stand on them with feet at about y 1010–1180 |
| `pairs` | along the left-hand pedestals, night; three figures fit at three depths |
| `dark` | down the gallery with the spotlights off; brighten it with `gain` (the episode uses 1.4–1.9) |
| `door` | the back door at the end of the gallery, lit red (spare) |
| `office` | the curator's office: a desk with a green banker's lamp, shelves of wax heads |
| `booth` | the guard booth: a desk, six green monitors and a red TV |
| `workshop` | the back-room workshop: a long table under a hanging lamp, shelves of wax heads |
| `entrance` | the entrance in daylight: open doors onto white light, "MUSEUM OF WAX", one pedestal |

## Reuse
```bash
./setup.sh kids-songs --bpy                          # from the repo root: adds bpy 5.3
cd kids-songs/wax-museum-set
python build_set.py --list                           # the room names
RES=540x960 SAMPLES=8 python build_set.py gallery    # a draft into out/
python build_set.py office booth                     # full size into assets/, about 1.5 min a room on 2 cores
python preview.py                                    # redraws preview.png
```
- **In a layout:** `bg='pairs'`, with `SET` in the episode's `build.py` pointing here, or `wax-museum` as the set on the `make_video.py` command line.
- **A morning gallery:** `gallery("morning")` is in the script, but no room uses it. Add `"morning_gallery": (lambda: gallery("morning"), <a camera from SCN>)` to `SCN` and render it.

## Gotchas
- **Drafts can't replace the shipped rooms:** any `RES` or `SAMPLES` other than 1080x1920 at 14 writes to `out/`. `SET_OUT` overrides the folder.
- **The dark gallery is very dark** on purpose. The Wax Museum brightens it per shot with `gain` (1.9 under Leo, 1.4 under the hands overlay with `dim` 0.8).
- **Figures on pedestals:** a figure's feet must land on its pedestal's top. In The Wax Museum's layout that's feet at y 990–1190 in `pedestals` and `pairs`, with heights 500–1000 by depth.
- **"MUSEUM OF WAX"** is extruded Blender text in its built-in font.
- **No mirror rectangles:** none of these rooms has a mirror.

## What it can't do
- **Still images:** there are no moving lights or opening doors. Every change means a re-render.
- **Fixed cameras:** each room has one camera. A new angle needs a new `SCN` entry and a render.
- **No people:** the waxworks are character sprites from the episode, composited on top.

## Dependencies (tested)
- bpy 5.3.0 (Blender as a Python module, Cycles on the CPU) with Python 3.13.18, and `../shorts-studio/lib3d.py`
- pillow 12.3.0 for `preview.py`

The rooms are built entirely from primitives and materials in code. No textures, models or other third-party assets are used.
