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
