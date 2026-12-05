# blue-jackal

The complete code behind The Blue Jackal (Fedora Fables, Dec 4 2026; 72.6 s, 33 lines, 1080×1920, 30 fps), a Panchatantra fable from India in The Pearl Vase's no-outline look.

A skinny jackal running from the town dogs lands in a vat of blue dye. Back in the jungle nobody has seen a blue animal, so he says the gods made him king, and the lion, tiger and elephant serve him. He chases every other jackal out so none can smell what he is. At the full moon his old pack howls, he can't hold it in and howls back, and he flees leaving blue footprints: you can change your color, but not who you are.

![preview](preview.png)

**Title:** The Jackal Who Turned Blue and Became King. **Thumbnail:** the crowned blue jackal grinning, caption "jackal." (`THUMB_T = ('blue', 0.9)`). **Render:** about 40 min on 2 cores (the jungle is the slowest set).

**How to make it:** run `./setup.sh stickman-stories` from the repo root once, then `pip install praat-parselmouth` (the narrator needs it). Then run `python build.py` in this folder. `python build.py --thumb` writes `out/thumb.png`.
- **Shared parts:** the look, cast, cameras and narrator live in `../myth-kit` (see its README); the renderer is `../ballhead-toon`.
- **Before a render:** speak the narration alone (`python ../myth-kit/narrate_only.py .`, about a minute), then check it by pitch (`python ../myth-kit/prosody_check.py . --plot`) and by speech recognition (`shared/narration-check`).
- **GJ's notes that shaped it** (Dec 4 2026): stories from mythology and folklore of different places, with a build-up to the ending so viewers keep watching; characters of our own; no voice that "moans". After an ElevenLabs example he asked for our own unique voice that ends every sentence low, never high like a question. That voice is `../myth-kit/narrator.py`.
- **YouTube copy:** `YOUTUBE` in `story.py`. GJ asked for real descriptions for these three (a two-line premise without the twist, the myth it's based on, hashtags), not the title repeated.
