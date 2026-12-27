# Finalverse integration boundaries

KINETIQ owns parameter resolution, deformation, measurement and rendering
previews. A host owns participant authorization, identity binding, scheduling,
artifact storage, world revisions and rollback. The SDK works without the
other Finalverse repositories.

```text
Host → bounded project → local Session or stdio MCP → v4 Shape → mesh handle
Host → approved RGB → GLR / GMR + intrinsics → camera Head → mesh handle
Mesh handle → validate / evaluate → preview or export → asset and receipt
Trusted receiver → inspect_asset → host review and explicit grant → optional import
```

## Working contracts

- [Human project](../../kinetiq/human.schema.json) or legacy
  [shape recipe](../../kinetiq/recipe.schema.json). The latter is supported
  by execute and the CLI. MCP generate uses only the new project schema.
- [Registry](../../kinetiq/registry.py) and [MCP setup](MCP_INTEGRATION.md).
  Tool results expose session references and summaries. An opaque handle
  expires at process exit and is never a resident identifier.
- [Asset receipt](../../kinetiq/asset.schema.json) with the local payload.
  The native mesh uses metres. Inspect the supplied frame. An artifact
  digest proves consistency with a trusted receipt, not authorship or rights.

```python
from pathlib import Path
from kinetiq.assets import inspect_asset

for receipt in Path("agent-review").glob("*.json"):
    doc = inspect_asset(receipt)
    if doc["provenance"]["preview"]:
        continue
    print(doc["asset"]["file"], doc["provenance"]["frame"])
```

## Proposed adapters

| Consumer | Handoff | Still required |
| --- | --- | --- |
| Studio and headless Blender | GLB with trusted metadata | Axis conversion, appearance, scale and rig binding |
| Storm and Viewer X | Indexed geometry and future binding | Rest transforms, frame time, bounds and level-of-detail transitions |
| Conductor and civilization services | Read-only project proposal | Per-resident grants, revision checks, preview and rollback |
| Digital identity services | Opaque local asset reference | Expiry, deletion, revocation and separate identity records |
| Embodied simulation | Unrigged geometry in a disposable experiment | Retargeting, collision, contact and physical validation |

No adapter writes to an existing world or assigns behavior. A generated
surface cannot establish a person's identity or physical capabilities.

## Phase 03 read-only bridge

A Finalverse consumer can invoke perform via the existing stdio session.
Read the [state envelope](UNIFIED_HUMAN_REPRESENTATION.md), verify the mesh
receipt and confirm triangle and position hashes against the returned NPZ.
Preserve the model frame, pose phase and Body preview flag. Reject missing
grants and unsupported rig versions. A session handle expires when the
process exits. Map to a resident only in a separately authorized application
transaction. No external world or identity registry is updated by KINETIQ.
