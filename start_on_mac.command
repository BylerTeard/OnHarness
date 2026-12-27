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

close_mac_terminal() {
  local tty_name
  tty_name="$(tty 2>/dev/null || true)"
  [ -n "$tty_name" ] || return 0
  "$PY" - "$tty_name" <<'PYEOF'
import subprocess
import sys

script = """
on run {t}
  tell application "Terminal"
    repeat with w in windows
      if (count of tabs of w) is 1 and tty of tab 1 of w is t then
        close w
        exit repeat
      end if
    end repeat
  end tell
end run
"""
subprocess.Popen(
    ["sh", "-c", 'sleep 0.3; exec osascript -e "$1" -- "$2"', "_", script, sys.argv[1]],
    stdin=subprocess.DEVNULL,
    stdout=subprocess.DEVNULL,
    stderr=subprocess.DEVNULL,
    start_new_session=True,
)
PYEOF
}

if ! PY="$(find_python)"; then
  echo "[OnHarness] Python 3.11+ not found. Please install it from https://www.python.org/downloads/"
  if [ -t 0 ]; then
    read -r -p "Press Enter to close..."
  fi
  exit 1
fi

"$PY" "scripts/launch.py" "$@"
status=$?
if [ "$status" -ne 0 ] && [ -t 0 ]; then
  read -r -p "Press Enter to close..."
elif [ "$status" -eq 0 ] && [ -t 0 ] && [ "${TERM_PROGRAM:-}" = "Apple_Terminal" ]; then
  close_mac_terminal
fi
exit "$status"
