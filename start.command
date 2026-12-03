#!/bin/bash
# macOS double-click launcher. Keeps the Terminal window open on exit.
cd "$(dirname "$0")" || exit 1
python3 start.py
echo
read -n 1 -s -r -p "Press any key to close..."
