#!/bin/bash
# setup.sh : sets up your own studio, step by step. ./setup.sh check only looks. The guide is docs/setup.md
cd "$(dirname "$0")" && command -v python3 >/dev/null || { echo "Please run this first: xcode-select --install"; exit 1; }; exec python3 setup/setup.py "$@"
