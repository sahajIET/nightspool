#!/bin/bash
# connect-youtube.sh : run once in the Terminal app, after the key file was downloaded from Google. You log in yourself in your browser; the key is locked in this Mac's Keychain.
exec python3 "$(dirname "$0")/../studio/youtube.py" connect
