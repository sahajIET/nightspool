#!/bin/bash
# switch.sh on [HH:MM] | once YYYY-MM-DD | off | now : when macOS starts the night. "on" = every night, at the time of the website (studio/pulse.py moves it when the owner changes it; 23:30 at first); "once" = one test night with one reel, that evening at 11:30 pm; "off" = never.
cd "$(dirname "$0")/.." || exit 1; ROOT="$PWD"; L=$(python3 studio/config.py get label-night) || exit 1; F="$HOME/Library/LaunchAgents/$L.plist"; PY=$(python3 -c "import sys; print(sys.executable)"); X=""; D=""; T=23:30
case "$1" in on) [[ "$2" =~ ^([01][0-9]|2[0-3]):[0-5][0-9]$ ]] && T="$2";; once) M=$((10#$(date -j -f %Y-%m-%d "$2" +%m))); Y=$((10#$(date -j -f %Y-%m-%d "$2" +%d))); D="<key>Month</key><integer>$M</integer><key>Day</key><integer>$Y</integer>"; X="<string>--reels</string><string>1</string>";;
off) launchctl bootout "gui/$(id -u)/$L" 2>/dev/null; rm -f "$F"; echo "the night is off"; exit;; *) launchctl print "gui/$(id -u)/$L" >/dev/null 2>&1 && echo "the night is on: $(grep -o -E '<integer>[0-9]+</integer>' "$F" | tr -dc '0-9\n' | tr '\n' ' ')" || echo "the night is off"; exit;; esac
LOGS=$(python3 studio/config.py get logs); mkdir -p "$LOGS"; cat > "$F" <<P
<?xml version="1.0" encoding="UTF-8"?><!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd"><plist version="1.0"><dict><key>Label</key><string>$L</string>
<key>ProgramArguments</key><array><string>$PY</string><string>$ROOT/night/night.py</string><string>--channel</string><string>$(python3 studio/config.py get id)</string>$X</array><key>WorkingDirectory</key><string>$ROOT</string>
<key>StartCalendarInterval</key><dict>$D<key>Hour</key><integer>$((10#${T%:*}))</integer><key>Minute</key><integer>$((10#${T#*:}))</integer></dict><key>StandardOutPath</key><string>$LOGS/launchd.log</string><key>StandardErrorPath</key><string>$LOGS/launchd.log</string></dict></plist>
P
plutil -lint -s "$F" && { launchctl bootout "gui/$(id -u)/$L" 2>/dev/null; launchctl bootstrap "gui/$(id -u)" "$F" && echo "the night is set: $1 $2, at $T"; }
