# mascots: Blocksplained's two mascots, Blockrates and Sussy Steve, plus the channel banner and profile picture that show them.

![preview](preview.png)

**Used in:** GJ's Blocksplained channel art (Dec 5 2026). Blockrates (a Socrates pun: bald, white beard, laurel wreath, toga with a gold sash, sandals) is drawn pixel by pixel in `make_blockrates.py`. Sussy Steve is GJ's own original maid skin, with a hot-pink bow tie on the jacket layer (`assets/sussy_steve.png`, bow tie included). Verified from a fresh copy: all four scripts redrew both skins, the banner and the profile picture pixel-identical to the delivered ones.

## Files
- `make_blockrates.py`: draws the Blockrates 64×64 skin → `out/blockrates.png`. A copy of the delivered skin is in `assets/blockrates.png`.
- `add_bowtie.py [base_skin.png]`: adds the pink bow tie (settings at the top) → `out/sussy_steve.png`.
- `render_mascots.py`: renders both skins in 3D with skinview3d in headless Chrome (Blockrates turned right, Sussy Steve turned left and waving) → `out/r_a.png`, `out/r_b.png` on transparent backgrounds.
- `make_art.py`: builds `out/banner_2560x1440.png` and `out/profile_800x800.png` from the renders, with the game's oak planks, grass and font read from the client jar. The name is drawn in two colours from `NAME_A` (yellow, default `BRICK`) and `NAME_B` (green, default `SPLAINED`): GJ renamed the channel Bricksplained on Dec 6 2026; `NAME_A=BLOCK` draws the first banner.

## Reuse
Put GJ's Sussy Steve base skin at `assets/sussy_steve_base.png` and his client jar at `26_3.jar` (or set `MC_JAR`); neither is committed. Then `npm i`, `python3 make_blockrates.py`, `python3 add_bowtie.py`, `python3 render_mascots.py`, `python3 make_art.py` (about 15 s in total). The skins drop into skinview3d, Blender rigs or the three.js Shorts like any 64×64 skin.

## Gotchas
- `assets/sussy_steve.png` already has the bow tie; `add_bowtie.py` is only for a new base skin.
- The bow tie sits on the jacket overlay at (21–26, 36–38); a base skin with a different collar may need those pixels moved.
- The subtitle is drawn at scale 3 so it clears both mascots; a longer tagline needs a smaller scale.

## What it can't do
- No animation rigs or expressions of their own: the renders are single poses.

## Dependencies (tested)
Python 3 with Pillow and Playwright (Chromium, SwiftShader WebGL), Node with skinview3d 3.4.1.
