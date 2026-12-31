#!/bin/bash
# make.sh REEL_FOLDER [recorded] : speak, score, render and check a reel; with "recorded" the voice is already there (at night booth.py records it). A script.json with "passages" is spoken in voice B (speak.py + assemble.py); reels without passages cannot be spoken again.
set -euo pipefail
S="$(cd "$(dirname "$0")" && pwd)"; R="$(cd "$1" && pwd)"; N="$(basename "$R")"; PY="$(python3 "$S/config.py" get py-media)"; SPEAK="$(python3 "$S/config.py" get py-voice2)"; mkdir -p "$R/work" "$R/audio"
if [ "${2:-}" = recorded ]; then [ -f "$R/audio/timing.json" ] || { echo "no voice yet: audio/timing.json is missing"; exit 1; }
elif grep -q '"passages"' "$R/script.json"; then HF_HUB_OFFLINE=1 "$SPEAK" "$S/speak.py" "$R" 2>&1 | grep -v transformers || true; "$PY" "$S/assemble.py" "$R"
else echo "script.json has no \"passages\": this reel was made with the first voice engine, which is gone. Add passages to speak it in voice B."; exit 1; fi
if [ -f "$R/terrain.py" ]; then "$ENV/geo/bin/python" "$R/terrain.py" render; fi
"$PY" "$S/render.py" "$R" --cues
"$PY" "$S/audio.py" "$R" & A=$!
python3 "$S/draw.py" "$R" --out                                             # whoever draws this film: scene.py, Remotion, a web page or another skill
wait $A
"$S/finish.sh" "$R"
