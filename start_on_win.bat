@echo off
setlocal
cd /d "%~dp0" || exit /b 1

set "PY="
if exist ".venv\Scripts\python.exe" call :try_py ".venv\Scripts\python.exe"
if not defined PY call :try_py py -3
if not defined PY call :try_py python
if not defined PY call :try_py python3

if not defined PY (
    echo [onHarness] Python 3.11+ not found. Please install it from https://www.python.org/downloads/
    pause
    exit /b 1
)

%PY% "scripts\launch.py" %*
set "RC=%errorlevel%"
if %RC% neq 0 pause
exit /b %RC%

:try_py
%* -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)" >nul 2>nul
if %errorlevel% equ 0 set "PY=%*"
exit /b 0
