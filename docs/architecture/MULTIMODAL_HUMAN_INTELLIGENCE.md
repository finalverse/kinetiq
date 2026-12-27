# Images, landmarks and video evidence

[sequence.py](../../kinetiq/sequence.py) adds a bounded experiment to the existing
single-frame SDK. Call evaluate("set_01", sequence=True) for 12 frames beginning
at index 10, or pass sequence=False for four still views of one synthetic
subject. The returned pair contains chosen camera-space meshes and aggregate
diagnostics. No identity matching or storage service is involved.

    Pinned synthetic media → RGB → GLR landmarks and GMR Head estimates
                                      ↓
                Independent fit ← compare → partially shared identity
                                      ↓
                    Per-frame error budget → one weight for the shot

* Observed evidence consists of decoded pixels from generated media. Each
  landmark, rotation, expression, focal estimate and 3D position is inferred.
  The held-out or occluded side of a face has no independent confirmation.
* Compute a componentwise median across the shot. Interpolate each identity
  toward that center with one common weight. Re-evaluate Head with the
  original pose, translation and expression. Project 729 vertices using the
  SDK pinhole convention and compare to the GLR pixels.
* Starting at 1, halve through 1/16, then fall back to 0. Every frame must
  stay within the specified median and tail budgets. The final choice uses
  the same detector evidence as the comparison. It cannot certify accuracy.
* Missing files, unknown IDs, digest drift, nonfinite values and invalid
  projections reject the experiment. The fixture supplies the single-subject
  assumption. Cuts, multiple people and tracking through occlusion require
  an explicit segmentation policy.

All shots are processed offline. The median uses future frames. Fixed identity
does not stabilize pose, camera motion, texture or illumination. The still
images are extracted views from a monocular video. A calibrated multiview
study will need synchronized exposures, camera intrinsics and extrinsics,
consented surface references and separate tests for hands and body. The
[benchmark](../research/KINETIQ_BENCHMARK_FRAMEWORK.md) reports cases where
the spatial score worsened.
