"""Bake two evaluated GNM v4 Head meshes for KINETIQ Studio, without weights."""
from pathlib import Path
import numpy as np

from kinetiq import generate, load_shape
from kinetiq.studio import _pack

model = load_shape()
identity = np.zeros(model.identity_dim, dtype=np.float32)
identity[:4] = (2.5, -2, 1.5, 1)
data = _pack(generate(model), generate(model, identity=identity))
Path("docs/mesh.js").write_text(
    "// Finalverse KINETIQ. Two quantized GNM v4 Head outputs, Google LLC, Apache-2.0.\n"
    + "const KINETIQ_HEAD=" + data + ";\n"
)
