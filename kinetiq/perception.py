"""Single portrait reconstruction with reusable LiteRT sessions."""

from dataclasses import dataclass, replace
from functools import cached_property
from pathlib import Path
from typing import Literal

import numpy as np

from .shape import Mesh, ModelError, ShapeConfig, Source, generate, load_shape


class NoFaceError(ValueError):
    """No stable region of interest was found."""


@dataclass(frozen=True, slots=True)
class PerceptionConfig:
    """V4 Head inference options. Only GLR changes between presets."""

    preset: Literal["edge_xxs", "vit_large"] = "edge_xxs"
    source: Source = "http"
    cache_dir: Path | None = None

    def __post_init__(self):
        if self.preset not in ("edge_xxs", "vit_large"):
            raise ValueError("Choose edge_xxs or vit_large")
        ShapeConfig(source=self.source, cache_dir=self.cache_dir)


class Perception:
    """Reuse one instance per worker. Weights load only when required."""

    def __init__(self, config: PerceptionConfig = PerceptionConfig()):
        self._config = config

    def _load(self, task):
        try:
            from gnm.prediction.models import catalog
            from gnm.prediction.predictors import gmr, landmarks
            from gnm.shape import gnm_numpy as g

            options = dict(version=g.GNMMajorVersion.V4, variant=g.GNMVariant.HEAD,
                           source=g.GNMRemoteSource(self._config.source),
                           cache_dir=(Path(self._config.cache_dir) / "prediction"
                                      if self._config.cache_dir else None))
            if task == "landmarks":
                return landmarks.LandmarkModel.from_remote(
                    preset=catalog.LandmarkModelPreset(self._config.preset), **options)
            return gmr.GMRModel.from_remote(
                preset=catalog.GMRModelPreset.VIT_LARGE,
                signature="inference_with_camera_to_image", **options)
        except ImportError as exc:
            raise ModelError(f"Missing {exc.name}. Install .[perception] and check the source extras.") from exc
        except (OSError, RuntimeError, KeyError, ValueError) as exc:
            raise ModelError(f"Cannot load {task}. Check the v4 cache and {self._config.source} access.") from exc

    @cached_property
    def _glr(self):
        return self._load("landmarks")

    @cached_property
    def _gmr(self):
        return self._load("mesh regression")

    @cached_property
    def _head(self):
        return load_shape(ShapeConfig(source=self._config.source, cache_dir=self._config.cache_dir))

    def _box(self, rgb):
        if (not isinstance(rgb, np.ndarray) or rgb.dtype != np.uint8
                or rgb.ndim != 3 or rgb.shape[2] != 3 or not rgb.size):
            raise ValueError("Expected a nonempty uint8 RGB array (H, W, 3)")
        model = self._glr
        from gnm.prediction.predictors.detectors.iterative_detector import IterativeDetector

        boxes = IterativeDetector(model=model).predict_from_image(rgb)
        if not boxes:
            raise NoFaceError("No stable face region. Try a tighter, well-lit portrait.")
        return boxes[0]

    def landmarks(self, rgb: np.ndarray):
        """Return native dense landmarks including pixel positions and sigmas."""
        box = self._box(rgb)
        return self._glr.predict_from_image(rgb, roi=self._glr.roi_from_box(box))

    def parameters(self, rgb: np.ndarray):
        """Return a single-item GMRPrediction with estimated pinhole intrinsics."""
        box = self._box(rgb)
        from gnm.prediction.predictors.core.camera import PinholeIntrinsics

        roi = self._gmr.roi_from_box(box)
        camera = PinholeIntrinsics.from_image_sizes([(rgb.shape[1], rgb.shape[0])])
        prediction = self._gmr.predict_from_rois([rgb], [roi], camera_to_image=camera.crop([roi]))
        if prediction.gnm_shape_version.value != "4.0" or prediction.gnm_shape_variant.value != "head":
            raise ModelError("Expected a v4.0 Head prediction")
        return prediction

    def reconstruct(self, rgb: np.ndarray) -> Mesh:
        """Regress one camera-space mesh. No temporal fitting or identity lookup."""
        p = self.parameters(rgb)
        mesh = generate(self._head, identity=p.identity[0], expression=p.expression[0],
                        rotations=p.rotations[0], translation=p.translation[0])
        return replace(mesh, frame="camera")

    def agreement(self, rgb: np.ndarray, mesh: Mesh) -> dict:
        """Compare GLR pixels with projected v4 GMR vertices, without ground truth."""
        from gnm.prediction.predictors.core.camera import PinholeIntrinsics

        if mesh.frame != "camera" or not np.array_equal(mesh.faces, self._head.triangles):
            raise ValueError("Expected a camera-space v4 Head")
        landmarks = self.landmarks(rgb).image_coordinates[0]
        indices = self._glr.decoder.metadata.landmark_indices
        if len(indices) != len(landmarks) or not len(indices):
            raise ModelError("Missing vertex correspondence")
        camera = PinholeIntrinsics.from_image_sizes([(rgb.shape[1], rgb.shape[0])])
        xyz = mesh.vertices[list(indices)] @ camera.camera_to_image[0].T
        if np.any(xyz[:, 2] <= 0) or not np.isfinite(landmarks).all():
            raise ValueError("Invalid landmark projection")
        delta = np.linalg.norm(xyz[:, :2] / xyz[:, 2:] - landmarks, axis=1)
        return {"matched": len(delta), "median_px": float(np.median(delta)),
                "p95_px": float(np.percentile(delta, 95))}
