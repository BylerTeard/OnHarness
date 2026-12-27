#!/usr/bin/env bash
set -uo pipefail
cd "$(dirname "$0")" || exit 1

find_python() {
  local candidate
  for candidate in .venv/bin/python python3.14 python3.13 python3.12 python3.11 python3 python; do
    if [ "$candidate" = ".venv/bin/python" ]; then
      [ -x "$candidate" ] || continue
    else
      command -v "$candidate" >/dev/null 2>&1 || continue
    fi
    if "$candidate" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)' >/dev/null 2>&1; then
      printf '%s\n' "$candidate"
      return 0
    fi
  done
  return 1
}

if ! PY="$(find_python)"; then
  echo "[onHarness] Python 3.11+ not found. Please install it from https://www.python.org/downloads/"
  if [ -t 0 ]; then
    read -r -p "Press Enter to close..."
  fi
  exit 1
fi

"$PY" "scripts/launch.py" "$@"
status=$?
if [ "$status" -ne 0 ] && [ -t 0 ]; then
  read -r -p "Press Enter to close..."
fi
exit "$status"
