@echo off
cd /d "%~dp0"
if exist "dist\Babel\Babel.exe" (
  start "" "dist\Babel\Babel.exe"
) else if exist ".venv\Scripts\pythonw.exe" (
  set "PYTHONPATH=%~dp0src"
  start "" ".venv\Scripts\pythonw.exe" -m babel
) else (
  echo Please install the development environment using README.md first.
  pause
)
