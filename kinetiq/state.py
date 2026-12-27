"""Renderer-independent envelope and bounded synthetic performer profile."""
from hashlib import sha256
import json
from jsonschema import Draft202012Validator


def record(**fields):
    return {"type": "object", "properties": fields, "required": list(fields),
            "additionalProperties": False}


def interval(low, high, kind="number"):
    return {"type": kind, "minimum": low, "maximum": high}


def digest(data):
    return sha256(json.dumps(data, sort_keys=True, allow_nan=False,
                             separators=(",", ":")).encode()).hexdigest()


def validate(schema, data):
    if len(json.dumps(data, allow_nan=False).encode()) > 16384:
        raise ValueError("Input exceeds state budget")
    error = next(Draft202012Validator(schema).iter_errors(data), None)
    if error:
        raise ValueError(f"Invalid {error.json_path} ({error.validator})")


UNIT = interval(0, 1)
SEED = interval(0, 2147483647, "integer")
PALETTES = ["jade", "ember", "cobalt"]
FIELDS = dict(seed=SEED, target=SEED, mix=UNIT, legs=interval(-1, 1),
              shoulders=interval(-1, 1), smile=UNIT, turn=interval(-35, 35),
              wave=UNIT, seconds=interval(2, 6), palette={"enum": PALETTES})
PROFILE = record(**FIELDS)
DEFAULT = dict(seed=17, target=63, mix=0, legs=0, shoulders=0, smile=0.6,
               turn=12, wave=0.9, seconds=3, palette="jade")


def profile(**updates):
    result = DEFAULT | updates
    validate(PROFILE, result)
    # JSON Schema accepts integral floats. Normalize before feeding the generator.
    return {k: int(v) if k in ("seed", "target") else float(v) if isinstance(
        v, (float, int)) else v for k, v in result.items()}


def identity_key(p):
    """Canonicalize endpoints, identical seeds and reversed paths."""
    a, b, t = p["seed"], p["target"], p["mix"]
    if a > b:
        a, b, t = b, a, 1 - t
    if t == 1:
        a = b
    if a == b or t == 0:
        b, t = a, 0
    return digest(["performer/1", int(a), int(b), round(float(t), 12),
                   float(p["legs"]) or 0., float(p["shoulders"]) or 0.])


TEXT = {"type": "string", "minLength": 1, "maxLength": 128}
HASH = {"type": "string", "pattern": "^[a-f0-9]{64}$"}
COUNT = interval(1, 100000000, "integer")
PARAMETERS = {"type": "object", "additionalProperties": {"oneOf": [TEXT, {"type": "number"}]},
              "maxProperties": 128}
STATE = {"$schema": "https://json-schema.org/draft/2020-12/schema", **record(
    schema={"const": "kinetiq.state/1"}, identity=HASH,
    geometry=record(frame=TEXT, units={"enum": ["m", "cm", "mm"]}, vertices=COUNT,
                    triangles=COUNT, topology=HASH, positions=HASH),
    anatomy=record(rig=TEXT, joints=COUNT, regions={"type": "array", "items": TEXT,
                                                   "minItems": 1, "uniqueItems": True}),
    semantics=PARAMETERS, appearance=PARAMETERS, expression=PARAMETERS, pose=PARAMETERS,
    motion=record(clip=TEXT, seconds=interval(0, 3600), phase=UNIT),
    model=record(adapter=TEXT, version=TEXT, manifest=HASH),
    provenance=record(source={"enum": ["generated", "observed", "inferred", "reconstructed",
                                        "simulated", "unknown"]}, recipe=HASH, rights=TEXT),
    evidence=record(confidence={"anyOf": [UNIT, {"type": "null"}]}, uncertainty=TEXT),
    validation=record(status={"enum": ["pass", "fail", "unchecked"]}, metrics=PARAMETERS)
)}
