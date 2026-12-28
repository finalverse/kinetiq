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
    from pathlib import Path
    import json
    from kinetiq.crossing.transfer import Inlet, plan
    from kinetiq.ferry.world import rehearsal

    rig = json.loads(Path("studies/crossing-1/design.json").read_text())["rig"]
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
