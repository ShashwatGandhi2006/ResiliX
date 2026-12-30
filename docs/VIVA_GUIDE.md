# Faculty demonstration and viva
**Introduction:** ResiliX is a local-first distributed systems reliability laboratory. We model microservice dependencies and replica contention using a deterministic event scheduler, inject controlled faults, evaluate multiple recovery strategies under identical traffic, inspect request traces and replay incidents. We also run a separate actual HTTP drill with two disposable local worker processes to demonstrate measured restart and standby response.

**Demo:** 1) Inspect gateway/auth/orders/inventory/payment/database. 2) Inject a payment crash with primary-only policy. 3) Explain failed requests and upstream exposure. 4) Compare four policies and their resource trade-offs. 5) Replay fault and recovery. 6) Show actual worker proof, explicitly distinct from simulation. 7) Edit topology/save an experiment.

## Questions
- **Why distributed systems?** Services communicate through dependencies; one fault can affect dependent calls. Replica routing can reduce failures at resource cost.
- **What algorithm drives simulation?** Priority queue / min-heap of time-ordered events. For E queued events, heap insertion and removal are O(log E); actual work also depends on expanded graph calls, retries and requests. Graph impact uses reverse BFS, O(V+E) over nodes/edges, excluding stored path-copy overhead.
- **Why reject cycles?** The recursive directed dependency model must terminate; cycles need a different protocol/deadlock model.
- **Availability vs latency SLO?** A slow successful response contributes to availability but may fail the SLO.
- **Why not retry forever?** Retries add traffic and wait under load; this model limits one attempt.
- **Why can failover cost more?** More active configured replicas increase provisioned replica-seconds.
- **What is the circuit breaker?** Temporarily route away from primary after repeated errors. This is a simplified model, not a complete production implementation.
- **What is blast radius?** Potential upstream exposure in the dependency graph, not guaranteed failure.
- **Is it AI?** No AI model: deterministic system simulation, graph analysis and transparent ranking. Cause summaries are trace-derived.
- **Does it use real servers?** Main experiments are simulated. Live proof starts actual local HTTP workers, verifies shutdown and standby response, restarts and cleans up. Docker is an optional separate drill.
- **What is new?** Integrated topology design, fault simulation, comparable recovery strategies, trace-driven replay and separate real proof. The technical methods are established, not claimed as unpublished.
- **Limitations?** Simplified service queues and failure knowledge; no production traffic, service mesh, actual cloud cost or guaranteed reliability forecast.
- **Future work:** health detection delay modeling, correlated failures, distributed tracing collectors, actual reverse proxy and controlled test deployments with permission.
