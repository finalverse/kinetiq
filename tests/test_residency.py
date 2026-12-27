"""Portable boundary tests. The external-engine experiment lives in tools/check_residency.py."""
import base64
import hashlib
import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor

from jsonschema import Draft202012Validator
import pytest

from kinetiq import residency as r
from kinetiq.being import CONTRACTS, founder, package, resolve, verify_package
from kinetiq.native import Bridge


class Fixture:
    def step(self, site, keys, operation, present):
        reply = dict(positions=[[1, 1, 0], [2, 1, 0]], tick=site["tick"]+1,
                     contacts=site["contacts"]+(operation == "meet"))
        site["blobs"]["secret"] = "private-memory"
        if operation == "design":
            reply["design"] = dict(mesh=hashlib.sha256(b"v").hexdigest(), triangles=48)
            site["blobs"]["lamps.obj"] = base64.b64encode(b"v").decode()
        return reply


@pytest.fixture
def host(tmp_path, monkeypatch):
    monkeypatch.setattr(r, "animate", lambda *args: "nod")
    return r.Harbor.create(tmp_path/"edition", r.Policy(r.WORLDS, r.ACTIONS), Fixture(), None)


def step(h, ops):
    for op in ops.split():
        state = h.apply(op, h.snapshot()["plans"][op])
    return state


def test_contracts():
    for schema in CONTRACTS.values():
        Draft202012Validator.check_schema(schema)
    p = founder(0)
    p["being"]["category"] = "individual"
    with pytest.raises(PermissionError):
        resolve(p)
    p["being"]["category"] = "synthetic"
    p["forms"][0]["being"] = founder(1)["being"]["id"]
    with pytest.raises(ValueError):
        resolve(p)


@pytest.mark.parametrize("kind", ["wardrobe", "movement"])
def test_package_excludes_identity(kind):
    p = founder(0)["projects"][0]
    asset = package(p, kind)
    assert p["entity"] not in json.dumps(asset) and verify_package(asset, p)
    with pytest.raises(ValueError):
        verify_package(asset | {"rights": "resale"}, p)


def test_cycle(host):
    before = step(host, "initialize activate enter meet design")
    assert "private-memory" not in json.dumps(before)
    assert before["site"]["status"] == "review"
    after = step(host, "place inspect switch")
    assert after["people"][0]["id"] == before["people"][0]["id"]
    assert after["people"][0]["selected"] != before["people"][0]["selected"]
    assert host.metrics()["contributions"] == 2
    assert "place" not in after["plans"]
    assert not {"meet", "place", "switch"} & step(host, "suspend")["plans"].keys()
    other = step(host, "restore leave transfer")
    assert other["world"] == "Inlet" and other["site"]["contacts"] == 0
    assert "mesh" not in other["site"] and "design" not in other["history"]
    assert other["people"][0]["cognition"] != before["people"][0]["cognition"]
    back = step(host, "leave transfer")
    assert back["site"]["mesh"] == "v" and back["site"]["visits"] == 2
    assert back["site"]["session"] != before["site"]["session"]
    assert not step(host, "remove leave retire")["plans"]


def test_authority(host):
    state = step(host, "initialize activate enter meet design")
    stale = state["plans"]["place"]
    step(host, "switch")
    with pytest.raises(PermissionError):
        host.apply("place", stale)
    step(host, "decline leave")
    host.policy = r.Policy(["Pier"], r.ACTIONS)
    assert "transfer" not in host.snapshot()["plans"]
    with pytest.raises(PermissionError):
        host.apply("transfer", "any")
    host.policy.revoke()
    with pytest.raises(PermissionError):
        host.snapshot()


def test_same_plan_once(host):
    plan = host.snapshot()["plans"]["initialize"]

    def compete(_):
        try:
            host.apply("initialize", plan)
            return True
        except PermissionError:
            return False

    with ThreadPoolExecutor(2) as pool:
        assert sum(pool.map(compete, range(2))) == 1
    assert host.snapshot()["revision"] == 2


