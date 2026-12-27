# Phase 04 research and design decisions

**Question.** Which computations need inference, and which should be replayable after changing the renderer or moving to a CPU-only machine? The prototype uses learned v4 shape and expression bases and optionally a local language model for choreography. It resolves gestures to an editable deterministic score. No generative motion model was trained or benchmarked here.

## Architectural comparison

| System | Relevant mechanism | Decision and next experiment |
| --- | --- | --- |
| [Google GNM v4](https://huggingface.co/google/gnm-v4) | Registered parametric geometry, expression spaces and deformation rig | Reuse the pinned v4 models. Fit a head on one subset of mask vertices, measure the rest and carry the measured error through the runtime. See [Phase 03](../engineering/KINETIQ_PHASE_03_REPORT.md). |
| [Human Motion Diffusion Model](https://github.com/GuyTevet/motion-diffusion-model) | Text-conditioned latent sampling and iterative denoising in a research skeleton space | Compare retargeted clips with the same four directed gestures and freeze samples before playback. Check [code license](https://github.com/GuyTevet/motion-diffusion-model/blob/main/LICENSE), checkpoint, HumanML3D and underlying motion rights independently. PyTorch sampler cost depends on steps and device. No approved evaluation corpus or verified inference cost here. |
| [Audio2Photoreal](https://github.com/facebookresearch/audio2photoreal) | Audio-conditioned avatar motion and subject-specific appearance | A stronger input signal may improve conversational timing. Require independent performer consent, data rights, [license review](https://github.com/facebookresearch/audio2photoreal/blob/main/LICENSE), latency and human evaluation before testing. The shipped amplitude baseline uses no speaker model. |
| [HunyuanVideo-Avatar](https://github.com/Tencent-Hunyuan/HunyuanVideo-Avatar) | Audio-conditioned portrait or character video synthesis | Video is a possible review output. A reusable actor still needs joints, scale, collision proxies, identity bounds and a timed control interface. No weights imported. |
| [3D Gaussian Splatting](https://github.com/graphdeco-inria/gaussian-splatting) | Optimized radiance primitives from calibrated views, with a CUDA-oriented reference pipeline | Explore a separate appearance layer bound to an approved mesh. Check source license, view coverage, temporal flicker, edit drift and device memory first. No evidence of a production Apple GPU path here. |
| [Unity glTFast](https://github.com/Unity-Technologies/com.unity.cloud.gltfast) and [Unreal glTF](https://dev.epicgames.com/documentation/en-us/unreal-engine/gltf-file-format-support-in-unreal-engine) | Import into an engine's own material, skin and animation systems | Verify bone transforms, timing and coordinate loss in each engine independently. Start with the [Blender comparison](../architecture/KINETIQ_CONNECT.md) as the external reference. |
| [MuJoCo](https://github.com/google-deepmind/mujoco) | Dynamics and contact simulation | Drive a visual rig from simulated states first. Mass distribution and actuator constraints cannot be inferred safely from the visual mesh alone. No controller implemented. |

## Reproducible experiments

1. Run `python tools/bench_runtime.py` with the pinned cache. Repeat with `--ollama` on a host with the local model. Check action order and compare planning latency with pose and sample costs. Separate model startup from steady-state measurements in a future study.
2. The original collapsed control skeleton appeared plausible but missed native deformation by 7.81 mm. Reconstructing relative transforms for the complete deformation rig reduced the measured maximum below 0.001 mm. Reproduce with the [external comparison](../architecture/KINETIQ_CONNECT.md). A structural validator alone cannot prove a faithful pose.
3. Test identity independence with `python tools/check_wardrobe.py` and private motion transfer with the benchmark. Inspect [clothing limits](KINETIQ_CLOTHING_RESEARCH.md). A successful bind does not imply a convincing outfit.
4. For a future learned comparison, pre-register text prompts, stratify by held-out identities and report timing adherence, diversity, foot sliding, joint excursions, contact failures, blinded preference, peak memory and warm/cold latency on the same hardware. Evaluate data rights before downloading any motion, scan or likeness.

## Private motion package and future ecosystem

[Motion packages](../../kinetiq/assets.py) prototype a narrow reusable asset. `motion_package(cues, origin="authored")` returns `kinetiq.gestures/1` with an explicit private-review license marker, declared origin, runtime and score versions, exact checkpoint manifest, content digest and bounded cues. `resolve_motion(package, expected=trusted_digest)` reconstructs the permitted dependency set and verifies a separately pinned digest. Reject changed dependencies, extra fields, raw audio, missing origin and public license substitutions. The caller remains responsible for provenance and rights. No signature service is present.

```text
reviewed score → private manifest + trusted pin → validate schema and dependencies
                                                        ↓
                                   bind to a second identity → review new plan
```

The existing `kinetiq.asset/1` receipt covers static local exports. An interoperable library would need separate types for base models, rig mappings, motion, expressions, garments, materials and declarative workflows. Resolve a versioned dependency graph by digest in an offline allowlist. Reject cycles, missing pins and incompatible skeleton or shader versions. Attach origin, allowed derivatives, license identifiers, consent scope, expiry and revocation checks per input. Carry the most restrictive terms through composition. A future signed issuer registry and rights review would precede any sharing. No marketplace, payments, remote downloads or publication are included.

## Distribution research

Render locally from an immutable accepted take. A future worker can compute a candidate from a redacted revision and return an asset digest plus metrics. Verify dependencies and current revision before an atomic pointer swap. Test a stale result, worker exit and network partition while the previous take continues. This is a design for later validation. Phase 04 has no cloud planner, distributed lock service or background inference cluster.
