"""Typed access to the original GNM implementations. No network at import."""

from __future__ import annotations

from dataclasses import dataclass
from importlib import import_module
from pathlib import Path
from typing import TYPE_CHECKING, Literal

import numpy as np
from numpy.typing import NDArray

if TYPE_CHECKING:
    from gnm.shape.gnm_base import GNMBase

BACKENDS = ("numpy", "jax", "pytorch", "tensorflow")
SOURCES = ("http", "huggingface", "kaggle")
VARIANTS = ("head", "body", "openxr_head")
Source = Literal["http", "huggingface", "kaggle"]


class ModelError(RuntimeError):
    """A dependency, checkpoint or model contract could not be resolved."""


@dataclass(frozen=True, slots=True)
class ShapeConfig:
    """Remote model selection. Body requires v4."""

    variant: Literal["head", "body", "openxr_head"] = "head"
    backend: Literal["numpy", "jax", "pytorch", "tensorflow"] = "numpy"
    major: Literal[3, 4] = 4
    source: Source = "http"
    cache_dir: Path | None = None

    def __post_init__(self):
        if self.variant not in VARIANTS or self.backend not in BACKENDS:
            raise ValueError(f"Choose a variant from {VARIANTS} and backend from {BACKENDS}")
        if self.source not in SOURCES:
            raise ValueError(f"Choose a checkpoint source from {SOURCES}")
        if type(self.major) is not int or self.major not in (3, 4):
            raise ValueError("Expected model major 3 or 4")
        if self.major == 3 and self.variant == "body":
            raise ValueError("Use v4 for Body")


def load_shape(config: ShapeConfig = ShapeConfig()) -> GNMBase:
    """Return the native model, preserving differentiability and backend types."""
    from gnm import gnm_specs
    from gnm.shape import gnm_shape_specs as specs

    try:
        module = import_module(f"gnm.shape.gnm_{config.backend}")
        return module.GNM.from_remote(
            version=gnm_specs.GNMMajorVersion(str(config.major)),
            variant=specs.GNMShapeVariant(config.variant),
            source=specs.GNMRemoteSource(config.source),
            cache_dir=config.cache_dir,
        )
    except ImportError as exc:
        raise ModelError(f"Missing {exc.name}. Check the {config.backend} and source extras.") from exc
    except (OSError, ValueError, KeyError, RuntimeError) as exc:
        raise ModelError(
            f"Could not load {config.variant} v{config.major} via {config.source}. "
            "Check network access, GNM_CACHE_DIR and checkpoint integrity."
        ) from exc


@dataclass(frozen=True, slots=True)
class Mesh:
    """Single untextured triangle mesh in model space or camera space."""

    vertices: NDArray[np.floating]
    faces: NDArray[np.integer]
    frame: Literal["model", "camera"] = "model"

    def __post_init__(self):
        if self.frame not in ("model", "camera"):
            raise ValueError("Expected model or camera frame")
        v, f = self.vertices, self.faces
        if v.ndim != 2 or not len(v) or v.shape[1] != 3 or v.dtype.kind != "f" or not np.isfinite(v).all():
            raise ValueError("Expected finite floating-point vertices (V, 3)")
        if f.ndim != 2 or not len(f) or f.shape[1] != 3 or f.dtype.kind not in "iu":
            raise ValueError("Expected integer triangles (F, 3)")
        if f.min() < 0 or f.max() >= len(v):
            raise ValueError("Triangle index outside mesh")

    def summary(self) -> dict:
        """Return JSON-compatible geometry bounds without exposing coefficients."""
        return {"frame": self.frame, "vertices": len(self.vertices), "triangles": len(self.faces),
                "bounds": [self.vertices.min(0).tolist(), self.vertices.max(0).tolist()]}

    def save(self, path: str | Path) -> None:
        """Write a new OBJ, GLB or plain array NPZ. Never overwrite an existing file."""
        path = Path(path)
        fmt = path.suffix[1:].lower()
        if fmt == "npz":
            with path.open("xb") as stream:
                np.savez_compressed(stream, vertices=self.vertices, faces=self.faces, frame=self.frame)
            return
        if fmt not in ("obj", "glb"):
            raise ValueError("Mesh output must be .npz, .obj or .glb")
        import trimesh

        data = trimesh.Trimesh(self.vertices, self.faces, process=False).export(file_type=fmt)
        with path.open("xb") as stream:
            stream.write(data.encode() if isinstance(data, str) else data)


def generate(model: GNMBase, *, identity=None, expression=None, rotations=None,
             translation=None) -> Mesh:
    """Evaluate one NumPy model. Use the native callable for batches or gradients."""
    from gnm.shape import gnm_numpy

    if not isinstance(model, gnm_numpy.GNM):
        raise TypeError("generate requires NumPy. Call the native model directly for other backends.")
    args = {}
    for name, value, size in (
        ("identity", identity, (model.identity_dim,)),
        ("expression", expression, (model.expression_dim,)),
        ("rotations", rotations, (model.num_joints, 3)),
        ("translation", translation, (3,)),
    ):
        if value is not None:
            array = np.asarray(value, dtype=np.float32)
            if array.shape != size or not np.isfinite(array).all():
                raise ValueError(f"Expected finite {name} with shape {size}")
            args[name] = array
    return Mesh(model(**args), model.triangles)