def test_cancel_and_failure_roll_back(host):
    state = step(host, "initialize activate enter meet")
    flags = iter([False, True])
    with pytest.raises(InterruptedError):
        host.apply("design", state["plans"]["design"], cancelled=lambda: next(flags))
    assert host.snapshot() == state
    host.bridge = Bridge(host.path.parent)
    with pytest.raises(ValueError, match="Unexpected file"):
        step(host, "design")
    assert host.snapshot() == state


def test_native_missing_and_corruption(host):
    before = step(host, "initialize activate")
    host.bridge = Bridge(host.path.parent)
    with pytest.raises(RuntimeError):
        step(host, "enter")
    assert host.snapshot() == before
    with sqlite3.connect(host.path) as db:
        db.execute("UPDATE vault SET checksum=NULL")
    with pytest.raises(ValueError, match="Damaged"):
        host.snapshot()


def test_read_only(host):
    host.policy = r.Policy(["Pier"], ["read"])
    assert host.snapshot()["plans"] == {}
    with pytest.raises(PermissionError):
        host.apply("initialize", None)
    with pytest.raises(FileExistsError):
        r.Harbor.create(host.path, r.Policy(["Pier"], r.ACTIONS), Fixture(), None)


def test_projection_and_bounded_directions(host):
    from kinetiq.harbor import Studio
    studio = Studio(host)
    step(host, "initialize activate enter")
    state = studio.view()
    assert studio.handle("/suggest", {"text": "Say hello!"}) == {"op": "meet"}
    assert studio.view() == state
    for text in ("approve trial", "say hello and place lamps", "pay", 12, ""):
        with pytest.raises(ValueError):
            studio.handle("/suggest", {"text": text})
    with pytest.raises(ValueError):
        studio.handle("/apply", {"op": "meet", "approval": state["plans"]["meet"], "grant": True})
    before = host.snapshot()
    for field in ("id", "selected", "project"):
        assert field not in state["people"][0]
    assert "private-memory" not in json.dumps(state)
    assert set(state["site"]["records"][0]) == {"position"}
    step(host, "switch-ren")
    after = host.snapshot()
    assert before["people"][0]["selected"] == after["people"][0]["selected"]
    assert before["people"][1]["selected"] != after["people"][1]["selected"]
    assert before["people"][1]["id"] == after["people"][1]["id"]


def test_no_ambient_export_or_stale_take(host):
    from kinetiq.harbor import Studio
    studio = Studio(host)
    key = studio.view()["people"][0]["key"]
    host.policy = r.Policy(["Pier"], ["read"])
    with pytest.raises(PermissionError):
        studio.handle("/save", {"slot": 0, "key": key})
    with pytest.raises(PermissionError):
        studio.handle("/body", {"slot": 0, "key": "stale"})
    with pytest.raises(ValueError):
        studio.handle("/body", {"slot": -1, "key": key})
    assert not (host.path.parent/"exports").exists()


def test_advisors_cannot_approve(host, monkeypatch):
    host.gateway = "fixture"
    state = step(host, "initialize activate enter meet design")
    monkeypatch.setattr(r, "consult", lambda _, role, n: dict(role=role, choice="trial"))
    updated = step(host, "advise")
    assert updated["site"]["units"] == 1
    assert updated["site"]["status"] == "review"
    with pytest.raises(PermissionError):
        host.apply("place", state["plans"]["place"])
    assert step(host, "decline")["site"]["status"] == "declined"


def test_admission_busy_and_retry(host, monkeypatch):
    host.gateway = "fixture"
    step(host, "initialize activate enter meet design")
    monkeypatch.setattr(r, "consult", lambda _, role, n: dict(role=role, choice="unavailable"))
    assert "advise" in step(host, "advise")["plans"]
    monkeypatch.setattr(r, "consult", lambda _, role, n: dict(role=role, choice="defer"))
    assert "advise" not in step(host, "advise")["plans"]


def test_revocation_during_evaluation(host):
    policy = host.policy
    state = host.snapshot()
    flags = iter([False, True])

    def checkpoint():
        if next(flags):
            policy.revoke()
        return False

    with pytest.raises(PermissionError):
        host.apply("initialize", state["plans"]["initialize"], cancelled=checkpoint)
    host.policy = r.Policy(["Pier"], ["read"])
    assert host.snapshot()["state"] == "registered"
