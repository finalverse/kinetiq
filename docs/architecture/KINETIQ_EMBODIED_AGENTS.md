# Embodied agents · experimental

An agent can direct a character without receiving the editor’s filesystem authority. Test by rejecting missing grants, stale or changed plans and cancellation, then running an approved sequence through save, restore and animated export.

```mermaid
sequenceDiagram
  participant L as Planner
  participant H as Trusted host
  participant R as Runtime
  H->>R: Discover delegated entity and inspect
  R-->>H: Entity, revision, pose and recent events
  H->>L: Direction and allowed verbs
  L-->>H: Ordered gesture names
  H->>H: Resolve presets, validate, inspect and approve
  H->>R: Replace score if base and grants still match
  R-->>H: Revision and observed state
  H->>R: Separately approve save or export
```

## Authority boundary

The [controller](../../kinetiq/embodied.py) is a host-side Python object for a single runtime. Trusted code selects that runtime and retains the object. Expose only validated data to untrusted planners. The Python process itself is trusted. A digest binds the host decision to the reviewed bytes. It does not authenticate a principal. Never let a model choose its own grants, approvals, paths or callback.

| Capability | Effect |
| --- | --- |
| inspect | discover one delegated actor, available actions, timing and capabilities, inspect sampled state, geometry summary and recent events |
| motion | replace a score while paused or ready, with explicit review of the current plan |
| speech | additionally required to attach or retain a timing curve in a proposal |
| save / export | separate document-bound approvals, UUID filenames, at most eight total files in a fresh host-selected directory |

The `kinetiq.plan/1` proposal binds the target entity, identity, full base digest, operation, required capabilities, constrained gestures, durations and optional speech track. The host regenerates this plan from the current project before applying it. A changed cursor or revision invalidates the base. Missing approval cannot be repaired by model output. A plan cannot set a new identity or garment. The browser does those through explicit user edits.

```python
from kinetiq.embodied import Controller, choreography, proposal
from kinetiq.performer import Performer
from kinetiq.runtime import Runtime
from kinetiq.state import digest

actor = Runtime.create().initialize(Performer())
host = Controller(actor, grants=["inspect", "motion"])
print(host.discover())
plan = proposal(actor.document, choreography("wave, present, listen"))
print(plan)
if input("Use this score? Type apply to accept. ") == "apply":
    host.apply(plan, approval=digest(plan))
    actor.transition("activate")
    actor.advance(1500)
    print(host.inspect()["state"]["pose"])
```

For a local language proposal, pass `ollama=True` with an authorized short direction. The [local adapter](../../kinetiq/direct.py) sends only instructions and direction text to `gemma4:e2b` at loopback port 11434. It requests 1–6 allowed names, has a 45 s socket timeout, caps output at 64 KiB and performs no automatic pull. The result must satisfy the same schema as the offline vocabulary. The limit on all authored scores is eight cues and 24 s. No free-form model code is executed. Playback continues independently while Creator waits for a proposal.

## Feedback and transport

- [MCP](MCP_INTEGRATION.md) exposes twelve tools including `sequence`. The latter accepts a profile, cue list and phase in [0,1], returns state and an ephemeral mesh handle, and acquires no live controller or voice grant. Its export tool produces a static sampled mesh. [Run the stdio client](../../examples/agent.py) to see a real exchange.
- Both event and controller histories are bounded at 128. The controller records grant denials, stale plans, cancelled plan application, applied plans and delivered files. They are in memory. There is no durable compliance ledger. Cancellation is cooperative at plan and export checkpoints. A blocking native call cannot be preempted here.
- [Tests](../../tests/test_runtime.py) and the [real host run](../../tools/bench_runtime.py) exercise the lifecycle and transfer one private gesture asset to a second identity. There is one decision maker per actor. Specialist planners or distributed scheduling need a throughput or quality advantage before deployment.
