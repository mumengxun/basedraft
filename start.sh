#!/usr/bin/env sh
# BaseDraft launcher for macOS / Linux.
set -eu
cd "$(dirname "$0")"
exec python3 start.py "$@"
