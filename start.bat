@echo off
REM Start Sensei on Windows. Requires Python 3 on PATH.
cd /d "%~dp0"
where python >nul 2>&1
if errorlevel 1 (
  echo Python 3 is required. Install from https://www.python.org/downloads/ and retry.
  exit /b 1
)
python sensei.py %*
