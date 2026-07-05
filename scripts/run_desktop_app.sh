#!/bin/zsh
set -e
cd '/Users/dhruvilbadodariya/inside-buddy'
if [ -d .venv ]; then
  source .venv/bin/activate
fi
python scripts/inside_buddy_desktop.py
