# autopilot

Claude runs the Marble Pop 3D and Bricksplained channels from this repo, on GitHub Actions (free for public repos), and the two owners review every Short in Nova's **Autopilot** app before it goes up.

**Twice a day** (`.github/workflows/autopilot.yml`, 6:07 am and 6:07 pm New York):
1. **Report** (mornings): `report.py` reads yesterday's numbers from the ytracker recorder. Claude (no tools) writes what worked and 5 ideas per channel.
2. **Plan:** `plan.py` decides what to make. Each batch is 7 Marble Pop Shorts (the owners' default since Dec 8 2026): 4 staircase variations, 2 repeats of popular formats and 1 new explainer, set in `config.json` (`batch`). Every staircase Short gets its own song, number of tiles, tile size, tile shape, tile colour, orientation, camera angle and number of marbles, all different within a batch and the least used first, from the lists in `config.json` (`stairs`). The repeats go down the `popular` list, skipping the last batches' formats, and the explainer takes the next unused topic from `learn`. Mornings also make one Bricksplained Short. A channel switched off in Nova (**Make on schedule**, under Review's Make buttons and in Settings → Making Shorts; the `making` key of the `ap-settings` entry) gets nothing on the schedule, while Make, Redo and ideas still work (added Dec 10 2026, after 30 Shorts piled up while the owners were away). The plans are kept in a draft release `ap-history`. `plan.py` also tidies the queue: finished items (uploaded, rejected, redone, failed, removed) go after 4 days and reports after 7; items waiting for review stay.
3. **Shorts:** one job per Short, all at once. `make.py` runs Claude Code headless with the channel's brief (`brief/`), its assignment from the plan, the rest of the batch, the recent uploads and the owners' earlier verdicts. Claude builds the Short from the closest template, checks stills, renders, and writes `video.mp4`, a thumbnail and `meta.json` (title, description, tags, notes for the reviewers).
4. **Check:** when Claude says it's done, `make.py` looks at the Short the way a viewer would. It measures 6 frames at phone size (how colourful, how much of the frame the set fills, how saturated) against the channel's limits in `config.json` (`check`), measured on the channel's good Shorts, and then a fresh Claude (`models.check`) that didn't make it gets the frames, the thumbnail, an earlier Short from the same template and the channel's checklist, and passes or fails it. A failed Short goes back to the maker's session with the notes (up to `fix_rounds` times, while time is left); one that still fails reaches Nova as **Didn't work**, with the problems in its notes. The owners asked for this on Dec 8 2026, after a copy of an older video and a pale, tiny top-down staircase.
5. **Queue:** each Short becomes a **draft release** of this repo (`ap-<date>-<channel>-<slot>`) with the video, a strip of 6 frames and the thumbnail. Only people with write access can see draft releases, so nothing is public until it's uploaded.

**Make** in Nova makes one Short: a staircase variation for Marble Pop, or the usual free choice for Bricksplained. **Redo** and **Make this idea** make one Short that follows the note or the idea.

**In Nova** (Autopilot app): watch each Short, then **Yes, upload**, **No** (with an optional reason Claude reads next time) or **Redo** (with a note: the workflow runs again for that channel). **Yes** makes Nova open YouTube Studio in a Chrome window of its own and upload the Short the way a person would (`guest/nova-yt-upload` in the Nova package), no YouTube API. Each channel has a toggle: **Manual approval** or **Autopilot**, which uploads and publishes waiting Shorts without asking, oldest first, one at a time and *Time between automatic uploads* apart per channel (Settings → Uploading; `spacing` in minutes, default an hour). Turning Autopilot on asks once whether the channel is made for kids, because YouTube stops every upload at that question when the channel has no default. If an upload goes wrong, Autopilot stops that channel's uploads and says why at the top of Review, with **Resume uploads** (or the two audience buttons). While a channel is on Autopilot, closing the app keeps it running in the dock. Nova remembers every upload it finished (`~/Nova/.nova/autopilot/uploaded.txt` in the VM), so a Short is never uploaded twice, even if GitHub missed the "uploaded" edit. The app counts how many of the last 10 you approved as made, to help decide when to switch.

## Setup (once)
1. Merge this folder's pull request: the workflow only runs from `main`.
2. Repo **Settings → Secrets and variables → Actions → New repository secret**: `ANTHROPIC_API_KEY`.
3. In Nova, **Autopilot → Settings**: paste a fine-grained GitHub token for this repo with **Contents** and **Actions** set to *Read and write*, then **Save**. Turn on *Use on both Macs* to share it with the co-owner's Nova.
4. **Sign in to YouTube** (same screen) once, in the Chrome window it opens, and pick each channel's audience (made for kids or not).

## Files
- `config.json`: channels (YouTube ids, brief, model, turn and minute limits, per-role limits in `roles`), Marble Pop's batch mix and its variation lists (`batch`, `stairs`, `popular`, `learn`), models, the ytracker address.
- `brief/common.md`, `brief/marble-pop.md`, `brief/bricksplained.md`: what Claude is told. The channel rules themselves live in CLAUDE.md.
- `plan.py`: the run's plan (which Shorts, each one's assignment) as the make jobs' matrix, the plan history and the queue tidy-up. `--dry-run` prints the plan.
- `make.py`: `prep` (reads the queue, writes the prompt, with `--spec` for one Short of a plan), `claude` (runs Claude Code with only the Anthropic key in its environment), `post` (checks the video with ffprobe, makes the frame strip, adds the draft release). `--dry-run` prints instead of calling GitHub.
- `report.py`: the morning report as a draft release `ap-report-<date>`.
- `ci_setup.sh`: installs a channel's tools on a fresh runner. `get_minecraft.py`: downloads Minecraft's jar, asset index and sounds from Mojang's own servers for Bricksplained (never committed).

## Gotchas
- **Cost:** every Short shows what its Claude run cost in Nova. Marble Pop uses Sonnet and Bricksplained Opus (`config.json`, per channel). The first Marble Pop Short (a new song on an existing template) cost $0.45; new staircase designs and explainers take more turns. 14 Marble Pop Shorts and a Bricksplained Short a day add up, so keep auto-reload off or set a monthly limit in the Anthropic Console. Fewer Shorts: lower the numbers in `batch`.
- **Runners:** a batch is 7 or 8 jobs at once; a free account runs up to 20 at a time.
- **Time:** a job has at most 6 hours. Marble Pop templates render in minutes; a Bricksplained Short is a long Claude session plus ~30 min of three.js frames on the runner's 4 cores (90 frames took 170 s in a test).
- **Uploads happen in Nova**, so one of the Macs has to be on with Nova running. On Autopilot, Nova opens the app at login, and closing it only sends it to the dock.
- **YouTube Studio changes** can break a step of the uploader. It stops where it got stuck and leaves the window open for you to finish. Selectors can be fixed in `~/.config/nova-youtube/selectors.json` without an update.

## What it can't do (yet)
- Reply to comments.
- Schedule uploads for a set time: **Yes** publishes now.
- Set custom thumbnails for Shorts.

## Dependencies (tested)
GitHub-hosted `ubuntu-latest` (4 cores, 16 GB), Python 3.12, Node 22, Claude Code CLI. Verified on Actions, Dec 7 2026: Minecraft 26.3 assets from Mojang, a Bricksplained render, the gj-voice narrator, `marble-spin-dish` rendered in 364 s, `make.py prep`/`post` and `report.py` writing real draft releases. The Claude step needs the `ANTHROPIC_API_KEY` secret and has not run yet.
