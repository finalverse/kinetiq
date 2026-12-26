"""Versioned v4 parameter composition and short, identity-locked performances."""
from importlib.resources import files
import json

import numpy as np
from jsonschema import Draft202012Validator

from .shape import Mesh, ShapeConfig, generate, load_shape

SCHEMA = json.loads(files("kinetiq").joinpath("human.schema.json").read_text("utf8"))
_VALIDATOR = Draft202012Validator(SCHEMA)


def validate(project: dict) -> None:
    error = next(_VALIDATOR.iter_errors(project), None)
    if error:
        raise ValueError(f"Invalid {error.json_path} ({error.validator}). Check kinetiq.human/1.")
    json.dumps(project, allow_nan=False)


def coefficients(model, project: dict) -> dict:
    """Resolve sparse names against the actual checkpoint, including both endpoints."""
    validate(project)
    if model.variant.value != project["variant"] or model.version.value != "4.0":
        raise ValueError("Project requires matching v4.0 Shape variant")

    def vector(key, names, shape=()):
        indices = {name: i for i, name in enumerate(names)}
        out = np.zeros((len(indices), *shape), dtype=np.float32)
        for name, weight in project.get(key, {}).items():
            if name not in indices:
                raise ValueError(f"Unknown {key} coefficient. Inspect the model vocabulary.")
            out[indices[name]] = weight
        return out

    src = vector("identity", model.identity_names)
    dst = vector("target", model.identity_names)
    amount = project.get("mix", 0)
    return {"identity": src * (1 - amount) + dst * amount,
            "expression": vector("expression", model.expression_names),
            "rotations": vector("pose", model.joint_names, (3,))}


def compose(project: dict, *, model=None, **options) -> Mesh:
    """Blend identities in parameter space before facial and skeletal deformation."""
    validate(project)
    if model is None:
        model = load_shape(ShapeConfig(project["variant"], **options))
    return generate(model, **coefficients(model, project))


def performance(model, start: dict, end: dict, frames: int = 9):
    """Ease expressions and small local axis-angle poses. Yield one mesh at a time."""
    if type(frames) is not int or not 2 <= frames <= 120:
        raise ValueError("Use 2 to 120 frames")
    a, b = coefficients(model, start), coefficients(model, end)
    if not np.array_equal(a["identity"], b["identity"]):
        raise ValueError("A performance must keep the same identity vector")
    for t in np.linspace(0, 1, frames, dtype=np.float32):
        w = t * t * (3 - 2*t)
        yield generate(model, identity=a["identity"], **{
            k: a[k] * (1-w) + b[k] * w for k in ("rotations", "expression")
        })


def quality(mesh: Mesh, reference: Mesh | None = None) -> dict:
    """Geometry checks in metres. Reference vertices must already correspond."""
    v = mesh.vertices.astype(np.float64)
    p, q, r = v[mesh.faces].transpose(1, 0, 2)
    areas = np.linalg.norm(np.cross(q-p, r-p), axis=1) * .5
    report = {**mesh.summary(), "surface_m2": float(areas.sum()),
              "tiny_triangles": int((areas <= 1e-12).sum()),
              "unreferenced_vertices": len(v) - len(np.unique(mesh.faces))}
    if reference is not None:
        if (mesh.frame != reference.frame or v.shape != reference.vertices.shape
                or not np.array_equal(mesh.faces, reference.faces)):
            raise ValueError("Reference requires matching frame and indexed topology")
        delta = np.linalg.norm(v - reference.vertices, axis=1)
        report.update(rms_m=float(np.sqrt(np.mean(delta**2))), max_m=float(delta.max()))
    return report
