"""Cross-platform launcher for OnHarness.

Ensures Python 3.11+, creates ``.venv`` on first run, installs or refreshes
``requirements.txt`` only when the file changes, enforces a single running
instance via OS file locks, then starts ``src/main.py`` detached from the
terminal.
"""

from __future__ import annotations

import hashlib
import os
import runpy
import subprocess
import sys
import time
from pathlib import Path
from typing import BinaryIO

MIN_PYTHON = (3, 11)
ROOT = Path(__file__).resolve().parent.parent
VENV_DIR = ROOT / ".venv"
REQUIREMENTS = ROOT / "requirements.txt"
STAMP_FILE = VENV_DIR / ".requirements.sha256"
LAUNCHER_LOCK = VENV_DIR / ".launcher.lock"
APP_LOCK = VENV_DIR / ".app.lock"
ENTRY_SCRIPT = ROOT / "src" / "main.py"
RUN_APP_FLAG = "--run-app"
STARTUP_CHECK_SECONDS = 0.5


def _venv_python() -> Path:
    if os.name == "nt":
        return VENV_DIR / "Scripts" / "python.exe"
    return VENV_DIR / "bin" / "python"


def _gui_python(py: Path) -> Path:
    if os.name == "nt":
        pythonw = py.with_name("pythonw.exe")
        if pythonw.is_file():
            return pythonw
    return py


def _try_acquire_lock(path: Path) -> BinaryIO | None:
    """Acquire a non-blocking exclusive OS file lock; return None if busy."""
    path.parent.mkdir(parents=True, exist_ok=True)
    handle = path.open("a+b")
    try:
        if os.name == "nt":
            import msvcrt

            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        handle.close()
        return None
    return handle


def _is_locked(path: Path) -> bool:
    handle = _try_acquire_lock(path)
    if handle is None:
        return True
    handle.close()
    return False


def _requirements_hash() -> str:
    # Normalize CRLF/LF so cross-platform checkouts produce the same hash.
    content = REQUIREMENTS.read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(content).hexdigest()


def _check_python_version() -> None:
    if sys.version_info < MIN_PYTHON:
        found = f"{sys.version_info.major}.{sys.version_info.minor}"
        needed = f"{MIN_PYTHON[0]}.{MIN_PYTHON[1]}"
        raise SystemExit(f"[OnHarness] Python {needed}+ is required, found {found}.")


def _run(cmd: list[str]) -> int:
    try:
        return subprocess.call(cmd, cwd=str(ROOT))
    except OSError as exc:
        print(f"[OnHarness] Failed to run {cmd[0]}: {exc}")
        return 1


def _ensure_venv() -> Path:
    py = _venv_python()
    if py.is_file():
        return py
    print("[OnHarness] Creating virtual environment (.venv)...")
    code = _run([sys.executable, "-m", "venv", str(VENV_DIR)])
    if code != 0 or not py.is_file():
        hint = (
            " (on Debian/Ubuntu: sudo apt install python3-venv)"
            if sys.platform == "linux"
            else ""
        )
        raise SystemExit(f"[OnHarness] Failed to create .venv{hint}.")
    return py


def _ensure_dependencies(py: Path) -> None:
    if not REQUIREMENTS.is_file():
        raise SystemExit(f"[OnHarness] Missing {REQUIREMENTS.name}.")
    expected = _requirements_hash()
    if STAMP_FILE.is_file():
        try:
            current = STAMP_FILE.read_text(encoding="utf-8").strip()
        except OSError:
            current = ""
        if current == expected:
            return
    print("[OnHarness] Installing dependencies from requirements.txt...")
    code = _run([str(py), "-m", "pip", "install", "-r", str(REQUIREMENTS)])
    if code != 0:
        raise SystemExit(
            "[OnHarness] Failed to install dependencies. "
            "Check your network connection or delete .venv and try again."
        )
    try:
        STAMP_FILE.write_text(expected, encoding="utf-8")
    except OSError as exc:
        print(f"[OnHarness] Warning: could not write dependency stamp: {exc}")


def _preflight(py: Path) -> None:
    if not ENTRY_SCRIPT.is_file():
        raise SystemExit(f"[OnHarness] Missing entry script: {ENTRY_SCRIPT}")
    check = "import sys; sys.path.insert(0, 'src'); import on_desktop.app"
    code = _run([str(py), "-c", check])
    if code != 0:
        raise SystemExit(
            "[OnHarness] Startup check failed. See error above. "
            "If dependencies look broken, delete .venv/.requirements.sha256 and retry."
        )


def _run_app_locked(args: list[str]) -> int:
    lock = _try_acquire_lock(APP_LOCK)
    if lock is None:
        return 0
    try:
        sys.path.insert(0, str(ROOT / "src"))
        sys.argv = [str(ENTRY_SCRIPT), *args]
        runpy.run_path(str(ENTRY_SCRIPT), run_name="__main__")
        return 0
    finally:
        lock.close()


def _launch_detached(py: Path, args: list[str]) -> int:
    gui_py = _gui_python(py)
    kwargs: dict[str, object] = {
        "cwd": str(ROOT),
        "stdin": subprocess.DEVNULL,
        "stdout": subprocess.DEVNULL,
        "stderr": subprocess.DEVNULL,
    }
    if os.name == "nt":
        detached = getattr(subprocess, "DETACHED_PROCESS", 0)
        new_group = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
        kwargs["creationflags"] = detached | new_group
    else:
        kwargs["start_new_session"] = True
    try:
        proc = subprocess.Popen(
            [str(gui_py), str(Path(__file__).resolve()), RUN_APP_FLAG, *args],
            **kwargs,  # type: ignore[arg-type]
        )
    except OSError as exc:
        print(f"[OnHarness] Failed to start app: {exc}")
        return 1
    time.sleep(STARTUP_CHECK_SECONDS)
    exit_code = proc.poll()
    if exit_code is not None and exit_code != 0:
        print(
            f"[OnHarness] App exited immediately (code {exit_code}). "
            f'Run "{py}" src/main.py to see details.'
        )
        return exit_code
    print("[OnHarness] App started.")
    return 0


def main() -> int:
    if len(sys.argv) > 1 and sys.argv[1] == RUN_APP_FLAG:
        return _run_app_locked(sys.argv[2:])

    _check_python_version()
    launcher_lock = _try_acquire_lock(LAUNCHER_LOCK)
    if launcher_lock is None:
        print("[OnHarness] Already starting or running.")
        return 0
    try:
        if _is_locked(APP_LOCK):
            print("[OnHarness] Already running.")
            return 0
        py = _ensure_venv()
        _ensure_dependencies(py)
        _preflight(py)
        print("[OnHarness] Starting app...")
        return _launch_detached(py, sys.argv[1:])
    finally:
        launcher_lock.close()


if __name__ == "__main__":
    raise SystemExit(main())
