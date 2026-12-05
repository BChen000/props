# channel-art: The Blocksplained profile picture (800×800) and banner (2560×1440), rendered in the minecraft-market village with the game's own textures and font.

![preview](preview.png)

**Used in:** GJ's Rabbit Tales channel, rebranding to Blocksplained (Dec 5 2026). The YouTube name couldn't be changed yet, so the new name is on the banner. "Explained in Blocks" was taken; GJ picked "Blocksplained" for a channel covering science, history, philosophy and economics. Verified from a fresh copy: `make_art.mjs` redrew both images pixel-identical to the delivered ones.

## Files
- `make_art.mjs`: settings at the top (`NAME` parts and colours, `TAGLINE`, both cameras). The banner is the crowd at the apple stall with the name in the game font (yellow BLOCK, green SPLAINED) and the tagline between an emerald and an apple, on a dark band; everything sits inside YouTube's 1546×423 safe area. The profile is a close-up of the farmer villager.

## Reuse
Run `../minecraft-market/get_assets.py` first, then `node make_art.mjs` (about 40 s): `out/banner_2560x1440.jpg`, `out/profile_800x800.png`. A new name: change `NAME` (and `NAME_SCALE` if it gets long) and check it against the safe area.

## Gotchas
- The tagline's size is fitted to 1300 px; a longer one gets smaller rather than leaving the safe area.
- The scene time (`t`) matters: at 12–16 s the crowd is at the stall; the villager hops at 13.2, 14.6, 15.8, 16.9 and 17.6 s.

## What it can't do
- No logo mark of its own: the profile is a frame of the village, not a drawn icon.

## Dependencies (tested)
Same as `../minecraft-market` (Node 22, Playwright 1.63, Chrome, three.js 0.170.0).
