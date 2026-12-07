#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
A=build/assets
python3 scene.py
python3 render.py
mkdir -p out
ffmpeg -v error -y -f lavfi -i anullsrc=r=44100:cl=stereo -t 13 -i $A/fuse.ogg -i $A/explode.ogg -i $A/stone.ogg -i $A/pop.ogg -filter_complex "[1]adelay=3300|3300,volume=1.2[a];[3]asplit=6[s0][s1][s2][s3][s4][s5];[s0]adelay=4600|4600[b0];[s1]adelay=4833|4833[b1];[s2]adelay=5066|5066[b2];[s3]adelay=5300|5300[b3];[s4]adelay=5533|5533[b4];[s5]adelay=5766|5766[b5];[2]adelay=6833|6833,volume=1.6[c];[4]adelay=10400|10400[d];[0][a][b0][b1][b2][b3][b4][b5][c][d]amix=inputs=10:normalize=0,atrim=0:13[o]" -map "[o]" build/audio.wav
ffmpeg -v error -y -framerate 30 -i build/frames/%04d.jpg -i build/audio.wav -c:v libx264 -crf 18 -preset veryfast -pix_fmt yuv420p -c:a aac -b:a 192k -shortest out/tmp.mp4
mv out/tmp.mp4 out/creeper_blast.mp4
echo out/creeper_blast.mp4
