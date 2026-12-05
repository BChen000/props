# giant-king

The complete code behind The Giant King (Fedora Fables, Dec 4 2026; 74.0 s, 28 lines, 1080×1920, 30 fps), a Norse myth in The Pearl Vase's no-outline look.

Thor marches into the giant king's hall and loses three contests in one night: he can't empty a drinking horn, can only lift one paw of a cat, and an old nanny wrestles him to one knee. Next morning the king tells him the truth: the horn's other end was in the ocean, the cat was the serpent around the world, and the old woman was Old Age. Thor raises his hammer, but the castle vanishes into the mist, and the sea still pulls back every day trying to refill.

![preview](preview.png)

**Title:** Why the Sea Goes Out Every Day. **Thumbnail:** Thor straining under the giant cat, caption "his might," (`THUMB_T = ('pulled', 1.2)`). **Render:** about 26 min on 2 cores.

**How to make it:** run `./setup.sh stickman-stories` from the repo root once, then `pip install praat-parselmouth` (the narrator needs it). Then run `python build.py` in this folder. `python build.py --thumb` writes `out/thumb.png`.
- **Shared parts:** the look, cast, cameras and narrator live in `../myth-kit` (see its README); the renderer is `../ballhead-toon`.
- **Before a render:** speak the narration alone (`python ../myth-kit/narrate_only.py .`, about a minute), then check it by pitch (`python ../myth-kit/prosody_check.py . --plot`) and by speech recognition (`shared/narration-check`).
- **GJ's notes that shaped it** (Dec 4 2026): stories from mythology and folklore of different places, with a build-up to the ending so viewers keep watching; characters of our own; no voice that "moans". After an ElevenLabs example he asked for our own unique voice that ends every sentence low, never high like a question. That voice is `../myth-kit/narrator.py`.
- **YouTube copy:** `YOUTUBE` in `story.py`. GJ asked for real descriptions for these three (a two-line premise without the twist, the myth it's based on, hashtags), not the title repeated.
