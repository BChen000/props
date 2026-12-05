#!/usr/bin/env bash
# The butter squishy cracking Short, end to end. HANDS=0 (default) is handless; HANDS=1 adds the procedural hands.
# About 1 h 40 min on 2 cloud cores for the handless version (the hands version renders ~40% slower). RES=270x480 drafts it.
set -e
cd "$(dirname "$0")"
PY="${PY:-python3}"
"$PY" label.py                 # the word-free wrapper print
"$PY" geom.py                  # lattice, subdivision operator, shards (~5 s)
"$PY" handmesh.py              # hand mesh + skin weights (~10 s; only drawn with HANDS=1)
"$PY" sim.py                   # soft body + cracking + shards (~1 min)
"$PY" lut.py                   # AgX view transform as a LUT (~2 s)
"$PY" plates.py 96             # static set: sharp + bokeh plates (~10 min)
"$PY" audio.py                 # soundtrack from the sim events (~10 s)
"$PY" run_render.py            # every frame (~85 min handless)
"$PY" encode.py                # mp4 + sound
"$PY" thumb.py                 # no-text thumbnail
