# Windows installation
Extract the ZIP; do not run its scripts from within the compressed archive. Open the extracted ResiliX folder. Standard Python 3.11+ and the Windows py launcher are required; regular 3.11 is preferred. Free-threaded 3.13t is not selected.
Run setup.bat (venv creation and automated tests), then start.bat. The browser opens http://127.0.0.1:8791. Verify with verify.bat, stop with stop.bat. No external packages or network are needed for the core app.
If setup fails, run py -0p and confirm py -3.11 --version. If an invalid project environment exists, remove only ResiliX/.venv and rerun setup. This does not remove system Python.
For a port conflict, stop your own prior instance then run in CMD:
```bat
set RESILIX_PORT=8792
start.bat
```
Logs are in storage/runtime/server.log and server-error.log. If browser launch fails, open the URL manually. For debugging run .venv\Scripts\python.exe -m backend.server. The process record is checked against its start time before stopping, avoiding unrelated PIDs.
Optional: Docker Desktop, with its engine running, and free ports 18911/18912. Run docker-drill.bat. It builds a fixed project using Python base image (first build requires internet; base image may already be cached). It tests primary HTTP, secondary HTTP, primary shutdown, standby response and primary restart, then removes its own containers. If the fixed project already has containers it refuses to run. In the event of interrupted cleanup, inspect with docker compose -f docker/compose.yaml -p resilix-drill ps and use docker compose -f docker/compose.yaml -p resilix-drill down only for this lab.
