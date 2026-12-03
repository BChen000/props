# lowpoly-world

Ready-made outdoor worlds for the low-poly 3D Story Time with Kenji episodes, so a new episode picks its setting instead of building one. A world is:
- **A biome:** the ground, a ring of far ridges, and what grows or lies on it.
- **A time of day:** the sky, the sun or moon, the lights, the fog and the post look.
- **Optional weather:** snow, rain, dust, fog or lightning.
- **Optional settlements:** a village or a city skyline.
- **Crowds** in era palettes.

Each shot asks the world for a finished frame for `../conspiracy-kit`'s engine.

![preview](preview.png)

The preview shows nine worlds, each in a 9:16 shot from the clearing, drawn by `world_demo.py` with `../../shared/lowpoly-gl`:
- Top row: forest by day, snowy forest at night in falling snow, desert at dusk with dust.
- Middle row: a meadow village at golden hour with a medieval crowd, the Moon with Earth in the sky, a stormy sea in rain at the moment lightning strikes.
- Bottom row: the sea by day with a freighter, a city skyline at night, a forest on a foggy overcast day.

**Used in:** made in Dec 2026 for new 3D episodes, after 11 of the 13 3D episodes built their own sky, 8 their own buildings or rooms, 8 their own weather, 7 their own terrain, 7 their own people and 3 their own sea. It isn't in a posted video yet. Verified:
- **Preview:** `python3 world_demo.py` builds and renders the nine worlds in about 5 s on 2 cores (480×852 tiles, shrunk to 240×426).
- **Full-size frame:** a desert world at golden hour with dust, a person and a crowd of 30 is 70,244 triangles. It builds in 0.4 s, and each 1080×1920 frame takes 0.62–0.84 s with the post (bloom, grain, vignette) on 2 cores.
- **Episode path:** `World.frame()` without a renderer argument draws on `kit_shots.GLOBAL['R']`. It works with `meshkit.PARTS` empty, as in an episode's shots process that loaded `build/assets.npz`.
- **Part names:** the names a world predicts for that case (`_expected()`) match what `build()` made, for all nine preview worlds.

## Files
- `world.py`: the kit.
  - `World(biome, time, origin, seed, weather, features, prefix='world', keep_clear, clear)`:
    - `build()` adds the meshes to `meshkit.PARTS`.
    - `frame(cam, items, focus, gt)` returns `dict(items, cam, lights, env, adds, post)` for the engine.
    - The pieces of a frame on their own: `items(gt)`, `lights(focus, key, gt)`, `env(gt)`, `post(**over)` and `dynamic(R, cam, gt)`. `dynamic` rebuilds the sea and the snow, rain and dust every frame.
  - Placing things: `ground_z(x, y)` and `at(x, y, dz)` put anything on the ground; the clearing round the origin is flat, at z = 0. `crowd(name, n, center, radius, palette, arms_up, face)` stands people on the ground.
  - Lightning: `flash(gt)` and `flashes()`.
  - Settings at the top: the sky radius, the ground's fine and coarse extents, the clearing radius (16 m), the ridge radius, the shadow camera and the sea patch.
  - `TIMES`: day, golden, dusk, night, overcast, storm, space. Each has the sun or moon direction, key and fill light, sky gradient and glow, ambient, fog, stars, a sun or moon disc, how much the ridges are dimmed and hazed, and the post settings.
  - `BIOMES`: snow, forest, meadow, desert, lunar, ocean. Each has its ground colours, hill height, ridges, and the trees, rocks, bushes, flowers, cacti and scrub scattered on it. The desert has dunes and the Moon craters.
  - `PALETTES` for crowds: modern, medieval, navy, lab, military, winter.
  - `person(seed, arms_up, palette)`: `../lowpoly-sets`' person in those palettes.
  - Small props for scattering: `round_tree`, `rock`, `bush`, `cactus` and `flower`.
- `world_demo.py`: the preview sheet, or a 1080×1920 still of any world.
- `style.json`: the settings, the times and biomes, and the timings above.
- `preview.png`: the sheet above.

