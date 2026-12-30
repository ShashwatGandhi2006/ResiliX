# Verification report — v1.0.0
Executed on Linux, Python 3.12.16 and Chromium (Playwright).
- Core tests: 25 passed, no failures/errors. Includes deterministic simulation, graph validation and reachability, fault windows, all four faults, comparison consistency, ranking, resource trade-off, restart, traces, JSON, persistent SQLite archive and explicit connection close/rollback, actual local HTTP proof.
- JavaScript syntax: node --check web/app.js passed.
- Browser smoke: complete navigation, fault injection, all four policies, CSV download, add/edit node, validate/run, traces, replay selection, actual live recovery drill, save/load/delete. Passed with no uncaught page errors.
- Docker Compose configuration and runner included; Docker was unavailable in the build environment, so the optional container drill was not executed.
- Windows launchers reviewed; Windows execution not available. CI targets Windows and Linux. Core uses stdlib only.
- Optional browser test: install playwright separately, python -m playwright install chromium, then python tests/browser_smoke.py. The default setup does not install browser test components.

## Reference output — deterministic simulation, not production measurements
Default: 6 services, 18 requests/s, 60-second arrival horizon, seed 42, 350 ms SLO, Payment primary crash at 15 s for 25 s. Identical 1,080 offered requests for each policy.

| Strategy | Availability | SLO attainment | P95 (ms) | Failed | Replica-seconds |
|---|---:|---:|---:|---:|---:|
| Primary only | 58.24% | 58.24% | 286.00 | 451 | 360 |
| Bounded retry | 60.19% | 40.28% | 1790.55 | 430 | 360 |
| Replica failover | 100% | 100% | 226.84 | 0 | 720 |
| Adaptive recovery | 100% | 100% | 220.24 | 0 | 720 |

This illustrates a latency/reliability versus resource trade-off under selected assumptions. No claim of production improvement. Adaptive is ranked first on this example by SLO, replica-seconds, then p95. Other scenarios can select a different strategy.

Actual live worker proof: primary healthy, secondary healthy, primary unavailable after termination, standby healthy, restarted primary healthy, standby healthy. The process cleanup succeeded. Timing varies by laptop.

## Core test transcript
```text
test_archive_persistence (test_engine.ApiTest.test_archive_persistence) ... ok
test_connection_closes (test_engine.ApiTest.test_connection_closes) ... ok
test_live_proof (test_engine.ApiTest.test_live_proof) ... ok
test_rollback (test_engine.ApiTest.test_rollback) ... ok
test_validation_endpoint (test_engine.ApiTest.test_validation_endpoint) ... ok
test_all_injections (test_engine.EngineTest.test_all_injections) ... ok
test_bounds (test_engine.EngineTest.test_bounds) ... ok
test_compare_same_workload (test_engine.EngineTest.test_compare_same_workload) ... ok
test_conservation (test_engine.EngineTest.test_conservation) ... ok
test_custom_graph (test_engine.EngineTest.test_custom_graph) ... ok
test_cycle_rejected (test_engine.EngineTest.test_cycle_rejected) ... ok
test_deterministic (test_engine.EngineTest.test_deterministic) ... ok
test_disconnected_rejected (test_engine.EngineTest.test_disconnected_rejected) ... ok
test_duplicate (test_engine.EngineTest.test_duplicate) ... ok
test_failover (test_engine.EngineTest.test_failover) ... ok
test_fault_window (test_engine.EngineTest.test_fault_window) ... ok
test_impact (test_engine.EngineTest.test_impact) ... ok
test_invalid_dependency (test_engine.EngineTest.test_invalid_dependency) ... ok
test_json_serializable (test_engine.EngineTest.test_json_serializable) ... ok
test_latency_slo (test_engine.EngineTest.test_latency_slo) ... ok
test_percentile (test_engine.EngineTest.test_percentile) ... ok
test_recovery_ranking (test_engine.EngineTest.test_recovery_ranking) ... ok
test_restart (test_engine.EngineTest.test_restart) ... ok
test_single_replica_fault (test_engine.EngineTest.test_single_replica_fault) ... ok
test_trace_accounting (test_engine.EngineTest.test_trace_accounting) ... ok

----------------------------------------------------------------------
Ran 25 tests in 1.785s

OK

```
