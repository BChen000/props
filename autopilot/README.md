# autopilot

Claude runs the Marble Pop 3D and Bricksplained channels from this repo, on GitHub Actions (free for public repos), and the two owners review every Short in Nova's **Autopilot** app before it goes up.

**Every morning** (`.github/workflows/autopilot.yml`, 6:07 am New York):
1. **Report:** `report.py` reads yesterday's numbers from the ytracker recorder. Claude (no tools) writes what worked and 5 ideas per channel.
2. **Shorts:** for each channel, `make.py` runs Claude Code headless with the channel's brief (`brief/`), today's idea, the recent uploads and the owners' earlier verdicts. Claude builds a new Short from the closest template, checks stills, renders, and writes `video.mp4`, a thumbnail and `meta.json` (title, description, tags, notes for the reviewers).
3. **Queue:** each Short becomes a **draft release** of this repo (`ap-<date>-<channel>`) with the video, a strip of 6 frames and the thumbnail. Only people with write access can see draft releases, so nothing is public until it's uploaded.

**In Nova** (Autopilot app): watch each Short, then **Yes, upload**, **No** (with an optional reason Claude reads next time) or **Redo** (with a note: the workflow runs again for that channel). **Yes** makes Nova open YouTube Studio in a Chrome window of its own and upload the Short the way a person would (`guest/nova-yt-upload` in the Nova package), no YouTube API. Each channel has a toggle: **Manual approval** or **Autopilot**, which uploads new Shorts without asking. The app counts how many of the last 10 you approved as made, to help decide when to switch.

## Setup (once)
1. Merge this folder's pull request: the workflow only runs from `main`.
2. Repo **Settings → Secrets and variables → Actions → New repository secret**: `ANTHROPIC_API_KEY`.
3. In Nova, **Autopilot → Settings**: paste a fine-grained GitHub token for this repo with **Contents** and **Actions** set to *Read and write*, then **Save**. Turn on *Use on both Macs* to share it with the co-owner's Nova.
4. **Sign in to YouTube** (same screen) once, in the Chrome window it opens, and pick each channel's audience (made for kids or not).

## Files
- `config.json`: channels (YouTube ids, brief, model, turn and minute limits), models, the ytracker address.
- `brief/common.md`, `brief/marble-pop.md`, `brief/bricksplained.md`: what Claude is told. The channel rules themselves live in CLAUDE.md.
- `make.py`: `prep` (reads the queue, writes the prompt), `claude` (runs Claude Code with only the Anthropic key in its environment), `post` (checks the video with ffprobe, makes the frame strip, adds the draft release). `--dry-run` prints instead of calling GitHub.
- `report.py`: the morning report as a draft release `ap-report-<date>`.
- `ci_setup.sh`: installs a channel's tools on a fresh runner. `get_minecraft.py`: downloads Minecraft's jar, asset index and sounds from Mojang's own servers for Bricksplained (never committed).

## Gotchas
- **Cost:** every Short shows what its Claude run cost in Nova. Marble Pop uses Sonnet and Bricksplained Opus (`config.json`, per channel). Set a monthly spend limit in the Anthropic Console.
- **Time:** a job has at most 6 hours. Marble Pop templates render in minutes; a Bricksplained Short is a long Claude session plus ~30 min of three.js frames on the runner's 4 cores (90 frames took 170 s in a test).
- **Uploads happen in Nova**, so one of the Macs has to be on with Nova running. On Autopilot, Nova opens the app at login.
- **YouTube Studio changes** can break a step of the uploader. It stops where it got stuck and leaves the window open for you to finish. Selectors can be fixed in `~/.config/nova-youtube/selectors.json` without an update.

## What it can't do (yet)
- Reply to comments.
- Schedule uploads for a set time: **Yes** publishes now.
- Set custom thumbnails for Shorts.

## Dependencies (tested)
GitHub-hosted `ubuntu-latest` (4 cores, 16 GB), Python 3.12, Node 22, Claude Code CLI. Verified on Actions, Dec 7 2026: Minecraft 26.3 assets from Mojang, a Bricksplained render, the gj-voice narrator, `marble-spin-dish` rendered in 364 s, `make.py prep`/`post` and `report.py` writing real draft releases. The Claude step needs the `ANTHROPIC_API_KEY` secret and has not run yet.
