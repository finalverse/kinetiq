# Phase 09 private authoring checks

This diagnostic never binds a resident or grants consent. Keep editable masters, derived likenesses, review IDs, rendered views and performance GLBs private. A simulation proxy must be reviewed separately.

## Reproduction

Use the project virtual environment with Pillow, macOS and the installed Blender application. The destination must be new and its parent must exist.

```sh
python -m pytest -q tools/test_form_art.py
python tools/form_art_worker.py ../Anyone3D dist/phase9/art/reproduction
```

The runner copies a pinned subset of Anyone3D d018c7d8 and rejects changed source. Its smoke test draws its own synthetic sheet and exercises the upstream approval logic only on that disposable job. There is no planner input, existing job selection, provider access or personal mode. The upstream plan command is offline. Each child inherits a minimal environment and a macOS profile denying network and restricting writes to the new work directory. Other user and volume reads are restricted, with exceptions for the environment and two worker scripts. System reads remain possible. Put a file named CANCEL in that directory to stop the run. The supervisor samples process-group RSS (4 GiB), elapsed time (300 s), output (512 MiB) and entry count (2048) every quarter second. These are watchdogs with possible overshoot. Use trusted fixtures only.

The independent review fingerprint covers the exact input, prompt, smile/closed/open split in order, sheet, review, points and overlay, plus the neutral GLB on the scan route. Closed is neutral. Require a separate authorized digest and repeat the check on immutable staged bytes before a future personal build. This helper confers no authorization. The one-node embedded-texture preflight rejects external references, rigs, animation and existing targets. It is a narrow structural check for trusted fixtures, not a general upload validator.

## Measured results

Blender 5.3.1 (6dba84d904e6) built and reopened both synthetic masters. In each case the worker exported a plain GLB and a separate performance. The latter preserves the original geometry, stores explicit named target order per animated node under extras.kinetiqOral version 1, and drives five nodes exclusively from baked weights. It reimports the clip at 24 fps and samples eight keyframes at six-frame intervals without setting controls during playback. The comparison uses evaluated world vertices in both directions and all seven meshes. See playback/transport.json.

| Mode | Worst nearest vertex error (mm) | Worst absolute weight error |
| --- | ---: | ---: |
| Face alone | 11.46252 | 1 |
| Grouped targets | 0.000022 | 0.000000060 |
| Baked playback | 0.000022 | 0.000000060 |

These are rounded upper bounds over both fixtures. Only the sampled keyframes are covered. The synthetic smile and jaw weights use the unit triangle. Blink, Brows and Round are unavailable and each rejects nonzero input. Inspection of five views per fixture showed a coarse projected profile on the approximation and conspicuous white gaps at the temple, ear and crown plus a duplicated eye on the back of the synthetic scan. Reject both as finished likenesses. Geometry transport did not resolve material fidelity.

The existing Performer preserves its registered 4,592-point face mask and held-out partition. Connect retains Smile, Blink, Jaw, Brows and Round. Calling form_art.influence_report on each of the eight Phase 09 generated Connect GLBs found 88 joints, 38,984 vertices, 74,000 triangles and 604 vertices using the second weight set per file. Nine sampled keyframes per file yielded a worst 0.818184 mm loss after dropping the second set and renormalizing. Preserve both sets. This calculation uses Connect local transforms, inverse bind matrices and morph positions in a CPU reference, not a native runtime measurement.

## Admission and open work

The Studio 6549354a936 S2 native fixture ran with source modules on installed Blender. No customized executable was verified. The automation profile limits scenes to 100,000 vertices, 600,000 corners, 256 objects and 256 materials, 64 bones per armature and zero shape keys. The static package proxy caps both vertices and triangles at 32,768. S2 and Core E1 bound the skeleton to 64 joints and total geometry to 100,000 triangles. The approximation face alone has 172,704 triangles. Core source admits the Studio generator through the reviewed S2 package path. No generator remapping or E1 admission was attempted.

Personal RGB rights, Perception fitting and occlusion comparison, confidence-weighted registration versus a measured neck attachment, body/garment clearance, gaze and eyelids, manual overlay approval, denoiser fallback, re-render after reopening, S0 export and River Voices/Infinity playback remain open. This work establishes a private transport diagnostic only.
