#!/bin/bash
# replies.sh on | off | (nothing) : every 15 minutes, while this Mac is awake, new comments get a suggested reply (studio/cloud.py replies). It can only suggest: what goes out is decided on the website
cd "$(dirname "$0")/.." || exit 1; ROOT="$PWD"; L=$(python3 studio/config.py get label-replies) || exit 1; F="$HOME/Library/LaunchAgents/$L.plist"; PY=$(python3 -c "import sys; print(sys.executable)")
case "$1" in on) ;; off) launchctl bootout "gui/$(id -u)/$L" 2>/dev/null; rm -f "$F"; echo "no more suggestions"; exit;; *) launchctl print "gui/$(id -u)/$L" >/dev/null 2>&1 && echo "suggestions are on" || echo "suggestions are off"; exit;; esac
mkdir -p night/logs; cat > "$F" <<P
<?xml version="1.0" encoding="UTF-8"?><!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd"><plist version="1.0"><dict><key>Label</key><string>$L</string>
<key>ProgramArguments</key><array><string>$PY</string><string>$ROOT/studio/cloud.py</string><string>replies</string></array><key>WorkingDirectory</key><string>$ROOT</string><key>EnvironmentVariables</key><dict><key>PATH</key><string>$HOME/.local/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin</string><key>PYTHONDONTWRITEBYTECODE</key><string>1</string></dict>
<key>StartInterval</key><integer>900</integer><key>RunAtLoad</key><true/><key>ProcessType</key><string>Background</string><key>StandardOutPath</key><string>$ROOT/night/logs/replies.log</string><key>StandardErrorPath</key><string>$ROOT/night/logs/replies.log</string></dict></plist>
P
plutil -lint -s "$F" && { launchctl bootout "gui/$(id -u)/$L" 2>/dev/null; launchctl bootstrap "gui/$(id -u)" "$F" && echo "suggestions are on, every 15 minutes"; }
