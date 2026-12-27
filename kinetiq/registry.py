"""Shared KINETIQ, MCP and Finalverse contracts. Discovery requires no inference."""

from copy import deepcopy
from .human import SCHEMA
from .motion import SEQUENCE
from .shape import VARIANTS
from .state import PROFILE, STATE, UNIT


def record(**fields):
    return {"type": "object", "properties": fields, "required": list(fields),
            "additionalProperties": False}


def registry():
    number = {"type": "integer", "minimum": 0}
    scalar = {"type": "number"}
    names = {"type": "array", "items": {"type": "string"}}
    variant = {"enum": list(VARIANTS)}
    mesh = {"type": "string", "pattern": "^[a-f0-9]{32}$"}
    handle = record(mesh=mesh)
    summary = dict(frame={"enum": ["model", "camera"]}, vertices=number, triangles=number,
                   bounds={"type": "array", "items": {"type": "array", "items": scalar}})
    artifact = record(file={"type": "string"}, sha256={"type": "string", "pattern": "^[0-9a-f]{64}$"},
                      bytes=number, frame=summary["frame"])
    specs = [
        ("models", "List local model options and session grants.", record(),
         record(variants=names, preview=names, portrait={"type": "boolean"}), []),
        ("load", "Verify and cache one local v4.0 model.", record(variant=variant),
         record(variant=variant, rotation_frame={"type": "string"}, joints=number), ["Shape"]),
        ("inspect", "Read identity, expression and joint names.", record(variant=variant),
         record(identity=names, expression=names, joints=names), ["Shape"]),
        ("generate", "Compose one v4 project. Body is a preview.", deepcopy(SCHEMA),
         record(mesh=mesh, **summary), ["Shape"]),
        ("perform", "Fit a synthetic Head to Body and sample a greeting. Preview geometry only.",
         record(profile=deepcopy(PROFILE), phase=UNIT),
         record(mesh=mesh, state=deepcopy(STATE), **summary),
         ["Shape Head", "Shape Body", "Shape OpenXR Head"]),
        ("sequence", "Sample a validated synthetic timeline. No live entity or audio grant.",
         record(profile=deepcopy(PROFILE), cues=deepcopy(SEQUENCE), phase=UNIT),
         record(mesh=mesh, state=deepcopy(STATE), **summary),
         ["Shape Head", "Shape Body", "Shape OpenXR Head"]),
        ("analyze", "Detect landmarks in the operator-granted portrait.", record(),
         record(width=number, height=number, landmarks=number), ["GLR Edge"]),
        ("reconstruct", "Regress a camera-space Head from the granted portrait.", record(),
         record(mesh=mesh, **summary), ["GLR Edge", "GMR Large", "Shape Head"]),
        ("validate", "Check topology, area and bounds in model or camera space.", handle,
         record(**summary, surface_m2=scalar, tiny_triangles=number, unreferenced_vertices=number), []),
        ("evaluate", "Compare a reconstruction with GLR pixels. Measures agreement only.", handle,
         record(matched=number, median_px=scalar, p95_px=scalar), ["GLR Edge", "Shape Head"]),
        ("visualize", "Write a private offline Studio review.", handle, artifact, []),
        ("export", "Write geometry with a new session-owned name.",
         record(mesh=mesh, format={"enum": ["npz", "obj", "glb"]}), artifact, []),
    ]
    return [{"id": name, "description": description, "version": "1.0",
             "inputSchema": inputs, "outputSchema": outputs,
             "dependencies": ["finalverse-kinetiq"] + (["image"] if "GLR Edge" in models else []),
             "models": models, "hardware": "CPU" if name != "visualize" else "CPU, WebGL2 to view",
             "validation": "schema and session limits", "provenance": "session job and input digest",
             "constraints": {"local_only": True, "consent": "GLR Edge" in models,
                             "max_input_bytes": 16384, "max_meshes": 8, "max_files": 16},
             "errors": ["invalid", "denied", "limit", "unavailable", "cancelled", "busy"]}
            for name, description, inputs, outputs, models in specs]
