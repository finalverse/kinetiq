"""No Blender, model downloads, registered imagery or permissions needed."""

import importlib.util
import json
import struct
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location(
    "form_art", Path(__file__).resolve().parents[1] / "tools/form_art.py"
)
art = importlib.util.module_from_spec(spec)
spec.loader.exec_module(art)


def test_sheet_fingerprint_includes_marks_and_order(tmp_path):
    for name in art.REVIEW:
        p = tmp_path / name
        p.parent.mkdir(exist_ok=True)
        p.write_text(name)
    reviewed = art.review_id(tmp_path)
    art.require_review(tmp_path, scan=False, reviewed_digest=reviewed)
    for name in art.REVIEW:
        p = tmp_path / name
        p.write_text("different")
        with pytest.raises(ValueError):
            art.require_review(tmp_path, scan=False, reviewed_digest=reviewed)
        p.write_text(name)


@pytest.mark.parametrize(
    "command",
    [
        {"Blink": 0.1},
        {"Brows": 0.1},
        {"Round": 0.1},
        {"smile": True},
        {"smile": 0.9, "jawOpen": 0.2},
        {"jawOpen": float("nan")},
    ],
)
def test_absent_or_unsafe_controls(command):
    with pytest.raises(ValueError):
        art.controls(**command)


def glb(path, doc):
    raw = json.dumps(
        dict(asset={"version": "2.0"}, buffers=[{"byteLength": 8}], bufferViews=[], accessors=[], **doc)
    ).encode()
    raw += b" " * (-len(raw) % 4)
    path.write_bytes(
        struct.pack("<4sIII4s", b"glTF", 2, 36 + len(raw), len(raw), b"JSON")
        + raw
        + struct.pack("<I4sQ", 8, b"BIN\0", 0)
    )
    return path


def test_oral_motion_and_refusals(tmp_path):
    parts = ["Face", art.LINING, *sorted(art.JAW), *sorted(art.STATIC)]
    targets = [["jawOpen", "smile"], ["smile", "jawOpen"], *([["jawOpen"]] * 3), [], []]
    doc = {
        "nodes": [{"name": n, "mesh": i} for i, n in enumerate(parts)],
        "meshes": [
            {"extras": {"targetNames": t}, "primitives": [{"targets": [{}] * len(t)}]} for t in targets
        ],
    }
    source = glb(tmp_path / "plain.glb", doc)
    clip = tmp_path / "motion.glb"
    assert len(art.bake(source, clip)) == 5
    result, blob = art.chunks(clip)
    channels = result["animations"][0]["channels"]
    assert len(channels) == 5
    assert struct.unpack_from("<4f", blob, result["bufferViews"][1]["byteOffset"]) == (0, 0, 0, 1)
    assert struct.unpack_from("<4f", blob, result["bufferViews"][2]["byteOffset"]) == (0, 0, 1, 0)
    with pytest.raises(ValueError, match="double drive"):
        art.bake(clip, tmp_path / "again.glb")
    doc["meshes"][2]["extras"]["targetNames"] = []
    with pytest.raises(ValueError, match="follower"):
        art.bindings(doc)


@pytest.mark.parametrize(
    "change",
    [
        {"images": [{"uri": "https://invalid.example"}]},
        {"skins": [{}]},
        {"animations": [{}]},
        {"extensionsUsed": ["unknown"]},
    ],
)
def test_refuse_non_neutral(tmp_path, change):
    with pytest.raises(ValueError):
        art.neutral_scan(glb(tmp_path / "bad.glb", change))
