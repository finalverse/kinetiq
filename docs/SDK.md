# KINETIQ SDK reference

The development API lives in `kinetiq`. [Migration and compatibility](MIGRATION.md)
cover the underlying research APIs. Imports and capabilities perform no downloads.

### Shape

```python
import kinetiq as k
import numpy as np

model = k.load_shape(k.ShapeConfig("body"))
pose = np.zeros((model.num_joints, 3))
pose[0, 1] = 0.25
mesh = k.generate(model, rotations=pose)
mesh.save("posed.npz")
k.preview(mesh, "posed.html")
```

- `ShapeConfig(variant="head", backend="numpy", major=4, source="http", cache_dir=None)`
  is immutable. Variants are head, openxr_head and body (v4 only). Backends
  are numpy, jax, pytorch and tensorflow. Sources are http, huggingface and
  kaggle. See [checkpoint policy](INSTALLATION.md#checkpoint-policy).
- `load_shape(config)` returns the original backend's GNM instance. Reuse it.
  Use the native callable for batching, differentiation or custom devices.
  `ModelError` preserves the original loader exception as its cause.
- `generate(model, *, identity, expression, rotations, translation)` accepts one
  NumPy model and any subset of these inputs. The shapes are (I,), (E,),
  (J,3) axis-angle radians and (3,) metres. Defaults come from the native
  model. v4 Head dimensions are 253, 383, 4 and Body dimensions are 352,
  383, 64. Read model.rotation_frame before transferring a pose.
- `Mesh(vertices, faces, frame="model")` validates finite V×3 positions and
  in-range integer F×3 indices. `summary()` reports counts, frame and bounds.
  `save(path)` writes a new OBJ, GLB or compressed NPZ with vertices, faces
  and frame. OBJ and GLB retain the coordinates and require the caller to
  track the frame. There is no rig, material or private source image in this mesh.

### Perception

```python
from kinetiq import Perception
import cv2

path = "gnm/prediction/fitter/sample_data/single_image/image_01.jpg"
rgb = cv2.cvtColor(cv2.imread(path), cv2.COLOR_BGR2RGB)
session = Perception()
points = session.landmarks(rgb)
print(points.image_coordinates[0].shape)
mesh = session.reconstruct(rgb)
```

`PerceptionConfig(preset="edge_xxs", source="http", cache_dir=None)` selects
GLR Edge or vit_large. GMR uses vit_large. `Perception(config)` caches loads
per instance. Use one instance per worker. Supply a nonempty uint8 H×W×3 RGB
array. A detector selects at most one region and raises NoFaceError if no
stable region is found. This does not guarantee face presence or quality.
`landmarks` yields Dense2DLandmarks including pixel positions and sigmas.
`parameters` returns a one-item GMRPrediction with estimated intrinsics.
`reconstruct` applies these parameters to v4 Head in camera space.
[Tracking, optimization and conversion](../gnm/prediction/README.md) remain
available in the underlying API.

### Studio

`preview(mesh, path, alternate=None)` writes a new standalone .html document.
An alternate requires identical topology and frame. Drag or use arrows to
rotate, +/− to zoom and Home to reset. Blend interpolates evaluated vertices.
Studio displays up to 65,536 vertices and quantizes normalized coordinates
to signed 16-bit values. Camera-space Y and Z are inverted for display only.
Use original arrays for measurement. Share previews as sensitive geometry.

### CLI and agents

```sh
kinetiq capabilities
kinetiq inspect head --names
kinetiq run --preview study.html --output study.glb < examples/head.json
kinetiq reconstruct gnm/prediction/fitter/sample_data/single_image/image_01.jpg --preview portrait.html
```

`capabilities()` returns JSON-compatible supported operations, independent of
installed extras. `execute(recipe, *, cache_dir=None, source="http")` validates
the [recipe](../kinetiq/recipe.schema.json), verifies names against the v4
catalog and returns a Mesh. Use up to 32 named weights per group in [−3,3].
This is an input budget, not an anatomical constraint. The CLI caps input at
16,384 characters. Host-chosen arguments control I/O. Success produces one
JSON object on stdout. Mesh results carry schema kinetiq.mesh/1, task,
frame, vertices, triangles and two XYZ bounds. Handled runtime errors exit 1
and report an error and message on stderr alongside native diagnostics.
Syntax errors exit 2. Existing outputs are never overwritten. Multiple
output writes are independent.

## 0.2 projects and evaluation

The [human project](../kinetiq/human.schema.json) adds v4 OpenXR Head,
two identities, mix and per-joint axis-angle pose. Use `kinetiq run` with
either input format. Read the [parameter limits](architecture/GENERATIVE_ARCHITECTURE.md).
Use this from a checkout after installation.

```python
import json
from pathlib import Path
import kinetiq as k

end = json.loads(Path("examples/blend.json").read_text())
model = k.load_shape(k.ShapeConfig(end["variant"]))
start = dict(end, expression={}, pose={})
frames = list(k.performance(model, start, end, frames=9))
print(k.quality(frames[-1], frames[0]))
print(k.coefficients(model, end)["rotations"].shape)
k.compose(end, model=model).save("performance-end.glb")
k.editor("expression-study.html", model=model)
```

The portable editor is a fixed OpenXR study. Load project accepts JSON saved
by that study with its specific endpoints and paired controls. The CLI and
Python accept the broader project schema. The OBJ represents display geometry.
For full precision, feed a saved JSON file into `kinetiq run --output result.glb`.

`Perception.agreement(rgb, mesh)` requires the matching image and camera-space
v4 topology. It reports the count, median and 95th percentile pixel distance
between projected GMR vertices and GLR landmarks. Keep measurements separate
from independent ground truth. The local CLI caps portraits at 16 MiB and
12 megapixels. Select the image extra for this feature.

For host integration, [ten local tools](architecture/AGENTIC_ARCHITECTURE.md)
use the same schemas announced by capabilities. See the [stdio setup](architecture/MCP_INTEGRATION.md)
and [six workflows](../examples/README.md).
