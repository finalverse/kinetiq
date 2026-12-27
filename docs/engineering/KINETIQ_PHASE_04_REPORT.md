# KINETIQ 0.4.0.dev0 · Living Human Engine

**Private experimental milestone.** The new runtime owns an actor's identity, project and clock. A local planner can propose a performance. The human approves the score and can then edit or export it. [Creator Studio](../architecture/KINETIQ_STUDIO.md) loads the same animated GLB used for [Blender verification](../architecture/KINETIQ_CONNECT.md). The earlier SDK, MCP operations, Studio and GNM research interfaces remain available.

## Review on the development Mac

In `dist/phase4/review`, open `Preview.html` for offline inspection or `First-encounter.mp4` for a silent 9.4 s demonstration. `Launch Creator.command` starts the local editor using the checkout’s existing environment and enables optional loopback Ollama direction. Only an explicit plan request invokes the language model. Open `Performance.blend` to edit the imported rig or `Performance.glb` to evaluate interchange. `Performer.json` is the editable source with a timing curve. No recorded speech or model weights are embedded.

The review character waves for 3.0 s, presents for 2.7 s, nods for 1.8 s and listens for 1.9 s. Drag to orbit. Compare the eye and head turns using Face, then inspect the hand and planted feet in Full body. The technical jacket is procedural. The human is stylized. Voice activity drives the face without phoneme recognition.

## Delivered and measured

| Area | Maturity and objective | Outcome |
| --- | --- | --- |
| [Runtime](../architecture/KINETIQ_RUNTIME.md) | Experimental. Recover the same state and keep two clocks in step | Exact state replay, 90 updates each, 8.40 ms p95 for two actors on the benchmark Mac |
| [Motion](../architecture/KINETIQ_MOTION.md) | Experimental. Bound drift and preserve identity | Four gestures, 283 probes, zero planted-foot drift. No walk cycle |
| [Communication](../architecture/KINETIQ_COMMUNICATION.md) | Experimental. Require audio permission before invoking a provider | PCM, authorized WAV, voice timing and five animated facial channels. No voice generator |
| [Agents](../architecture/KINETIQ_EMBODIED_AGENTS.md) | Experimental. Scope commands to a reviewed entity and revision | Real Ollama and MCP exchanges, cancellation, stale-plan rejection and separately approved delivery |
| [Connect](../architecture/KINETIQ_CONNECT.md) | Experimental. Reproduce animation in an external application | Blender 5.3.1, nine frames, worst vertex discrepancy 0.000716 mm. Browser preview has fewer skin influences |
| [Studio](../architecture/KINETIQ_STUDIO.md) | Experimental. Edit one take, reload it and view it offline | Desktop editing, desktop and narrow viewport playback, local project and GLB downloads |
| [Appearance](../research/KINETIQ_CLOTHING_RESEARCH.md) | Research preview. Keep native body invariant under garment changes | Two cuts, three palettes, four paired body tests. No cloth solver |
| [Reusable assets](../research/KINETIQ_PHASE_04_RESEARCH.md) | Experimental local motion manifest | Verified transfer to another seed. Identity and voice excluded |

[Verification details and commands](KINETIQ_RUNTIME_VERIFICATION.md) separate Python updates, local language inference, browser animation and renderer checks. Private raw outputs live under `dist/phase4/evidence`. [Implementation progress](IMPLEMENTATION_PROGRESS.md) records the corrections made after inspection.

## Regression and package status

| Local suite | Passed | Skipped |
| --- | ---: | ---: |
| Shape without visualization | 2441 | 14 |
| Prediction | 1540 | 0 |
| Mitsuba | 75 | 0 |
| Other visualization | 174 | 0 |
| Renderer parity | 6 | 0 |
| SDK contracts | 95 | 0 |
| **Total** | **4331** | **14** |

The total excludes subtests and repeated installations. Thirteen skips need CUDA and one is the upstream JAX float64 skip. The new six-way CI matrix covers Python 3.12 and 3.13 on macOS, Linux and Windows. Workflow syntax and lock checks passed locally. Binary dependency resolution for Linux and Windows x86-64 passed for both Python versions. The native execution evidence here is macOS only.

On this Mac both clean wheel and source archive installations passed the 95 portable tests on both interpreters. Repeated package builds matched. SHA-256 prefixes were `82d8446c660df0cb` for the wheel and `b932ab08487fbf33` for source. Full checksums and a CycloneDX inventory are in `dist/phase4/packages`. The separately generated inventories differed across runs. Reproducibility applies to the two packages.

## Release decision

- **Production-ready** — No new runtime or visual subsystem is promoted to production on this evidence.
- **Research preview** — Body anatomy, registration and appearance still need validation across diverse bodies and poses.
- **Planned** — Learned motion, phoneme alignment, contact simulation, cloud execution, additional engines, asset distribution and live Finalverse world integration. See the [roadmap](../ROADMAP.md).
- **Blocked** — Native Windows and CUDA evidence, hosted CI, the unresolved Pillow advisory and redistribution review. See the [intake and closure criteria](KINETIQ_PHASE_04_AUDIT.md).

Work remains on `feat/kinetiq-phase-04` from `f061373`. Main, the original GNM checkout and repository settings were left untouched. No changes were pushed, published or deployed.
