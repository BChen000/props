#!/usr/bin/env bash
# Every step of a face marble race Short, in order (about 3 min on 4 cores, roughly double on 2):
#   race -> report -> picture + sound -> thumbnails -> YouTube copy
# Outputs in build/: race.npz, race_report.txt, face_marble_race.mp4, soundtrack.wav, thumbnail.jpg,
# thumbnail_text.jpg, thumb_candidates.jpg, copy.txt.   Any settings.py variable can be set in front, e.g.
#   SEED=37 PLANET=Saturn ./make_video.sh
set -euo pipefail
cd "$(dirname "$0")"
python3 get_fonts.py
python3 sim.py
python3 race_report.py > /dev/null && echo "race report -> build/race_report.txt"
python3 make_video.py --no-sim
python3 thumbnail.py
python3 youtube_copy.py > /dev/null && echo "copy -> build/copy.txt"
