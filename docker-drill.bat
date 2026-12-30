@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Run setup.bat first.
  pause
  exit /b 1
)
echo ResiliX Docker drill - ensure Docker Desktop is running.
".venv\Scripts\python.exe" scripts\docker_drill.py
if errorlevel 1 (
  echo Docker drill failed. See output above.
  pause
  exit /b 1
)
pause
