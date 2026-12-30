# Architecture & API
Browser HTML/CSS/JavaScript → loopback HTTP JSON server → validated simulation or live proof → SQLite snapshot store.
- backend/engine.py: DAG validation, deterministic event scheduler, service replica pools, fault injection, policies, graph impact, metrics and traces.
- backend/live.py and worker.py: actual ephemeral HTTP subprocess orchestration, probe and cleanup.
- backend/server.py: same-origin loopback host checks, request limits, static file path checks, serialized workspace operations and explicit SQLite transaction/connection close.
- web/app.js: navigation, Canvas topology edges/charts, interactive node editing, replay and downloads.
- docker/: optional isolated two-worker project; scripts/docker_drill.py orchestrates only the fixed lab project.
API routes:
| Method | Route | Purpose |
|---|---|---|
| GET | /api/health | Server status/version |
| GET | /api/default | Demo config, descriptions and model run |
| POST | /api/run | {config} simulate |
| POST | /api/compare | {config} compare four strategies |
| POST | /api/validate | {config} validate topology and impact |
| POST | /api/live | {} observed local worker experiment |
| GET/POST | /api/archive | List snapshots / {name,config} save |
| GET/DELETE | /api/archive/:id | Load or remove snapshot |

The simulator supports 2–14 reachable services, max 6 dependencies per service, max 80 expanded calls per request, rates 1–60 requests/s, duration 20–120 seconds, 1–4 replicas. Fault windows must fit duration. No command injection endpoints, no user-supplied URLs, no public auth. Local service only. Request body limited to 150 KB. Archive max 100 runs. Archive re-simulates on save from validated config rather than accepting client-produced evidence. Working data is excluded from Git.
