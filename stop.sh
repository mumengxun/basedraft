#!/usr/bin/env sh
# Stop a BaseDraft instance started on macOS / Linux.
cd "$(dirname "$0")/02-产品" || exit 1
if [ ! -f data/server.pid ]; then
  echo "BaseDraft is not running."
  exit 0
fi
pid="$(cat data/server.pid)"
kill "$pid" 2>/dev/null || true
rm -f data/server.pid
echo "BaseDraft stopped (PID $pid)."
