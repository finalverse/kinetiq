import pytest
from kinetiq.crossing.journey import Journey, measurement, read_lesson


def test_at_most_one(tmp_path):
    path, trust = tmp_path / "two", tmp_path / "issuer"
    j = Journey.create(path, trust)
    stale = Journey(path, trust)
    ticket = j.depart("Inlet")
    with pytest.raises(PermissionError):
        stale.remember("Pier", {})
    stale.close()
    with pytest.raises(ValueError):
        j.remember("Pier", {})
    j.move("revoke", ticket)
    with pytest.raises(ValueError):
        j.move("depart", ticket)
    with pytest.raises(ValueError):
        j.move("accept", ticket)
    ticket = j.depart("Inlet")
    j.move("accept", ticket)
    j.close()
    for i in range(2):
        j = Journey(path, trust)
        with pytest.raises(ValueError):
            j.move("accept", ticket)
        assert j.state["owner"] == "Inlet"
        j.close()
    j = Journey(path, trust)
    j.move("ack", ticket["nonce"])
    j.remember("Inlet", {})
    ticket = j.depart("Pier")
    j.move("accept", ticket)
    j.move("ack", ticket["nonce"])
    assert j.state["owner"] == "Pier"
    j.close()


def test_public_only(tmp_path):
    j = Journey.create(tmp_path / "trip", tmp_path / "issuer")
    src = j.editions["Pier"]
    blob = measurement(src, "inlet", 2, 8)

    def test(at, geometry="west/1", audience="inlet"):
        return read_lesson(blob, src.keys["access"], src.world, audience, at, geometry, src.head)

    assert test(7) == "valid" and test(8) == "expired" and test(7, "west/2") == "changed"
    with pytest.raises(ValueError):
        test(7, audience="elsewhere")
    blob["body"]["value"] = 4
    with pytest.raises(PermissionError):
        test(7)
    j.close()


def test_wider_body_and_replaced_rail():
    import json
    from kinetiq.crossing.transfer import Inlet, plan
    from kinetiq.ferry.world import rehearsal

    rig = dict(
        bodies=[dict(span=span, grips=[dict(error=0), dict(error=0)]) for span in [0.380963, 0.322192] * 4],
        lamp={"mesh": "test"},
    )
    rows = plan(rig)
    assert len(rows) == 40
    assert rehearsal(rig["bodies"][1], "west", 0, [0, 1], 1)["ok"]
    for spec in rows:
        w = Inlet(spec, rig, "none")
        obs = w.begin(1)
        assert "offer_west" not in json.loads(obs["A"])["options"]
        assert "offer_east" in json.loads(obs["A"])["options"]
        if w.width == 2080:
            assert all("offer_west" not in json.loads(v)["options"] for v in obs.values())


def test_missing_registry_witness(tmp_path):
    import sqlite3
    import shutil

    path, trust = tmp_path / "trip", tmp_path / "keys"
    j = Journey.create(path, trust)
    j.depart("Inlet")
    partial = tmp_path / "partial"
    registry = j.desk.world
    j.close()
    # Simulate an incomplete backup. Windows can retain open SQLite files until GC.
    shutil.copytree(
        trust,
        partial,
        ignore=lambda folder, names: ["witness"] if str(folder) == str(trust / registry) else [],
    )
    witness = partial / registry / "witness"
    assert (witness.parent / "pin").is_file() and not witness.exists()
    for mode in (True, False):
        with pytest.raises(sqlite3.OperationalError):
            Journey(path, partial, readonly=mode)
    assert not witness.exists()


def test_registry_rejects_foreign_destination(tmp_path):
    j = Journey.create(tmp_path / "trip", tmp_path / "keys")
    with pytest.raises(ValueError):
        j.move("depart", {"from": "Pier", "to": "elsewhere", "nonce": "fake"})
    assert j.state["owner"] == "Pier"
    j.close()
