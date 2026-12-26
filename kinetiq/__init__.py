"""Finalverse KINETIQ · Human Intelligence, in Motion."""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("finalverse-kinetiq")
except PackageNotFoundError:
    __version__ = "source"

from .shape import Mesh, ModelError, ShapeConfig, generate, load_shape
from .perception import NoFaceError, Perception, PerceptionConfig
from .human import coefficients, compose, performance, quality
from .studio import editor, preview
from .state import profile, identity_key
from .protocol import capabilities, execute

__all__ = [
    "profile", "identity_key", "editor", "coefficients", "compose", "performance", "quality",
    "Mesh", "ModelError", "NoFaceError", "Perception", "PerceptionConfig",
    "ShapeConfig", "capabilities", "execute", "generate", "load_shape", "preview",
]
