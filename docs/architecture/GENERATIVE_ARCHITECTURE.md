# Generating and measuring a human

The [v4 project](../../kinetiq/human.schema.json) is a set of named,
bounded coefficients. The existing Shape implementations own deformation.
No additional training, image synthesis or demographic inference is involved.

```text
JSON → schema → actual model vocabulary → dense identity A and B
                                              ↓ (1 − mix) A + mix B
expressions and local joint axis angles → v4 NumPy model → indexed mesh
                                               ↓
                              measurements / Studio / export
```

In [human.py](../../kinetiq/human.py), the model must match the requested
variant and version. Missing channels start at zero. A target and mix must
be supplied together. Both endpoints are checked even at zero blend.
Identity, target and expression each accept up to 32 channels in [−3,3].
OpenXR expressions use [0,1]. Pose allows up to 64 joint names with three
axis-angle components in [−1.57,1.57] radians. These budgets provide no
anatomical guarantee. Inspect names before editing. Signed principal
components have no universal semantic interpretation. The inherited CVAE
samplers reference v3 decoders. Do not apply those priors directly to v4.

## Motion

`performance(model, start, end, frames=9)` checks equality of the resolved
identity vectors. For 2–120 samples it applies cubic smoothstep to expression
and small pose components and evaluates the complete model per sample.
This is a short transition with no frame rate, dynamics, root trajectory,
gait model or guarantee against self-intersection. For large rotations use a
validated joint-space interpolation and contact model. The native prediction
fitter remains the entry point for video and multiview research.

## Verification

Run `python tools/evaluate.py` after staging v4. It checks parameter blend
endpoints and midpoint against direct calls. It reports control response,
surface area, unused vertices, tiny faces, elapsed time per generated frame,
maximum Euclidean step and second difference per sample. Timing includes
coefficient resolution and excludes model loading, display and file I/O.
`quality(mesh, reference)` assumes corresponding indices, frame and scale.
Use aligned, independently measured meshes to study geometric accuracy.

`Perception.agreement` projects the regressed camera-space Head through the
same assumed full-image intrinsics used at inference. It selects those vertices
listed by the GLR decoder and measures unweighted pixel residuals to detected
landmarks, including uncertain points. This detects disagreement even when
there is no scan. Shared model bias, visibility and camera error remain.
No population accuracy or likeness score follows from this example.

## Display approximation

[Studio](../atelier.html) evaluates two v4 OpenXR identities at rest and with
four separate expression groups at full strength. The browser interpolates
the rest positions and the four pairs of quantized displacement fields.
Normals are recomputed after edits. Change encodes Euclidean distance from
neutral A with saturation at 20 mm. The OBJ uses these display coordinates.
The JSON project stores the controls so the SDK can reevaluate the model.
The comparison is meaningful within this single indexed topology.
