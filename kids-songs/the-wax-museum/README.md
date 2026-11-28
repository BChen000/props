# the-wax-museum

The complete code behind The Wax Museum (Story Time with Kenji, 3D rooms; 86.97 s, 2,609 frames, 1080×1920, 30 fps), built with `../shorts-studio` in the rooms of `../wax-museum-set`.

Leo takes a job as the night guard at an old wax museum. The wax king turns to face the other way, and the next night the queen is holding his hand.
- **New figures:** every week a new figure appears with no delivery and no sculptor: a hiker, a delivery driver, a girl with a phone. Then the news reports three people missing, the same three.
- **The curator** never leaves her office. She smiles: "We don't make them, dear. They walk in."
- **The back room:** that night every figure has turned to stare at it. On its table lies a half-finished figure in a guard's uniform, with his face.
- **The ending:** he runs, but his legs are stiff, and his hands are smooth and cold. In the morning the curator unlocks the doors and smiles at the new figure by the entrance: a night guard with a flashlight and a look of terror.

![preview](preview.png)

**Used in:** The Wax Museum, the second example story of matthewL687/shorts-studio-kenji (`examples/*42*`), merged here Nov 28, 2026.
- **Verified:** `python build.py` rebuilt the video in 155 s on a 2-core cloud session. The original repo's `make_video.py story42 layout42 wax_museum` ran on the same machine, and every output was byte-identical: `voice.wav`, `shots.json`, `music.wav`, the 16 shot files and the final mp4.
- **Also checked:** `--cast` and `--overlays` redrew all 18 sprites and 3 overlays byte-identical (Chrome 153), and `--stills` took about 2 s with the voice cached.

## Files
- `story.py`: `TITLE` (the hook card: "The wax figures kept moving..." / "and every week there was a new one") and the 16 `SHOTS` as (narration, shot key, picture note).
- `layout.py`: each shot's room, characters, camera move, overlay, brightness and caption height.
- `cast.txt`: the 18 sprites.
  - **Leo:** neutral or afraid holding a flashlight (`hold flash`), afraid without one (`leo_fear_plain`), arms down (`leo_down`), and two wax versions (afraid with the flashlight, and blank).
  - **The curator:** smiling and neutral.
  - **The waxworks:** the king and queen (standing, turned, holding hands), the hiker, the driver and the girl with her phone.
  - **Staring versions:** `*_stare`, the waxworks grinning.
- `overlays.py`: the three full-frame props: `news` (the TV with three MISSING photos), `hisface` (the new figure's half-finished face) and `hands` (glossy wax hands).
- `assets/sprites/`, `assets/overlays/`: those, drawn (600×1000 and 1080×1920 PNGs).
- `build.py`: runs `../shorts-studio/make_video.py` with this folder's files, `../wax-museum-set/assets` and the `sinister` music. Options: `--stills`, `--only`, `--cast`, `--overlays` and `--preview`. It's the same file as in `../the-last-hour` apart from `NAME` and `SET`.
- `style.json`: the episode's facts: hook, length, shots, cast and music.
- `preview.png`: the middle frame of each of the 16 shots, then the cast with sprite names.

| # | shot | room | move | notes |
|---|---|---|---|---|
| 0 | museum | gallery | push | the hook card is up for the first 3.6 s |
| 1–4 | king, queen, newfig, figures | pedestals, pairs | push_slow, pan_r, push, pan_l | waxworks on pedestals, 500–1000 px tall by depth |
| 5 | news | booth | push | overlay `news`, Leo afraid in the corner |
| 6–7 | curator, smile | office | push, push_slow | captions at y 520, above the desk |
| 8 | footsteps | dark | shake | the dark gallery brightened (`gain` 1.9) |
| 9 | turned | pairs | push | the `*_stare` sprites, gallery darkened (`gain` 0.75) |
| 10 | backroom | workshop | push | `leo_wax_blank` lying on the table (rotated 90°) |
| 11 | hisface | workshop | push_slow | overlay `hisface`, the room blurred and dimmed to 0.6; caption at y 420 |
| 12 | legs | dark | push_fast | `leo_fear_plain` (no flashlight) |
| 13 | hands | dark | shake | overlay `hands`; caption at y 420 |
| 14 | morning | entrance | pan_r | the curator and Leo, now wax, on the pedestal |
| 15 | ending | entrance | push_slow | Leo's wax figure up close, the room dimmed to 0.85; caption at y 470 |

## Reuse
```bash
./setup.sh kids-songs                  # from the repo root, once per session
cd kids-songs/the-wax-museum
python build.py --stills               # speaks the 16 shots (a bit over a minute), then out/work/stills.png
python build.py                        # out/the_wax_museum.mp4, about 1.5 min more on 2 cores
python build.py --only 10              # re-render the back-room shot only, then re-join
```
To make a new episode, follow "A new episode" in `../shorts-studio/README.md`. This one is the better template for still figures (wax and stare sprites don't bob), a character lying down (the sixth `chars` field rotates a sprite), a dark room brightened per shot, and a TV news screen.

## Gotchas
- **Still figures need the names:** a sprite only stands still if its name contains `wax` or `stare`. Leo's wax figure is `leo_wax`, so it holds still in the last two shots.
- **Lying down:** `("leo_wax_blank", 530, 1140, 860, 0, 90)` rotates the sprite 90° with `expand`, so the feet y and height refer to the upright sprite. Place it by eye with `--stills`.
- **The news photos** are the hiker, driver and girl drawn alive (smiling) with `mini()` inside the overlay, not their wax sprites.
- **The `door` room is spare.** The back room is entered by cutting straight to `workshop`.

## What it can't do
- It's one finished story. A new story needs its own story, layout, cast and overlays; the rooms, characters and pipeline carry over.
- Leo turning to wax is a cut between sprites and overlays, not a transformation.

## Dependencies (tested)
- `../shorts-studio` and `../wax-museum-set`, imported by path, so keep the `kids-songs/` layout.
- Everything listed in `../shorts-studio/README.md` (Python 3.13.18, kokoro-onnx 0.6.1, sherpa-onnx 2.0.3, pillow 12.3.0, ffmpeg 6.1.1, Chrome only for `--cast` and `--overlays`).

Everything on screen is drawn or rendered from code and the music is synthesized. No photos or third-party assets are used.
