# Data admission and model cards

The [fixture manifest](../../kinetiq/fixtures.json) enumerates four synthetic
clips and eight derived stills. [Source and attribution](../../gnm/prediction/fitter/sample_data/README.md)
document the origin and Apache-2.0 notice. The application grants only local
evaluation. No individual consent is inferred from public availability.

    Source declaration → allowed use and split → byte digest → local inference
                                                               ↓
                                     aggregate metrics ← frame evidence

check_splits rejects mixed split membership by subject or byte digest, missing
source, non-synthetic records and altered grants. fixture selects exact names
and checks SHA-256 before decode. The evaluator assumes a trusted immutable
installation. Sets 01 and 02 are development sequences and their stills stay
with them. Sets 03 and 04 are evaluation sequences. They have been inspected
during development, so future blind evaluations need new subjects. There is
no training split and no learned weight update. Other existing SDK loaders
remain outside this test catalog.

| Adapter | Inputs and expected output | Requirements and exclusions |
| --- | --- | --- |
| v4 Shape Head, Body and OpenXR | Seeded synthetic coefficients, named controls and rotations to model-space geometry | CPU NumPy, verified v4 files. Body lacks trained pose correctives. Check redistribution rights per model. |
| GLR Edge XXS and GMR ViT Large | Single-subject RGB to inferred landmarks and Head coefficients | Image dependencies, CPU LiteRT, manifest-pinned metadata and weights. Single uncalibrated camera, no body estimates. |
| Local Gemma | Short design direction to enumerated actions | Optional operator-provided Ollama and gemma4:e2b. Review model terms independently. No weights or server bundled. Tested on synthetic instructions only. |
| Future learned prior | Registered geometry plus paired performance | Planned. No weights, evaluation or inference claim. |

Record operator, authority, allowed derivatives, retention deadline, removal
contact, training permission, coordinate calibration, annotation versions,
split and digest for any future source. Separate people before augmenting
views or fitting models. Rebuild derivatives after withdrawal. Never infer
sensitive demographic labels from geometry. Evaluate annotated cohorts only
with permission and report sample size, missingness, per-region tail errors
and uncertainty. Four generated clips are inadequate for claims about bias
or population accuracy.
