# block-buster: The Block Buster, Bricksplained's buff Sussy Steve, carrying a sticky piston with an end rod.

![preview](preview.png)

**Used in:** Bricksplained (formerly Blocksplained), Dec 6 2026. GJ's brief: a new character on buff Steve's body, with Sussy Steve's head and maid outfit, whose weapon is a sticky piston with an end rod, carried in one hand. The anatomy was measured from GJ's front-view buff Steve picture: an 8-voxel head, then everything in voxels from that. `node render.mjs ref` draws him at the picture's own scale to check against it. GJ's notes along the way: small head and no neck; upward-tilting clavicles; slightly thinner shoulders, with the sleeve the arm's size; the forearm a little smaller than the upper arm, with a slight bend between them; arms not glued together (a gap at the elbow, and space between arm and waist); the sides from ribs to waist a smooth ramp, not pixel steps; abs (soft, no hard shadow) and knees; legs a touch thicker than buff Steve's but with his taper; grippy hands with fingers; fingers round the piston's stone part, not the rod; no pecs (a pec line in the cloth only). Verified from a fresh clone: `get_assets.py`, `render.mjs` and `render.mjs ref` redrew all five stills pixel-identical to the ones GJ reviewed.

| Part | Size (voxels) |
|---|---|
| Height | 64 (Sussy Steve: 32) |
| Head | Sussy Steve's 8 × 8 × 8 head and hat layer, straight on the shoulders (no neck) |
| Upper chest | 22.4 wide, its top tilting up from 55 at the shoulders to 56.3 at the neck (the clavicles); the lower chest is 20.4 wide |
| Shoulders | a puff sleeve the upper arm's size (like buff Steve's), its inner edge under the chest, which is what makes the shoulder read slimmer |
| Upper arm, forearm | 7.8 (`AW`) and 7.4 (`FW`), lined up on the outside; a 0.5 gap at the elbow and a slight resting bend (`BEND`, -0.22) |
| Ribs → waist | one smooth taper (a ramp, not steps) from 14 to 10.4, with a small ramped flare each side (the obliques); a 2 × 4 six-pack only 0.3 out of the apron, casting no shadow |
| Hips (skirt) | 12.2 wide |
| Leg | buff Steve's taper, a touch thicker: thigh 7.8 (the skirt and its frill over the top) down to height 14, knee 5.2 with a kneecap, shin 3.2, Mary Jane 4 |
| Hands | wrist 4.6, palm 3.6 thick, four fingers and a thumb; the free hand curls in like buff Steve's |
| Weapon | sticky piston 10 (`PISTON`), end rod 14 (`ROD`) |

## Files
- `block_buster.js`: `makeBlockBuster(THREE, IMG)` builds him from boxes with painted pixel faces (`ramp()` tapers a box's sides, `gable()` slopes its top); colours, head scale and weapon size in `SETTINGS`. It returns the parts `makePlayer` has (`root, body, head, armR, armL, legR, legL, hand`, `kind: 'player'`), so `pose()` from the three.js Shorts drives him, plus the joints `foreR/foreL` (elbows), `handR/handL` (wrists), `shinR/shinL` (knees), `grip`, `weapon` and `setArmed(on)` (false: drops the piston and shows a free right hand). `makePistonHammer()` builds the weapon on its own (`weapon.userData.strikeY` is the rod's tip).
- `preview.html`, `render.mjs`: the hero pose (holding the piston out, rod up) from the front, three-quarter, side and back → `out/`; `ref` mode renders the orthographic front view at 7.5 px a voxel.
- `get_assets.py`: piston textures from the client jar, three.js r170.

## Reuse
```bash
python3 get_assets.py --jar 26_3.jar && node render.mjs && node render.mjs ref
```
In a Short: `IMG.sussy` = `../mascots/assets/sussy_steve.png`, `IMG.piston_side / piston_top_sticky / piston_bottom` from the jar, then `const bb = makeBlockBuster(THREE, IMG); scene.add(bb.root);`.

## Gotchas
- Aim the weapon with `grip.rotation.x` (it turns hand and piston together, so the fingers stay on the stone): `grip.rotation.x = rodPitch - (armR.rotation.x + foreR.rotation.x)`. `rodPitch = -Math.PI / 2 + 0.3` stands the rod up, leaning forward (the hero pose: arm `-0.3`, out `-0.2`, forearm `-1.25`).
- Armed with the arm hanging straight, the piston (beside the palm, towards the body) runs into his thigh: bend the elbow, or `setArmed(false)`.
- The fingers stretch to the piston's edge from `PISTON`; sizes 8–12 work.
- He is twice Sussy Steve's height: frame shots wider (the hero camera sits 10.8 blocks back).

## What it can't do
- No facial expressions (Sussy Steve's face as is) and no skin file: he's a box model with painted faces, not a 64×64 skin.
- The fingers are fixed: a grip on the right hand, a claw on the left.

## Dependencies (tested)
Node 22 + Playwright + Chrome (SwiftShader), three.js 0.170.0, Python 3 (for `get_assets.py`).
