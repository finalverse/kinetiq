"""Verified local-only v4 loaders for an operator-owned, read-only cache."""

import hashlib
from importlib.resources import files
import json
from pathlib import Path

from .perception import Perception
from .shape import ModelError, VARIANTS

PINS = json.loads(files("kinetiq").joinpath("checkpoints.json").read_text("utf8"))


def verified(root: Path, key: str) -> Path:
    """Only keys in the distribution's manifest may reach the filesystem."""
    pin = PINS[key]
    path = root / key
    try:
        if (path.resolve(strict=True) == path and path.is_file()
                and path.stat().st_size == pin["bytes"]):
            with path.open("rb") as stream:
                if hashlib.file_digest(stream, "sha256").hexdigest() == pin["sha256"]:
                    return path
    except (OSError, RuntimeError):
        pass
    raise ModelError("Missing or modified v4 cache. Check the local checkpoint manifest.")


def local_shape(root: Path, variant: str):
    from gnm.shape.gnm_numpy import GNM
    if variant not in VARIANTS:
        raise ValueError("Unknown model")
    return GNM.from_custom_file(verified(root, f"models/v4_0/gnm_{variant}.npz"))


class LocalPerception(Perception):
    """Never enter the remote loader, including on an incomplete cache."""

    def __init__(self, root, head):
        super().__init__()
        self.root = root
        self._head = head

    def _load(self, task):
        from gnm.prediction.predictors import gmr, landmarks

        landmark = task == "landmarks"
        key = "landmarks/head/edge_xxs" if landmark else "gmr/head/vit_large"
        folder = "prediction/v4_0/" + key
        for filename in ("metadata.json", "model.tflite"):
            path = verified(self.root, f"{folder}/{filename}")
        if landmark:
            return landmarks.LandmarkModel.from_custom_dir(path.parent, accelerator="cpu")
        return gmr.GMRModel.from_custom_dir(
            path.parent, signature="inference_with_camera_to_image", accelerator="cpu")
