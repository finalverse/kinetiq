# Local direction and review

The director turns language into an editable synthetic profile. The model
may choose a finite vocabulary of actions. Only the Python adapter constructs
geometry. Inspect [the vocabulary and graph](../../kinetiq/direct.py) and
[the capability schemas](../../kinetiq/registry.py) without loading weights.

~~~mermaid
flowchart LR
    P[Short text or profile] --> L[Rules or local Ollama]
    L --> V[Validate actions and identity lock]
    V -->|Invalid proposal, once| L
    V --> B[Bind registered geometry]
    B --> C[Sample 25 poses]
    C --> Q[Inspect topology and motion]
    Q -->|One duration repair| B
    Q --> R[JSON checkpoint]
    R --> A{Operator reviewed digest}
    A -->|Approve| T[Recompute and verify]
    T --> E[Private export]
    A -->|Change| P
~~~

## Rehearse a synthetic performer

Start with the [verified local model cache](MCP_INTEGRATION.md). From a
fresh private working directory, with the package installed, choose one
of these inputs. Each output path must be new.

~~~sh
python -m kinetiq.direct --text "smile and wave, cobalt" --out first.json
python -m kinetiq.direct --ollama --text "Turn left and smile" --out local.json
python -m kinetiq.direct --profile performer.json --out edited.json
~~~

The text CLI locks identity unless --change-identity is present. Direct
profile input intentionally allows identity authoring. A response with an
unknown field, action, duplicate action, incompatible edits or out-of-range
value fails. A language adapter may retry a malformed proposal once. A
network failure has no automatic fallback. The rules adapter accepts literal
actions joined by commas, “and” or “then”. It declines unparsed clauses.

Read the proposed profile, sampled wrist speed, facial residual, repair log
and phase set digest. Resume against the exact approval hash printed for the
reviewed checkpoint. Never treat an automatically calculated digest as evidence
of a human decision. The command demonstrates the invocation after review.

~~~sh
python -m kinetiq.direct --resume first.json --approve "$REVIEWED_DIGEST" --out take-01
~~~

A changed environment, missing weight, invalid mesh, cancelled operation or
different checkpoint prevents delivery. The SDK accepts a cancellation
callback at stage and frame boundaries. Inference in progress completes
before the next cancellation check. A successful export places the phase
0.5 NPZ, state, profile, checkpoint and file manifest in a fresh directory.
Discarding that directory removes this copy. The checkpoint retains editable
intent through the profile, not the raw prompt. Review any modified profile
through a new rehearsal. The approval check is an operator workflow, not a
digital signature or a platform-wide access policy. Existing SDK and MCP
mesh exports are independently operator-controlled.

## Interfaces

| Entry point | Execution and limits |
| --- | --- |
| Studio HTML | Offline controls and rule suggestions. Edits affect a local preview. |
| python -m kinetiq.lab --ollama | Start from the checkout after staging Three assets. Review an Ollama proposal before applying it. Motion changes re-evaluate poses. Check motion offers a downloadable rehearsal and review hash. A timing repair is stated in the checkpoint. The preview retains the entered timing. Stop with Ctrl-C. |
| perform over MCP | Supply a complete profile and phase. Returns a session mesh handle and state. Use validate before export. No language, remote endpoint or file path is exposed by perform. |
| direct.discover(cache) | Reports missing v4 files, CPU dependency and execution order. The local loader verifies bytes separately. The measured sample cost is recorded in the benchmark report. |
| direct.interpret | Operator can supply a remote callable taking prompt, intent schema and retry feedback only. Both model="remote" and allow_remote=True are required. No provider, credentials or automatic upload is included. Only the interface was tested with a local double. |

The live planner is fixed to a locally installed gemma4:e2b. It sees the
entered text and action vocabulary. The controller resolves actions relative
to the current profile and reports old and new values. Natural-language
interpretation can be wrong. Inspect every diff, particularly negations.
No multi-agent escalation, identity lookup, resident mutation or publication
is part of this path.
