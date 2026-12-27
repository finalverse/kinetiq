# Research boundary and next experiment

Phase 03 tests how far explicit geometry and a small amount of language
conditioning can go before training a joint human prior. The available
identity and expression bases, rig and image predictors come from
[GNM](https://github.com/google/GNM). No foundation model was trained.

| Research line | Engineering decision | Falsification test |
| --- | --- | --- |
| [SMPL-X paper](https://arxiv.org/abs/1904.05866) and [implementation](https://github.com/vchoutas/smplx) | Preserve one articulated topology and fit a registered subregion. Do not assume equal vertex order or interchangeable licenses. | Withhold mask points and measure neck, hands and joint drift separately. |
| [Get3DHuman](https://arxiv.org/abs/2302.01162) | Separate sampled morphology from appearance and test controllability before considering learned texture priors. | Recoloring must leave native positions identical. Compare future learned interpolation against deterministic endpoint and diversity tests. |
| [EMOCA](https://arxiv.org/abs/2204.11312) | Keep expressive dynamics distinct from shape stabilization. | Test expression trajectories against annotated landmarks and independent human ratings in addition to geometric distance. |
| [Human Motion Diffusion Model](https://arxiv.org/abs/2209.14916) and [code](https://github.com/GuyTevet/motion-diffusion-model) | Propose a clip through a bounded rig interface and evaluate its consequences. Start with a deterministic gesture. | Compare contact slip, temporal derivatives and prompt adherence at matched joint order, scale and sampling rate. |

The supplied reference and [Derong Jin's research page](https://humathe.github.io/)
motivated the comparison workflow. The screenshot is design context. No
person in it was modeled or used as training data.

## Proposed study

1. Secure a derivative-use grant for registered clothed scans with calibrated
   images, annotated joint trajectories, multiple expressions, occlusion masks
   and synchronized timestamps. Keep participant partitions disjoint. Record
   failures and coverage by region. Use new subjects for the blind test.
2. Freeze the existing coefficients and train a small conditional residual
   predictor for face and shoulder motion. Keep rigid alignment, units and the
   camera model identical to baseline. Ablate semantic controls, temporal
   conditioning and observed-view masks one at a time.
3. Budget accelerators only after measuring memory and iteration cost on the
   permitted subset. Record hardware, manifest and weight hashes, optimizer,
   seeds and library lock. There is no current GPU budget or training claim.
4. Score registered residuals, view reprojection, cross-frame appearance,
   limb drift, invalid contacts and motion plausibility. Require region-level
   uncertainty, blinded review and no decline on underrepresented cohorts.
   Keep the [Body promotion criteria](../architecture/UNIFIED_HUMAN_REPRESENTATION.md)
   separate from software regression tests.

Incomplete evidence must remain uncertain. A plausible completion can be
useful as a generated preview while carrying zero measured scan coverage.
