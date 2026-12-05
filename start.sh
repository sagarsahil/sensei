#!/usr/bin/env bash
# Start Sensei from a terminal. On macOS prefers /usr/bin/python3 for ARP access.
set -euo pipefail
cd "$(dirname "$0")"
if [[ "$(uname -s)" == "Darwin" && -x /usr/bin/python3 ]]; then
  PY=/usr/bin/python3
else
  PY="$(command -v python3)"
fi
if [[ -z "${PY}" ]]; then
  echo "Python 3 is required." >&2
  exit 1
fi
exec "$PY" sensei.py "$@"
