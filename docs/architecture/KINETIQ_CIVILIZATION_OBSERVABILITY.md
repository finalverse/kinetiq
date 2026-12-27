# Observing private editions

`Harbor.metrics()` returns `kinetiq.counts/1` after checking the current read grant. It reports the registered pair, active members, present forms, current-world event count, visits, ticks, contacts, designs, trials, contributor count and inspections. Presence is zero during suspension and after exit. Forms counts refer to active logical bindings. Runtime instances are destroyed after sampling. An on-screen cast preview can remain available while occupancy is zero.

```mermaid
flowchart TD
    Events[Committed events] --> Counts[Anonymous counts]
    Vault[Restricted snapshots] --> Counts
    Vault --> Projection[Authorized studio view]
    Projection --> Scene[Positions and generated meshes]
    Counts --> Ledger[World ledger]
    Admission[Fabric] --> Votes[Role choices or unavailable]
    Votes --> Projection
```

No external telemetry or private text in counts. A dashboard in a two-person simulation cannot guarantee anonymity against inference. Do not publish these counts for actual people. The local Studio is an operator surface, not a public aggregate. It deliberately sees the cast and location. Never treat read access to renderable GLBs as copy protection.

Every successful operation includes sequence, previous event digest, event digest, wall time, grant reference hash, edition, state, tick, visit token and evidence digest. The SQLite checksum covers the current complete envelope. Event verification detects accidental changes. No independent trusted time or remote attestation. Only the latest heavy state is materialized. Recovery uses that checkpoint rather than reconstructing private memory from public events. Rejected requests produce errors and leave the last committed state intact. No failed-prompt text is retained.

Use the [verification procedure](../engineering/KINETIQ_PHASE_05_VERIFICATION.md) for timings. Separate render frames, simulation steps, model admission and operator actions when interpreting throughput.
