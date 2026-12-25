#!/bin/bash
# Compiles the renderer and the two physics programs. Needs ispc, Embree 4, TBB and g++ (./setup.sh ball-sims --tracer).
set -e
cd "$(dirname "$0")"
ISA=${ISA:-$(grep -q avx512dq /proc/cpuinfo && echo avx512skx-x16 || echo avx2-i32x8)}
ispc -O3 --target=$ISA --pic --opt=fast-math --arch=x86-64 -I/usr/include engine/render.ispc -o engine/render_ispc.o -h engine/render_ispc.h 2>&1 | grep -E "rror" -A6 && exit 1
g++ -O3 -march=native -fopenmp -std=c++20 -fno-math-errno -DISPCNS engine/host.cpp engine/render_ispc.o -lembree4 -ltbb -o engine/xr.new && mv engine/xr.new engine/xr
gcc -O3 -march=native -ffast-math -fno-finite-math-only -fopenmp scenes/sim.c -o scenes/sim -lm
gcc -O3 -march=native -ffast-math -fno-finite-math-only -fopenmp scenes/sim2.c -o scenes/sim2 -lm
echo "built engine/xr, scenes/sim, scenes/sim2 for $ISA"
