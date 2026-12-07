#!/usr/bin/env bash
# Muxes out/frames into out/steve_creeper.mp4 with the explosion and creeper hiss.
# Sounds: SOUNDS_DIR holds explode.wav (3.79 s in) and hiss.wav (3.04 s in).
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
SND="${SOUNDS_DIR:-$HERE/assets/sounds}"
ffmpeg -loglevel error -y -framerate 24 -i "$HERE/out/frames/f_%04d.png" \
  -i "$SND/explode.wav" -i "$SND/hiss.wav" \
  -filter_complex "[1:a]adelay=3792|3792,volume=1.4[e];[2:a]adelay=3042|3042,volume=0.8[h];[e][h]amix=inputs=2:normalize=0,apad[a]" \
  -map 0:v -map "[a]" -c:v libx264 -pix_fmt yuv420p -crf 18 -c:a aac -t 8 "$HERE/out/steve_creeper.mp4"
echo "wrote out/steve_creeper.mp4"
