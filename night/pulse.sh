#!/bin/bash
# pulse.sh on | off | (nothing) : every minute, while this Mac is awake, the website hears that it is awake and what it is doing (studio/pulse.py). It only reads and reports
cd "$(dirname "$0")/.." || exit 1; ROOT="$PWD"; L=$(python3 studio/config.py get label-pulse) || exit 1; F="$HOME/Library/LaunchAgents/$L.plist"; PY=$(python3 -c "import sys; print(sys.executable)")
case "$1" in on) ;; off) launchctl bootout "gui/$(id -u)/$L" 2>/dev/null; rm -f "$F"; echo "no more heartbeat"; exit;; *) launchctl print "gui/$(id -u)/$L" >/dev/null 2>&1 && echo "the heartbeat is on" || echo "the heartbeat is off"; exit;; esac
mkdir -p night/logs; cat > "$F" <<P
<?xml version="1.0" encoding="UTF-8"?><!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd"><plist version="1.0"><dict><key>Label</key><string>$L</string>
<key>ProgramArguments</key><array><string>$PY</string><string>$ROOT/studio/pulse.py</string></array><key>WorkingDirectory</key><string>$ROOT</string><key>EnvironmentVariables</key><dict><key>PATH</key><string>$HOME/.local/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin</string><key>PYTHONDONTWRITEBYTECODE</key><string>1</string></dict>
<key>StartInterval</key><integer>60</integer><key>RunAtLoad</key><true/><key>ProcessType</key><string>Background</string><key>StandardOutPath</key><string>/dev/null</string><key>StandardErrorPath</key><string>$ROOT/night/logs/pulse.err</string></dict></plist>
P
plutil -lint -s "$F" && { launchctl bootout "gui/$(id -u)/$L" 2>/dev/null; launchctl bootstrap "gui/$(id -u)" "$F" && echo "the heartbeat is on, every minute"; }
