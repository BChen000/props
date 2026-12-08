#!/usr/bin/env bash
# Installs what one channel's Shorts need on a fresh GitHub Actions runner (ubuntu-24.04, 4 cores, no GPU).
#   bash autopilot/ci_setup.sh marble-pop
#   bash autopilot/ci_setup.sh bricksplained     # also downloads Minecraft's jar, asset index and sounds from Mojang
# On GitHub Actions it appends PLAYWRIGHT, CHROME and the MC_* paths to $GITHUB_ENV for the later steps.
set -uo pipefail
CH="${1:?usage: ci_setup.sh marble-pop|bricksplained}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
ENVF="${GITHUB_ENV:-/dev/null}"
TMP="${RUNNER_TEMP:-/tmp}"
export DEBIAN_FRONTEND=noninteractive
t0=$(date +%s)
apt() { sudo apt-get update -qq >/dev/null && sudo apt-get install -y -qq --no-install-recommends "$@" >/dev/null; }

case "$CH" in
  marble-pop)
    apt ffmpeg libcairo2-dev pkg-config python3-dev pngquant libegl1 libgl1 libfontconfig1 || exit 1
    "$ROOT/setup.sh" ball-sims || echo "::warning::setup.sh ball-sims reported something missing"
    ;;
  bricksplained)
    apt ffmpeg || exit 1
    "$ROOT/setup.sh" gj-voice || echo "::warning::setup.sh gj-voice reported something missing"
    python3 -m pip install -q numpy scipy soundfile pyloudnorm librosa praat-parselmouth onnx || exit 1
    npm install --silent --no-audit --no-fund --prefix "$TMP/npm" playwright@1 >/dev/null || exit 1
    echo "PLAYWRIGHT=$TMP/npm/node_modules/playwright/index.mjs" >> "$ENVF"
    echo "CHROME=$(command -v google-chrome || command -v chromium || command -v chromium-browser)" >> "$ENVF"
    python3 "$ROOT/autopilot/get_minecraft.py" --out "$TMP/mc" >> "$ENVF" || exit 1
    ;;
  *) echo "unknown channel $CH"; exit 2 ;;
esac
echo "ci_setup $CH: $(( $(date +%s) - t0 )) s"
