# kenji-channel-art

The profile pictures and banner of Fedora Fables, GJ's channel for the ball-head Shorts (`../../stickman-stories`, Dec 2026): Kenji, the channel's storyteller, drawn flat with heavy outlines by `../../stickman-stories/ballhead-toon`, standing in a library at night that Blender renders with Cycles.

![preview](preview.png)

**Used in:** the channel art GJ asked for on Dec 2, 2026: "a new profile picture with this style for storytime with kenji and banner as well. It could be stickman or just a logo". He then started a new channel for the ball-head Shorts and named it Fedora Fables, the name suggested for it, and posted The Thump-Thump Road, The Pearl Vase and Castle Bees there the same day. That name is the banner's default, and `--title` puts any other on it. The prop stays in kids-songs, where it started.
- **Kenji:** a ball-head in the grey fedora and dark hoodie of the hooded man from Story Time with Kenji's 3D episodes, with brown pants and a knowing smile. He holds an open storybook whose pages glow.
- **`avatar.png` (the stickman option):** Kenji close up, with the fireplace and the shelves soft behind him.
- **`avatar_logo.png` (the logo option):** his fedora on an open storybook, outlined like a sticker, on a teal disc with a gold ring. It still reads at 48 px.
- **`banner.png`:** the whole library. Kenji stands at the left of the part every device shows, with the name in two lines beside him: white, then gold, in the captions' Montserrat ExtraBold. The fireplace and the armchair with its lamp and window only show on desktop and TV. On TV the floor, the rug and the tops of the shelves show too.
- **A few things on the shelves and the mantel come from the channel's stories:** a castle at dusk in the painting and a straw beehive (Castle Bees), a pearl vase (The Pearl Vase), a little red car on the side table (The Thump-Thump Road). There are also an hourglass, a globe and a small skull.
- **Checked:**
  - **Fresh clone of the branch:** `get_fonts.py` fetched the kit's fonts. Given the shipped run's plates, `make_art.py --preview` and `--title "Story Time|with Kenji"` rebuilt all seven images byte-identical.
  - **`library.py` from the clone:** its draft plates (`PLATE_SCALE=0.2 PLATE_SAMPLES=8`) matched the original folder's to within 6/255 on a few pixels (Cycles threads), and its five textures were byte-identical.
  - **Full plates:** at 128 samples on 2 cores, the banner took 21 min and the avatar 9 min.
  - **Looked at:** both avatars as circles at 240, 98 and 48 px, and the banner against YouTube's crops (`banner_check.png`).

## Files
- `layout.py`: shared by the other scripts.
  - **The room:** its measures, and where the fireplace, shelves, window, chair, lamp and table go.
  - **The two cameras** (eye, target, vertical field of view, size, depth of field) and where Kenji stands for each.
  - **YouTube's sizes and safe areas.**
- `library.py`: the Blender set and its plates (bpy 5.3, Cycles on the CPU).
  - **Settings at the top:** samples, scale, the palettes, and the power of the fire, lamp, candles, picture lights, moon and fill.
  - **Writes** `out/plates/banner.png` and `out/plates/avatar.png`.
  - **Textures:** the rug, the painting, the night outside, the wallpaper and the globe are drawn with numpy into `out/tex` first.
- `kenji.py`: Kenji.
  - **`LOOK`:** his look, a `people.Person` look from the kit, so he can walk into an episode.
  - **`book()`:** the open book.
  - **`pose()`:** stands him holding it.
  - **`draw()`:** renders the cut-out from a plate's camera (the people half of `../../stickman-stories/thump-road/hybrid.py`).
- `make_art.py`: puts it all together.
  - **Settings at the top:** the title, its colours and sizes, Kenji's expression, the book's glow, the sparks, and the logo's disc, ring and hat.
  - **Writes** `out/avatar.png`, `out/avatar_logo.png`, `out/banner.png` and `out/banner_check.png`.
- `style.json`: the colours, sizes, cameras and safe areas.
- `preview.png`: the banner, with both profile pictures cropped round as YouTube shows them.

## Reuse
```bash
./setup.sh stickman-stories --bpy --no-models   # the kit's fonts, moderngl, and Blender 5.3 as a Python module
python library.py                    # the two plates: ~30 min on 2 cores (banner 21, avatar 9)
python make_art.py --preview         # the art and preview.png, ~10 s
python make_art.py --title "Story Time|with Kenji" --tag kenji   # another name: out/banner_kenji.png, out/banner_check_kenji.png
PLATE_SCALE=0.3 PLATE_SAMPLES=24 python library.py --force   # draft plates, ~45 s; make_art blows them up to size
```
- **Upload:** YouTube Studio → Customization → Branding. The banner is exactly 2560×1440. The avatars are square, and YouTube crops them round.
- **Another name:** use `--title "line one|line two"`. Each line shrinks to fit 1000 px, so a long name gets smaller instead of running out of the safe area.
- **Kenji in an episode:** `kenji.LOOK` goes straight into the kit's `people.Person`, and `kenji.book()` is a prop for `stage.attach()`.
- **Another camera or pose:** change `layout.CAMS` and `layout.KENJI`. Kenji is drawn from the same camera as the plate, so he stays standing on the rug. Re-render that plate.

## Gotchas
- **Safe areas:** every device shows only the middle 1546×423 of the banner, and desktop shows a 2560×423 strip across the middle. Kenji and the name stay inside the middle box. `banner_check.png` outlines both boxes and shows the avatars at 240, 98 and 48 px, so check it after any change.
- **The fire is raised.** The firebox floor is at 0.36 m, so the fire falls inside the desktop strip; on a floor-level hearth it was cut off at the strip's bottom edge.
- **Things on the mantel sit in front of the chimney breast.** At the mantel's middle they were inside it: the candles vanished and only the clock's face showed.
- **The firebox has no specular.** Seen at a grazing angle, its soot reflected the firelight and turned beige. The logs' bark has no specular either.
- **Flames under AgX:** bright orange emission turns white-pink, so the flames' emission stays near 3. The colour comes from a yellow core to orange edges to red tips, and the edges and tips are see-through.
- **Kenji's light is the kit's `sunny`, not a warm one.** It keeps the reference's cream head with light blue underneath. The book's light does the warming:
  - a wide screen-blended glow on the room, drawn before Kenji;
  - a warm wash under his head, limited to his drawing;
  - a small glow on the pages.
  One big glow drawn over him washed out his face, as `../../stickman-stories/channel-art` also found.
- **Sparks stay beside the book.** Sparks spread over his face looked like a rash at 98 px.
- **Draft plates** are scaled up to full size by `make_art.py`, so the whole composition can be checked before the full render.

## What it can't do
- **Kenji isn't in the Blender scene.** He's drawn over the plates: he has a soft 2D shadow on the rug but no reflection in the floor, and the firelight doesn't move on him.
- **One typeface for the name:** the kit's Montserrat ExtraBold. There's no other title style.
- **No video intro, end screen or watermark.**

## Dependencies (tested)
- `../../stickman-stories/ballhead-toon` (its `people`, `stage`, `toon3d`, `post3d`), imported by path; its fonts come from its `get_fonts.py`.
- Blender 5.3.0 as the `bpy` module (`setup.sh --bpy`), Cycles on the CPU with OpenImageDenoise.
- Python 3.13.18, numpy 2.5.3, opencv 5.0.0, skia-python 144.1, moderngl 5.13.0 (EGL on Mesa llvmpipe).

Everything is made from code: no photos, no downloaded models or textures.
