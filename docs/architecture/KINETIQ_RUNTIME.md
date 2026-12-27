# KINETIQ Runtime · experimental

A performer can survive a process restart if the host saves a small deterministic recipe and checks the exact model set on restore. The objective is equal sampled state at a saved cursor on the same machine, with no inherited permissions. [The benchmark](../../tools/bench_runtime.py) checks both the document and the complete sampled state, including the geometry digest.

```mermaid
flowchart LR
  Intent[Director or host] --> Plan[Review a scored proposal]
  Plan -->|host grant| R[Runtime]
  P[Versioned project] <-->|save and restore| R
  E[Verified GNM v4 cache] --> B[Shared Performer]
  B -->|bind| R
  T[CPU scheduler] -->|elapsed ms| R
  R -->|sample| S[Human State + mesh + joints]
  R -->|bake| G[GLB]
  G --> C[Creator player]
  G --> D[Blender]
  S -->|inspect| Intent
```

## Two contracts

[PROJECT](../../kinetiq/runtime.py) is the closed input contract `kinetiq.runtime/1`. It carries a 32-hex entity, bounded revision, Phase 03 profile, identity digest, checkpoint manifest digest, garment, cues, optional voice envelope, integer cursor and loop mode. The entity identifies an instance. The seed pair, blend and proportions determine synthetic identity. A garment, gesture or expression can change independently of identity. A profile edit can deliberately produce a different identity on the same instance.

[STATE](../../kinetiq/state.py) is the renderer-independent `kinetiq.state/1` observation. It describes one native geometry sample in metres, topology and position hashes, model, anatomy, semantics, pose, expression, motion phase, appearance, provenance, uncertainty and registration checks. Mesh arrays and world joint locations travel beside it. The recipe digest excludes cursor and loop mode. It includes the entity and revision. A project is editable, so the identity digest is a consistency check and carries no legal or biometric authority.

## Host example

After [staging the cache](MCP_INTEGRATION.md), run from a new private working directory with KINETIQ installed.

```python
from kinetiq.performer import Performer
from kinetiq.runtime import Runtime

engine = Performer()
actor = Runtime.create().initialize(engine)
actor.transition("activate")
actor.advance(1500)
actor.transition("pause")
before = actor.sample().state
actor.save("take.json")
actor.transition("unload")
resumed = Runtime.restore("take.json").initialize(engine)
assert resumed.sample().state == before
resumed.export("take.glb")
resumed.transition("activate")
resumed.advance(33)
resumed.transition("pause")
resumed.transition("resume")
resumed.transition("destroy")
actor.transition("destroy")
```

## Lifecycle and scheduling

```text
create / load / restore → loaded → initialize → ready → activate → active
                                     ↑          │                 ↕ pause / resume
                                   unloaded ← unload ←───────── paused
active at end → paused                  any live status → destroyed
```

- Initialization verifies held-out error against the baseline, shoulder span and height. Only ready or paused actors accept replacement scores. Every edit revalidates the whole document. A completed non-looping actor restarts at zero when resumed.
- Advance by 0–60,000 ms per call. A paused clock stays put. Direct sampling at a time has no clock side effect. Cue ends and loop boundaries are emitted even on coarse updates. The event history retains the last 128 records. No transcript or model process is in the project.
- Scheduler admits one to eight distinct actors, normally half the reported logical CPUs. It advances every clock, estimates sampling cost with an exponential average and rotates deferred evaluations. A host can hold the previous display pose on skipped frames. One costly evaluation can still exceed budget. The loop is serial and expects a single owner. Submit completed inference results between updates.
- One engine may share checked models and the cached atlas across actors. Unload drops an actor’s binding and cached state. Destroy removes the project from that object. Release the engine and all consumer references to free shared resources. In-flight jobs and approvals belong to the host. Creator keeps the old scene available until parsing succeeds.

## Storage policy

Restore accepts regular, non-symlink JSON up to 16 KiB, validates the pinned manifest and current schema, and starts loaded. Use the same package, model cache and numeric environment for replay. No migrations or remote fetch occur. The Python writer stages mode 0600 and links exclusively into a trusted local directory. Filesystems without hard links fail closed. Browser downloads use browser permissions. Nothing is encrypted by the SDK. Remove private projects, browser downloads, derivative exports and backups according to the owner's retention policy. Destroying a runtime does not erase files. See [verification](../engineering/KINETIQ_RUNTIME_VERIFICATION.md).
