"""Bounded agent inputs. The caller retains I/O and checkpoint policy."""

from importlib.resources import files
import json
from math import isfinite
import re

import numpy as np

from . import __version__
from .registry import registry
from .shape import BACKENDS, SOURCES, VARIANTS, Mesh, ShapeConfig, generate, load_shape


def capabilities() -> dict:
    """Describe supported contracts without importing backends or fetching models."""
    return {
        "tools": registry(), "schema": "kinetiq.capabilities/1", "version": __version__,
        "shape": {"v3": ["head", "openxr_head"], "v4": list(VARIANTS), "preview": ["body"],
                  "backends": list(BACKENDS), "sources": list(SOURCES)},
        "perception": {"extra": "perception", "input": "uint8[H,W,3] RGB",
                       "target": "v4 head", "landmarks": 729, "max_faces": 1},
        "outputs": ["npz", "obj", "glb", "html"],
        "recipe": json.loads(files("kinetiq").joinpath("recipe.schema.json").read_text("utf-8")),
    }


def _validate(recipe):
    if not isinstance(recipe, dict) or recipe.get("schema") != "kinetiq.shape/1":
        raise ValueError("Expected kinetiq.shape/1")
    if recipe.keys() - {"schema", "variant", "identity", "expression"}:
        raise ValueError("Unknown recipe field")
    if recipe.get("variant") not in ("head", "body"):
        raise ValueError("Expected head or body")
    for field in ("identity", "expression"):
        group = recipe.get(field, {})
        if not isinstance(group, dict) or len(group) > 32:
            raise ValueError(f"Expected at most 32 named {field} weights")
        for key, value in group.items():
            if not isinstance(key, str) or not re.fullmatch(r"[a-zA-Z0-9_]{1,80}", key):
                raise ValueError("Invalid coefficient name")
            if type(value) not in (float, int) or not -3 <= value <= 3 or not isfinite(value):
                raise ValueError("Weights must be finite numbers in [-3, 3]")


def execute(recipe: dict, *, cache_dir=None, source="http") -> Mesh:
    """Evaluate a v4 coefficient recipe. Never run code or follow paths in input."""
    _validate(recipe)
    model = load_shape(ShapeConfig(recipe["variant"], cache_dir=cache_dir, source=source))
    args = {}
    for field in ("identity", "expression"):
        names = list(getattr(model, field + "_names"))
        args[field] = np.zeros(len(names), dtype=np.float32)
        for key, value in recipe.get(field, {}).items():
            if key not in names:
                raise ValueError(f"Unknown {field} coefficient {key}. Use inspect --names.")
            args[field][names.index(key)] = value
    return generate(model, **args)
