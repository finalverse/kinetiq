# Human representation and handoff

A [human project](../../kinetiq/human.schema.json) controls one v4 geometry
model. A [receipt](../../kinetiq/asset.schema.json) describes one derived
asset. Visual style, actor identity, behavior and permissions live elsewhere.

| Component | Current interface | Boundary |
| --- | --- | --- |
| Head | 253 identity, 383 expression, four world-aligned joints | Teeth and eyes are parts of the model |
| OpenXR Head | 126 identity, 68 named expression channels, four joints | Named controls are distinct from PCA coefficients |
| Body preview | 352 identity, 383 expression, 64 bone-aligned control joints | Includes head, hands, skeletal and soft-tissue parameters, plus helper articulation. No trained pose correctives |
| Reconstruction | One v4 Head in camera metres | Image X right, Y down, camera looks along +Z. Studio flips Y and Z for display |
| Geometry | XYZ metres with indexed triangles | Model space unless the receipt declares camera space. GLB and OBJ carry unrigged geometry |
| Appearance and motion | Separate future assets | No learned material, live attachment, calibrated animation or agent memory is inferred from the mesh |

Body already has a head. Never append a second Head by array position.
Use exact model version, variant, rotation frame and names. Shared channel
names alone cannot establish geometric equivalence. A future binding needs
rest transforms, correspondence weights, jaw and eye evaluation, a joint
map, units, attachment and seam checks, and a separate rights grant.

## Body promotion proposal

Keep preview status until an independently held-out, consented evaluation
covers at least 100 subjects, ten articulated poses per subject and hand
closeups. Pre-register cohorts and publish sample counts and uncertainty.
Proposed targets include median registered surface error ≤5 mm, 95th percentile
≤15 mm, 95th percentile seam gap ≤1 mm and fewer than 1% of evaluated poses
with invalid contacts or self-intersections. Require finite output on every
supported backend and track regressions per region and cohort. These targets
have not been evaluated. Trained correctives require registered motion scans
and a separate dataset and derivative-use review.

## Phase 03 · State at a point in time

The interoperable unit is a JSON observation of one versioned performer.
Obtain the JSON Schema from the perform tool's output at
outputSchema.properties.state in the response to `kinetiq capabilities`.
It is also available as STATE in [state.py](../../kinetiq/state.py).
Validate the envelope separately from the executable PROFILE. The envelope
contains no executable instructions or retrievable URLs.

```mermaid
flowchart LR
  A[Validated profile] --> I[Identity and proportions]
  I --> R[Registered bind shape]
  T[Clip and normalized time] --> F[Expression and joint rotations]
  R --> G[Native posed surface]
  F --> G
  G --> S[State and geometry digests]
  P[Palette] --> S
  V[Source and validation evidence] --> S
  S --> H[Read-only consumer]
```

| Fields | Contract and invariants |
| --- | --- |
| schema, identity | kinetiq.state/1 and a synthetic lineage key. Hash the versioned canonical seed pair, blend, leg length and shoulder width. Reversed paths and endpoints canonicalize. The blend key rounds to 12 decimal places. It is unsuitable for identifying people. |
| geometry | Indexed surface counts plus SHA-256 of contiguous little-endian u32 triangles and f32 XYZ respectively. Preserve winding and order. The adapter emits model coordinates in metres, Y up, front toward positive Z. |
| anatomy | Rig version, joint count and regions. Sample.joints carries the corresponding in-memory positions. Resolve joint names against the exact rig before retargeting. |
| semantics, pose, expression | Identity controls, current yaw and lift, smile and blink. These compact summaries cannot invert the full native coefficient vectors. |
| appearance, motion | Palette, greeting/1, duration in seconds and phase in [0,1]. Clothing is a presentation treatment. Native geometry is independent of the palette. |
| model, provenance | Adapter and version, pinned manifest digest, source class, recipe digest and use scope. A consumer must check its own grants. |
| evidence, validation | Confidence is null on generated geometry. The preview status covers finite mesh construction and non-regression of mask RMS. The rehearsal adds separate quality checks. |

To reconstruct, keep the exact profile alongside the state. Re-evaluate at
the same phase and compare topology, identity and geometry digests. Compare
coordinates numerically across platforms if byte equality fails, then require
a fresh review. A digest is an integrity check, never an authorization token.

### Registration boundary

Translate neutral Head using the two eye-joint centroids. A cKDTree pairs
each hockey-mask vertex with one Body vertex. Require a bijection, 4,592
points and maximum distance at most one micrometre. Exclude indices 0,5,10…
in Head mask order. After subtracting training centroids solve for the 100
Body face coefficients with ridge penalty 1e-5 and clip each to ±2.8. Measure
the held-out residual using those same training centroids. This controls
translation only. Keep scale and the existing neck, jaw, hands and Body
topology. Never copy PCA coefficients by name across the two identity bases.
There is no added seam, yet neck deformation, eye occlusion, hand contacts and
the unregistered scalp still need independent evaluation.
