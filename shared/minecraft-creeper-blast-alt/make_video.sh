#!/bin/bash
# usage: JAR=client.jar ASSET_INDEX=index.json OBJECTS_DIR=objects/ ./make_video.sh   (RX/RY/SAMPLES/FRAMES overridable)
set -e
cd "$(dirname "$0")"
OUT=${OUT:-$PWD/out}; export OUT
python3 -I prep_textures.py "${JAR:?set JAR}"
python3 -I build.py
RX=${RX:-960} RY=${RY:-540} SKIP=1 python3 -I render.py -- $OUT/frames ${FRAMES:-1-312} ${SAMPLES:-14} 100
[ -n "$ASSET_INDEX" ] && python3 -I audio.py
ffmpeg -y -loglevel error -framerate 24 -i $OUT/frames/%04d.png ${ASSET_INDEX:+-i $OUT/audio.wav} -c:v libx264 -crf 17 -pix_fmt yuv420p ${ASSET_INDEX:+-c:a aac -shortest} $OUT/creeper_blast.mp4
echo $OUT/creeper_blast.mp4
