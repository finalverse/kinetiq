# Finalverse integration boundaries

## Running today

```text
Host / agent → JSON recipe → validation → Shape → mesh → Studio, OBJ, GLB, NPZ
Local RGB → GLR → face ROI → GMR + camera → Head parameters → Shape → mesh
Research tools → temporal fitter → OpenXR expression conversion → rig channels
```

The integration surface is local Python and a subprocess protocol. No other
Finalverse repository, account, hosted inference, network daemon or world
store is required. The host supplies a trusted model source and cache. The
first load can reach an external model host. The offline viewer contains
coordinates and topology. It does not include an inference runtime.

A host reads `kinetiq capabilities`, validates the
[recipe schema](../../kinetiq/recipe.schema.json), and passes a named set of
v4 weights to `execute` or the CLI. Model vocabulary is checked at execution.
Save the recipe, model version, artifact digest, package commit, framework
versions and coordinate frame alongside any derived asset. Set input limits,
time budgets and storage policy outside the SDK. A file export grants no
permission to identify a person, create a resident or modify a world.

## Proposed adapters

| Consumer | Proposed handoff | Required before integration |
| --- | --- | --- |
| Studio and headless Blender | GLB preview plus topology and frame metadata | Validate scale, axis conversion, material handling and asset permissions |
| Storm and Viewer X | Indexed mesh and a separate rig binding | Measure frame time, validate rest pose, bounds and level-of-detail transitions |
| Conductor and civilization services | Read-only recipe proposal and result summary | Scope per resident, require consent, revision checks, preview and rollback |
| Digital identity services | Opaque asset IDs and explicit grants | Separate identifiers from body data, expire access and support deletion |
| MCP clients | Typed wrappers around capabilities, inspect and execute | Restrict paths and resources at the host, authenticate and audit writes |

## Future research

Fit time-varying expressions with measured temporal consistency and test
retargeting on multiple rigs before allowing live motion. Compare confidence
against held-out, consented observations. No MCP server, autonomous character
generator, resident memory or live engine connection ships here.
