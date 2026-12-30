# ResiliX — Distributed Systems Reliability Studio

**Shashwat Gandhi · v1.0.0 · Local-first systems engineering project**

ResiliX combines a deterministic dependency-call and queueing simulator, controlled chaos experiments, recovery strategy comparison, service topology editing, request traces, incident replay and a real HTTP failover drill. The aim is to explore the consequences of failures and recovery before trying changes on real infrastructure.

![ResiliX command center](docs/screenshots/dashboard.png)

## Run on Windows

1. Extract the whole ZIP into a writable project folder, for example `C:\Users\Asus\projects\ResiliX`.
2. Install standard Python 3.11 or newer (your existing Python 3.11.9 is suitable).
3. Double-click **setup.bat**. This creates a virtual environment and runs core tests.
4. Double-click **start.bat**. It starts the loopback server and opens **http://127.0.0.1:8791**.
5. **stop.bat** stops the managed server; **verify.bat** reruns tests.

Nothing to install via pip or npm; the core app uses the Python standard library and browser JavaScript. Internet, paid services, GPU, Ollama and Docker are not required for normal operation. The optional Docker drill requires Docker Desktop.

## What is included

| Module | Working capability |
|---|---|
| Command center | Live-rendered model metrics, dependency graph, node inspection and response-cohort timeline |
| Architecture builder | Add/edit/remove services, configure replicas, latency and dependencies; validated JSON import/export |
| Chaos lab | Four injection types: replica crash, increased delay, response loss, overload; configurable seed, rate, duration, SLO |
| Recovery arena | Same offered workload across primary-only, bounded retry, replica failover and adaptive restart/circuit routing |
| Trace explorer | Inspect sampled request execution traces, failed attempts and terminal failure causes |
| Incident replay | Time scrubber, playback, arrival-cohort success/latency SLO and ordered events |
| Live proof | Actual disposable local worker processes, measured HTTP probe responses, primary termination, standby response, restart verification |
| Experiments | Persistent local SQLite snapshots; save/load/delete and JSON export; comparison CSV export |
| Docker drill | Optional fixed Compose project to stop, probe and restart two isolated demo containers |
| Methodology | Model assumptions, ranking, metrics, reproducibility, limitations |

![Recovery arena](docs/screenshots/arena.png)

## Unique project contribution

ResiliX unifies a **dependency graph → controlled fault → competing recovery policies → request-level evidence → actual local proof** workflow. It makes resource cost and latency SLO trade-offs visible instead of equating availability with reliability. Standard techniques (priority queues, circuit breaking, failover) are not novel algorithms, and no research priority claim is made.

## Five-minute demo

- Open command center: select Payment and inspect upstream blast radius.
- Chaos lab: choose **Primary only**, a Payment crash starting at 15 s lasting 25 s, 18 req/s. Run and observe reduced availability.
- Recovery arena: compare all policies; examine SLO attainment and provisioned replica-seconds. Try a delay or overload fault and note that policies can respond differently.
- Trace explorer: inspect a failed request after the baseline experiment; trace the failed service.
- Incident replay: scrub to the fault window and inspect events and outcomes.
- Architecture builder: add a service, change its replicas and validate/run.
- Live proof: execute actual temporary localhost workers; see independent observed results.
- Save an experiment and export JSON or the arena CSV.

## Model and proof distinction

The main result is a deterministic educational simulation, not measured infrastructure performance. Requests are generated in jittered time slots, scheduled in a priority queue and traversed through a directed acyclic service call graph. Each replica has one service slot. Queue pressure, request time, failures and bounded retries affect outcomes. Faults affect replica zero only. Failover has oracle-like knowledge of crash availability; real systems need health detection. Adaptive restart is simulated after a configured delay, and circuit routing is simplified. Latency and availability are model outputs, not calibrated production forecasts.

The **Live proof** tab uses Python subprocesses and real HTTP probes on ephemeral loopback ports. It verifies a controlled manual routing sequence, not a production proxy or automatic orchestration. The separately supplied **docker-drill.bat** runs a fixed two-container experiment; Docker is optional and was not available in the build environment.

## Developer operation

```bash
python -m unittest discover -s tests -v
python -m backend.server
```

The application binds to loopback. No arbitrary host targets or arbitrary shell commands are exposed by the API. The local archive is in storage/ (gitignored). Do not expose the service publicly or store sensitive production configuration.

## Documentation

- [Windows setup and troubleshooting](docs/INSTALLATION_WINDOWS.md)
- [Architecture/API](docs/ARCHITECTURE.md)
- [Simulation methodology](docs/METHODOLOGY.md)
- [Faculty presentation and viva](docs/VIVA_GUIDE.md)
- [Implementation and limitations](IMPLEMENTATION_STATUS.md)
- [Test evidence](TEST_RESULTS.md)

```
backend/       Simulator, local server, actual worker/probe system
web/           Original responsive interface
docker/        Optional isolated Compose lab
scripts/       Windows launchers and Docker drill runner
tests/         Core and optional browser tests
docs/          Technical guides and screenshots
demo-data/     Example topology and generated reference results
.github/      Linux + Windows CI
```

![Chaos lab](docs/screenshots/chaos.png)
![Measured local proof](docs/screenshots/live.png)
