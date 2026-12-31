#!/bin/bash
# set-mail.sh : run once in the Terminal app. Takes the app password of the Gmail this channel sends from, tests it, and locks it in this Mac's Keychain. It is never shown or written to a file.
# For another channel: NIGHTSPOOL_CHANNEL=ID bash cloud/set-mail.sh address@gmail.com
cd "$(dirname "$0")/.." || exit 1; G() { python3 studio/config.py get "$1"; }; M="${1:-$(G mail)}"; K="$(G keys)"; ITEM=$(python3 -c "import sys; sys.path.insert(0,'studio'); import config as C; print(C.item('gmail'))")
[ -n "$M" ] || { echo "Which address? For example: bash cloud/set-mail.sh mychannel@gmail.com"; exit 1; }
echo; echo "App password for $M (Google account, Security, 2-Step Verification, App passwords)."; echo "Paste the 16 letters and press Enter. Nothing appears while you paste, that is normal."; read -rs P; P=$(printf %s "$P" | tr -d '[:space:]')
if [ ${#P} -ne 16 ]; then echo "That was ${#P} letters, it should be 16. Please copy it again and run this once more."; exit 1; fi
echo "Testing it with Gmail..."
if printf %s "$P" | SSL_CERT_FILE=/etc/ssl/cert.pem M="$M" python3 -c "
import os, smtplib, sys
try: s = smtplib.SMTP_SSL('smtp.gmail.com', 465, timeout=20); s.ehlo('localhost'); s.noop()
except Exception: sys.exit(3)
try: s.login(os.environ['M'], sys.stdin.read()); s.quit()
except Exception: sys.exit(2)"; then
  security add-generic-password -U -a "$K" -s "$ITEM" -w "$P" && python3 - "$M" <<'P' && echo "It works. The password is locked in your Keychain. Now run: python3 studio/cloud.py keys"
import json, sys; sys.path.insert(0, 'studio'); import config as C
f = C.ROOT/'channel.json'; d = C.read(f) or {}; d['mail'] = sys.argv[1]; f.exists() and f.write_text(json.dumps(d, indent=1, ensure_ascii=False)+'\n')
P
else [ $? -eq 2 ] && echo "Gmail did not accept it. Check that you made it while logged in as $M, then run this again." || echo "No connection to Gmail. Check your internet and run this again."; exit 1; fi
