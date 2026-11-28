# channel-art

The Sticks & Stories profile picture (800×800) and banner (2560×1440), drawn with skia-python in the channel's look (`../stick-kit`): stick-legged people with big round heads under warm lamp light in a dark room.

![preview](preview.png)

**Used in:** the Sticks & Stories channel (Nov 2026). GJ hasn't confirmed the name yet; `--name` redraws everything in about 3 s. From a fresh clone, `python make_art.py --preview` redrew the three images and `preview.png` byte-identical.
- **Profile picture:** a boy in a yellow hoodie reading under a hanging lamp, with a "..." speech bubble. `avatar_yellow.png` is the same boy on plain yellow.
- **Banner:** the name and tagline in the middle, with a waving schoolgirl and a dog beside them. Two lamp-lit scenes sit at the sides: a boy reading on a stack of books, and an old man with a cane beside his parrot.

## Files
- `make_art.py`: the settings at the top hold the name, tagline, colours, sizes, the safe area and the looks of the five figures.
  - It writes `out/avatar.png`, `out/avatar_yellow.png`, `out/banner.png` and `out/banner_check.png` (the safe areas outlined).
  - `--preview` also redraws `preview.png` here.
- `style.json`: the sizes, safe areas, colours and text.
- `preview.png`: the banner over the two profile pictures, cropped round as YouTube shows them.

## Reuse
```bash
python make_art.py                                   # out/avatar.png, out/avatar_yellow.png, out/banner.png
python make_art.py --name "Stick Tales" --tagline "short stories, long twists..."
```
- **Upload:** YouTube Studio → Customization → Branding. The banner is exactly 2560×1440, and the avatar is square and read as a circle.
- **Name length:** the name is shrunk to fit the safe area, so a long name gets smaller rather than cut off. Two words joined by "&" put the "&" in yellow.

## Gotchas
- **Safe areas:** every device shows only the middle 1546×423 of the banner, and desktop shows a 2560×423 strip. The name, tagline and the two small figures stay inside the middle box; the side scenes are desktop-only. `banner_check.png` outlines both boxes, so check it after changing anything.
- **The glow sits behind the reader.** Drawn in front, the light from the book washed his face out.

## What it can't do
- No logo mark or watermark, and no video intro.
- Text uses the DejaVu Sans Bold of the story kit; there's no other typeface.

## Dependencies (tested)
- `../stick-kit` and `../../kids-songs/storytime-kit`, imported by path.
- Python 3.13.18, skia-python 144.1, numpy 2.5.3, pillow 12.3.0
- DejaVu 2.37 fonts, fetched by `setup.sh`

Everything is drawn from code. No photos or third-party images are used.
