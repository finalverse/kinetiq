# Phase 04 intake · Living Human Engine

I verified a clean feat/kinetiq-phase-03 at f0613736293011632634ba4964b0864d8a60a37d
before branching. Phase 01 (44650ab) introduced the SDK and the rebrand,
02 (85f4b06) added tools, packaging and named composition, and 03 added the
registered performer, standalone editor and local planner. Local main and
origin/main were 69a73d4. No tags were present. Origin points to
finalverse/kinetiq. The three previous engineering reports remain historical.

## Reproduction before edits

On Apple Silicon macOS 27.3, 12 logical CPUs and 32 GiB, the lock check,
73 SDK tests, disposable rehearsal, registration and motion benchmarks,
actionlint, 404 local targets, 12 brand pairs and Phase 03 browser checks at
1390 and 390 px passed. Median held-out error was 3.874 to 3.051 mm across
32 seeds. Peak foot drift was zero on the prior 73-frame greeting. One warm
run measured 4.04 ms/sample. The benchmark excludes loading and rendering.

## Decision

The existing v4 Body is already rigged. Use its bind joints, topology and
weights with the registered identity, preserve the state/1 contract and
separate pose evaluation from the player clock. Keep edit and export grants
outside saved projects. Test a multi-cue performance in Python, Three and
headless Blender. Compare deformed points and carry a loss register across
the boundary. Keep earlier Studio and research interfaces available.

## Release-blocker register

| Gate | Investigation and closure test |
| --- | --- |
| Windows / CUDA | Neither a Windows host nor NVIDIA runtime is available. Require actual matrix results and native CUDA parity before claiming support. |
| Hosted evidence | Read-only GitHub Actions query returned zero runs. New workflows require an authorized push and completed run for this commit. |
| Dependency | uv audit reported [one advisory](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9) across 217 packages. PyPI returned 13.0.0 as latest Pillow and the advisory lists no patched release. The affected ImageMath code path is unused. Require a published fix, compatible re-lock, full tests and clean audit. |
| Rights | The [GNM v4 card](https://huggingface.co/google/gnm-v4) and [synthetic fixture notice](../../gnm/prediction/fitter/sample_data/README.md) specify Apache-2.0. Preserve the additional MIT notice in LICENSE. Keep weights, model cache, voice data, downloads and user assets out of source. Review exact artifacts and dependencies before redistribution. |
| Body and garments | No trained pose correctives or garment solver. Preserve [promotion gates](../architecture/UNIFIED_HUMAN_REPRESENTATION.md). Require independent fit, contact and appearance evidence. |
| Learned motion | No approved training data or reference trajectories. Evaluate explicit controls first, keep learned inference experimental until separately verified. |
