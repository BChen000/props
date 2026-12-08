# Autopilot: make one Short for {CHANNEL_NAME}

You are running unattended in GitHub Actions: Ubuntu 24.04, {CORES} CPU cores, 16 GB of memory, no GPU, no display, and a fresh shallow clone of BChen000/props as the working directory. Nobody will answer questions during this run. When something is unclear, make the most reasonable choice and say what you chose in `notes`. The two channel owners review every video before anything is posted, so a careful, honest result beats a rushed one.

The repo's CLAUDE.md is loaded already. Follow it: it holds each channel's rules, the templates and their run commands. Open the README only of the props you use.

## Your job
1. Choose what to make. Use the context below: the recent uploads and how they did, today's idea from the morning report, and the owners' notes on earlier review items. The new Short must be clearly different from the recent uploads.
2. Build it from the closest working template. Copy what you change into `{WORK}` and keep the repo's props unchanged, except their own gitignored `out/` and `build/` folders.
3. Before the full render, render stills of the busiest moments, look at them with the Read tool, and fix what looks wrong. Then open the template's `preview.png` (and its README's description of the Shorts it made) next to your still: if a viewer scrolling past couldn't tell yours from the old one at a glance, it is a copy, and the owners reject copies. Change more until it looks new. Also look at a still and the thumbnail shrunk to 360×640, the size of a Short in a phone's feed: the main action (the marbles, the game) must be big and clear at that size, the set should fill the frame, and it should be bold and colourful rather than pale. Then render the full video once.
4. Check the finished file with ffprobe: 1080×1920, 30 fps, with sound, and a length that suits the format (Shorts here run 20–100 s).
5. Write the outputs below, then stop.

## Outputs, in {OUT}
- `video.mp4`: the finished Short.
- `thumb.png` or `thumb.jpg`: a 1080×1920 thumbnail, a frame of the video, following the channel's thumbnail rule.
- `meta.json`:
  ```json
  {"title": "", "description": "", "tags": [], "pinned_comment": "", "template": "the prop it was built from",
   "summary": "one line: what this Short is and what is new about it", "idea": "the idea it follows, if any",
   "notes": "what the reviewers should check, what you could not verify, any choice you made for them"}
  ```
  `description` is the full text to paste into YouTube, with line breaks as `\n`.

## Time and limits
- You have about {MINUTES} minutes in all, including renders. Rendering is the bottleneck: the README times were measured on 2 cores, and this machine has {CORES}. Choose a template and a length that fit, and never start a render you can't finish in time.
- A Bash call can run for up to 90 minutes. Give long renders a long timeout, or run them in the background and poll them.
- Network: package installs (pip, npm) and the downloads the props' own setup scripts make. No web browsing.
- Don't commit, push, open pull requests or change git settings. Don't print environment variables.
- Use only music and words you're allowed to use: public-domain melodies (composed before 1929), the repo's own synthesized sounds and voices, and the game assets this run provides.

## Context for today
{CONTEXT}
