"""Offline admission, cancellation, consent and data ownership."""
import hashlib
import json
from types import SimpleNamespace as NS

from jsonschema import Draft202012Validator
import numpy as np
import pytest

import kinetiq as k
from kinetiq import agent, checkpoints


def test_registry():
    tools = k.capabilities()["tools"]
    assert len({t["id"] for t in tools}) == len(tools) == 12
    for item in tools:
        Draft202012Validator.check_schema(item["inputSchema"])
        Draft202012Validator.check_schema(item["outputSchema"])


@pytest.fixture
def session(tmp_path, monkeypatch):
    model = NS(variant=NS(value="head"), version=NS(value="4.0"), rotation_frame=NS(value="world"),
               num_joints=1, identity_names=["x"], expression_names=["y"], joint_names=["head"])
    monkeypatch.setattr(agent, "local_shape", lambda *a: model)
    monkeypatch.setattr(agent, "compose", lambda *a, **kw: k.Mesh(np.eye(3), np.array([[0, 1, 2]])))
    return agent.Session(tmp_path / "session")


PROJECT = dict(schema="kinetiq.human/1", variant="head")


@pytest.mark.parametrize("name,args,code", [
    ("run", {}, "invalid"), ("load", {"variant": "../"}, "invalid"),
    ("generate", dict(PROJECT, path="evil"), "invalid"),
    ("generate", dict(PROJECT, identity={"x": float("inf")}), "invalid"),
    ("generate", dict(PROJECT, identity={"x": "1"*17000}), "limit"),
    ("analyze", {}, "denied"), ("reconstruct", {}, "denied"),
    ("export", {"mesh": "0"*32, "format": "glb"}, "invalid"),
    ("visualize", {"mesh": "../"}, "invalid"),
])
def test_reject(session, name, args, code):
    with pytest.raises(agent.JobError) as exc:
        session.call(name, args)
    assert exc.value.code == code and session.history[-1]["state"] == "failed"
    assert not list(session.directory.iterdir())


def test_review_and_recovery(session):
    steps = []
    results = session.review(PROJECT, progress=lambda *args: steps.append(args))
    assert steps[-1] == ("export", 5, 5)
    assert session.call("inspect", {"variant": "head"})["joints"] == ["head"]
    for stage in ("visualize", "export"):
        asset = results[stage]
        target = session.directory / asset["file"]
        receipt = json.loads(target.with_suffix(".json").read_text())
        assert receipt["asset"] == asset
        assert hashlib.sha256(target.read_bytes()).hexdigest() == asset["sha256"]
    with pytest.raises(agent.JobError):
        session.call("evaluate", {"mesh": results["generate"]["mesh"]})
    assert session.call("models", {})["portrait"] is False


def test_cancel_before_commit(session):
    handle = session.call("generate", PROJECT)["mesh"]
    calls = iter((False, True))
    with pytest.raises(agent.JobError, match="cancelled"):
        session.call("visualize", {"mesh": handle}, cancelled=lambda: next(calls))
    assert not list(session.directory.iterdir()) and session.history[-1]["state"] == "cancelled"
    assert session.call("validate", {"mesh": handle})["triangles"] == 1


def test_quota_and_busy(session):
    with session._lock, pytest.raises(agent.JobError, match="Retry"):
        session.call("models", {})
    for _ in range(8):
        session.call("generate", PROJECT)
    with pytest.raises(agent.JobError, match="Eight"):
        session.call("generate", PROJECT)


def test_cache_tamper(tmp_path):
    key = "models/v4_0/gnm_head.npz"
    path = tmp_path / key
    path.parent.mkdir(parents=True)
    path.write_bytes(b"forgery")
    with pytest.raises(k.ModelError):
        checkpoints.verified(tmp_path.resolve(), key)


def test_private_roots(tmp_path):
    with pytest.raises(agent.JobError):
        agent.Session(tmp_path / "out", image=tmp_path / "missing")
    with pytest.raises(ValueError):
        agent.Session(tmp_path / "out", cache=tmp_path)
    with pytest.raises(FileExistsError):
        agent.Session(tmp_path)


def test_consumer_detects_corruption(session):
    from kinetiq.assets import inspect_asset
    asset = session.review(PROJECT)["export"]
    path = session.directory / asset["file"]
    receipt = path.with_suffix(".json")
    doc = inspect_asset(receipt)
    assert doc["provenance"]["source"] == "generated"
    path.write_bytes(b"!" * asset["bytes"])
    with pytest.raises(ValueError, match="digest"):
        inspect_asset(receipt)
    doc["asset"]["file"] = "../mesh.glb"
    receipt.write_text(json.dumps(doc), "utf8")
    with pytest.raises(ValueError, match="receipt"):
        inspect_asset(receipt)


def test_export_quota(session):
    handle = session.call("generate", PROJECT)["mesh"]
    for _ in range(16):
        session.call("export", dict(mesh=handle, format="npz"))
    with pytest.raises(agent.JobError, match="16"):
        session.call("visualize", {"mesh": handle})


def test_changed_cache_same_length(tmp_path, monkeypatch):
    key = "test.npz"
    monkeypatch.setitem(checkpoints.PINS, key, {"bytes": 4, "sha256": hashlib.sha256(b"good").hexdigest()})
    path = tmp_path / key
    path.write_bytes(b"good")
    assert checkpoints.verified(tmp_path.resolve(), key) == path.resolve()
    path.write_bytes(b"evil")
    with pytest.raises(k.ModelError):
        checkpoints.verified(tmp_path.resolve(), key)
