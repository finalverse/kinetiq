# Bounded human modeling workflows

```text
Host → local checkpoint root + optional consented image + new output directory
                           ↓
Planner → discovery → MCP stdio or Session.call → schema and quota checks
                           ↓
          loaded model cache → local NumPy or LiteRT → session mesh ID
                           ↓
               validate / evaluate / visualize / export
                           ↓
     staged bytes → content digest → file + JSON receipt → host inspection
```

Read `kinetiq capabilities` offline. The registry in
[registry.py](../../kinetiq/registry.py) supplies the same twelve contracts used
by the MCP transport and Python dispatcher. Each tool has a version, input
and output schema, runtime dependencies, resource constraints, error codes and
model requirements. Only the operator can select a directory or image.

| Path | Ordered steps |
| --- | --- |
| Synthetic performance | perform, validate, export. See [the rehearsal workflow](AGENTIC_KINETIQ_2.md) |
| Generated | load, generate, validate, visualize, export |
| Reconstructed | analyze, reconstruct, validate, evaluate, visualize, export |

The host selects the path with `Session.review(project)` or `Session.review()`.
Use `call(name, arguments)` for one step. Models load lazily. Inspect is
independent. Each generation returns an opaque mesh handle. Review passes it
to later stages. A failed step leaves earlier completed artifacts intact.

- One active operation per session. A concurrent request returns busy. Up to
  eight meshes and sixteen exported payloads plus receipts are retained.
  Restart with a new directory for a new session. No automatic retries.
- History records the last 128 job IDs, tool names, states and canonical
  argument digests in memory. A running job completes, fails or is cancelled.
  Supply a progress callback to review and a cancellation predicate to either
  API. Native inference can finish before cancellation is observed. Artifacts
  commit only after a final cancellation check. End a dedicated process
  externally for a hard deadline.
- Receipts record source class, units, variant, package version, job,
  input argument digest, pinned manifest digest, preview status and asset
  hash. Reconstructed input arguments are empty. No photo digest is retained.
  Exact replay needs the separately authorized original input, locked
  environment and model cache. Numeric output may vary across devices.
- Use invalid for schema or semantic corrections, denied for missing grants,
  limit for quota, unavailable for dependencies or cache, and cancelled or
  busy for execution state. A planner cannot grant itself consent.

This is an execution service for a host agent. It needs no remote LLM,
background daemon or resident database. The example client is deterministic.

The [sequence sampler and host controller](KINETIQ_EMBODIED_AGENTS.md) have separate authority. Sequence returns one generated mesh and state per call. Live actors stay with their host.