## Reuse
```bash
python3 world_demo.py                               # preview.png
python3 world_demo.py still snow night snow         # out/snow_night_snow.png, 1080x1920
python3 world_demo.py still ocean storm rain+lightning
python3 world_demo.py still meadow golden - village # '-' for no weather
```
In an episode built on `../conspiracy-kit`, define the world once, in `layout.py`, so the build and the shots get the same ground:
```python
# layout.py
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'lowpoly-world'))
import world
W = world.World('forest', 'dusk', origin=(0, 3000, 0), seed=7, weather='fog', features=('village',),
                keep_clear=[(0, -30, 6)])             # (x, y, r): keep trees out of a camera path or a set piece
```
```python
# build_sets.py, inside build()
L.W.build()
L.W.crowd('mob', 40, center=(0, 14), radius=7, palette='medieval', arms_up=0.3)
add('cart', my_cart.moved(L.W.at(4, 6)), (0.3, 0.2, 0.1))     # anything else, set on the ground with W.at()
```
```python
# shots.py
def s_village(t, x, gt):
    c = cam(L.W.at(3, -12, 1.8), L.W.at(0, 10, 2.0), 45, t)
    mine = [('cart', np.eye(4), dict(spec=0.2)), ('mob', np.eye(4), {})]     # plus the man and anything else
    return L.W.frame(c, mine, focus=L.W.at(0, 8), gt=gt, post=dict(dof=1.0, focus=dist(c, L.W.at(0, 8))))
```
- **Time of day mid-episode:** a second `World` with the same biome, seed and origin but another time and `prefix`. The ground is the same, and the sky, ridges and lights change. Build both.
- **Brighter or darker key:** `frame(..., key=0.6)`. For more lights, `frame(..., lights=[...])`.
- **Your own post:** `frame(..., post=dict(exposure=1.2))` overrides the time's post settings.

## Gotchas
- **Define the world once** (in `layout.py`). `build()` runs in the build step, and the shots run in another process that only has the saved meshes. The world rebuilds its ground function and part names from its settings, so both sides must use the same settings.
- **Keep worlds apart:** give each one its own `origin` (thousands of metres from the room and from the other worlds) and its own `prefix`. Its sky is 1.6 km across.
- **Stage the story in the clearing:** it's flat (z = 0) within `clear` metres of the origin. Beyond that the ground rolls, and it rises into a bowl that meets the ridges about 1 km out. Use `W.at(x, y)` for anything outside the clearing, and `keep_clear` to keep trees out of camera paths.
- **Shadows** come from the sun or moon as a directional light. Its shadow map covers about 90 m round `focus` (`SHADOW_FOV`), so aim `focus` at the subject. Outside that area everything is lit, without shadows.
- **The far ridges are unlit** (light and haze baked in when they're built), because the fog stays low over the ground. They match the time they were built for; build another world for another time.
- **The sea** is a wave patch 800 m wide in 5.8 m cells, rebuilt round the camera every frame, over a flat sea out to the horizon 6 m down. Storm waves reach about 5 m, so keep a storm camera well above the water.
- **Rain and snow** are drawn round a point 6 m in front of the camera. Streaks closer than 2.5 m fade out, so a drop by the lens doesn't cross the whole frame.
- **Lightning** needs `gt`. `flashes()` lists the flash times for timing a sound or a cut; a flash brightens the sky, adds a cold light and shows the bolt.
- **City windows** use lowpoly-gl's window shader (`mode=1`): lit at dusk, night and in storms, dark glass by day.

## What it can't do
- Crowds are static meshes. A shot can't walk or animate one person in a crowd; build the ones who move as their own parts.
- No roads, rivers, interiors or caves. There's one ground shape per biome: the seed, `clear` and `keep_clear` change it, and anything else needs its own `ground_z`.
- One shadow-casting light; no reflections on the sea beyond the specular highlight.
- No clouds as objects; overcast and storm skies are gradients.

## Dependencies (tested)
- Python 3.13.18, numpy 2.5.3, Pillow 12.3.0
- moderngl 5.13.0 over EGL (Mesa llvmpipe, LLVM 20.1.2) through `../../shared/lowpoly-gl`
- `../conspiracy-kit` (`kit_build`, `kit_sets`, `kit_vehicles`, and `kit_shots` for the engine path) and `../lowpoly-sets` (`mountains`, `person`)
