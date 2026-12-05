#!/bin/zsh
# Double-click to start Sensei. Prefers Apple's Python so macOS allows ARP table reads.
cd "$(dirname "$0")"
PY="/usr/bin/python3"
if [[ ! -x "$PY" ]]; then
  PY="$(command -v python3)"
fi
if [[ -z "$PY" ]]; then
  echo "Python 3 is required." >&2
  exit 1
fi
exec "$PY" sensei.py "$@"
