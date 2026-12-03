#!/usr/bin/env bash
# The whole Marble Pop Grand Prix from scratch on a 2-core cloud session (about 4.5 h: the path tracing is ~3 h).
# The slow steps (tracing the cameras, rendering the parts) skip what is already in build/, so a stopped run resumes.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p build
python3 positions.py                        # race + the pace marble's tour lap -> build/race.npz, build/tour.npz
python3 render_gbuf.py                      # path-trace 28 cameras (+ the gate-up grid camera) -> build/g
python3 envtab.py build/g/summit_side.txt   # how the room lights a marble anywhere on the track -> build/envtab.npz
python3 post_loop.py --once                 # denoise, painted textures (boards, poster, floor), coverage tables
python3 plan.py                             # timeline, close/far shot rhythm, leaderboard -> build/plan.json
python3 render_video.py --workers 2         # one H.264 part per shot -> build/parts
python3 score.py                            # the music -> build/music.wav
python3 audio2.py                           # + race sounds, -14 LUFS -> build/soundtrack.wav
python3 finalize.py                         # -> build/Marble_Pop_Grand_Prix.mp4 and build/copy.txt
python3 thumbnail.py                        # -> build/thumbnail.jpg and build/thumbnail_longform.jpg
