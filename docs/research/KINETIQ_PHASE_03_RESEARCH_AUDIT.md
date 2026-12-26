# Human World Engine · Preflight

The local Phase 02 branch was clean at 85f4b06e045a71d399cc37424d058a283dfb18db before branching. Local main was 69a73d4. The configured origin points to finalverse/kinetiq. This audit covers the checkout, not a hosted release. See the [prior engineering report](../engineering/KINETIQ_PHASE_02_REPORT.md).

## Reproduction and inventory

On Apple Silicon with Python 3.12.16 the locked environment resolved 218 packages. Before edits, 59 SDK tests passed. The NumPy verification script returned zero batch versus single max error for both Head and Body. The site checker resolved 367 local targets, 12 brand pairs and a wheel. The existing browser smoke test passed at 1390 and 390 pixels. Repeat with the v4 cache and local Three staging described in the development guide.

```sh
uv lock --check
python -m pytest -q tests
python tools/verify_models.py numpy
python tools/check_release.py
node tools/check_studio.cjs _site/atelier.html
actionlint
```

| Layer | Existing leverage | Missing experiment |
| --- | --- | --- |
| Research core | [GNM](https://github.com/google/GNM) shape bases, joint transforms, NumPy and differentiable backends, OpenXR conversion and optional renderers | Registered facial transfer across different bases |
| Perception | GLR landmarks, GMR regression, fitter and synthetic image/video fixtures | Compare independent fits with a shared identity on a sequence |
| SDK | Named project coefficients, sampling, identity blending, expression and pose keys, mesh checks | Separate persistent traits from time, appearance and evidence |
| Agent | Versioned recipe, pinned cache, session tools, MCP over stdio and bounded exports | Inspectable language intent and evidence-driven repair |
| Studio | Browser orbit and editor over a limited set of exported deformations | Inspect full evaluated poses and compare the same motion on two identities |
| Distribution | Editable install, lock, package checks, deterministic build and ten workflow files | Hosted evidence and artifact rights review |

## Decisions from research

[SMPL-X](https://smpl-x.is.tue.mpg.de/) illustrates the value of keeping hands, face and body in one articulated surface. Retain the Body surface and solve for its coefficients. An initial native v4 probe found 4,592 matching mask points with submicron residual after eye translation, yet directly pairing sorted indices gave a median discrepancy near 31.5 mm. The entire head did not give a bijection. Validate the mask and reserve independent points before measuring improvement. This proxy cannot establish recognition accuracy.

[EMOCA](https://arxiv.org/abs/2204.11312) motivates evaluating expression separately from identity. A temporal filter should retain the changing expression. [Motion Diffusion Model](https://arxiv.org/abs/2209.14916) and its [reference implementation](https://github.com/GuyTevet/motion-diffusion-model) suggest a motion-prior adapter with explicit coordinate conventions. First establish a deterministic baseline with joint, contact and loop checks. The supplied sampling study motivates a repeatable identity path and independent material edits. No external likeness, dataset or competing weights are needed.

## Priorities and risks

1. Validate an interoperable state and evaluate transfer against the zero-face baseline on held-out points. Stop on correspondence drift.
2. Test semantic edits against measured dimensions, and shared identity against pixel residuals and temporal derivatives. Preserve adverse results.
3. Connect a local language planner to bounded operations and an inspectable Studio. Use CPU inference, optional loopback inference and browser WebGL. Separate model claims from tool availability.
4. Require authorized multiview captures, calibrated cameras, identity-separated evaluation, varied body proportions, expression annotations, contact labels and GPU budgets before learning a new joint prior. One synthetic subject cannot establish population performance.

No Windows or CUDA device is available here. Resolve platform wheels separately from runtime checks. Hosted workflows require a pushed revision and remain unverified. Keep weights out of distributions pending review of each checkpoint and data license. A locked audit still flags Pillow 13.0.0 under [GHSA-rr9w-vmjp-9cg9](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9). The scan supplied no fixed release. Keep image experiments on known fixtures and rerun audit before distribution.
