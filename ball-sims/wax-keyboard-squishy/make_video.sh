#!/usr/bin/env bash
# The wax keyboard squishy Short, end to end (~1 h 50 min on 2 cloud cores). RES=270x480 drafts it.
set -e
cd "$(dirname "$0")"
PY="${PY:-python3}"
B="${KB_BUILD:-build}"; mkdir -p "$B"
"$PY" audio.py
"$PY" render.py --plate --threads 2
"$PY" render.py --part 0/2 > "$B/render0.log" 2>&1 &
"$PY" render.py --part 1/2 > "$B/render1.log" 2>&1 &
wait
"$PY" comp.py
"$PY" encode.py
