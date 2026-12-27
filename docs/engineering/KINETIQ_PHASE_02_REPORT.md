# KINETIQ Phase 02 · Engineering report

**0.2.0.dev0 is ready for local developer review. Public release remains blocked.**

Open [the expression study](../atelier.html) with WebGL 2 or run the
[six example workflows](../../examples/README.md). The branch is
feat/kinetiq-phase-02, based on the clean 44650ab rebrand. A clean archive
of a0c4dce reproduced the final packages. Main, origin, the original branch,
the GNM reference checkout and other Finalverse repositories were left in place.
There was no deployment, release, push, account provisioning or live world edit.

## Changes

| Area | Delivered | Scope |
| --- | --- | --- |
| Platform | Native Mac ctypes handling, automatic surfaceless EGL on bare Linux, lighter NumPy installation, Unicode image loading | [Platform evidence and unsupported combinations](PLATFORM_COMPATIBILITY.md) |
| Release | Locked extras, normalized sdist, repeat wheel builds, isolated installs, CycloneDX, checksums, CI and dependency auditing | [Release procedure](RELEASE_ENGINEERING.md) |
| Generation | Named v4 identity interpolation, expression and pose, identity-locked transitions, geometry and reprojection diagnostics | [Generation architecture](../architecture/GENERATIVE_ARCHITECTURE.md) and [representation](../architecture/UNIFIED_HUMAN_REPRESENTATION.md) |
| Agent | Ten tools with shared schemas, local cache verification, consent gating, bounded sessions, cooperative cancellation, stage callbacks, receipts | [Agent execution](../architecture/AGENTIC_ARCHITECTURE.md) and [MCP](../architecture/MCP_INTEGRATION.md) |
| Studio | OpenXR control study, neutral comparison, surface, topology, points, displacement, reloadable JSON and display OBJ | Fixed pair of identities, four grouped expressions, no texture synthesis |
| Ecosystem | Versioned projects and assets, consumer checks, contribution templates and example clients | [Host integration boundary](../architecture/FINALVERSE_INTEGRATION.md) |

The earlier 1.0.0.dev0 identifier was an unpublished placeholder. This branch
uses the requested 0.2 line. Use a fresh environment for installation. The
original gnm namespace, research tests and license notices are preserved.
See [baseline](KINETIQ_PHASE_02_AUDIT.md), [progress](IMPLEMENTATION_PROGRESS.md)
and [migration notes](../MIGRATION.md).

## Local test evidence

Mac arm64, macOS 27.3, CPython 3.12.16. Research groups ran in separate
installed-package processes with the full lock, LLVM and FFmpeg available.
No PyOpenGL override. Offline SDK tests also ran against final clean installs.
The research code did not change between the locked rerun and final packaging.

| Group | Passed | Skipped |
| --- | ---: | ---: |
| Shape excluding visualization | 2441 | 14 |
| Prediction including visualization | 1540 | 0 |
| Mitsuba | 75 | 0 |
| Raster comparison | 6 | 0 |
| Remaining visualization | 174 | 0 |
| SDK | 59 | 0 |
| Total unique test cases | **4295** | **14** |

Thirteen skips required CUDA and one required JAX x64. Nested subtests and
repeat runs are excluded. Original deprecation, dtype, image-loading and
numerical edge-case warnings remain. Earlier failures included missing
FFmpeg, the Mac GL binding, the 2 GiB Linux memory limit and a missing
OpenXR cache in the agent session. Retesting used a local FFmpeg executable,
the handler fix, an isolated 9 GiB Linux VM and an operator-staged checkpoint.
The temporary larger VM was removed after testing.

### CPU model checks

[verify_models.py](../../tools/verify_models.py) uses seed 201, two examples
per model and float32 identity, expression, local axis-angle rotations and
translation. Max absolute coordinate errors in metres against the native
NumPy reference follow.

| CPU runtime | Head | Body preview |
| --- | ---: | ---: |
| NumPy 2.5.5 | 0 | 0 |
| JAX 0.12.2 | 2.98e-8 | 2.38e-7 |
| PyTorch 2.16.0 | 2.98e-8 | 4.77e-7 |
| TensorFlow 2.22.1 | 5.96e-8 | 2.38e-7 |

