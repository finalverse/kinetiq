"""Consumer checks for local KINETIQ handoffs. Never execute or display the payload."""

import hashlib
from importlib.resources import files
import json
from pathlib import Path

from jsonschema import Draft202012Validator

_CONTRACT = Draft202012Validator(json.loads(files("kinetiq").joinpath("asset.schema.json").read_text("utf8")))


def inspect_asset(receipt: Path | str) -> dict:
    """Verify content against a trusted receipt. Caller must authenticate the issuer."""
    path = Path(receipt)
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 16384:
        raise ValueError("Expected a local receipt up to 16 KiB")
    doc = json.loads(path.read_text("utf8"))
    if not _CONTRACT.is_valid(doc):
        raise ValueError("Invalid kinetiq.asset/1 receipt")
    asset, info = doc["asset"], doc["provenance"]
    camera = info["source"] == "reconstructed"
    if (info["frame"] != asset["frame"] or (asset["frame"] == "camera") != camera
            or (camera and info["variant"] != "head")
            or info["preview"] != (info["variant"] == "body")):
        raise ValueError("Inconsistent frame, model or provenance")
    target = path.parent / asset["file"]
    if (target.with_suffix(".json") != path or target.is_symlink() or not target.is_file()
            or target.stat().st_size != asset["bytes"]):
        raise ValueError("Missing or mismatched artifact")
    with target.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != asset["sha256"]:
            raise ValueError("Artifact digest mismatch")
    return doc


def motion_package(cues, *, origin):
    """Freeze a private, actor-independent gesture library entry."""
    from copy import deepcopy
    from .checkpoints import PINS
    from .motion import SEQUENCE, length
    from .state import digest, validate

    validate(SEQUENCE, cues)
    if length(cues) > 24000 or origin not in ("authored", "local-model", "presets"):
        raise ValueError("Check movement source and duration")
    return dict(schema="kinetiq.gestures/1", license="private-review-only", origin=origin,
                requires=dict(runtime="kinetiq.runtime/1", score="score/1",
                              checkpoint_manifest=digest(PINS)),
                cues=deepcopy(cues), cue_digest=digest(cues))


def resolve_motion(package, *, expected):
    """Require a host-pinned manifest, exact dependency set and closed metadata."""
    from .state import digest
    if not isinstance(package, dict):
        raise ValueError("Expected a motion package")
    canonical = motion_package(package.get("cues"), origin=package.get("origin"))
    if canonical != package or digest(canonical) != expected:
        raise ValueError("Incompatible or changed motion package")
    return canonical["cues"]
