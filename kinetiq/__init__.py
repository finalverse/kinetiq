"""Finalverse KINETIQ · Human Intelligence, in Motion."""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("finalverse-kinetiq")
except PackageNotFoundError:
    __version__ = "source"

from .shape import Mesh, ModelError, ShapeConfig, generate, load_shape
from .perception import NoFaceError, Perception, PerceptionConfig
from .studio import preview
from .protocol import capabilities, execute

__all__ = [
    "Mesh", "ModelError", "NoFaceError", "Perception", "PerceptionConfig",
    "ShapeConfig", "capabilities", "execute", "generate", "load_shape", "preview",
]