The limits are 1e-6 m for neutral and repeat evaluations and 1e-5 m for
posed batches and single-vs-batch evaluation. Also checked names, rotation
frames, exact triangle indices, finite outputs and lossless single-mesh NPZ
round trips. For each differentiable backend, checked one responsive
coordinate derivative with respect to the first identity coefficient against
a centered NumPy finite difference at ±0.01. Absolute tolerance 3e-5 and
relative tolerance 0.005. These are narrow numerical regression probes.
They do not establish universal gradient, device, optimizer or scientific parity.

### Controlled geometry study

[evaluate.py](../../tools/evaluate.py) compared three blend amounts to direct
coefficient evaluations, then measured a nine-frame expression and head-turn
transition. Each initial mesh had zero tiny faces at the 1e-12 square metre
threshold and zero unused vertices. All endpoint checks passed.

| Variant | Expression RMS displacement | Max step | Max second difference | Single local run |
| --- | ---: | ---: | ---: | ---: |
| Head | 1.414 mm | 3.552 mm | 1.361 mm | 9.01 ms/frame |
| OpenXR Head | 5.217 mm | 5.020 mm | 1.932 mm | 2.52 ms/frame |
| Body preview | 0.980 mm | 4.846 mm | 1.856 mm | 15.99 ms/frame |

Timings exclude loading, rendering and file output. Controls differ across
variants. The figures describe motion magnitude on a synthetic trajectory.
They are neither end-user frame rates nor a comparison to real human motion.

On the bundled 384 × 480 synthetic image the pinned local portrait workflow
matched 729 GLR observations to projected GMR vertices. Median discrepancy
was **16.05 px** and p95 was **39.95 px**. The spread warrants further
investigation of camera, visibility and model disagreement. No ground-truth
scan, general reconstruction accuracy, demographic validity or likeness
claim follows. Body remains a preview without trained pose correctives.

### Studio, agent and artifact checks

- Offline Chrome exercised the product, guide and three research pages at
  1440 and 390 px. The editor passed at 1390 and 390 px. Checked all five
  sliders, neutral comparison, camera changes, displacement, reset, JSON
  reload, invalid input recovery and OBJ. Inspected both layouts and
  reduced highlight clipping. The initial OBJ preserved all 35,324 indexed
  triangles. Compared to the saved project's 17,821 full-precision vertices,
  maximum display deviation was 10.33 µm and RMS was 4.07 µm.
- An actual stdio client discovered the tools, rejected an attempted path,
  generated, validated, visualized and exported an OpenXR project on both
  Mac and Linux. The direct portrait review completed six stages. Consumer
  checks verified all four receipts. Tests cover corrupt cache bytes,
  permission denial, mismatched frames, quota, busy, cancellation and retry.
  No external LLM was required or connected.
- Clean wheel and sdist installs passed 59 contracts each under 3.12 and
  3.13. The Ubuntu 3.12 wheel passed the same 59. Mac 3.13 exercised the
  final wheel with image and agent extras, a Unicode portrait filename,
  portable editor and examples. Windows x86-64 wheel resolution only passed
  for all + dev on 3.12 and 3.13. CI configuration passed actionlint locally.
- Both Python distributions matched byte for byte across repeated builds
  and the clean archive. The CycloneDX inventory differed only in timestamp
  and serial number. Package SHA-256 prefixes are e12de7d1a7dd371d for the
  wheel and c5366a78eb14bd5e for the sdist. Full digests are in SHA256SUMS.

## Review files and open gates

The ignored local dist/phase2 folder contains packages, review and evidence
directories. Open review/studio.html for the standalone editor. The rebuilt
site is under _site. The prior local site remains in dist/phase2/phase1-site.
No checkpoints, user captures or local logs were committed.

1. The locked OSV audit reported one advisory among 217 packages,
   [Pillow GHSA-rr9w-vmjp-9cg9](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9),
   without a listed fixed version. The affected ImageMath workflow is unused.
   Re-lock and re-audit before release. See [data handling](../architecture/SECURITY_AND_PRIVACY.md).
2. Run hosted CI, Windows native tests, broader Apple hardware and CUDA
   comparisons before extending support. Resolve graphics and performance
   differences on representative devices.
3. Review package identity and third-party redistribution rights. Require
   independent scans, video, calibrated cameras and appropriate usage rights
   for research claims. No new learned prior, real-time resident control,
   cloud inference or automatic publication was added.
