# Simulation model

Each arrival is generated within a fixed offered-load slot using a seeded PRNG; identical scenario/seed yields identical arrivals. A min-heap ordered by event time and sequence processes invocation/completion events. Each replica tracks its next available service time. Requests execute dependency calls serially, recursively on the DAG. A call waits for an available slot, then executes a bounded deterministic service-time jitter. A wait above 750 ms fails using a modeled queue timeout. The workload can continue draining after the arrival horizon. Outcomes are grouped by arrival second rather than completion second.

## Faults
One target, one timed window, replica zero only. Crash makes that replica unavailable, delay adds 8 ms per severity point, loss compares deterministic noise to severity as a percentage, overload multiplies base service time by 1 + severity/10. Routing checks known crash health before dispatch and faults are evaluated when service begins. This is optimistic health awareness; real failure detectors have delays and false positives.

## Recovery policies
- Primary only: one active replica per service.
- Bounded retry: same capacity plus one retry after 100 ms.
- Replica failover: configure 1–4 active replicas per service, choose least busy eligible instance, bypass known crashed primary if others exist.
- Adaptive: same replicas, retry once, simplified breaker after three consecutive failed attempts bypasses primary for 2 s where a standby exists, simulated crash restoration after configured restart delay (bounded by scheduled fault end).
The breaker is intentionally crude; failure streaks are service-wide rather than per replica, not a production circuit breaker. The simulator does not model idempotency, holding upstream resource slots while waiting for dependencies, inter-service network RTT, real autoscaling or correlated infrastructure failure.

## Metrics
Availability = success/total × 100%. SLO attainment = successes with latency <= SLO / offered × 100%. Percentiles are nearest rank across all completed requests (including failures), with separate successful-only p95 available in the JSON. Error causes refer to terminal failure reasons, and per-node attempt errors can exceed request failures when retries occur. Recovery indicator = first three consecutive full-SLO arrival cohorts at or after fault start; zero is possible if fault is masked; unavailable if not observed. Replica-seconds = active replica count × arrival horizon, a capacity proxy rather than monetary cost.
Ranking: maximum SLO attainment, lower replica-seconds, lower p95 (in that order). Not a claim of universal optimality.

## Impact analysis
Reverse breadth-first traversal identifies potential upstream exposure and shortest call paths to target. This is a structural relationship, not a prediction that every exposed service fails. Sampled traces include first failed requests, slowest requests and representative successes; not complete telemetry.

## Measured proof
The optional actual process experiment uses two independent Python HTTP servers on ephemeral localhost ports. Probe both, terminate primary only, verify its HTTP response fails, route a probe to the standby, restart primary and verify both. Time measurements use monotonic wall clock. This demonstrates controlled failover/restart, not a deployed load balancer. The container experiment uses fixed names and loopback ports. No external infrastructure is targeted.
