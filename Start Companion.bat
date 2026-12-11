@echo off
cd /d "%~dp0"
where python >nul 2>nul
if %errorlevel%==0 (
  python companion.py
  exit /b
)
where py >nul 2>nul
if %errorlevel%==0 (
  py companion.py
  exit /b
)
echo Python was not found. Install Python 3.10 or newer, then reopen this file.
pause
