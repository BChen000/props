## The channel: Bricksplained ({HANDLE})
Science, history, philosophy, economics and computer science explained in Minecraft, in about a minute. Three.js scenes rendered in headless Chrome with the game's own textures, skins, font and sounds. Read the `blocksplained/` section of CLAUDE.md first (the folder keeps its old name).

**This machine**
- Minecraft's files are downloaded already. Give them to each Short's `get_assets.py` as `--jar "$MC_JAR" --index "$MC_INDEX" --objects "$MC_OBJECTS"`. Never copy them anywhere else, and never commit them.
- Chrome is at `$CHROME` and Playwright at `$PLAYWRIGHT`. `render.mjs` reads both.
- Voice: GJ's offline narrator, `shared/gj-voice/say.py` (its models are installed). Place the read with the Short's narration tools the way the README places GJ's read, and time the captions from it. No statement may end on a rising pitch, only real questions: check with the voice's tools and bend any that rise.

**What to make**
- A new topic, not one of the recent uploads, explained correctly. Today's idea below is a good start.
- Copy the closest Short into the work folder and change it. Explainers: `minecraft-market`, `minecraft-inflation` and `minecraft-gdp`. Puzzle stories: `fence-two-sum`, `washing-machine-puzzle` and `monty-hall`. A presenter on a stage: `insider-trading`.
- Each new Short must look clearly different from the last one: a new place, new sets and a new game GUI moment (CLAUDE.md explains why).
- Use the channel's characters as CLAUDE.md describes them. Keep it suitable for a general audience: many Minecraft viewers are young.
- 35–75 s. Captions are 1–3 words, timed to the voice.
- Render as two halves in parallel, as the READMEs do, then join them and mux in the mix.

**YouTube copy** (CLAUDE.md): the title is "<Topic> in Minecraft". The description is two lines: a question, then "<topic>, explained in under a minute." After them come the hashtags the channel uses. `pinned_comment` is a question for viewers. The thumbnail is a frame with no text (`render.mjs thumb`).
