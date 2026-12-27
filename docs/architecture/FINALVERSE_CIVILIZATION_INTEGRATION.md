# Finalverse host integration

[Audited revisions](../engineering/KINETIQ_PHASE_05_ECOSYSTEM_AUDIT.md) · [Source bridge](../../integrations/residency/bridge.cpp)

```mermaid
flowchart LR
  Operator -->|review and approval| Host
  Host -->|private policy| KINETIQ
  KINETIQ -->|generated body| Runtime
  KINETIQ -->|command and scoped files| Bridge
  Bridge --> CivilizationOS --> ANIMA
  Bridge --> SOULS
  Bridge --> MutSeaShadow
  Bridge --> Conductor --> GENESIS --> SpatialDB
  SpatialDB -->|blockers| ViewerNavigation
  Bridge --> FVP --> WorldLineReader
  Host -->|bounded question| Fabric
  Host -->|one transaction| Vault[(Private SQLite)]
```

## Deployment

Use macOS with Xcode tools, CMake, Ninja, Homebrew OpenSSL and the previously provisioned KINETIQ environment and verified model cache. From a source checkout set `CORE`, `STORM`, `SPATIALDB`, `MUTSEA` and `VIEWER` to the absolute source roots listed in the audit. A previously tested Release build may be supplied through `CORE_BUILD`. Build into an ignored folder.

```sh
sh integrations/residency/build.sh dist/phase5/host
python -m tools.check_residency dist/phase5/host
```

Optional `--gateway /absolute/path/to/ai-gateway` requires the reviewed Fabric environment and its configured Finalverse scheduler. The native code links existing libraries at build time. No vendored sibling sources, live world credentials, downloads or remote calls are required for the offline trial.

`kinetiq.native/1` is a subprocess response for the trusted host. The host passes a closed operation name, world, pair, tick, presence and visit number. Only allowlisted file basenames and exact scoped journal paths survive staging. Every step starts a new process. Core checks ABI, ticks, resident count and SDK projection. Nonzero exit, deadline, unexpected version, malformed counts or missing checkpoint abort the write. A separate Swift process checks both free movement and collision. No generic command endpoint exists.

ANIMA supplies settlement state. SOULS provides autonomous offline responses. Fabric can advise independently with a constrained choice. A busy scheduler can abstain. No message contains another resident’s journal. All movement interpolation stays inside the renderer. Production authority for cross-user grants, permanent construction and journal commits stays external.
