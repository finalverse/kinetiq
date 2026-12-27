# Human World Engine measurement protocol

Use the working tree with the verified v4 cache. The video section also
requires the image dependencies and both pinned predictors. Run with one
thread per BLAS worker for repeatability. Keep stdout as JSON Lines and
stderr separate. Aggregate metrics contain no input pixels or coefficients.

~~~sh
python -m pytest -q tests
python tools/bench_world.py --video > metrics.jsonl
for backend in numpy jax tensorflow pytorch
do
    python tools/verify_models.py "$backend"
done
node tools/check_world.cjs study.html
~~~

Omit --video for the geometry and motion checks alone. The browser probe
needs Playwright and local Chrome. It blocks the network, exercises two
viewport widths and parses both downloads. Use the
[engineering report](../engineering/KINETIQ_PHASE_03_REPORT.md) for the
individual research suite commands and hardware limitations.

## Registered synthetic study

The judge in [bench_world.py](../../tools/bench_world.py) reconstructs the
target from each seed 0–31, re-evaluates Body with and without fitted face
coefficients and checks agreement with the adapter's reported scores. The
two paths share registration and the underlying Shape model. This evaluates
within-model transfer on withheld vertices. It cannot establish accuracy on
unseen humans or constitute an independent scan reference.

| Quantity | Definition and interpretation |
| --- | --- |
| Mask RMS | Subtract the mean XYZ difference on 3,673 training points, then take the square root of the mean squared Euclidean norm on 919 held-out points. Convert metres to mm. Every seed must improve over zero face coefficients. Report median and 95th percentile across seeds. |
| Geometry | Mesh enforces finite XYZ and valid triangle indices. A tiny triangle has area ≤1e-12 m². Require zero at phase 0.5 for the seed test. Geometry hash stability alone cannot detect intersections. |
| Semantic response | Sweep legs and shoulders together through −1, 0, 1 with seed 17. Require rising vertical extent and shoulder joint distance. A separate leg-only edit must leave shoulder span unchanged. |
| Identity and style | Test canonical endpoint equality, identical state key and topology across time, and unchanged XYZ under palette substitution. Appearance consistency here means fixed material controls at corresponding coordinates. Photometric fidelity is unmeasured. |
| Motion | Default three-second clip sampled at 24 intervals/s including both endpoints. Require bitwise loop closure. Maximum foot displacement from the first sample and range of left forearm length must each be below 1e-5 m. Report the maximum vertex distance between neighbors and maximum norm of the second finite difference, in metres per sample and per sample squared. |
| Cost | Elapsed wall time divided by 73 samples, including state validation and hashing, excluding load, bind, rendering and I/O. Report one run, never extrapolate this to delivered FPS. |
| Backend | The separate native script uses seed 201, batches of two, corresponding arrays, a finite difference coordinate and backend gradients where available. Max absolute XYZ error tolerance 1e-5 m, neutral and repeat tolerance 1e-6 m. |

## Inference and uncertainty

Use the [fixture catalog](../../kinetiq/fixtures.json). Video indices
10–21 inclusive at 10 fps form each shot. Stills are four views per set.
Identity spread is the median across frames of the RMS coefficient difference
from the componentwise median. Temporal variation is RMS across all frame
second differences and identity channels, in coefficient units per sample
squared. Motion and camera estimates are kept fixed during this comparison.
Shared weight w multiplies both variation measures by 1 − w by construction.
This reduction is an algorithm property and must be read alongside the pixel
residuals.

For each frame compute Euclidean distances between 729 GLR points and
pinholes projected from corresponding Head vertices. Report the mean of
frame medians and the mean of frame p95s in pixels. Allow at most +0.75 px
median and +1.5 px p95 on any frame relative to independent inference.
The development thresholds are heuristics. The chosen weight uses the
same pixels being scored. No calibrated uncertainty or ground truth is
available.

| Sequence | Weight | Independent median / p95 px | Selected median / p95 px |
| --- | ---: | ---: | ---: |
| Video 01 | 0.125 | 15.385 / 38.894 | 15.344 / 38.839 |
| Video 02 | 0.25 | 6.468 / 20.454 | 6.441 / 20.323 |
| Video 03 | 0.25 | 4.590 / 18.867 | 4.704 / 18.963 |
| Video 04 | 0.125 | 9.774 / 52.340 | 9.911 / 52.437 |
| Stills 01 | 0.0625 | 12.374 / 42.238 | 12.496 / 42.115 |
| Stills 02 | 0.0625 | 6.765 / 21.931 | 6.850 / 21.833 |

The worst selected increase on any single frame was 0.683 px median and
0.568 px p95. Forcing full sharing on video 04 gave a mean frame median
of 11.977 px. High absolute tail error remains a failure mode, even within
the relative budget. New datasets must publish absolute error, coverage,
failed frames, grants and identifiers for camera calibration and model pins.
