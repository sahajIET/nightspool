#!/bin/bash
# connect-instagram.sh channel|test : run in the Terminal app after you copied a key from Meta. The key is tried and locked in this Mac's Keychain; it is never shown or written to a file.
exec python3 "$(dirname "$0")/../studio/instagram.py" connect "$1"
