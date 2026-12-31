#!/bin/bash
# connect-elevenlabs.sh : connects the owner's own ElevenLabs voice. Get a key at elevenlabs.io (Developers, API keys). The key goes into this Mac's Keychain; it is never shown, never written to a file and never sent to the website.
cd "$(dirname "$0")/.." && exec python3 studio/elevenlabs.py connect
