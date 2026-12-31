#!/bin/bash
# finish.sh REEL_FOLDER : join picture and sound, leave no notes in the file (no encoder, title, comment or date), run the checks, make the cover, copy caption and credits.
set -euo pipefail
S="$(cd "$(dirname "$0")" && pwd)"; R="$(cd "$1" && pwd)"; N="$(basename "$R")"; PY="$(python3 "$S/config.py" get py-media)"; O="$R/../../outputs/$N"; mkdir -p "$O"
python3 "$S/fit.py" "$R/work/film.mp4" "$R/audio/mix.wav" "$O/$N.mp4"      # full quality up to the size in size.json, only heavier films are pressed
"$PY" "$S/gate.py" "$R" "$O/$N.mp4"
python3 "$S/draw.py" "$R" --covers
for f in caption.txt youtube.txt credits.md; do if [ -f "$R/$f" ]; then cp "$R/$f" "$O/${N}_$f"; fi; done
