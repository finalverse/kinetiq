# KINETIQ 0.3.0.dev0 · Human World Engine

**Private developer preview on feat/kinetiq-phase-03.** The starting point
was the clean Phase 02 commit 85f4b06e045a71d399cc37424d058a283dfb18db.
The local main branch stayed at 69a73d4. The original research implementation
is unchanged. No publication, push, website deployment or external world
update was performed.

## Start here

Open dist/phase3/studio/Studio.html on the review workstation. Play the
greeting, inspect the face, then select Compare and adjust shoulder width
and leg length. The reference is on the left. Save a profile for exact
native evaluation. Export OBJ freezes the displayed suit surface.

For local language direction on this Mac, use the adjacent Launch Local
AI.command or run the lab command below. It opens a temporary loopback
session using the installed gemma4:e2b model. Try “Turn left, smile and use
jade”. Inspect the proposal, apply it, check motion and download the
checkpoint. Ctrl-C in that terminal stops the server. The portable file
has a smaller rule vocabulary and no network access.

~~~sh
python -m kinetiq.lab --ollama --profile dist/phase3/studio/profile.json
~~~

For a fresh checkout, see [installation](../INSTALLATION.md), the
[cache setup](../architecture/MCP_INTEGRATION.md), [site staging](../DEVELOPMENT.md#website)
and [director commands](../architecture/AGENTIC_KINETIQ_2.md). Generated
artifacts under dist are intentionally excluded from Git.

## Completed engineering

| Delivery | Evidence |
| --- | --- |
| [Human State Space](../architecture/UNIFIED_HUMAN_REPRESENTATION.md) | Versioned envelope, bounded authoring profile, stable synthetic identity key, anatomical and geometric references, source, uncertainty, model and validation fields |
| [Generative performer](../architecture/GENERATIVE_HUMAN_ENGINE.md) | Seeded identity path, semantic proportions, registered Head transfer, OpenXR expression mapping, one native Body topology with 37,105 vertices and 74,000 triangles |
| [Motion](../architecture/TEMPORAL_HUMAN_MODEL.md) | Continuous gesture and expression sampling, identity and endpoint checks, measured speed repair |
| [Agent and MCP](../architecture/AGENTIC_KINETIQ_2.md) | Eleven tools discovered over stdio, perform and validate exercised. Local planning, guarded retries, profile review, replay, cancellation and staged export tested |
| Studio | Offline Chrome checks at 1390 and 390 px. Motion, face inspection, two identities, materials, proposals, invalid text, profile and OBJ downloads passed. Reviewed the actual frames and corrected eye occlusion, exposure, hairline and suit edges. Live Chrome also ran Gemma, rebuilt the turn, downloaded the checkpoint and replayed it in Python. |
| [Data governance](../architecture/HUMAN_DATA_ENGINE.md) | Synthetic manifest, digest checks, split isolation, [local access boundaries](../architecture/SECURITY_AND_PRIVACY.md) and a [read-only consumer contract](../architecture/FINALVERSE_INTEGRATION.md) |

## Experimental findings

- All 32 generated identities improved on 919 withheld face vertices per
  identity. Median RMS dropped from **3.874 to 3.051 mm** and p95 from
  **5.363 to 4.523 mm**. These are within-model errors. There are no
  real-scan accuracy or face recognition claims.
- The proportions sweep moved height from 1.645 to 1.796 m and shoulder
  span from 0.300 to 0.403 m. Across 73 default motion samples, maximum
  foot drift was zero and left forearm length range was 1.49e-7 m.
  Peak vertex step was 0.0917 m and peak second difference was 0.0164 m.
  One warm run took 8.02 ms per sample. A separate run took 4.06 ms.
  Both exclude viewport rendering.
- Gemma chose smile, wave, fast and cobalt on the first attempt. The
  sampled wrist speed was 2.047 m/s for a two-second loop. One repair
  extended it to 2.34 s and measured 1.750 m/s. This pacing limit is
  a design choice. The sample uses synthetic identity 17 with target 63.
- [Video and still views](../architecture/MULTIMODAL_HUMAN_INTELLIGENCE.md)
  ran on 48 video frames and eight derived stills. Adaptive pooling reduced
  coefficient variation by 12.5–25% in video. Mean frame median pixel
  residual worsened in videos 03 and 04 and both still sets. Absolute
  p95 error remained high in video 04. No blanket reconstruction improvement
  is claimed. See [full results and definitions](../research/KINETIQ_BENCHMARK_FRAMEWORK.md).

## Verification

Apple Silicon, macOS, Python 3.12.16. Research suites ran in separate
processes to avoid interference between native runtimes. The table excludes
nested subtests and repeated package checks.

| Suite | Passed | Skipped |
| --- | ---: | ---: |
| Shape excluding visualization | 2441 | 14 |
| Prediction | 1540 | 0 |
| Mitsuba | 75 | 0 |
| Other visualization | 174 | 0 |
| Renderer parity | 6 | 0 |
| SDK | 73 | 0 |
| Total | 4309 | 14 |

Thirteen tests require CUDA. The other test explicitly skips the JAX float64
case even with JAX_ENABLE_X64 set. NumPy, JAX, PyTorch and TensorFlow CPU
probes passed for both variants, with maximum absolute coordinate error
4.77e-7 m against NumPy. These checks cover the selected probes only.

~~~sh
python -m pytest -q tests
python -m pytest -q gnm/shape --ignore=gnm/shape/visualization
python -m pytest -q gnm/prediction
v=gnm/shape/visualization
python -m pytest -q "$v"/*mitsuba_test.py
python -m pytest -q "$v" --ignore="$v/gnm_mitsuba_test.py" --ignore="$v/render_gnm_mitsuba_test.py" --ignore="$v/render_gnm_parity_test.py"
python -m pytest -q "$v/render_gnm_parity_test.py"
python tools/check_rehearsal.py
python tools/bench_world.py --video
python tools/release.py dist/new-check
python tools/check_release.py --dist dist/new-check
~~~

The [disposable rehearsal test](../../tools/check_rehearsal.py) ran against
a clean wheel installation with only core dependencies. It rejected stale
approval, changed frame data and overwrites, cancelled after staging, then
checked receipt and geometry hashes. Both clean source and wheel installs
passed 73 tests on Python 3.12 and 3.13. Repeated builds returned matching
SHA-256 prefixes c220c7f9f4803356 for the wheel and b4af32692832a6f4 for
the source archive. The local packages directory includes full hashes and
the CycloneDX inventory. Existing Studio browser checks and actionlint
passed. Windows x86-64 binary dependency resolution succeeded for 3.12
and 3.13 and Linux x86-64 for 3.12. Resolution alone does not test execution.

## Planned

- Compare a learned residual prior on authorized registered data and reserve
  new blind subjects. Follow the [research design](../research/HUMAN_FOUNDATION_MODEL_RESEARCH.md)
  and [audit](../research/KINETIQ_PHASE_03_RESEARCH_AUDIT.md).
- Evaluate articulated contacts, calibrated cameras, motion capture and
  photometric appearance. The suit and skin are procedural. Pose correctives,
  learned clothing, physics, live residents and unrestricted language editing
  remain outside this build.
- Test external provider adapters only after a provider and appropriate grants
  are in place. The current remote interface has a local test double.

## Blocked release work

Native Windows, CUDA, hosted CI and redistribution review remain open.
No restricted training set or model weights were added. A locked audit
reported one advisory in 217 packages. The [Pillow advisory](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9)
listed no patched version when checked. Pillow 13.0.0 was the latest
available version in the package index at verification time. The affected
ImageMath operations are unused by the reviewed application code. Maintain
the finding, avoid untrusted image workloads and re-audit before release.
